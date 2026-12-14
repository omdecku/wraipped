"""Private, additive native observations for SIGNAL. No raw fields leave this module.

Temporal calculations use the existing UTC prompt cohort, with only allowlisted
figures/labels crossing the snapshot boundary. None of the helpers runs a shell,
opens a tool target, inspects configuration/credentials or decodes reasoning.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import timedelta
import hashlib
import json
import re

SOURCES = ('claude', 'codex', 'antigravity')
TOOL_GROUPS = {
    'Shell': ('Bash', 'exec_command', 'shell_command', 'run_command', 'PowerShell', 'powershell'),
    'Read': ('Read', 'read_file', 'view_file', 'view_file_outline', 'view_image'),
    'Edit': ('Edit', 'MultiEdit', 'apply_patch', 'edit_file', 'replace_file_content', 'multi_replace_file_content'),
    'Write': ('Write', 'write_to_file', 'write_file'),
    'Search': ('Grep', 'Glob', 'grep_search', 'ripgrep', 'find_by_name', 'list_dir', 'WebSearch', 'search_web'),
    'Browser': ('Browser', 'browser_subagent', 'browser_open', 'browse', 'read_url_content', 'webview_browser'),
    'Skill': ('Skill', 'invoke_skill', 'use_skill'),
    'Subagent': ('Agent', 'Task', 'spawn_agent', 'invoke_subagent'),
}
TOOL_LABEL = {name: group for group, names in TOOL_GROUPS.items() for name in names}
CATEGORIES = frozenset((*TOOL_GROUPS, 'MCP', 'Other'))
MODELS = frozenset('''
    claude-opus-4-1 claude-opus-4-1-20250805 claude-opus-4-5 claude-opus-4-5-20251101
    claude-opus-4-6 claude-opus-4-7 claude-opus-4-8 claude-opus-5 claude-opus-5-5
    claude-sonnet-5 claude-sonnet-5-5 claude-haiku-5-5
    claude-fable-5 claude-fable-5-1 claude-fable-5-2 claude-mythos-5 claude-mythos-5-1 claude-mythos-5-2
    claude-sonnet-4-20250514 claude-sonnet-4-5 claude-sonnet-4-5-20250929 claude-sonnet-4-6
    claude-haiku-4-5 claude-haiku-4-5-20251001
    gpt-5 gpt-5-mini gpt-5-nano gpt-5-codex gpt-5.1 gpt-5.1-codex gpt-5.1-codex-max
    gpt-5.1-codex-mini gpt-5.2 gpt-5.2-codex gpt-5.3-codex gpt-5.4 gpt-5.4-mini
    gpt-6.1 gpt-6.2-sol gpt-6-sol gpt-6-luna gpt-6.3-astra
    gpt-6.2 gpt-6.2-astra gpt-6.1-terra
    gemini-2.5-pro gemini-2.5-flash gemini-3-pro gemini-3-pro-preview
    gemini-3-flash gemini-3-flash-preview gemini-3.1-pro-preview gemini-3.1-flash-lite-preview
    gemini-4-neon-medium gemini-4-hydrogen-tiered-high
'''.split())
EFFORTS = frozenset(('minimal', 'low', 'medium', 'high', 'xhigh', 'max', 'ultra'))
SURFACE_ALIASES = {
    'cli': 'Terminal', 'terminal': 'Terminal', 'codex_cli_rs': 'Terminal', 'antigravity-cli': 'Terminal',
    'desktop': 'Desktop', 'desktop-app': 'Desktop', 'claude-desktop': 'Desktop', 'codex_desktop': 'Desktop',
    'cowork': 'Cowork', 'local-agent': 'Cowork',
    'ide': 'IDE', 'vscode': 'IDE', 'vscode-extension': 'IDE', 'jetbrains': 'IDE', 'antigravity-ide': 'IDE',
    'sdk': 'SDK / automation', 'exec': 'SDK / automation', 'github-action': 'SDK / automation',
}
SURFACES = frozenset(SURFACE_ALIASES.values())
_COMMANDS = {
    key: key for key in '''
        git npm pnpm yarn bun pip pip3 uv cargo docker podman make python python3 py node deno rg grep
        find fd ls cd pwd cat head tail less echo sed awk cut sort uniq wc mkdir rmdir cp mv rm touch
        curl wget bash sh pwsh powershell cmd jq tree diff du df stat tar unzip zip go rustc pytest tsc
        dotnet java javac gradle mvn perl ruby bundle chmod chown printf sleep test
    '''.split()
}
_COMMANDS.update({word.lower(): word for word in '''
    Get-Content Get-ChildItem Get-Item Get-FileHash Get-Location Set-Location Test-Path
    Select-String Select-Object Write-Output ForEach-Object Where-Object Resolve-Path
    Remove-Item Copy-Item Move-Item New-Item Measure-Object
'''.split()})
_SUBCOMMANDS = {
    'git': 'status log diff show branch switch checkout add commit restore stash fetch push pull clone rev-parse remote worktree merge rebase config ls-files',
    'npm': 'install ci test run build exec init audit list outdated',
    'pnpm': 'install test run build exec init audit list add',
    'yarn': 'install test run build exec init audit list add',
    'bun': 'install test run build init add',
    'pip': 'install show list freeze check',
    'pip3': 'install show list freeze check',
    'uv': 'run sync pip init add lock tool',
    'cargo': 'build test check fmt clippy run install',
    'go': 'build run test vet fmt mod',
    'docker': 'build run compose ps logs pull exec images inspect',
    'podman': 'build run compose ps logs pull exec images inspect',
    'dotnet': 'build test run restore new',
}
_SUBCOMMANDS = {key: frozenset(words.split()) for key, words in _SUBCOMMANDS.items()}
COMMANDS = frozenset((*_COMMANDS.values(), 'other',
                     *(f'{cmd} {sub}' for cmd, subs in _SUBCOMMANDS.items() for sub in subs)))
_ASSIGN = re.compile(r'(?:(?:\$env:)?[A-Za-z_][A-Za-z0-9_]*)=')
_TOOL_RESPONSE = re.compile(r'^Success\. Updated the following files:\s*$', re.M)
_TOOL_FAILURE = re.compile(r'^(?:Process exited with code (?!0\b)\d+|apply_patch verification failed:|Failed to apply patch\b)', re.M)
_SKILL_PATH = re.compile(r'(?i)(?:^|[/\\])skills[/\\]([a-z0-9][a-z0-9_-]{0,36})[/\\]SKILL\.md\Z')
_PATCH_FILE = re.compile(r'^\*\*\* (?:Add|Update|Delete) File:\s*(.+?)\s*$', re.M)
_READ_CMDS = frozenset(('cat', 'head', 'tail', 'less', 'more', 'nl', 'type', 'get-content', 'gc', 'sed'))
_REDIRECT_OUT = re.compile(r'(?<!2)>(?!&)')
_GAP = timedelta(minutes=10)


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _array(value):
    return value if isinstance(value, list) else ()


def _identity(value):
    if type(value) not in (str, int):
        return None
    s = str(value)
    if not s or len(s) > 512:
        return None
    return hashlib.sha256(s.encode('utf-8', 'surrogatepass')).digest()[:16]


def _choice(value, known):
    return value if isinstance(value, str) and value in known else None


def _milliseconds(delta):
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def _duration(value):
    return value if type(value) is int and 0 < value < 3_600_000 else 0


def _count(value):
    return value if type(value) is int and 0 <= value <= 10_000_000 else None


_MODEL_ID = re.compile(
    r'(?:claude|gpt|o[134]|codex|gemini|deepseek|qwen|llama|mistral|kimi|glm|minimax)[a-z0-9._-]{1,56}\Z'
)
_MODEL_SECRET = re.compile(r'(?:^|[_.-])(?:sk|ghp|gho|ghu|ghs|ghr|secret|token|password|apikey|api-key)(?:[_.-]|$)')


def valid_model_id(value):
    """Allow known models and sanitized vendor-prefixed IDs; reject paths, secrets and <synthetic>."""
    if not isinstance(value, str) or not value or len(value) > 64 or value == '<synthetic>':
        return False
    if value in MODELS:
        return True
    if any(ch in value for ch in '/\\: \t\r\n'):
        return False
    return _MODEL_ID.fullmatch(value) is not None and _MODEL_SECRET.search(value) is None


def _model(value):
    return value if valid_model_id(value) else None


def _command_segments(line):
    """Recognize simple top-level shell lists. Fail closed on compound shell code."""
    word, words, segments = [], [], []
    quote = None
    escaped = False

    def finish_word():
        if word:
            words.append(''.join(word))
            word.clear()

    for char in line:
        if escaped:
            word.extend(('\\', char))  # Avoid turning an escaped executable into a known one.
            escaped = False
        elif quote:
            if char == quote:
                quote = None
            elif char in ('\\', chr(96)) and quote == '"':
                escaped = True
            else:
                word.append(char)
        elif char in ('"', "'"):
            quote = char
        elif char in ('\\', chr(96)):
            escaped = True
        elif char in '({)}':
            return ()
        elif char == '&' and word and word[-1] in '><':
            word.append(char)  # Stream redirection, e.g. 2>&1, is not a chained command.
        elif char in ';|&':
            finish_word()
            if words:
                segments.append(tuple(words))
                words.clear()
        elif char.isspace():
            finish_word()
        elif char == '#' and not word:
            break
        else:
            word.append(char)
    if quote or escaped:
        return ()
    finish_word()
    if words:
        segments.append(tuple(words))
    return segments


def _exec_index(words):
    i = 0
    while i < len(words):
        word = words[i]
        if _ASSIGN.match(word) or word in ('env', 'command', '&'):
            i += 1
        elif word == 'sudo':
            i += 1
            while i < len(words):
                option = words[i]
                if option in ('-u', '-g'):
                    i += 2
                elif option in ('-n', '-H', '-E', '--'):
                    i += 1
                else:
                    break
        elif word == 'timeout' and i + 1 < len(words) and re.fullmatch(r'\d+(?:\.\d+)?[smhd]?', words[i + 1]):
            i += 2
        else:
            break
    return i


def _command_label(words):
    i = _exec_index(words)
    if i >= len(words):
        return 'other'
    name = words[i].lower()
    executable = name[:-4] if name.endswith('.exe') else name
    # Return the constant, never the input token, even if it equals an allowlisted label.
    label = _COMMANDS.get(executable, 'other')
    sub = words[i + 1].lower() if i + 1 < len(words) else ''
    if sub in _SUBCOMMANDS.get(label, ()):
        return f'{label} {sub}'
    return label


def shell_labels(command):
    if not isinstance(command, str) or not command:
        return ()
    line = re.split(r'[\r\n]', command[:8192], maxsplit=1)[0].strip()
    if not line:
        return ()
    segs = _command_segments(line)
    return tuple(_command_label(words) for words in segs) or ('other',)


def _skill_from_path(path):
    if not isinstance(path, str) or not path or len(path) > 1024:
        return None
    m = _SKILL_PATH.search(path.strip().strip('"\''))
    return m.group(1).lower() if m else None


def _skill_from_shell(command):
    if not isinstance(command, str) or not command:
        return None
    line = re.split(r'[\r\n]', command[:8192], maxsplit=1)[0].strip()
    if not line or _REDIRECT_OUT.search(line):
        return None
    for words in _command_segments(line):
        i = _exec_index(words)
        if i >= len(words):
            continue
        exe = words[i].lower()
        if exe.endswith('.exe'):
            exe = exe[:-4]
        if exe not in _READ_CMDS:
            continue
        if exe == 'sed' and any(w == '-i' or w.startswith(('-i', '--in-place')) for w in words[i + 1:]):
            continue
        for token in words[i + 1:]:
            label = _skill_from_path(token) or ('=' in token and _skill_from_path(token.split('=', 1)[1]))
            if label:
                return label
    return None


def _args(tool):
    value = tool.get('args', tool.get('arguments', tool.get('input')))
    if isinstance(value, dict):
        return value
    if not isinstance(value, str) or len(value) > 8_000_000 or not value.lstrip().startswith('{'):
        return {}
    try:
        return _mapping(json.loads(value))
    except (ValueError, RecursionError):
        return {}


def patch_lines(value):
    """Read Codex's patch envelope, counting changed lines but storing no paths/content."""
    if not isinstance(value, str) or len(value) > 8_000_000:
        return (0, 0, 0)
    lines = iter(value.strip('\r\n').splitlines())
    if next(lines, None) != '*** Begin Patch':
        return (0, 0, 0)
    added = removed = creates = 0
    mode = None
    for line in lines:
        if line == '*** End Patch':
            return (added, removed, creates) if next(lines, None) is None else (0, 0, 0)
        if line.startswith('*** Add File: '):
            creates += 1
            mode = 'add'
        elif line.startswith('*** Update File: '):
            mode = 'update'
        elif line.startswith('*** Delete File: '):
            mode = 'delete'
        elif line.startswith('+') and mode in ('add', 'update'):
            added += 1
        elif line.startswith('-') and mode == 'update':
            removed += 1
        elif mode == 'update' and (line.startswith((' ', '@@', '*** Move to: ')) or
                                   line == '*** End of File'):
            continue
        else:
            return (0, 0, 0)
    return (0, 0, 0)


def _claude_diff(result):
    if result.get('type') == 'create':
        content = result.get('content')
        if isinstance(content, str) and len(content) <= 8_000_000:
            return (len(content.splitlines()), 0, 1)
        return (0, 0, 1)
    changes = Counter(line[:1] for chunk in _array(result.get('structuredPatch'))
                      for line in _array(_mapping(chunk).get('lines')) if isinstance(line, str))
    return (changes['+'], changes['-'], 0)


def _explicit_diff(result):
    """Antigravity payloads: accept explicit success + deltas only, no text guessing."""
    if result.get('success') is not True:
        return (0, 0, 0)
    return tuple(_count(result.get(key, 0)) or 0
                 for key in ('added_lines', 'removed_lines', 'new_files'))


def _images(value):
    return sum(isinstance(block, dict) and block.get('type') in ('image', 'input_image') for block in _array(value))


def category(name):
    if not isinstance(name, str):
        return 'Other'
    return TOOL_LABEL.get(name, 'MCP' if name.startswith(('mcp__', 'mcp_')) else 'Other')


class _Trace:
    def __init__(self):
        self.calls = {}
        self.responses = {}
        self.skill_reads = {}
        self.edited_skills = set()
        self.ag_aliases = {}
        self.ag_conflicts = set()
        self.ticks = set()
        self.stops = {}
        self.compactions = set()
        self.plans = False
        self.thinking = {}
        self.efforts = {}
        self.models = {}
        self.surfaces = set()
        self.images = {}
        self.children = set()

    def call(self, key, stamp, tool, source):
        if key is None:
            return
        name = tool.get('name')
        tool_group = category(name)
        args = _args(tool) if tool_group in ('Shell', 'Skill', 'Read', 'Edit', 'Write') else {}
        command = args.get('cmd', args.get('command', args.get('CommandLine')))
        cmds = shell_labels(command) if tool_group == 'Shell' else ()
        raw_patch = tool.get('input', args.get('patch')) if source == 'codex' and name == 'apply_patch' else None
        patch = patch_lines(raw_patch) if raw_patch is not None else (0, 0, 0)
        skill_label = args.get('skill', args.get('skill_name', args.get('SkillName')))
        skill = _identity(skill_label) if tool_group == 'Skill' and isinstance(skill_label, str) else None
        # A known Claude qualified skill is evidence of a plugin namespace, not of installation.
        plugin = (_identity(skill_label.split(':', 1)[0]) if skill is not None and source == 'claude'
                  and isinstance(skill_label, str) and re.fullmatch(r'[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+', skill_label)
                  else None)
        if tool_group in ('Edit', 'Write'):
            for field in ('file_path', 'Path', 'TargetFile', 'AbsolutePath', 'path'):
                edited = _skill_from_path(args.get(field))
                if edited:
                    self.edited_skills.add(edited)
            if isinstance(raw_patch, str) and len(raw_patch) <= 8_000_000:
                for m in _PATCH_FILE.finditer(raw_patch):
                    edited = _skill_from_path(m.group(1))
                    if edited:
                        self.edited_skills.add(edited)
        elif tool_group == 'Read':
            start_line = args.get('StartLine', args.get('offset'))
            if not (type(start_line) is int and start_line > 1):
                for field in ('file_path', 'Path', 'AbsolutePath', 'path'):
                    soft = _skill_from_path(args.get(field))
                    if soft:
                        prior_soft = self.skill_reads.get(key)
                        self.skill_reads[key] = soft if prior_soft in (None, soft) else ''
                        break
        elif tool_group == 'Shell':
            soft = _skill_from_shell(command)
            if soft:
                prior_soft = self.skill_reads.get(key)
                self.skill_reads[key] = soft if prior_soft in (None, soft) else ''
        current = (stamp, tool_group, name == 'Bash', cmds, patch, skill, plugin, name == 'CronCreate')
        prior = self.calls.get(key)
        if prior is None:
            self.calls[key] = current
        else:
            # Mirror rows with the same tool call ID count once. Preserve recognised richer fields.
            merged = prior[4]
            if merged is not None:
                if any(merged) and any(patch) and merged != patch:
                    merged = None  # Conflicting same-ID patch shapes cannot establish lines.
                elif any(patch):
                    merged = patch
            self.calls[key] = (min(stamp, prior[0]), prior[1] if tool_group == 'Other' else tool_group,
                               prior[2] or current[2], max((prior[3], cmds), key=len),
                               merged, prior[5] or skill, prior[6] or plugin, prior[7] or current[7])
        # Do not keep a separate timestamp tick as well; the canonical call time is used later.


def _mark(trace, stamp, model=None, model_key=None, effort=None, effort_key=None, surface=None):
    if _model(model):
        trace.models.setdefault(model_key or stamp, model)
    if _choice(effort, EFFORTS):
        trace.efforts.setdefault(effort_key or stamp, effort)
    if isinstance(surface, str) and surface.lower() in SURFACE_ALIASES:
        trace.surfaces.add(SURFACE_ALIASES[surface.lower()])


class SignalNative:
    """Feed streamed native records once. Internal keys never serialize into stats."""
    def __init__(self, year):
        self.year = year
        self.traces = {}
        self.children = defaultdict(set)
        self.input_by_session = Counter()
        from pricing import SignalPrice
        self.price = SignalPrice(year)
        from extra_metrics import Probe
        self.atlas_probe = Probe()

    def feed(self, src, sid, stamp, row, payload):
        if src not in SOURCES:
            return
        if src == 'claude' and row.get('isCompactSummary'):
            return
        self.price.feed(src, sid, stamp, row, payload)
        self.atlas_probe.feed(src, sid, stamp, row, self.year)
        # Safe Codex surface metadata may precede the UTC cohort or lack a
        # timestamp; it is only surfaced if this session later has a canonical prompt.
        is_meta = src == 'codex' and row.get('type') == 'session_meta'
        if not is_meta and (stamp is None or stamp.year != self.year):
            return
        key = (src, sid)
        trace = self.traces.get(key)
        if trace is None:
            trace = self.traces[key] = _Trace()
        if src == 'claude':
            self._claude(trace, stamp, row)
        elif src == 'codex':
            self._codex(trace, stamp, row, payload)
        else:
            self._antigravity(trace, stamp, row)

    def child(self, stamp, sid, payload):
        # Codex child traces are not scanned into the parent activity totals.
        parent = payload.get('parent_thread_id')
        source = _mapping(payload.get('source'))
        sub = _mapping(source.get('subagent', source.get('sub_agent')))
        if not parent:
            parent = _mapping(sub.get('thread_spawn')).get('parent_thread_id')
        # Some Codex child metadata lacks the record timestamp; do not impute it.
        child = _identity(sid)
        if (stamp and stamp.year == self.year and isinstance(parent, str) and parent and parent != sid
                and child is not None):
            self.children[parent].add(child)

    def _claude(self, trace, stamp, row):
        kind = row.get('type')
        rkey = _identity(row.get('uuid')) or stamp
        message = _mapping(row.get('message'))
        content = message.get('content')
        mid = _identity(message.get('id')) or rkey
        _mark(trace, stamp, surface=row.get('entrypoint', row.get('surface')))
        if row.get('permissionMode') == 'plan':
            trace.plans = True
        if kind == 'assistant':
            # Timestamp of visible response, not the content/timestamp of hidden reasoning.
            if isinstance(content, str) and content.strip() or any(
                    _mapping(b).get('type') == 'text' for b in _array(content)):
                trace.ticks.add(stamp)
            duration = _duration(row.get('thinkingDurationMs', message.get('thinkingDurationMs')))
            if duration:
                trace.thinking[mid] = max(duration, trace.thinking.get(mid, 0))
            _mark(trace, stamp, message.get('model'), mid,
                  row.get('effort', message.get('effort')), mid)
            for block in _array(content):
                if _mapping(block).get('type') != 'tool_use':
                    continue
                if not block.get('id'):
                    continue  # Match the canonical call-ID gate (including numeric zero).
                trace.call(_identity(block['id']), stamp, block, 'claude')
                if block.get('name') == 'ExitPlanMode':
                    trace.plans = True
        elif kind == 'system' and row.get('subtype') == 'compact_boundary':
            trace.compactions.add(rkey)
        elif kind == 'user':
            blocks = _array(content)
            preview = content if isinstance(content, str) else next((
                block['text'] for block in blocks if _mapping(block).get('type') == 'text' and
                isinstance(block.get('text'), str)), '')
            if preview.lstrip().startswith('[Request interrupted'):
                trace.stops[rkey] = stamp
            if (n := _images(blocks)):
                trace.images[stamp] = max(n, trace.images.get(stamp, 0))
            tool_results = [b for b in blocks if _mapping(b).get('type') == 'tool_result']
            for block in tool_results:
                key = _identity(block.get('tool_use_id'))
                if key is None:
                    continue
                result = _mapping(row.get('toolUseResult')) if len(tool_results) == 1 else {}
                edited = _skill_from_path(result.get('filePath'))
                if edited:
                    trace.edited_skills.add(edited)
                ok = block.get('is_error', False) is False
                item = (_claude_diff(result) if ok else (0, 0, 0),
                        _identity(result.get('id', result.get('jobId'))) if ok else None, ok)
                _response(trace, key, item)
                trace.ticks.add(stamp)

    def _codex(self, trace, stamp, row, p):
        kind, ptype = row.get('type'), p.get('type')
        if kind == 'session_meta':
            for field in ('source', 'originator', 'entrypoint'):
                _mark(trace, stamp, surface=p.get(field))
        elif kind == 'turn_context':
            settings = _mapping(_mapping(p.get('collaboration_mode')).get('settings'))
            turn_id = _identity(p.get('turn_id')) or stamp
            _mark(trace, stamp, p.get('model', settings.get('model')), turn_id,
                  p.get('effort', p.get('reasoning_effort', settings.get('reasoning_effort'))), turn_id)
            mode = _mapping(p.get('collaboration_mode')).get('mode')
            trace.plans |= mode == 'plan'
        elif kind == 'compacted':
            trace.compactions.add(stamp)
        elif kind == 'response_item':
            key = _identity(p.get('call_id') or None)
            if ptype in ('function_call', 'custom_tool_call'):
                trace.call(key, stamp, p, 'codex')
            elif ptype in ('function_call_output', 'custom_tool_call_output'):
                out = p.get('output')
                code = _mapping(out).get('exit_code')
                if isinstance(out, dict):
                    out = out.get('output')
                readable = isinstance(out, str) and len(out) <= 8_000_000
                failed = (type(code) is int and code != 0) or (readable and _TOOL_FAILURE.search(out) is not None)
                if failed:
                    _response(trace, key, ((0, 0, 0), None, False))
                elif readable and (code is None or type(code) is int and code == 0) and _TOOL_RESPONSE.search(out):
                    _response(trace, key, ((0, 0, 0), None, True))
                trace.ticks.add(stamp)
            elif ptype == 'message' and p.get('role') == 'assistant':
                if p.get('phase') == 'final_answer':
                    trace.ticks.add(stamp)
            elif ptype == 'message' and p.get('role') == 'user':
                if (n := _images(p.get('content'))):
                    trace.images[stamp] = max(n, trace.images.get(stamp, 0))
        elif kind == 'event_msg':
            if ptype == 'projected_child':
                child = _identity(p.get('child_id'))
                if child is not None:
                    trace.children.add(child)
            elif ptype == 'turn_aborted':
                trace.stops[_identity(p.get('turn_id')) or stamp] = stamp
            elif ptype in ('agent_message', 'exec_command_end', 'task_complete'):
                trace.ticks.add(stamp)
            elif ptype == 'user_message':
                n = max(len(_array(p.get('images'))), len(_array(p.get('local_images'))))
                if n:
                    trace.images[stamp] = max(n, trace.images.get(stamp, 0))

    def _antigravity(self, trace, stamp, row):
        kind, origin = row.get('type'), row.get('source')
        _mark(trace, stamp, surface=row.get('entrypoint', row.get('surface')))
        if kind == 'PLANNER_RESPONSE' and origin == 'MODEL':
            step = _identity(row.get('step_index'))
            _mark(trace, stamp, row.get('model'), step or stamp)
            trace.ticks.add(stamp)
            if step is None:
                return
            for index, tool in enumerate(_array(row.get('tool_calls'))):
                if not isinstance(tool, dict):
                    continue
                # Legacy and additional tool totals share step/index identity.
                # A call ID is only an optional alias for linking a structured result.
                key = (step, index)
                alias = _identity(tool.get('id', tool.get('call_id')))
                trace.call(key, stamp, tool, 'antigravity')
                if alias is not None:
                    mapped = trace.ag_aliases.setdefault(alias, key)
                    if mapped != key:
                        trace.ag_conflicts.add(alias)
                        _response(trace, mapped, ((0, 0, 0), None, False))
                        _response(trace, key, ((0, 0, 0), None, False))
                    elif alias in trace.responses:
                        _response(trace, key, trace.responses.pop(alias))
                result = _mapping(tool.get('result'))
                if type(result.get('success')) is bool:
                    _response(trace, key, (_explicit_diff(result), None, result['success']))
        elif kind == 'TOOL_RESULT' and origin == 'TOOL':
            alias = _identity(row.get('call_id'))
            result = _mapping(row.get('result'))
            if alias is not None and alias not in trace.ag_conflicts and type(result.get('success')) is bool:
                key = trace.ag_aliases.get(alias, alias)
                _response(trace, key, (_explicit_diff(result), None, result['success']))
                trace.ticks.add(stamp)
        elif kind == 'USER_INPUT' and origin == 'USER_EXPLICIT':
            n = max(_images(row.get('content')), sum(
                isinstance(_mapping(item).get('mime_type'), str) and item['mime_type'].lower() in
                ('image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/heic')
                for item in _array(row.get('attachments'))))
            if n:
                trace.images[stamp] = max(n, trace.images.get(stamp, 0))

    def result(self, prompts, zone):
        per_counts = {src: Counter() for src in SOURCES}
        per_groups = {src: defaultdict(Counter) for src in SOURCES}
        unique = {src: defaultdict(set) for src in SOURCES}
        daily_tools, session_tools = Counter(), Counter()
        for (src, sid), trace in self.traces.items():
            stamps = sorted(set(prompts.get((src, sid), ())))
            if not stamps:
                continue  # Additive observations cover foreground sessions with a canonical human turn.
            c, g, u = per_counts[src], per_groups[src], unique[src]
            ticks = set(trace.ticks)
            calls_at = Counter()
            # Cumulative usage is deduped by the existing collector before this join.
            c['observed_input'] += self.input_by_session[src, sid]
            c['tools'] += len(trace.calls)
            launches = 0
            c['interrupts'] += len(trace.stops)
            c['compactions'] += len(trace.compactions)
            c['plans'] += int(trace.plans)
            c['think_ms'] += sum(trace.thinking.values())
            g['models'].update(trace.models.values())
            g['effort'].update(trace.efforts.values())
            g['surfaces'].update(trace.surfaces)
            c['images'] += _linked_images(trace.images, stamps, src)
            for key, (stamp, group, bash, cmds, patch, skill, plugin, schedule) in trace.calls.items():
                calls_at[stamp] += 1
                day = stamp.astimezone(zone).date()
                daily_tools[day] += 1
                session_tools[src, sid, day] += 1
                g['categories'][group] += 1
                g['commands'].update(cmds)
                c['bash'] += int(bash)
                launches += int(group == 'Subagent')
                if skill:
                    u['skills'].add(skill)
                    c['skill_runs'] += 1
                else:
                    soft = trace.skill_reads.get(key)
                    if soft and soft not in trace.edited_skills and (key not in trace.responses or trace.responses[key][2]):
                        u['skills'].add(_identity(soft))
                        c['skill_runs'] += 1
                if plugin:
                    u['plugins'].add(plugin)
                diff, creation_id, ok = trace.responses.get(key, ((0, 0, 0), None, False))
                if schedule and creation_id and ok:
                    u['scheduled'].add(creation_id)
                if group in ('Edit', 'Write') and ok:
                    vals = patch if src == 'codex' else diff
                    for name, value in zip(('added', 'removed', 'new_files'), vals or ()):
                        c[name] += value
            # A copied child rollout and the corresponding parent spawn call may describe
            # the same launch. Count the conservative lower bound, never their sum.
            c['subagents'] += max(launches, len(set(self.children.get(sid, ())) | trace.children) if src == 'codex' else 0)
            max_calls, work, longest = _timing(stamps, calls_at, ticks, trace.stops.values())
            c['autopilot'] = max(c['autopilot'], max_calls)
            c['work_ms'] += work
            c['longest_turn_ms'] = max(c['longest_turn_ms'], longest)
            c['longest_session_ms'] = max(c['longest_session_ms'], work)
            if trace.calls and (len(trace.calls), work) > (c['wild_tools'], c['wild_ms']):
                c['wild_tools'] = len(trace.calls)
                c['wild_ms'] = work

        per_agent = {}
        for src in SOURCES:
            counts = {k: v for k, v in per_counts[src].items() if v}
            counts.update({k:len(v) for k,v in unique[src].items() if v})
            counts.update({k:dict(sorted(v.items())) for k,v in per_groups[src].items() if v})
            per_agent[src] = counts
        return per_agent, daily_tools, session_tools


def _response(trace, key, item):
    if key is None:
        return
    prior = trace.responses.get(key)
    if prior is None:
        trace.responses[key] = item
        return
    old_diff, old_id, old_ok = prior
    diff, result_id, ok = item
    conflict = ((any(old_diff) and any(diff) and old_diff != diff) or
                (old_id is not None and result_id is not None and old_id != result_id))
    # A recorded failure or contradictory result takes precedence over success.
    trace.responses[key] = ((0, 0, 0), None, False) if conflict or not (old_ok and ok) else (
        diff if any(diff) else old_diff, result_id or old_id, True)


def _linked_images(images, stamps, src):
    """Compare mirrors at the same/nearby canonical human turn, rather than adding them."""
    counts = Counter()
    for pos, n in images.items():
        i = bisect_left(stamps, pos)
        if i < len(stamps) and stamps[i] == pos:
            counts[pos] = max(counts[pos], n)
        elif src == 'codex':
            nearby = [cand for cand in stamps[max(0, i - 1):i + 1]
                      if abs((cand - pos).total_seconds()) <= 5]
            if len(nearby) == 1:
                counts[nearby[0]] = max(counts[nearby[0]], n)
    return sum(counts.values())


def _timing(stamps, calls_at, ticks, stop_times):
    """Do not bridge user turns, long gaps, timestamp ties or explicit stops."""
    stops = set(stop_times)
    observed = sorted(ticks | calls_at.keys() | stops)
    i = 0
    longest_calls = longest = total = 0
    for j, prompt in enumerate(stamps):
        end = stamps[j+1] if j+1 < len(stamps) else None
        prev, count_calls, work = prompt, 0, 0
        while i < len(observed) and observed[i] <= prompt:
            i += 1  # Calls tied with a human timestamp may belong to either side.
        while i < len(observed) and (end is None or observed[i] < end):
            tick = observed[i]
            i += 1
            delta = tick - prev
            if delta <= _GAP:
                work += _milliseconds(delta)
            prev = tick
            if tick in stops:
                if end is not None:
                    longest_calls = max(longest_calls, count_calls)
                break
            count_calls += calls_at[tick]
        if end is not None:
            longest_calls = max(longest_calls, count_calls)
        longest = max(longest, work)
        total += work
    return longest_calls, total, longest
