"""Opt-in parser for claude.ai web chat exports (.zip or conversations*.json).

Never auto-scans ~/Downloads. Only reads explicitly provided --claude-export paths.
"""
import json
import re
import zipfile
from pathlib import Path

MAX_CONVERSATIONS_BYTES = 1 << 30  # 1 GiB cap per archive member
_CONV_MEMBER = re.compile(r'(?:^|/)conversations(?:[-_]\d+)?\.json\Z', re.I)


def _message_text(msg):
    text = msg.get('text')
    if isinstance(text, str) and text.strip():
        return text
    content = msg.get('content')
    if isinstance(content, list):
        parts = [b.get('text', '') for b in content
                 if isinstance(b, dict) and b.get('type') == 'text' and isinstance(b.get('text'), str)]
        return '\n'.join(p for p in parts if p)
    return ''


def _iter_json_streams(path, issues):
    path = Path(path)
    if path.suffix.lower() == '.zip':
        try:
            with zipfile.ZipFile(path) as zf:
                members = [m for m in zf.infolist() if not m.is_dir() and _CONV_MEMBER.search(m.filename)]
                if not members:
                    issues['claude_export_no_conversations'] += 1
                    return
                for info in sorted(members, key=lambda m: m.filename):
                    if info.file_size > MAX_CONVERSATIONS_BYTES:
                        issues['claude_export_oversized'] += 1
                        continue
                    try:
                        raw = zf.read(info)
                        data = json.loads(raw.decode('utf-8', errors='replace'))
                    except (OSError, ValueError, zipfile.BadZipFile):
                        issues['claude_export_invalid_json'] += 1
                        continue
                    if isinstance(data, list):
                        yield data
                    else:
                        issues['claude_export_invalid_json'] += 1
        except (OSError, zipfile.BadZipFile):
            issues['claude_export_unreadable'] += 1
        return
    try:
        if path.stat().st_size > MAX_CONVERSATIONS_BYTES:
            issues['claude_export_oversized'] += 1
            return
        data = json.loads(path.read_text(encoding='utf-8', errors='replace'))
    except (OSError, ValueError):
        issues['claude_export_invalid_json'] += 1
        return
    if isinstance(data, list):
        yield data
    else:
        issues['claude_export_invalid_json'] += 1


def parse_claude_export(path, timestamp_fn, clean_fn, issues):
    """Yield (src, sid, stamp, role, text, rid, cwd) rows from a claude.ai export."""
    seen_convs = set()
    for conversations in _iter_json_streams(path, issues):
        for conv in conversations:
            if not isinstance(conv, dict):
                continue
            cid = conv.get('uuid')
            if isinstance(cid, str) and cid:
                if cid in seen_convs:
                    continue
                seen_convs.add(cid)
            else:
                cid = f'conv-{len(seen_convs)}'
                seen_convs.add(cid)
            conv_when = conv.get('created_at')
            msgs = conv.get('chat_messages')
            if not isinstance(msgs, list):
                continue
            for idx, msg in enumerate(msgs):
                if not isinstance(msg, dict):
                    continue
                sender = msg.get('sender')
                role = 'user' if sender == 'human' else 'assistant' if sender == 'assistant' else None
                if role is None:
                    continue
                body = _message_text(msg)
                if not body.strip():
                    continue
                stamp = timestamp_fn(msg.get('created_at') or conv_when)
                if stamp is None:
                    issues['missing_timestamp'] += 1
                    continue
                body = clean_fn(body)
                if not body:
                    issues['excluded_context'] += 1
                    continue
                rid = str(msg.get('uuid') or f'{cid}:{idx}')
                yield ('claude-web', str(cid), stamp, role, body, rid, None)
