"""Tests for collector, discovery, redaction, and retention upgrades adopted from ai-wrapped audit."""
from collections import Counter
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from coding_metrics import CodingMetrics
from collect import clean, parse, timestamp
from profile_discovery import discover
from share_metrics import Metrics
from source_inventory import coverage_diagnostics, supplementary


class AiWrappedUpgradesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def _write_jsonl(self, rel, rows):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
        return p

    def test_cross_file_claude_message_id_dedup_on_fork_resume(self):
        # Forked/resumed Claude session copies earlier message.id into a new file with new sessionId and uuid.
        row_a = dict(
            type='assistant', uuid='uuid-a', sessionId='sess-a', timestamp='2026-06-10T10:00:00Z',
            message=dict(
                id='msg_shared_1', model='claude-sonnet-5-5',
                usage=dict(input_tokens=100, output_tokens=50, cache_creation_input_tokens=0,
                           cache_read_input_tokens=200, server_tool_use=dict(web_search_requests=1)),
                content='Answer A',
            ),
        )
        row_b = dict(
            type='assistant', uuid='uuid-b', sessionId='sess-b', timestamp='2026-06-10T10:00:00Z',
            message=dict(
                id='msg_shared_1', model='claude-sonnet-5-5',
                usage=dict(input_tokens=100, output_tokens=80, cache_creation_input_tokens=0,
                           cache_read_input_tokens=200, server_tool_use=dict(web_search_requests=2)),
                content='Answer A (forked)',
            ),
        )
        p1 = self._write_jsonl('a.jsonl', [row_a])
        p2 = self._write_jsonl('b.jsonl', [row_b])
        cm = CodingMetrics(2026)
        cm.scan(p1, 'claude', timestamp)
        cm.scan(p2, 'claude', timestamp)
        res = cm.result()
        usage = res['usage_by_source']['claude']
        self.assertEqual(usage['messages_with_usage'], 1)
        self.assertEqual(usage['output'], 80)
        self.assertEqual(usage['observed_token_volume'], 380)
        self.assertEqual(res['events_by_source']['claude']['server_web_searches'], 2)

    def test_codex_exec_noninteractive_runs_excluded_from_foreground(self):
        exec_by_originator = self._write_jsonl('exec1.jsonl', [
            dict(type='session_meta', timestamp='2026-06-11T10:00:00Z',
                 payload=dict(id='s-exec-1', cwd='/proj', originator='codex_exec', source='cli')),
            dict(type='event_msg', timestamp='2026-06-11T10:00:01Z',
                 payload=dict(type='user_message', message='Scripted prompt one')),
            dict(type='response_item', timestamp='2026-06-11T10:00:02Z',
                 payload=dict(type='function_call', call_id='c1', name='shell')),
        ])
        exec_by_source = self._write_jsonl('exec2.jsonl', [
            dict(type='session_meta', timestamp='2026-06-11T11:00:00Z',
                 payload=dict(id='s-exec-2', cwd='/proj', source='exec')),
            dict(type='event_msg', timestamp='2026-06-11T11:00:01Z',
                 payload=dict(type='user_message', message='Scripted prompt two')),
        ])
        interactive = self._write_jsonl('interactive.jsonl', [
            dict(type='session_meta', timestamp='2026-06-11T12:00:00Z',
                 payload=dict(id='s-real', cwd='/proj', originator='codex_cli_rs', source='cli')),
            dict(type='event_msg', timestamp='2026-06-11T12:00:01Z',
                 payload=dict(type='user_message', message='Real human prompt')),
        ])
        issues = Counter()
        rows = (list(parse(exec_by_originator, 'codex', issues))
                + list(parse(exec_by_source, 'codex', issues))
                + list(parse(interactive, 'codex', issues)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], 's-real')

        cm = CodingMetrics(2026)
        cm.scan(exec_by_originator, 'codex', timestamp)
        cm.scan(interactive, 'codex', timestamp)
        res = cm.result()
        self.assertNotIn('codex', res['events_by_source'])
        self.assertEqual(res['subagents_by_source']['codex']['files_scanned'], 1)

    def test_bare_secret_redaction_signatures(self):
        samples = [
            'use github_pat_1234567890abcdefghijklmno here',
            'slack xoxb-1234567890-abcdef123456',
            'aws AKIAIOSFODNN7EXAMPLE key',
            'jwt eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U',
            'anthropic sk-ant-api03-1234567890abcdef',
        ]
        for s in samples:
            redacted = clean(s)
            self.assertIn('[REDACTED]', redacted, msg=f'Failed to redact: {s}')
            self.assertNotIn('AKIAIOSFODNN7EXAMPLE', redacted)
            self.assertNotIn('github_pat_', redacted)
            self.assertNotIn('xoxb-', redacted)
            self.assertNotIn('eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9', redacted)

    def test_comma_separated_claude_config_dir(self):
        p1 = self.root / 'prof1'
        p2 = self.root / 'prof2'
        (p1 / 'projects').mkdir(parents=True)
        (p2 / 'projects').mkdir(parents=True)
        env = {'CLAUDE_CONFIG_DIR': f' {p1} , {p2} , '}
        found = list(discover(self.root / 'empty_home', env, Counter(), set(), []))
        roots = {r for src, r in found if src == 'claude'}
        self.assertIn(p1.resolve(), roots)
        self.assertIn(p2.resolve(), roots)

    def test_share_metrics_prompt_word_totals(self):
        m = Metrics()
        t0 = dt.datetime(2026, 6, 1, 10, 0, tzinfo=dt.timezone.utc)
        m.add('claude', 's1', t0, 'hello world')
        m.add('claude', 's1', t0 + dt.timedelta(minutes=1), 'one two three four')
        res = m.result()
        self.assertEqual(res['total_prompt_words'], 6)
        self.assertEqual(res['average_prompt_words'], 3.0)
        self.assertEqual(res['longest_prompt_words'], 4)

    def test_claude_settings_retention_and_t3_cache_supplementary(self):
        cl = self.root / '.claude'
        cl.mkdir()
        (cl / 'settings.json').write_text(json.dumps({'cleanupPeriodDays': 14}), encoding='utf-8')
        (cl / 'history.jsonl').write_text(
            json.dumps(dict(timestamp=1770000000000, sessionId='old-s', display='hi')) + '\n',
            encoding='utf-8',
        )
        t3 = self.root / '.t3'
        ud = t3 / 'userdata'
        ud.mkdir(parents=True)
        # Put v1 and v2; v2 should win and raw file paths must never leak.
        (ud / 'usage-scan-cache-v1.json').write_text(json.dumps({'models': [], 'files': {}}), encoding='utf-8')
        t3_payload = {
            'models': ['claude-sonnet-5-5'],
            'files': {
                '/Users/PRIVATE_USER/.claude/projects/p/old.jsonl': {
                    'p': 'claude',
                    'r': [[1772000000000, 0, 0, 100, 50, 0, 40, 0, 'msg_1:req_1']],
                }
            },
        }
        (ud / 'usage-scan-cache-v2.json').write_text(json.dumps(t3_payload), encoding='utf-8')

        issues = Counter()
        rows = supplementary([dict(source='claude', root=str(cl))], 2026, issues, t3_home=t3)
        self.assertNotIn('PRIVATE_USER', json.dumps(rows))

        cl_surfaces = {s['kind']: s for s in rows[0]['surfaces']}
        self.assertEqual(cl_surfaces['retention_settings']['cleanup_period_days'], 14)

        t3_row = next(r for r in rows if r['source'] == 't3-cache')
        t3_surf = t3_row['surfaces'][0]
        self.assertEqual(t3_surf['status'], 'ok')
        self.assertEqual(t3_surf['cache_version'], 2)
        self.assertEqual(t3_surf['sources']['claude']['files'], 1)
        self.assertEqual(t3_surf['sources']['claude']['records'], 1)

        diag = coverage_diagnostics(
            {'claude': {'first': '2026-06-01T00:00:00+00:00', 'last': '2026-06-10T00:00:00+00:00'}},
            rows,
            {'2026-06-01'},
        )
        self.assertEqual(diag['claude_retention_days'], 14)
        self.assertTrue(diag['claude_transcripts_swept']['swept'])
        self.assertEqual(diag['claude_transcripts_swept']['retention_days'], 14)
        self.assertTrue(diag['claude_transcripts_swept']['retention_configured'])
        self.assertIn('cleanupPeriodDays=14', diag['claude_transcripts_swept']['note'])


if __name__ == '__main__':
    unittest.main()
