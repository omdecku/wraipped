"""Atlas: optional, independent observations. No payloads, paths, prompts, tool IDs or timestamps are exported."""
from collections import Counter
import datetime as dt
from hashlib import sha256
import json
import re
from signal_native import _identity, _mapping, _array, _args, _claude_diff, _milliseconds, _GAP

# Deliberately narrow. Exclude prose, data, config, notebooks and minified/vendor files.
EXT = frozenset('py pyw js jsx mjs cjs ts tsx mts cts css scss less html htm vue svelte astro rs go java kt kts c cc cpp cxx h hpp cs fs swift m mm php rb sh bash ps1 lua r pl sql dart scala ex exs erl elm zig hs clj'.split())
LABEL = re.compile(r'[a-z][a-z-]{1,30}(?::[a-z][a-z-]{1,30})?\Z')
SECRET = re.compile(r'(?:^|[:-])(?:key|api-key|token|password|secret|auth|sk|ghp|bearer)(?:-|:|$)')


def safe_name(label):
    return isinstance(label, str) and len(label) <= 38 and LABEL.fullmatch(label) and not SECRET.search(label)


def _effect(result):
    path = result.get('filePath')
    if not isinstance(path, str) or not path or len(path) > 1024:
        return
    path = path.replace('\\', '/')
    if (path.rsplit('.',1)[-1].lower() not in EXT or '.' not in path.rsplit('/',1)[-1] or
            re.search(r'(?i)(?:^|/)(?:vendor|dist|build|node_modules|\.git|generated)/|(?:\.min|\.bundle|\.generated)\.', path)):
        return
    if result.get('type') == 'create':
        payload = result.get('content')
        if not isinstance(payload, str) or len(payload) > 8_000_000:
            return
    else:
        hunks = _array(result.get('structuredPatch'))
        if not hunks or any(not isinstance(_mapping(h).get('lines'), list) or
                           not all(isinstance(line,str) for line in h['lines']) for h in hunks):
            return
        payload = [(h.get('oldStart'),h.get('newStart'),h['lines']) for h in hunks]
    delta = _claude_diff(result)
    if not any(delta):
        return
    # Ignore IDs, labels and timestamps: identical change to same target counts once even on a retry.
    stamp = sha256(json.dumps([path, payload], separators=(',',':'), sort_keys=True).encode()).digest()
    return stamp,delta


class Probe:
    """Extra Claude observations join the existing foreground ID gates; no text search."""
    def __init__(self):
        self.labels, self.effects, self.activations = {}, {}, {}

    def feed(self, src, sid, stamp, row, year):
        if (src != 'claude' or not stamp or stamp.year != year or row.get('isSidechain')
                or row.get('isMeta') or row.get('isCompactSummary')):
            return
        blocks = _array(_mapping(row.get('message')).get('content'))
        if row.get('type') == 'assistant':
            for b in blocks:
                if _mapping(b).get('type') != 'tool_use' or b.get('name') != 'Skill' or not b.get('id'):
                    continue
                args = _args(b)
                label = args.get('skill',args.get('skill_name'))
                k = sid,_identity(b['id'])
                value = label if safe_name(label) else None
                if k in self.labels and self.labels[k] != value:
                    value = None
                self.labels[k] = value
        elif row.get('type') == 'user':
            results = [b for b in blocks if _mapping(b).get('type') == 'tool_result']
            for b in results:
                if b.get('is_error',False) is not False:
                    continue
                k = sid,_identity(b.get('tool_use_id'))
                info = _mapping(row.get('toolUseResult')) if len(results) == 1 else {}
                if info.get('success') is False or info.get('error'):
                    self.activations[k] = self.effects[k] = None
                    continue
                if info.get('filePath'):
                    val = _effect(info)
                    if k in self.effects and self.effects[k] != val:
                        val = None
                    self.effects[k] = val
                # A mere attempt, a pasted skill guide and a mention in dialogue do not count.
                text = b.get('content')
                if isinstance(text,list) and len(text)==1:
                    text = _mapping(text[0]).get('text')
                m = re.fullmatch(r'Launching skill:\s*([a-z:-]{1,38})[ \r\n]*',text) if isinstance(text,str) and len(text)<=100 else None
                if m or info.get('success') is True:
                    label = m[1] if m else info.get('commandName')
                    mark = _identity(label) if safe_name(label) else None
                    if k in self.activations and self.activations[k] != mark:
                        mark = None
                    self.activations[k] = mark

    def tally(self, prompts, native):
        # A conflicting or unsuccessful result suppresses an otherwise valid attempt.
        code, skill = {}, {}
        candidates = set()
        for (src,sid),seq in prompts.items():
            tr = native.traces.get((src,sid))
            if not tr or src!='claude' or not seq:
                continue
            for key,call in tr.calls.items():
                k = sid,key
                if call[1] in ('Edit','Write'):
                    candidates.add(key)
                diff, _, ok = tr.responses.get(key,(None,None,False))
                if not ok:
                    continue
                if call[1] == 'Skill':
                    label = self.labels.get(k)
                    if label and self.activations.get(k) == call[5] == _identity(label):
                        skill[key] = label if skill.get(key,label) == label else None
                elif call[1] in ('Edit','Write'):
                    effect = self.effects.get(k)
                    if effect and effect[1] == diff:
                        code[key] = effect if code.get(key,effect) == effect else None
        rows = dict(v for v in code.values() if v)
        counts = Counter(v for v in skill.values() if v)
        return {
            'code': dict(candidates=len(candidates), changes=len(rows),
                         added=sum(t[0] for t in rows.values()), removed=sum(t[1] for t in rows.values()),
                         created=sum(t[2] for t in rows.values())),
            'skills': dict(confirmed=sum(counts.values()), distinct=len(counts),
                           leaders=dict(sorted(counts.items(), key=lambda p:(-p[1],p[0]))[:5])),
        }


def windows(stamps, tr):
    """Prompt → observed work events; no bridging prompts, aborts, ties or silences >10 min."""
    stops = set(tr.stops.values())
    events = sorted(set(tr.ticks) | {c[0] for c in tr.calls.values()} | stops)
    prompts = sorted(set(stamps))
    i = 0
    for j,start in enumerate(prompts):
        end = prompts[j+1] if j+1<len(prompts) else None
        while i<len(events) and events[i]<=start:
            i += 1
        prev = start
        while i<len(events) and (end is None or events[i]<end):
            tick = events[i]
            i += 1
            if tick-prev <= _GAP and tick not in stops:
                yield prev,tick
            if tick in stops:
                break
            prev = tick


def merge(intervals):
    spans = []
    for left,right in sorted(intervals):
        if right <= left:
            continue
        if spans and left <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1],right)
        else:
            spans.append([left,right])
    return spans


def activity(prompts,native):
    intervals = [span for k,seq in prompts.items() if k in native.traces
                 for span in windows(seq,native.traces[k])]
    spans = merge(intervals)
    # Round only after the union. Sum-of-gaps is never presented as elapsed time.
    ms = lambda rows: _milliseconds(sum((b-a for a,b in rows),dt.timedelta()))
    return dict(union_ms=ms(spans), overlap_ms=ms(intervals)-ms(spans),
                span_ms=max((_milliseconds(b-a) for a,b in spans),default=0))


def measure(signal,native,result):
    if result.get('version') != 2:
        return
    return {'version':1, 'activity':activity(signal.native_prompts,native),
            **native.atlas_probe.tally(signal.native_prompts,native), 'receipt':None}


def _require(ok):
    if not ok:
        raise ValueError('Invalid or unverifiable Atlas measurements')


def reviewed_cost(path, expected, limits):
    """Optional legacy Anthropic organization cost report. No API calls or credentials.

    An operator must first verify the original report and provide its independent SHA.
    Only daily, ungrouped, complete pages (one explicit USD row per day). The endpoint
    uses decimal cents. This describes the organization, NOT the covered conversations.
    """
    from decimal import Decimal
    if not path and not expected:
        return
    _require(path and expected and limits and path.is_file() and not path.is_symlink()
             and path.stat().st_size <= 2_000_000)
    raw = path.read_bytes()
    _require(sha256(raw).hexdigest()==expected)
    def unique(pairs):
        _require(len(pairs)==len(dict(pairs)))
        return dict(pairs)
    obj = json.loads(raw, object_pairs_hook=unique)
    _require(isinstance(obj,dict) and obj.get('has_more') is False and
             obj.get('next_page') is None and isinstance(obj.get('data'),list) and obj['data'])
    lower, upper = [dt.date.fromisoformat(x[:10]) for x in limits]
    days = []
    total = Decimal(0)
    for bucket in obj['data']:
        _require(isinstance(bucket,dict))
        t = [dt.datetime.fromisoformat(str(bucket.get(k)).replace('Z','+00:00')) for k in ('starting_at','ending_at')]
        _require(all(d.utcoffset()==dt.timedelta(0) and d.time()==dt.time() for d in t)
                 and t[1]-t[0]==dt.timedelta(days=1) and lower<=t[0].date()<=upper)
        rows=bucket.get('results')
        _require(isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict))
        row=rows[0]
        _require(row.get('currency')=='USD' and all(v is None for k,v in row.items() if k not in ('amount','currency')))
        amount=row.get('amount')
        _require(isinstance(amount,str) and re.fullmatch(r'[0-9]{1,14}(?:\.[0-9]{1,12})?',amount))
        total += Decimal(amount)
        days.append(t[0].date())
    _require(all(b-a==dt.timedelta(days=1) for a,b in zip(days,days[1:])))
    # Exact cents as a decimal string: distinguish a tiny positive charge from a confirmed zero.
    return dict(provider='anthropic.org.legacy', proof=expected, cents=format(total,'f'),
                start=days[0].isoformat(), end=days[-1].isoformat(), days=len(days))


def bind(signal, extension, limits=None):
    """Validate additional private fields. Never mutate the verified collector object."""
    if extension is None:
        return signal
    def exact(obj,names):
        _require(type(obj) is dict and obj.keys()==set(names.split()))
    def counts(obj,names):
        exact(obj,names)
        _require(all(type(v) is int and 0<=v<2**53 for v in obj.values()))
    _require(signal and signal['version']==2)
    exact(extension,'version activity code skills receipt')
    _require(type(extension['version']) is int and extension['version']==1)
    t,c,k,r=[extension[key] for key in ('activity','code','skills','receipt')]
    counts(t,'union_ms overlap_ms span_ms')
    counts(c,'changes added removed created candidates')
    _require(t['span_ms']<=t['union_ms'] and bool(t['span_ms'])==bool(t['union_ms']))
    src=signal['rpg']['agents']['claude']
    _require(c['created']<=c['changes']<=c['candidates']<=sum(src.get('categories',{}).get(n,0) for n in ('Edit','Write')))
    _require(c['added']<=src.get('added',0) and c['removed']<=src.get('removed',0))
    _require(c['changes'] or not (c['added'] or c['removed']))
    exact(k,'confirmed distinct leaders')
    counts({x:k[x] for x in ('confirmed','distinct')},'confirmed distinct')
    _require(k['distinct']<=k['confirmed']<=src.get('skill_runs',0) and k['distinct']<=src.get('skills',0))
    leaders=k['leaders']
    _require(type(leaders) is dict and len(leaders)==min(5,k['distinct']))
    _require(all(safe_name(label) and type(n) is int and n>0 for label,n in leaders.items()))
    _require(sum(leaders.values())<=k['confirmed'] and (k['distinct']>5 or sum(leaders.values())==k['confirmed']))
    if r is not None:
        exact(r,'provider proof cents start end days')
        _require(r['provider']=='anthropic.org.legacy' and isinstance(r['proof'],str)
                 and re.fullmatch('[a-f0-9]{64}',r['proof']) and isinstance(r['cents'],str)
                 and re.fullmatch(r'\d{1,17}(?:\.\d{1,12})?',r['cents']) and type(r['days']) is int)
        _require(limits and all(isinstance(r[k],str) for k in ('start','end')))
        a,b=[dt.date.fromisoformat(r[k]) for k in ('start','end')]
        _require(1<=r['days']==(b-a).days+1 and limits[0][:10]<=a.isoformat()<=b.isoformat()<=limits[1][:10])
    return {**signal,'_atlas':extension}
