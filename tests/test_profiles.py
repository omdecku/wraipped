import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STAMP = '2026-03-04T12:00:00Z'


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = {**os.environ, 'HOME': tmp.name, 'USERPROFILE': tmp.name,
                    'CLAUDE_CONFIG_DIR': str(self.home/'custom-a'),
                    'CODEX_HOME': str(self.home/'custom-b')}
        for name in ('APPDATA', 'LOCALAPPDATA', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME'):
            self.env[name] = str(self.home/name)

    def write(self, name, *rows):
        p = self.home/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(''.join(json.dumps(dict(timestamp=STAMP, **r))+'\n' for r in rows), encoding='utf8')

    def claude(self, root, sid):
        self.write(root+'/projects/p/'+sid+'.jsonl',
                   dict(type='user',sessionId=sid,message={'content':'Review this change'}),
                   dict(type='assistant',sessionId=sid,message=dict(id=sid,content='Done',usage=dict(input_tokens=2,output_tokens=3))))

    def codex(self, root, sid, folder='sessions'):
        self.write(root+'/'+folder+'/2026/'+sid+'.jsonl',
                   dict(type='session_meta',payload=dict(id=sid)),
                   dict(type='event_msg',payload=dict(type='user_message',message='Review this change')))

    def collect(self, *args):
        out = self.home/'out'
        subprocess.run([sys.executable, str(ROOT/'scripts/collect.py'), '--year', '2026',
                        '--out', str(out), *args], env=self.env, check=True, capture_output=True)
        return json.loads((out/'stats.json').read_text(encoding='utf8'))

    def test_multiple_homes_and_mirrors(self):
        for i, root in enumerate(('.claude','.claude-work','custom-a','.config/claude',
                                  '.claude/profiles/team','profiles/private/.claude')):
            self.claude(root, str(i))
        self.claude('.claude-backup','0')
        self.claude('unrelated','ignore')
        self.claude('.claude/projects/subagents','ignore')
        self.codex('.codex','a')
        self.codex('.codex-work','b','archived_sessions')
        self.codex('custom-b','c')
        self.codex('.codex/accounts/team','d')
        self.codex('XDG_CONFIG_HOME/codex-alt','e')
        self.codex('.codex/computer-use','ignore')
        self.codex('.claude','ignore')
        for i, root in enumerate(('.gemini/antigravity','.gemini-work/antigravity-ide/profiles/team')):
            self.write(root+'/brain/t'+str(i)+'/.system_generated/logs/transcript_full.jsonl',
                       dict(type='USER_INPUT',source='USER_EXPLICIT',created_at=STAMP,content='Please review'))
        stats = self.collect('--claude-home',str(self.home/'.claude'))
        self.assertEqual(stats, self.collect('--evidence'))
        self.assertEqual(stats['sources_user_turns'],dict(claude=6,codex=5,antigravity=2))
        self.assertEqual(stats['share_metrics']['claude_observed_token_volume'],30)
        self.assertEqual(stats['issues']['duplicate'],2)
        self.assertEqual(stats['files_parsed'],14)
        self.assertEqual(sum(r['files_parsed'] for r in stats['coverage']),14)

    def test_scope_and_explicit_roots(self):
        self.claude('.claude','p')
        self.claude('.claude-work','w')
        self.claude('.claude-work/accounts/extra','x')
        self.claude('custom-a','a')
        work = str(self.home/'.claude-work')
        stats = self.collect('--exclude-home',work,'--exclude-home',self.env['CLAUDE_CONFIG_DIR'])
        self.assertEqual(stats['user_turns'],1)
        self.assertEqual(self.collect('--no-defaults')['coverage'],[])
        explicit = self.collect('--no-defaults','--claude-home',work,'--claude-home',work)
        self.assertEqual(explicit['user_turns'],1)
        self.assertEqual(explicit['profile_search_dirs'],[])

    def test_unbranded_roots_need_corroboration(self):
        self.claude('secondary','one')
        (self.home/'secondary/file-history').mkdir()
        self.codex('profiles/business','two')
        (self.home/'profiles/business/session_index.jsonl').touch()
        self.codex('unrelated','ignore')
        self.claude('random','ignore')
        self.write('extra/brain/example/.system_generated/logs/transcript.jsonl',
                   dict(type='USER_INPUT',source='USER_EXPLICIT',created_at=STAMP,content='Please review'))
        stats = self.collect()
        self.assertEqual(stats['sources_user_turns'],dict(claude=1,codex=1,antigravity=1))
