"""Collector-backed activity: exact calendar denominators and portable fallbacks."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ActivityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.card = dict(kind='rank', layout='timeline', kicker='Posts', title='Activity',
                         insights='activity', items=[{'label': 'Wrong row', 'value': 999999}])
        self.story = dict(year=2024, language='ru', cards=[self.card], coverage='Example')
        self.stats = dict(year=2024, time_basis='UTC', user_turns=97, active_days=13,
                          sessions_with_user_turns=18, synthetic_demo=True,
                          date_range=['2024-01-30T12:00:00+00:00', '2024-03-12T00:01:00+00:00'],
                          monthly_user_turns={'2024-01': 5, '2024-02': 29, '2024-03': 63},
                          private_field='NO_RAW_LOGS')

    def render(self, include_stats=True):
        source, target, stats = [self.folder/name for name in ('example.json','story.html','stats.json')]
        source.write_text(json.dumps(self.story),encoding='utf8')
        stats.write_text(json.dumps(self.stats),encoding='utf8')
        return subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),str(source),str(target)] +
                              (['--stats',str(stats)] if include_stats else []), capture_output=True)

    def test_calendar_rounding_and_privacy(self):
        result = self.render()
        self.assertEqual(result.returncode,0,result.stderr)
        md = (self.folder/'story.md').read_text(encoding='utf8')
        html = (self.folder/'story.html').read_text(encoding='utf8')
        for s in ('| янв | 5 | 2,5 |','| фев | 29 | 1,0 |','| мар | 63 | 5,3 |'):
            self.assertIn(s,md)
        for doc in (md,html):
            self.assertNotIn('NO_RAW_LOGS',doc)
            self.assertNotIn('Wrong row',doc)
            self.assertIn('Демо · Синтетические данные',doc)
            self.assertIn('64,9%',doc)
        self.assertIn('class="pulse-chart"',html)

    def test_reject_inconsistent_or_editorial_totals(self):
        self.assertNotEqual(self.render(False).returncode,0)
        self.stats['user_turns'] += 1
        self.assertNotEqual(self.render().returncode,0)
        self.stats['user_turns'] -= 1
        self.card['_activity'] = dict(total=999999)
        self.assertNotEqual(self.render().returncode,0)

    def test_inactive_month_and_english(self):
        self.story['language']='en'
        del self.stats['monthly_user_turns']['2024-02']
        self.stats['user_turns']=68
        result=self.render()
        self.assertEqual(result.returncode,0,result.stderr)
        md=(self.folder/'story.md').read_text(encoding='utf8')
        self.assertIn('| Feb | 0 | 0.0 |',md)
        self.assertIn('| Mar | 63 | 5.3 |',md)
