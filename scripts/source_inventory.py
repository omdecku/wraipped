"""Supplementary evidence stays separate from canonical prompt/tool totals.

History rows, desktop session indexes and caches have different denominators.
Their dates expose missing coverage; none is silently converted to a user prompt.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import re

from native_store import columns, snapshot
from profile_discovery import children, directory, entry_type
import stat


def date_key(value, year, *, milliseconds=False):
    try:
        if type(value) in (int,float):
            dt = datetime.fromtimestamp(value/(1000 if milliseconds else 1),timezone.utc)
        elif isinstance(value,str):
            dt = datetime.fromisoformat(value.replace('Z','+00:00'))
            dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        else:
            return None
        return dt.date().isoformat() if dt.year == year else None
    except (ValueError,TypeError,OverflowError,OSError):
        return None


def any_date_key(value, *, milliseconds=False):
    """Extract a valid UTC YYYY-MM-DD date regardless of target year (for first-seen metadata)."""
    try:
        if type(value) in (int,float):
            dt = datetime.fromtimestamp(value/(1000 if milliseconds else 1),timezone.utc)
        elif isinstance(value,str):
            dt = datetime.fromisoformat(value.replace('Z','+00:00'))
            dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        else:
            return None
        return dt.date().isoformat() if 2020 <= dt.year <= 2100 else None
    except (ValueError,TypeError,OverflowError,OSError):
        return None


def regular(path, issues):
    return stat.S_ISREG(entry_type(path,issues) or 0)


def read_json(path):
    with path.open(encoding='utf-8') as f:
        return json.load(f)


def history(path, source, year, session_out=None):
    counts, sessions = Counter(), set()
    invalid = 0
    with path.open(encoding='utf-8',errors='replace') as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                invalid += 1
                continue
            if not isinstance(row,dict):
                invalid += 1
                continue
            stamp = row.get('timestamp') if source == 'claude' else row.get('ts')
            day = date_key(stamp,year,milliseconds=source=='claude')
            if day:
                counts[day] += 1
                sid = row.get('sessionId') if source == 'claude' else row.get('session_id')
                if isinstance(sid,str) and sid:
                    sessions.add(sid)
    if session_out is not None:
        session_out.update(sessions)
    return dict(records=sum(counts.values()),sessions=len(sessions),dates=dict(sorted(counts.items())),
                invalid_records=invalid,scope='Prompt-history rows; separate from transcript prompt counts; UTC dates')


def desktop_index(root, year, issues, session_out=None):
    sessions = {}
    invalid = 0
    for account in children(root,issues):
        if not directory(account,issues):
            continue
        for org in children(account,issues):
            if not directory(org,issues):
                continue
            for path in children(org,issues):
                if not path.name.startswith('local_') or path.suffix != '.json' or not regular(path,issues):
                    continue
                try:
                    row = read_json(path)
                    if not isinstance(row,dict):
                        raise ValueError()
                    day = date_key(row.get('createdAt'),year,milliseconds=True)
                    sid = row.get('cliSessionId') or row.get('sessionId')
                    turns = row.get('completedTurns')
                    turns = turns if type(turns) is int and turns >= 0 else None
                    if day and isinstance(sid,str) and sid:
                        prev = sessions.get(sid)
                        # Same session can appear in more than one desktop index.
                        sessions[sid] = (min(day,prev[0]) if prev else day,
                                         max(turns or 0,prev[1] or 0) if prev else turns)
                except (OSError,ValueError):
                    invalid += 1
    if session_out is not None:
        session_out.update(sessions.keys())
    counts = Counter(day for day,_ in sessions.values())
    return dict(sessions=len(sessions),completed_turns=sum(n or 0 for _,n in sessions.values()),
                sessions_with_turn_count=sum(n is not None for _,n in sessions.values()),
                created_dates=dict(sorted(counts.items())),invalid_records=invalid,
                scope='Desktop index session starts and lifetime completed turns; not daily user messages')


def _t3_usage_cache(t3_home, year, issues):
    """Read-only summary of T3 Code's usage-scan-cache-v*.json when present; separate denominator."""
    userdata = Path(t3_home) / 'userdata'
    if not directory(userdata, issues):
        return None
    best = None
    best_ver = -1
    for p in children(userdata, issues):
        m = re.fullmatch(r'usage-scan-cache-v(\d+)\.json', p.name)
        if m and regular(p, issues):
            ver = int(m.group(1))
            if ver > best_ver:
                best_ver = ver
                best = p
    if best is None:
        return None
    try:
        data = read_json(best)
        if not isinstance(data, dict) or not isinstance(data.get('files'), dict) or not isinstance(data.get('models'), list):
            raise ValueError()
        by_src = {}
        for _, raw in data['files'].items():
            if not isinstance(raw, dict):
                continue
            src = raw.get('p')
            rows = raw.get('r')
            if src not in ('claude', 'codex') or not isinstance(rows, list) or not rows:
                continue
            bucket = by_src.setdefault(src, dict(files=0, records=0, dates=Counter()))
            matched_file = False
            for row in rows:
                if not isinstance(row, list) or len(row) < 9:
                    continue
                day = date_key(row[0], year, milliseconds=True)
                if day:
                    bucket['records'] += 1
                    bucket['dates'][day] += 1
                    matched_file = True
            if matched_file:
                bucket['files'] += 1
        sources_out = {}
        all_dates = Counter()
        for src, b in sorted(by_src.items()):
            if b['records']:
                sources_out[src] = dict(files=b['files'], records=b['records'], dates=dict(sorted(b['dates'].items())))
                all_dates.update(b['dates'])
        surface = dict(
            kind='t3_usage_cache',
            status='ok',
            cache_version=best_ver,
            sources=sources_out,
            dates=dict(sorted(all_dates.items())),
            scope='T3 Code usage cache (tokens/timestamps only; separate from canonical transcript totals)',
        )
        return dict(source='t3-cache', surfaces=[surface])
    except (OSError, ValueError):
        issues['supplementary_source_error'] += 1
        return dict(source='t3-cache', surfaces=[dict(kind='t3_usage_cache', status='error')])


def supplementary(coverage, year, issues, session_sink=None, t3_home=None):
    result = []
    def sink_for(src, kind):
        if session_sink is None:
            return None
        return session_sink.setdefault(src, {}).setdefault(kind, set())
    for profile in coverage:
        src, root = profile['source'], Path(profile['root'])
        if src not in ('claude','codex','antigravity'):
            continue
        surfaces = []
        def add(kind, path, read):
            row = dict(kind=kind,status='missing')
            present = (directory(path,issues) if kind in ('desktop_index','cowork_index') else regular(path,issues))
            if present:
                try:
                    row.update(read())
                    row['status'] = 'partial' if row.get('invalid_records') else 'ok'
                except (OSError,ValueError,sqlite3.Error):
                    row['status'] = 'error'
                    issues['supplementary_source_error'] += 1
            surfaces.append(row)
        if src in ('claude','codex'):
            add('prompt_history',root/'history.jsonl',lambda src=src, root=root:history(root/'history.jsonl',src,year,sink_for(src,'prompt_history')))
        if src == 'claude':
            candidates = [root/'.claude.json']
            if root.name == '.claude':
                candidates.append(root.parent/'.claude.json')
            existing = [p for p in candidates if regular(p, issues)]
            config = existing[0] if existing else candidates[0]
            if len(existing) > 1:
                def _startups(p):
                    try:
                        d = read_json(p)
                        n = d.get('numStartups') if isinstance(d, dict) else None
                        return n if type(n) is int and n >= 0 else -1
                    except (OSError, ValueError):
                        return -1
                config = max(existing, key=_startups)
            def application_counts():
                data = read_json(config)
                if not isinstance(data,dict):
                    raise ValueError()
                values = {name:data[key] for key,name in [('numStartups','startups'),
                          ('promptQueueUseCount','queued_prompts')]
                          if type(data.get(key)) is int and 0<=data[key]<2**53}
                for key,label in [('skillUsage','skills'),('pluginUsage','plugins')]:
                    usage=data.get(key)
                    if isinstance(usage,dict):
                        counts=[v['usageCount'] for v in usage.values() if isinstance(v,dict)
                                and type(v.get('usageCount')) is int and 0<v['usageCount']<2**53]
                        values[label]=len(counts)
                        values[label+'_runs']=sum(counts)
                first_dates = {}
                for key, label in [('firstStartTime', 'first_start_date'),
                                   ('claudeCodeFirstTokenDate', 'first_token_date')]:
                    day = any_date_key(data.get(key))
                    if day:
                        first_dates[label] = day
                out = dict(counters=values,scope='Application lifetime counters; never added to annual measured usage')
                if first_dates:
                    out.update(first_dates)
                return out
            add('application_counters',config,application_counts)
            settings_path = root / 'settings.json'
            if regular(settings_path, issues):
                try:
                    settings_data = read_json(settings_path)
                    days = settings_data.get('cleanupPeriodDays') if isinstance(settings_data, dict) else None
                    if type(days) is int and 1 <= days < 2**31:
                        surfaces.append(dict(
                            kind='retention_settings', status='ok',
                            cleanup_period_days=days,
                            scope='Configured Claude Code transcript retention (cleanupPeriodDays in settings.json)',
                        ))
                except (OSError, ValueError):
                    issues['supplementary_source_error'] += 1
            scheduled=root/'scheduled-tasks'
            if directory(scheduled,issues):
                surfaces.append(dict(kind='configured_schedules',status='ok',
                    tasks=sum(directory(p,issues) for p in children(scheduled,issues)),
                    scope='Configured task folders now; not task executions or annual creation count'))
            def cache():
                data = read_json(root/'stats-cache.json')
                if not isinstance(data,dict) or not isinstance(data.get('dailyActivity'),list):
                    raise ValueError()
                days = {}
                for row in data['dailyActivity']:
                    if isinstance(row,dict) and date_key(row.get('date'),year):
                        values = {key:row[key] for key in ('messageCount','sessionCount','toolCallCount')
                                  if type(row.get(key)) is int and row[key]>=0}
                        if values:
                            days[row['date']] = values
                out = dict(dates=dict(sorted(days.items())),last_computed=data.get('lastComputedDate')
                           if date_key(data.get('lastComputedDate'),year) else None,
                           scope='Application daily cache; messageCount is not the canonical user-prompt denominator')
                first_sess = any_date_key(data.get('firstSessionDate'))
                if first_sess:
                    out['first_session_date'] = first_sess
                return out
            add('daily_cache',root/'stats-cache.json',cache)
            for folder,kind in [('claude-code-sessions','desktop_index'),('local-agent-mode-sessions','cowork_index')]:
                if directory(root/folder,issues):
                    add(kind,root/folder,lambda folder=folder, kind=kind, root=root:desktop_index(root/folder,year,issues,sink_for('claude',kind)))
            desktop_tasks=root/'local-agent-mode-sessions'
            if directory(desktop_tasks,issues):
                sizes=[]
                for account in children(desktop_tasks,issues):
                    if not directory(account,issues):
                        continue
                    for org in children(account,issues):
                        if not directory(org,issues):
                            continue
                        path=org/'scheduled-tasks.json'
                        if regular(path,issues):
                            try:
                                data=read_json(path)
                                tasks=data.get('scheduledTasks') if isinstance(data,dict) else None
                                if isinstance(tasks,list):
                                    sizes.append(len(tasks))
                            except (OSError,ValueError):
                                issues['supplementary_source_error']+=1
                if sizes:
                    surfaces.append(dict(kind='desktop_schedules',status='ok',tasks=max(sizes),
                        scope='Largest desktop task list; overlapping profiles are not added; not executions'))
        if src == 'codex':
            configured=root/'automations'
            if directory(configured,issues):
                surfaces.append(dict(kind='configured_schedules',status='ok',
                    tasks=sum(directory(p,issues) and regular(p/'automation.toml',issues) for p in children(configured,issues)),
                    scope='Configured automation files now; prompts and schedules are not read'))
            def index(root=root):
                counts = Counter();sessions=set();bad=0
                with (root/'session_index.jsonl').open(encoding='utf-8',errors='replace') as f:
                    for line in f:
                        try:
                            r=json.loads(line)
                            day=date_key(r.get('updated_at'),year)
                            sid=r.get('id')
                            if day and isinstance(sid,str) and sid not in sessions:
                                sessions.add(sid);counts[day]+=1
                        except (ValueError,AttributeError):bad+=1
                out_s = sink_for('codex', 'session_index')
                if out_s is not None:
                    out_s.update(sessions)
                return dict(sessions=len(sessions),updated_dates=dict(sorted(counts.items())),invalid_records=bad,
                            scope='Session-index update dates; not user-message timestamps')
            add('session_index',root/'session_index.jsonl',index)
        if src == 'antigravity':
            def ag_index(root=root):
                with snapshot(root/'conversation_summaries.db') as db:
                    if not {'conversation_id','last_user_input_time','step_count'}.issubset(columns(db,'conversation_summaries')):
                        raise ValueError()
                    counts=Counter();total=missing=0;seen_ids=set()
                    for sid,stamp,steps in db.execute('SELECT conversation_id,last_user_input_time,step_count FROM conversation_summaries'):
                        day=date_key(stamp,year)
                        if day:
                            total+=1;counts[day]+=1
                            if isinstance(sid,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,128}',sid):
                                seen_ids.add(sid)
                                missing+=int(not directory(root/'brain'/sid/'.system_generated'/'logs',issues))
                out_s = sink_for('antigravity', 'conversation_index')
                if out_s is not None:
                    out_s.update(seen_ids)
                return dict(sessions=total,last_user_input_dates=dict(sorted(counts.items())),
                            sessions_without_log_directory=missing,
                            scope='Conversation index: last user-input dates only; step_count includes non-user steps')
            add('conversation_index',root/'conversation_summaries.db',ag_index)
            folder=root/'conversations'
            if directory(folder,issues):
                count=sum(p.suffix=='.pb' and regular(p,issues) for p in children(folder,issues))
                surfaces.append(dict(kind='protobuf_conversations',status='unsupported' if count else 'empty',files=count,
                                     scope='Binary conversation files inventoried only; no speculative decoding'))
        result.append(dict(source=src,surfaces=surfaces))
    if t3_home is not None:
        t3_row = _t3_usage_cache(t3_home, year, issues)
        if t3_row is not None:
            result.append(t3_row)
    return result


def coverage_diagnostics(observed_source_ranges, supplementary_rows, active_days,
                         parsed_sessions=None, supplementary_sessions=None):
    """Detect swept Claude transcripts (>7d gap vs history/cache), missing session IDs, and supplementary-only dates.

    Strictly diagnostic: never modifies canonical user_turns, active_days, or tool denominators.
    Raw session IDs are compared in memory only and never serialized into stats.json.
    """
    from datetime import date
    supp_dates_by_source = {}
    claude_supp_dates = set()
    first_seen = {}
    claude_retention_days = None
    for row in supplementary_rows:
        src = row.get('source')
        if src == 't3-cache':
            for surf in row.get('surfaces', ()):
                if surf.get('status') == 'ok' and isinstance(surf.get('sources'), dict):
                    for t3_src, t3_info in surf['sources'].items():
                        if t3_src in ('claude', 'codex') and isinstance(t3_info.get('dates'), dict):
                            supp_dates_by_source.setdefault(t3_src, set()).update(t3_info['dates'].keys())
                            if t3_src == 'claude':
                                claude_supp_dates.update(t3_info['dates'].keys())
            continue
        if src not in ('claude', 'codex', 'antigravity'):
            continue
        bucket = supp_dates_by_source.setdefault(src, set())
        for surf in row.get('surfaces', ()):
            if surf.get('status') not in ('ok', 'partial'):
                continue
            kind = surf.get('kind')
            if src == 'claude' and kind == 'retention_settings':
                rd = surf.get('cleanup_period_days')
                if type(rd) is int and rd >= 1:
                    claude_retention_days = rd if claude_retention_days is None else min(claude_retention_days, rd)
            for field in ('dates', 'created_dates', 'updated_dates', 'last_user_input_dates'):
                mapping = surf.get(field)
                if isinstance(mapping, dict):
                    bucket.update(mapping.keys())
                    if src == 'claude' and kind in ('prompt_history', 'daily_cache', 'desktop_index', 'cowork_index'):
                        claude_supp_dates.update(mapping.keys())
            for field in ('first_start_date', 'first_token_date', 'first_session_date'):
                d = surf.get(field)
                if isinstance(d, str) and d:
                    prev = first_seen.get(src)
                    if prev is None or d < prev:
                        first_seen[src] = d

    diag = {}
    if claude_retention_days is not None:
        diag['claude_retention_days'] = claude_retention_days
    if first_seen:
        diag['earliest_known_dates'] = dict(sorted(first_seen.items()))

    missing_by_source = {}
    active = set(active_days)
    for src, dates in sorted(supp_dates_by_source.items()):
        extra = sorted(d for d in dates if d not in active)
        if extra:
            missing_by_source[src] = dict(count=len(extra), first=extra[0], last=extra[-1], dates=extra)
    if missing_by_source:
        diag['supplementary_only_dates'] = missing_by_source

    if supplementary_sessions:
        parsed_by_src = {}
        for s, sid in (parsed_sessions or ()):
            parsed_by_src.setdefault(s, set()).add(str(sid))
        missing_sessions = {}
        for src, kinds in sorted(supplementary_sessions.items()):
            known = parsed_by_src.get(src, set())
            by_kind = {}
            all_missing = set()
            for kind, ids in sorted(kinds.items()):
                if not ids:
                    continue
                absent = ids - known
                if absent:
                    by_kind[kind] = dict(missing=len(absent), supplementary_total=len(ids))
                    all_missing.update(absent)
            if by_kind:
                missing_sessions[src] = dict(missing_unique=len(all_missing), by_surface=by_kind)
        if missing_sessions:
            diag['missing_sessions_by_source'] = missing_sessions

    if claude_supp_dates:
        supp_first = min(claude_supp_dates)
        claude_range = observed_source_ranges.get('claude') if isinstance(observed_source_ranges, dict) else None
        tr_first = claude_range['first'][:10] if isinstance(claude_range, dict) and claude_range.get('first') else None
        eff_days = claude_retention_days if claude_retention_days is not None else 30
        configured = claude_retention_days is not None
        ret_desc = (f'cleanupPeriodDays={eff_days} in settings.json' if configured
                    else 'Claude Code defaults to cleanupPeriodDays=30')
        if tr_first is None:
            diag['claude_transcripts_swept'] = dict(
                swept=True, transcript_first=None, supplementary_first=supp_first, gap_days=None,
                retention_days=eff_days, retention_configured=configured,
                note=f'No Claude transcripts found for this year, while history/cache records exist. '
                     f'{ret_desc}; consider raising it in ~/.claude/settings.json.')
        else:
            try:
                gap = (date.fromisoformat(tr_first) - date.fromisoformat(supp_first)).days
            except ValueError:
                gap = 0
            if gap > 7:
                diag['claude_transcripts_swept'] = dict(
                    swept=True, transcript_first=tr_first, supplementary_first=supp_first, gap_days=gap,
                    retention_days=eff_days, retention_configured=configured,
                    note=f'Claude transcripts start more than 7 days after history/cache dates. '
                         f'{ret_desc}; detailed metrics only cover surviving transcripts.')
    return diag
