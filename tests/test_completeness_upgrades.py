"""Tests for completeness upgrades: subagent resources, UUID dedup, swept detector, model retention, clean(), claude.ai export."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from collect import clean, timestamp
from coding_metrics import CodingMetrics
from signal_native import valid_model_id
from source_inventory import supplementary, coverage_diagnostics


class CompletenessUpgradesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def write_jsonl(self, rel, rows):
        return self.write(rel, ''.join(json.dumps(r) + '\n' for r in rows))

    def test_clean_allows_mid_message_tag_mentions_and_blocks_prefix_wrappers(self):
        self.assertEqual(clean('<system-reminder>hidden</system-reminder>'), '')
        self.assertEqual(clean('  <environment_context>cwd</environment_context>'), '')
        self.assertEqual(clean('# AGENTS.md\nrule'), '')
        self.assertEqual(clean('Why does Claude emit <system-reminder> blocks here?'),
                         'Why does Claude emit <system-reminder> blocks here?')
        self.assertEqual(clean('Please check # AGENTS.md in this repo'),
                         'Please check # AGENTS.md in this repo')

    def test_valid_model_id_keeps_new_vendor_models_and_rejects_paths_and_secrets(self):
        self.assertTrue(valid_model_id('claude-opus-4-9'))
        self.assertTrue(valid_model_id('gpt-5.4-pro'))
        self.assertTrue(valid_model_id('gemini-4-pro-preview'))
        self.assertTrue(valid_model_id('deepseek-r1-0528'))
        self.assertFalse(valid_model_id('<synthetic>'))
        self.assertFalse(valid_model_id('C:/Users/secret/model'))
        self.assertFalse(valid_model_id('sk-1234567890abcdef'))
        self.assertFalse(valid_model_id('claude-sk-leak'))
        self.assertFalse(valid_model_id('custom-private-internal'))

    def test_claude_uuid_dedup_prevents_forked_session_double_count(self):
        shared_u = {
            'type': 'user', 'sessionId': 'sess-1', 'uuid': 'u-shared-1',
            'timestamp': '2026-06-10T10:00:00Z',
            'message': {'content': 'Original prompt before fork'},
        }
        shared_a = {
            'type': 'assistant', 'sessionId': 'sess-1', 'uuid': 'a-shared-1',
            'timestamp': '2026-06-10T10:00:05Z',
            'message': {'id': 'm-1', 'model': 'claude-opus-4-9', 'content': 'Answer',
                        'usage': {'input_tokens': 100, 'output_tokens': 50,
                                  'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 0}},
        }
        forked_u = {**shared_u, 'sessionId': 'sess-2'}
        forked_a = {**shared_a, 'sessionId': 'sess-2'}
        extra_u = {
            'type': 'user', 'sessionId': 'sess-2', 'uuid': 'u-fork-only',
            'timestamp': '2026-06-10T10:01:00Z',
            'message': {'content': 'Follow-up after fork'},
        }
        self.write_jsonl('.claude/projects/p/s1.jsonl', [shared_u, shared_a])
        self.write_jsonl('.claude/projects/p/s2.jsonl', [forked_u, forked_a, extra_u])
        out = self.root / 'out'
        subprocess.run([sys.executable, str(ROOT / 'scripts/collect.py'), '--year', '2026',
                        '--no-defaults', '--claude-home', str(self.root / '.claude'),
                        '--out', str(out)], check=True, capture_output=True)
        stats = json.loads((out / 'stats.json').read_text(encoding='utf-8'))
        self.assertEqual(stats['user_turns'], 2)
        self.assertEqual(stats['coding_metrics']['usage_by_source']['claude']['observed_token_volume'], 150)
        self.assertEqual(stats['coding_metrics']['observed_models_by_source']['claude'], ['claude-opus-4-9'])
        self.assertGreaterEqual(stats['issues']['duplicate'], 1)

    def test_subagent_resources_tracked_separately_for_claude_and_codex(self):
        # Claude foreground + sidechain + subagents/*.jsonl
        fg_u = {'type': 'user', 'sessionId': 'c1', 'uuid': 'fg-u1', 'timestamp': '2026-06-10T10:00:00Z',
                'message': {'content': 'Run subagent'}}
        fg_a = {'type': 'assistant', 'sessionId': 'c1', 'uuid': 'fg-a1', 'timestamp': '2026-06-10T10:00:05Z',
                'message': {'id': 'm-fg', 'model': 'claude-sonnet-5-5', 'content': 'Done',
                            'usage': {'input_tokens': 10, 'output_tokens': 20,
                                      'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 0}}}
        sub_a = {'type': 'assistant', 'sessionId': 'c1', 'uuid': 'sub-a1', 'isSidechain': True,
                 'timestamp': '2026-06-10T10:00:02Z',
                 'message': {'id': 'm-sub-1', 'model': 'claude-opus-5-5', 'content': 'Sub',
                             'usage': {'input_tokens': 1000, 'output_tokens': 500,
                                       'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 2000,
                                       'server_tool_use': {'web_search_requests': 3}}}}
        sub_edit = {'type': 'user', 'sessionId': 'c1', 'uuid': 'sub-e1', 'isSidechain': True,
                    'timestamp': '2026-06-10T10:00:03Z',
                    'message': {'content': [{'type': 'tool_result', 'tool_use_id': 't-sub-1', 'is_error': False}]},
                    'toolUseResult': {'type': 'create', 'filePath': 'app.py', 'content': 'a\nb\nc\n'}}
        self.write_jsonl('.claude/projects/p/s1.jsonl', [fg_u, fg_a])
        self.write_jsonl('.claude/projects/p/s1/subagents/agent-1.jsonl', [sub_a, sub_edit])

        # Codex child rollout with tokens and apply_patch
        codex_child = [
            {'type': 'session_meta', 'timestamp': '2026-06-10T11:00:00Z',
             'payload': {'id': 'child-1', 'parent_thread_id': 'parent-1', 'source': {'subagent': True}}},
            {'type': 'turn_context', 'timestamp': '2026-06-10T11:00:01Z',
             'payload': {'model': 'gpt-5.4-mini'}},
            {'type': 'event_msg', 'timestamp': '2026-06-10T11:00:01Z',
             'payload': {'type': 'token_count', 'info': {'total_token_usage': {'input_tokens': 100, 'output_tokens': 20, 'total_tokens': 120}}}},
            {'type': 'event_msg', 'timestamp': '2026-06-10T11:00:05Z',
             'payload': {'type': 'token_count', 'info': {'total_token_usage': {'input_tokens': 600, 'output_tokens': 120, 'total_tokens': 720}}}},
            {'type': 'response_item', 'timestamp': '2026-06-10T11:00:06Z',
             'payload': {'type': 'custom_tool_call', 'call_id': 'p1', 'name': 'apply_patch',
                         'input': '*** Begin Patch\n*** Add File: x.py\n+line1\n+line2\n*** End Patch'}},
            {'type': 'response_item', 'timestamp': '2026-06-10T11:00:07Z',
             'payload': {'type': 'custom_tool_call_output', 'call_id': 'p1',
                         'output': 'Success. Updated the following files:\nA x.py'}},
        ]
        self.write_jsonl('.codex/sessions/child.jsonl', codex_child)

        out = self.root / 'out'
        subprocess.run([sys.executable, str(ROOT / 'scripts/collect.py'), '--year', '2026',
                        '--no-defaults', '--claude-home', str(self.root / '.claude'),
                        '--codex-home', str(self.root / '.codex'),
                        '--out', str(out)], check=True, capture_output=True)
        stats = json.loads((out / 'stats.json').read_text(encoding='utf-8'))
        # Foreground remains strictly foreground
        self.assertEqual(stats['user_turns'], 1)
        self.assertEqual(stats['coding_metrics']['usage_by_source']['claude']['observed_token_volume'], 30)
        # Subagents captured separately
        subs = stats['coding_metrics']['subagents_by_source']
        self.assertEqual(subs['claude']['usage']['observed_token_volume'], 3500)
        self.assertEqual(subs['claude']['edits'], {'changes': 1, 'added': 3, 'removed': 0, 'new_files': 1})
        self.assertEqual(subs['claude']['server_web_searches'], 3)
        self.assertGreater(subs['claude']['estimated_usd_micros'], 0)
        self.assertEqual(subs['codex']['usage']['observed_token_delta'], 600)
        self.assertEqual(subs['codex']['edits'], {'changes': 1, 'added': 2, 'removed': 0, 'new_files': 1})
        self.assertEqual(subs['codex']['models'], ['gpt-5.4-mini'])

    def test_swept_transcripts_detector_and_claude_json_best_config(self):
        cl = self.root / '.claude'
        cl.mkdir()
        # Both ~/.claude.json (higher startups) and ~/.claude/.claude.json exist
        self.write('.claude.json', json.dumps({'numStartups': 50, 'firstStartTime': '2025-11-01T08:00:00Z'}))
        self.write('.claude/.claude.json', json.dumps({'numStartups': 3, 'firstStartTime': '2026-05-01T08:00:00Z'}))
        self.write('.claude/stats-cache.json', json.dumps({
            'firstSessionDate': '2025-10-15',
            'lastComputedDate': '2026-06-10',
            'dailyActivity': [{'date': '2026-01-10', 'messageCount': 12, 'sessionCount': 1, 'toolCallCount': 5}],
        }))
        rows = supplementary([{'source': 'claude', 'root': str(cl)}], 2026, Counter())
        surfaces = {s['kind']: s for s in rows[0]['surfaces']}
        self.assertEqual(surfaces['application_counters']['counters']['startups'], 50)
        self.assertEqual(surfaces['application_counters']['first_start_date'], '2025-11-01')
        self.assertEqual(surfaces['daily_cache']['first_session_date'], '2025-10-15')

        diag = coverage_diagnostics({'claude': {'first': '2026-06-01T10:00:00+00:00', 'last': '2026-06-10T10:00:00+00:00'}},
                                    rows, {'2026-06-01'})
        self.assertTrue(diag['claude_transcripts_swept']['swept'])
        self.assertEqual(diag['claude_transcripts_swept']['supplementary_first'], '2026-01-10')
        self.assertGreater(diag['claude_transcripts_swept']['gap_days'], 100)
        self.assertEqual(diag['earliest_known_dates']['claude'], '2025-10-15')
        self.assertEqual(diag['supplementary_only_dates']['claude']['dates'], ['2026-01-10'])

    def test_claude_web_export_zip_opt_in(self):
        zpath = self.root / 'claude-export.zip'
        convs = [{
            'uuid': 'conv-1',
            'created_at': '2026-04-05T12:00:00Z',
            'chat_messages': [
                {'uuid': 'm1', 'sender': 'human', 'text': 'Help me plan a trip', 'created_at': '2026-04-05T12:00:01Z'},
                {'uuid': 'm2', 'sender': 'assistant', 'text': 'Sure, where to?', 'created_at': '2026-04-05T12:00:05Z'},
            ],
        }]
        with zipfile.ZipFile(zpath, 'w') as zf:
            zf.writestr('conversations.json', json.dumps(convs))
        out = self.root / 'out'
        subprocess.run([sys.executable, str(ROOT / 'scripts/collect.py'), '--year', '2026',
                        '--no-defaults', '--claude-export', str(zpath),
                        '--timezone', '+05:00', '--out', str(out)], check=True, capture_output=True)
        stats = json.loads((out / 'stats.json').read_text(encoding='utf-8'))
        self.assertEqual(stats['user_turns'], 1)
        self.assertEqual(stats['sources_user_turns'], {'claude-web': 1})
        self.assertEqual(stats['assistant_records'], 1)
        self.assertEqual(stats['signal']['version'], 1)


if __name__ == '__main__':
    unittest.main()
