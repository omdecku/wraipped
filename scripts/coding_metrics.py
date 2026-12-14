"""Conservative telemetry from native logs. No command bodies, paths or thoughts exported."""
from collections import Counter, defaultdict
import hashlib, json, re
from urllib.parse import unquote
from profile_discovery import transcripts
from native_metrics import (SignalNative, category, valid_model_id,
                           _claude_diff, patch_lines, _TOOL_RESPONSE, _TOOL_FAILURE)
from pricing import SignalPrice
from codex_store import records, project, iso
from session_origin import foreground_claude, codex_origin


def ident(*parts):
    return hashlib.sha256(json.dumps(parts,sort_keys=True,default=str).encode()).hexdigest()[:20]

def integer(v):
    return type(v) is int and v >= 0

def antigravity_files(root):
    return list(transcripts('antigravity', root, Counter()))


def ag_session(path): return path.parents[2].name

def file_stem(path):
    return path.name[:-9] if path.name.endswith('.jsonl.gz') else path.stem

def _uri_to_path(uri):
    if not isinstance(uri, str) or not uri.strip():
        return None
    val = unquote(uri.strip())
    if val.lower().startswith('file:///'):
        rest = val[8:]
        return rest if re.match(r'^[A-Za-z]:', rest) else '/' + rest
    if val.lower().startswith('file://'):
        return val[7:]
    return val

def ag_cwd(row):
    """Extract a project/workspace path from Antigravity transcript records when present."""
    if not isinstance(row, dict):
        return None
    containers = [row]
    meta = row.get('metadata')
    if isinstance(meta, dict):
        containers.append(meta)
    for obj in containers:
        for key in ('cwd', 'workspace', 'workspace_root', 'workspace_path', 'project_root', 'project'):
            val = obj.get(key)
            if isinstance(val, str) and val.strip():
                return _uri_to_path(val)
        uris = obj.get('workspace_uris')
        if isinstance(uris, list):
            for u in uris:
                p = _uri_to_path(u)
                if p:
                    return p
    return None

def ag_user(s):
    if not isinstance(s,str): return ''
    matches=re.findall(r'<USER_REQUEST>(.*?)</USER_REQUEST>',s,re.S)
    return '\n'.join(x.strip() for x in matches) if matches else s

class CodingMetrics:
    def __init__(self,year,*,signal=False):
        self.native = None
        if signal:
            self.native = SignalNative(year)
        self.year=year; self.events={}; self.usage={}; self.searches={}; self.issues=Counter(); self.models=defaultdict(set); self.projects=defaultdict(set); self.observed=defaultdict(set); self.pending={}
        self.seen_claude_uuids=set()
        self._claude_usage_owner={}; self._claude_sub_usage_owner={}
        self._claude_search_owner={}; self._claude_sub_search_owner={}
        self.sub_usage={}; self.sub_searches={}; self.sub_edits={}; self.sub_models=defaultdict(set); self.sub_files=Counter()
        self.sub_price=SignalPrice(year,allow_sidechain=True)
        self.automated_sessions=set(); self.automated_records=Counter()
    def record(self,src,sid,stamp,kind,key,name=None):
        if stamp and stamp.year==self.year:
            self.events[(src,sid,kind,str(key))]=name
            self.observed[src].add(kind)
    def model(self,src,sid,stamp,model):
        if stamp and stamp.year==self.year and valid_model_id(model):
            self.models[src].add(model)
        elif stamp and stamp.year==self.year and isinstance(model,str) and model and model!='<synthetic>':
            self.issues['unsupported_model_records']+=1
    def project(self,src,stamp,cwd):
        if stamp and stamp.year==self.year and isinstance(cwd,str) and cwd.strip():
            norm=cwd.strip().replace('\\','/').rstrip('/')
            if norm.startswith('//?/') and re.match(r'^[A-Za-z]:', norm[4:]):
                norm=norm[4:]
            if re.match(r'^[A-Za-z]:', norm):
                norm=norm.casefold()
            if norm:
                self.projects[src].add(ident(norm))
    def scan(self,path,src,timestamp,store=None,subagent_only=False,origins=None):
        if src not in ('claude','codex','antigravity'): return
        if subagent_only:
            self.sub_files[src]+=1
        sid=ag_session(path) if src=='antigravity' else file_stem(path)
        previous=None; prior_time=None; cwd=None; model=None; sub=False; automated=False; calls={}; errors=set(); local_usage={}; local_sub_usage={}; file_seq=[]; sub_file_seq=[]; sub_codex_patches={}
        try:
            def native_rows():
                rows=records(path,src,self.issues,store)
                if src=='claude':
                    def excluded(session,row):
                        stamp=timestamp(row.get('timestamp'))
                        if stamp and stamp.year==self.year:
                            self.automated_sessions.add((src,session))
                            self.automated_records[src]+=1
                    rows=foreground_claude(rows,self.issues,sid,excluded)
                for i,r in rows:
                    yield i,r
                    p = r.get('payload') or {}
                    if src == 'codex' and isinstance(p,dict) and r.get('type') == 'event_msg' and p.get('type') == 'item_completed':
                        start=iso(p.get('started_at_ms'),milliseconds=True) or r.get('timestamp')
                        end=iso(p.get('completed_at_ms'),milliseconds=True) or r.get('timestamp')
                        for item in project(p.get('item'),start,end):
                            yield i,item
            for i,r in native_rows():
                if not isinstance(r,dict):continue
                t=timestamp(r.get('created_at') if src=='antigravity' else r.get('timestamp')); kind=r.get('type'); p=r.get('payload') or {}
                if not isinstance(p,dict): continue
                if src=='claude':
                    if r.get('isMeta') or r.get('isCompactSummary'):continue
                    ruuid=r.get('uuid')
                    if isinstance(ruuid,str) and ruuid:
                        if ruuid in self.seen_claude_uuids:
                            continue
                        self.seen_claude_uuids.add(ruuid)
                    sid=str(r.get('sessionId') or sid); k=ruuid or ident(r.get('timestamp'),kind,i)
                    m=r.get('message') or {}; content=m.get('content') if isinstance(m,dict) else None
                    if subagent_only or r.get('isSidechain'):
                        if kind=='assistant' and isinstance(m,dict):
                            if t and t.year==self.year and valid_model_id(m.get('model')):
                                self.sub_models[src].add(m.get('model'))
                            self.sub_price.feed(src,sid,t,r,p)
                            mid=m.get('id'); u=m.get('usage')
                            server=u.get('server_tool_use') if isinstance(u,dict) else None
                            searches=server.get('web_search_requests') if isinstance(server,dict) else None
                            if mid and t and t.year==self.year and integer(searches):
                                mid_s=str(mid)
                                owner_sid=self._claude_sub_search_owner.setdefault(mid_s,sid)
                                sk=(src,owner_sid,mid_s)
                                self.sub_searches[sk]=max(searches,self.sub_searches.get(sk,0))
                            if mid and isinstance(u,dict) and all(integer(u.get(x)) for x in ('input_tokens','output_tokens')) and m.get('model')!='<synthetic>':
                                fields=('input_tokens','output_tokens','cache_creation_input_tokens','cache_read_input_tokens')
                                if all(integer(u.get(x,0)) for x in fields):
                                    vals=tuple(u.get(x,0) for x in fields); key=(src,sid,str(mid))
                                    if t and t.year==self.year and (key not in local_sub_usage or sum(vals)>=sum(local_sub_usage[key])):local_sub_usage[key]=vals
                        elif kind=='user' and t and t.year==self.year and isinstance(content,list):
                            results=[b for b in content if isinstance(b,dict) and b.get('type')=='tool_result']
                            if len(results)==1 and results[0].get('is_error',False) is False and results[0].get('tool_use_id'):
                                info=r.get('toolUseResult')
                                if isinstance(info,dict) and info.get('success') is not False and not info.get('error'):
                                    diff=_claude_diff(info)
                                    if any(diff):
                                        self.sub_edits[(src,str(results[0]['tool_use_id']))]=diff
                        continue
                    if kind=='pr-link' and type(r.get('prNumber')) is int and r['prNumber']>0:
                        repository=r.get('prRepository');url=r.get('prUrl')
                        if isinstance(repository,str) and repository:
                            self.record(src,sid,t,'pull_requests',ident(repository,r['prNumber']))
                        elif isinstance(url,str) and url:
                            self.record(src,sid,t,'pull_requests',ident(url))
                    if self.native is not None: self.native.feed(src,sid,t,r,p)
                    self.project(src,t,r.get('cwd'))
                    if kind=='assistant' and isinstance(m,dict):
                        self.model(src,sid,t,m.get('model')); mid=m.get('id'); u=m.get('usage')
                        server=u.get('server_tool_use') if isinstance(u,dict) else None
                        searches=server.get('web_search_requests') if isinstance(server,dict) else None
                        if mid and t and t.year==self.year and integer(searches):
                            mid_s=str(mid)
                            owner_sid=self._claude_search_owner.setdefault(mid_s,sid)
                            sk=(src,owner_sid,mid_s)
                            self.searches[sk]=max(searches,self.searches.get(sk,0))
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
                        sid=str(p.get('id') or sid); cwd=p.get('cwd'); source=p.get('source')
                        origin=codex_origin(p) or codex_origin((origins or {}).get(sid,{}))
                        sub=origin in ('subagent','exec')
                        automated=origin=='automation'
                        if automated:
                            continue
                        if sub:
                            self.sub_files[src]+=1
                        if self.native is not None:
                            if sub: self.native.child(t,sid,p)
                            else: self.native.feed(src,sid,t,r,p)
                        continue
                    if automated:
                        if t and t.year==self.year:
                            self.automated_sessions.add((src,sid))
                            self.automated_records[src]+=1
                        continue
                    if sub:
                        if kind=='turn_context':
                            m_name=p.get('model') or model
                            if t and t.year==self.year and valid_model_id(m_name):
                                self.sub_models[src].add(m_name)
                        elif kind=='response_item' and et in ('function_call','custom_tool_call') and p.get('name')=='apply_patch' and p.get('call_id'):
                            raw_patch=p.get('input')
                            if raw_patch is None and isinstance(p.get('arguments'),str):
                                try: raw_patch=json.loads(p['arguments']).get('patch')
                                except ValueError: raw_patch=None
                            if isinstance(raw_patch,str):
                                diff=patch_lines(raw_patch)
                                if any(diff):
                                    sub_codex_patches[str(p['call_id'])]=diff
                        elif kind=='response_item' and et in ('function_call_output','custom_tool_call_output') and p.get('call_id') and t and t.year==self.year:
                            cid=str(p['call_id'])
                            if cid in sub_codex_patches:
                                out=p.get('output')
                                code=out.get('exit_code') if isinstance(out,dict) else None
                                text_out=out.get('output') if isinstance(out,dict) else out
                                if isinstance(text_out,str) and (code is None or code==0) and not _TOOL_FAILURE.search(text_out) and _TOOL_RESPONSE.search(text_out):
                                    self.sub_edits[(src,cid)]=sub_codex_patches[cid]
                        elif kind=='event_msg' and et=='token_count':
                            info=p.get('info'); u=info.get('total_token_usage') if isinstance(info,dict) else None
                            if isinstance(u,dict) and all(integer(u.get(x)) for x in ('input_tokens','output_tokens','total_tokens')):
                                v=tuple(u[x] for x in ('input_tokens','output_tokens','total_tokens'))
                                if previous is not None and t and prior_time and t>=prior_time and all(x>=y for x,y in zip(v,previous)):
                                    if t.year==self.year and prior_time.year==self.year and v!=previous:
                                        sub_file_seq.append((t.isoformat(),previous,v))
                                previous=v;prior_time=t
                        continue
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
                    cwd = ag_cwd(r) or cwd
                    self.project(src, t, cwd)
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
            if src=='codex' and sub and sub_file_seq:
                total=sum(v[2]-p[2] for _,p,v in sub_file_seq); key=(src,sid,'observed_deltas')
                if key not in self.sub_usage or total>self.sub_usage[key][2]:self.sub_usage[key]=(sum(v[0]-p[0] for _,p,v in sub_file_seq),sum(v[1]-p[1] for _,p,v in sub_file_seq),total)
            for k,v in local_usage.items():
                if k[0]=='claude':
                    owner_sid=self._claude_usage_owner.setdefault(k[2],k[1])
                    k=('claude',owner_sid,k[2])
                if k not in self.usage or sum(v)>sum(self.usage[k]):self.usage[k]=v
            for k,v in local_sub_usage.items():
                if k[0]=='claude':
                    owner_sid=self._claude_sub_usage_owner.setdefault(k[2],k[1])
                    k=('claude',owner_sid,k[2])
                if k not in self.sub_usage or sum(v)>sum(self.sub_usage[k]):self.sub_usage[k]=v
        except OSError:self.issues['unreadable_telemetry_file']+=1
    def _subagent_summary(self):
        sub_usage=defaultdict(Counter)
        for (src,sid,key),v in self.sub_usage.items():
            if src=='claude':
                for k,n in zip(('fresh_input','output','cache_write','cache_read'),v):sub_usage[src][k]+=n
                sub_usage[src]['observed_token_volume']+=sum(v);sub_usage[src]['messages_with_usage']+=1
            else:
                for k,n in zip(('input_including_cache','output','observed_token_delta'),v):sub_usage[src][k]+=n
                sub_usage[src]['sessions_with_deltas']+=1
        sub_searches=Counter()
        for (src,sid,mid),n in self.sub_searches.items():
            sub_searches[src]+=n
        sub_edits=defaultdict(Counter)
        for (src,cid),(added,removed,new_files) in self.sub_edits.items():
            sub_edits[src]['changes']+=1; sub_edits[src]['added']+=added; sub_edits[src]['removed']+=removed; sub_edits[src]['new_files']+=new_files
        sub_price_prompts={('claude',sid):[True] for sid in self.sub_price._by_session}
        sub_price_res=self.sub_price.result(sub_price_prompts)['agents']['claude'] if sub_price_prompts else None
        out={}
        sources=set(sub_usage)|set(sub_searches)|set(sub_edits)|set(self.sub_models)|set(self.sub_files)
        for src in sorted(sources):
            entry={}
            if self.sub_files[src]: entry['files_scanned']=self.sub_files[src]
            if sub_usage[src]: entry['usage']=dict(sub_usage[src])
            if sub_edits[src]: entry['edits']=dict(sub_edits[src])
            if sub_searches[src]: entry['server_web_searches']=sub_searches[src]
            if self.sub_models[src]: entry['models']=sorted(self.sub_models[src])
            if src=='claude' and sub_price_res and sub_price_res.get('priced'):
                entry['estimated_usd_micros']=sum(m['usd_micros'] for m in sub_price_res['models'].values())
                entry['priced_records']=sub_price_res['priced']
                if sub_price_res.get('excluded'): entry['excluded_price_records']=sub_price_res['excluded']
            if entry:
                out[src]=entry
        return out
    def result(self):
        per=defaultdict(Counter); tools=defaultdict(Counter)
        for (src,sid,kind,key),name in self.events.items():
            per[src][kind]+=1
            # Only broadly known tool categories, not private custom names.
            if kind=='tool_calls':
                cat={'Shell':'shell','Edit':'edit','Write':'edit','Read':'read','Search':'read','MCP':'MCP'}.get(category(name),'other')
                tools[src][cat]+=1
        for (src,sid,mid),n in self.searches.items():
            per[src]['server_web_searches']+=n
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
        res={'events_by_source':{k:dict(v) for k,v in per.items()},'tool_categories_by_source':{k:dict(v) for k,v in tools.items()},'usage_by_source':{k:dict(v) for k,v in usage.items()},'observed_models_by_source':{k:sorted(v) for k,v in self.models.items()},'working_directories_by_source':{k:len(v) for k,v in self.projects.items()},'issues':dict(self.issues),'share_metrics':share,'scope':'Observed native records, foreground Claude/Codex only; subagent tokens/edits/searches tracked separately in subagents_by_source when present; Antigravity explicit model step counters/tool-call arrays (can include subagents); no cross-provider token total. Codex excludes initial snapshots and year-crossing intervals. Missing is not zero.'}
        subagents=self._subagent_summary()
        if self.automated_sessions:
            res['automated_by_source']={src:dict(sessions=sum(s==src for s,sid in self.automated_sessions),
                                               records=self.automated_records[src])
                                        for src in sorted(self.automated_records)}
        if subagents:
            res['subagents_by_source']=subagents
        return res
