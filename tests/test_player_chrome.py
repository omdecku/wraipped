import json, tempfile, subprocess, sys
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]

class AfterglowTest(TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.card=dict(kind='metric',kicker='03 / Navigation',title='A count that means something',
                       rubric='The runs', visual='afterglow',metric_id='user_prompts')
        self.counter=dict(kind='metric',kicker='Another',title='An ordinary count',metric_id='active_days')
        self.story=dict(year=2026,language='en',coverage='Synthetic fixture',cards=[self.card,self.counter])
        self.stats=dict(year=2026,synthetic_demo=True,share_metrics=dict(user_prompts=7315,active_days=24))
    def render(self):
        for name,value in [('story.json',self.story),('stats.json',self.stats)]:
            (self.root/name).write_text(json.dumps(value),encoding='utf8')
        return subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),
                               str(self.root/'story.json'),str(self.root/'story.html'),
                               '--stats',str(self.root/'stats.json')],capture_output=True)
    def test_only_selected_bound_count_has_accent(self):
        result=self.render()
        self.assertEqual(result.returncode,0,result.stderr)
        html=(self.root/'story.html').read_text(encoding='utf8')
        md=(self.root/'story.md').read_text(encoding='utf8')
        self.assertIn('layout-afterglow" data-index="0"',html)
        self.assertIn('<div class="story-heading"><p class="story-rubric">The runs</p><h1',html)
        self.assertIn('<div class="brand" aria-label="WRAIPPED">WR<span class="ai-in-word">AI</span>PPED</div>',html)
        self.assertNotIn('id="chapterLabel"',html)
        self.assertIn('>7315</div>',html)
        self.assertIn('**7315**',md)
        self.assertIn('*The runs*',md)
        self.assertNotIn('layout-afterglow" data-index="1"',html)
        self.assertNotIn('>03 / Navigation<',html)
    def test_long_counter_and_prompt_emphasis(self):
        self.card.update(metric_id='one_word_prompts',body='«<OK>»')
        self.stats['share_metrics'].update(one_word_prompts=146,active_days=13126122460)
        result=self.render()
        self.assertEqual(result.returncode,0,result.stderr)
        html=(self.root/'story.html').read_text(encoding='utf8')
        self.assertIn('<strong class="prompt-line">«&lt;OK&gt;»</strong>',html)
        self.assertIn('--digits:12">13<span class="digit-group">126</span>',html)
        self.assertIn('**13126122460**',(self.root/'story.md').read_text(encoding='utf8'))

    def test_project_eras_have_independent_signals_and_preserve_periods(self):
        card=dict(kind='rank',layout='eras',title='Projects',kicker='Calendar')
        self.story['cards']=[card]
        for n in (1,3,5):
            card['items']=[dict(period=f'Month {i+1} · {19-i} sessions',label=f'Project {i+1}',
                                value=f'Caption {i+1}') for i in range(n)]
            result=self.render()
            self.assertEqual(result.returncode,0,result.stderr)
            html=(self.root/'story.html').read_text(encoding='utf8')
            rail=html.split('<ol class="era-track"',1)[1].split('</ol>',1)[0]
            rows=rail.split('<li ')[1:]
            self.assertEqual(len(rows),n)
            self.assertEqual(len({row.split('data-station="')[1].split('"')[0] for row in rows}),n)
            for item,row in zip(card['items'],rows):
                marker=row.index('class="era-marker" aria-hidden="true"')
                self.assertLess(row.index(item['period']),row.index(item['label']))
                self.assertLess(row.index(item['label']),marker)
                self.assertLess(marker,row.index(item['value']))
                self.assertIn('focusable="false"',row)
            self.assertNotIn('data-station', (self.root/'story.md').read_text(encoding='utf8'))

    def test_project_calendar_is_not_a_comparison(self):
        card=dict(kind='rank',layout='eras',title='Projects by month',kicker='Calendar')
        self.story['cards']=[card]
        for months in (2,12):
            card['items']=[dict(period=f'2026-{i+1:02}',label='Alpha · Beta') for i in range(months)]
            result=self.render()
            self.assertEqual(result.returncode,0,result.stderr)
            html=(self.root/'story.html').read_text(encoding='utf8')
            self.assertEqual(html.count('<dd>Alpha&nbsp;· Beta</dd>'),months)
            self.assertNotIn('class="era-marker"',html)
            self.assertEqual((self.root/'story.md').read_text(encoding='utf8').count('Alpha · Beta'),months)
        card['items'][1]['period']=card['items'][0]['period']
        self.assertNotEqual(self.render().returncode,0)

    def test_quiz_has_no_podium(self):
        self.story['cards']=[dict(kind='rank',kicker='Guess',title='How many?',
                                  items=[dict(label=k,value=v) for k,v in zip('АБВ',[38,57,73])])]
        result=self.render()
        self.assertEqual(result.returncode,0,result.stderr)
        html=(self.root/'story.html').read_text(encoding='utf8')
        self.assertIn('<ul class="quiz-options">',html)
        self.assertNotIn('<span class="ordinal">',html)

    def test_reject_literal_ordinal(self):
        self.card.pop('metric_id')
        self.card['metric']='08'
        self.assertNotEqual(self.render().returncode,0)
    def test_reject_numeric_rubric(self):
        self.card['rubric']='08 / The runs'
        self.assertNotEqual(self.render().returncode,0)
