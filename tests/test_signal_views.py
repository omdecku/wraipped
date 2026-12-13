"""Black-box checks for private/public separation; synthetic data only."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from examples.make_signal_demo import sample
from stats_snapshot import checksum, FIELD


class SignalViews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.canonical = sample(cls.work)
        cls.example = json.loads((ROOT/'examples/signal-story.json').read_text(encoding='utf8'))

    def setUp(self):
        self.stats = copy.deepcopy(self.canonical)
        self.story = copy.deepcopy(self.example)

    def render(self, *args, fail=None):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            for filename, value in (('story.json', self.story), ('stats.json', self.stats)):
                (path/filename).write_text(json.dumps(value), encoding='utf8')
            html = path/'WRAIPPED.html'
            result = subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),
                str(path/'story.json'),str(html),'--stats',str(path/'stats.json'), *args],
                capture_output=True)
            if fail:
                self.assertNotEqual(result.returncode,0)
                self.assertIn(fail, result.stderr.decode(errors='replace'))
                self.assertFalse(html.exists())
                self.assertFalse(html.with_suffix('.md').exists())
                return
            self.assertEqual(result.returncode,0,result.stderr)
            doc = html.read_text(encoding='utf8')
            md = html.with_suffix('.md').read_text(encoding='utf8')
            data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',doc,re.S)[1])
            return doc, md, data

    def test_second_beat_keeps_exact_collector_metric_and_static_washer(self):
        fixture=json.loads((ROOT/'examples/signal-rpg-story.json').read_text(encoding='utf8'))
        card=self.story['cards'][1]=copy.deepcopy(fixture['cards'][1])
        self.assertEqual((card['kind'],card['layout'],card['metric_id']),('metric','cycle','sessions'))
        doc,md,data=self.render()
        raw=str(self.stats['share_metrics']['sessions'])
        self.assertEqual(data['cards'][1]['metric'],raw)
        chapter=doc.split('data-index="1"',1)[1].split('data-index="2"',1)[0]
        self.assertEqual(chapter.count('class="cycle-drum"'),1)
        self.assertEqual(chapter.count('class="metric-value"'),1)
        self.assertIn('>'+raw+'</div>',chapter)
        self.assertIn(raw,md.split('## ')[2])

    def test_cycle_is_not_a_literal_measurement_or_a_meme_slot(self):
        self.story['cards'][1]=dict(kind='metric',kicker='Test',title='Title',layout='cycle')
        card=self.story['cards'][1]
        self.render(fail='Cycle requires')
        card.update(metric_id='sessions',metric='777')
        self.render(fail='Invalid measured story metric')
        del card['metric']
        for k,v in [('visual','afterglow'),('meme',{'template':'buttons'}),('insights','class')]:
            card[k]=v
            self.render(fail='Cycle requires')
            del card[k]

    def test_self_contained_synthetic_edition_respects_budget_and_exact_bins(self):
        doc,md,data = self.render()
        self.assertLessEqual(len(doc.encode('utf8')),2_500_000)
        self.assertNotRegex(doc, r'<(?:script|img|link)\b[^>]*(?:src|href)="https?://|@import|url\([^\)]*https?://')
        self.assertNotRegex(doc, r'__(?:[A-Z_]{3,})__|data:audio/')
        self.assertEqual(doc.count('data:font/woff;base64,'),2)
        self.assertEqual(doc.count('data-index="'),len(self.story['cards']))
        self.assertEqual(md.count('\n## '),len(self.story['cards'])+1)
        self.assertIn('Амбассадор трёх окон',md)
        self.assertIn('**23:00** · 705',md)
        self.assertIn('**2 авг** · 56',md)
        self.assertTrue(data['share']['sample'])
        numbers = list(map(int,re.findall(r'data-bin="(\d+)"',doc)))
        self.assertEqual(numbers,self.stats['signal']['hours'] + self.stats['signal']['days'])
        self.assertEqual(doc.count('class="signal-badge"'),0)
        self.assertIn('DEMO · SYNTHETIC DATA',doc)
        self.assertIn('DEMO · SYNTHETIC DATA',md)
        self.assertNotIn(str(self.work),doc+md)

    def test_projection_drops_extras_and_never_promotes_chapter_or_time_series(self):
        canary = 'UNAPPROVED_CANARY'
        self.story['unknown'] = canary
        self.story['cards'][0]['private_metadata'] = canary
        self.story['share']['unknown'] = canary
        self.story['share']['moments']['unknown'] = canary
        self.story['share']['metrics'][0]['notes'] = canary
        self.story['cards'][1]['body'] = 'PRIVATE_BODY </script> 🔒'
        doc,md,data = self.render()
        self.assertNotIn(canary,md+doc)
        self.assertIn('PRIVATE_BODY &lt;/script&gt;',doc)
        self.assertNotIn('PRIVATE_BODY',json.dumps(data['share']))
        for key in ('basis','family_turns','time_zone','hours','days','_activity','_signal'):
            self.assertNotIn('"'+key+'":',json.dumps(data))
        self.assertEqual(data['share']['signal'],dict(class_id='switchboard',class_name='Triple-Stack Enjoyer',rarity='original'))
        del self.story['share']['signal']
        doc,md,data = self.render()
        self.assertNotIn('signal',data['share'])
        self.assertNotIn('Triple-Stack Enjoyer',md)
        self.assertIn('Один вопрос. Три дежурных.',doc)
        self.assertIn('Амбассадор трёх окон',md)

    def test_tampering_changing_scope_or_forging_labels_fails_before_output(self):
        self.stats['signal']['hours'][1]+=1
        self.render(fail='checksum')
        self.stats[FIELD]=checksum(self.stats)
        self.render(fail='canonical collector')
        self.stats = copy.deepcopy(self.canonical)
        self.story['share']['signal']={'class':True,'class_name':'Fake developer'}
        self.render(fail='share.signal.class')
        self.story['share']['signal']={'class':True}
        self.story['cards']=[c for c in self.story['cards'] if c.get('insights')!='class']
        self.render(fail='introduce the measured class')
        self.story = copy.deepcopy(self.example)
        self.story['cards'][0]['_signal'] = {}
        self.render(fail='Never supply SIGNAL data')
        self.story = copy.deepcopy(self.example)
        self.story['share']['caption']='Internal draft: someone@example.test'
        self.render(fail='Unsafe public field')

    def test_quiz_requires_one_answer_matching_the_following_bound_metric(self):
        quiz = next(c for c in self.story['cards'] if c.get('layout')=='quiz')
        quiz['items'][1]['value'] = 9999
        self.render(fail='matching bound next metric')
        quiz['items'][1]['value'] = self.stats['share_metrics']['one_word_prompts']
        quiz['items'][2]['value'] = quiz['items'][1]['value']
        self.render(fail='matching bound next metric')

    @unittest.skipUnless((ROOT/'assets/memes/puppet.jpg').exists(), 'optional local meme JPEGs omitted in public repo')
    def test_meme_export_requires_clearance_and_floor_needs_verified_templates(self):
        args = ['--memes-dir', str(self.work), '--min-internet-memes', '2']
        for j, key in enumerate(('puppet', 'charlie')):
            self.story['cards'].insert(-1, dict(kind='text', kicker='Mock', title='Mock',
                meme=dict(template=key, captions=[f'PRIVATE CAPTION {j}'])))
        # An original optical texture substituted for a real template cannot meet the floor,
        # even though its bytes form a valid JPEG. Delete the run-owned override to use the pin.
        substitute = self.work/'charlie.jpg'
        substitute.write_bytes((ROOT/'assets/signal-field.jpg').read_bytes())
        self.render(*args, fail='1 verified embedded images')
        substitute.unlink()
        doc,md,player = self.render(*args)
        self.assertNotIn('meme',player['share'])
        self.assertIn('PRIVATE CAPTION 0',md)
        self.assertEqual(doc.count('src="data:image/jpeg;base64,'),2)
        self.assertIn('https://i.imgflip.com/1hqk3u.jpg', doc)
        self.assertIn('https://i.imgflip.com/1hqk3u.jpg', md)
        self.story['share']['meme']=dict(title='QA',subtitle='Fixture',template='puppet')
        for flag in (None,False,1,'true'):
            if flag is not None:
                self.story['share']['meme']['cleared']=flag
            doc,md,data = self.render(*args)
            self.assertNotIn('meme',data['share'])
            self.assertIn('не для экспорта',md)
            self.assertNotIn('PRIVATE CAPTION',json.dumps(data['share']))
        self.story['share']['meme']['cleared']=True
        doc,md,data = self.render(*args)
        self.assertEqual(data['share']['meme'],self.story['share']['meme'])
        self.assertNotIn('PRIVATE CAPTION',json.dumps(data['share']))
        self.story['share']['meme']['template']='imgflip_900003'
        self.render(*args,fail='embedded story template')

    def test_legacy_or_sparse_snapshot_cannot_invent_new_features(self):
        self.stats.pop('signal')
        self.stats[FIELD]=checksum(self.stats)
        self.render(fail='--timezone')
        self.story['cards']=[dict(kind='rank', insights='class',kicker='Class',title='Test')]
        self.story.pop('share')
        from signal_metrics import SignalMetrics, resolve_timezone
        from datetime import datetime, timezone
        m=SignalMetrics(2026,resolve_timezone('UTC'))
        m.add('codex', datetime(2026,1,1,tzinfo=timezone.utc))
        self.stats.update(signal=m.result(),user_turns=1,sources_user_turns={'codex':1})
        self.stats[FIELD]=checksum(self.stats)
        self.render(fail='Not enough observations')


if __name__ == '__main__':
    unittest.main()
