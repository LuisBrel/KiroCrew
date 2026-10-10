"""Skills browser: list, read and (for Luis's own text/config) edit skill files.

Edit policy, in order (first match wins):
  vendor-skills/**          read-only: an upstream refresh overwrites vendor text
  github-public-skills/**   read-only: an upstream refresh overwrites public skills
  */tests/** or fixtures    read-only: test files define what the tests check
  not .md/.yaml/.yml/.json  read-only: code and data change in a reviewed change
  skills/**                 editable, with the checks in ``validate``
Never listed: state/ (private), __pycache__, dot-files, symlinks.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from .core import (EDIT_EXT, READ_CAP, PanelError, clean_rel, encode_text, resolve_inside,
                   sha256_bytes, unified_diff)

ROOTS = {"skills": "own", "vendor-skills": "vendor", "github-public-skills": "public", "setup": "shared"}
SKIP_DIRS = {"__pycache__", ".pytest_cache", "state", "node_modules", ".git", ".venv"}
TEXT_EXT = EDIT_EXT | {".py", ".txt", ".toml", ".cfg", ".ini", ".sh", ".js", ".mjs", ".ts", ".csv", ".jsonl",
                       ".html", ".css", ".xml", ".sha256", ".lock", ".rst", ".tsv", ".example", ""}
CAP_SKILL_MD = 32 * 1024
CAP_DEFAULT = 256 * 1024
KNOWN_CAPS = {"vendor-skills/ego-browser/SKILL.md": 8 * 1024}   # tests/test_ego_browser.py: router <= 8 KiB
REGISTRY_STATUSES = {"enabled", "candidate", "manual", "unavailable", "disabled"}
REASON = {
    "vendor": "Vendor skill: an upstream refresh would overwrite your edit.",
    "public": "Public skill from GitHub: an upstream refresh would overwrite your edit.",
    "shared": "Shared app-kit skill: a byte-identical copy of the canonical one, kept in step by a drift test.",
    "tests": "Test file: it defines what the tests check.",
    "code": "Code file: change code in a reviewed change, not from the panel.",
    "other": "Only .md, .yaml and .json files are editable here.",
    "conductor": "The conductor's own rules, posting guard included: change them in a reviewed change, so the conductor cannot loosen them through skill.save.",
}
CONDUCTOR_SKILL = "personal-crew"   # skills/personal-crew: personal-crew-conductor's own SKILL.md
CODE_EXT = {".py", ".sh", ".js", ".mjs", ".ts", ".ps1", ".rb"}
_FM = re.compile(r"^---\n(.*?)\n---[ \t]*(?:\n|$)", re.S)


def policy(parts: tuple[str, ...]) -> tuple[bool, str]:
    kind = ROOTS.get(parts[0])
    if kind is None:
        return False, "Outside the skill folders."
    if kind != "own":
        return False, REASON[kind]
    if len(parts) > 1 and parts[1] == CONDUCTOR_SKILL:
        return False, REASON["conductor"]
    if any(p in ("tests", "fixtures") for p in parts[1:-1]):
        return False, REASON["tests"]
    ext = Path(parts[-1]).suffix.lower()
    if ext in CODE_EXT:
        return False, REASON["code"]
    if ext not in EDIT_EXT:
        return False, REASON["other"]
    if len(parts) < 3:
        return False, REASON["other"]
    return True, ""


def cap_for(rel: str) -> int:
    if rel in KNOWN_CAPS:
        return KNOWN_CAPS[rel]
    return CAP_SKILL_MD if rel.endswith("/SKILL.md") else CAP_DEFAULT


def _kind(name: str) -> str:
    ext = Path(name).suffix.lower()
    return {".md": "markdown", ".yaml": "yaml", ".yml": "yaml", ".json": "json"}.get(ext, "text")


def front_matter(text: str):
    m = _FM.match(text.replace("\r\n", "\n"))
    if not m:
        return None
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return "invalid"
    return data if isinstance(data, dict) else "invalid"


class Skills:
    def __init__(self, root: Path, journal):
        self.root = root
        self.journal = journal

    def _skill_dirs(self):
        for top, kind in ROOTS.items():
            base = self.root / top
            if not base.is_dir() or base.is_symlink():
                continue
            for d in sorted(base.iterdir(), key=lambda p: p.name.lower()):
                if d.is_dir() and not d.is_symlink() and not d.name.startswith((".", "_")):
                    yield top, kind, d

    def _walk(self, d: Path):
        out = []
        stack = [d]
        while stack:
            cur = stack.pop()
            try:
                entries = sorted(cur.iterdir(), key=lambda p: p.name.lower())
            except OSError:
                continue
            for e in entries:
                if e.name.startswith(".") or e.is_symlink():
                    continue
                if e.is_dir():
                    if e.name not in SKIP_DIRS:
                        stack.append(e)
                elif e.is_file():
                    out.append(e)
        return out

    def list(self) -> dict:
        skills = []
        for top, kind, d in self._skill_dirs():
            files = []
            for f in self._walk(d):
                rel = f.relative_to(self.root).as_posix()
                try:
                    parts = clean_rel(rel)
                except PanelError:
                    continue                         # a name the panel would refuse is not offered
                editable, reason = policy(parts)
                files.append({"path": rel, "size": f.stat().st_size, "editable": editable, "reason": reason})
            # SKILL.md first, then references, then the rest alphabetically
            files.sort(key=lambda x: (not x["path"].endswith("/SKILL.md"), "/references/" not in x["path"], x["path"].lower()))
            skills.append({"key": f"{top}/{d.name}", "name": d.name, "root": f"{top}/{d.name}", "kind": kind,
                           "editable": kind == "own", "reason": "" if kind == "own" else REASON[kind], "files": files})
        return {"skills": skills}

    def _target(self, rel) -> tuple[str, tuple[str, ...], Path]:
        parts = clean_rel(rel)
        if parts[0] not in ROOTS or len(parts) < 3:
            raise PanelError("bad_path", "Only files inside a skill folder can be opened here.", 403)
        if any(p in SKIP_DIRS for p in parts):
            raise PanelError("bad_path", "Private state and caches are not shown.", 403)
        path = resolve_inside(self.root, parts)
        return "/".join(parts), parts, path

    def read(self, rel) -> dict:
        rel, parts, path = self._target(rel)
        if not path.is_file():
            raise PanelError("not_found", f"{rel} does not exist.", 404)
        editable, reason = policy(parts)
        size = path.stat().st_size
        ext = Path(parts[-1]).suffix.lower()
        info = {"path": rel, "size": size, "editable": editable, "reason": reason, "cap": cap_for(rel),
                "modified": None}
        if size > READ_CAP or (ext not in TEXT_EXT and Path(parts[-1]).name not in ("LICENSE", "NOTICE", "Makefile")):
            return {**info, "kind": "binary", "content": "", "sha": None, "editable": False,
                    "reason": reason or "Not a text file."}
        data = path.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return {**info, "kind": "binary", "content": "", "sha": sha256_bytes(data), "editable": False, "reason": "Not UTF-8 text."}
        recs = self.journal.chain(rel)
        if recs:
            info["modified"] = recs[-1].get("time")
        return {**info, "kind": _kind(parts[-1]), "content": text, "sha": sha256_bytes(data)}

    # ----------------------------------------------------------- validation
    def validate(self, rel: str, old: str | None, new: str) -> tuple[list[dict], list[str], list[str]]:
        """(checks, errors, warnings) for saving ``new`` over ``old`` at ``rel``."""
        checks, errors, warnings = [], [], []

        def check(ok: bool, label: str, err: str | None = None):
            checks.append({"ok": ok, "label": label})
            if not ok:
                errors.append(err or label)

        size = len(new.encode("utf-8"))
        cap = cap_for(rel)
        check(size <= cap, f"Size {size} B within the {cap} B cap", f"The file would be {size} B; the cap is {cap} B.")
        check(bool(new.strip()), "Not empty", "The file would be empty.")
        name = rel.rsplit("/", 1)[-1]
        ext = Path(name).suffix.lower()
        if ext in (".yaml", ".yml"):
            try:
                parsed = yaml.safe_load(new)
                check(True, "YAML parses")
            except yaml.YAMLError as exc:
                mark = getattr(exc, "problem_mark", None)
                where = f" (line {mark.line + 1}, column {mark.column + 1})" if mark else ""
                check(False, "YAML parses", f"The YAML does not parse{where}: {getattr(exc, 'problem', None) or exc}")
                parsed = None
            if parsed is not None and old is not None:
                self._same_shape(yaml.safe_load(old), parsed, check)
            if parsed is not None and rel.endswith("briefing/config/source-registry.yaml"):
                self._registry_rules(parsed, check)
            if rel.startswith("skills/briefing/config/"):
                warnings.append("briefing's tests/test_source_registry.py checks interests.yaml and source-registry.yaml agree; run it after this change.")
        elif ext == ".json":
            try:
                parsed = json.loads(new)
                check(True, "JSON parses")
            except ValueError as exc:
                check(False, "JSON parses", f"The JSON does not parse: {exc}")
                parsed = None
            if parsed is not None and old is not None:
                try:
                    self._same_shape(json.loads(old), parsed, check)
                except ValueError:
                    pass
        if name == "SKILL.md":
            fm = front_matter(new)
            check(isinstance(fm, dict), "Front matter present and valid", "SKILL.md must start with a valid --- front matter block.")
            if isinstance(fm, dict):
                old_fm = front_matter(old or "")
                want = old_fm.get("name") if isinstance(old_fm, dict) else rel.split("/")[1]
                check(fm.get("name") == want, f"Front matter name is still '{want}'", f"The front matter name must stay '{want}'.")
                desc = fm.get("description")
                check(isinstance(desc, str) and bool(desc.strip()), "Front matter description is present",
                      "The front matter description must be non-empty text.")
        return checks, errors, warnings

    @staticmethod
    def _same_shape(old, new, check) -> None:
        if old is None:
            return
        check(type(new) is type(old), "Top-level type unchanged", f"The top level must stay a {type(old).__name__}.")
        if isinstance(old, dict) and isinstance(new, dict):
            gone = [k for k in old if k not in new]
            check(not gone, "Every top-level key is kept", "These top-level keys would be removed, and the skill reads them: " + ", ".join(map(str, gone)))

    @staticmethod
    def _registry_rules(reg, check) -> None:
        sources = reg.get("sources") if isinstance(reg, dict) else None
        ok = isinstance(sources, list) and all(isinstance(s, dict) for s in sources)
        check(ok, "Registry has a list of sources", "source-registry.yaml must keep a 'sources' list of entries.")
        if not ok:
            return
        bad = [str(s.get("id")) for s in sources if not s.get("id") or not s.get("category") or s.get("status") not in REGISTRY_STATUSES]
        check(not bad, "Every source has id, category and a known status",
              "These entries need an id, a category and a status of " + "/".join(sorted(REGISTRY_STATUSES)) + ": " + ", ".join(bad[:10]))
        ids = [s.get("id") for s in sources]
        dup = sorted({i for i in ids if ids.count(i) > 1 and i})
        check(not dup, "Source ids are unique", "Duplicate source ids: " + ", ".join(map(str, dup)))

    def _prepare(self, rel_in, content, base_sha):
        rel, parts, path = self._target(rel_in)
        editable, reason = policy(parts)
        if not editable:
            raise PanelError("read_only", reason, 403)
        if base_sha is not None and not isinstance(base_sha, str):
            raise PanelError("bad_sha", "base_sha must be text.")
        cur = path.read_bytes() if path.is_file() else None
        if cur is None:
            raise PanelError("not_found", f"{rel} does not exist; the panel edits existing files only.", 404)
        try:
            old = cur.decode("utf-8")
        except UnicodeDecodeError:
            raise PanelError("read_only", "That file is not UTF-8 text, so the panel does not edit it.", 403) from None
        new_b = encode_text(content)
        new = new_b.decode("utf-8")
        if "\r\n" in new and "\r\n" not in old:
            new = new.replace("\r\n", "\n")
        return rel, path, old, new, sha256_bytes(cur)

    def preview(self, rel_in, content, base_sha) -> dict:
        rel, path, old, new, cur_sha = self._prepare(rel_in, content, base_sha)
        checks, errors, warnings = self.validate(rel, old, new)
        if base_sha != cur_sha:
            errors.insert(0, "The file changed since you opened it. Reload it, then make your change again.")
        return {"path": rel, "changed": new != old, "diff": unified_diff(old, new, rel), "checks": checks, "errors": errors,
                "warnings": warnings, "size": len(new.encode("utf-8")), "cap": cap_for(rel)}

    def save(self, rel_in, content, base_sha) -> dict:
        rel, path, old, new, cur_sha = self._prepare(rel_in, content, base_sha)
        _, errors, _ = self.validate(rel, old, new)
        if errors:
            raise PanelError("invalid", "Not saved: " + " ".join(errors), 422)
        if new == old:
            raise PanelError("unchanged", "Nothing changed.", 409)
        rec = self.journal.write_file(rel, path, new.encode("utf-8"), expect_sha=base_sha, op="save")
        return {"ok": True, "sha": rec["new_sha"], "record": rec["id"]}
