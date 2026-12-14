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
from examples.demo_fixture import sample_native
from layout_flow import comparison, reading, check_pacing, bind_comparison, rows_for, color_direction
from activity_metrics import verified_signal


class Split(unittest.TestCase):
    def compare(self, **sources):
        return comparison({'sources_user_turns':sources,'user_turns':sum(sources.values())})

    def test_phrase_picks_are_optional_private_and_non_overlapping(self):
        import copy_templates as press
        from render import player_payload
        rows=[dict(text='голубой шар',count=8),dict(text='мой голубой шар',count=3)]
        stats=dict(user_turns=15,date_range=['2026-03-01','2026-03-11'],year=2026)
        for bad in ([1,1],[1,2],[0],[False],[1.0],[3],['hello'],[1]*7):
            with self.assertRaises(ValueError):
                press.phrase_card(rows,bad,stats,True)
        card=press.phrase_card(rows,[1],stats,True)
        html=press.phrase_scene(card,18,True)
        self.assertIn('Голубой шар',html)
        self.assertIn('01.03–11.03.2026',html)
        self.assertNotIn('phrase-list',html)
        d=dict(year=2026,language='ru',cards=[card],share={'title':'Public'},phrase_picks=[1])
        payload=player_payload(d)
        self.assertNotIn('phrase_picks',payload)
        self.assertNotIn('Голубой',str(payload.get('share')))
        d.pop('phrase_picks')
        press.bind_phrases(d,None,None)
        self.assertEqual(len(d['cards']),1)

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
        cls.story=ROOT/'examples/demo-full-story.json'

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
        self.assertNotIn('meme',payload['share'])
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
        self.assertNotIn('<details',pages[12])
        self.assertIn('class="code-diff"',pages[12])
        self.assertEqual(body.count('class="code-diff"'),1)
        self.assertIn('### Claude Code · +',md)
        self.assertNotIn('_terminal_diff',html)
        self.assertIn('Строки кода',pages[12])
        self.assertIn('с учётом повторных',pages[12])
        self.assertIn('layout-toolkit',pages[13])
        self.assertIn('class="skill-recap"',pages[13])
        self.assertNotIn('rpg-locked',next(p.split('</section>',1)[0] for p in pages if 'layout-badges' in p))
        self.assertEqual(body.count('class="skill-recap"'),1)
        self.assertNotIn('<details',pages[13])
        for proof in ('session-mean','hour-marks','terminal-rate','agent-gap'):
            self.assertEqual(body.count('class="fact-line '+proof+'"'),1)
            self.assertNotIn(proof,md)
        self.assertNotIn('signal-observation',next(p.split('</section>',1)[0] for p in pages if 'layout-rhythm' in p))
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

    def test_signed_counterpoints_and_skill_slots(self):
        from datetime import date
        import metric_captions as av
        from render import activity_presentation,peak_markup,slide
        from insight_views import bind_signal
        # A partial first month has the faster day, but not the largest volume.
        a=activity_presentation(date(2024,1,31),date(2024,2,29),
                                {'2024-01':9,'2024-02':58},67,5,4,True)
        item={'kind':'rank','kicker':'Активность','rubric':'Активность',
              'title':'Сообщения агентам','_activity':a,'body':'UNTRUSTED'}
        face=slide(item,2,2024,20,ru=True)
        self.assertLess(face.index('story-rubric'),face.index('pulse-total'))
        self.assertLess(face.index('headline'),face.index('pulse-total'))
        self.assertNotIn('UNTRUSTED',face)
        self.assertIn('Февраль',peak_markup(a,True))
        self.assertIn('2,0',peak_markup(a,True))
        self.assertIn('календарный день',face)
        self.assertIn('активный день',face)
        s={'days':[7,7,5],'rpg':{'busiest':{'index':1}}}
        self.assertIsNone(av.prompt_peak(s,2024,True))
        s['days'][2]=8
        self.assertIn('2024-01-03',av.prompt_peak_markup(av.prompt_peak(s,2024,False),False))
        for field in ('skill_recap','_skill_recap'):
            with self.assertRaises(ValueError):
                bind_signal({'cards':[{'kind':'text',field:True}]},self.snapshot)
        story={'cards':[{'kind':'text'},{'kind':'rank','insights':'toolkit'}]}
        bind_signal(story,None)
        self.assertEqual(story['cards'],[{'kind':'text'}])

    def test_calendar_highlights_the_verified_count_only(self):
        import metric_captions as av
        for year,length,n,ru in [(2024,366,1,True),(2025,365,22,True),(2024,366,366,False)]:
            s={'days':[1]*n+[0]*(length-n)}
            title=av.calendar_copy(s,year,ru)[0]
            self.assertEqual(av.calendar_heading(title,s,year,ru),
                             f'<span class="streak-length">{n}</span>'+title[len(str(n)):])
            self.assertEqual(av.calendar_heading('13 Dec <preview>',s,year,ru),'13 Dec &lt;preview&gt;')
            self.assertEqual(av.calendar_heading(title,{'days':[1]},year,ru),title)
            self.assertEqual(av.calendar_heading(title,{'days':[0]*length},year,ru),title)

    def test_measured_captions_follow_verified_windows_and_units(self):
        import metric_captions as av
        hours=[0]*24
        hours[0],hours[4],hours[5],hours[23]=2,3,7,7
        face=av.hour_marks(hours,True)
        self.assertIn('05:00–05:59',face)
        self.assertIn('00:00–04:59',face)
        self.assertIn('>5</strong> сообщений',face)
        self.assertNotIn('23:00',face)
        for missing in (None,[],hours[:-1],[0]*24,hours[:-1]+[None]):
            self.assertEqual(av.hour_marks(missing,True),'')
        hours[23]=8
        self.assertIn('23:00–23:59',av.hour_marks(hours,False))
        pair={'insights':'comparison','_comparison':[('claude',4),('codex',4)]}
        self.assertEqual(av.measured_caption(pair,8,True),'')
        pair['_comparison'][0]=('claude',5)
        self.assertIn('>1</strong> сообщение',av.measured_caption(pair,9,True))
        s={'rpg':{'agents':{'claude':{'tools':29}},'native_turns':{'claude':2}}}
        card={'_signal':s,'insights':'terminal','body':'99.9 editor input'}
        face=av.measured_caption(card,999,True)
        self.assertIn('14,5',face)
        self.assertIn('Всего промптов: 2',face)
        self.assertNotIn('99.9',face)
        self.assertEqual(av.measured_caption({'insights':'waiting'},8,True),'')
        self.assertIn('&lt;1',av.overlap_mark('<1s',False))
        self.assertEqual(av.measured_caption({'kind':'text','body':'12:00'},8,True),'')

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
        css=(ROOT/'assets/styles/layout.css').read_text('utf-8')
        player=(ROOT/'assets/js/player.js').read_text('utf-8')
        self.assertIn('background:var(--ribbon)',css)
        self.assertIn('mix-blend-mode:var(--process)',css)
        self.assertIn('draw-radii',css)
        self.assertIn('prefers-reduced-motion:no-preference',css)
        self.assertIn("localStorage.getItem(key)==='off'",player)
        self.assertIn('enabled=!!AudioEngine',player)
        self.assertIn('!e.isTrusted',player)
        self.assertIn('button.contains(e.target)',player)
        self.assertNotIn('new AudioEngine()',player[:player.index('async function start()')])
        self.assertTrue((ROOT/'tests/transition_frames.cjs').exists())

    def test_terminal_uses_only_gross_verified_edits(self):
        import metric_captions as av
        from insight_views import bind_signal
        code={'changes':2,'added':10,'removed':0}
        s={'_atlas':{'code':code}}
        view=av.terminal_edits(s,True)
        for marker in ('Claude Code','+10','−0','2 правки с учётом повторных','Добавлено','Удалено'):
            self.assertIn(marker,view)
        self.assertNotIn('<details',view)
        self.assertIn('Added',av.terminal_edits(s,False))
        self.assertIn('### Claude Code · +10 / −0',av.terminal_edits(s,True,markdown=True))
        for bad in (None, {}, dict(code,changes=0), dict(code,changes=False),dict(code,removed=-1),dict(code,added='10')):
            self.assertEqual(av.terminal_edits({'_atlas':{'code':bad}},True),'')
        self.assertEqual(av.terminal_edits({'rpg':{'agents':{'claude':code}}},True),'')
        story=json.loads(self.story.read_text('utf-8'))
        terminal=next(c for c in story['cards'] if c.get('insights')=='terminal')
        terminal['_terminal_diff']=True
        with self.assertRaisesRegex(ValueError,'renderer'):
            bind_signal(story,self.snapshot)

    def test_polish_strips_editorial_details_from_measured_slides(self):
        from copy_templates import polish
        fake_detail=dict(mode='receipt',label='Токеномика · что в кэше?',
                         sections=[dict(title='Токеномика',text='97,3% из кэша')])
        code_det=dict(mode='receipt',label='Сколько строк кода?',
                      sections=[dict(title='Claude Code · +10 / −2',text='Подтверждённых правок: 2.')])
        price_card={'kind':'rank','insights':'price','kicker':'x','title':'x','body':'x',
                    'detail':fake_detail,'_signal':self.snapshot['signal']}
        term_card={'kind':'rank','insights':'terminal','kicker':'x','title':'x','body':'x',
                   'detail':code_det,'_signal':self.snapshot['signal']}
        story_card={'kind':'text','kicker':'x','title':'x','body':'x','detail':fake_detail}
        polish([price_card,term_card,story_card],True,2026)
        self.assertNotIn('detail',price_card)
        self.assertNotIn('detail',term_card)
        self.assertIn('detail',story_card)
