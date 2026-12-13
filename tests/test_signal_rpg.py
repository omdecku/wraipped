"""Deterministic RPG acceptance cases. No discovery, execution of logs, or users."""
from collections import Counter
import copy
from datetime import datetime, timedelta, timezone
from math import floor, fsum
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from signal_cards import BADGES, CLASS_NAMES, available, rpg_markdown
from signal_metrics import (FAMILIES, SignalMetrics, _busy_index, _derive, day_xp, level_for,
                            modifier, resolve_timezone, streaks, verified_signal)
from signal_price import SignalPrice
from stats_snapshot import FIELD, checksum

YEAR = 2026
FIRST = datetime(YEAR, 1, 1, tzinfo=timezone.utc)
ONE_DAY = timedelta(days=1)


def empty():
    return dict.fromkeys(FAMILIES, 0)


def fixture(*, days=None, hours=None, agents=None, native=None, sources=None, dates=None,
            switches=0, language=None, usage=None):
    """Minimal inputs for rule evaluation, separate from snapshot shape validity."""
    days, hours = days or {}, hours or {}
    seen = sum(hours.values())
    basis = {
        'active_local_days': len(days),
        'family_turns': {**empty(), **(sources or {})},
        'family_days': {**empty(), **(dates or {})},
        'quick_family_switches': switches,
    }
    s = {'days': [days.get(i, 0) for i in range(365)],
         'hours': [hours.get(h, 0) for h in range(24)], 'basis': basis,
         'rpg': {'agents': {**{f:{} for f in FAMILIES}, **(agents or {})},
                 'daily': [[int(i in days), None] for i in range(365)],
                 'native_sessions': {f:int(bool((native or {}).get(f))) for f in FAMILIES},
                 'native_turns': {**empty(), **(native or {})}}}
    stats = {'year': YEAR, 'user_turns': seen, 'language_mix': language or {},
             'coding_metrics': {'usage_by_source': usage or {}}}
    return s, stats


def badges(**kwargs):
    return _derive(*fixture(**kwargs))[1]


class NativeFixture:
    def __init__(self, agents=None, daily=None, sessions=None):
        self.payload = ({**{f:{} for f in FAMILIES}, **(agents or {})}, daily or {}, sessions or {})
        self.price = SignalPrice(YEAR)

    def result(self, _prompts, _zone):
        return self.payload


def seal(m, native, lang=None):
    """Bind the simulated collector's public counts to its actual prompt cohort."""
    sources = Counter()
    for (src, _), stamps in m.sessions.items():
        sources[src] += len(stamps)
    n = sum(sources.values())
    stats = {'year': YEAR, 'user_turns': n, 'sources_user_turns': dict(sources),
             'sessions_with_user_turns': len(m.sessions), 'language_mix': lang or {'other': n},
             'coding_metrics': {'events_by_source':
                 {f: {'tool_calls': a.get('tools',0)} for f,a in native.payload[0].items()}}}
    stats['signal'] = m.result(native, stats)
    stats[FIELD] = checksum(stats)
    return stats


class SignalRpgTests(unittest.TestCase):
    def test_xp_daily_logarithms_and_cap(self):
        self.assertEqual(day_xp(0, 1000000), 0)
        self.assertEqual(day_xp(1, None), 60)
        self.assertEqual(day_xp(1, 1), 65)
        self.assertEqual(day_xp(3, 15), 100)
        self.assertGreater(day_xp(10, 0) - day_xp(1, 0), day_xp(100, 0) - day_xp(91, 0))
        self.assertEqual(day_xp(2**30, 2**30), 300)

    def test_xp_rounds_once_then_adds_streak_and_earned_badges(self):
        s, stats = fixture(days={0:2, 1:2}, hours={3:1, 12:3})
        s['rpg']['daily'][:2] = [[2, None], [2, None]]
        _, earned, progress = _derive(s, stats)
        self.assertEqual(earned, ['three-am'])
        self.assertEqual(progress['base_xp'], 143)
        self.assertEqual(progress['base_xp'], floor(fsum((day_xp(2,None), day_xp(2,None))) + .5))
        self.assertNotEqual(progress['base_xp'], 2 * round(day_xp(2,None)))
        self.assertEqual(progress['xp'], 143 + 2 * 20 + 100)

    def test_levels_round_down_and_title_rarity_boundary_table(self):
        bands = [
            (0, 1, 0, 50, 'Newcomer', 'COMMON', 1),
            (49, 1, 0, 50, 'Newcomer', 'COMMON', 1),
            (50, 2, 50, 200, 'Newcomer', 'COMMON', 1),
            (799, 4, 450, 800, 'Newcomer', 'COMMON', 1),
            (800, 5, 800, 1250, 'Regular', 'UNCOMMON', 2),
            (4049, 9, 3200, 4050, 'Regular', 'UNCOMMON', 2),
            (4050, 10, 4050, 5000, 'Power User', 'RARE', 3),
            (18049, 19, 16200, 18050, 'Power User', 'RARE', 3),
            (18050, 20, 18050, 20000, 'Operator', 'EPIC', 4),
            (29350, 25, 28800, 31250, 'Operator', 'EPIC', 4),
            (57799, 34, 54450, 57800, 'Operator', 'EPIC', 4),
            (57800, 35, 57800, 61250, 'Legend', 'LEGENDARY', 5),
        ]
        for xp, level, prev, nxt, title, rarity, stars in bands:
            with self.subTest(xp=xp):
                self.assertEqual(level_for(xp), dict(xp=xp, level=level, prev_xp=prev, next_xp=nxt,
                                                      title=title, rarity=rarity, stars=stars))

    def test_priority_and_exact_modifier_thresholds(self):
        cases = [
            ((14, 14_400_000, 4, 10, 5), 'Streak Keeper'),
            ((13, 14_400_000, 4, 10, 5), 'Marathoner'),
            ((13, 14_399_999, 4, 10, 5), 'Weekend Warrior'),
            ((13, 14_399_999, 3, 10, 5), 'Agency Hopper'),
            ((0, 0, 4, 9, 5), 'Agency Hopper'),  # Minimum ten visits.
            ((0, 0, 4, 11, 5), 'Agency Hopper'),  # 4/11 is below 40%.
            ((0, 0, 0, 10, 4), None),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(modifier(*args), expected)

    def test_all_22_badges_earn_only_at_their_documented_evidence_thresholds(self):
        rows = [
            ('three-am', dict(hours={3:1}), dict(hours={2:1,4:1})),
            ('night-shift', dict(hours={4:10}), dict(hours={4:9,5:1})),
            ('early-bird', dict(hours={5:4,6:3,7:3}), dict(hours={5:4,6:3,7:2,8:1})),
            ('week-streak', dict(days=dict.fromkeys(range(7),1)), dict(days=dict.fromkeys([0,1,2,3,4,5,7],1))),
            ('month-streak', dict(days=dict.fromkeys(range(30),1)), dict(days=dict.fromkeys(range(29),1))),
            ('all-year', dict(days={ (datetime(YEAR,m,1,tzinfo=timezone.utc)-FIRST).days:1
                                     for m in range(1,13)}),
                         dict(days={ (datetime(YEAR,m,1,tzinfo=timezone.utc)-FIRST).days:1
                                     for m in range(1,12)})),
            ('terminal-native', {'agents':{'claude':{'surfaces':{'Terminal':20}}}},
               {'agents':{'claude':{'surfaces':{'Terminal':19, 'Desktop':30}}}}),
            ('toolsmith', {'agents':{'claude':{'tools':999},'codex':{'tools':1}}},
               {'agents':{'claude':{'tools':999}}}),
            ('bash-main', {'agents':{'claude':{'bash':6,'categories':{'Shell':7,'Read':5}}}},
               {'agents':{'claude':{'bash':5,'categories':{'Shell':5,'Read':5}}}}),
            ('model-hopper', {'agents':{'claude':{'models':{'claude-opus-5':1,'claude-sonnet-5-5':1}},
                                       'codex':{'models':{'gpt-6.3-astra':1}}}},
               {'agents':{'claude':{'models':{'claude-opus-5':3,'claude-sonnet-5-5':7}}}}),
            ('autopilot', {'agents':{'claude':{'autopilot':100}}},
               {'agents':{'claude':{'autopilot':99},'codex':{'autopilot':99}}}),
            ('subagent-army', {'agents':{'claude':{'subagents':6},'codex':{'subagents':4}}},
               {'agents':{'claude':{'subagents':9}}}),
            ('line-machine', {'agents':{'antigravity':{'added':10000}}},
               {'agents':{'antigravity':{'added':9999,'removed':5000}}}),
            ('deep-thinker', {'agents':{'claude':{'think_ms':36_000_000}}},
               {'agents':{'claude':{'think_ms':35_999_999,'work_ms':36_000_000}}}),
            ('billion-club',
               {'native':{'codex':1},'agents':{'codex':{'observed_input':1_000_000_000}},
                'usage':{'codex':{'input_including_cache':1_000_000_000}}},
               {'native':{'codex':1,'antigravity':1},
                'agents':{'codex':{'observed_input':500_000_000},'antigravity':{'observed_input':500_000_000}},
                'usage':{'codex':{'input_including_cache':500_000_000},
                                                            'antigravity':{'reported_input':500_000_000}}}),
            ('everywhere', {'agents':{'claude':{'surfaces':{'IDE':10,'Terminal':10}},
                                      'codex':{'surfaces':{'Desktop':1}}}},
               {'agents':{'claude':{'surfaces':{'IDE':10,'Terminal':10}},
                          'codex':{'surfaces':{'Terminal':10}}}}),
            ('skill-collector', {'agents':{'claude':{'skills':10}}},
               {'agents':{'claude':{'skills':9,'skill_runs':100},'codex':{'skills':9}}}),
            ('automator', {'agents':{'claude':{'scheduled':3}}},
               {'agents':{'claude':{'scheduled':2,'plugins':3}}}),
            ('cross-agent', {'sources':{'claude':10,'codex':10},'dates':{'claude':3,'codex':3}},
               {'sources':{'claude':10,'codex':10},'dates':{'claude':3,'codex':2}}),
            ('triple-stack', {'sources':dict.fromkeys(FAMILIES,10),'dates':dict.fromkeys(FAMILIES,3)},
               {'sources':{'claude':10,'codex':10,'antigravity':9},'dates':dict.fromkeys(FAMILIES,3)}),
            ('quick-relay', {'switches':5}, {'switches':4}),
            ('bilingual', {'language':{'ru':5,'en':5}}, {'language':{'ru':5,'en':4,'mixed':50}}),
        ]
        self.assertEqual(len(rows), 22)
        self.assertEqual({code for code,_,_ in rows}, set(BADGES))
        self.assertEqual(badges(), [])
        for code, yes, no in rows:
            with self.subTest(badge=code):
                self.assertIn(code, badges(**yes))
                self.assertNotIn(code, badges(**no))

    def test_four_classes_and_delegation_fallback(self):
        expected = {(False,False):'day-pair',(False,True):'day-commander',
                    (True,False):'night-tinkerer',(True,True):'night-architect'}
        self.assertEqual(set(expected.values()), set(CLASS_NAMES))
        for (night, delegate), name in expected.items():
            with self.subTest(night=night, delegate=delegate):
                cls,_,_ = _derive(*fixture(days=dict.fromkeys(range(5), 4),
                                  hours={20:11,12:9} if night else {20:10,12:10},
                                  native={'claude':20}, agents={'claude':{'tools':80 if delegate else 79}}))
                self.assertEqual(cls, name)
        for launches, n, expected in ((10,100,'day-commander'),(9,99,'day-pair'),(10,101,'day-pair')):
            with self.subTest(launches=launches,n=n):
                cls,_,_ = _derive(*fixture(days=dict.fromkeys(range(5), 1),
                                   hours={12:n}, native={'claude':n},
                                   agents={'claude':{'tools':10,'subagents':launches}}))
                self.assertEqual(cls, expected)

    def test_class_withheld_for_sparse_or_opaque_sources(self):
        for observed, total, day_count, expected in ((16,20,5,'day-pair'),(15,20,5,None),
                (19,19,5,None),(20,20,4,None),(0,20,5,None)):
            with self.subTest(observed=observed,total=total,day_count=day_count):
                result,_,_ = _derive(*fixture(days=dict.fromkeys(range(day_count),1),
                    hours={12:total},native={'claude':observed},
                    agents={'claude':{'tools':3}} if observed else {}))
                self.assertEqual(result, expected)
        self.assertNotIn('billion-club', badges(native={'claude':1},
            usage={'codex':{'input_including_cache':10_000_000_000}}))
        self.assertNotIn('billion-club', badges(native={'codex':1},
            usage={'codex':{'output':10_000_000_000}}))

    def test_opaque_terminal_and_orphan_usage_cannot_create_highlights(self):
        for commands, expected in (({'other':7}, False), ({'other':4, 'git diff':1}, True)):
            s,_ = fixture(agents={'codex':{'commands':commands}})
            s['version'] = 2
            self.assertEqual(available('terminal', s), expected)
        self.assertNotIn('billion-club', badges(native={'codex':1},
            agents={'codex':{'observed_input':10}},
            usage={'codex':{'input_including_cache':1_000_000_000}}))

    def test_streak_and_longest_interior_break_keep_first_tie(self):
        self.assertEqual(streaks([]), dict(streak=0, streak_start=None, longest_break=0, break_start=None))
        # Two equal streaks, two equal gaps. Do not treat outside coverage as a break.
        days = [0,0,2,3,0,0,1,2,0,0,9,0,0,0,0]
        self.assertEqual(streaks(days), dict(streak=2, streak_start=2, longest_break=2, break_start=4))
        self.assertEqual(streaks([0,5,0]), dict(streak=1, streak_start=1, longest_break=0, break_start=None))

    def test_busiest_day_prefers_sessions_then_prompts_then_tools_then_earliest(self):
        self.assertIsNone(_busy_index([[0,None],[0,20]],[0,0]))
        self.assertEqual(_busy_index([[1,400],[2,None],[1,200]],[25,2,14]), 1)
        self.assertEqual(_busy_index([[2,400],[2,None],[2,200]],[2,3,2]), 1)
        self.assertEqual(_busy_index([[2,10],[2,20],[2,20]],[3,3,3]), 1)

    def test_mixed_archive_keeps_private_timeline_and_spill_consistent(self):
        m = SignalMetrics(YEAR, resolve_timezone('+05:00'))
        m.add('claude', FIRST.replace(hour=22,minute=15), 'PRIVATE_SID', native=True)
        for i in range(5):
            # One local date: 03:15, then 15:00..15:04. Includes opaque export names.
            m.add('PRIVATE_SOURCE', FIRST + ONE_DAY + timedelta(hours=10,minutes=i), f'PRIVATE_{i}')
        m.add('claude', datetime(YEAR,12,31,23,59,tzinfo=timezone.utc), 'PRIVATE_SID', native=True)
        native = NativeFixture()
        stats = seal(m, native)
        s = verified_signal(stats)
        self.assertEqual(s['spill'], {'before':0,'after':1})
        r = s['rpg']
        self.assertEqual(r['daily'][1], [6,None])
        self.assertEqual(r['busiest']['index'], 1)
        self.assertEqual(r['busiest']['timeline'][0],{'time':'03:15','source':'claude','prompts':1,'tools':None})
        self.assertEqual(len(r['busiest']['timeline']),4)
        self.assertEqual(r['native_turns'],{'claude':2,'codex':0,'antigravity':0})
        self.assertEqual(s['badge_ids'], ['three-am'])
        self.assertNotIn('PRIVATE_', str(s))
        self.assertIsNone(s['class_id'])
        self.assertFalse(available('waiting', s))
        self.assertIn('Still locked: ', rpg_markdown('badges', s, YEAR, False)[-1])

    def test_resealed_unearned_badges_unknown_labels_or_unverified_counts_rejected(self):
        m = SignalMetrics(YEAR, resolve_timezone('UTC'))
        m.add('claude', FIRST, 'private', native=True)
        stats = seal(m, NativeFixture())
        self.assertIs(verified_signal(stats), stats['signal'])
        variants = [
            lambda s: s['signal']['badge_ids'].append('billion-club'),
            lambda s: s['signal']['rpg']['progress'].update(xp=999_999),
            lambda s: s['signal']['rpg']['busiest']['timeline'][0].update(time='25:00'),
            lambda s: s['signal']['rpg']['agents']['claude'].update(models={'private/path':1}),
            lambda s: s['signal']['rpg']['agents']['claude'].update(tools=1,categories={'Shell':1}),
            lambda s: s['signal']['rpg']['agents']['codex'].update(think_ms=1),
        ]
        for modify in variants:
            bad = copy.deepcopy(stats)
            modify(bad)
            with self.assertRaisesRegex(ValueError, 'unmodified'):
                verified_signal(bad)
            bad[FIELD] = checksum(bad)
            with self.assertRaisesRegex(ValueError, 'canonical collector snapshot'):
                verified_signal(bad)


if __name__ == '__main__':
    unittest.main()
