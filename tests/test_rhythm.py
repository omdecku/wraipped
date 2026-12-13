"""Only synthetic fixtures. Regression for a real comparator, limits, and unchanged snapshots."""
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from examples.signal_fixture import sample_native
from rhythm import comparison, reading, check_pacing, bind_comparison, rows_for, color_direction
from signal_metrics import verified_signal


class Split(unittest.TestCase):
    def compare(self, **sources):
        return comparison({'sources_user_turns':sources,'user_turns':sum(sources.values())})

    def test_skip_one_and_merge_aliases(self):
        self.assertEqual(self.compare(claude=17,codex=0),[])
        self.assertEqual(self.compare(**{'claude':7,'claude-code':13,'custom':10}),[])
        self.assertEqual(self.compare(**{'antigravity-ide':2,'antigravity-cli':9}),[])
        self.assertEqual(self.compare(),[])

    def test_two_recognized_aliases_ignore_freeform_exports(self):
        rows=self.compare(**{'claude-code':11,'codex':5,'private-export':34,'claude':4})
        self.assertEqual(rows,[('claude',15,20,None),('codex',5,20,None)])
        total,formatted=reading(rows,True)
        self.assertIn('20',total)
        self.assertEqual(formatted[0][1],'75,0%')
        self.assertNotIn('private-export',str(formatted))
        self.assertNotIn('сессий',str(formatted))

    def test_no_fake_zero_sessions_or_dropping_small_families(self):
        rows=rows_for({'claude':60000,'codex':1},{'claude':10})
        self.assertEqual([x[-1] for x in rows],[None,None])
        self.assertEqual([x[1] for x in reading(rows,False)[1]],['>99.9%','<0.1%'])
        for bad in [True,-1,1.3]:
            with self.assertRaises(ValueError):
                comparison({'user_turns':99,'sources_user_turns':{'codex':bad}})
        with self.assertRaises(ValueError):
            comparison({'user_turns':99,'sources_user_turns':{'codex':1}})

    def test_no_editorial_replacement(self):
        meta={'sources_user_turns':{'claude':11,'codex':9},'user_turns':20}
        c={'kind':'rank','insights':'comparison','title':'Example','kicker':'Compare'}
        for key in ('items','metric','counts','_comparison','hours','class_id'):
            with self.assertRaises(ValueError):
                bind_comparison([{**c,key:[]}],meta)
        with self.assertRaises(ValueError):
            bind_comparison([c],{'sources_user_turns':{'claude':20},'user_turns':20})
        check_pacing([{}],{'sources_user_turns':{'claude':20},'user_turns':20})
        with self.assertRaises(ValueError):
            check_pacing([{}],meta)
        with self.assertRaises(ValueError):
            check_pacing([c,c],meta)
        with self.assertRaises(ValueError):
            check_pacing([{}]*21,None)
        with self.assertRaises(ValueError):
            check_pacing([{'metric_id':'prompts'}]*3,None)

    def test_ink_not_index(self):
        m='<section class="slide illustrated art-phone theme-2 layout-achievement">body</section>'
        self.assertIn('data-print="phone"',color_direction(m))
        self.assertIn('theme-3',color_direction('<section class="slide layout-rhythm theme-4"></section>'))


class SealedEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work=Path(temp.name)
        cls.snapshot=sample_native(cls.work/'only-synthetic-profiles')
        cls.path=cls.work/'only-synthetic-profiles/stats.json'
        cls.story=ROOT/'examples/signal-rpg-story.json'

    def test_three_sources_same_scope(self):
        rows=comparison(self.snapshot)
        self.assertEqual(len(rows),3)
        self.assertEqual(sum(r[1] for r in rows),self.snapshot['user_turns'])
        self.assertEqual(sum(r[3] for r in rows),self.snapshot['sessions_with_user_turns'])
        self.assertEqual({f:n for f,n,*_ in rows},self.snapshot['sources_user_turns'])

    def test_new_demo_keeps_hourly_daily_and_all_seven_reference_layouts(self):
        data=json.loads(self.story.read_text('utf-8'))
        self.assertEqual(data['composition'],'rhythm')
        check_pacing(data['cards'],self.snapshot)
        for k in ('rhythm','heatmap','comparison','terminal','autopilot','busiest','waiting','price'):
            self.assertEqual(sum(c.get('insights')==k for c in data['cards']),1)
        self.assertGreater(self.snapshot['atlas']['skills']['confirmed'],0)
        self.assertGreater(self.snapshot['atlas']['code']['changes'],0)
        for key in ('rhythm','heatmap','comparison','terminal','busiest','waiting','price'):
            with self.assertRaises(ValueError):
                check_pacing([c for c in data['cards'] if c.get('insights')!=key],self.snapshot)

    def test_two_renders_reuse_identical_snapshot_and_fail_if_corrupted(self):
        raw=self.path.read_bytes()
        def render(dest, source):
            return subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),str(self.story),str(dest),
                '--stats',str(source)],capture_output=True)
        a,b=self.work/'a.html',self.work/'b.html'
        for output in (a,b):
            r=render(output,self.path)
            self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(self.path.read_bytes(),raw)
        self.assertEqual(a.read_bytes(),b.read_bytes())
        self.assertEqual(a.with_suffix('.md').read_bytes(),b.with_suffix('.md').read_bytes())
        html=a.read_text('utf-8')
        signal=verified_signal(self.snapshot)
        self.assertEqual(list(map(int,re.findall('data-bin="([0-9]+)"',html))),signal['hours']+signal['days'])
        self.assertEqual(len(re.findall('data-index="',html)),20)
        payload=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])
        self.assertIn('meme',payload['share'])
        self.assertIn('echo',payload['share'])
        self.assertIn('year_shape',payload['share'].get('collectibles',{}))
        self.assertEqual(len(payload['share']['collectibles']['year_shape']),len(signal['days']))
        for word in ('hour_shape','_comparison','native_turns','sessions_by_family','time_zone'):
            self.assertNotIn(word,json.dumps(payload['share']))
        self.assertNotIn('meme-photo',json.dumps(payload['share']))
        modified=copy.deepcopy(self.snapshot)
        modified['signal']['hours'][0]+=1
        tampered=self.work/'changed.json'
        tampered.write_text(json.dumps(modified),'utf8')
        dest=self.work/'refused.html'
        self.assertNotEqual(render(dest,tampered).returncode,0)
        self.assertFalse(dest.exists())

    def test_press_opening_is_mandatory_and_clock_precedes_calendar(self):
        story=json.loads(self.story.read_text('utf-8'))['cards']
        self.assertEqual(story[1]['metric_id'],'sessions')
        self.assertEqual(story[2]['insights'],'activity')
        for left,right in [(0,3),(1,3),(2,5),(4,6),(8,9)]:
            copy_=copy.deepcopy(story)
            copy_[left],copy_[right]=copy_[right],copy_[left]
            with self.assertRaises(ValueError):
                check_pacing(copy_,self.snapshot)
        no_metric=copy.deepcopy(story)
        no_metric[1]['metric_id']='prompts'
        with self.assertRaises(ValueError):
            check_pacing(no_metric,self.snapshot)

    def test_fronts_are_bound_and_technical_notes_remain_offstage(self):
        story=json.loads(self.story.read_text('utf-8'))
        for c in story['cards']:
            if c.get('insights') and c['insights']!='class':
                c.update(title='WRONG PERSONAL TITLE',body='VISIBLE RISK 442299',kicker='WRONG')
        src=self.work/'editorial.json'
        src.write_text(json.dumps(story,ensure_ascii=False),encoding='utf-8')
        dest=self.work/'press.html'
        r=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),str(src),str(dest),
                          '--stats',str(self.path)],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        html=dest.read_text('utf-8')
        md=dest.with_suffix('.md').read_text('utf-8')
        body=html.split('<div id="slides">',1)[1].split('<div class="bottom">',1)[0]
        self.assertNotRegex(body,'Местное время|По записям агентов|не оценка навыков|порог значка|Местная серия|Соседи спят|VISIBLE RISK|WRONG PERSONAL|class="pulse-note"')
        self.assertNotIn('VISIBLE RISK',md)
        self.assertIn('Среднее за календарный день',md)
        self.assertIn('не счёт и не расходы',md)
        pages=body.split('<section class="slide ')[1:]
        self.assertEqual(len(pages),20)
        self.assertNotIn('layout-awards',body)
        self.assertIn('day-spectrum',pages[14])
        self.assertIn('Сколько строк кода?',pages[12])
        self.assertIn('class="skill-recap"',pages[13])
        self.assertNotIn('<details',pages[13])
        self.assertIn('layout-cycle',pages[1])
        self.assertIn('layout-activity theme-2',pages[2])
        self.assertIn('За месяц',pages[2]);self.assertIn('В день',pages[2])
        dial=next(p for p in pages if 'layout-rhythm' in p)
        heat=next(p for p in pages if 'layout-heatmap' in p)
        self.assertEqual(dial.count('data-mood="'),24)
        self.assertIn('data-copy="dial"',dial)
        self.assertGreaterEqual(len(set(re.findall('data-mood="([^"]+)',dial))),5)
        self.assertEqual(sum(int(v) for v in re.findall('data-bin="([0-9]+)"',dial)),self.snapshot['user_turns'])
        self.assertGreater(len(set(re.findall(r'class="bin q(\d)',heat))),3)
        self.assertEqual(len(re.findall('data-bin="([0-9]+)"',heat)),len(self.snapshot['signal']['days']))
        self.assertIn('class="calendar-facts"',heat)
        self.assertNotIn('class="signal-observation"',heat)
        self.assertIn('class="pulse-chart"',pages[2])

    def test_activity_publication_extent_cannot_invent_dates(self):
        from datetime import date
        from render import activity_presentation
        interval=(date(2024,2,28),date(2024,3,2))
        monthly={'2024-02':4,'2024-03':14}
        result=activity_presentation(*interval,monthly,18,3,6,True)
        self.assertEqual([r[2] for r in result['values']],['2,0','7,0'])
        self.assertNotIn('days',result)
        self.assertNotIn('hours',result)
        for total,active in [(20,3),(18,5)]:
            with self.assertRaises(ValueError):
                activity_presentation(*interval,monthly,total,active,6,True)

    def test_color_field_and_gesture_gate_are_bundled(self):
        css=(ROOT/'assets/rhythm.css').read_text('utf-8')
        player=(ROOT/'assets/player.js').read_text('utf-8')
        self.assertIn('background:var(--ribbon)',css)
        self.assertIn('mix-blend-mode:var(--process)',css)
        self.assertIn('draw-radii',css)
        self.assertIn('prefers-reduced-motion:no-preference',css)
        self.assertIn("localStorage.getItem(key)==='off'",player)
        self.assertIn('enabled=!!AudioEngine',player)
        self.assertIn('!e.isTrusted',player)
        self.assertIn('button.contains(e.target)',player)
        self.assertNotIn('new AudioEngine()',player[:player.index('async function start()')])
        self.assertTrue((ROOT/'tests/press_frames.cjs').exists())

    def test_polish_strips_editorial_details_from_measured_slides(self):
        from press import polish
        fake_detail=dict(mode='receipt',label='Токеномика · что в кэше?',
                         sections=[dict(title='Токеномика',text='97,3% из кэша')])
        code_det=dict(mode='receipt',label='Сколько строк кода?',
                      sections=[dict(title='Claude Code · +10 / −2',text='Подтверждённых правок: 2.')])
        price_card={'kind':'rank','insights':'price','kicker':'x','title':'x','body':'x',
                    'detail':fake_detail,'_signal':self.snapshot['signal']}
        term_card={'kind':'rank','insights':'terminal','kicker':'x','title':'x','body':'x',
                   'detail':code_det,'_code_detail':True,'_signal':self.snapshot['signal']}
        story_card={'kind':'text','kicker':'x','title':'x','body':'x','detail':fake_detail}
        polish([price_card,term_card,story_card],True,2026)
        self.assertNotIn('detail',price_card)
        self.assertIn('detail',term_card)
        self.assertNotIn('_code_detail',term_card)
        self.assertIn('detail',story_card)
