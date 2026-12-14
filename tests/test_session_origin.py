"""Human-origin eligibility must agree between dialogue and measured telemetry."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from collect import parse, timestamp
from coding_metrics import CodingMetrics
from session_origin import claude_origin
from context_engine import project_id


class SessionOriginTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name, rows):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
        return path

    def user(self, sid, **extra):
        return dict(type='user', sessionId=sid, timestamp='2026-11-03T10:00:00Z',
                    message=dict(content='Review this change for security vulnerabilities.'), **extra)

    def reply(self, sid, key, **extra):
        return dict(type='assistant', sessionId=sid, timestamp='2026-11-03T10:00:01Z',
                    message=dict(id=key, model='claude-sonnet-5-5',
                                 usage=dict(input_tokens=10, output_tokens=5),
                                 content=[dict(type='text', text='Visible reply'),
                                          dict(type='tool_use', id=key, name='Read', input={})]), **extra)

    def test_explicit_automation_excludes_prompt_reply_tools_usage_and_native_views(self):
        path = self.write('job.jsonl', [self.user('job', turnOrigin='sdk', promptSource='sdk',
                                                entrypoint='sdk-py', isSidechain=False),
                                      self.reply('job', 'auto-tool')])
        issues = Counter()
        self.assertEqual(list(parse(path, 'claude', issues)), [])
        self.assertEqual(issues['claude_automated_records'], 2)
        cm = CodingMetrics(2026, signal=True)
        cm.scan(path, 'claude', timestamp)
        result = cm.result()
        self.assertEqual(result['automated_by_source']['claude'], dict(sessions=1, records=2))
        self.assertNotIn('claude', result['events_by_source'])
        self.assertNotIn('claude', result['usage_by_source'])

    def test_human_sdk_transport_and_manual_security_request_are_preserved(self):
        for metadata in [dict(turnOrigin='human', promptSource='sdk', entrypoint='claude-desktop'),
                         dict(turnOrigin='human', promptSource='sdk', entrypoint='sdk-py'),
                         dict(promptSource='sdk', entrypoint='claude-desktop'), {},
                         dict(promptSource='sdk')]:
            with self.subTest(metadata=metadata):
                path = self.write('human.jsonl', [self.user('human', **metadata),
                                                self.reply('human', 'real-tool', entrypoint=metadata.get('entrypoint'))])
                self.assertEqual(len(list(parse(path, 'claude', Counter()))), 2)
                cm = CodingMetrics(2026, signal=True)
                cm.scan(path, 'claude', timestamp)
                result = cm.result()
                self.assertNotIn('automated_by_source', result)
                self.assertEqual(result['events_by_source']['claude']['tool_calls'], 1)
                self.assertEqual(result['usage_by_source']['claude']['output'], 5)

    def test_entrypoint_only_automation_and_session_scoped_turn_switch(self):
        rows = [self.user('mixed', entrypoint='sdk-py'), self.reply('mixed', 'job'),
                self.user('second'), self.reply('second', 'second'),
                self.user('mixed', turnOrigin='human', promptSource='sdk', entrypoint='claude-desktop'),
                self.reply('mixed', 'human')]
        path = self.write('mixed.jsonl', rows)
        parsed = list(parse(path, 'claude', Counter()))
        self.assertEqual([r[1] for r in parsed], ['second', 'second', 'mixed', 'mixed'])
        cm = CodingMetrics(2026)
        cm.scan(path, 'claude', timestamp)
        self.assertEqual(cm.result()['events_by_source']['claude']['tool_calls'], 2)

    def test_sidechains_still_use_separate_resource_cohort(self):
        path = self.write('child.jsonl', [self.user('child', turnOrigin='sdk', isSidechain=True),
                                        self.reply('child', 'child', isSidechain=True)])
        self.assertEqual(list(parse(path, 'claude', Counter())), [])
        cm = CodingMetrics(2026)
        cm.scan(path, 'claude', timestamp)
        self.assertIn('claude', cm.result()['subagents_by_source'])

    def test_unknown_metadata_is_not_a_crash_or_text_based_exclusion(self):
        self.assertIsNone(claude_origin(dict(turnOrigin={}, entrypoint=[])))

    def test_windows_extended_cwd_is_the_same_project_and_generic_root_stays_unassigned(self):
        self.assertEqual(project_id(r'\\?\E:\VC\Fantasy'), project_id(r'e:\vc\fantasy'))
        self.assertEqual(project_id(r'\\?\E:\Vibe coding\vibe'), project_id(r'E:\Vibe coding\vibe'))
        self.assertIsNone(project_id(r'\\?\E:' + '\\'))
        self.assertIsNone(project_id(r'\\?\E:\VC'))

    def test_scheduled_host_synthetic_and_auto_continuation_origins_are_excluded(self):
        for origin in ('scheduled', 'host_synthetic', 'auto_continuation'):
            with self.subTest(origin=origin):
                rows = [
                    self.user('s1', turnOrigin=origin, entrypoint='claude-desktop'),
                    self.reply('s1', f'auto-{origin}'),
                    self.user('s1', turnOrigin='human', entrypoint='claude-desktop'),
                    self.reply('s1', f'human-{origin}'),
                ]
                path = self.write(f'{origin}.jsonl', rows)
                issues = Counter()
                parsed = list(parse(path, 'claude', issues))
                self.assertEqual(len(parsed), 2)
                self.assertEqual(issues['claude_automated_records'], 2)
                cm = CodingMetrics(2026, signal=True)
                cm.scan(path, 'claude', timestamp)
                res = cm.result()
                self.assertEqual(res['events_by_source']['claude']['tool_calls'], 1)
                self.assertEqual(res['automated_by_source']['claude'], dict(sessions=1, records=2))

    def test_working_directories_normalize_windows_extended_paths_and_case(self):
        cm = CodingMetrics(2026)
        stamp = timestamp('2026-11-03T10:00:00Z')
        for raw in (r'\\?\E:\VC\Fantasy', r'E:\VC\Fantasy\\', r'e:\vc\fantasy'):
            cm.project('codex', stamp, raw)
        self.assertEqual(cm.result()['working_directories_by_source']['codex'], 1)

    def test_cli_counts_match_project_months_with_evidence_on_and_off(self):
        home = self.root / 'claude'
        self.write('claude/projects/project/job.jsonl', [self.user('job', turnOrigin='sdk', entrypoint='sdk-py'),
                                                       self.reply('job', 'job')])
        human = self.user('human', turnOrigin='human', promptSource='sdk', entrypoint='claude-desktop')
        human['cwd'] = '/work/project'
        self.write('claude/projects/project/human.jsonl', [human, self.reply('human', 'human')])
        results = []
        for evidence in (False, True):
            output = self.root / str(evidence)
            args = [sys.executable, '-B', str(ROOT/'scripts/collect.py'), '--no-defaults',
                    '--claude-home', str(home), '--year', '2026', '--out', str(output)]
            if evidence:
                args.append('--evidence')
            run = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            results.append(json.loads((output/'stats.json').read_text(encoding='utf-8')))
            if evidence:
                months = json.loads((output/'project-months.json').read_text())
                self.assertEqual([(r['sessions'], r['prompts']) for r in months], [(1, 1)])
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0]['sessions_with_user_turns'], 1)
        self.assertEqual(results[0]['user_turns'], 1)


if __name__ == '__main__':
    unittest.main()
