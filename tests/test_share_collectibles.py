"""Public collectibles bind only reviewed fields from a sealed private snapshot."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts')]
from examples.demo_fixture import sample_native
from render import project_share
from activity_metrics import _labels
import archetypes as crest
from insight_views import FACT_SCENES, _collectibles, bind_signal, facts
from stats_snapshot import FIELD, checksum


VIEWS = ('rhythm', 'heatmap', 'terminal', 'busiest', 'autopilot', 'artifacts', 'class')
CANARY = 'PRIVATE-SIGNAL-CANARY-COVE-43206'


def story(*scenes, config=None):
    cards = [dict(kind='rank', insights=scene, title=scene, kicker=scene) for scene in scenes]
    cards.append(dict(kind='share', title='Share cards', kicker='Share'))
    result = dict(year=2026, language='en', coverage='Only the synthetic test corpus.',
                  cards=cards, share=dict(title='Fixture', signal={'class': True},
                  metrics=[{'metric_id':'prompts', 'label':'Prompts'}]))
    if config is not None:
        result['share']['collectibles'] = config
    return result


class CollectibleFacts(unittest.TestCase):
    def setUp(self):
        self.signal = {
            'hours': [5] + [0]*19 + [15, 15, 15, 0],
            'days': [2]*30 + [0]*335,
            'rpg': {'agents': {'claude': {'tools': 250, 'wild_tools': 100, 'wild_ms': 1000}},
                    'progress': {'streak': 5},
                    'daily': [[5, 25]] + [[1, None]]*29 + [[0, None]]*335},
        }

    def test_priority_ignores_review_order_caps_at_three_and_has_no_unreviewed_fallbacks(self):
        selected = list(reversed(FACT_SCENES))
        self.assertEqual(facts(self.signal, selected), [
            '100 tool calls in one session',
            '5 prompts between midnight and 5 AM',
            '5 days in a row',
        ])
        self.assertEqual(facts(self.signal, ['leverage', 'busiest', 'active', 'peak']), [
            '5.0 tool calls per prompt', '5 sessions on the busiest day', '30 days with prompts',
        ])
        self.assertEqual(facts(self.signal, []), [])
        self.assertEqual(facts(self.signal, ['busiest']), ['5 sessions on the busiest day'])

    def test_no_unearned_stickers_and_earliest_tied_peakhour(self):
        self.signal['hours'][0] = 4
        self.signal['rpg']['agents']['claude'].update(wild_ms=0, tools=30)
        self.signal['rpg']['progress']['streak'] = 4
        self.assertEqual(facts(self.signal, ['wild','midnight','streak','leverage']), [])
        self.assertEqual(facts(self.signal, ['peak']), ['Peak hour: 20:00'])
        self.signal['hours'] = [0]*24
        self.assertEqual(facts(self.signal, ['peak']), [])


class ReviewedCollectibles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.stats = sample_native(cls.work/'fixture')

    def test_strict_booleans_unique_enum_selectors_and_measured_view_gate(self):
        signal = self.stats['signal']
        elected = [{'insights': x} for x in VIEWS]
        for config in ({}, {'clock': 1}, {'clock': False}, {'clock': 'true'},
                       {'facts': ['peak','peak']}, {'facts':'peak'},
                       {'facts':[CANARY]}, {'facts':[{'wild':1000}]},
                       {'year_shape': [0,4]}, {'diff': {'added': 12}},
                       {'x': {'secret': CANARY}}, ['progression']):
            with self.subTest(config=config), self.assertRaises(ValueError):
                _collectibles(config, signal, elected)
        for config in ({'facts':['peak']}, {'tools':True}, {'diff':True},
                       {'clock':True}, {'year_grid':True}):
            with self.subTest(config=config), self.assertRaisesRegex(ValueError, 'earlier SIGNAL scene'):
                _collectibles(config, signal, [{'insights':'class'}])

    def test_all_approved_projects_only_relative_bins_reviewed_statistics_and_labels(self):
        signal = self.stats['signal']
        config = {k: True for k in ('clock','diff','tools','progression','year_grid')}
        config['facts'] = ['leverage','streak','midnight','wild']
        result = _collectibles(config, signal, [{'insights': x} for x in VIEWS])
        p = signal['rpg']['progress']
        self.assertEqual(set(result), {'hour_shape','year_shape','streak_start','streak_length','tools',
            'added','removed','rarity','facts'})
        self.assertEqual(result['streak_length'], p['streak'])
        self.assertEqual(result['streak_start'], p['streak_start'])
        self.assertEqual(result['rarity'],crest.edition(signal['badge_ids'])['rarity'])
        self.assertEqual(result['added'], 46750)
        self.assertEqual(result['removed'], 5060)
        self.assertEqual(len(result['tools']), 4)
        self.assertEqual(result['tools'][0], {'label':'Shell', 'value':9549})
        self.assertEqual(len(result['facts']), 3)
        self.assertEqual(result['facts'][0], '183 tool calls in one session')
        self.assertEqual(result['facts'][2], '21 days in a row')
        for field, private_field, maximum in [('hour_shape','hours',9),('year_shape','days',4)]:
            bins = result[field]
            original = signal[private_field]
            self.assertEqual(len(bins), len(original))
            self.assertEqual(max(bins), maximum)
            self.assertEqual([bool(x) for x in bins], [bool(x) for x in original])
            self.assertNotEqual(bins, original)
        self.assertEqual(_collectibles({'clock': True}, signal, [{'insights':'rhythm'}]),
                         {'hour_shape': result['hour_shape']})

    def test_bind_rejects_rehashed_private_labels_editorial_selectors_and_missing_native_data(self):
        def rejects(data, deck, error):
            with self.assertRaisesRegex(ValueError, error):
                bind_signal(deck, data)

        deck = story('class', config={'progression': True})
        del deck['share']['signal']
        rejects(self.stats, deck, 'share.signal.class approval')
        for value in (False, 1, 'true', {'id': 'private'}):
            deck = story('class')
            deck['share']['signal']['class'] = value
            rejects(self.stats, deck, 'share.signal.class=true')
        deck = story('class')
        deck['cards'][0]['_signal'] = CANARY
        rejects(self.stats, deck, 'Never supply SIGNAL data')

        deck = story('class')
        rejects({}, deck, '--timezone')
        mutated = copy.deepcopy(self.stats)
        mutated['signal']['rpg']['agents']['claude']['models'][CANARY] = 33
        rejects(mutated, story('class'), 'checksum')
        mutated[FIELD] = checksum(mutated)
        rejects(mutated, story('class'), 'canonical collector snapshot')

        legacy = copy.deepcopy(self.stats)
        legacy.pop('atlas',None)  # v1 exports contain no foreground extension
        signal = legacy['signal']
        signal.pop('rpg')
        signal['version'] = 1
        signal['class_id'], signal['badge_ids'] = _labels(signal['hours'], signal['basis'])
        legacy[FIELD] = checksum(legacy)
        rejects(legacy, story('class','autopilot'), 'No verified native observations')
        rejects(legacy, story('class', config={'progression': True}), 'verified RPG class')
        deck = story('class')
        bind_signal(deck, legacy)
        self.assertEqual(deck['share']['signal'],crest.edition(signal['badge_ids'],False))
        self.assertNotIn('collectibles', deck['share'])

    def test_comic_requires_an_exact_public_id(self):
        for value in (True, 1, None, '', 'signal_spin', 'refactor ', 'NEW_CHAT', CANARY,
                      '../refactor', {'id':'automate','text':CANARY}, ['fine']):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'share.echo'):
                project_share({'echo':value})

    def test_curated_art_never_copies_a_private_title_or_a_model_path_to_share(self):
        deck=story('class')
        deck['cards'][0].update(crest_shape='gauntlet', title=CANARY, body=CANARY)
        bind_signal(deck,self.stats)
        self.assertNotIn('archetype',deck['share']['signal'])
        self.assertNotIn(CANARY,json.dumps(project_share(deck['share'])))
        deck=story('class')
        deck['cards'][0]['_crest_title']='Skill Collector'
        with self.assertRaisesRegex(ValueError,'Never supply SIGNAL data'):
            bind_signal(deck,self.stats)

    def test_distinct_choices_override_the_same_badges_and_private_demo_template(self):
        # Three authored, synthetic habits. The measured snapshot stays fixed:
        # testing transport and privacy, not claiming a model quality benchmark.
        deck=json.loads((ROOT/'examples/demo-full-story.json').read_text('utf8'))
        art=next(c for c in deck['cards'] if c.get('insights')=='class')
        meme=next(c['meme'] for c in deck['cards'] if c.get('meme'))
        meme['captions'][0]=CANARY
        stats=self.work/'fixture/stats.json'
        before=stats.read_bytes()
        role=crest.edition(self.stats['signal']['badge_ids'])
        for en,echo,habit in (
            ('Skill Collector','new_chat','Каждый новый проект начинался с поиска и проверки скиллов.'),
            ('Trust, Then Verify','puppet','После каждого «всё готово» ты просил показать повторный тест.'),
            ('Pixel Nitpicker','dont_touch','Ты трижды вернул кнопку на доработку ради ровной базовой линии.'),
        ):
            ru,shape,stem=crest.CURATED[en]
            art.update(title=ru,body=habit+' '+CANARY,crest_shape=shape)
            deck['share'].update(signal={'class':True,'archetype':en},echo=echo)
            with self.subTest(label=en),tempfile.TemporaryDirectory(dir=self.work) as path:
                p=Path(path);spec=p/'story.json';dst=p/'WRAIPPED.html'
                spec.write_text(json.dumps(deck),encoding='utf8')
                result=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),
                    str(spec),str(dst),'--stats',str(stats)],capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                html=dst.read_text('utf8')
                self.assertIn(f'data-motif="{stem}"',html)
                self.assertIn(CANARY,html)
                share=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])['share']
                self.assertEqual(share['signal'],{**role,'archetype':en})
                self.assertEqual(share['echo'],echo)
                self.assertNotIn('meme',share)
                for forbidden in (CANARY,ru,'crest_shape','_crest_title'):
                    self.assertNotIn(forbidden,json.dumps(share,ensure_ascii=False))
                md=dst.with_suffix('.md').read_text('utf8')
                self.assertIn(ru,md)
                self.assertIn(en,md)
                self.assertIn('Комикс выпуска:',md)
                self.assertNotIn('Графический ремикс мема из главы',md)
                self.assertLessEqual(dst.stat().st_size,2_500_000)
        self.assertEqual(before,stats.read_bytes())

    def test_public_payload_canary_cannot_escape_through_share_or_render(self):
        deck = story('rhythm','class', config={'facts':['peak']})
        deck['cards'][0]['body'] = 'Private chapter: ' + CANARY
        deck['share'].update(x={'memo': CANARY, 'timeline':[CANARY]}, not_reviewed=CANARY)
        stats = copy.deepcopy(self.stats)
        stats['notes'] = [CANARY]
        stats[FIELD] = checksum(stats)
        view = copy.deepcopy(deck)
        bind_signal(view, stats)
        sharing = project_share(view['share'])
        self.assertIn(CANARY, view['cards'][0]['body'])
        self.assertEqual(sharing['collectibles'], {'facts':['Peak hour: 23:00']})
        self.assertNotIn(CANARY, json.dumps(sharing))
        with tempfile.TemporaryDirectory(dir=self.work) as name:
            path = Path(name)
            (path/'story.json').write_text(json.dumps(deck), encoding='utf-8')
            (path/'stats.json').write_text(json.dumps(stats), encoding='utf-8')
            html_file = path/'WRAIPPED.html'
            proc = subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),
                str(path/'story.json'),str(html_file),'--stats',str(path/'stats.json')],
                capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr.decode(errors='replace'))
            html = html_file.read_text(encoding='utf-8')
            data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])
        self.assertIn(CANARY, html)
        self.assertIn(CANARY, data['cards'][0]['body'])
        share = data['share']
        self.assertEqual(share['collectibles'], {'facts':['Peak hour: 23:00']})
        self.assertEqual(share['signal'],crest.edition(self.stats['signal']['badge_ids']))
        for key in ('x', 'rpg', 'estimate', 'time_zone', 'basis', 'hour_shape','year_shape','tools'):
            self.assertNotIn('"'+key+'":', json.dumps(share))
        self.assertNotIn(CANARY, json.dumps(share))


if __name__ == '__main__':
    unittest.main()
