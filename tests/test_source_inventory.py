"""Index/cache observations must never masquerade as measured human prompts."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from source_inventory import supplementary
from profile_discovery import discover
from coding_metrics import CodingMetrics
from collect import timestamp


class SourceInventoryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def write(self,path,data):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(data),encoding='utf-8');return p

    def test_histories_caches_and_lifetime_counts_have_separate_denominators(self):
        cl=self.root/'.claude';cl.mkdir()
        self.write('.claude/history.jsonl',dict(timestamp=1795435200000,sessionId='a',display='PRIVATE_PROMPT'))
        self.write('.claude/stats-cache.json',dict(lastComputedDate='2026-11-23',dailyActivity=[dict(
            date='2026-11-23',messageCount=200,sessionCount=10,toolCallCount=100)]))
        self.write('.claude/.claude.json',dict(numStartups=7,promptQueueUseCount=2,
            oauthAccount=dict(secret='PRIVATE_ACCOUNT'),skillUsage={'PRIVATE_SKILL':dict(usageCount=3)}))
        rows=supplementary([dict(source='claude',root=str(cl))],2026,Counter())
        surfaces={r['kind']:r for r in rows[0]['surfaces']}
        self.assertEqual(surfaces['prompt_history']['records'],1)
        self.assertEqual(surfaces['daily_cache']['dates']['2026-11-23']['messageCount'],200)
        self.assertEqual(surfaces['application_counters']['counters']['skills_runs'],3)
        self.assertNotIn('PRIVATE',json.dumps(rows))

    def test_cowork_transcripts_are_discovered_but_not_unrelated_app_data(self):
        app=self.root/'AppData/Roaming/Claude'
        cowork=app/'local-agent-mode-sessions/account/org/local_task/.claude'
        self.write(str(cowork.relative_to(self.root))+'/projects/p/s.jsonl',dict(type='user',sessionId='s',
            timestamp='2026-11-23T12:00:00Z',message=dict(content='Real Cowork input')))
        self.write('AppData/Roaming/Unrelated/projects/p/ignored.jsonl',dict(type='user'))
        found=list(discover(self.root,{},Counter(),set(),[]))
        self.assertIn(('claude',cowork),found)
        self.assertFalse(any('Unrelated' in str(path) for _,path in found))
        blocked=list(discover(self.root,{},Counter(),{app},[]))
        self.assertNotIn(('claude',cowork),blocked)

    def test_desktop_indexes_and_binary_antigravity_are_explicitly_partial(self):
        app=self.root/'Claude';index=app/'claude-code-sessions/a/o'
        for n in ('one','two'):
            self.write(str(index.relative_to(self.root))+'/local_'+n+'.json',dict(cliSessionId='same',
                createdAt=1795435200000,completedTurns=7,title='PRIVATE_TITLE'))
        ag=self.root/'antigravity';(ag/'conversations').mkdir(parents=True)
        (ag/'conversations/a.pb').write_bytes(b'PRIVATE_BINARY')
        rows=supplementary([dict(source='claude',root=str(app)),dict(source='antigravity',root=str(ag))],2026,Counter())
        desktop=next(r for r in rows[0]['surfaces'] if r['kind']=='desktop_index')
        self.assertEqual(desktop['sessions'],1)
        self.assertEqual(desktop['completed_turns'],7)
        binary=next(r for r in rows[1]['surfaces'] if r['kind']=='protobuf_conversations')
        self.assertEqual((binary['status'],binary['files']),('unsupported',1))
        self.assertNotIn('PRIVATE',json.dumps(rows))

    def test_reference_search_and_pr_counters_dedupe_message_blocks(self):
        p=self.root/'claude.jsonl'
        usage=dict(input_tokens=2,output_tokens=3,server_tool_use=dict(web_search_requests=2))
        assistant=dict(type='assistant',sessionId='s',timestamp='2026-11-23T12:00:00Z',
            message=dict(id='m',model='claude-sonnet-5-5',usage=usage,content='Visible response'))
        pr=dict(type='pr-link',sessionId='s',timestamp='2026-11-23T12:00:01Z',prNumber=7,prRepository='PRIVATE_REPOSITORY')
        p.write_text(''.join(json.dumps(r)+'\n' for r in [assistant,assistant,pr,pr]),encoding='utf-8')
        c=CodingMetrics(2026);c.scan(p,'claude',timestamp);counts=c.result()['events_by_source']['claude']
        self.assertEqual(counts['server_web_searches'],2)
        self.assertEqual(counts['pull_requests'],1)
        self.assertNotIn('PRIVATE',json.dumps(c.result()))


if __name__=='__main__':unittest.main()
