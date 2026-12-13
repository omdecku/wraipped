"""Bounded local profile discovery. Only enumerate known transcript layouts."""
import os
import re
import stat
from pathlib import Path

LAYOUTS = {'claude': ('projects',), 'codex': ('sessions', 'archived_sessions'),
           'antigravity': ('brain',)}
CONTAINERS = {'profiles', 'accounts', 'homes', 'configs'}
AGENTS = re.compile(r'(?:^|[. _-])(claude|codex|antigravity|gemini)(?=$|[. _-]|[0-9])', re.I)


def entry_type(path, issues):
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        issues['unreadable_path'] += 1
        return None
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        issues['skipped_link'] += 1
        return None
    return info.st_mode


def directory(path, issues):
    return stat.S_ISDIR(entry_type(path, issues) or 0)


def children(path, issues):
    try:
        return sorted(path.iterdir())
    except OSError:
        issues['unreadable_directory'] += 1
        return []


def agent(name):
    match = AGENTS.search(name)
    if match:
        name = match[1].lower()
        return 'antigravity' if name == 'gemini' else name


def discover(home, env, issues, excluded, searched):
    """Check vendor folders, their siblings and named profile containers."""
    seen = set()

    def blocked(path):
        return path in excluded or any(parent in excluded for parent in path.parents)

    def visit(src, root, depth=0):
        if (src, root) in seen or blocked(root) or depth > 4:
            return
        seen.add((src, root))
        if not directory(root, issues):
            return
        native = any(directory(root / part, issues) for part in LAYOUTS[src])
        if native:
            yield src, root
        # Flat names are valid under a manager, but a live app home also
        # contains unrelated services with their own sessions directories.
        for child in children(root, issues):
            name = child.name.lower()
            if name in ('projects', 'sessions', 'archived_sessions', 'brain', 'computer-use') or child in excluded:
                continue
            if name.strip('.') in CONTAINERS:
                if directory(child, issues):
                    for profile in children(child, issues):
                        yield from visit(src, profile, depth+1)
            elif agent(name) == src or name.startswith(('profile-', 'account-')):
                yield from visit(src, child, depth+1)
            elif not native or name in ('work', 'personal', 'default', 'private'):
                if directory(child, issues):
                    if any(directory(child / part, issues) for part in LAYOUTS[src]):
                        yield from visit(src, child, depth+1)
                    else:
                        yield from visit(src, child / ('.' + src), depth+1)

    def identify(path):
        # Unbranded homes need two independent markers. Check file types only.
        named = agent(path.name)
        if named:
            return named
        if blocked(path) or not directory(path, issues):
            return None
        if directory(path/'projects', issues) and (
            stat.S_ISREG(entry_type(path/'history.jsonl', issues) or 0)
            or directory(path/'todos', issues) or directory(path/'file-history', issues)
        ):
            return 'claude'
        if (directory(path/'sessions', issues) or directory(path/'archived_sessions', issues)) and (
            stat.S_ISREG(entry_type(path/'session_index.jsonl', issues) or 0)
            or stat.S_ISREG(entry_type(path/'config.toml', issues) or 0)
            or (directory(path/'sessions', issues) and directory(path/'archived_sessions', issues))
        ):
            return 'codex'
        if directory(path/'brain', issues) and next(transcripts('antigravity', path, issues), None):
            return 'antigravity'

    bases = [home, home/'.config', home/'.local'/'share', home/'AppData'/'Local',
             home/'AppData'/'Roaming', home/'Library'/'Application Support']
    for name in ('XDG_CONFIG_HOME','XDG_DATA_HOME','APPDATA','LOCALAPPDATA'):
        if env.get(name) and Path(env[name]).is_absolute():
            bases.append(absolute(Path(env[name])))
    for src, name in [('claude','CLAUDE_CONFIG_DIR'), ('codex','CODEX_HOME')]:
        if env.get(name):
            root = absolute(Path(env[name]))
            yield src, root
            yield from visit(src, root)
    for base in dict.fromkeys(bases):
        if blocked(base) or not directory(base, issues):
            continue
        searched.append(str(base))
        for root in children(base, issues):
            src = identify(root)
            if src:
                yield from visit(src, root)
            elif root.name.lower().strip('.') in CONTAINERS and root not in excluded and directory(root, issues):
                for sub in children(root, issues):
                    src = identify(sub)
                    if src:
                        yield from visit(src, sub)
                    elif sub not in excluded and directory(sub, issues):
                        for child in children(sub, issues):
                            if agent(child.name):
                                yield from visit(agent(child.name), child)


def transcripts(src, root, issues):
    if not directory(root, issues):
        return
    if src == 'antigravity':
        brain = root if root.name == 'brain' else root/'brain'
        if not directory(brain, issues):
            return
        for session in children(brain, issues):
            logs = session/'.system_generated'/'logs'
            if not all(directory(p, issues) for p in (session, logs.parent, logs)):
                continue
            for name in ('transcript_full.jsonl', 'transcript.jsonl'):
                path = logs/name
                if stat.S_ISREG(entry_type(path, issues) or 0):
                    yield path
                    break
        return
    pending = [root / part for part in LAYOUTS[src]]
    while pending:
        folder = pending.pop()
        if not directory(folder, issues):
            continue
        for path in children(folder, issues):
            if src == 'claude' and path.name == 'subagents':
                continue
            mode = entry_type(path, issues) or 0
            if stat.S_ISDIR(mode):
                pending.append(path)
            elif stat.S_ISREG(mode) and path.suffix == '.jsonl':
                yield path


def absolute(path):
    return Path(os.path.abspath(path.expanduser()))


def inventory(args, issues):
    searched, coverage, files = [], [], {}
    excluded = {absolute(p) for p in args.exclude_home}
    roots = [] if args.no_defaults else list(discover(Path.home(), os.environ, issues, excluded, searched))
    for src in LAYOUTS:
        roots.extend((src, absolute(p)) for p in getattr(args, src+'_home'))
    for src, root in dict.fromkeys(roots):
        if root in excluded or any(p in excluded for p in root.parents):
            continue
        row = dict(source=src, root=str(root), files_found=0, files_parsed=0)
        if src == 'antigravity':
            row.update(surface=root.name, note='Explicit transcript records only; SQLite-only sessions not parsed.')
        for path in transcripts(src, root, issues):
            if (src, path) not in files:
                files[src, path] = row
                row['files_found'] += 1
        coverage.append(row)
    for path in dict.fromkeys(map(absolute, args.export)):
        row = dict(source='explicit export', root=str(path), files_found=int(path.is_file()), files_parsed=0)
        if row['files_found']:
            files['export', path] = row
        coverage.append(row)
    return files, coverage, searched
