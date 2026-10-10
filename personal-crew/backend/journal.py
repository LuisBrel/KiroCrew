"""Edit journal: every panel save keeps a backup and a record under data/edits/.

data/ is the folder a KiroCrew app update keeps (kiro_crew.apps.manager preserves
it across install/update), so after an update the panel can tell which of
Luis's edits the update replaced and offer Re-apply or Discard.

Layout:
  data/edits/journal.jsonl     one JSON record per line (append-only)
  data/edits/blobs/<sha>.txt   content-addressed copies of every version seen

A record: id, time, op, path, base_sha (file before; null when created),
new_sha (file after), app_version, target (the record an undo/reapply/discard
refers to).
"""
from __future__ import annotations

import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

from .core import (PanelError, assert_writable, atomic_write, clean_rel, lock_for, read_bytes_capped, resolve_inside, sha256_bytes,
                   unified_diff)

WRITE_OPS = {"save", "create", "reapply", "undo", "revert"}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Journal:
    def __init__(self, root: Path, app_version: str):
        self.root = root
        self.app_version = app_version
        self.dir = root / "data" / "edits"
        self.file = self.dir / "journal.jsonl"
        self.blobs = self.dir / "blobs"

    # ---------------------------------------------------------------- storage
    def put_blob(self, data: bytes) -> str:
        sha = sha256_bytes(data)
        p = self.blobs / (sha + ".txt")
        if not p.exists():
            atomic_write(self.root, p, data)
        return sha

    def get_blob(self, sha: str | None) -> bytes | None:
        if not sha or not all(c in "0123456789abcdef" for c in sha) or len(sha) != 64:
            return None
        p = self.blobs / (sha + ".txt")
        try:
            data = p.read_bytes()
        except FileNotFoundError:
            return None
        return data if sha256_bytes(data) == sha else None   # a tampered backup is ignored

    def records(self) -> list[dict]:
        try:
            raw = self.file.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        out = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue                       # a torn last line is skipped, never fatal
            if isinstance(rec, dict) and isinstance(rec.get("path"), str) and isinstance(rec.get("id"), str):
                try:
                    resolve_inside(self.root, clean_rel(rec["path"]))  # a hand-edited record never points outside
                except PanelError:
                    continue
                out.append(rec)
        return out

    def append(self, rec: dict) -> dict:
        rec = {"id": secrets.token_hex(8), "time": now_iso(), "app_version": self.app_version, **rec}
        self.dir.mkdir(parents=True, exist_ok=True)
        assert_writable(self.root, self.file)
        line = json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n"
        with lock_for(self.file):
            fd = os.open(self.file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                os.write(fd, line.encode("utf-8"))
                os.fsync(fd)
            finally:
                os.close(fd)
        return rec

    # ---------------------------------------------------------------- writes
    def write_file(self, rel: str, path: Path, new: bytes, *, expect_sha: str | None, op: str,
                   target: str | None = None) -> dict:
        """Write ``new`` to ``path`` if its current sha is ``expect_sha``; journal it."""
        with lock_for(path):
            try:
                cur = path.read_bytes()
            except FileNotFoundError:
                cur = None
            cur_sha = sha256_bytes(cur) if cur is not None else None
            if cur_sha != expect_sha:
                raise PanelError("conflict", "The file changed since you opened it. Reload it, then make your change again.", 409)
            if cur is not None:
                self.put_blob(cur)
            new_sha = self.put_blob(new)
            atomic_write(self.root, path, new)
            return self.append({"op": op, "path": rel, "base_sha": cur_sha, "new_sha": new_sha, "target": target})

    # ---------------------------------------------------------------- views
    def _state(self):
        recs = self.records()
        discarded = {r.get("target") for r in recs if r.get("op") == "discard"}
        by_path: dict[str, list[dict]] = {}
        for r in recs:
            if r.get("op") in WRITE_OPS:
                by_path.setdefault(r["path"], []).append(r)
        return recs, discarded, by_path

    def _shipped_sha(self, chain: list[dict], version: str) -> str | None:
        same = [r for r in chain if r.get("app_version") == version]
        return (same[0] if same else chain[0]).get("base_sha")

    @staticmethod
    def undo_target(chain: list[dict]) -> dict | None:
        """The newest write still in effect that is not itself an undo (multi-level undo)."""
        undone = {r.get("target") for r in chain if r.get("op") == "undo"}
        live = [r for r in chain if r.get("op") != "undo" and r.get("id") not in undone]
        return live[-1] if live else None

    def current_sha(self, rel: str) -> str | None:
        p = resolve_inside(self.root, clean_rel(rel))  # never read outside the app
        try:
            return sha256_bytes(p.read_bytes())
        except (FileNotFoundError, IsADirectoryError, PermissionError):
            return None  # Windows reports a folder as PermissionError

    def overview(self) -> dict:
        recs, discarded, by_path = self._state()
        pending, files = [], []
        for rel, chain in by_path.items():
            last = chain[-1]
            cur = self.current_sha(rel)
            shipped = self._shipped_sha(chain, last.get("app_version"))
            later_discard = last["id"] in discarded
            status, label = "current", "Your edit is in place"
            if cur != last.get("new_sha"):
                if later_discard:
                    status, label = "discarded", "Discarded"
                else:
                    status = "pending"
                    reason = "update" if last.get("app_version") != self.app_version else "outside"
                    label = "Replaced by the app update" if reason == "update" else "Changed outside the panel"
                    old = (self.get_blob(last.get("new_sha")) or b"").decode("utf-8", "replace")
                    try:
                        now_txt = read_bytes_capped(resolve_inside(self.root, clean_rel(rel))) or b""
                    except PanelError:
                        now_txt = b""
                    pending.append({"id": last["id"], "path": rel, "time": last.get("time"), "app_version": last.get("app_version"),
                                    "reason": reason, "base_changed": cur != shipped,
                                    "diff": unified_diff(now_txt.decode("utf-8", "replace"), old, rel),
                                    "can_reapply": self.get_blob(last.get("new_sha")) is not None})
            elif shipped == cur:
                status, label = "shipped", "Back to the shipped text"
            files.append({"path": rel, "saves": len(chain), "last_time": last.get("time"), "status": status, "status_label": label,
                          "can_undo": self._can_undo(chain, cur),
                          "can_revert": shipped is not None and cur != shipped and self.get_blob(shipped) is not None})
        files.sort(key=lambda f: f["last_time"] or "", reverse=True)
        history = [{k: r.get(k) for k in ("time", "op", "path", "base_sha", "new_sha", "app_version")} for r in reversed(recs)][:200]
        return {"pending": pending, "files": files, "history": history, "dir": "data/edits/"}

    def _can_undo(self, chain: list[dict], cur: str | None) -> bool:
        t = self.undo_target(chain)
        return bool(t and cur == t.get("new_sha") and t.get("base_sha") is not None
                    and self.get_blob(t.get("base_sha")) is not None)

    def pending_count(self) -> int:
        return len(self.overview()["pending"])

    def find(self, rec_id: str) -> dict:
        if not isinstance(rec_id, str) or not rec_id.isalnum() or len(rec_id) > 32:
            raise PanelError("bad_id", "Unknown edit.")
        for r in self.records():
            if r["id"] == rec_id:
                return r
        raise PanelError("not_found", "That edit is not in the journal.", 404)

    def chain(self, rel: str) -> list[dict]:
        return self._state()[2].get(rel, [])

    def shipped_sha(self, rel: str) -> str | None:
        chain = self.chain(rel)
        return self._shipped_sha(chain, chain[-1].get("app_version")) if chain else None
