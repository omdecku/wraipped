import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BreadthTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / 'export.jsonl'
        self.out = self.root / 'out'
        self.rows = []

    def add(self, text, n, session='main', role='user', source='export'):
        self.rows.append(dict(text=text, role=role, session=session, source=source,
                              cwd='E:/private/north', timestamp=f'2026-03-01T10:{n // 60:02d}:{n % 60:02d}Z'))

    def run_cli(self, *args, ok=True, evidence=True):
        self.file.write_text('\n'.join(json.dumps(x) for x in self.rows), encoding='utf8')
        cmd = [sys.executable, '-B', str(ROOT/'scripts/collect.py'), '--no-defaults',
               '--out', str(self.out), '--export', str(self.file)]
        if evidence:
            cmd.append('--evidence')
        result = subprocess.run(cmd + ['--explore', *args], capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)['result']
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout)

    def test_user_grouping_session_refs_paging_and_decline(self):
        self.add('yes', 4)
        self.add('Assistant proof', 2, role='assistant')
        self.add('compare draft', 1)
        self.add('other session', 3, 'other')
        self.add('New task: label it', 5)
        self.add('Assistant opening', 0, role='assistant')
        self.run_cli('user-pass', ok=False, evidence=False)
        self.run_cli('session', '--ref', 'Tbad', ok=False)
        first = self.run_cli('user-pass', '--limit', '2')
        next_page = self.run_cli('user-pass', '--offset', str(first['next_offset']))
        rows = first['items'] + next_page['items']
        self.assertEqual(first['total_turns'], 4)
        self.assertEqual(first['total_sessions'], 2)
        self.assertEqual([x['text'] for x in rows], ['compare draft', 'yes', 'New task: label it', 'other session'])
        self.assertTrue(all(x['role'] == 'user' for x in rows))
        self.assertNotEqual(rows[1]['episode'], rows[2]['episode'])
        for key in ('session', 'id', 'episode'):
            picked = self.run_cli('session', '--ref', rows[2][key])
            self.assertEqual([x['text'] for x in picked['items']], [
                'Assistant opening', 'compare draft', 'Assistant proof', 'yes', 'New task: label it'])
            self.assertEqual(picked['items'][0]['role'], 'assistant')
            self.assertIsNone(picked['items'][0]['episode'])
            self.assertTrue(all(x['session'] == rows[2]['session'] for x in picked['items']))
        self.assertFalse(self.out.exists())

    def test_long_turn_roundtrip_and_private_filters(self):
        original = 'start ' + '\U0001F30A' * 12500 + ' end'
        self.add(original, 1)
        self.add('# AGENTS.md instructions\nARCHIVE_RULE', 2)
        self.add('Previous conversation recap:\nARCHIVE_RECAP', 3)
        self.add('not canonical\n========= MEMORY_SUMMARY BEGINS =========\nARCHIVE_MEMORY', 4)
        self.add('check "C:\\Users\\Sample User\\credentials.json" and .env.local\n'
                 'password: "abc def ghi"\n'
                 'https://example.test/api?token=hidden-value\n'
                 'api@example.test\n'
                 'AKIA' + 'ABCDEFGHIJKLMNOP', 5, source='custom-source-private-marker')
        page = self.run_cli('user-pass', '--limit', '50')
        self.assertIsNotNone(page['next_offset'])  # Not row-limit truncation: JSON-escaped emoji exceed byte budget.
        self.assertLessEqual(len(json.dumps(page['items'], ensure_ascii=True)), page['item_byte_budget'])
        self.assertEqual(page['total_turns'], 2)
        self.assertEqual(page['screened_out_turns'], 2)  # Upstream clean already omitted AGENTS.
        rows = list(page['items'])
        while page['next_offset'] is not None:
            page = self.run_cli('user-pass', '--limit', '50', '--offset', str(page['next_offset']))
            rows.extend(page['items'])
        self.assertEqual(len(rows), page['total'])
        text = ''.join(x['text'] for x in rows if x['id'] == rows[0]['id'])
        self.assertEqual(text, original)
        self.assertEqual(rows[1]['start'], rows[0]['end'])
        shown = json.dumps(rows)
        for marker in ('ARCHIVE_', 'credentials.json', 'Sample User', '.env.local',
                       'abc def ghi', 'hidden-value', 'api@example.test', 'AKIA' + 'ABCDEFGHIJKLMNOP',
                       'custom-source-private-marker'):
            self.assertNotIn(marker, shown)

    def test_one_scan_pack_reports_complete_and_partial(self):
        self.add('one short turn', 0)
        tiny = self.run_cli('user-pass', '--pack')
        self.assertTrue(tiny['complete'])
        self.assertEqual(tiny['returned_complete_turns'], 1)
        for i in range(1, 150):
            self.add('n' * 1030 + ' private testing tail', i, session=f'fixture-{i}',
                     source=('claude' if i % 2 else 'codex'))
        pack = self.run_cli('user-pass', '--pack')
        self.assertFalse(pack['complete'])
        self.assertEqual(pack['total_turns'], 150)
        self.assertEqual(pack['total'], 299)
        self.assertLess(pack['returned_turns'], 150)
        self.assertEqual(pack['returned_turns'], pack['returned_sessions'])
        self.assertEqual(pack['returned_complete_turns'], 1)
        self.assertLessEqual(len(json.dumps(pack['items'], ensure_ascii=True)), pack['item_byte_budget'])
        self.assertTrue({'claude', 'codex'} <= {x['source'] for x in pack['items']})
        row = pack['items'][5]
        restored = self.run_cli('user-pass', '--offset', str(row['segment_offset']), '--limit', '1')['items'][0]
        self.assertEqual([row[k] for k in ('id', 'start', 'end', 'text')],
                         [restored[k] for k in ('id', 'start', 'end', 'text')])


if __name__ == '__main__':
    unittest.main()
