"""Conservative telemetry from native logs. No command bodies, paths or thoughts exported."""
from collections import Counter, defaultdict
import hashlib, json, re
from profile_discovery import transcripts
from signal_native import MODELS, SignalNative


def ident(*parts):
    return hashlib.sha256(json.dumps(parts,sort_keys=True,default=str).encode()).hexdigest()[:20]

def integer(v):
    return type(v) is int and v >= 0

def antigravity_files(root):
    return list(transcripts('antigravity', root, Counter()))


def ag_session(path): return path.parents[2].name

def ag_user(s):
    if not isinstance(s,str): return ''
    matches=re.findall(r'<USER_REQUEST>(.*?)</USER_REQUEST>',s,re.S)
    return '\n'.join(x.strip() for x in matches) if matches else s

class CodingMetrics:
    def __init__(self,year,*,signal=False):
        self.native = None
        if signal:
            self.native = SignalNative(year)
        self.year=year; self.events={}; self.usage={}; self.issues=Counter(); self.models=defaultdict(set); self.projects=defaultdict(set); self.observed=defaultdict(set); self.pending={}
    def record(self,src,sid,stamp,kind,key,name=None):
        if stamp and stamp.year==self.year:
            self.events[(src,sid,kind,str(key))]=name
            self.observed[src].add(kind)
    def model(self,src,sid,stamp,model):
        if stamp and stamp.year==self.year and isinstance(model,str) and model in MODELS:
            self.models[src].add(model)
    def project(self,src,stamp,cwd):
        if stamp and stamp.year==self.year and isinstance(cwd,str) and cwd:
            self.projects[src].add(ident(cwd.replace('\\','/').rstrip('/')))
    def scan(self,path,src,timestamp):
        if src not in ('claude','codex','antigravity'): return
        sid=ag_session(path) if src=='antigravity' else path.stem
        previous=None; prior_time=None; cwd=None; model=None; sub=False; calls={}; errors=set(); local_usage={}; file_seq=[]
        try:
            with path.open(encoding='utf-8',errors='replace') as f:
                for i,line in enumerate(f,1):
                    try:r=json.loads(line)
                    except ValueError: self.issues['invalid_rows']+=1; continue
                    if not isinstance(r,dict):continue
                    t=timestamp(r.get('created_at') if src=='antigravity' else r.get('timestamp')); kind=r.get('type'); p=r.get('payload') or {}
                    if not isinstance(p,dict): continue
                    if src=='claude':
                        if r.get('isSidechain') or r.get('isMeta'):continue
                        sid=str(r.get('sessionId') or sid); k=r.get('uuid') or ident(r.get('timestamp'),kind,i)
                        if self.native is not None: self.native.feed(src,sid,t,r,p)
                        self.project(src,t,r.get('cwd'))
                        m=r.get('message') or {}; content=m.get('content') if isinstance(m,dict) else None
                        if kind=='assistant' and isinstance(m,dict):
                            self.model(src,sid,t,m.get('model')); mid=m.get('id'); u=m.get('usage')
                            if mid and isinstance(u,dict) and all(integer(u.get(x)) for x in ('input_tokens','output_tokens')) and m.get('model')!='<synthetic>':
                                fields=('input_tokens','output_tokens','cache_creation_input_tokens','cache_read_input_tokens')
                                if all(integer(u.get(x,0)) for x in fields):
                                    # Repeated records share message id; take most complete observed usage, never sum blocks.
                                    vals=tuple(u.get(x,0) for x in fields); key=(src,sid,str(mid))
                                    if t and t.year==self.year and (key not in local_usage or sum(vals)>=sum(local_usage[key])):local_usage[key]=vals
                        if isinstance(content,list):
                            for b in content:
                                if not isinstance(b,dict):continue
                                if kind=='assistant' and b.get('type')=='tool_use' and b.get('id'):
                                    name=b.get('name'); self.record(src,sid,t,'tool_calls',b['id'],name if isinstance(name,str) else None)
                                if kind=='user' and b.get('type')=='tool_result' and b.get('is_error') is True and b.get('tool_use_id'):
                                    self.record(src,sid,t,'tool_errors',b['tool_use_id'])
                        if kind=='system' and r.get('subtype')=='compact_boundary':self.record(src,sid,t,'compactions',k)
                    elif src=='codex':
                        et=p.get('type')
                        if kind=='session_meta':
                            sid=str(p.get('id') or sid); cwd=p.get('cwd'); source=p.get('source');sub=bool(p.get('parent_thread_id')) or (isinstance(source,dict) and ('subagent' in source or 'sub_agent' in source))
                            if self.native is not None:
                                if sub: self.native.child(t,sid,p)
                                else: self.native.feed(src,sid,t,r,p)
                            continue
                        if sub:continue
                        if self.native is not None: self.native.feed(src,sid,t,r,p)
                        if kind=='turn_context':
                            cwd=p.get('cwd') or cwd; model=p.get('model') or model;self.model(src,sid,t,model)
                        self.project(src,t,cwd)
                        if kind=='response_item' and et in ('function_call','custom_tool_call') and p.get('call_id'):
                            self.record(src,sid,t,'tool_calls',p['call_id'],p.get('name') if isinstance(p.get('name'),str) else None)
                        if kind=='event_msg' and et=='exec_command_end' and p.get('call_id') and type(p.get('exit_code')) is int and p['exit_code']!=0:self.record(src,sid,t,'nonzero_exits',p['call_id'])
                        if kind=='event_msg' and et=='turn_aborted':self.record(src,sid,t,'aborted_turns',p.get('turn_id') or ident(r.get('timestamp'),et))
                        if kind=='compacted':self.record(src,sid,t,'compactions',ident(r.get('timestamp'),kind))
                        if kind=='event_msg' and et=='token_count':
                            info=p.get('info'); u=info.get('total_token_usage') if isinstance(info,dict) else None
                            if isinstance(u,dict) and all(integer(u.get(x)) for x in ('input_tokens','output_tokens','total_tokens')):
                                v=tuple(u[x] for x in ('input_tokens','output_tokens','total_tokens'))
                                if previous is not None and t and prior_time and t>=prior_time and all(x>=y for x,y in zip(v,previous)):
                                    if t.year==self.year and prior_time.year==self.year and v!=previous:
                                        file_seq.append((t.isoformat(),previous,v))
                                elif previous is not None: self.issues['codex_counter_reset_or_order']+=1
                                else:self.issues['codex_initial_baseline_excluded']+=1
                                previous=v;prior_time=t
                    elif src=='antigravity':
                        if self.native is not None: self.native.feed(src,sid,t,r,p)
                        # Legacy counters use explicit model records only.
                        if kind=='PLANNER_RESPONSE' and r.get('source')=='MODEL':
                            self.model(src,sid,t,r.get('model'))
                            tc=r.get('tool_calls'); step=r.get('step_index')
                            if step is not None and t and t.year==self.year:
                                fields=('input_tokens','output_tokens','cache_read_tokens')
                                if all(integer(r.get(x)) for x in fields[:2]) and integer(r.get(fields[2],0)):
                                    key=(src,sid,f'{step}:{t.isoformat()}');vals=tuple(r.get(x,0) for x in fields)
                                    if key not in local_usage or sum(vals)>sum(local_usage[key]):local_usage[key]=vals
                            if isinstance(tc,list) and step is not None:
                                for j,call in enumerate(tc):
                                    if isinstance(call,dict):self.record(src,sid,t,'tool_calls',f'{step}:{j}',call.get('name') if isinstance(call.get('name'),str) else None)
            if src=='codex' and not sub and file_seq:
                # Avoid summing overlapping copied rollouts: select one observed sequence per session.
                total=sum(v[2]-p[2] for _,p,v in file_seq); key=(src,sid,'observed_deltas')
                if key not in self.usage or total>self.usage[key][2]:self.usage[key]=(sum(v[0]-p[0] for _,p,v in file_seq),sum(v[1]-p[1] for _,p,v in file_seq),total)
            for k,v in local_usage.items():
                if k not in self.usage or sum(v)>sum(self.usage[k]):self.usage[k]=v
        except OSError:self.issues['unreadable_telemetry_file']+=1
    def result(self):
        per=defaultdict(Counter); tools=defaultdict(Counter)
        for (src,sid,kind,key),name in self.events.items():
            per[src][kind]+=1
            # Only broadly known tool categories, not private custom names.
            if kind=='tool_calls':
                cat='shell' if name in ('Bash','exec_command','run_command','shell_command') else 'edit' if name in ('Edit','Write','apply_patch','MultiEdit','replace_file_content','write_to_file') else 'read' if name in ('Read','Grep','Glob','read_file','view_file','grep_search') else 'MCP' if isinstance(name,str) and name.startswith('mcp__') else 'other'
                tools[src][cat]+=1
        usage=defaultdict(Counter)
        if self.native is not None:
            self.native.input_by_session.clear()
        for (src,sid,key),v in self.usage.items():
            if self.native is not None:
                # The RPG uses only sessions with visible human turns. Retain the
                # existing provider-wide totals unchanged, even for orphan telemetry.
                amount = v[0] + (v[3] if src == 'claude' else 0)
                if amount <= (2**53 - 1 if src == 'codex' else 10_000_000):
                    self.native.input_by_session[src, sid] += amount
            if src=='claude':
                for k,n in zip(('fresh_input','output','cache_write','cache_read'),v):usage[src][k]+=n
                usage[src]['observed_token_volume']+=sum(v);usage[src]['messages_with_usage']+=1
            elif src=='antigravity':
                for k,n in zip(('reported_input','reported_output','reported_cache_read'),v):usage[src][k]+=n
                usage[src]['steps_with_usage']+=1
            else:
                for k,n in zip(('input_including_cache','output','observed_token_delta'),v):usage[src][k]+=n
                usage[src]['sessions_with_deltas']+=1
        share={}
        for src,counts in per.items():
            for k,v in counts.items():
                if v:share[f'{src}_{k}']=v
        for src,vals in usage.items():
            keys=('observed_token_volume',) if src=='claude' else ('reported_input','reported_output','reported_cache_read') if src=='antigravity' else ('observed_token_delta',)
            for k in keys:
                if vals[k]:share[f'{src}_{k}']=vals[k]
        for src,vals in self.projects.items():
            if vals:share[f'{src}_working_directories']=len(vals)
        return {'events_by_source':{k:dict(v) for k,v in per.items()},'tool_categories_by_source':{k:dict(v) for k,v in tools.items()},'usage_by_source':{k:dict(v) for k,v in usage.items()},'observed_models_by_source':{k:sorted(v) for k,v in self.models.items()},'working_directories_by_source':{k:len(v) for k,v in self.projects.items()},'issues':dict(self.issues),'share_metrics':share,'scope':'Observed native records, foreground Claude/Codex only; Antigravity explicit model step counters/tool-call arrays (can include subagents); no cross-provider token total. Codex excludes initial snapshots and year-crossing intervals. Missing is not zero.'}
