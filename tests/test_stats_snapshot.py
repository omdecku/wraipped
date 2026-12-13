import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class SnapshotTests(unittest.TestCase):
    def test_evidence_mode_keeps_exact_stats_and_renderer_rejects_recounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            raw=p/'archive.jsonl'
            def turn(i,session,text):
                return dict(timestamp=f'2026-03-01T10:00:0{i}Z',role='user',session=session,text=text)
            records=[turn(1,'one','Repeat this'),turn(2,'two','Repeat this')]
            raw.write_text('\n'.join(json.dumps(t) for t in records),encoding='utf-8')
            base=[sys.executable,'-B',str(ROOT/'scripts/collect.py'),'--no-defaults','--export',str(raw)]
            for name,extra in (('counts',[]),('evidence',['--evidence'])):
                subprocess.run(base+['--out',str(p/name)]+extra,check=True,capture_output=True)
            file=p/'counts/stats.json'
            self.assertEqual(file.read_bytes(),(p/'evidence/stats.json').read_bytes())
            stats=json.loads(file.read_text(encoding='utf-8'))
            self.assertGreater(stats['user_turns'],0)
            self.assertFalse((p/'counts/repeated-phrases.json').exists())
            self.assertTrue((p/'evidence/repeated-phrases.json').is_file())
            story=dict(year=2026,coverage='UTC only here',
                share=dict(title='Overview',scope='Available sessions · UTC',metrics=[dict(metric_id='sessions',label='Sessions (UTC)')]),
                cards=[dict(kind='rank',layout='timeline',insights='activity',title='Activity',kicker='Activity'),
                       dict(kind='share',title='Posters',kicker='Posters')])
            (p/'story.json').write_text(json.dumps(story),encoding='utf-8')
            cmd=[sys.executable,'-B',str(ROOT/'scripts/render.py'),str(p/'story.json'),str(p/'stage/out.html'),'--stats',str(file)]
            result=subprocess.run(cmd,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            md=(p/'stage/out.md').read_text(encoding='utf-8')
            self.assertEqual(md.count('UTC'),1)
            stats['share_metrics']['sessions']+=1
            file.write_text(json.dumps(stats),encoding='utf-8')
            failure=subprocess.run(cmd,capture_output=True)
            self.assertNotEqual(failure.returncode,0)
            self.assertIn(b'unmodified stats.json',failure.stderr)
