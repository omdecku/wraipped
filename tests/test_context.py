import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))


class ContextTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root/'out'
        self.file = self.root/'sample.jsonl'
        self.rows = []

    def run_cli(self,*args,ok=True):
        self.file.write_text('\n'.join(json.dumps(x) for x in self.rows),encoding='utf8')
        cmd = [sys.executable,'-B',str(ROOT/'scripts/collect.py'),'--no-defaults',
               '--out',str(self.out),'--export',str(self.file),*args]
        proc = subprocess.run(cmd,capture_output=True,text=True)
        if ok:
            self.assertEqual(proc.returncode,0,proc.stderr)
        else:
            self.assertNotEqual(proc.returncode,0)
        return proc.stdout

    def add(self,text,role='user',sid='one',project='E:/sample/north'):
        self.rows.append(dict(text=text,role=role,session=sid,cwd=project,
                              timestamp=f'2026-02-01T10:00:{len(self.rows):02}Z'))

    def inspect(self,action,*args):
        return json.loads(self.run_cli('--evidence','--explore',action,*args))['result']['items']

    def test_phrase_counts_are_bound_to_short_user_turns_only(self):
        from stats_snapshot import phrase_digest
        from copy_templates import bind_phrases, phrase_scene
        for text in ['Red kite!', 'red kite', 'Red KITE?', 'Keep going', 'keep going', 'the and', 'the and',
                     'Read instructions', 'Read instructions', 'this@example.net', 'this@example.net',
                     'a pasted\nparagraph','a pasted\nparagraph']:
            self.add(text)
        self.rows.append(dict(self.rows[0]))
        self.add('Red kite',role='assistant')
        self.run_cli()
        raw=(self.out/'stats.json').read_bytes()
        self.assertNotIn(b'red kite',raw.lower())
        self.run_cli('--evidence')
        self.assertEqual(raw,(self.out/'stats.json').read_bytes())
        stats=json.loads(raw)
        path=self.out/'phrase-candidates.json'
        rows=json.loads(path.read_bytes())
        self.assertEqual(rows,[dict(text='red kite',count=3),dict(text='keep going',count=2)])
        self.assertEqual(stats['phrase_digest_v1'],phrase_digest(rows))
        story=dict(cards=[dict(kind='share')],composition='rhythm',phrase_picks=[2,1])
        bind_phrases(story,stats,self.out/'stats.json')
        result=phrase_scene(story['cards'][0],0,False)
        self.assertIn('Red kite',result)
        self.assertIn('×2',result)
        self.assertNotIn('<details',result)
        rows[0]['count']+=1
        path.write_text(json.dumps(rows),'utf8')
        with self.assertRaisesRegex(ValueError,'does not match'):
            bind_phrases(dict(story,cards=[dict(kind='share')]),stats,self.out/'stats.json')

    def test_calendar_precedes_portrait_limit_and_preserves_gaps(self):
        for i in range(22):
            self.add('Build the project',project=f'E:/sample/private-{i}')
        self.add('Return to the first one',project='E:/sample/private-0')
        self.rows[-1]['timestamp']='2026-04-04T15:00:00Z'
        self.add('Unknown workspace',project=None)
        self.add('Response only',role='assistant')
        self.run_cli('--evidence')
        path=self.out/'project-months.json'
        rows=json.loads(path.read_text())
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(r['prompts'] for r in rows),24)
        self.assertEqual({r['month'] for r in rows},{'2026-02','2026-04'})
        self.assertEqual(sum(r['project'] is None for r in rows),1)
        self.assertNotIn('private-',path.read_text())
        self.rows.reverse()
        self.run_cli('--evidence')
        self.assertEqual(rows,json.loads(path.read_text()))

    def test_project_eras_count_unique_sessions_not_prompts(self):
        from project_eras import project_eras
        self.add('Start the design',sid='shared',project='E:/sample/main')
        self.add('Check the page',sid='shared',project='E:/sample/main/ui')
        self.add('Review the design',sid='second',project='E:/sample/main')
        for _ in range(5):
            self.add('More changes',sid='long',project='E:/sample/other')
        self.run_cli('--evidence')
        from context_engine import project_id
        names={project_id('E:/sample/'+k):v for k,v in [('main','A'),('main/ui','A'),('other','B')]}
        rows=json.loads((self.out/'project-months.json').read_text())
        main=next(r for r in rows if names[r['project']]=='A')
        extra=dict(main,month='2026-03',session_ids=['new',main['session_ids'][0]],sessions=2)
        periods=project_eras([extra,*rows,dict(extra,month='2026-05')],names)
        self.assertEqual(periods,[dict(start='2026-02',end='2026-03',projects=['A'],sessions_per_project=3),
                                  dict(start='2026-05',end='2026-05',projects=['A'],sessions_per_project=2)])

    def test_era_ties_are_stable_and_capped(self):
        from project_eras import project_eras
        rows=[dict(month='2026-04',project=n,prompts=1+(n=='D'),sessions=1,session_ids=[n]) for n in 'CBAD']
        self.assertEqual(project_eras(rows,{n:n for n in 'ABCD'})[0]['projects'],['D','A','B'])

    def test_long_turn_search_and_reread(self):
        self.add('Сделай печатный макет для курьера')
        self.add('В макете изменил размер','assistant')
        self.add('описание '*170+'Проверил в цехе, заработало! '+ 'после '*300+'заключение')
        self.run_cli('--evidence')
        portrait = json.loads((self.out/'portrait.json').read_text(encoding='utf8'))
        self.assertIn('заработало',portrait['candidates'][0]['reaction']['text'])
        self.assertNotIn('E:/sample',str(portrait))
        item = self.inspect('search','--query','заключение')[0]
        self.assertIn('заключение',item['text'])
        self.assertIn('заключение',self.inspect('around','--ref',item['id'],'--start',str(item['start']))[-1]['text'])
        self.assertEqual(len(self.inspect('episode','--ref',item['id'])),3)

    def test_project_and_reversal(self):
        self.add('Check depot barcode rendering')
        self.add('Verified the layout','assistant')
        self.add('Rolled back depot barcode printing',sid='two',project='e:\\SAMPLE\\north')
        self.add('Check depot barcode again',sid='third',project='E:/different/north')
        self.add('New task: design sign in',sid='two')
        self.add('yes',sid='two')
        projects = self.inspect('projects')
        self.assertEqual(len(projects),2)
        tasks = self.inspect('timeline','--project',projects[0]['project'])
        self.assertEqual([x['cue'] for x in tasks],['assistant_report','reversal','unknown'])
        self.assertEqual(tasks[-1]['turns'],2)
        links = self.inspect('related','--ref',tasks[0]['id'])
        self.assertEqual([x['id'] for x in links],[tasks[1]['id']])
        self.assertFalse(self.out.exists())

    def test_stats_only_and_unknown_project(self):
        for sid in ('a','b'):
            self.add('Always compare print drafts',sid=sid,project=None)
            self.add('I will verify manually',role='assistant',sid=sid,project=None)
        self.run_cli()
        self.assertEqual([x.name for x in self.out.iterdir()],['stats.json'])
        self.run_cli('--explore','projects',ok=False)
        self.run_cli('--evidence')
        portrait = json.loads((self.out/'portrait.json').read_text(encoding='utf8'))
        self.assertEqual(portrait['phrases'][0]['episodes'],2)
        self.assertFalse(portrait['candidates'][0]['possible_links'])
        self.assertEqual(portrait['assistant_phrases'][0]['normalized'],'i will verify')
        self.assertEqual(portrait['phrases'][0]['first_span'],[0,20])

    def test_mixed_mirrors_and_repeats(self):
        d = self.root/'sessions'
        d.mkdir()
        records = []
        def emit(kind,payload):
            records.append(dict(type=kind,payload=payload,timestamp=f'2026-01-03T03:01:{len(records):02}Z'))
        emit('session_meta',dict(id='q',cwd='/tmp/demo'))
        emit('event_msg',dict(type='user_message',message='again'))
        emit('response_item',dict(type='message',role='user',content='again'))
        emit('response_item',dict(type='message',role='user',content='again'))
        emit('response_item',dict(type='message',role='user',content='## Update label'))
        emit('event_msg',dict(type='agent_message',message='ok'))
        emit('response_item',dict(type='message',role='assistant',phase='analysis',content='HIDDEN'))
        emit('response_item',dict(type='message',role='assistant',phase='final_answer',content='User-visible answer'))
        emit('event_msg',[])
        (d/'rolling.jsonl').write_text('\n'.join(json.dumps(x) for x in records))
        self.run_cli('--codex-home',str(self.root),'--evidence')
        stats = json.loads((self.out/'stats.json').read_text(encoding='utf8'))
        self.assertEqual((stats['user_turns'],stats['assistant_records']),(3,2))
        self.assertNotIn('HIDDEN',self.run_cli('--codex-home',str(self.root),'--evidence','--explore','search','--query','HIDDEN'))

    def test_session_edges_include_other_tasks_without_merging(self):
        for i in range(10):
            self.add(f'New task: label {i}')
        self.add('Other session',sid='two')
        self.run_cli('--evidence')
        portrait = json.loads((self.out/'portrait.json').read_text(encoding='utf8'))
        tasks = self.inspect('timeline')
        rows = self.inspect('edges','--ref',tasks[4]['id'])
        self.assertEqual([x['text'] for x in rows],[f'New task: label {i}' for i in (0,1,2,7,8,9)])
        self.assertEqual(len({x['episode'] for x in rows}),6)
        self.assertEqual(rows,portrait['session_edges'][rows[0]['session']])
        self.assertEqual(len(self.inspect('edges','--ref',tasks[-1]['request']['id'])),1)

    def test_empty_and_pagination(self):
        self.assertEqual(self.inspect('projects'),[])
        self.add('Now compare A')
        self.add('Now compare B',sid='second')
        self.assertEqual(len(self.inspect('tasks','--offset','1')),1)
        self.run_cli('--evidence','--explore','episode','--ref','unknown',ok=False)
