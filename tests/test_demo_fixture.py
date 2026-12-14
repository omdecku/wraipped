"""Integration checks with only fabricated native profiles."""
from collections import Counter
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts')]
from examples.demo_fixture import AUG_PEAK, _base_records, _events, sample_native
from stats_snapshot import FIELD, checksum
from activity_metrics import verified_signal


class SignalNativeFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.stats = sample_native(cls.work)

    def test_native_data_preserves_demo_prompt_cohort_and_quiz(self):
        data = self.stats
        rows = list(_base_records())
        visible = Counter(row['source'] for row in rows)
        dates = Counter(dt.datetime.fromisoformat(row['timestamp']).astimezone(dt.timezone.utc).date()
                        for row in rows)
        self.assertEqual(data['sources_user_turns'], visible)
        self.assertEqual(data['user_turns'], len(rows))
        self.assertEqual(data['active_days'], len(dates))
        share = data['share_metrics']
        self.assertEqual(share['one_word_prompts'], 152)
        self.assertEqual(share['busiest_day_prompts'], 56)
        self.assertEqual(share['quick_source_switches'], 46)
        self.assertEqual(share['sessions'], len({row['session'] for row in rows}) + 7)
        self.assertGreaterEqual(data['language_mix']['en'], 150)
        local = verified_signal(data)
        self.assertEqual(local['hours'][23], 705)
        self.assertEqual(local['basis']['quick_family_switches'], 46)

    def test_demo_collects_three_native_profiles_and_cleans_them_up(self):
        data = self.stats
        self.assertEqual(set(data['coding_metrics']['events_by_source']), {'claude', 'codex', 'antigravity'})
        self.assertTrue(all(source['tool_calls'] > 1_000
                           for source in data['coding_metrics']['events_by_source'].values()))
        self.assertTrue(data['synthetic_demo'])
        self.assertEqual(data['profile_search_dirs'], [])
        self.assertEqual({row['source'] for row in data['coverage']}, {'claude', 'codex', 'antigravity'})
        self.assertEqual(data['files_parsed'], sum(row['files_parsed'] for row in data['coverage']))
        self.assertTrue(all(set(row) == {'source','files_found','files_parsed'} for row in data['coverage']))
        stats_file = self.work/'stats.json'
        self.assertEqual(list(self.work.iterdir()), [stats_file])
        self.assertEqual(json.loads(stats_file.read_text(encoding='utf-8')), data)
        self.assertEqual(data[FIELD], checksum(data))
        self.assertNotIn(str(self.work), stats_file.read_text(encoding='utf-8'))
        # Refuse to replace an unrelated snapshot in a chosen output folder.
        with self.assertRaises(FileExistsError):
            sample_native(self.work)

    def test_rpg_observes_native_calls_times_artifacts_and_pricing(self):
        rpg = verified_signal(self.stats)['rpg']
        agents = rpg['agents']
        self.assertEqual(set(agents), {'claude', 'codex', 'antigravity'})
        for provider in agents.values():
            self.assertGreater(provider['tools'], 1_000)
            self.assertGreater(provider['work_ms'], 0)
            self.assertGreater(provider['new_files'], 0)
            self.assertGreater(provider['added'], 1_000)
            self.assertGreater(provider['removed'], 0)
            self.assertGreater(provider['images'], 0)
            self.assertGreaterEqual(len(provider['commands']), 5)
            self.assertTrue(provider['models'])
            self.assertTrue(provider['surfaces'])
            self.assertGreater(provider['subagents'], 0)
        self.assertEqual(agents['codex']['autopilot'], 149)
        self.assertGreaterEqual(agents['claude']['scheduled'], 3)
        self.assertTrue(agents['claude']['plugins'])
        self.assertTrue(agents['codex']['effort'])
        self.assertNotIn('think_ms', agents['antigravity'])
        self.assertNotIn('plugins', agents['codex'])
        estimate = rpg['estimate']['agents']
        self.assertEqual(estimate['claude']['status'], 'priced')
        self.assertEqual(set(estimate['codex']), {'status'})
        self.assertEqual(estimate['antigravity']['status'], 'not_supported')
        self.assertGreaterEqual(len(estimate['claude']['models']), 3)
        peak = rpg['busiest']
        self.assertEqual(peak['index'], (AUG_PEAK - dt.date(2026,1,1)).days)
        self.assertEqual(len(peak['timeline']), 4)
        self.assertEqual([row['tools'] for row in peak['timeline']], [39, 39, 183, 39])

    def test_peak_session_has_a_fenced_autopilot_burst(self):
        zone = dt.timezone(dt.timedelta(hours=5))
        start = dt.datetime(AUG_PEAK.year, AUG_PEAK.month, AUG_PEAK.day, 18, tzinfo=zone)
        rows = list(_events('codex','fiction-02',[(start,'Run the demo'),
                      (start+dt.timedelta(seconds=97),'Run it again')]))
        calls = [r for r in rows if r.get('payload',{}).get('type') in ('function_call','custom_tool_call')]
        users = [r['timestamp'] for r in rows if r.get('payload',{}).get('type') == 'user_message']
        self.assertEqual(len(users), 2)
        self.assertEqual(sum(users[0] < r['timestamp'] < users[1] for r in calls), 149)


if __name__ == '__main__':
    unittest.main()
