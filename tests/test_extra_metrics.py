"""Atlas: fully fabricated inputs. No local profile, billing, browser or network access."""
from pathlib import Path
import copy
import datetime as dt
import hashlib
import json
import re
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import extra_metrics as atlas
import metric_captions as av
from activity_metrics import SignalMetrics, resolve_timezone
from native_metrics import SignalNative
from insight_cards import available
from stats_snapshot import checksum, FIELD
from insight_views import bind_signal
from layout_flow import check_pacing
from render import project_share, slide
from copy_templates import polish

EPOCH=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)
t=lambda n:EPOCH+dt.timedelta(seconds=n)
LIMITS=['2026-01-01T00:00:00+00:00','2026-01-04T19:00:00+00:00']


def line(agent,sid,n,who,blocks,**kw):
    r={'type':who, 'message':{'content':blocks}, **kw}
    agent.feed('claude',sid,t(n),r,{})


def call(k,name,**opts):
    return {'type':'tool_use','name':name,'id':k,'input':opts}


def reply(k,msg='',error=False):
    return {'type':'tool_result','tool_use_id':k,'content':msg,'is_error':error}


def bill(day=1,value='123.78912'):
    return {'starting_at':f'2026-01-{day:02d}T00:00:00Z','ending_at':f'2026-01-{day+1:02d}T00:00:00Z',
            'results':[{'currency':'USD','amount':value}]}


def parse_cost(obj,checksum=None):
    raw=json.dumps(obj).encode()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'fixture.json';path.write_bytes(raw)
        return atlas.reviewed_cost(path,checksum or hashlib.sha256(raw).hexdigest(),LIMITS)


def estimate(n=0,skip=0):
    return {'agents':{'claude':{'priced':n,'excluded':skip,
       'models':{'claude-opus-5-5':{'usd_micros':1325000}} if n else {}}}}


class Atlas(unittest.TestCase):
    def test_exact_union_silence_abort_new_prompt_and_equal_timestamps(self):
        agent=SignalNative(2026)
        for sid,secs in [('a',[0,30,60,90,120,121,124,800,807]),('b',[44,85])]:
            for n in secs:line(agent,sid,n,'assistant','ok')
        line(agent,'a',66,'user','[Request interrupted by user]')
        p={('claude','a'):[t(0),t(120),t(120)],('claude','b'):[t(10)]}
        spans=list(atlas.windows(p[('claude','a')],agent.traces['claude','a']))
        self.assertEqual(spans,[(t(0),t(30)),(t(30),t(60)),(t(120),t(121)),(t(121),t(124)),(t(800),t(807))])
        self.assertEqual(atlas.activity(p,agent),dict(union_ms=96000,overlap_ms=50000,span_ms=85000))
        self.assertEqual(atlas.activity({},agent)['union_ms'],0)
        self.assertIsNone(av.presentation('waiting',{'rpg':{'agents':{}}},2026,True))
        self.assertFalse(available('waiting',dict(version=2,rpg={'agents':{'claude':{'work_ms':555}}})))

    def test_code_uses_confirmed_effects_not_requests_or_identical_repeat_ids(self):
        native=SignalNative(2026);sid='session'
        rows=[('a','ok.py',False),('a','ok.py',False),('b','ok.py',False),('c','skip.md',False),
              ('d','fail.py',True),('e','/vendor/dep.js',False),('f','bad.min.ts',False)]
        for k,path,error in rows:
            line(native,sid,1,'assistant',[call(k,'Edit')])
            result={'filePath':'C:/CANARY/'+path,'structuredPatch':[dict(lines=['+a','+b','-c',' d'])]}
            line(native,sid,2,'user',[reply(k,error=error)],toolUseResult=result)
        line(native,sid,5,'assistant',[call('new','Write'),call('missing','Edit')])
        line(native,sid,6,'user',[reply('new')],toolUseResult={'filePath':'example.rs','type':'create','content':'1\n2\n3\n'})
        line(native,sid,7,'user',[reply('orphan')],toolUseResult={'filePath':'secret.py','type':'create','content':'x'})
        out=native.atlas_probe.tally({('claude',sid):[t(0)]},native)
        self.assertEqual(out['code'],dict(candidates=8,changes=2,added=5,removed=1,created=1))
        self.assertNotIn('CANARY',json.dumps(out))

    def test_skill_activations_require_success_and_same_call_and_label(self):
        native=SignalNative(2026)
        line(native,'s',1,'user','Launching skill: fake')
        for k,label,target,err in [('a','fixture','fixture',False),('a','fixture','fixture',False),
           ('b','another','fixture',False),('c','fake','fake',True),('d','sk-mock','sk-mock',False),
           ('e','C:/CANARY','C:/CANARY',False),('f','other','other',False)]:
            line(native,'s',2,'assistant',[call(k,'Skill',skill=label)])
            line(native,'s',3,'user',[reply(k,'Launching skill: '+target,err)])
        line(native,'s',5,'assistant',[call('no-result','Skill',skill='fixture')])
        out=native.atlas_probe.tally({('claude','s'):[t(0)]},native)
        self.assertEqual(out['skills'],{'confirmed':2,'distinct':2,'leaders':{'fixture':1,'other':1}})
        self.assertNotIn('CANARY',json.dumps(out))
        with self.assertRaises(ValueError): av.skill_detail({},True)
        m=av.skill_detail({'_atlas':out},True)
        self.assertEqual(m['sections'][0]['text'].splitlines(),['1. fixture  ×1','2. other  ×1'])
        with self.assertRaises(ValueError): av.skill_recap({},True)
        recap=av.skill_recap({'_atlas':out},True)
        self.assertEqual(recap['count'],'2')
        self.assertEqual([(n,c) for n,c,_ in recap['rows']],[('fixture','1'),('other','1')])
        markup=av.skill_recap_markup(recap)
        self.assertIn('class="skill-recap"',markup)
        self.assertIn('fixture',markup)
        self.assertNotIn('<details',markup)
        md_recap=av.skill_recap_markdown(recap)
        self.assertEqual(md_recap[1].splitlines(),['1. fixture  ×1','2. other  ×1'])

    def test_empty_api_absent_partial_estimate_and_exact_org_zero_are_distinct(self):
        signal={'version':2,'rpg':{'agents':{},'estimate':estimate(0,200)}}
        self.assertIsNone(av.presentation('price',signal,2026,True))
        self.assertFalse(available('price',signal))
        signal['rpg']['estimate']=estimate(21,8)
        text,print_=av.presentation('price',signal,2026,True)
        self.assertIn('не счёт',text[2]);self.assertEqual(print_[0],'$1.33')
        self.assertIn('21 / 29',' '.join(print_[3]))
        self.assertIn('Claude Code',print_[1]);self.assertIn('2026-12-13',print_[3])
        self.assertNotIn('$0.00',str(print_))
        receipt=parse_cost(dict(data=[bill(1,'0')],has_more=False,next_page=None))
        signal['_atlas']={'receipt':receipt}
        text,print_=av.presentation('price',signal,2026,True)
        self.assertIn('организации',print_[1]);self.assertEqual(print_[0],'$0.00')
        self.assertIn('Отдельно',str(print_[2]));self.assertIn('не складываются',print_[4])
        exact=parse_cost(dict(data=[bill(1),bill(2,'0.5')],has_more=False))
        self.assertEqual(exact['cents'],'124.28912')
        signal['_atlas']['receipt']=exact
        self.assertEqual(av.presentation('price',signal,2026,True)[1][0],'$1.24')
        self.assertEqual(av.money(1),'< $0.01')

    def test_report_rejects_mixed_currency_unreviewed_pagination_and_buckets(self):
        base=dict(data=[bill()],has_more=False)
        with self.assertRaises(ValueError):parse_cost(base,'0'*64)
        eur=bill();eur['results'][0]['currency']='EUR'
        for bad in [dict(data=[bill()],has_more=True), dict(data=[bill()],next_page='page',has_more=False),
                    *[dict(data=b,has_more=False) for b in ([],[eur],[bill(),bill()],[bill(),bill(3)],
                      [bill(1,'-0.1')],[bill(1,False)],[bill(1,'NaN')],[bill(9)],
                      [dict(bill(),results=[])],[dict(bill(),results=bill()['results']*2)])]]:
            with self.assertRaises(ValueError):parse_cost(bad)

    def test_internal_break_only_and_no_activity_outside_observation_window(self):
        s=dict(days=[0]*12+[9,2,0,0,9,1]+[0]*347)
        head,text,note=av.calendar_copy(s,2026,True)
        self.assertIn('2 дня подряд',head);self.assertIn('13 янв – 14 янв',text)
        self.assertIn('2 дня (15 янв – 16 янв)',note)
        self.assertNotIn('347',note)
        self.assertNotIn('пауз',av.calendar_copy(dict(days=[0,5,0]),2026,True)[2])
        facts=av.calendar_facts(s,2026,True)
        self.assertEqual([f['label'] for f in facts],['Период','Дней с сообщениями','Серия','Самый долгий пробел в записях'])
        self.assertEqual(facts[1]['value'],'4')
        self.assertEqual(facts[3]['value'],'2 дня')
        self.assertEqual(facts[3]['detail'],'15 янв – 16 янв')
        html=av.calendar_facts_markup(s,2026,True)
        self.assertIn('class="calendar-facts"',html)
        self.assertIn('class="is-accent"',html)
        single=av.calendar_facts(dict(days=[0,5,0]),2026,True)
        self.assertEqual([f['label'] for f in single],['Период','Дней с сообщениями'])

    def test_5_minute_report_with_same_agent_effort_only(self):
        activity={'union_ms':300000,'overlap_ms':60000,'span_ms':180000}
        agents={'claude':{'effort':{'medium':3,'high':2}},'codex':{'effort':{'high':4}},'antigravity':{}}
        signal={'_atlas':{'activity':activity},'rpg':{'agents':agents}}
        text,print_=av.presentation('waiting',signal,2026,True)
        self.assertEqual(print_[0],'5 мин 00 с');self.assertIn('1 мин',text[2])
        self.assertEqual([x[1] for x in print_[2][1:]],['medium ×3','high ×4'])
        self.assertNotIn('Antigravity',str(print_))

    def test_no_arguments_or_subcommands_on_terminal(self):
        agents={'claude':{'commands':{'git status':20,'git diff':3,'grep':13,'other':99,'secret-token':10}}}
        self.assertEqual(av.best_commands(agents),[('git',23),('grep',13)])

    def test_cover_and_private_posters(self):
        cover={'kind':'cover','body':'unpublished canary','title':'personal story','kicker':'Open'}
        polish([cover],True,2026)
        self.assertNotIn('body',cover);self.assertNotIn('canary',str(cover))
        self.assertEqual(cover['title'],av.hook(True))
        for card in ({'layout':'awards'},{'kicker':'Награды'}):
            with self.assertRaisesRegex(ValueError,'awards'):
                check_pacing([cover,card],{})
        self.assertNotIn('atlas',project_share({'atlas':{'skills':{'CANARY':4}}}))
        studio=(ROOT/'assets/js/studio.js').read_text('utf8')
        self.assertNotRegex(studio,r'ACTIVITY DATES PRIVATE|MON\s*.\s*SUN|SIGNAL\s*/\s*CLASS')
        self.assertIn('github.com/omdecku/wraipped',studio)
        self.assertIn('broadside',studio)
        self.assertNotIn('data.cards',studio)
        self.assertIn('follow-up messages',studio)

    def test_bound_observations_only(self):
        self.assertRaises(ValueError,atlas.bind,{'version':2},{'version':1,'private':'CANARY'})
        self.assertRaises(ValueError,bind_signal,{'cards':[{'_atlas':1}]},{})
        tmp=SignalMetrics(2026,resolve_timezone('+05:00'))
        tmp.add('claude',t(0),'s',True)
        native=SignalNative(2026)
        line(native,'s',12,'assistant','ok')
        s={'version':2,'rpg':{'agents':{'claude':{}}}}
        extra=atlas.measure(tmp,native,s)
        self.assertEqual(atlas.bind(s,extra)['_atlas']['activity']['union_ms'],12000)
        self.assertNotIn('_atlas',s)
        for k,v in [('skills',dict(confirmed=1,distinct=1,leaders={'token-key':1})),
                    ('code',dict(candidates=1,changes=1,added=20,removed=0,created=1)),
                    ('activity',dict(union_ms=10,overlap_ms=0,span_ms=11))]:
            with self.assertRaises(ValueError):atlas.bind(s,{**extra,k:v})



    def test_terminal_without_command_names_never_guesses_an_executable(self):
        agents={'claude':{'tools':12,'commands':{'other':7},'categories':{'Read':12}}}
        s={'version':2,'_atlas':{'version':1},'rpg':{'agents':agents,'native_turns':{'claude':4}}}
        self.assertTrue(available('terminal',s))
        _,p=av.presentation('terminal',s,2026,False)
        self.assertEqual(p[0],'12')
        self.assertNotIn('other',str(p))
        self.assertNotIn('grep',str(p))
        self.assertEqual(p[2][0][0],'Read')
        for k in ('toolkit','artifacts'):
            self.assertFalse(available(k,s))
            self.assertIsNone(av.presentation(k,s,2026,False))

    def test_three_prompts_on_one_date_do_not_turn_into_a_break_or_a_week(self):
        s=dict(days=[0]*23+[3]+[0]*341)
        head,body,note=av.calendar_copy(s,2026,True)
        self.assertIn('1 день',head)
        self.assertNotIn('недел',body)
        self.assertEqual(note,'')
        self.assertIsNone(av.months([('a',0),('b',3)],2026,1,True,''))
        self.assertEqual(av.money(1),'< $0.01')

    def test_collector_integrity_binds_the_supplement(self):
        from stats_snapshot import verified_stats
        data=dict(year=2026,user_turns=4,active_days=1,sessions_with_user_turns=1,
                  share_metrics=dict(prompts=4,active_days=1,sessions=1),
                  atlas={'skills':{'confirmed':5}})
        data[FIELD]=checksum(data)
        self.assertIs(verified_stats(data,2026),data)
        data['atlas']['skills']['confirmed']=6
        with self.assertRaises(ValueError):verified_stats(data,2026)

    def test_multi_agent_soft_and_strict_skills_tally_bind_and_render(self):
        native=SignalNative(2026)
        # Claude: 1 strict Skill launch + 1 soft Read of SKILL.md + 1 edited SKILL.md (excluded)
        line(native,'c1',1,'assistant',[call('k1','Skill',skill='deep-dive'),
                                        call('k2','Read',file_path='/u/.agents/skills/research/SKILL.md'),
                                        call('k3','Read',file_path='/u/.agents/skills/drafting/SKILL.md'),
                                        call('k4','Edit',file_path='/u/.agents/skills/drafting/SKILL.md')])
        line(native,'c1',2,'user',[reply('k1','Launching skill: deep-dive',False)])
        # Codex: 1 read_file + 1 cat SKILL.md + 1 secret-named skill (excluded from Atlas)
        for sec,cid,name,args in [
            (3,'cx1','read_file',{'path':'/u/.codex/skills/deep-dive/SKILL.md'}),
            (4,'cx2','exec_command',{'cmd':'cat ~/.agents/skills/context7-mcp/SKILL.md'}),
            (5,'cx3','read_file',{'path':'/u/.codex/skills/api_key/SKILL.md'}),
        ]:
            row={'type':'response_item','timestamp':t(sec).isoformat(),
                 'payload':{'type':'function_call','call_id':cid,'name':name,'arguments':json.dumps(args)}}
            native.feed('codex','x1',t(sec),row,row['payload'])
        # Antigravity: 2 distinct sessions with same step_index (must not collide!) + invoke_skill
        for sid,path in [('a1',r'C:\u\.agents\skills\generative_ui\SKILL.md'),
                         ('a2',r'C:\u\.agents\skills\deep-dive\SKILL.md')]:
            row={'type':'PLANNER_RESPONSE','source':'MODEL','created_at':t(6).isoformat(),'step_index':2,
                 'tool_calls':[{'name':'read_file','args':{'Path':path}}]}
            native.feed('antigravity',sid,t(6),row,{})
        row_inv={'type':'PLANNER_RESPONSE','source':'MODEL','created_at':t(7).isoformat(),'step_index':3,
                 'tool_calls':[{'name':'invoke_skill','args':{'SkillName':'lplan'}}]}
        native.feed('antigravity','a1',t(7),row_inv,{})

        prompts={('claude','c1'):[t(0)],('codex','x1'):[t(0)],
                 ('antigravity','a1'):[t(0)],('antigravity','a2'):[t(0)]}
        per,_,_=native.result(prompts,dt.timezone.utc)
        out=native.atlas_probe.tally(prompts,native)
        self.assertEqual(out['skills'],{
            'confirmed':1, 'soft':6, 'distinct':5,
            'leaders':{'deep-dive':3,'context7-mcp':1,'generative_ui':1,'lplan':1,'research':1},
            'by_source':{'claude':2,'codex':2,'antigravity':3},
        })
        signal={'version':2,'rpg':{'agents':per,'estimate':estimate(0,0)}}
        ext={'version':1,'activity':atlas.activity(prompts,native),**out,'receipt':None}
        bound=atlas.bind(signal,ext)
        self.assertTrue(available('toolkit',bound))
        text,print_=av.presentation('toolkit',bound,2026,True)
        self.assertEqual(print_[0],'7')
        self.assertIn('Codex',text[2]);self.assertIn('Antigravity',text[2])
        recap=av.skill_recap(bound,True)
        self.assertEqual(recap['count'],'7')
        self.assertIn('Antigravity',recap['meta'])
        detail=av.skill_detail(bound,True)
        self.assertIn('Codex',detail['sections'][0]['title'])
        ev=av.evidence(bound,True)
        self.assertIn('чтений SKILL.md',ev)
        # Soft-only (confirmed == 0) still works for toolkit & recap
        soft_only={'version':2,'_atlas':{'skills':{'confirmed':0,'soft':2,'distinct':1,
                   'leaders':{'lplan':2},'by_source':{'codex':2}}},
                   'rpg':{'agents':{'claude':{},'codex':{'skills':1,'skill_runs':2},'antigravity':{}},
                          'estimate':estimate(0,0)}}
        self.assertTrue(available('toolkit',soft_only))
        self.assertEqual(av.skill_recap(soft_only,False)['count'],'2')
        # Bind rejects tampered by_source / secret name
        bad_bs={**ext,'skills':{**out['skills'],'by_source':{'claude':2,'codex':2,'antigravity':99}}}
        with self.assertRaises(ValueError): atlas.bind(signal,bad_bs)
        self.assertFalse(atlas.safe_name('api_key'))
        self.assertFalse(atlas.safe_name('sk_live'))
        self.assertTrue(atlas.safe_name('context7-mcp'))
        self.assertTrue(atlas.safe_name('generative_ui'))

if __name__=='__main__':unittest.main()
