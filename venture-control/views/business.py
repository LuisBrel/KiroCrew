"""The person's Business folder, read for Venture's views (0.17.0).

Where it is: the work folder of the Venture chat folder that the workspace setup bound (the folder row whose
``workspace_key`` is ``venture``). Set it once in the dashboard; nothing else names it, and the views keep no
copy of business data: every answer is read again from the files (plain files first, D12).

Safety: the folder must be a plain folder (no link, junction or other redirect, on the folder itself or on
anything read below it), outside every code repository and outside this app's own folder. Reads are bounded in
count, depth and size. No answer carries a host path: every path is relative to the Business folder, with "/".
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Any, Iterator

LAYOUT_SCHEMA = "venture.workspace-layout.v1"
ROOT_KEY = "venture"
MAX_FILES = 4000
MAX_DEPTH = 8
MAX_JSON = 512 * 1024
MAX_TEXT = 256 * 1024
MAX_PROBLEMS = 200
MAX_LIST = 500
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
ISO_DATE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")
APP_ROOT = Path(__file__).resolve().parents[1]

NOT_SET_UP = ("The Venture chat folder is not set up yet. Open Workspace setup and apply the folder plan, then set "
              "the Venture folder's work folder to your Business folder.")
NO_WORK_FOLDER = ("The Venture chat folder has no work folder yet. In the dashboard, set the work folder of the "
                  "Venture folder to your Business folder, then refresh.")


class ViewError(ValueError):
    """A refusal written here for the owner. Its text never carries a host path."""

    status = "blocked"


class Unconfigured(ViewError):
    status = "unconfigured"


class Rejected(ViewError):
    """The browser asked for something these views never do (HTTP 400)."""

    status = "rejected"


def redirected(path: Path) -> bool:
    """True when the LAST component of ``path`` is a link, a junction or another redirect."""
    try:
        if path.is_symlink() or path.is_junction():
            return True
        real = os.path.realpath(path)
        parent = os.path.realpath(path.parent)
    except (OSError, ValueError):
        return True
    return os.path.normcase(real) != os.path.normcase(os.path.join(parent, path.name))


def within(child: Path, parent: Path) -> bool:
    c = os.path.normcase(os.path.abspath(child))
    p = os.path.normcase(os.path.abspath(parent)).rstrip("\\/")
    return c == p or c.startswith(p + os.sep)


def check_root(path: Path) -> Path:
    """The Business folder, checked; a ViewError names what is wrong without naming the path."""
    if not path.is_absolute():
        raise Unconfigured(NO_WORK_FOLDER)
    if not path.is_dir() or redirected(path):
        raise ViewError("The Venture folder's work folder is missing, or it is a link rather than a plain folder.")
    if within(path, APP_ROOT) or within(APP_ROOT, path):
        raise ViewError("The work folder is this app's own folder or holds it; point it to your Business folder.")
    probe = path
    while True:
        if (probe / ".git").exists():
            raise ViewError("The Business folder is inside a code repository. Move it out: prices, contracts and "
                            "client data never go into a repository.")
        if probe.parent == probe:
            break
        probe = probe.parent
    return path


def root_from_rows(rows: Any) -> Path:
    """The Business folder from the dashboard's own folder rows (Core's folder service)."""
    if not isinstance(rows, list):
        raise ViewError("The dashboard's folder list could not be read.")
    bound = [row for row in rows if isinstance(row, dict) and row.get("workspace_key") == ROOT_KEY
             and row.get("workspace_schema") == LAYOUT_SCHEMA]
    if not bound:
        raise Unconfigured(NOT_SET_UP)
    if len(bound) > 1:
        raise ViewError("More than one folder claims to be the Venture folder; fix the folder setup first.")
    value = bound[0].get("project_dir", "")
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise Unconfigured(NO_WORK_FOLDER)
    return check_root(Path(value.strip()))


def day(value: Any) -> date | None:
    """A YYYY-MM-DD date (a longer ISO time keeps its date part); anything else is None."""
    if not isinstance(value, str):
        return None
    m = ISO_DATE.match(value.strip())
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def short(value: Any, cap: int = 300) -> str | None:
    if not isinstance(value, str):
        return None
    clean = "".join(c if ord(c) >= 32 else " " for c in value).strip()
    return clean[:cap] if clean else None


def number(value: Any) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if value == value and abs(value) < 1e15 else None


class Reader:
    """Bounded, redirect-free reads below one Business folder. Problems are collected, not raised."""

    def __init__(self, root: Path):
        self.root = root
        self.problems: list[dict[str, str]] = []
        self.files = 0
        self.truncated = False

    def problem(self, rel: str, text: str) -> None:
        if len(self.problems) < MAX_PROBLEMS:
            self.problems.append({"file": rel, "problem": text})

    def path(self, rel: str) -> Path | None:
        """``root/rel`` when every component exists and is plain; None when absent or redirected."""
        if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or rel.startswith("/"):
            return None
        path = self.root
        for part in rel.split("/"):
            if part in ("", ".", ".."):
                return None
            path = path / part
            if not (path.exists() or path.is_symlink()):
                return None
            if redirected(path):
                self.problem(rel, "a link or junction; not read")
                return None
        return path

    def entries(self, rel: str, *, dirs: bool, suffix: str = "") -> list[str]:
        """Names of the plain sub-folders (dirs=True) or files with ``suffix`` in ``rel`` ("" is the root)."""
        folder = self.root if rel == "" else self.path(rel)
        if folder is None or not folder.is_dir():
            return []
        names = []
        try:
            with os.scandir(folder) as scan:
                for entry in scan:
                    if len(names) >= MAX_LIST:
                        self.truncated = True
                        break
                    name = entry.name
                    if name.startswith(".") or (suffix and not name.endswith(suffix)):
                        continue
                    full = Path(entry.path)
                    if redirected(full):
                        self.problem((rel + "/" if rel else "") + name, "a link or junction; not read")
                        continue
                    if dirs and full.is_dir() or not dirs and full.is_file():
                        names.append(name)
        except OSError:
            self.problem(rel or ".", "this folder could not be listed")
        return sorted(names)

    def walk(self, rel: str, suffix: str, skip: frozenset[str], depth: int = 0) -> Iterator[str]:
        if depth > MAX_DEPTH:
            return
        for name in self.entries(rel, dirs=False, suffix=suffix):
            yield (rel + "/" if rel else "") + name
        for name in self.entries(rel, dirs=True):
            if name in skip:
                continue
            yield from self.walk((rel + "/" if rel else "") + name, suffix, skip, depth + 1)

    def raw(self, rel: str, cap: int) -> bytes | None:
        path = self.path(rel)
        if path is None or not path.is_file():
            return None
        if self.files >= MAX_FILES:
            self.truncated = True
            return None
        self.files += 1
        try:
            with path.open("rb") as stream:
                data = stream.read(cap + 1)
        except OSError:
            self.problem(rel, "could not be read")
            return None
        if len(data) > cap:
            self.problem(rel, "too large for this view; not read")
            return None
        return data

    def text(self, rel: str, cap: int = MAX_TEXT) -> str | None:
        data = self.raw(rel, cap)
        if data is None:
            return None
        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            self.problem(rel, "not UTF-8 text; not read")
            return None

    def record(self, rel: str) -> dict[str, Any] | None:
        """A filled record (the template's data object). A blank template copy is reported, not read."""
        body = self.text(rel, MAX_JSON)
        if body is None:
            return None
        try:
            value = json.loads(body)
        except (ValueError, RecursionError):
            self.problem(rel, "not valid JSON")
            return None
        if not isinstance(value, dict):
            self.problem(rel, "not a JSON object")
            return None
        if "template" in value and "data" in value:
            self.problem(rel, "a blank template copy; a filled record holds the template's data object only")
            return None
        return value

    def rows(self, value: Any, key: str, rel: str) -> list[dict[str, Any]]:
        rows = value.get(key) if isinstance(value, dict) else None
        if rows is None:
            return []
        if not isinstance(rows, list):
            self.problem(rel, key + " is not a list")
            return []
        if len(rows) > MAX_LIST:
            self.truncated = True
        return [row for row in rows[:MAX_LIST] if isinstance(row, dict)]
