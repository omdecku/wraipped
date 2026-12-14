"""Private, in-memory index of visible dialogue. All matches are editorial leads."""
from collections import Counter, defaultdict, deque
from hashlib import sha256
from itertools import islice
import json
import re

from share_metrics import REWORK

WORD = re.compile(r"[\w]+(?:[./-][\w]+)*")
STOP = set("the for with that please this from and can now you are have just change make check fix это как что для нужно или так вот уже ещё еще мне тебе надо давай сделай проверь тебя через теперь если при чтобы только после".split())
REVERSE = re.compile(r'\b(?:откат\w*|отменил\w*|вернули|остановил\w*|передумал\w*|rolled back|reverted|cancelled|canceled)\b', re.I)
NEG = re.compile(r"\b(?:не (?:работ\w*|получил\w*|провер\w*|то|вижу|помог\w*|заработ\w*)|сломал\w*|опять|still broken|failed|didn.t work|not (?:working|verified|fixed))\b", re.I)
WIN = re.compile(r'\b(?:заработал\w*|получилось|оставляем|всё работает|все работает|проверил\w*|выпустил\w*|наконец-то|works now|it works|confirmed|shipped|verified|passed|fixed it)\b', re.I)
PIVOT = re.compile(r'\b(?:вместо|раньше|больше не|теперь всегда|сначала|никогда|каждый раз|instead|used to|from now on|always|never)\b', re.I)
NEW = re.compile(r'^(?:теперь другая|новая задача|следующая задача|другой вопрос|new task|unrelated|next task|switch to)\b', re.I)
FOLLOW = re.compile(r'^(?:наконец|теперь|проверил\w*|да|нет|спасибо|но|сейчас|сегодня|на складе|thanks|yes|no|now|tested|actually)\b', re.I)
VOICE = re.compile(r'[!?]{2,}|\b(?:ахах\w*|лол|блин|серьезно|серьёзно|смешно|lol|haha\w*|seriously|finally)\b', re.I)
LANES = ('linked','quiet','reversal','voice','change','project','revision','coverage')


# The two broad views expose more dialogue than the sampled leads. Screen whole
# messages before splitting them so a secret cannot cross a segment boundary.
ARCHIVE_WRAPPER = re.compile(
    r'^\s*(?:\x60{3}[^\n]*\n)?\s*(?:#{1,6}\s*)?(?:'
    r'AGENTS\.md(?:\s+instructions)?\b|<(?:environment_context|system-reminder|'
    r'user_instructions|permissions.instructions|instructions|developer|system|'
    r'task-notification|turn_aborted|hook_prompt|local-command-|command-name|'
    r'command-message|scheduled-task|pasted_content|conversation_summary|'
    r'memory_summary|previous_recap|context_compaction)\b|'
    r'\[(?:Automated\b|Request interrupted\b|REDACTED PRIVATE KEY\])|'
    r'Automation:|Base directory for this skill\b|'
    r'This session is being continued\b|You are an? (?:assistant|AI|agent)\b|'
    r'(?:conversation|session) (?:summary|recap)\s*[:\n]|'
    r'(?:memory_summary|previous conversation recap|BEGIN (?:MEMORY_SUMMARY|'
    r'CONTEXT SUMMARY))\b|={3,}\s*(?:MEMORY_SUMMARY|CONVERSATION_SUMMARY)\b)', re.I)
ARCHIVE_BLOCK = re.compile(
    r'(?im)^\s*(?:={3,}\s*(?:MEMORY_SUMMARY|CONVERSATION_SUMMARY)\b|'
    r'<(?:environment_context|system-reminder|user_instructions|permissions.instructions|'
    r'conversation_summary|memory_summary|previous_recap|context_compaction)\b|'
    r'#{1,6}\s*AGENTS\.md(?:\s+instructions)?\b)')
PRIVATE_BLOCK = re.compile(r'(?im)^\s*(?:Store this|Use this|Copy this|Save this|Here(?: is|.s))\s+'
                           r'(?:my |your |the |this )?(?:seed phrase|recovery phrase|private key)\b')
PRIVATE_PATH = re.compile(
    r"""(?ix)
    (?:["'](?:[A-Z]:[\\/]|\\\\|~[\\/]|/(?:home|Users|root|tmp|var|etc|mnt)/)[^"'\r\n]+["'])
    |
    (?:[A-Z]:[\\/]|\\\\|(?<!\w)~[\\/]|(?<![:\w/])/(?:home|Users|root|tmp|var|etc|mnt)/)
       [^\s"'<>;\x60]+(?:[ ]+[^\s"'<>;\x60\\/]+[\\/][^\s"'<>;\x60]*)*
    |
    (?<![\w-])(?:\.env(?:\.[\w.-]+)?|\.ssh(?:[\\/][^\s"'<>;\x60]*)?|
        \.aws[\\/][^\s"'<>;\x60]*|\.kube[\\/][^\s"'<>;\x60]*|
        id_(?:rsa|dsa|ecdsa|ed25519)(?:\.pub)?|[\w.-]+\.(?:pem|pfx|p12|key))\b
    """)
PRIVATE_VALUE = re.compile(
    r"""(?imx)\b(?:api[_ -]?key|password|passwd|secret|client[_ -]?secret|auth(?:orization)?|
        access[_ -]?token|refresh[_ -]?token|token|private[_ -]?key|seed[_ -]?phrase|
        recovery[_ -]?phrase)\s*[:=]\s*
        (?:"[^"\r\n]*"|'[^'\r\n]*'|[^\r\n,;]+)""")
PRIVATE_TOKEN = re.compile(
    r'(?i)\b(?:AKIA[A-Z0-9]{16}|ASIA[A-Z0-9]{16}|xox[baprs]-[\w-]{8,}|'
    r'github_pat_[\w_]{12,}|eyJ[\w-]{5,}\.[\w-]{5,}\.[\w-]{5,}|'
    r'(?:sk|rk)_(?:live|test)_[\w-]{8,})\b')
PRIVATE_URL = re.compile(r'\b(?:https?|ssh|ftp)://[^\s/"\x60]+@[^\s"\x60]+'
                         r'|\bhttps?://[^\s?"\x60]+\?[^\s"\x60]+')
PRIVATE_PHONE = re.compile(r'(?<!\w)\+\d{1,3}(?:[ .()-]*\d){9,12}(?!\w)')
SEGMENT = 1000  # Unicode code points; offsets refer to screened text.
PAGE_BYTES = 60_000  # Encoded ASCII JSON item bytes; small fixed wrapper is extra.
PACK_BYTES = 128 * 1024 - 4096  # Save headroom for counts and JSON envelope.


def screen_breadth(body):
    """Defense in depth for private review; not a publication scrubber."""
    if ARCHIVE_WRAPPER.match(body) or ARCHIVE_BLOCK.search(body) or PRIVATE_BLOCK.search(body):
        return ''
    body = PRIVATE_URL.sub('[PRIVATE URL]', body)
    body = PRIVATE_PATH.sub('[PRIVATE PATH]', body)
    body = PRIVATE_VALUE.sub('[REDACTED ASSIGNMENT]', body)
    body = PRIVATE_TOKEN.sub('[REDACTED]', body)
    body = PRIVATE_PHONE.sub('[PHONE]', body)
    return body


def options(parser):
    parser.add_argument('--explore', choices=['projects','tasks','timeline','episode','edges','around','related','search','user-pass','session'])
    parser.add_argument('--ref', help='Opaque session, episode or turn ID')
    parser.add_argument('--refs', action='append', default=[], help='Repeatable or comma-separated episode/turn/session IDs for batch edges')
    parser.add_argument('--project', help='Opaque project ID')
    parser.add_argument('--query', help='Literal substring for search')
    parser.add_argument('--limit', type=int, default=12)
    parser.add_argument('--pack', action='store_true', help='One-scan bounded user-pass; partial if the full pass does not fit')
    parser.add_argument('--offset', type=int, default=0, help='Skip result rows')
    parser.add_argument('--start', type=int, help='Character offset within the referenced turn for around')


def digest(value):
    return sha256(value.encode()).hexdigest()[:16]


def project_id(cwd):
    if not isinstance(cwd,str) or not cwd.strip():
        return None
    path = cwd.strip().replace('\\','/').rstrip('/')
    # Native Windows metadata may use an extended drive path for the same cwd.
    if path.startswith('//?/') and re.match('^[A-Za-z]:', path[4:]):
        path = path[4:]
    if re.match('^[A-Za-z]:', path):
        path = path.casefold()
    if not path or re.fullmatch(r'(?:[a-z]:|[a-z]:/users/[^/]+|/(?:home|Users)/[^/]+)',path) or path.split('/')[-1].casefold() in {'users','home','desktop','tmp','downloads','documents','projects','workspace','vc'}:
        return None
    return 'P'+digest(path)


def signal(body):
    for name, rx in [('reversal',REVERSE),('revision',NEG),('revision',REWORK),
                     ('quiet',WIN),('change',PIVOT),('voice',VOICE)]:
        hit = rx.search(body)
        if hit:
            return name, hit.start()
    return 'project', 0


def excerpt(turn, width=260, focus=None, start=None):
    text = turn['text']
    if start is None:
        pos = turn['pos'] if focus is None else focus
        start = max(0,min(pos-width//3,len(text)-width))
    end = min(len(text),start+width)
    return dict(id=turn['id'],session=turn['session'],source=turn['source'],time=turn['time'],
                project=turn['project'],episode=turn.get('episode'),
                role=turn['role'],text=text[start:end],start=start,end=end,length=len(text))


class Archive:
    def __init__(self):
        self.sessions = defaultdict(list)
        self.turns = {}
        self.tasks = {}
        self.by_turn = {}
        self.projects = defaultdict(list)
        self.postings = defaultdict(list)
        self.templates = Counter()
        self.names = defaultdict(set)

    def add(self, source, sid, time, role, text, cwd, key):
        session = 'S'+digest(source+'|'+sid)
        lane, pos = signal(text)
        row = dict(id='T'+key[:16],session=session,source=source,time=time,role=role,
                   text=text,project=project_id(cwd),lane=lane,pos=pos)
        self.sessions[session].append(row)
        if row['project']:
            self.names[row['project']].update(WORD.findall(cwd.replace('\\','/').rstrip('/').split('/')[-1].casefold()))
        self.turns[row['id']] = row

    def build(self):
        for rows in self.sessions.values():
            rows.sort(key=lambda t:t['time'])
            # Inherit a session's project only when the session has one unambiguous project.
            proj_set = {t['project'] for t in rows if t['project']}
            if len(proj_set) == 1:
                only_proj = next(iter(proj_set))
                for t in rows:
                    if not t['project']:
                        t['project'] = only_proj
            task = None
            for i,t in enumerate(rows):
                t['index'] = i
                if t['role']=='user':
                    words = WORD.findall(t['text'].casefold())
                    terms = {w for w in words if len(w)>2 and w not in STOP and not w.isdigit()}
                    # Preserve short reactions and explicit follow-ups with their antecedent.
                    terms -= self.names[t['project']]
                    split = (task is None or t['project'] != task['project'] or NEW.search(t['text'])
                             or (len(terms)>=4 and not terms.intersection(task['terms'])
                                 and t['lane'] in ('project','change') and len(words)>=6
                                 and not FOLLOW.search(t['text'])))
                    if split:
                        task = dict(id='E'+t['id'][1:],project=t['project'],rows=[],terms=set(),users=[])
                        self.tasks[task['id']] = task
                        self.projects[t['project']].append(task)
                    task['users'].append(t)
                    task['terms'].update(terms)
                    template = digest(re.sub(r'\d+', '#', ' '.join(words)))
                    self.templates[template] += 1
                    t['template'] = template
                if task and task['project']==t['project']:
                    t['episode'] = task['id']
                    task['rows'].append(t)
                    self.by_turn[t['id']] = task
                else:
                    task = None
        for task in self.tasks.values():
            for term in task['terms']:
                self.postings[task['project'],term].append(task['id'])
        for tasks in self.projects.values():
            tasks.sort(key=lambda e:e['rows'][0]['time'])

    def related(self,task):
        project = task['project']
        if not project:
            return []
        votes = Counter()
        for term in sorted(task['terms']):
            ids = self.postings[project,term]
            if len(ids) <= min(80,max(4,len(self.projects[project])//5)):
                votes.update(ids)
        return [self.tasks[k] for k,n in votes.most_common()
                if n>=2 and k!=task['id'] and
                self.tasks[k]['users'][0]['template']!=task['users'][0]['template']]

    def project_months(self):
        """Complete private inventory before portrait sampling. No paths or dialogue."""
        groups = defaultdict(list)
        for t in self.turns.values():
            if t['role']=='user':
                groups[t['time'][:7],t['project'] or ''].append(t)
        rows = []
        for (month,project),turns in sorted(groups.items()):
            turns.sort(key=lambda t:(t['time'],t['id']))
            sessions = sorted({t['session'] for t in turns})
            rows.append(dict(month=month,project=project or None,prompts=len(turns),
                             days=len({t['time'][:10] for t in turns}),
                             sessions=len(sessions),session_ids=sessions,
                             first=turns[0]['id'],last=turns[-1]['id']))
        return rows

    def project_list(self):
        out = []
        for p,items in self.projects.items():
            users = [t for e in items for t in e['users']]
            out.append(dict(project=p,episodes=len(items),sessions=len({t['session'] for t in users}),
                            first=users[0]['time'][:10],last=max(t['time'] for t in users)[:10],
                            prompts=len(users),early=items[0]['id'],late=items[-1]['id']))
        return sorted(out,key=lambda item:-item['sessions'])

    def summary(self,e):
        users = e['users']
        last = next((t for t in reversed(users) if t['lane'] in ('quiet','revision','reversal')),None)
        cue = last['lane'] if last else 'unknown'
        if not last and any(t['lane']=='quiet' for t in e['rows'] if t['role']=='assistant'):
            cue = 'assistant_report'
        return dict(id=e['id'],project=e['project'],first=users[0]['time'],last=e['rows'][-1]['time'],
                    cue=cue,turns=len(e['rows']),request=excerpt(users[0],155,0),
                    reaction=excerpt(last or users[-1],180) if len(users)>1 else None)

    def ranked(self,limit=24):
        queues = defaultdict(list)
        for e in self.tasks.values():
            users = e['users']
            first = users[0]
            lanes = {t['lane'] for t in users} - {'project'}
            if e['project']:
                lanes.add('project')
            lanes.add('coverage')
            links = self.related(e)
            if links:
                lanes.add('linked')
            score = (sum(1/self.templates[t['template']] for t in users[:5]) +
                     sum(1/len(self.postings[e['project'],w]) for w in e['terms'])**0.5 +
                     min(3,len(users))*.3)
            for lane in lanes:
                queues[lane].append((0 if lane=='coverage' else -score,e['id']))
        pools = {}
        for lane,items in queues.items():
            groups = defaultdict(deque)
            for score,k in sorted(items):
                e = self.tasks[k]
                t = e['users'][0]
                group = (t['source'],t['time'][:7]) if lane=='coverage' else e['project']
                groups[group].append(k)
            pools[lane] = deque(groups.values())
        used,templates = set(),set()
        while len(used)<limit:
            before = len(used)
            for lane in LANES:
                pool = pools.get(lane)
                while pool:
                    group = pool.popleft()
                    k = group.popleft()
                    if group:
                        pool.append(group)
                    e = self.tasks[k]
                    template = tuple(t['template'] for t in e['users'][:3])
                    if k in used or template in templates:
                        continue
                    templates.add(template)
                    used.add(k)
                    yield lane,e
                    if len(used)>=limit:
                        return
                    break
            if len(used)==before:
                break

    def edges(self,session):
        """First and last three visible records, once each, in session order."""
        rows = self.sessions[session]
        return rows[:3] + rows[max(3,len(rows)-3):]

    def portrait(self):
        leads = []
        edges = {}
        for lane,e in self.ranked():
            row = self.summary(e)
            anchor = next((t for t in e['users'] if t['lane']==lane),e['users'][-1])
            links = self.related(e)
            if links:
                latest = max(links,key=lambda x:x['rows'][-1]['time'])
                links = [latest] + [x for x in links if x is not latest]
            row.update(lane=lane,possible_links=[x['id'] for x in links[:3]])
            for item in [e,*links[:1]]:
                session = item['rows'][0]['session']
                if session not in edges:
                    edges[session] = [excerpt(t,480) for t in self.edges(session)]
            if lane in ('voice','change','revision','quiet','reversal'):
                row['anchor'] = excerpt(anchor,180)
            leads.append(row)
        return dict(scope='Private leads only. Cues, directory groups and links require verification. Phrases use the first 302 words per turn per speaker.',
                    visible_turns=len(self.turns),episodes=len(self.tasks),projects=self.project_list()[:20],
                    candidates=leads,session_edges=edges,phrases=self.phrase_leads('user'),assistant_phrases=self.phrase_leads('assistant'))

    def phrase_leads(self,role):
        # Keep the first occurrence per episode. Never pass normalized strings off as quotes.
        grams = {}
        for task in self.tasks.values():
            for turn in task['rows']:
                if turn['role']!=role:
                    continue
                words = list(islice(WORD.finditer(turn['text']),302))
                for a,b,c in zip(words,words[1:],words[2:]):
                    gram = ' '.join(x.group().casefold() for x in (a,b,c))
                    if not 8<=len(gram)<=64 or any(ch.isdigit() for ch in gram):
                        continue
                    if c.end()-a.start()>90 or '\n' in turn['text'][a.start():c.end()]:
                        continue
                    ref = (turn['time'],turn['id'],a.start(),c.end())
                    if gram not in grams:
                        grams[gram] = [task['id'],1,ref,ref]
                    elif grams[gram][0]!=task['id']:
                        row = grams[gram]
                        row[0] = task['id']
                        row[1] += 1
                        row[2] = min(row[2],ref)
                        row[3] = max(row[3],ref)
        phrases = []
        seen = set()
        for gram,(_,count,first,last) in sorted(((g,v) for g,v in grams.items() if v[1]>1),key=lambda x:-x[1][1]):
            if (first[1],last[1]) in seen:
                continue
            seen.add((first[1],last[1]))
            phrases.append(dict(normalized=gram,episodes=count,first=first[1],last=last[1],
                                first_span=first[2:],last_span=last[2:]))
            if len(phrases)==12:
                break
        return phrases


    @staticmethod
    def segment(turn, body, part):
        start = part * SEGMENT
        end = min(start + SEGMENT, len(body))
        row = {k: turn.get(k) for k in ('id', 'session', 'time', 'episode', 'role', 'project')}
        # Export source is user-controlled metadata. Never echo arbitrary identifiers.
        row['source'] = turn['source'] if turn['source'] in ('codex', 'claude', 'antigravity', 'export') else 'export'
        row.update(text=body[start:end], start=start, end=end, length=len(body))
        return row, len(json.dumps(row, ensure_ascii=True)) + 2

    def breadth_pack(self, sessions):
        # Read all screened turns once. Keep the bounded possible-complete output
        # and a bounded number of fallback descriptors per source/month.
        complete, buckets = [], defaultdict(list)
        used = total = turns = session_count = screened_out = 0
        fits = True
        for session in sessions:
            included = False
            session_picks = {}
            for turn in self.sessions[session]:
                if turn['role'] != 'user':
                    continue
                body = screen_breadth(turn['text'])
                if not body:
                    screened_out += 1
                    continue
                included = True
                turns += 1
                n = (len(body) + SEGMENT - 1) // SEGMENT
                key = (turn['source'] if turn['source'] in ('codex', 'claude', 'antigravity') else 'export',
                       turn['time'][:7])
                queue = buckets[key]
                if len(queue) < 50:
                    if key not in session_picks:
                        session_picks[key] = [(total, turn, body[:SEGMENT], 0, len(body)), None]
                    else:
                        lane, pos = signal(body)
                        priority = (lane not in ('quiet', 'reversal', 'revision', 'change'), turn['id'])
                        prior = session_picks[key][1]
                        if prior is None or priority < prior[0]:
                            start = pos // SEGMENT * SEGMENT
                            session_picks[key][1] = (priority, (total + start // SEGMENT, turn,
                                                       body[start:start+SEGMENT], start, len(body)))
                if fits:
                    for part in range(n):
                        row, size = self.segment(turn, body, part)
                        if used + size > PACK_BYTES:
                            complete.clear()
                            fits = False
                            break
                        used += size
                        complete.append(row)
                total += n
            for key, (first, later) in session_picks.items():
                queue = buckets[key]
                order = (later[1], first) if later and len(queue) % 4 == 2 else (first, later[1] if later else None)
                queue.extend(x for x in order if x is not None)
            session_count += int(included)
        items = complete
        if not fits:
            # Rotate source/month buckets. Mix openings with non-opening turns
            # (favor explicit change cues, then stable ID), retaining audit offsets.
            selected = []
            used = 0
            for part in range(max(map(len, buckets.values()), default=0)):
                for key in sorted(buckets):
                    if part >= len(buckets[key]):
                        continue
                    offset, turn, piece, start, length = buckets[key][part]
                    row, _ = self.segment(turn, piece, 0)
                    row.update(start=start, end=start + len(piece), length=length, segment_offset=offset)
                    size = len(json.dumps(row, ensure_ascii=True)) + 2
                    if used + size <= PAGE_BYTES:
                        selected.append((offset, row))
                        used += size
            items = [row for _, row in sorted(selected, key=lambda x: x[0])]
        return dict(total=total, total_turns=turns, total_sessions=session_count,
                    screened_out_turns=screened_out, segment_chars=SEGMENT,
                    selection='complete' if fits else 'source_month_session_mix',
                    complete=fits, item_byte_budget=PACK_BYTES if fits else PAGE_BYTES,
                    returned_segments=len(items), returned_turns=len({r['id'] for r in items}),
                    returned_complete_turns=(turns if fits else sum(r['start'] == 0 and r['end'] == r['length'] for r in items)),
                    returned_sessions=len({r['session'] for r in items}), items=items)

    def breadth(self, a, user_only):
        """Stable exhaustive page over screened segments, with no files written."""
        if getattr(a, 'pack', False) and (not user_only or a.offset or a.limit != 12):
            raise ValueError('--pack is for user-pass without page options')
        if a.project or a.query or a.start is not None or (user_only and a.ref):
            raise ValueError('Use --offset/--limit for breadth, plus --ref for session')
        if user_only:
            sessions = sorted(self.sessions, key=lambda k: (self.sessions[k][0]['time'], k))
            if getattr(a, 'pack', False):
                return self.breadth_pack(sessions)
        else:
            t = self.turns.get(a.ref)
            e = self.tasks.get(a.ref)
            session = t['session'] if t else e['rows'][0]['session'] if e else a.ref
            if session not in self.sessions:
                raise ValueError('Session needs a known session, turn or episode ID')
            sessions = [session]
        items, total, turns, session_count, used, screened_out = [], 0, 0, 0, 0, 0
        full = False
        for session in sessions:
            included = False
            for turn in self.sessions[session]:
                if turn['role'] not in ('user', 'assistant') or (user_only and turn['role'] != 'user'):
                    continue
                body = screen_breadth(turn['text'])
                if not body:
                    screened_out += 1
                    continue
                included = True
                turns += 1
                n = (len(body) + SEGMENT - 1) // SEGMENT
                if not full and total + n > a.offset:
                    for part in range(max(0, a.offset - total), n):
                        row, size = self.segment(turn, body, part)
                        if len(items) >= a.limit or used + size > PAGE_BYTES:
                            full = True
                            break
                        used += size
                        items.append(row)
                total += n
            session_count += int(included)
        next_offset = a.offset + len(items)
        return dict(total=total, offset=a.offset, next_offset=next_offset if next_offset < total else None,
                    total_turns=turns, total_sessions=session_count, screened_out_turns=screened_out,
                    segment_chars=SEGMENT, item_byte_budget=PAGE_BYTES, items=items)

    def inspect(self,a):
        if not 1<=a.limit<=50 or a.offset<0:
            raise ValueError('Use limit 1..50 and nonnegative offset')
        action = a.explore
        if getattr(a, 'pack', False) and action != 'user-pass':
            raise ValueError('--pack requires user-pass')
        if action in ('user-pass','session'):
            return self.breadth(a, action=='user-pass')
        if action=='projects':
            rows = self.project_list()
        elif action in ('tasks','timeline'):
            rows = sorted((e for e in self.tasks.values() if not a.project or e['project']==a.project),
                          key=lambda e:e['rows'][0]['time'])
            if action=='tasks':
                rows.sort(key=lambda e:-len(e['users']))
        elif action=='search':
            if not a.query:
                raise ValueError('Search needs --query')
            rx = re.compile(re.escape(a.query),re.I)
            rows = [(t,m.start()) for t in self.turns.values() if (not a.project or t['project']==a.project)
                    and (m:=rx.search(t['text']))]
            rows.sort(key=lambda pair:pair[0]['time'])
        elif action=='edges':
            refs = []
            for raw in (getattr(a, 'refs', None) or ()):
                refs.extend(x.strip() for x in raw.split(',') if x.strip())
            if a.ref:
                refs.insert(0, a.ref)
            if not refs:
                raise ValueError('Edges needs --ref or --refs')
            def _resolve_session(ref):
                if ref in self.sessions:
                    return ref
                t = self.turns.get(ref)
                if ref in self.tasks:
                    t = self.tasks[ref]['rows'][0]
                return t['session'] if t else None
            if len(refs) == 1 and not getattr(a, 'refs', None):
                sid = _resolve_session(refs[0])
                if not sid:
                    raise ValueError('Unknown episode or turn ID')
                rows = self.edges(sid)
            else:
                groups, seen_sids = [], set()
                for ref in refs:
                    sid = _resolve_session(ref)
                    if not sid:
                        raise ValueError(f'Unknown episode, session or turn ID: {ref}')
                    if sid in seen_sids:
                        continue
                    seen_sids.add(sid)
                    edge_rows = self.edges(sid)
                    groups.append(dict(
                        ref=ref, session=sid, total_turns=len(self.sessions[sid]),
                        items=[excerpt(t, 1200) for t in edge_rows],
                    ))
                page = groups[a.offset:a.offset+a.limit]
                return dict(total=len(groups), sessions=page)
        elif action=='around':
            t = self.turns.get(a.ref)
            if not t:
                raise ValueError('Unknown turn ID')
            if a.start is not None and not 0<=a.start<len(t['text']):
                raise ValueError('Invalid character offset')
            i = t['index']
            left = max(0,i-a.limit//2)
            rows = self.sessions[t['session']][left:left+a.limit]
        else:
            e = self.tasks.get(a.ref) or self.by_turn.get(a.ref)
            if not e:
                raise ValueError('Unknown episode or turn ID')
            rows = self.related(e) if action=='related' else e['rows']
        page = rows[a.offset:a.offset+a.limit]
        if action in ('tasks','timeline','related'):
            page = [self.summary(e) for e in page]
        elif action=='search':
            page = [excerpt(t,360,pos) for t,pos in page]
        elif action in ('episode','around','edges'):
            page = [excerpt(t,1200,start=a.start if t['id']==a.ref else None) for t in page]
        return dict(total=len(rows),items=page)
