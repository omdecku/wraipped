"""Shared Claude origin gate for dialogue and native telemetry.

SDK transport alone is not automation: Desktop human turns also use it.
Keep records without origin metadata for compatibility with older transcripts.
"""
import json


def codex_origin(metadata):
    """Transport (vscode/cli) is distinct from user/automation thread origin."""
    source = metadata.get('source')
    if isinstance(source, str) and source.startswith('{'):
        try:
            source = json.loads(source)
        except ValueError:
            pass
    if (metadata.get('parent_thread_id') or
            metadata.get('thread_source') == 'agent_created_thread' or
            isinstance(source, dict) and any(k in source for k in ('subagent', 'sub_agent'))):
        return 'subagent'
    if metadata.get('originator') == 'codex_exec' or source == 'exec':
        return 'exec'
    if metadata.get('thread_source') == 'automation':
        return 'automation'
    return None

AUTOMATED_ORIGINS = frozenset((
    'sdk', 'automation', 'automated', 'scheduled_task', 'scheduled',
    'host_synthetic', 'auto_continuation',
))
AUTOMATED_ENTRYPOINTS = frozenset(('sdk', 'sdk-py', 'sdk-ts', 'sdk-js', 'github-action'))
HUMAN_ENTRYPOINTS = frozenset(('claude-desktop', 'cli', 'terminal', 'vscode', 'ide'))


def claude_origin(row):
    origin = row.get('turnOrigin')
    if origin == 'human':
        return 'human'
    if isinstance(origin, str) and origin in AUTOMATED_ORIGINS:
        return 'automated'
    entrypoint = row.get('entrypoint')
    if isinstance(entrypoint, str) and entrypoint in AUTOMATED_ENTRYPOINTS:
        return 'automated'
    if origin is None and isinstance(entrypoint, str) and entrypoint in HUMAN_ENTRYPOINTS:
        return 'human'
    return None


def foreground_claude(rows, issues, fallback_session, excluded=None):
    """Exclude automatic turns and their replies, not genuine human SDK turns.

    State is per session and switches back on explicit human origin. Sidechains
    retain their existing separate telemetry path. Never classify by prompt text.
    """
    origins = {}
    for index, row in rows:
        if not isinstance(row, dict) or row.get('isSidechain'):
            yield index, row
            continue
        session = str(row.get('sessionId') or fallback_session)
        origin = claude_origin(row)
        raw_origin = row.get('turnOrigin')
        if origin is not None and (session not in origins or row.get('type') == 'user'
                                   or raw_origin == 'human'
                                   or (isinstance(raw_origin, str) and raw_origin in AUTOMATED_ORIGINS)):
            origins[session] = origin
        if origins.get(session) == 'automated':
            issues['claude_automated_records'] += 1
            if excluded is not None:
                excluded(session, row)
            continue
        yield index, row
