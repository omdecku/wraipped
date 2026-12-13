"""Crest contracts. Sealed synthetic data only. No account or personal archive."""
import json,re,sys,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import crest
from signal_cards import BADGES
from examples.signal_fixture import sample_native
from rhythm import check_pacing
from render import project_share

class Crest(unittest.TestCase):
    def test_badge_criteria_not_population_or_actor_rank(self):
        for n,tier in [(0,'original'),(5,'original'),(6,'rare'),(11,'rare'),
                       (12,'epic'),(17,'epic'),(18,'legendary'),(22,'legendary')]:
            marks=list(BADGES)[:n]
            x=crest.edition(marks)
            self.assertEqual(x['rarity'],tier)
            self.assertEqual(set(x),{'class_id','class_name','rarity'})
            self.assertEqual(x,crest.edition(list(reversed(marks))+marks))
            self.assertNotIn('level',crest.crest_art(marks,True).lower())
            self.assertEqual(crest.crest_art(marks,True).count('class="crest-flare"'),1+n//6)
        self.assertEqual(crest.edition([],False)['rarity'],'original')
        self.assertEqual(crest.edition(['triple-stack','quick-relay'])['class_id'],'switchboard')
        self.assertEqual(crest.edition(['triple-stack','quick-relay','autopilot'])['class_id'],'conductor')

    def test_competing_badges_and_missing_evidence(self):
        for key,req,names,_ in crest.ROLES:
            self.assertTrue(set(req)<=set(BADGES))
            self.assertEqual(crest.edition(req)['class_id'],key)
            self.assertEqual(crest.describe(req,True)[0],names[1])
            self.assertEqual(crest.edition(req)['class_name'],names[0])
        mark=crest.edition(['week-streak'])
        self.assertEqual(crest.validate_projected(mark),mark)
        custom_share=project_share({'title':'T','subtitle':'S','signal':{**mark,'archetype':'Chief Vibe Inspector'}})
        self.assertEqual(custom_share['signal']['archetype'],'Chief Vibe Inspector')
        card={'title':'Инспектор вайбкода','body':'Проверяет бэктест раньше новых скиллов.'}
        crest.apply_copy(card,['week-streak'],True,True)
        self.assertEqual(card['title'],'Инспектор вайбкода')
        self.assertEqual(card['rubric'],'Твой архетип')
        blank={'title':'Твой архетип','body':''}
        crest.apply_copy(blank,['week-streak'],True,True)
        self.assertEqual(blank['title'],crest.describe(['week-streak'],True,True)[0])
        for override in ({'level':1},{'class_name':'personal caption'},{'rarity':'fake'},{'badge_ids':[]},{'xp':1}):
            with self.assertRaises(ValueError):
                project_share({'signal':{**mark,**override}})

    def test_redraw_has_to_exist_in_this_story(self):
        self.assertEqual(crest.pick_echo(['drake','buttons','puppet']),'buttons')
        self.assertEqual(crest.pick_echo(['puppet','drake']),'puppet')
        self.assertIsNone(crest.pick_echo([]))
        self.assertIsNone(crest.pick_echo(['unapproved asset']))
        script=(ROOT/'assets/studio.js').read_text('utf8')
        for key in crest.ECHO_ORDER:self.assertIn(key+':[',script)
        body=script.split('function echoPoster(){',1)[1].split('function calendarPrint()',1)[0]
        self.assertNotRegex(body,r'drawImage|document\.|data\.cards|\.caption|\.body|\.subtitle')
        self.assertNotIn('bugFamily',script)

    def test_fresh_cut_rejects_missing_or_merged_stamps_and_binds_finale(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);s=sample_native(d/'fake')
            src=ROOT/'examples/signal-rpg-story.json'
            deck=json.loads(src.read_text('utf8'));cards=deck['cards']
            check_pacing(cards,s)
            with self.assertRaises(ValueError):
                check_pacing([c for c in cards if c.get('insights')!='badges'],s)
            with self.assertRaises(ValueError):
                check_pacing([c for c in cards if c.get('insights')!='badges']+[next(c for c in cards if c.get('insights')=='badges')],s)
            stats=d/'fake/stats.json';before=stats.read_bytes()
            out=d/'WRAIPPED.html'
            def render(path):
                return subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),str(path),str(out),
                     '--stats',str(stats)],capture_output=True)
            result=render(src)
            self.assertEqual(result.returncode,0,result.stderr)
            html=out.read_text('utf8');md=out.with_suffix('.md').read_text('utf8')
            payload=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])
            self.assertEqual(payload['share']['echo'],'signal_spin')
            self.assertEqual(payload['share']['signal'],crest.edition(s['signal']['badge_ids']))
            self.assertNotRegex(md+json.dumps(payload),r'(?i)\b(?:xp|level|lvl)\b|границы уровня')
            self.assertLessEqual(len(html.encode('utf-8')),2_500_000)
            self.assertEqual(html.count('class="field-negative"'),1)
            self.assertEqual(html.count('class="rpg-medal"'),22)
            self.assertEqual(html.count('class="signal-visual crest"'),1)
            self.assertNotIn('data-xp=',html)
            self.assertRegex(html,r'layout-badges [^>]+>.*?class="rpg-wall"|layout-badges [^>]+>.*?class="signal-visual rpg-wall"')
            self.assertNotIn('rpg-medal',re.search(r'<section class="slide [^>]+layout-class .*?</section>',html,re.S)[0])
            self.assertEqual(before,stats.read_bytes())
            spec=d/'unapproved.json'
            deck['share']['echo']='buttons'
            spec.write_text(json.dumps(deck),encoding='utf8')
            result=render(spec)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'internal artwork fields',result.stderr)
