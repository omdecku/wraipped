"""Crest contracts. Sealed synthetic data only. No account or personal archive."""
import base64,hashlib,json,re,sys,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import archetypes as crest
from insight_cards import BADGES
from examples.demo_fixture import sample_native
from layout_flow import check_pacing
from render import project_share

class Crest(unittest.TestCase):
    def test_curated_kinetics_and_metal_keep_earned_class_and_baked_fallback(self):
        expected=('swarm','nautilus','swarm','ligature','keycap','ring',
                  'helix','shuttle','iris','folio','bolt','cursor')
        self.assertEqual(tuple(crest.SHAPES[k] for k,*_ in crest.ROLES),expected)
        self.assertEqual(set(crest.KINETIC),{'swarm','nautilus','ligature','ring','shuttle','iris','folio'})
        self.assertEqual(crest.METAL,{'cursor':'conductor','helix':'translator',
                                      'keycap':'workbench','bolt':'voltage','gauntlet':'gauntlet'})
        self.assertTrue(set(crest.KINETIC).isdisjoint(crest.METAL))
        for key,req,names,_ in crest.ROLES:
            shape=crest.SHAPES[key]
            self.assertEqual(crest.edition(req)['class_name'],names[0])
            for ink,_,_ in crest.TIERS:
                art=crest._bound_crest(key,ink,True)
                self.assertIn('data-shape="'+shape+'"',art)
                self.assertEqual(art.count('<canvas class="crest-motion"'),int(shape in crest.KINETIC))
                self.assertEqual(art.count('data-motion="'+shape+'"'),int(shape in crest.KINETIC))
                self.assertIn('src="'+crest._plate(key,ink)+'"',art)
                self.assertEqual(art.count('data:image/'),1)
            if shape in crest.METAL:
                self.assertEqual(base64.b64decode(crest._plate(key,'epic').split(',')[1]),
                    (ROOT/'assets/emblems'/(crest.METAL[shape]+'-epic.webp')).read_bytes())
        self.assertNotEqual(crest.NAMES['conductor'],crest.NAMES['foundry'])
        for ink,*_ in crest.TIERS:
            self.assertEqual(crest._plate('conductor',ink),crest._plate('foundry',ink))
        with self.assertRaises(ValueError):crest._bound_crest('swarm','epic',True)

    def test_curated_models_have_distinct_masks_and_match_the_author_guide(self):
        from collections import Counter
        self.assertEqual(len(crest.ROLES),12)
        self.assertEqual(len(crest.CURATED),24)
        self.assertEqual(len({ru for ru,_,_ in crest.CURATED.values()}),24)
        self.assertEqual(Counter(shape for _,shape,_ in crest.CURATED.values()),
                         {shape:2 for shape in crest.APPROVED_SHAPES})
        guide=(ROOT/'references/ARCHETYPES.md').read_text('utf8')
        self.assertEqual(crest.CURATED['Skill Collector'],('Коллекционер скиллов','gauntlet','gauntlet'))
        masks=set()
        for en,(ru,shape,stem) in crest.CURATED.items():
            self.assertLessEqual(max(len(ru),len(en)),26)
            self.assertTrue(en.isascii() and re.search('[а-яё]',ru))
            self.assertIn(f'| {en} | {ru} | `{shape}` |',guide)
            self.assertRegex(stem,r'^[a-z_]+$')
            inks,alpha=set(),set()
            for tier,*_ in crest.TIERS:
                art=crest._bound_crest('relay',tier,True,shape=shape,archetype=en)
                self.assertIn(f'data-motif="{stem}"',art)
                wire = stem in crest.WIRE
                model = (crest.WIRE if wire else crest.SOLID)[stem]
                self.assertEqual('data-kinetic' in art,wire)
                self.assertEqual(f'data-motion="{model}"' in art,wire)
                self.assertIn(f'data-rarity="{tier}"',art)
                self.assertEqual(art.count('data:image/'),1)
                raw=base64.b64decode(art.split('base64,')[1].split('"')[0],validate=True)
                master = f'opal/{model}.webp' if wire else f'{model}-epic.webp'
                self.assertEqual(raw,(ROOT/'assets/emblems'/master).read_bytes())
                # The last collection is still available for future art direction.
                self.assertTrue((ROOT/'assets/emblems'/f'{stem}-{tier}.webp').is_file())
                self.assertEqual(raw[30:34],b'ALPH')
                length=int.from_bytes(raw[34:38],'little')
                self.assertGreater(length,1024)
                self.assertLess(len(raw),125_000)
                alpha.add(hashlib.sha256(raw[38:38+length]).digest())
                inks.add(hashlib.sha256(raw).digest())
            self.assertEqual(len(inks),1,en)
            self.assertEqual(len(alpha),1,en)
            self.assertTrue(masks.isdisjoint(alpha),en)
            masks.update(alpha)
        self.assertEqual(len(masks),24)
        for choice in ['../bad','gauntlet','Pixel Nitpicker',{},['Skill Collector']]:
            with self.assertRaises(ValueError):
                crest._plate('relay','epic',shape='gauntlet',archetype=choice)

    def test_kinetic_and_metal_prints_share_the_same_immutable_menu(self):
        self.assertEqual(len(crest.WIRE),12)
        self.assertEqual(len(crest.SOLID),12)
        self.assertTrue(set(crest.WIRE).isdisjoint(crest.SOLID))
        self.assertTrue(crest.KINETIC.issubset(crest.WIRE.values()))
        self.assertEqual(len(set(crest.WIRE.values()) | set(crest.SOLID.values())),24)
        self.assertEqual(crest.studio_catalog('../epic'),([],{}))
        items, thumbs = crest.studio_catalog('original')
        self.assertEqual(len(items),24)
        self.assertEqual(set(thumbs),set(crest.SOLID.values()))
        self.assertEqual({i['art'] for i in items if i['wire']},set(crest.WIRE.values()))
        self.assertTrue(all(i['art'] in thumbs for i in items if not i['wire']))
        for tier,*_ in crest.TIERS:
            self.assertEqual((items,thumbs),crest.studio_catalog(tier))
        script = (ROOT/'assets/js/emblem-motion.js').read_text('utf8')
        self.assertIn("paintCrest(canvas,shape,'opal',clock)",script)
        self.assertNotIn('dataset.rarity',script)
        for key in crest.WIRE.values():
            self.assertIn(f"shape==='{key}'",script)

    def test_art_direction_is_separate_from_earned_marks(self):
        req=crest.ROLES[0][1]
        role=crest.edition(req)
        self.assertEqual(role['class_id'],'conductor')
        self.assertEqual(len(crest.APPROVED_SHAPES),12)
        fallback=crest.crest_art(req,True)
        for option in (None, '', '/cursor', 'Cursor', 'cursor.webp', 'unapproved', ['cursor'], {}, True, '../conductor', '<svg>'):
            self.assertEqual(crest.crest_art(req,True,shape=option),fallback)
        for shape in crest.APPROVED_SHAPES:
            face=crest.crest_art(req,True,shape=shape)
            self.assertIn(f'data-shape="{shape}"',face)
            self.assertIn('data-role="conductor"',face)
            self.assertEqual(face.count('class="crest-motion"'),int(shape in crest.KINETIC))
            self.assertEqual(crest.edition(req),role)
        with self.assertRaises(ValueError):
            project_share({'signal':{**role,'crest_shape':'cursor'}})

    def test_same_fixture_two_art_directions_and_legacy_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            snapshot=sample_native(d/'fake')
            src=ROOT/'examples/demo-full-story.json'
            deck=json.loads(src.read_text('utf8'))
            chapter=next(c for c in deck['cards'] if c.get('insights')=='class')
            role=crest.edition(snapshot['signal']['badge_ids'])
            reports=[]
            for j,option in enumerate((None,'cursor','ring',{'url':'unsafe-art-input'})):
                if option is not None:chapter['crest_shape']=option
                spec=d/f'card-{j}.json'
                out=d/f'card-{j}.html'
                spec.write_text(json.dumps(deck),encoding='utf8')
                p=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),str(spec),str(out),
                                  '--stats',str(d/'fake/stats.json')],capture_output=True)
                self.assertEqual(p.returncode,0,p.stderr)
                html=out.read_text('utf8')
                expected=option if j in (1,2) else crest.SHAPES[role['class_id']]
                self.assertIn(f'data-shape="{expected}"',html)
                self.assertIn(crest._plate(role['class_id'],role['rarity'],shape=expected),html)
                self.assertNotIn('unsafe-art-input',html)
                reports.append(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])
                self.assertNotIn('crest_shape',reports[-1])
                self.assertEqual(json.loads(reports[-1])['share']['signal'],role)
            self.assertEqual(len(set(reports)),1)

    def test_eleven_approved_geometries_twelve_roles_four_inks(self):
        # Stock may vary, RGBA and geometry must not, even for legacy classes.
        masks={}
        self.assertGreaterEqual(len(crest.ROLES),12)
        for key,req,_,_ in crest.ROLES:
            colors=set()
            role_masks=set()
            for tier,_,_ in crest.TIERS:
                uri=crest._plate(key,tier)
                self.assertTrue(uri.startswith('data:image/webp;base64,'))
                raw=base64.b64decode(uri.split(',',1)[1],validate=True)
                self.assertLess(len(raw),125_000)
                self.assertEqual(raw[30:34],b'ALPH')
                length=int.from_bytes(raw[34:38],'little')
                self.assertGreater(length,1024)
                role_masks.add(hashlib.sha256(raw[38:38+length]).digest())
                colors.add(hashlib.sha256(raw).digest())
            self.assertEqual(len(colors),1)
            self.assertEqual(len(role_masks),1,'Tier changed projected shape: '+key)
            masks.setdefault(next(iter(role_masks)),set()).add(key)
            ru=crest.crest_art(req,True)
            en=crest.crest_art(list(reversed(req))+list(req),False)
            self.assertEqual(ru.count('<img class="crest-object"'),1)
            self.assertEqual(ru.partition('<figcaption')[0],en.partition('<figcaption')[0])
            self.assertIn('data-form="'+key+'"',ru)
            self.assertNotIn('<ellipse',ru)
            mark=crest.edition(req)
            for title in ('Проверяю кликом','The Click Tester'):
                custom=crest.validate_projected({**mark,'archetype':title})
                self.assertEqual(custom['class_id'],key)
                self.assertEqual(custom['rarity'],mark['rarity'])
        self.assertEqual(len(masks),11)
        self.assertEqual([v for v in masks.values() if len(v)>1],[{'conductor','foundry'}])
        for args in [('../private','epic'),('relay','../private'),('random','original')]:
            with self.assertRaises(ValueError):
                crest._plate(*args)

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

    def test_legacy_redraw_has_to_exist_in_this_story(self):
        self.assertEqual(crest.pick_echo(['drake','buttons','puppet']),'buttons')
        self.assertEqual(crest.pick_echo(['puppet','drake']),'puppet')
        self.assertIsNone(crest.pick_echo([]))
        self.assertIsNone(crest.pick_echo(['unapproved asset']))
        script=(ROOT/'assets/js/studio.js').read_text('utf8')
        self.assertEqual(crest.ECHO_IDS,{'buttons','puppet','drake','fine','charlie','harold',
                                        'dont_touch','three_am','refactor','new_chat','automate','mystery_fix'})
        guide=(ROOT/'references/ARCHETYPES.md').read_text('utf8')
        for key in crest.ECHO_IDS:
            self.assertIn(f'| `{key}` |',guide)
            self.assertEqual(project_share({'echo':key}),{'echo':key})
        for key in crest.ECHO_IDS.union(crest.ECHO_ORDER):
            self.assertIn(key+':[',script)
        body=script.split('function echoPoster(){',1)[1].split('function calendarPrint()',1)[0]
        self.assertNotRegex(body,r'drawImage|document\.|data\.cards|\.caption|\.body|\.subtitle')
        self.assertNotIn('bugFamily',script)

    def test_fresh_cut_rejects_missing_or_merged_stamps_and_binds_finale(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);s=sample_native(d/'fake')
            src=ROOT/'examples/demo-full-story.json'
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
            deck['share']['echo']='../../buttons'
            spec.write_text(json.dumps(deck),encoding='utf8')
            result=render(spec)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'share.echo',result.stderr)

    def test_archetype_stickers_are_tailored_and_numeric_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=sample_native(Path(tmp)/'fake')
            stickers=crest.archetype_stickers(s,2026)
            self.assertEqual(set(stickers),set(crest.CURATED))
            for arch,items in stickers.items():
                self.assertTrue(2<=len(items)<=3,arch)
                self.assertEqual(len(set(items)),len(items),arch)
                for label in items:
                    self.assertRegex(label,r'^(?:\d|Peak hour: \d\d:00)')
            self.assertNotEqual(stickers['Skill Collector'],stickers['Midnight Shipper'])
            self.assertNotEqual(stickers['Clean-Slate Rewriter'],stickers['One-Word Commander'])
            self.assertEqual(crest.archetype_stickers(None,2026),{})
