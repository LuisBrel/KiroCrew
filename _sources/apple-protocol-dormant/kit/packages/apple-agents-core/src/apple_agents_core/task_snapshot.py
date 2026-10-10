"""Bounded hashes of proposed work and repository steering; not authorization."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
from .errors import PolicyViolationError
from .file_safety import bounded_bytes, contained

EXCLUDED = {'.git', '.local', '.apple-agents', '.venv', 'venv', 'node_modules', '.build',
            '__pycache__', '.pytest_cache', '.ruff_cache', 'deriveddata', 'dist',
            '.ssh', '.aws', '.azure', '.kube'}
SECRET_SUFFIXES = ('.p8', '.p12', '.pfx', '.pem', '.key', '.mobileprovision', '.env')
INSTRUCTION_NAMES = {'AGENTS.md', 'AGENTS.override.md', 'CLAUDE.md', 'CLAUDE.local.md',
                     '.cursorrules', '.mcp.json'}
CONTROL_DIRECTORIES = {'.agents', '.claude', '.codex', '.cursor'}
MAX_FILES = 5000
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024


def excluded(name: str) -> bool:
    value = name.casefold()
    return (value in EXCLUDED or value.endswith(('.xcresult', *SECRET_SUFFIXES))
            or (value.startswith('.env') and value != '.env.example')
            or value in {'.npmrc', '.netrc'})


def instruction(relative: Path) -> bool:
    """Include nested rules, skills, their support files and client configuration.

    Conservative coverage is intentional: it is not a prediction of which host
    will load a particular file. User/admin/global configuration is not traversed.
    """
    return (relative.name in INSTRUCTION_NAMES
            or any(part in CONTROL_DIRECTORIES for part in relative.parts))


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def snapshot(repo: Path, scopes: list[str]) -> dict:
    """Hash owned source and contained client controls without executing either.

    Contained instruction aliases are recorded and their target bytes are hashed.
    External, cyclic, secret-target and unreadable aliases fail closed. Ordinary
    owned-source symlinks still require separate review and are rejected.
    """
    repo = repo.resolve(strict=True)
    selected: dict[str, Path] = {}
    instructions: set[str] = set()
    links: dict[str, dict[str, str]] = {}
    visited: set[tuple[str, bool, bool]] = set()
    directory_count = 0

    def remember(path: Path, is_instruction: bool = False) -> None:
        relative = path.relative_to(repo).as_posix()
        if any(excluded(part) for part in path.relative_to(repo).parts):
            return
        contained(repo, relative, existing=True)
        selected[relative] = path
        if is_instruction:
            instructions.add(relative)
        if len(selected) + len(links) > MAX_FILES:
            raise PolicyViolationError('TASK_SNAPSHOT_LIMIT', 'Split the task: too many source, steering or alias files')

    def follow_control(path: Path, ancestors: frozenset[Path]) -> None:
        relative = path.relative_to(repo).as_posix()
        if len(ancestors) > 128:
            raise PolicyViolationError('TASK_SNAPSHOT_LIMIT', 'Client instruction alias depth exceeds its bound')
        try:
            link_text = os.readlink(path)
            target = path.resolve(strict=True)
            if not target.is_relative_to(repo):
                raise PolicyViolationError('STEERING_LINK_ESCAPE', 'Client instructions link outside the selected application root')
            target_relative = target.relative_to(repo)
            if any(excluded(part) for part in target_relative.parts):
                raise PolicyViolationError('STEERING_LINK_SECRET', 'Client instructions link into excluded runtime or credential material')
            if target in ancestors:
                raise PolicyViolationError('STEERING_LINK_CYCLE', 'Client instruction aliases form a traversal cycle')
            contained(repo, target_relative.as_posix(), existing=not target.is_dir())
        except (OSError, RuntimeError) as error:
            raise PolicyViolationError('STEERING_LINK_INVALID', 'Client instruction alias is missing, cyclic or unreadable') from error
        record = {'path': relative, 'target': target_relative.as_posix(), 'link_text': link_text}
        if relative in links and links[relative] != record:
            raise PolicyViolationError('STEERING_LINK_CHANGED', 'Client instruction alias changed during inspection')
        links[relative] = record
        if len(selected) + len(links) > MAX_FILES:
            raise PolicyViolationError('TASK_SNAPSHOT_LIMIT', 'Too many client instruction aliases')
        if target.is_dir():
            walk(target, True, True, ancestors)
        else:
            remember(target, True)

    def walk(directory: Path, all_files: bool, as_instruction: bool = False,
             ancestors: frozenset[Path] = frozenset()) -> None:
        nonlocal directory_count
        def unreadable(error: OSError) -> None:
            raise PolicyViolationError('TASK_SNAPSHOT_UNREADABLE', 'Source or steering directory could not be enumerated') from error
        for location, subdirs, files in os.walk(directory, followlinks=False, onerror=unreadable):
            current = Path(location)
            identity = (str(current), all_files, as_instruction)
            if identity in visited:
                subdirs[:] = []
                continue
            visited.add(identity)
            directory_count += 1
            if directory_count > MAX_FILES or len(current.relative_to(repo).parts) > 64:
                raise PolicyViolationError('TASK_SNAPSHOT_LIMIT', 'Repository traversal exceeds its bound')
            ancestry = ancestors | frozenset([current, *current.parents])
            kept = []
            for name in sorted(subdirs):
                if excluded(name):
                    continue
                child = current/name
                if child.is_symlink():
                    if as_instruction or instruction(child.relative_to(repo)):
                        follow_control(child, ancestry)
                    elif all_files:
                        raise PolicyViolationError('SCOPE_SYMLINK', 'Review linked source separately before scoping it')
                    continue
                kept.append(name)
            subdirs[:] = kept
            for name in sorted(files):
                if excluded(name):
                    continue
                path = current/name
                is_instruction = as_instruction or instruction(path.relative_to(repo))
                if all_files or is_instruction:
                    if path.is_symlink() and is_instruction:
                        follow_control(path, ancestry)
                    else:
                        remember(path, is_instruction)

    # Discover contained controls without reading out-of-scope home/admin state.
    walk(repo, False)
    states = []
    for scope in scopes:
        recursive = scope == '**' or scope.endswith('/**')
        prefix = '' if scope == '**' else scope[:-3] if recursive else scope
        path = repo if not prefix else contained(repo, prefix)
        if not path.exists():
            states.append({'scope': scope, 'state': 'missing'})
        elif path.is_dir():
            if not recursive:
                raise PolicyViolationError('SCOPE_DIRECTORY', 'Use an explicit /** suffix for a directory scope')
            states.append({'scope': scope, 'state': 'directory'})
            walk(path, True)
        else:
            if recursive:
                raise PolicyViolationError('SCOPE_DIRECTORY', 'A recursive scope must name a directory')
            states.append({'scope': scope, 'state': 'file'})
            remember(path)
    records = []
    total = 0
    for relative, path in sorted(selected.items()):
        data = bounded_bytes(repo, relative, MAX_FILE)
        total += len(data)
        if total > MAX_TOTAL:
            raise PolicyViolationError('TASK_SNAPSHOT_LIMIT', 'Split the task: source-byte budget exceeded')
        executable_mode = path.stat().st_mode & 0o111
        records.append({'path': relative, 'sha256': hashlib.sha256(data).hexdigest(),
                        'bytes': len(data), 'executable': bool(executable_mode),
                        'executable_mode': executable_mode,
                        'instruction': relative in instructions})
    for relative, record in links.items():
        path = repo/relative
        try:
            stable = (path.is_symlink() and os.readlink(path) == record['link_text']
                      and path.resolve(strict=True) == repo/record['target'])
        except (OSError, RuntimeError):
            stable = False
        if not stable:
            raise PolicyViolationError('STEERING_LINK_CHANGED', 'Client instruction alias changed during inspection')
    material = {'scopes': states, 'files': records,
                'instruction_links': [links[key] for key in sorted(links)]}
    return {**material, 'sha256': digest(material),
            'coverage': 'owned sources, contained repository instructions and client-control trees with contained aliases; generated and recognizable credential files excluded',
            'outside_coverage': 'user/admin/global settings, remote plugins, and arbitrary imports outside the selected source/control paths require separate review'}
