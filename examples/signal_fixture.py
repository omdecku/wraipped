"""Deterministic, fictional SIGNAL RPG logs. Never point this fixture at real homes."""
from collections import Counter
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
AUG_PEAK = dt.date(2026, 8, 2)
SOURCES = ('claude', 'codex', 'antigravity')
COMMANDS = ('git status', 'rg spin_cycle', 'python -m unittest', 'npm test',
            'ls', 'cat notes.txt', 'git diff', 'grep delay')
MODEL = {
    'claude': ('claude-opus-4-5-20251101', 'claude-sonnet-4-6', 'claude-opus-5-5'),
    'codex': ('gpt-5.2-codex', 'gpt-5.3-codex', 'gpt-5.2-codex'),
    'antigravity': ('gemini-3-pro-preview', 'gemini-3-flash-preview', 'gemini-3-pro-preview')
}
TRANSLATIONS = {
    'Проверь паузу перед отжимом': 'Check the spin delay',
    'Сколько осталось до конца стирки?': 'When will the wash finish?',
    'Не пиши ночью': 'No alerts after midnight',
    'Почему второе сообщение?': 'Why the second message?',
    'Оставь только одну кнопку': 'Keep just one button',
    'Убери звук': 'Mute the sound',
    'Проверь ещё раз': 'Check it once more',
}


def _base_records():
    # Lazy import so the CLI can import the native fixture.
    if __package__:
        from .make_signal_demo import records
    else:
        from make_signal_demo import records
    return records()


def _log_path(home, source, sid):
    if source == 'claude':
        return home / 'projects' / 'spin-cycle' / (sid + '.jsonl')
    if source == 'codex':
        return home / 'sessions' / (sid + '.jsonl')
    return home / 'brain' / sid / '.system_generated' / 'logs' / 'transcript_full.jsonl'


def _events(source, sid, base):
    """Emit the accepted native shapes, sorted by timestamp per transcript."""
    timeline = []
    step = 0

    def add(stamp, kind, **fields):
        nonlocal step
        step += 1
        mark = stamp.isoformat()
        if source == 'claude':
            row = dict(type=kind, timestamp=mark, uuid=f'{sid}-{step}', sessionId=sid, **fields)
        elif source == 'codex':
            row = dict(type=kind, timestamp=mark, **fields)
        else:
            row = dict(type=kind, created_at=mark, step_index=step, **fields)
        timeline.append((stamp, step, row))

    start = base[0][0]
    day_index = (start.date() - dt.date(2026, 1, 1)).days
    provider_model = MODEL[source][(start.month - 1) // 4]
    surface = ('cli', 'vscode', 'desktop')[(day_index // 3) % 3]
    if source == 'codex':
        add(start - dt.timedelta(seconds=3), 'session_meta',
            payload={'id': sid, 'source': ('cli', 'vscode', 'desktop')[(day_index // 3) % 3]})

    def add_claude(stamp, seq, calls, thinking=False):
        msg = dict(id=f'{sid}-m-{seq}', role='assistant', model=provider_model,
                   content=[{'type': 'tool_use', 'id': cid, 'name': name, 'input': args}
                            for cid, name, args in calls])
        extra = {}
        if thinking:
            extra.update(thinkingDurationMs=6_000 + 900 * (day_index % 18), effort='high')
            msg['usage'] = dict(input_tokens=12_000+300*day_index, output_tokens=1_000+seq%100,
                                cache_read_input_tokens=15_000, cache_creation_input_tokens=500,
                                cache_creation={'ephemeral_5m_input_tokens': 400,
                                                'ephemeral_1h_input_tokens': 100})
        add(stamp, 'assistant', message=msg, entrypoint=surface, **extra)

    def claude_tool_result(stamp, cid, result, text='Fixture action completed'):
        add(stamp, 'user', message={'role': 'user', 'content': [
            {'type': 'tool_result', 'tool_use_id': cid, 'content': text}
        ]}, toolUseResult=result)

    for i, (stamp, prompt) in enumerate(base):
        def sec(value):
            return stamp + dt.timedelta(seconds=value)
        image = i == 0 and day_index % 8 == 0
        if source == 'claude':
            content = [{'type': 'text', 'text': prompt}]
            if image:
                content.append({'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png',
                                'data': 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aoscAAAAASUVORK5CYII='}})
            mode = 'plan' if i == 0 and day_index % 17 == 0 else 'default'
            add(stamp, 'user', message={'role': 'user', 'content': content},
                entrypoint=surface, permissionMode=mode)
        elif source == 'codex':
            add(stamp, 'event_msg', payload={'type': 'user_message', 'message': prompt,
                'images': ['fixture-image'] if image else []})
            add(sec(1), 'turn_context', payload={'model': provider_model,
                'effort': ('medium', 'high', 'high', 'xhigh')[day_index%4],
                'collaboration_mode': {'mode': 'plan' if day_index % 13 == 0 else 'default'}})
        else:
            add(stamp, 'USER_INPUT', source='USER_EXPLICIT', content=f'<USER_REQUEST>{prompt}</USER_REQUEST>',
                surface='antigravity-ide',
                attachments=[{'mime_type': 'image/png', 'type': 'image'}] if image else [])

        n_shell = 4 if i % 3 else 3
        commands = [COMMANDS[(i + j + day_index) % len(COMMANDS)] for j in range(n_shell)]
        count_added = 10 + (i + day_index) % 17
        removed = ['-    old_delay = 1', '-    emit_twice = True']
        added = [f'+    fixture_delay_{j} = {j}' for j in range(count_added)]
        changed = ['*** Begin Patch', '*** Update File: sampler.py', '@@', *removed, *added, '*** End Patch']
        is_new = i == 0 and day_index % 4 == 0
        prefix = f'{sid}-t{i}'
        if source == 'claude':
            calls = [(f'{prefix}-sh{j}', 'Bash', {'command':cmd})
                     for j, cmd in enumerate(commands)]
            cid = prefix + '-edit'
            calls += [(prefix + '-read', 'Read', {'file_path': 'sampler.py'}),
                      (cid, 'Write' if is_new else 'Edit', {'file_path': 'sampler.py', 'content': '\n'.join(added)})]
            if i == 0:
                cname = 'spin-skill-'+chr(97+day_index % 16)
                if day_index % 3 == 0:
                    cname = 'spin-fixture:' + cname
                calls.append((prefix + '-skill', 'Skill', {'skill': cname}))
            if i == 1 and day_index % 2:
                calls.append((prefix + '-agent', 'Agent', {'description': 'Check spin cycle'}))
            if i == 2 and day_index % 17 == 0:
                calls.append((prefix + '-cron', 'CronCreate', {'cron': '0 8 * * *', 'prompt': 'Fixture'}))
            add_claude(sec(12), i * 100, calls, thinking=True)
            result = (dict(type='create', content='\n'.join(s[1:] for s in added))
                      if is_new else dict(type='update', structuredPatch=[dict(lines=removed+added)]))
            result['filePath']='sampler.py'
            claude_tool_result(sec(42), cid, result)
            if i==0:
                claude_tool_result(sec(44),prefix+'-skill',{'success':True,'commandName':cname},
                                   'Launching skill: '+cname)
            if any(name == 'CronCreate' for _, name, _ in calls):
                fixtureid = f'cron-fixture-{day_index}'
                claude_tool_result(sec(45), prefix + '-cron', {'id': fixtureid})
            if i == 1 and day_index % 5 == 0:
                add(sec(57), 'system', subtype='compact_boundary')
            if i == 2 and day_index % 3 == 0:
                add(sec(67), 'user', message={'role': 'user', 'content': '[Request interrupted by user]'})
        elif source == 'codex':
            calls = [(f'{prefix}-sh{j}', 'exec_command', {'cmd':cmd}) for j,cmd in enumerate(commands)]
            calls += [(prefix+'-read', 'read_file', {'path': 'sampler.py'})]
            if i == 1 and day_index % 3:
                calls.append((prefix+'-agent', 'spawn_agent', {'message': 'Recheck the timer'}))
            for j,(cid,name,args) in enumerate(calls):
                add(sec(7+3*j), 'response_item', payload=dict(type='function_call',name=name,
                    call_id=cid,arguments=json.dumps(args)))
            if stamp.date() == AUG_PEAK and sid.endswith('-02') and i == 0:
                for j in range(144):
                    add(sec(26 + j//4), 'response_item', payload={'type': 'function_call',
                        'call_id': f'{prefix}-loop{j}', 'name': 'exec_command',
                        'arguments': json.dumps({'cmd': 'rg spin_cycle'})})
            patch = changed
            if is_new:
                patch = ['*** Begin Patch', '*** Add File: sampler.py', *added, '*** End Patch']
            add(sec(70), 'response_item', payload={'type': 'custom_tool_call', 'name': 'apply_patch',
                                                   'call_id': prefix+'-patch', 'input': '\n'.join(patch)})
            outcome = 'Success. Updated the following files:\n' + ('A' if is_new else 'M') + ' sampler.py'
            add(sec(77), 'response_item', payload={'type': 'custom_tool_call_output',
                                                   'call_id': prefix+'-patch', 'output': outcome})
            if i == 0 and day_index%11 == 0:
                add(sec(85), 'compacted', payload={})
            if i == 1 and day_index%3 == 0:
                add(sec(88), 'event_msg', payload={'type': 'turn_aborted', 'turn_id': prefix})
            add(sec(91), 'event_msg', payload={'type': 'token_count', 'info': {'total_token_usage': {
                 'input_tokens': (i+1)*4300, 'output_tokens': (i+1)*1200, 'total_tokens': (i+1)*5500}}})
        else:
            calls = [dict(name='run_command', args={'CommandLine':cmd}) for cmd in commands]
            calls.append(dict(name='view_file', args={'AbsolutePath': 'sampler.py'}))
            name = 'write_to_file' if is_new else 'replace_file_content'
            calls.append(dict(name=name, id=prefix+'-patch', args={'TargetFile': 'sampler.py'}))
            if i == 0 and day_index % 5 == 0:
                calls.append(dict(name='invoke_skill', args={'SkillName': 'spin-fixture'}))
            if i == 1 and day_index % 2:
                calls.append(dict(name='invoke_subagent', args={'task': 'Verify notification timing'}))
            if i == 1 and day_index % 4 == 0:
                calls.append(dict(name='browser_subagent', args={'task': 'Check demo display'}))
            add(sec(18), 'PLANNER_RESPONSE', source='MODEL', model=provider_model, content='',
                input_tokens=8_000, output_tokens=1_030, cache_read_tokens=2_000, tool_calls=calls)
            add(sec(71), 'TOOL_RESULT', source='TOOL', call_id=prefix+'-patch',
                result={'success': True, 'added_lines': count_added,
                        'removed_lines': 0 if is_new else len(removed), 'new_files': int(is_new)})
    # A recorded job can continue after a final visible prompt. Keep real gap boundaries.
    if source == 'claude' and day_index == 172:
        tail = base[-1][0]
        for j in range(1, 18):
            add_claude(tail + dt.timedelta(minutes=j*7), 10000+j, [
                (f'{sid}-tail{j}', 'Bash', {'command':'python -m unittest'})])
    return (row for _, _, row in sorted(timeline))


def sample_native(work):
    """Collect all three fake native profiles and write a sealed demo-only stats.json."""
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    stats_path = work / 'stats.json'
    if stats_path.exists() or stats_path.is_symlink():
        raise FileExistsError('Refusing to overwrite an existing demo snapshot')
    # A different fixture coverage, not a change to how the canonical statistics count.
    groups, in_session = {}, Counter()
    for j, record in enumerate(_base_records()):
        source, sid = record['source'], record['session']
        stamp = dt.datetime.fromisoformat(record['timestamp'])
        idx = in_session[source, sid]
        in_session[source, sid] += 1
        if stamp.date() == AUG_PEAK:
            sid += f'-{idx//7:02}'
        prompt = record['text']
        if j%7 == 0:
            prompt = TRANSLATIONS.get(prompt, prompt)
        groups.setdefault((source, sid), []).append((stamp, prompt))
    with tempfile.TemporaryDirectory(prefix='wraipped-native-demo-', dir=work) as name:
        archive = Path(name)
        homes = {source: archive / source for source in SOURCES}
        sources_count = Counter()
        for (source, sid), base in sorted(groups.items()):
            log = _log_path(homes[source], source, sid)
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open('x', encoding='utf-8', newline='\n') as destination:
                for row in _events(source, sid, base):
                    destination.write(json.dumps(row, ensure_ascii=False) + '\n')
            sources_count[source] += 1
        subprocess.run([sys.executable, '-B', str(ROOT/'scripts/collect.py'),
                        '--no-defaults', '--year', '2026', '--timezone=+05:00',
                        '--claude-home', str(homes['claude']), '--codex-home', str(homes['codex']),
                        '--antigravity-home', str(homes['antigravity']),
                        '--out', str(archive)], capture_output=True, check=True)
        data = json.loads((archive/'stats.json').read_text(encoding='utf-8'))
    if (data['profile_search_dirs'] or len(data['coverage']) != len(SOURCES)
            or any(p['files_found'] != p['files_parsed'] or p['files_parsed'] != sources_count[p['source']]
                   for p in data['coverage'])):
        raise ValueError('Synthetic collector escaped its expected profile set')
    data['coverage'] = [{k: p[k] for k in ('source', 'files_found', 'files_parsed')}
                        for p in data['coverage']]
    data['synthetic_demo'] = True
    if str(ROOT/'scripts') not in sys.path:
        sys.path.insert(0, str(ROOT/'scripts'))
    from stats_snapshot import FIELD, checksum
    data[FIELD] = checksum(data)
    with stats_path.open('x', encoding='utf-8') as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
    return data
