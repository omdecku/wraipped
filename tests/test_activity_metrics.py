"""SIGNAL checks use temporary synthetic exports, never default discovery."""
import copy
import datetime as dt
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import activity_metrics as signal_metrics
from activity_metrics import SignalMetrics, resolve_timezone, verified_signal
from stats_snapshot import FIELD, checksum

UTC = dt.timezone.utc


def stamp(value):
    return dt.datetime.fromisoformat(value.replace('Z', '+00:00'))


def row(when, source='codex', role='user', i=0):
    return dict(timestamp=when, source=source, role=role, session=f'fixture-{i}', text='Synthetic edit request')


def seal(stats):
    stats[FIELD] = checksum(stats)
    return stats


def tzif_sample():
    """Minimal real TZif v1 file with standard time and two 2024 DST transitions."""
    transitions = [int(stamp(v).timestamp()) for v in ('2024-03-10T07:00:00Z', '2024-11-03T06:00:00Z')]
    return (
        b'TZif' + b'\0' * 16 + struct.pack('>6i', 0, 0, 0, 2, 2, 8)
        + struct.pack('>2i', *transitions) + b'\1\0'
        + struct.pack('>iBBiBB', -5 * 3600, 0, 0, -4 * 3600, 1, 4)
        + b'EST\0EDT\0'
    )


class SignalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.log = self.base / 'synthetic.jsonl'

    def write_rows(self, rows):
        self.log.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    def collect(self, name, *extra, env=None, year=2024, ok=True):
        out = self.base / name
        proc = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'scripts' / 'collect.py'), '--no-defaults',
             '--year', str(year), '--export', str(self.log), '--out', str(out), *extra],
            capture_output=True, env=env,
        )
        if not ok:
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(out.exists())
            return proc
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return (out / 'stats.json').read_bytes()

    def test_timezone_opt_in_keeps_canonical_totals_and_exact_evidence_independence(self):
        december = row('2024-12-31T23:59:50Z', i=3)
        december_mirror = {**december, 'timestamp': '2025-01-01T04:59:50+05:00'}
        self.write_rows([
            row('2023-12-31T23:50:00Z'),  # local 2024, outside UTC cohort
            row('2024-01-01T00:00:00Z'),
            row('2024-02-28T19:00:00Z', 'claude-code', i=1),
            row('2024-02-29T18:59:00Z', 'Private-export-label', i=1),
            row('2024-02-29T18:59:01Z', 'codex', role='assistant', i=1),
            row('2024-02-29T19:00:00Z', 'antigravity-ide', i=2),
            december, december_mirror,
            row('2025-01-01T00:01:00Z', i=3),
        ])
        legacy_bytes = self.collect('legacy')
        modern_bytes = self.collect('modern', '--timezone', '+05:00')
        self.assertEqual(modern_bytes, self.collect('evidence', '--timezone', '+05:00', '--evidence'))
        legacy, modern = json.loads(legacy_bytes), json.loads(modern_bytes)
        self.assertIsNone(verified_signal(legacy))
        s = verified_signal(modern)
        self.assertEqual(s['time_zone'], '+05:00')
        self.assertEqual(len(s['days']), 366)
        self.assertEqual(s['days'][0], 1)
        self.assertEqual(s['days'][59:61], [2, 1])
        self.assertEqual(s['spill'], {'before': 0, 'after': 1})
        self.assertEqual(s['basis']['active_local_days'], 4)
        self.assertEqual({i:n for i,n in enumerate(s['hours']) if n}, {0:2, 4:1, 5:1, 23:1})
        self.assertEqual(s['basis']['family_turns'], {'claude':1, 'codex':2, 'antigravity':1})
        self.assertNotIn('Private-export-label', json.dumps(s))
        stripped = {k:v for k,v in modern.items() if k != 'signal'}
        self.assertEqual(legacy, seal(stripped))

    def test_fixed_offset_fallback_does_not_depend_on_zoneinfo_module(self):
        with patch.object(signal_metrics, 'ZoneInfo', None):
            self.assertEqual(resolve_timezone('+05:00')[1].utcoffset(None), dt.timedelta(hours=5))
            self.assertEqual(resolve_timezone('UTC'), ('UTC', UTC))
            with self.assertRaisesRegex(ValueError, 'fixed offsets do not model DST'):
                resolve_timezone('Asia/Yekaterinburg')

    @unittest.skipIf(signal_metrics.ZoneInfo is None, 'IANA resolution needs Python 3.9+')
    def test_iana_cli_uses_archived_dst_and_utc_timestamps_break_fall_fold_ties(self):
        tz_root = self.base / 'zones'
        (tz_root / 'America').mkdir(parents=True)
        (tz_root / 'America' / 'Wonderland').write_bytes(tzif_sample())
        env = {**os.environ, 'PYTHONTZPATH': str(tz_root)}
        self.write_rows([
            row('2024-03-10T01:59:00-05:00'),
            row('2024-03-10T03:00:00-04:00', 'claude'),
            row('2024-11-03T01:30:00-04:00', 'codex'),
            row('2024-11-03T01:30:00-05:00', 'antigravity'),
        ])
        stats = json.loads(self.collect('dst', '--timezone', 'America/Wonderland', env=env))
        actual = verified_signal(stats)
        self.assertEqual({i:n for i,n in enumerate(actual['hours']) if n}, {1:3, 3:1})
        self.assertEqual(actual['basis']['quick_family_switches'], 1)
        self.assertEqual(actual['basis']['active_local_days'], 2)
        # Verification on a different host doesn't require the original zone database.
        self.assertEqual(actual['time_zone'], 'America/Wonderland')
        unavail = self.collect('missing', '--timezone', 'America/_MissingFixture', env=env, ok=False)
        self.assertIn(b'fixed offsets do not model DST', unavail.stderr)
        fixed = verified_signal(json.loads(self.collect('fixed', '--timezone=-05:00', env=env)))
        self.assertEqual({i:n for i,n in enumerate(fixed['hours']) if n}, {0:1, 1:2, 2:1})
        with self.assertRaises(ValueError):
            resolve_timezone('..\\America/New_York')

    def test_boundary_before_period_and_nonleap_grid(self):
        self.write_rows([row('2025-01-01T01:00:00Z'), row('2025-12-31T23:00:00Z')])
        stats = json.loads(self.collect('boundary', '--timezone=-05:00', year=2025))
        s = verified_signal(stats)
        self.assertEqual(len(s['days']), 365)
        self.assertEqual(s['spill'], {'before':1, 'after':0})
        self.assertEqual((s['days'][0], s['days'][-1]), (0,1))
        self.assertEqual(stats['date_range'][0], '2025-01-01T01:00:00+00:00')
        self.assertEqual((stats['active_days'], s['basis']['active_local_days']), (2,2))
        self.assertEqual(stats['share_metrics']['streak_days'], 1)

    def test_four_classes_and_badges_derived_from_same_recognized_aliases(self):
        for night in (False, True):
            for ids in (('codex',), ('codex', 'claude-code', 'antigravity-ide')):
                with self.subTest(night=night, ids=ids):
                    m = SignalMetrics(2024, resolve_timezone('UTC'))
                    for day in range(1, 6):
                        for i in range(6 * len(ids)):
                            m.add(ids[i % len(ids)], dt.datetime(2024, 1, day, 22 if night else 16, i, tzinfo=UTC))
                    out = m.result()
                    expected = ('night-' if night else 'steady-') + ('station' if len(ids) == 1 else 'relay')
                    self.assertEqual(out['class_id'], expected)
                    self.assertEqual(out['badge_ids'], ['cross-agent','triple-stack','quick-relay'] if len(ids)>1 else [])
                    self.assertEqual(out['basis']['active_local_days'], 5)

    def test_strict_class_cutoffs_insufficient_coverage_and_sparse_archives(self):
        for unknown in (4, 5):
            with self.subTest(unknown=unknown):
                for late in (7, 8):
                    m = SignalMetrics(2024, resolve_timezone('UTC'))
                    for i in range(20):
                        m.add('private-family' if i < unknown else 'codex',
                              dt.datetime(2024, 6, 1 + i % 5, 0 if i < late else 15, i, tzinfo=UTC))
                    self.assertEqual(m.result()['class_id'],
                                     None if unknown == 5 else 'night-station' if late == 8 else 'steady-station')
        s = SignalMetrics(2024, resolve_timezone('UTC')).result()
        self.assertEqual(s['badge_ids'], [])
        self.assertIsNone(s['class_id'])

    def test_rapid_switches_exclude_ambiguous_simultaneous_and_unknown_groups_commutatively(self):
        schedule = [
            ('codex','09:00:00'), ('claude','09:15:00'), # 15 minutes, eligible
            ('codex','09:30:01'), # over 15 minutes
            ('claude','09:30:02'), ('antigravity','09:30:02'), # tie across families
            ('codex','09:30:03'),
            ('private_source','09:30:04'), # cannot bridge
            ('claude','09:30:05'), ('claude-code','09:30:05'), # same family tie, not ambiguous
            ('antigravity','09:30:06'),
        ]
        for order in (schedule, reversed(schedule)):
            m = SignalMetrics(2024, resolve_timezone('UTC'))
            for source, value in order:
                m.add(source, stamp(f'2024-02-14T{value}Z'))
            self.assertEqual(m.result()['basis']['quick_family_switches'], 2)
            self.assertNotIn('private_source', json.dumps(m.result()))

    def test_empty_preset_and_stale_or_rehashed_malformed_snapshot_fails_closed(self):
        self.write_rows([])
        empty = json.loads(self.collect('empty', '--timezone', 'UTC'))
        verified_signal(empty)
        self.write_rows([row('2024-01-01T00:01:00Z')])
        stats = json.loads(self.collect('snapshot', '--timezone', 'UTC'))
        synthetic = seal({**stats, 'synthetic_demo':True})
        verified_signal(synthetic)
        synthetic['signal']['hours'][1] += 1
        with self.assertRaisesRegex(ValueError, 'unmodified'):
            verified_signal(synthetic)
        for modify in (
            lambda s: s['hours'].__setitem__(0, True),
            lambda s: s['hours'].__setitem__(0, 2),
            lambda s: s['days'].pop(),
            lambda s: s['basis']['family_turns'].__setitem__('claude', 1),
            lambda s: s['basis'].__setitem__('quick_family_switches', 999),
            lambda s: s.update(class_id='identity-leak'),
            lambda s: s.update(badge_ids=['triple-stack']),
            lambda s: s.update(time_zone='../../private'),
            lambda s: s.update(private_note='not permitted'),
        ):
            changed = copy.deepcopy(stats)
            modify(changed['signal'])
            with self.assertRaisesRegex(ValueError, 'canonical collector snapshot'):
                verified_signal(seal(changed))


if __name__ == '__main__':
    unittest.main()
