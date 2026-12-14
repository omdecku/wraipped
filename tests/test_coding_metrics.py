import json, tempfile, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def write(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows),encoding='utf-8')

def stamp(sec):return f'2026-03-01T10:00:{sec:02}Z'

class CollectorTest(unittest.TestCase):
    def test_share_meme_requires_separate_caption_and_local_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            photo=dict(template='puppet',captions=['Private joke CANARY731'])
            cards=[dict(kind='text',layout='meme',meme=photo,kicker='Meme',title='Private scene CANARY731'),
                   dict(kind='share',kicker='Final',title='Share')]
            story=dict(year=2026,coverage='Local',cards=cards,share=dict(title='Overview'))
            (p/'puppet.jpg').write_bytes((ROOT/'assets/images/bg-field.jpg').read_bytes())
            def render():
                (p/'story.json').write_text(json.dumps(story))
                return subprocess.run([sys.executable,str(ROOT/'scripts/render.py'),str(p/'story.json'),str(p/'story.html'),'--memes-dir',tmp],capture_output=True)
            # Without explicit share.meme, private meme title/captions must never auto-populate share
            self.assertEqual(render().returncode,0)
            html=(p/'story.html').read_text(encoding='utf8')
            payload=json.loads(html.split('<script type="application/json" id="data">',1)[1].split('</script>',1)[0])
            self.assertNotIn('meme',payload['share'])
            self.assertNotIn('CANARY731',json.dumps(payload['share']))
            public=dict(template='puppet',title='Public setup')
            story['share']['meme']=public
            self.assertNotEqual(render().returncode,0)
            public['subtitle']='Public punchline'
            self.assertNotEqual(render().returncode,0)
            public['cleared']=True
            self.assertEqual(render().returncode,0)
            recap=(p/'story.md').read_text(encoding='utf8').split('## 02')[1]
            self.assertIn('Public punchline',recap)
            self.assertNotIn('Private joke',recap)
            public['template']='imgflip_123456'
            self.assertNotEqual(render().returncode,0)

    def test_share_screen_keeps_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            share=dict(title='Overview',metrics=[dict(metric_id='sessions',label='Chats')],
                       moments=dict(title='Highlights',metrics=[dict(metric_id='active_days',label='Days')]))
            story=dict(year=2026,coverage='Local',share=share,cards=[dict(kind='share',title='Share',kicker='Final')])
            (p/'story.json').write_text(json.dumps(story))
            (p/'stats.json').write_text(json.dumps(dict(year=2026,synthetic_demo=True,share_metrics=dict(sessions=123,active_days=45))))
            subprocess.run([sys.executable,str(ROOT/'scripts/render.py'),str(p/'story.json'),str(p/'story.html'),'--stats',str(p/'stats.json')],check=True,capture_output=True)
            self.assertIn('id="shareCanvas"',(p/'story.html').read_text(encoding='utf8'))
            md=(p/'story.md').read_text(encoding='utf8')
            for text in ('Overview','Highlights','**123**','**45**'):
                self.assertIn(text,md)

    def test_external_template_offline(self):
        from scripts.fetch_memes import image_url
        self.assertEqual(image_url('193910737'),'https://i.imgflip.com/37g6hd.jpg')
        for bad in ('../etc','123?x','https://example.com','-1',''):
            with self.assertRaises(ValueError):
                image_url(bad)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            meme=dict(template='imgflip_193910737',name='Test template',captions=['Custom caption'])
            story=dict(year=2026,coverage='Local',cards=[dict(kind='text',layout='meme',title='Title',kicker='Meme',meme=meme)])
            (p/'story.json').write_text(json.dumps(story))
            cmd=[sys.executable,str(ROOT/'scripts/render.py'),str(p/'story.json'),str(p/'story.html'),'--memes-dir',tmp]
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            (p/'imgflip_193910737.jpg').write_bytes((ROOT/'assets/images/bg-field.jpg').read_bytes())
            subprocess.run(cmd,check=True,capture_output=True)
            for ext in ('md','html'):
                content=(p/('story.'+ext)).read_text(encoding='utf8')
                self.assertIn('https://imgflip.com/memetemplate/193910737',content)
                self.assertIn('Custom caption',content)
            self.assertIn('<img src="data:image/jpeg;base64,',content)

    def test_windows_dialogues_and_mirrors(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            def msg(i,role,s,**kw):
                return dict(timestamp=stamp(i),type='response_item',payload=dict(type='message',role=role,content=[dict(type='input_text' if role=='user' else 'output_text',text=s)],**kw))
            write(p/'sessions/native.jsonl',[
                msg(1,'user','# AGENTS.md SECRET_CONTEXT'),
                msg(2,'user','First question'),
                msg(3,'assistant','SECRET_INTERNAL',phase='analysis'),
                msg(4,'assistant','Real answer',phase='final_answer'),
                msg(5,'user','Second question')])
            write(p/'sessions/mixed.jsonl',[msg(1,'user','Mirror'),dict(timestamp=stamp(2),type='event_msg',payload=dict(type='user_message',message='Mirror'))])
            write(p/'projects/test.jsonl',[dict(timestamp=stamp(1),type='user',message=dict(content='<task-notification>SECRET_LOG</task-notification>'))])
            out=p/'out'
            subprocess.run([sys.executable,str(ROOT/'scripts/collect.py'),'--no-defaults','--codex-home',tmp,'--claude-home',tmp,'--evidence','--out',str(out)],check=True,capture_output=True)
            stats=json.loads((out/'stats.json').read_text(encoding='utf8'))
            self.assertEqual(stats['sources_user_turns'],{'codex':3})
            scenes=json.loads((out/'scenes.json').read_text(encoding='utf8'))
            self.assertIn(['First question','Real answer','Second question'],[[t['text'] for t in s['turns']] for s in scenes])
            self.assertNotIn('SECRET_', ''.join(f.read_text(encoding='utf8') for f in out.glob('*.json')))

    def test_personal_story_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            cards=[dict(kind='metric',kicker='Days',title='It happened',metric_id='active_days',
                        detail=dict(mode='receipt',label='More',sections=[dict(title='Proof',text='Full context')])),
                   dict(kind='text',kicker='Meme',title='Meanwhile',layout='meme',meme=dict(template='puppet',captions=['Still typing']))]
            (p/'story.json').write_text(json.dumps(dict(year=2026,coverage='Local only',cards=cards)))
            (p/'stats.json').write_text(json.dumps(dict(year=2026,synthetic_demo=True,share_metrics=dict(active_days=37))))
            out=p/'out'
            subprocess.run([sys.executable,str(ROOT/'scripts/render.py'),str(p/'story.json'),str(out/'WRAIPPED.html'),'--stats',str(p/'stats.json')],check=True,capture_output=True)
            self.assertEqual({f.name for f in out.iterdir()},{'WRAIPPED.md','WRAIPPED.html'})
            for f in out.iterdir():
                body=f.read_text(encoding='utf8')
                for phrase in ('It happened','37','Full context','Still typing','Local only'):
                    self.assertIn(phrase,body)

    def test_native_three_agents(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);cl=p/'cl';co=p/'co';ag=p/'ag';out=p/'out'
            def c(i,kind,**kw):return dict(type=kind,timestamp=stamp(i),sessionId='c1',uuid=str(i),cwd='/secret/work',**kw)
            usage=dict(input_tokens=10,output_tokens=20,cache_creation_input_tokens=30,cache_read_input_tokens=40)
            def m(content):return dict(id='message1',model='test-model',usage=usage,content=content)
            write(cl/'projects/p/c1.jsonl',[c(1,'user',message={'content':'Проверь код'}),c(2,'assistant',message=m([{'type':'tool_use','id':'tool1','name':'Bash','input':{'command':'SECRET_COMMAND'}}])),c(3,'assistant',message=m([{'type':'text','text':'Готово'}])),c(4,'user',message={'content':[{'type':'tool_result','tool_use_id':'tool1','is_error':True,'content':'SECRET_TOOL_OUTPUT'}]}),c(5,'user',message={'content':'Переделай это'}),c(6,'system',subtype='compact_boundary'),c(7,'user',isCompactSummary=True,message={'content':'injected summary'})])
            def d(i,kind,**kw):return dict(type=kind,timestamp=stamp(i),payload=kw)
            def u(n):return dict(type='token_count',info={'total_token_usage':{'input_tokens':n,'output_tokens':n,'total_tokens':2*n}})
            rows=[d(1,'session_meta',id='d1',cwd='/secret/repo'),d(2,'turn_context',model='test-codex'),d(3,'event_msg',type='user_message',message='Fix tests'),d(4,'event_msg',**u(5)),d(5,'event_msg',**u(15)),d(6,'event_msg',**u(15)),d(7,'response_item',type='function_call',name='exec_command',call_id='call1',arguments='SECRET_COMMAND'),d(8,'event_msg',type='exec_command_end',call_id='call1',exit_code=1),d(9,'event_msg',type='turn_aborted',turn_id='t1')]
            write(co/'sessions/d1.jsonl',rows);write(co/'archived_sessions/d1-copy.jsonl',rows)
            write(ag/'brain/a1/.system_generated/logs/transcript_full.jsonl',[dict(type='USER_INPUT',source='USER_EXPLICIT',created_at=stamp(10),step_index=0,content='<USER_REQUEST>Сделай красиво</USER_REQUEST><SYSTEM>SECRET_CONTEXT</SYSTEM>'),dict(type='PLANNER_RESPONSE',source='MODEL',created_at=stamp(11),step_index=1,content='Сделал',thinking='SECRET_THOUGHT',input_tokens=120,output_tokens=30,cache_read_tokens=60,tool_calls=[{'name':'write_to_file'}]),dict(type='USER_INPUT',source='SYSTEM',created_at=stamp(12),step_index=2,content='SECRET_INJECTION')]);write(ag/'brain/a1/.system_generated/logs/transcript.jsonl',[dict(type='USER_INPUT',source='USER_EXPLICIT',created_at=stamp(13),content='DUPLICATE_COMPACT')])
            subprocess.run([sys.executable,str(ROOT/'scripts/collect.py'),'--no-defaults','--claude-home',str(cl),'--codex-home',str(co),'--antigravity-home',str(ag),'--year','2026','--out',str(out),'--evidence'],check=True,capture_output=True)
            stats=json.loads((out/'stats.json').read_text());m=stats['share_metrics'];self.assertEqual(stats['user_turns'],4);self.assertEqual(m['claude_tool_calls'],1);self.assertEqual(m['claude_tool_errors'],1);self.assertEqual(m['claude_observed_token_volume'],100);self.assertEqual(m['codex_observed_token_delta'],20);self.assertEqual(m['codex_tool_calls'],1);self.assertEqual(m['codex_nonzero_exits'],1);self.assertEqual(m['codex_aborted_turns'],1);self.assertEqual(m['antigravity_tool_calls'],1);self.assertEqual(m['claude_compactions'],1)
            self.assertTrue(json.loads((out/'revision-evidence.json').read_text()));self.assertNotIn('SECRET_', ''.join(f.read_text() for f in out.glob('*.json')))
            self.assertNotIn('antigravity_observed_token_volume',m);self.assertEqual(m['antigravity_reported_input'],120);self.assertEqual(m['antigravity_reported_output'],30);self.assertEqual(m['antigravity_reported_cache_read'],60)

    def test_no_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable,str(ROOT/'scripts/collect.py'),'--no-defaults','--out',tmp],check=True,capture_output=True)
            s=json.loads((Path(tmp)/'stats.json').read_text());self.assertEqual(s['share_metrics'],{});self.assertEqual(s['user_turns'],0)

if __name__=='__main__':unittest.main()
