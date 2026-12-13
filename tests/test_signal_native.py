"""Synthetic-native tests; never access user archives or execute recorded tool calls."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from coding_metrics import CodingMetrics
from collect import parse, timestamp
from signal_native import COMMANDS, MODELS, SignalNative, _timing, patch_lines, shell_labels
from signal_price import RATES
from signal_metrics import verified_signal
from stats_snapshot import FIELD

START = datetime(2026, 2, 1, 21, 58, tzinfo=timezone.utc)
OFFSET = timezone(timedelta(hours=5))
CANARY = 'FIXTURE_PRIVATE_CANARY'


def when(seconds):
    return START + timedelta(seconds=seconds)


def c(seconds, kind, **fields):
    return dict(timestamp=when(seconds).isoformat(), type=kind, sessionId='claude-fixture',
                uuid=str(seconds), **fields)


def d(seconds, kind, **payload):
    return dict(timestamp=when(seconds).isoformat(), type=kind, payload=payload)


def a(seconds, kind, **fields):
    return dict(created_at=when(seconds).isoformat(), type=kind, step_index=seconds, **fields)


def use(tool_id, name, **args):
    return dict(type='tool_use', id=tool_id, name=name, input=args)


def cr(seconds, tool_id, **result):
    return c(seconds, 'user', message={'content': [dict(type='tool_result', tool_use_id=tool_id)]},
             toolUseResult=result)


def claude_model(seconds, *content, **fields):
    message = dict(id=f'c-msg-{seconds}', model='claude-sonnet-5-5', content=list(content))
    return c(seconds, 'assistant', message=message, **fields)


SUCCESS = "Success. Updated the following files:\nA (private target)\n"
PATCH = f"""*** Begin Patch
*** Add File: /private/{CANARY}
+line one
+
*** Update File: /private/{CANARY}
@@
-removed
+added
 context
*** End Patch"""


class NativeSignalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.coding = CodingMetrics(2026, signal=True)
        self.legacy = CodingMetrics(2026)
        self.prompts = defaultdict(list)

    def scan(self, src, rows, copy=False, name='fixture'):
        leaf = (self.root / name / '.system_generated' / 'logs' / 'transcript_full.jsonl' if src == 'antigravity'
                else self.root / ('archive-copy' if copy else 'live') / f'{name}.jsonl')
        leaf.parent.mkdir(exist_ok=True, parents=True)
        leaf.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf8')
        self.coding.scan(leaf, src, timestamp)
        self.legacy.scan(leaf, src, timestamp)
        for source, sid, stamp, role, _, _ in parse(leaf, src, Counter()):
            if role == 'user' and stamp.year == 2026:
                self.prompts[source, sid].append(stamp)

    def result(self):
        self.assertEqual(self.legacy.result(), self.coding.result())
        return self.coding.native.result(self.prompts, OFFSET)

    def test_legacy_and_opt_in_native_cli_have_the_same_counts_even_with_evidence(self):
        # A session containing only telemetry belongs to the legacy coverage,
        # not to the XP, price or badge cohort.
        home = self.root / 'profile'
        folder = home / 'projects' / 'mock'
        folder.mkdir(parents=True)
        human = c(0, 'user', message={'content': 'Look into this sample please'})
        reply = claude_model(2, use('b1', 'Bash', command=f'git diff {CANARY}'),
                             use(0, 'Bash', command='npm test'))
        reply['message']['usage'] = dict(input_tokens=42, output_tokens=5)
        orphan = claude_model(3, use('unmatched', 'Write'))
        orphan['sessionId'] = 'no-human'
        orphan['message']['usage'] = dict(input_tokens=600, output_tokens=7)
        for key, rows in (('a',[human, reply]), ('b',[orphan])):
            (folder/f'{key}.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        def run(name, *flags):
            out = self.root/name
            subprocess.run([sys.executable, '-B', str(ROOT/'scripts/collect.py'), '--no-defaults',
                            '--year', '2026', '--claude-home', str(home), '--out', str(out), *flags],
                           capture_output=True, check=True)
            return json.loads((out/'stats.json').read_text(encoding='utf-8'))
        plain = run('plain')
        with_zone = run('native', '--timezone=+05:00')
        self.assertEqual(with_zone, run('evidence', '--timezone=+05:00', '--evidence'))
        r = verified_signal(with_zone)['rpg']
        self.assertEqual(r['agents']['claude']['observed_input'], 42)
        self.assertEqual(r['agents']['claude']['commands'], {'git diff':1})
        self.assertEqual(plain['coding_metrics']['usage_by_source']['claude']['fresh_input'], 642)
        self.assertNotIn(CANARY, json.dumps(with_zone))
        extra = with_zone.pop('atlas')
        self.assertEqual(extra['activity']['union_ms'], 2000)
        self.assertEqual(extra['code']['changes'], 0)
        self.assertIsNone(extra['receipt'])
        del with_zone['signal'], with_zone[FIELD], plain[FIELD]
        self.assertEqual(with_zone, plain)

    def test_terminal_labels_are_fixed_bounded_and_do_not_copy_arguments(self):
        cmd = f'API_KEY={CANARY} sudo -u private timeout 20s git status -- {CANARY} | rg "x|y"; npm run {CANARY}'
        self.assertEqual(shell_labels(cmd), ('git status', 'rg', 'npm run'))
        self.assertEqual(shell_labels(r'Get-Content "C:\Users\private\tokens" && python.exe thing.py'), ('Get-Content', 'python'))
        self.assertEqual(shell_labels(f'unknown_{CANARY}'), ('other',))
        self.assertEqual(shell_labels(f'git {CANARY}'), ('git',))
        self.assertEqual(shell_labels(f'echo $({CANARY})'), ('other',))
        self.assertEqual(shell_labels(f'echo ok # {CANARY} | cat'), ('echo',))
        self.assertEqual(shell_labels(f'git status\n{CANARY}'), ('git status',))
        self.assertEqual(shell_labels(None), ())
        self.assertEqual(shell_labels('    '), ())
        self.assertNotIn(CANARY, str(COMMANDS))

    def test_codex_patch_needs_complete_envelope_and_does_not_count_targets(self):
        self.assertEqual(patch_lines(PATCH), (3, 1, 1))
        self.assertEqual(patch_lines(PATCH.replace('*** End Patch', '')), (0, 0, 0))
        self.assertEqual(patch_lines(PATCH + '\nother'), (0, 0, 0))
        self.assertEqual(patch_lines('--- a\n+++ b\n+line'), (0, 0, 0))
        self.assertEqual(patch_lines('*** Begin Patch\n*** Delete File: gone\n*** End Patch'), (0, 0, 0))

    def test_claude_whole_turn_artifacts_toolkit_plan_abort_and_mirror(self):
        human = c(0, 'user', entrypoint='cli', permissionMode='plan',
                  message={'content': [{'type': 'text', 'text': 'A genuine question'}, {'type': 'image', 'source': CANARY}]})
        tool_row = claude_model(10, use('shell-1', 'Bash', command=f'git diff {CANARY}'),
                                use('edit-1', 'Edit'), use('write-1', 'Write'), use('task-1', 'Agent'),
                                use('skill-1', 'Skill', skill=f'{CANARY}:hidden'),
                                use('skill-2', 'Skill', skill=f'{CANARY}:hidden'),
                                use('cron-1', 'CronCreate'), thinkingDurationMs=2000, effort='high')
        rows = [human, tool_row, tool_row,
                cr(20, 'edit-1', structuredPatch=[{'lines': ['-before', '+after', ' context', '+also'] }]),
                cr(21, 'write-1', type='create', content=f'{CANARY}\nline two\n'),
                cr(22, 'cron-1', id=CANARY),
                c(40, 'system', subtype='compact_boundary'),
                c(60, 'user', message={'content': '[Request interrupted by user for tool use]'}),
                claude_model(70, use('stray-1', 'Read')),
                c(80, 'user', message={'content': 'One more request'}),
                claude_model(81, use('open-1', 'Bash', command=f'grep {CANARY}'))]
        self.scan('claude', rows)
        self.scan('claude', rows, copy=True)
        per, daily, sessions = self.result()
        cl = per['claude']
        self.assertEqual(cl['categories'], {'Edit': 1, 'Other': 1, 'Read': 1, 'Shell': 2, 'Skill': 2, 'Subagent': 1, 'Write': 1})
        self.assertEqual(cl['autopilot'], 7)
        self.assertEqual(cl['tools'], 9)
        self.assertEqual(cl['bash'], 2)
        self.assertEqual(cl['commands'], {'git diff': 1, 'grep': 1})
        self.assertEqual(tuple(cl[k] for k in ('added','removed','new_files','images')), (4, 1, 1, 1))
        self.assertEqual(tuple(cl[k] for k in ('subagents','compactions','interrupts','plans')), (1, 1, 1, 1))
        self.assertEqual(tuple(cl[k] for k in ('skills','skill_runs','plugins','scheduled')), (1, 2, 1, 1))
        self.assertEqual(cl['models'], {'claude-sonnet-5-5': 3})
        self.assertEqual(cl['surfaces'], {'Terminal': 1})
        self.assertEqual(cl['effort'], {'high': 1})
        self.assertEqual(tuple(cl[k] for k in ('think_ms','work_ms','longest_turn_ms')), (2000, 61000, 60000))
        self.assertEqual((cl['wild_tools'], cl['wild_ms'], cl['longest_session_ms']), (9, 61000, 61000))
        self.assertEqual(dict(daily), {when(0).astimezone(OFFSET).date(): 9})
        self.assertEqual(sum(sessions.values()), 9)
        self.assertNotIn(CANARY, json.dumps(per))
        self.assertEqual(per['codex'], {})
        self.assertEqual(per['antigravity'], {})

    def test_codex_native_foreground_images_effort_patches_and_child_dedupe(self):
        crows = [d(0, 'session_meta', id='codex-parent', source='vscode'),
                 d(1, 'response_item', type='message', role='user',
                   content=[{'type':'input_text','text':'Question'}, {'type':'input_image','url':CANARY}]),
                 d(2, 'event_msg', type='user_message', message='Question', images=[CANARY]),
                 d(3, 'turn_context', turn_id='turn1', model='gpt-6.3-astra', effort='xhigh',
                   collaboration_mode={'mode':'plan'}),
                 d(4, 'response_item', type='function_call', call_id='cmd', name='exec_command',
                   arguments=json.dumps({'cmd': f'rg {CANARY}'})),
                 d(5, 'response_item', type='custom_tool_call', call_id='ok', name='apply_patch', input=PATCH),
                 d(6, 'response_item', type='custom_tool_call_output', call_id='ok', output=SUCCESS),
                 d(7, 'response_item', type='function_call', call_id='spawn', name='spawn_agent',
                   arguments=json.dumps({'message':CANARY})),
                 d(8, 'compacted'),
                 d(9, 'event_msg', type='turn_aborted', turn_id='turn1'),
                 d(10, 'event_msg', type='user_message', message='Question two')]
        self.scan('codex', crows, name='codex-parent')
        self.scan('codex', crows, copy=True, name='codex-mirror')
        for child in ('child1', 'child2', 'child2'):
            self.scan('codex', [d(8, 'session_meta', id=child,
                                  source={'subagent': {'thread_spawn': {'parent_thread_id':'codex-parent'}}}),
                                d(9, 'response_item', type='function_call', name='exec_command',
                                  call_id='excluded-child-tool', arguments='{"cmd":"python"}')], name=child)
        co = self.result()[0]['codex']
        self.assertEqual(co['autopilot'], 3)
        self.assertEqual(co['tools'], 3)
        self.assertEqual(tuple(co[k] for k in ('subagents','compactions','interrupts','plans')), (2,1,1,1))
        self.assertEqual(tuple(co[k] for k in ('added','removed','new_files','images')), (3,1,1,1))
        self.assertEqual(co['models'], {'gpt-6.3-astra': 1})
        self.assertEqual(co['surfaces'], {'IDE': 1})
        self.assertEqual(co['effort'], {'xhigh': 1})
        self.assertEqual(co['commands'], {'rg': 1})
        self.assertNotIn(CANARY, json.dumps(co))

    def test_antigravity_native_arrays_count_explicit_counts_only(self):
        rows = [a(0, 'USER_INPUT', source='USER_EXPLICIT', content='Do one thing',
                  attachments=[{'mime_type':'image/png', 'path':CANARY}]),
                a(1, 'USER_INPUT', source='SYSTEM', content=CANARY),
                a(7, 'PLANNER_RESPONSE', source='MODEL', model='gemini-3-pro-preview', surface='antigravity-ide',
                  tool_calls=[{'name':'run_command','args':{'CommandLine': f'pnpm test {CANARY}'}},
                              {'name':'write_to_file','id':'good','result':{'success':True, 'added_lines':12,
                                                                           'new_files':1, 'content':CANARY}},
                              {'name':'replace_file_content','id':'failed','result':{'success':False, 'added_lines':99}},
                              {'name':'invoke_skill','args':{'SkillName':CANARY}}, {'name':'invoke_subagent'}]),
                a(10, 'TOOL_RESULT', source='TOOL', call_id='good', result={'success':True, 'added_lines':12, 'new_files':1}),
                a(20, 'USER_INPUT', source='USER_EXPLICIT', content='Check result')]
        self.scan('antigravity', rows)
        ag = self.result()[0]['antigravity']
        self.assertEqual(tuple(ag[k] for k in ('tools','autopilot','added','new_files','images','skills','subagents')),
                         (5,5,12,1,1,1,1))
        self.assertEqual(ag['commands'], {'pnpm test':1})
        self.assertEqual(ag['surfaces'], {'IDE':1})
        self.assertEqual(ag['work_ms'], 10000)
        self.assertNotIn('compactions', ag)
        self.assertNotIn('think_ms', ag)
        self.assertNotIn('scheduled', ag)
        self.assertNotIn('removed', ag)
        self.assertNotIn(CANARY, json.dumps(ag))

    def test_antigravity_call_id_disagreement_does_not_duplicate_a_planner_slot(self):
        metrics = SignalNative(2026)
        for marker in ('first-id', 'second-id'):
            row = a(1, 'PLANNER_RESPONSE', source='MODEL',
                    tool_calls=[{'name':'write_file','id':marker}])
            metrics.feed('antigravity', 'session', when(1), row, {})
            response = a(2, 'TOOL_RESULT', source='TOOL', call_id=marker,
                         result={'success':True, 'added_lines': 5})
            metrics.feed('antigravity', 'session', when(2), response, {})
        per, daily, _ = metrics.result({('antigravity','session'):[when(0),when(3)]}, OFFSET)
        self.assertEqual(per['antigravity']['tools'], 1)
        self.assertEqual(per['antigravity']['autopilot'], 1)
        self.assertEqual(per['antigravity']['added'], 5)
        self.assertEqual(sum(daily.values()), 1)

    def test_contradictory_patch_results_and_attempts_only_do_not_count_lines(self):
        self.scan('claude', [c(0,'user',message={'content':'Prompt'}),
                             claude_model(1, use('bad1','Edit'), use('bad2','Write'), use('missing','Write')),
                             cr(2,'bad1',structuredPatch=[{'lines':['-old','+new']}]),
                             cr(3,'bad1',structuredPatch=[{'lines':['-old','+new','+another']}]),
                             c(4,'user',message={'content':[dict(type='tool_result', tool_use_id='bad2', is_error=True)]}),
                             cr(5,'bad2',type='create',content='Attempt'),
                             c(6,'user',message={'content':'Next prompt'})])
        rows = [d(0,'session_meta',id='codes'),
                d(1,'event_msg',type='user_message',message='Prompt'),
                d(2,'response_item',type='custom_tool_call',name='apply_patch',call_id='bad1',input=PATCH),
                d(3,'response_item',type='custom_tool_call_output',call_id='bad1',output=SUCCESS),
                d(4,'response_item',type='custom_tool_call_output',call_id='bad1',output='Process exited with code 1'),
                d(5,'response_item',type='custom_tool_call',name='apply_patch',call_id='bad2',input=PATCH),
                d(6,'response_item',type='custom_tool_call',name='apply_patch',call_id='bad2',input=PATCH.replace('+line one\n','')),
                d(7,'response_item',type='custom_tool_call_output',call_id='bad2',output=SUCCESS)]
        self.scan('codex', rows)
        self.scan('antigravity', [a(0,'USER_INPUT',source='USER_EXPLICIT',content='Prompt'),
                                  a(2,'PLANNER_RESPONSE',source='MODEL',tool_calls=[{'name':'write_file','id':'bad',
                                     'result':{'success':True,'added_lines':1}}]),
                                  a(3,'TOOL_RESULT',source='TOOL',call_id='bad',result={'success':False})])
        for agent, values in self.result()[0].items():
            with self.subTest(agent=agent):
                self.assertGreater(values['tools'], 0)
                for key in ('added','removed','new_files'):
                    self.assertNotIn(key, values)

    def test_timing_uses_closed_turn_calls_work_includes_open_and_stops_before_strays(self):
        calls = Counter({when(0): 9, when(600): 1, when(1201): 2, when(1203): 99,
                         when(1300): 9, when(1301): 88})
        ticks = {when(600), when(1202), when(1302)}
        # 0..600 exactly, 600..1201 skipped, 1201..1202 included, abort at 1202.
        # Last open turn: 1300..1301..1302 contributes only work, not the record.
        self.assertEqual(_timing([when(0), when(1300)], calls, ticks, [when(1202)]),
                         (3, 603000, 601000))

    def test_model_allowlist_applies_to_legacy_and_new_outputs(self):
        self.assertLessEqual(set(RATES), MODELS)
        rows = [c(0,'user',message={'content':'Prompt'}),
                c(1,'assistant',message={'model':f'C:/{CANARY}','content':'Response'}),
                c(2,'assistant',message={'model':f'sk-{CANARY}','content':'Response'}),
                claude_model(3, {'type':'text','text':'Response'})]
        self.scan('claude', rows)
        per = self.result()[0]
        self.assertEqual(per['claude']['models'], {'claude-sonnet-5-5':1})
        self.assertEqual(self.legacy.result()['observed_models_by_source'], {'claude':['claude-sonnet-5-5']})
        self.assertNotIn(CANARY, json.dumps(self.coding.result()))

    def test_only_canonical_sessions_and_local_tool_dates(self):
        metrics = SignalNative(2026)
        for sid in ('in-cohort','no-prompt'):
            row = d(5,'response_item',type='function_call',name='exec_command',call_id='call',
                    arguments='{"cmd":"git status"}')
            metrics.feed('codex',sid,when(5),row,row['payload'])
        per, days, sessions = metrics.result({('codex','in-cohort'):[when(1)]}, OFFSET)
        day = when(5).astimezone(OFFSET).date()
        self.assertEqual(day.day, 2)
        self.assertEqual(per['codex']['tools'], 1)
        self.assertNotIn('autopilot', per['codex'])
        self.assertEqual(days, {day:1})
        self.assertEqual(sessions, {('codex','in-cohort',day):1})
        self.assertEqual(metrics.result({},OFFSET), ({'claude':{}, 'codex':{}, 'antigravity':{}}, {}, {}))

    def test_soft_skill_reads_across_codex_antigravity_and_claude_exclude_edited_skills(self):
        ag_rows = [
            a(0, 'USER_INPUT', source='USER_EXPLICIT', content='Run deep dive'),
            a(2, 'PLANNER_RESPONSE', source='MODEL', model='gemini-3-pro-preview', tool_calls=[
                {'name': 'read_file', 'args': {'Path': r'C:\Users\me\.agents\skills\deep-dive\SKILL.md'}},
                {'name': 'read_file', 'args': {'Path': r'C:\Users\me\.agents\skills\deep-dive\SKILL.md', 'StartLine': 201}},
                {'name': 'view_file', 'args': {'AbsolutePath': r'C:\Users\me\.gemini\config\plugins\c7\skills\context7-mcp\SKILL.md'}},
                {'name': 'read_file', 'args': {'Path': r'C:\Users\me\.agents\skills\authoring\SKILL.md'}},
                {'name': 'edit_file', 'args': {'Path': r'C:\Users\me\.agents\skills\authoring\SKILL.md'}},
                {'name': 'read_file', 'args': {'Path': r'E:\VC\wraipped\SKILL.md'}},
            ]),
        ]
        codex_rows = [
            d(0, 'event_msg', type='user_message', message='Use lplan'),
            d(2, 'response_item', type='function_call', call_id='c1', name='read_file',
              arguments=json.dumps({'path': '/home/u/.codex/skills/lplan/SKILL.md'})),
            d(3, 'response_item', type='function_call', call_id='c2', name='exec_command',
              arguments=json.dumps({'cmd': 'cat ~/.agents/skills/generative_ui/SKILL.md'})),
            d(4, 'response_item', type='function_call', call_id='c3', name='exec_command',
              arguments=json.dumps({'cmd': r'Get-Content "C:\Users\u\.agents\skills\deep-dive\SKILL.md"'})),
            d(5, 'response_item', type='function_call', call_id='c4', name='exec_command',
              arguments=json.dumps({'cmd': 'sed -i s/a/b/ ~/.agents/skills/sed-edit/SKILL.md'})),
            d(6, 'response_item', type='function_call', call_id='c5', name='exec_command',
              arguments=json.dumps({'cmd': 'cat ~/.agents/skills/missing-skill/SKILL.md'})),
            d(7, 'response_item', type='function_call_output', call_id='c5', output={'exit_code': 1, 'output': 'not found'}),
            d(8, 'response_item', type='function_call', call_id='c6', name='read_file',
              arguments=json.dumps({'path': 'skills/patched-skill/SKILL.md'})),
            d(9, 'response_item', type='custom_tool_call', call_id='c7', name='apply_patch',
              input='*** Begin Patch\n*** Update File: skills/patched-skill/SKILL.md\n@@\n-a\n+b\n*** End Patch'),
        ]
        self.scan('antigravity', ag_rows, name='ag-soft')
        self.scan('codex', codex_rows, name='cx-soft')
        per = self.result()[0]
        self.assertEqual((per['antigravity']['skills'], per['antigravity']['skill_runs']), (2, 2))
        self.assertEqual((per['codex']['skills'], per['codex']['skill_runs']), (3, 3))


if __name__ == '__main__':
    unittest.main()
