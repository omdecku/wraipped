#!/usr/bin/env python3
"""Read-only local history collector with lightweight dominant-language detection."""
import argparse, collections, datetime as dt, gzip, hashlib, json, os, re
from pathlib import Path
from profile_discovery import inventory, subagent_inventory, absolute
from share_metrics import Metrics, REWORK
from stats_snapshot import FIELD, checksum, phrase_candidate, phrase_digest
from activity_metrics import SignalMetrics, resolve_timezone
from coding_metrics import CodingMetrics, antigravity_files, ag_session, ag_user, ag_cwd, file_stem
from codex_store import CodexHistory, records, message as projected_message
from source_inventory import supplementary, coverage_diagnostics
from claude_export import parse_claude_export
from session_origin import foreground_claude, codex_origin
UTC = dt.timezone.utc

RU_STOPS = {"и","в","на","что","это","как","не","по","с","я","ты","мы","но","да","к","у","из","за","еще","ещё","там","надо","может","если","вот","так","мне","тебе"}
EN_STOPS = {"the","and","to","of","a","in","for","is","on","it","this","that","with","you","i","we","but","not","be","my","your","can","should","just"}


def timestamp(v):
    try:
        x = dt.datetime.fromtimestamp(v, UTC) if isinstance(v, (int, float)) else dt.datetime.fromisoformat(v.replace('Z', '+00:00'))
        return x.replace(tzinfo=UTC) if x.tzinfo is None else x.astimezone(UTC)
    except (ValueError, TypeError, AttributeError, OverflowError, OSError):
        return None


def text(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return '\n'.join(x.get('text', '') for x in v if isinstance(x, dict) and x.get('type') in ('text', 'input_text', 'output_text') and isinstance(x.get('text'), str))
    return ''


def clean(s):
    if re.match(r'\s*(?:<(?:environment_context|system-reminder|user_instructions|permissions instructions)\b|# AGENTS\.md\b)', s, re.I):
        return ''
    if re.search(r'-----BEGIN [A-Z ]*PRIVATE KEY-----', s):
        return '[REDACTED PRIVATE KEY]'
    s = re.sub(r'(?i)\b(?:sk-[\w-]{12,}|gh[pousr]_[\w]{15,}|github_pat_[A-Za-z0-9_]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|AIza[\w-]{20,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|Bearer\s+[\w.\-]{12,})', '[REDACTED]', s)
    s = re.sub(r'(?im)\b(api[_-]?key|password|secret|token)\s*[:=]\s*[\"\']?[^\s\"\']{6,}', r'\1=[REDACTED]', s)
    s = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[EMAIL]', s)
    return s.strip()


def detect_language(s):
    tokens = re.findall(r"[A-Za-zА-Яа-яЁё']+", s.lower())
    if not tokens:
        return 'other'
    ru_letters = len(re.findall(r'[А-Яа-яЁё]', s))
    en_letters = len(re.findall(r'[A-Za-z]', s))
    ru_score = ru_letters * 1.2 + sum(t in RU_STOPS for t in tokens) * 2.5
    en_score = en_letters * 1.2 + sum(t in EN_STOPS for t in tokens) * 2.5
    if ru_score < 4 and en_score < 4:
        return 'other'
    if ru_score > en_score * 1.25:
        return 'ru'
    if en_score > ru_score * 1.25:
        return 'en'
    return 'mixed'


def codex_mirrors(path):
    """Match event/response/projected mirrors one-to-one; repeated same-stream messages survive."""
    pending = collections.defaultdict(collections.deque)
    skip = set()
    session = file_stem(path)
    opener = (lambda p: gzip.open(p, 'rt', encoding='utf8', errors='replace')) if path.name.endswith('.jsonl.gz') else (
        lambda p: p.open(encoding='utf8', errors='replace'))
    try:
        with opener(path) as f:
            for i, line in enumerate(f, 1):
                if '"event_msg"' not in line and '"response_item"' not in line and '"session_meta"' not in line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(row, dict) or not isinstance(row.get('payload'), dict):
                    continue
                p = row['payload']
                kind = row.get('type')
                if kind == 'session_meta':
                    session = str(p.get('id') or session)
                    pending.clear()
                    continue
                stream = 'event' if kind == 'event_msg' else 'response'
                if kind == 'event_msg' and p.get('type') == 'item_completed':
                    msg = projected_message(p.get('item') or {})
                    if msg is None:
                        continue
                    role, body = msg['role'], text(msg['content'])
                    stream = 'projection'
                elif kind == 'event_msg':
                    role = {'user_message':'user','agent_message':'assistant'}.get(str(p.get('type')))
                    body = text(p.get('message'))
                elif kind == 'response_item' and p.get('type') == 'message':
                    role = p.get('role')
                    if role == 'assistant' and p.get('phase') != 'final_answer':
                        continue
                    body = text(p.get('content'))
                else:
                    continue
                stamp = timestamp(row.get('timestamp'))
                if not stamp or role not in ('user','assistant') or not body.strip():
                    continue
                key = (session,role,hashlib.sha256(body.strip().encode()).digest())
                candidates = pending[key]
                while candidates and i - candidates[0][0] > 24:
                    candidates.popleft()
                match = next((x for x in reversed(candidates) if stream not in x[2] and
                              abs((stamp-x[1]).total_seconds()) <= 5), None)
                if match:
                    ranks = {'event': 0, 'response': 1, 'projection': 2}
                    if ranks[stream] < ranks[match[3]]:
                        skip.add(match[0])
                        match[0], match[3] = i, stream
                    else:
                        skip.add(i)
                    match[2].add(stream)
                else:
                    candidates.append([i,stamp,{stream},stream])
    except (gzip.BadGzipFile, EOFError, OSError):
        pass
    return skip


def parse(path, source, stats, metadata=False, store=None, seen_uuids=None, origins=None):
    cwd = None
    session = ag_session(path) if source == "antigravity" else file_stem(path)
    mirrors = codex_mirrors(path) if source == 'codex' and store is None else set()
    subagent = False
    automated = False
    rows = records(path, source, stats, store)
    if source == 'claude':
        rows = foreground_claude(rows, stats, session)
    for line_no, r in rows:
        if not isinstance(r, dict):
            continue
        if source == 'claude':
            if r.get('type') not in ('user', 'assistant') or r.get('isSidechain') or r.get('isMeta') or r.get('isCompactSummary'):
                continue
            ruuid = r.get('uuid')
            if seen_uuids is not None and isinstance(ruuid, str) and ruuid:
                if ruuid in seen_uuids:
                    stats['duplicate'] += 1
                    continue
                seen_uuids.add(ruuid)
            m = r.get('message') or {}
            if not isinstance(m,dict):
                stats['invalid_message'] += 1
                continue
            cwd = r.get('cwd')
            role = r['type']
            s = text(m.get('content'))
            if role == 'user' and s.lstrip().startswith(('<task-notification', '<local-command-', '<command-name', '<command-message', '<scheduled-task', '<pasted_content', '[Request interrupted', 'This session is being continued', 'Base directory for this skill')):
                stats['claude_filtered'] += 1
                continue
            sid = r.get('sessionId') or session
            when = r.get('timestamp')
            rid = r.get('uuid')
        elif source == 'codex':
            p = r.get('payload') or {}
            if not isinstance(p,dict) or line_no in mirrors:
                continue
            if r.get('type') == 'turn_context':
                cwd = p.get('cwd') or cwd
            if r.get('type') == 'session_meta':
                cwd = p.get('cwd')
                session = p.get('id') or session
                origin = codex_origin(p) or codex_origin((origins or {}).get(session,{}))
                subagent = origin in ('subagent','exec')
                automated = origin == 'automation'
            if automated:
                stats['codex_automated_records'] += 1
                continue
            if subagent: continue
            projected = p.get('item') if r.get('type') == 'event_msg' and p.get('type') == 'item_completed' else None
            if isinstance(projected, dict):
                msg = projected_message(projected)
                if msg is None:
                    continue
                role = msg['role']; s = text(msg['content'])
            elif r.get('type') == 'event_msg' and p.get('type') in ('user_message', 'agent_message'):
                role = 'user' if p['type'] == 'user_message' else 'assistant'
                s = text(p.get('message'))
            elif r.get('type') == 'response_item' and p.get('type') == 'message':
                role = p.get('role')
                if role == 'user':
                    s = text(p.get('content'))
                elif role == 'assistant' and p.get('phase') == 'final_answer':
                    s = text(p.get('content'))
                else:
                    continue
            else:
                continue
            if role == 'user' and s.lstrip().startswith(('<environment_context','<turn_aborted','<hook_prompt','<send_user_message_question_reply','<user_instructions','# AGENTS.md','Automation:','[Automated')):
                stats['codex_filtered'] += 1
                continue
            sid = session
            when = r.get('timestamp')
            rid = None
        elif source == 'antigravity':
            cwd = ag_cwd(r) or cwd
            if r.get('type') == 'USER_INPUT' and r.get('source') == 'USER_EXPLICIT':
                role='user'; s=ag_user(r.get('content'))
            elif r.get('type') == 'PLANNER_RESPONSE' and r.get('source') == 'MODEL':
                role='assistant'; s=text(r.get('content'))
            else: continue
            sid=session; when=r.get('created_at'); rid=r.get('step_index')
        else:
            cwd = r.get('cwd') or r.get('project')
            role = r.get('role')
            s = text(r.get('text'))
            sid = r.get('session')
            when = r.get('timestamp')
            rid = r.get('id')
            if role not in ('user', 'assistant') or not sid:
                stats['unsupported_rows'] += 1
                continue
        if not s.strip():
            continue
        stamp = timestamp(when)
        if stamp is None:
            stats['missing_timestamp'] += 1
            continue
        s = clean(s)
        if not s:
            stats['excluded_context'] += 1
            continue
        src = str(r.get('source') or 'export') if source == 'export' else source
        row = (src, str(sid), stamp, role, s, str(rid or line_no))
        yield row + (cwd,) if metadata else row


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--year', type=int, default=2026)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--export', type=Path, action='append', default=[])
    p.add_argument('--claude-export', type=Path, action='append', default=[], help='Opt-in claude.ai web export (.zip or conversations.json)')
    p.add_argument('--claude-home', type=Path, action='append', default=[])
    p.add_argument('--codex-home', type=Path, action='append', default=[])
    p.add_argument('--antigravity-home', type=Path, action='append', default=[])
    p.add_argument('--exclude-home', type=Path, action='append', default=[], help='Exclude a profile root and nested profiles (repeatable)')
    p.add_argument('--no-defaults', action='store_true')
    p.add_argument('--evidence', action='store_true', help='Opt in to a local, redacted but potentially sensitive sample')
    p.add_argument('--reviewed-claude-cost-report', type=Path, help='Explicitly authorized offline organization report; see CODING_SESSIONS.md')
    p.add_argument('--cost-report-sha256', help='Independently reviewed SHA-256 of that file')
    p.add_argument('--timezone', help='Opt in to SIGNAL local rhythm and native collector RPG views; use UTC, +05:00, or an available region/name IANA zone')
    from context_engine import Archive, options
    options(p)
    a = p.parse_args()
    if (a.reviewed_claude_cost_report or a.cost_report_sha256) and (
            not a.timezone or not a.reviewed_claude_cost_report or not a.cost_report_sha256 or a.explore):
        p.error('Review and pin the same local report; requires a full --timezone run')
    if a.explore and not a.evidence:
        p.error('--explore requires --evidence')
    signal = None
    if a.timezone is not None:
        try:
            signal = SignalMetrics(a.year, resolve_timezone(a.timezone))
        except ValueError as exc:
            p.error(str(exc))
    archive = Archive() if a.evidence else None

    issues = collections.Counter()
    files, coverage, searched = inventory(a, issues)
    # Read each typed store once; its origin metadata gates JSONL mirrors too.
    stores = {path:CodexHistory(path,issues).load() for source,path in files
              if source == 'codex' and path.suffix == '.sqlite'}
    origins_by_root = {path.parent:store.origins for path,store in stores.items() if store.audit['status']=='ok'}

    seen, days, sessions = set(), set(), set()
    monthly, sources, roles, phrases = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    language_counter = collections.Counter()
    short_turns = collections.Counter()
    metrics = Metrics()
    coding = CodingMetrics(a.year, signal=signal is not None and not a.explore)
    samples = collections.defaultdict(list)
    correction_samples = collections.defaultdict(list)
    last_visible = {}
    conversations = collections.defaultdict(list)
    source_ranges = {}
    message_mirrors = collections.defaultdict(list)
    storage_seen = set()
    store_audit = []
    claude_seen_uuids = set()
    first = last = None
    parsed_files = 0

    for (source, path), profile in sorted(files.items(), key=lambda i: (i[0][1].suffix == '.sqlite', str(i[0]))):
        try:
            store = stores.get(path)
            origins = origins_by_root.get(Path(profile['root'])) if source == 'codex' else None
            if store is not None:
                store_audit.append(dict(source=source, **store.audit))
                if store.audit['status'] != 'ok':
                    continue
            if not a.explore:
                coding.scan(path,source,timestamp,store=store,origins=origins)
            for src, sid, stamp, role, s, rid, cwd in parse(path, source, issues, metadata=True, store=store, seen_uuids=claude_seen_uuids,origins=origins):
                if stamp.year != a.year:
                    continue
                key = hashlib.sha256(f'{src}|{sid}|{stamp.isoformat()}|{role}|{s}'.encode()).hexdigest()
                if src == 'codex':
                    storage_key = (key,store is not None)
                    if storage_key in storage_seen:
                        issues['duplicate'] += 1
                        continue
                    storage_seen.add(storage_key)
                    fingerprint = (sid, role, hashlib.sha256(s.encode()).digest())
                    candidates = message_mirrors[fingerprint]
                    # SQLite timestamps can differ by milliseconds from rollout records.
                    # Consume matches across stores only; never collapse two genuine repeats.
                    match = next((v for v in candidates if v[1] != (store is not None) and
                                  abs((v[0]-stamp).total_seconds()) <= 5), None)
                    if match is not None:
                        candidates.remove(match)
                        seen.add(key)
                        issues['codex_storage_mirror'] += 1
                        continue
                if key in seen:
                    issues['duplicate'] += 1
                    continue
                seen.add(key)
                if src == 'codex':
                    candidates.append((stamp,store is not None))
                if archive is not None:
                    archive.add(src, sid, stamp.isoformat(), role, s, cwd, key)
                if a.explore:
                    continue
                roles[role] += 1
                if a.evidence:
                    conversations[src,sid].append((stamp, role, s[:480]))
                scope=source_ranges.setdefault(src, {'first':stamp.isoformat(),'last':stamp.isoformat(),'user':0,'assistant':0})
                scope['first']=min(scope['first'],stamp.isoformat());scope['last']=max(scope['last'],stamp.isoformat());scope[role]+=1
                if role != 'user':
                    if a.evidence: last_visible[(src,sid)]=s[:480]
                    continue
                if a.evidence and REWORK.search(s) and (src,sid) in last_visible:
                    b=correction_samples[src];b.append((key,{'source':src,'session':hashlib.sha256(sid.encode()).hexdigest()[:12],'turn':rid,'date':stamp.date().isoformat(),'preceding_visible_assistant_excerpt':last_visible[(src,sid)],'user_excerpt':s[:480],'note':'Explicit revision cue, not verified mistake.'}));b.sort(key=lambda t:t[0]);del b[6:]
                if a.evidence: last_visible.pop((src,sid),None)
                candidate=phrase_candidate(s)
                if candidate:
                    short_turns[candidate]+=1
                metrics.add(src, sid, stamp, s)
                if signal is not None:
                    signal.add(src, stamp, sid, native=source != "export")
                first = min(first, stamp) if first else stamp
                last = max(last, stamp) if last else stamp
                days.add(stamp.date().isoformat())
                sessions.add((src, sid))
                month = stamp.strftime('%Y-%m')
                monthly[month] += 1
                sources[src] += 1
                lang = detect_language(s)
                language_counter[lang] += 1
                norm = re.sub(r'\s+', ' ', s.lower()).strip(' .!?')
                if 2 <= len(norm.split()) <= 12 and len(norm) <= 110:
                    phrases[norm] += 1
                if a.evidence:
                    bucket = samples[(src, month)]
                    bucket.append((key, {'source': src, 'session': hashlib.sha256(sid.encode()).hexdigest()[:12], 'turn': rid, 'date': stamp.date().isoformat(), 'language': lang, 'text': s[:480]}))
                    bucket.sort(key=lambda t: t[0])
                    del bucket[5:]
            parsed_files += 1
            profile["files_parsed"] += 1
        except OSError:
            issues['unreadable_file'] += 1

    if not a.explore:
        for sub_src, sub_path in subagent_inventory(coverage, issues):
            coding.scan(sub_path, sub_src, timestamp, subagent_only=True)

    for exp_path in dict.fromkeys(map(absolute, a.claude_export)):
        row = dict(source='claude-web export', root=str(exp_path), files_found=int(exp_path.is_file()), files_parsed=0)
        coverage.append(row)
        if not row['files_found']:
            continue
        try:
            for src, sid, stamp, role, s, rid, cwd in parse_claude_export(exp_path, timestamp, clean, issues):
                if stamp.year != a.year:
                    continue
                key = hashlib.sha256(f'{src}|{sid}|{stamp.isoformat()}|{role}|{s}'.encode()).hexdigest()
                if key in seen:
                    issues['duplicate'] += 1
                    continue
                seen.add(key)
                if archive is not None:
                    archive.add(src, sid, stamp.isoformat(), role, s, cwd, key)
                if a.explore:
                    continue
                roles[role] += 1
                if a.evidence:
                    conversations[src, sid].append((stamp, role, s[:480]))
                scope = source_ranges.setdefault(src, {'first': stamp.isoformat(), 'last': stamp.isoformat(), 'user': 0, 'assistant': 0})
                scope['first'] = min(scope['first'], stamp.isoformat()); scope['last'] = max(scope['last'], stamp.isoformat()); scope[role] += 1
                if role != 'user':
                    if a.evidence: last_visible[(src, sid)] = s[:480]
                    continue
                if a.evidence and REWORK.search(s) and (src, sid) in last_visible:
                    b = correction_samples[src]; b.append((key, {'source': src, 'session': hashlib.sha256(sid.encode()).hexdigest()[:12], 'turn': rid, 'date': stamp.date().isoformat(), 'preceding_visible_assistant_excerpt': last_visible[(src, sid)], 'user_excerpt': s[:480], 'note': 'Explicit revision cue, not verified mistake.'})); b.sort(key=lambda t: t[0]); del b[6:]
                if a.evidence: last_visible.pop((src, sid), None)
                candidate = phrase_candidate(s)
                if candidate:
                    short_turns[candidate] += 1
                metrics.add(src, sid, stamp, s)
                if signal is not None:
                    signal.add(src, stamp, sid, native=False)
                first = min(first, stamp) if first else stamp
                last = max(last, stamp) if last else stamp
                days.add(stamp.date().isoformat())
                sessions.add((src, sid))
                month = stamp.strftime('%Y-%m')
                monthly[month] += 1
                sources[src] += 1
                lang = detect_language(s)
                language_counter[lang] += 1
                norm = re.sub(r'\s+', ' ', s.lower()).strip(' .!?')
                if 2 <= len(norm.split()) <= 12 and len(norm) <= 110:
                    phrases[norm] += 1
                if a.evidence:
                    bucket = samples[(src, month)]
                    bucket.append((key, {'source': src, 'session': hashlib.sha256(sid.encode()).hexdigest()[:12], 'turn': rid, 'date': stamp.date().isoformat(), 'language': lang, 'text': s[:480]}))
                    bucket.sort(key=lambda t: t[0])
                    del bucket[5:]
            parsed_files += 1
            row['files_parsed'] += 1
        except OSError:
            issues['unreadable_file'] += 1

    if archive is not None:
        archive.build()
    if a.explore:
        try:
            result = archive.inspect(a)
        except ValueError as exc:
            p.error(str(exc))
        print(json.dumps(dict(result=result, issues=dict(issues)), ensure_ascii=True))
        return

    dominant_language = 'unknown'
    lang_mix = dict(language_counter)
    total_langed = sum(language_counter.values())
    if total_langed:
        top_lang, top_count = language_counter.most_common(1)[0]
        dominant_language = 'mixed' if top_lang == 'mixed' else top_lang
        if top_count / max(1, total_langed) < 0.55 and len(language_counter) > 1:
            dominant_language = 'mixed'

    notes = [
        'Counts describe parsed records, not all activity.',
        'UTC dates.',
        'Codex matches identical event and response messages once within 5 seconds and 24 lines. Delayed or edited mirrors may duplicate.',
        'Antigravity native explicit transcript records or normalized export; SQLite-only sessions not parsed.',
        'Partial native token metrics in coding_metrics; not billing or quota.',
        'Codex projected SQLite history and item_completed records are joined with JSONL; matching storage mirrors count once.',
        'Supplementary indexes, prompt histories, caches and lifetime counters have separate denominators and never backfill canonical prompt totals.',
        'Claude SDK/automation origin turns and their replies are excluded from personal dialogue and foreground telemetry; human-origin Desktop SDK turns remain eligible. Automated coverage is separate in coding_metrics.automated_by_source.',
        'Codex thread_source=automation is excluded independently of vscode/cli transport; paired SQLite origin metadata also gates JSONL mirrors. Explicit exec and child threads remain outside personal sessions.',
        'Redaction is best effort.',
        'dominant_language is heuristic and intended primarily for Russian/English/mixed routing.'
    ]

    telemetry=coding.result()
    share_metrics = metrics.result()
    share_metrics.update(telemetry.pop("share_metrics"))
    if phrases and max(phrases.values()) > 1:
        share_metrics['most_repeated_short_prompt_count'] = max(phrases.values())
    out = {
        'year': a.year,
        'time_basis': 'UTC',
        'coverage': coverage,
        'profile_search_dirs': searched,
        'files_parsed': parsed_files,
        'issues': dict(issues),
        'date_range': [first.isoformat(), last.isoformat()] if first else None,
        'user_turns': roles['user'],
        'assistant_records': roles['assistant'],
        'sessions_with_user_turns': len(sessions),
        'active_days': len(days),
        'monthly_user_turns': dict(sorted(monthly.items())),
        'sources_user_turns': dict(sources),
        'dominant_language': dominant_language,
        'language_mix': lang_mix,
        'share_metrics': share_metrics,
        'coding_metrics': telemetry,
        'observed_source_ranges':source_ranges,
        'notes': notes,
    }
    if store_audit:
        out['native_store_coverage'] = store_audit
    supp_sessions = {}
    supp_sessions = {}
    t3_home = None
    if not a.no_defaults:
        t3_candidate = absolute(Path(os.environ['T3_HOME'])) if os.environ.get('T3_HOME') else absolute(Path.home() / '.t3')
        excluded_roots = {absolute(p) for p in a.exclude_home}
        if not any(t3_candidate == ex or ex in t3_candidate.parents for ex in excluded_roots):
            t3_home = t3_candidate
    out['supplementary_coverage'] = supplementary(coverage,a.year,issues,session_sink=supp_sessions,t3_home=t3_home)
    parsed_session_ids = set(sessions) | {(s, sid) for (s, sid, _, _) in coding.events} | {(s, sid) for (s, sid, _) in coding.usage} | coding.automated_sessions
    diagnostics = coverage_diagnostics(source_ranges, out['supplementary_coverage'], days,
                                       parsed_sessions=parsed_session_ids,
                                       supplementary_sessions=supp_sessions)
    if diagnostics:
        out['coverage_diagnostics'] = diagnostics
    # Supplementary failures are discovered after the canonical transcript pass.
    out['issues'] = dict(issues)

    a.out.mkdir(parents=True, exist_ok=True)
    if signal is not None:
        out['signal'] = signal.result(coding.native, out)
        if out['signal']['version']==2:
            import extra_metrics as atlas
            extension=atlas.measure(signal,coding.native,out['signal'])
            extension['receipt']=atlas.reviewed_cost(a.reviewed_claude_cost_report,a.cost_report_sha256,out['date_range'])
            atlas.bind(out['signal'],extension,out['date_range'])
            out['atlas']=extension
        elif a.reviewed_claude_cost_report:
            p.error('Cost reports need a native observation window')
    # Keep words local to --evidence; both collection modes seal the same checksum.
    shortlist=[dict(text=k,count=n) for k,n in sorted(short_turns.items(),key=lambda x:(-x[1],x[0]))[:50] if n>1]
    if shortlist:
        out['phrase_digest_v1']=phrase_digest(shortlist)
    out[FIELD] = checksum(out)
    (a.out / 'stats.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    if a.evidence:
        (a.out/'phrase-candidates.json').write_text(json.dumps(shortlist,ensure_ascii=False,indent=2),encoding='utf-8')
        repeats = [{'text': k, 'count': v} for k, v in phrases.most_common(25) if v > 1]
        (a.out/'repeated-phrases.json').write_text(json.dumps(repeats,ensure_ascii=False,indent=2),encoding='utf-8')
        (a.out/'portrait.json').write_text(json.dumps(archive.portrait(),ensure_ascii=False,indent=2),encoding='utf-8')
        (a.out/'project-months.json').write_text(json.dumps(archive.project_months(),indent=2),encoding='utf-8')
        # Keep adjacent exchanges together. Select across months and providers,
        # including follow-ups to recurrent phrases, not only isolated prompts.
        windows = collections.defaultdict(list)
        frequent = {s for s,n in phrases.most_common(12) if n > 1}
        for (src,sid), rows in conversations.items():
            rows.sort(key=lambda row: row[0])
            users = [i for i,row in enumerate(rows) if row[1] == 'user']
            for pos,i in enumerate(users):
                stamp,_,s = rows[i]
                norm = re.sub(r'\s+', ' ', s.lower()).strip(' .!?')
                repeat = norm in frequent and pos+1 < len(users)
                bucket = windows[src,stamp.strftime('%Y-%m'),repeat]
                key = hashlib.sha256(f'{src}|{sid}|{stamp}'.encode()).hexdigest()
                left = users[max(0,pos-1)]
                right = users[pos+2] if pos+2 < len(users) else len(rows)
                indices = sorted({left, i, *users[pos+1:pos+2], *range(max(left,i-1),min(right,i+3)),right-1})
                excerpt = [{'time':rows[j][0].isoformat(),'role':rows[j][1],'text':rows[j][2]} for j in indices]
                bucket.append((key,dict(source=src,session=hashlib.sha256(sid.encode()).hexdigest()[:12],turns=excerpt)))
                bucket.sort(key=lambda pair: pair[0])
                del bucket[4:]
        scenes = [scene for group in windows.values() for _,scene in group]
        (a.out/'scenes.json').write_text(json.dumps(scenes,ensure_ascii=False,indent=2),encoding='utf-8')
        groups = [v for _, v in sorted(samples.items())]
        ordered = [g[i][1] for i in range(5) for g in groups if i < len(g)][:72]
        (a.out / 'evidence.json').write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding='utf-8')
        cases=[v for src,b in sorted(correction_samples.items()) for _,v in b][:18]
        (a.out/'revision-evidence.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Parsed {parsed_files} files; {roles["user"]} user records. Outputs: {a.out.resolve()}')
    for row in store_audit:
        if row['status'] != 'ok' or row.get('unknown_threads'):
            print('WARNING: Codex SQLite coverage is incomplete; inspect native_store_coverage and issues in stats.json.')
    if any(s['status'] in ('error','partial','unsupported') for row in out['supplementary_coverage'] for s in row['surfaces']):
        print('NOTICE: Some supplementary sources are partial or unsupported; inspect supplementary_coverage in stats.json.')
    swept = out.get('coverage_diagnostics', {}).get('claude_transcripts_swept', {})
    if swept.get('swept'):
        days_hint = swept.get('retention_days', 30)
        print(f'NOTICE: Claude transcripts start >7 days after history/cache records (possible {days_hint}-day cleanupPeriodDays sweep); inspect coverage_diagnostics in stats.json.')
    if out.get('coverage_diagnostics', {}).get('missing_sessions_by_source'):
        print('NOTICE: Some session IDs present in supplementary indexes/histories were not found in parsed transcripts; inspect coverage_diagnostics.missing_sessions_by_source in stats.json.')


if __name__ == '__main__':
    main()
