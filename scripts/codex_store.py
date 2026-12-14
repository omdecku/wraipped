"""Adapter for Codex projected history. Reasoning, hooks and raw tool outputs are not selected."""
from collections import Counter
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import sqlite3

from native_store import columns, snapshot
from session_origin import codex_origin

ITEMS = ('userMessage', 'agentMessage', 'commandExecution', 'fileChange', 'mcpToolCall',
         'collabAgentToolCall', 'webSearch', 'imageView', 'imageGeneration', 'sleep',
         'contextCompaction', 'subAgentActivity')


def subagent(source):
    if isinstance(source, str):
        try:
            source = json.loads(source)
        except ValueError:
            return False
    return isinstance(source, dict) and any(k in source for k in ('subagent', 'sub_agent'))


def iso(value, *, milliseconds=False):
    if type(value) not in (int, float) or value <= 0:
        return None
    try:
        return datetime.fromtimestamp(value / (1000 if milliseconds else 1), timezone.utc).isoformat()
    except (ValueError, OverflowError, OSError):
        return None


def message(item):
    if not isinstance(item,dict):
        return None
    kind = item.get('type')
    if kind == 'userMessage':
        content = []
        blocks=item.get('content')
        if not isinstance(blocks,list):
            return None
        for b in blocks:
            if not isinstance(b, dict):
                continue
            if b.get('type') in ('text', 'input_text') and isinstance(b.get('text'), str):
                content.append(dict(type='input_text', text=b['text']))
            elif b.get('type') in ('image', 'localImage', 'input_image'):
                content.append(dict(type='input_image'))
        return dict(type='message', role='user', content=content, id=item.get('id'))
    # Older typed visible messages predate phase tags; reasoning has its own item type.
    if kind == 'agentMessage' and item.get('phase') in (None, 'final_answer'):
        return dict(type='message', role='assistant', phase='final_answer', id=item.get('id'),
                    content=[dict(type='output_text', text=item.get('text', ''))])
    return None


def patch(item):
    """Only complete, conventional unified diffs; display-oriented/unknown diffs stay unmeasured."""
    result = ['*** Begin Patch']
    changes = item.get('changes')
    if not isinstance(changes, list) or not changes:
        return None
    for change in changes:
        if not isinstance(change, dict) or not isinstance(change.get('diff'), str):
            return None
        kind = change.get('kind')
        kind = kind.get('type') if isinstance(kind, dict) else kind
        diff = change['diff'].splitlines()
        if kind == 'add':
            result += ['*** Add File: projected-file'] + ['+' + line for line in diff]
        elif kind == 'update':
            # Hunk headers may include ranges; the existing parser accepts @@ headers.
            if not diff or not diff[0].startswith('@@'):
                return None
            if any(not line.startswith(('@@', '+', '-', ' ', '\\ No newline')) for line in diff):
                return None
            result += ['*** Update File: projected-file']
            result += [line for line in diff if not line.startswith('\\ No newline')]
        else:
            return None  # Deletions do not establish the old file's contents.
    return '\n'.join(result + ['*** End Patch'])


def project(item, started, completed):
    """Normalize typed items to the existing native telemetry contract, with stable call IDs."""
    if not isinstance(item, dict):
        return
    kind, key = item.get('type'), item.get('id')
    if not started or not isinstance(key, str) or not key:
        return
    def row(typ, payload, stamp=started):
        return dict(type=typ, timestamp=stamp, payload=payload)
    msg = message(item)
    if msg:
        yield row('response_item', msg)
        return
    if kind == 'contextCompaction':
        yield row('compacted', {})
        return
    if kind == 'subAgentActivity':
        if item.get('kind') == 'started' and item.get('agentThreadId'):
            yield row('event_msg', dict(type='projected_child', child_id=item['agentThreadId']))
        return
    name = {'commandExecution': 'exec_command', 'fileChange': 'apply_patch',
            'webSearch': 'WebSearch', 'imageView': 'view_image',
            'imageGeneration': 'imagegen', 'sleep': 'sleep'}.get(kind)
    args = {}
    if kind == 'commandExecution':
        args['cmd'] = item.get('command')
    elif kind == 'mcpToolCall':
        if not all(isinstance(item.get(k), str) and item[k] for k in ('server', 'tool')):
            return
        name = 'mcp__' + item['server'] + '__' + item['tool']
    elif kind == 'collabAgentToolCall':
        name = {'spawnAgent': 'spawn_agent', 'spawn_agent': 'spawn_agent',
                'wait': 'wait', 'sendInput': 'send_input', 'closeAgent': 'close_agent'}.get(item.get('tool'))
    if name is None:
        return
    if kind == 'fileChange':
        payload = dict(type='custom_tool_call', call_id=key, name=name, input=patch(item) or '')
    else:
        payload = dict(type='function_call', call_id=key, name=name, arguments=json.dumps(args))
    yield row('response_item', payload)
    status = item.get('status')
    exit_code = item.get('exitCode')
    if completed and (status in ('completed', 'failed', 'declined') or type(exit_code) is int):
        ok = status == 'completed' and (exit_code is None or type(exit_code) is int and exit_code == 0)
        output = ('Success. Updated the following files:' if ok and kind == 'fileChange' else
                  'Process exited with code 0' if ok else 'Process exited with code 1')
        yield row('response_item', dict(type='custom_tool_call_output' if kind == 'fileChange' else
                                       'function_call_output', call_id=key, output=output), completed)
        if type(exit_code) is int and exit_code != 0:
            yield row('event_msg', dict(type='exec_command_end', call_id=key, exit_code=exit_code), completed)


class CodexHistory:
    """One read transaction over private snapshot copies; reused by messages and telemetry."""
    def __init__(self, path, issues):
        self.path, self.issues = Path(path), issues
        self.rows = []
        self.origins = {}
        self.audit = dict(status='missing', foreground_threads=0, child_threads=0, automated_threads=0, unknown_threads=0)

    def load(self):
        from contextlib import ExitStack
        try:
            with ExitStack() as stack:
                db = stack.enter_context(snapshot(self.path))
                states = sorted(self.path.parent.glob('state_*.sqlite'))
                if len(states) != 1:
                    raise ValueError('Need one supported Codex metadata database')
                meta = stack.enter_context(snapshot(states[0]))
                if not {'id', 'source', 'created_at', 'cwd', 'model'}.issubset(columns(meta, 'threads')):
                    raise ValueError('Unsupported Codex metadata schema')
                if not {'thread_id', 'turn_id', 'item_id', 'rollout_ordinal', 'created_at_ms',
                        'item_json', 'item_type'}.issubset(columns(db, 'thread_items')):
                    raise ValueError('Unsupported Codex projected-item schema')
                timings = columns(db, 'thread_items')
                begin = 'coalesce(started_at_ms,created_at_ms)' if 'started_at_ms' in timings else 'created_at_ms'
                finish = 'completed_at_ms' if 'completed_at_ms' in timings else 'created_at_ms'
                fields = columns(meta, 'threads')
                optional = [name if name in fields else 'NULL' for name in ('originator','thread_source')]
                metadata = {r[0]:r[1:] for r in meta.execute('SELECT id,source,created_at,cwd,model,' + ','.join(optional) + ' FROM threads')}
                self.origins = {sid:dict(source=data[0], **{name:value for name,value in
                    zip(('originator','thread_source'),data[4:]) if value is not None}) for sid,data in metadata.items()}
                def session_metadata(sid):
                    data = metadata[sid]
                    return dict(id=sid,cwd=data[2],**self.origins[sid])
                counts, kinds = Counter(), Counter()
                # json_remove happens inside SQLite: reasoning is excluded by the WHERE clause;
                # output bodies, search results and images never enter Python for telemetry.
                query = ('SELECT thread_id,turn_id,item_id,' + begin + ',' + finish +
                         ",json_remove(item_json,'$.aggregatedOutput','$.result','$.revisedPrompt',"
                         "'$.results','$.query','$.prompt'),item_type FROM thread_items WHERE item_type IN (" +
                         ','.join('?' for _ in ITEMS) + ') AND json_valid(item_json) ORDER BY thread_id,rollout_ordinal')
                invalid=db.execute('SELECT count(*) FROM thread_items WHERE NOT json_valid(item_json)').fetchone()[0]
                if invalid:
                    self.issues['codex_sqlite_invalid_items']+=invalid
                current = None
                for sid, turn, key, start_ms, end_ms, body, kind in db.execute(query, ITEMS):
                    data = metadata.get(sid)
                    if data is None:
                        counts['unknown_threads'] += int(sid != current)
                        current = sid
                        continue
                    source, created, cwd, model, originator, thread_source = data
                    origin = codex_origin(self.origins[sid])
                    if subagent(source) or origin == 'subagent':
                        counts['child_threads'] += int(sid != current)
                        current = sid
                        continue
                    if sid != current:
                        counts['automated_threads' if origin in ('automation', 'exec') else 'foreground_threads'] += 1
                        self.rows.append(dict(type='session_meta', timestamp=iso(created), payload=session_metadata(sid)))
                        # Metadata model is current, not historical per-turn evidence. Do not invent turn contexts.
                        current = sid
                    try:
                        item = json.loads(body)
                    except (ValueError, TypeError):
                        self.issues['codex_sqlite_invalid_items'] += 1
                        continue
                    if not isinstance(item, dict) or item.get('type') != kind or item.get('id') != key:
                        self.issues['codex_sqlite_invalid_items'] += 1
                        continue
                    kinds[kind] += 1
                    self.rows.extend(project(item, iso(start_ms, milliseconds=True),
                                             iso(end_ms, milliseconds=True)))
                if {'thread_id','turn_id','status','completed_at'}.issubset(columns(db, 'thread_turns')):
                    for sid, turn, ended in db.execute("SELECT thread_id,turn_id,completed_at FROM thread_turns WHERE status='interrupted'"):
                        if sid in metadata and not subagent(metadata[sid][0]) and codex_origin(self.origins[sid]) != 'subagent' and iso(ended):
                            # Separate metadata prevents the previous thread's ID leaking across this row.
                            self.rows.extend([dict(type='session_meta', timestamp=iso(ended), payload=session_metadata(sid)),
                                              dict(type='event_msg', timestamp=iso(ended), payload=dict(type='turn_aborted',turn_id=turn))])
                self.audit = dict(status='ok', **{k:counts[k] for k in self.audit if k != 'status'},
                                  item_types=dict(sorted(kinds.items())))
        except (OSError, sqlite3.Error, ValueError):
            self.issues['codex_sqlite_unreadable_or_unsupported'] += 1
            self.audit['status'] = 'error'
            self.rows.clear()
            self.origins.clear()
        return self

    def records(self):
        return enumerate(self.rows, 1)


def records(path, source, issues, store=None):
    if store is not None:
        yield from store.records()
        return
    opener = (lambda p: gzip.open(p, 'rt', encoding='utf-8', errors='replace')) if path.name.endswith('.jsonl.gz') else (
        lambda p: p.open(encoding='utf-8', errors='replace'))
    try:
        with opener(path) as f:
            for i, line in enumerate(f, 1):
                try:
                    row = json.loads(line)
                except ValueError:
                    issues['invalid_json'] += 1
                    continue
                if isinstance(row, dict):
                    yield i, row
    except (gzip.BadGzipFile, EOFError, OSError):
        if path.name.endswith('.jsonl.gz'):
            issues['unreadable_compressed_file'] += 1
        else:
            raise
