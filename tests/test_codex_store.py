"""Storage migrations must not create missing dates, duplicate prompts or read reasoning."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from codex_store import CodexHistory
from native_store import snapshot


class CodexStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root/'.codex'
        self.home.mkdir()
        self.meta = sqlite3.connect(self.home/'state_5.sqlite')
        self.meta.execute('CREATE TABLE threads(id TEXT,source TEXT,created_at INTEGER,cwd TEXT,model TEXT)')
        self.db = sqlite3.connect(self.home/'thread_history_1.sqlite')
        self.db.executescript('''
            CREATE TABLE thread_items(thread_id TEXT,turn_id TEXT,item_id TEXT,rollout_ordinal INTEGER,
              created_at_ms INTEGER,started_at_ms INTEGER,completed_at_ms INTEGER,item_json TEXT,item_type TEXT);
            CREATE TABLE thread_turns(thread_id TEXT,turn_id TEXT,status TEXT,completed_at INTEGER);
        ''')
        self.addCleanup(self.meta.close)
        self.addCleanup(self.db.close)
        self.thread('main')

    def thread(self, sid, source='vscode'):
        self.meta.execute('INSERT INTO threads VALUES(?,?,?,?,?)', (sid,source,1795302000,'/private/fixture','gpt-5.2'))
        self.meta.commit()

    def item(self, typ, key, time='2026-11-23T12:00:00+00:00', sid='main', **extra):
        ms = int(datetime.fromisoformat(time).timestamp()*1000)
        ordinal = self.db.execute('SELECT count(*) FROM thread_items').fetchone()[0]
        obj = dict(type=typ,id=key,**extra)
        self.db.execute('INSERT INTO thread_items VALUES(?,?,?,?,?,?,?,?,?)',
                        (sid,'turn',key,ordinal,ms,ms,ms+100,json.dumps(obj),typ))
        self.db.commit()

    def user(self, key, **kw):
        self.item('userMessage',key,content=[dict(type='text',text='Check this change')],**kw)

    def collect(self, *flags, defaults=False):
        env = dict(os.environ, HOME=str(self.root),USERPROFILE=str(self.root))
        for key in ('CLAUDE_CONFIG_DIR','CODEX_HOME','APPDATA','LOCALAPPDATA','XDG_CONFIG_HOME','XDG_DATA_HOME'):
            env[key] = str(self.root/key)
        out = self.root/'out'
        command = [sys.executable,'-B',str(ROOT/'scripts/collect.py'),'--out',str(out),'--timezone=+05:00']
        if not defaults:
            command += ['--no-defaults','--codex-home',str(self.home)]
        run = subprocess.run(command+list(flags),capture_output=True,env=env)
        self.assertEqual(run.returncode,0,run.stderr.decode(errors='replace'))
        return json.loads((out/'stats.json').read_text(encoding='utf-8'))

    def test_sqlite_only_migration_recovers_thirteen_dates_and_native_tools(self):
        from datetime import date,timedelta
        for i in range(13):
            day = date(2026,11,22)+timedelta(days=i)
            self.user('user-'+str(i),time=str(day)+'T12:00:00+00:00')
        self.thread('child',json.dumps({'subagent':{'thread_spawn':{'parent_thread_id':'main'}}}))
        self.user('child-user',sid='child')
        self.item('reasoning','hidden',summary=['CANARY_PRIVATE_REASONING'])
        self.item('agentMessage','visible-old',text='An older visible reply',phase=None)
        self.item('subAgentActivity','spawn-1',kind='started',agentThreadId='child')
        self.item('commandExecution','call-1',command='git status -- private-canary',status='completed',exitCode=0,
                  aggregatedOutput='CANARY_PRIVATE_OUTPUT',time='2026-11-23T12:00:01+00:00')
        self.item('fileChange','patch-1',changes=[dict(path='/private/file',kind=dict(type='update'),diff='@@ -1 +1 @@\n-old\n+new')],
                  status='completed',time='2026-11-23T12:00:02+00:00')
        data = self.collect()
        self.assertEqual(data['user_turns'],13)
        self.assertEqual(data['active_days'],13)
        self.assertEqual(data['assistant_records'],1)
        self.assertEqual(data['share_metrics']['codex_tool_calls'],2)
        observed = data['signal']['rpg']['agents']['codex']
        self.assertEqual(observed['tools'],2)
        self.assertEqual(observed['added'],1)
        self.assertEqual(observed['removed'],1)
        self.assertEqual(observed['commands'],{'git status':1})
        self.assertEqual(observed['subagents'],1)
        self.assertEqual(data['native_store_coverage'][0]['child_threads'],1)
        self.assertNotIn('CANARY',json.dumps(data))
        self.assertEqual(data,self.collect('--evidence'))

    def test_jsonl_sqlite_partial_overlap_and_three_message_mirrors(self):
        self.user('u1')
        self.user('u2',time='2026-11-23T12:00:01+00:00')
        self.item('commandExecution','call-1',command='git status',status='completed',exitCode=0,
                  time='2026-11-23T12:00:02+00:00')
        folder = self.home/'sessions';folder.mkdir()
        rows = [dict(type='session_meta',payload=dict(id='main',source='vscode'))]
        def r(typ,payload):
            return dict(type=typ,timestamp='2026-11-23T12:00:00.010+00:00',payload=payload)
        rows += [r('response_item',dict(type='message',role='user',content=[dict(type='input_text',text='Check this change')])),
                 r('event_msg',dict(type='item_completed',item=dict(type='userMessage',id='u1',content=[dict(type='text',text='Check this change')]))),
                 r('event_msg',dict(type='user_message',message='Check this change')),
                 r('response_item',dict(type='function_call',name='exec_command',call_id='call-1',arguments='{"cmd":"git status"}'))]
        (folder/'rollout.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        data = self.collect()
        self.assertEqual(data['user_turns'],2)
        self.assertEqual(data['share_metrics']['codex_tool_calls'],1)
        self.assertEqual(data['signal']['rpg']['agents']['codex']['tools'],1)
        self.assertEqual(data['issues']['codex_storage_mirror'],1)
        # An exact-time mirror must consume its match too, otherwise it steals
        # the later genuine repeat from SQLite.
        path=folder/'rollout.jsonl'
        path.write_text(path.read_text(encoding='utf-8').replace('00.010+00:00','00+00:00'),encoding='utf-8')
        self.assertEqual(self.collect()['user_turns'],2)

    def test_explicit_user_role_prompt_is_not_mistaken_for_system_instructions(self):
        self.item('userMessage','manual',content=[dict(type='text',text='You are a reviewer. Check this code.')])
        self.item('userMessage','context',content=[dict(type='text',text='<user_instructions>System context</user_instructions>')])
        self.assertEqual(self.collect()['user_turns'],1)

    def test_wal_snapshot_reads_committed_rows_without_mutating_sources(self):
        self.db.close()
        self.db = sqlite3.connect(self.home/'thread_history_1.sqlite')
        self.addCleanup(self.db.close)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA wal_autocheckpoint=0')
        self.user('wal-only')
        files = [self.home/'thread_history_1.sqlite',self.home/'thread_history_1.sqlite-wal']
        before = [(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).digest()) for p in files]
        with snapshot(files[0]) as copy:
            self.assertEqual(copy.execute('SELECT count(*) FROM thread_items').fetchone()[0],1)
            with self.assertRaises(sqlite3.OperationalError):
                copy.execute('DELETE FROM thread_items')
        self.assertEqual(before,[(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).digest()) for p in files])

    def test_missing_metadata_fails_visibly_without_guessing_foreground(self):
        self.user('orphan',sid='unknown')
        store = CodexHistory(self.home/'thread_history_1.sqlite',Counter()).load()
        self.assertEqual(store.audit['unknown_threads'],1)
        self.assertEqual(store.rows,[])

    def test_bad_item_does_not_hide_valid_history_and_bad_schema_is_visible(self):
        self.user('valid')
        self.db.execute('INSERT INTO thread_items VALUES(?,?,?,?,?,?,?,?,?)',
                        ('main','turn','bad',99,1795435200000,None,None,'{','userMessage'))
        self.db.commit()
        data=self.collect()
        self.assertEqual(data['user_turns'],1)
        self.assertEqual(data['issues']['codex_sqlite_invalid_items'],1)
        self.meta.execute('DROP TABLE threads');self.meta.commit()
        failed=self.collect()
        self.assertEqual(failed['user_turns'],0)
        self.assertEqual(failed['native_store_coverage'][0]['status'],'error')
        self.assertEqual(failed['issues']['codex_sqlite_unreadable_or_unsupported'],1)

    def test_thread_origin_excludes_vscode_automation_and_its_legacy_jsonl_mirror(self):
        self.thread('job')
        self.meta.execute('ALTER TABLE threads ADD COLUMN thread_source TEXT')
        self.meta.execute('ALTER TABLE threads ADD COLUMN originator TEXT')
        self.meta.execute("UPDATE threads SET thread_source='user'")
        self.meta.execute("UPDATE threads SET thread_source='automation',originator='Codex Desktop' WHERE id='job'")
        self.meta.commit()
        self.user('human')
        self.user('automatic',sid='job')
        self.item('commandExecution','job-call',sid='job',command='git status',status='completed',exitCode=0)
        self.db.execute("INSERT INTO thread_turns VALUES('job','interrupted-job','interrupted',1795435200)")
        self.db.commit()
        folder=self.home/'sessions';folder.mkdir()
        # Older rollout metadata omits thread_source. Paired SQLite must gate it too.
        rows=[dict(type='session_meta',payload=dict(id='job',source='vscode')),
              dict(type='event_msg',timestamp='2026-11-23T12:00:00Z',payload=dict(type='user_message',message='Check this change')),
              dict(type='response_item',timestamp='2026-11-23T12:00:01Z',payload=dict(type='function_call',name='Read',call_id='jsonl-job-call'))]
        (folder/'job.jsonl').write_text('\n'.join(json.dumps(r) for r in rows),encoding='utf-8')
        data=self.collect()
        self.assertEqual(data['sessions_with_user_turns'],1)
        self.assertEqual(data['user_turns'],1)
        self.assertNotIn('codex_tool_calls',data['share_metrics'])
        self.assertNotIn('codex_aborted_turns',data['share_metrics'])
        self.assertEqual(data['coding_metrics']['automated_by_source']['codex']['sessions'],1)
        self.assertEqual(data['native_store_coverage'][0]['automated_threads'],1)
        self.assertEqual(data,self.collect('--evidence'))

    def test_explicit_jsonl_thread_origin_and_sqlite_exec_originator_are_respected(self):
        self.thread('exec')
        self.meta.execute('ALTER TABLE threads ADD COLUMN originator TEXT')
        self.meta.execute("UPDATE threads SET originator='codex_exec' WHERE id='exec'")
        self.meta.commit()
        self.user('human');self.user('exec-prompt',sid='exec')
        folder=self.home/'sessions';folder.mkdir()
        rows=[dict(type='session_meta',payload=dict(id='job',source='vscode',thread_source='automation')),
              dict(type='event_msg',timestamp='2026-11-23T12:00:00Z',payload=dict(type='user_message',message='A scheduled prompt'))]
        (folder/'job.jsonl').write_text('\n'.join(json.dumps(r) for r in rows),encoding='utf-8')
        data=self.collect()
        self.assertEqual(data['sessions_with_user_turns'],1)
        self.assertEqual(data['native_store_coverage'][0]['foreground_threads'],1)
        self.assertEqual(data['native_store_coverage'][0]['automated_threads'],1)

    def test_agent_created_thread_is_classified_as_child_and_excluded_from_foreground_tools(self):
        self.thread('agent-child')
        self.meta.execute('ALTER TABLE threads ADD COLUMN thread_source TEXT')
        self.meta.execute("UPDATE threads SET thread_source='user' WHERE id='t1'")
        self.meta.execute("UPDATE threads SET thread_source='agent_created_thread' WHERE id='agent-child'")
        self.meta.commit()
        self.user('human')
        self.item('commandExecution','child-call',sid='agent-child',command='git status',status='completed',exitCode=0)
        data=self.collect()
        self.assertEqual(data['sessions_with_user_turns'],1)
        self.assertNotIn('codex_tool_calls',data['share_metrics'])
        self.assertEqual(data['native_store_coverage'][0]['foreground_threads'],1)
        self.assertEqual(data['native_store_coverage'][0]['child_threads'],1)

    def test_item_ids_are_scoped_to_thread_not_globally_unique(self):
        self.thread('second')
        self.user('same-local-id')
        self.user('same-local-id',sid='second',time='2026-11-23T12:00:05+00:00')
        data=self.collect()
        self.assertEqual(data['user_turns'],2)
        self.assertEqual(data['sessions_with_user_turns'],2)

    def test_sqlite_only_profiles_are_discovered_and_excludable(self):
        self.user('one')
        self.assertEqual(self.collect(defaults=True)['user_turns'],1)
        self.assertEqual(self.collect('--exclude-home',str(self.home),defaults=True)['user_turns'],0)


if __name__ == '__main__':
    unittest.main()
