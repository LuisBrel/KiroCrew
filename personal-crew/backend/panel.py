"""One object per app root that every route handler calls. Plain Python, no aiohttp."""
from __future__ import annotations

import json
from pathlib import Path

from . import status as S
from .article_reader import ArticleReader
from .brief_runner import BriefRunner
from .channels import Channels, _key
from .channels import parse_input as parse_channel
from .core import APP_ROOT, PanelError, clean_rel, lock_for, resolve_inside
from .finance import FinancePanel
from .journal import Journal
from .params import Params, posting_safety
from .portfolio import Portfolio
from .skills_fs import Skills, policy
from .sources import FETCH_TO_KIND, Sources, dup_key, github_repo, is_youtube

VOICE = "data/linkedin/voice-profile.md"


def app_version(root: Path) -> str:
    try:
        return str(json.loads((root / "app.json").read_text(encoding="utf-8")).get("version") or "0.0.0")
    except (OSError, ValueError):
        return "0.0.0"


class Panel:
    def __init__(self, root: Path = APP_ROOT):
        self.root = root
        self.version = app_version(root)
        self.journal = Journal(root, self.version)
        self.skills = Skills(root, self.journal)
        self.params = Params(root, self.journal, self.skills.validate)
        self.channels = Channels(root)
        self.sources = Sources(root)
        self.brief_runner = BriefRunner(root)
        self.article_reader = ArticleReader(root)
        self.portfolio = Portfolio(root)
        self.finance = FinancePanel(root)

    # ------------------------------------------------------------- reads
    def overview(self):
        return S.overview(self.root, self.version, self.journal.pending_count())

    def brief(self, rel: str | None = None):
        try:
            return S.brief_detail(self.root, rel)
        except S.BriefError as exc:
            status = 404 if rel else 409
            raise PanelError("brief_unavailable", str(exc), status) from None

    def run_brief(self, slot: str | None = None):
        return self.brief_runner.start(slot)

    def brief_run_status(self):
        return self.brief_runner.status()

    def read_article(self, rel: str, story_id: str):
        return self.article_reader.read(rel, story_id)

    # ------------------------------------------------------------- discover
    def _channel_keys(self) -> set[str]:
        try:
            with lock_for(self.channels.path):
                doc, _ = self.channels._read(write_seed=False)   # a GET never writes the seed
        except PanelError:
            return set()
        return set().union(*[_key(e) for e in doc["channels"]] or [set()])

    def discover(self):
        sv = self.sources.view()
        known = {dup_key(e["url"]) for e in sv["added"] if isinstance(e.get("url"), str)} | \
            {dup_key(str(s["url"])) for s in sv["sources"] if s.get("url")}
        chans = self._channel_keys()
        props = self.sources.proposals()
        for p in props:
            for r in p["rows"]:
                yt = is_youtube(r["url"])
                handle = None
                if yt:
                    try:
                        got = parse_channel(r["url"])
                        handle = (got.get("handle") or "").casefold() or got.get("channel_id")
                    except PanelError:
                        handle = None
                if (yt and handle in chans) or dup_key(r["url"]) in known:
                    r["state"], r["why"] = "added", "Already in your sources."
                elif r["excluded"]:
                    r["state"], r["why"] = "excluded", r["excluded"]
                elif yt and handle is None:
                    r["state"], r["why"] = "blocked", "Not a channel address the list accepts."
                elif not yt and self._kind_for(r) is None:
                    r["state"], r["why"] = "blocked", (f"A '{r['fetch']}' source has no feed the brief can read, so it cannot be added here. "
                                          "The personal-assistant agent can still add it to the registry as "
                                          "read by hand, with your yes.")
                else:
                    r["state"], r["why"] = "open", None
                r["target"] = "channels" if yt else "sources"
        cats = sv["categories"]
        return {"proposals": props, "candidates": [s for s in sv["sources"] if s["status"] == "candidate"],
                "categories": [{"id": c, "label": cats[c]} for c in sv["addable_categories"]],
                "path": "data/briefing/proposals/",
                "note": "Proposals come from Discover mode: the personal-assistant agent searches the web on a topic "
                        "(\"find good sources on <topic>\") and saves a scored list; the conductor does not go online. "
                        "Accepting one adds it; that click is your yes."}

    @staticmethod
    def _kind_for(row) -> str | None:
        """The loader's entry_from_proposal rule: a GitHub repo feed becomes github_releases."""
        if row["fetch"] in ("rss", "atom") and github_repo(row["url"]):
            return "github_releases"
        return FETCH_TO_KIND.get(row["fetch"])

    def accept(self, file, url, category=None, name=None, dry: bool = False):
        row = self.sources.proposal_row(file, url)
        if row["excluded"]:
            raise PanelError("excluded", row["excluded"], 409)
        label = name if isinstance(name, str) and name.strip() else row["name"]
        if is_youtube(row["url"]):
            return {"added_to": "channels", "result": self.channels.add(row["url"], label, dry=dry)}
        kind = self._kind_for(row)
        if kind is None:
            raise PanelError("not_feed", f"A '{row['fetch']}' source has no feed the brief can read.", 409)
        return {"added_to": "sources", "result": self.sources.add(label, row["url"], category, kind, dry=dry)}

    def params_view(self):
        d = self.params.groups()
        d["safety"] = posting_safety(self.root)
        return d

    # ------------------------------------------------------------- journal actions
    def _target(self, rel: str) -> Path:
        """Re-check a journal path against today's write policy before touching it."""
        parts = clean_rel(rel)
        if parts[0] == "skills":
            ok, reason = policy(parts)
            if not ok:
                raise PanelError("read_only", reason, 403)
        elif rel != VOICE:
            raise PanelError("not_writable", f"The panel does not restore {rel}.", 403)
        return resolve_inside(self.root, parts)

    def _validate_restore(self, rel: str, data: bytes, strict: bool):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise PanelError("invalid", "The backup is not UTF-8 text.", 422) from None
        if strict and rel.startswith("skills/"):
            path = self.root / rel
            old = path.read_text(encoding="utf-8") if path.is_file() else None
            _, errors, _ = self.skills.validate(rel, old, text)
            if errors:
                raise PanelError("invalid", "Not re-applied: " + " ".join(errors), 422)

    def reapply(self, rec_id):
        rec = self.journal.find(rec_id)
        pend = {p["id"]: p for p in self.journal.overview()["pending"]}
        if rec_id not in pend:
            raise PanelError("not_pending", "That edit is not waiting to be re-applied.", 409)
        path = self._target(rec["path"])
        data = self.journal.get_blob(rec.get("new_sha"))
        if data is None:
            raise PanelError("missing_backup", "The backup for that edit is missing or damaged.", 410)
        self._validate_restore(rec["path"], data, strict=True)
        cur = self.journal.current_sha(rec["path"])
        return self.journal.write_file(rec["path"], path, data, expect_sha=cur, op="reapply", target=rec_id)

    def discard(self, rec_id):
        rec = self.journal.find(rec_id)
        if rec_id not in {p["id"] for p in self.journal.overview()["pending"]}:
            raise PanelError("not_pending", "That edit is not waiting for a decision.", 409)
        return self.journal.append({"op": "discard", "path": rec["path"], "target": rec_id,
                                    "base_sha": self.journal.current_sha(rec["path"]), "new_sha": None})

    def undo(self, rel):
        parts = clean_rel(rel)
        rel = "/".join(parts)
        path = self._target(rel)
        chain = self.journal.chain(rel)
        if not chain:
            raise PanelError("not_found", "The panel has no edits of that file.", 404)
        last = self.journal.undo_target(chain)  # each undo goes one save further back
        if last is None:
            raise PanelError("nothing_to_undo", "Every save of that file is already undone.", 409)
        if self.journal.current_sha(rel) != last.get("new_sha"):
            raise PanelError("conflict", "The file changed after your last save; review it in Your edits first.", 409)
        data = self.journal.get_blob(last.get("base_sha"))
        if data is None:
            raise PanelError("missing_backup", "There is no earlier version to go back to.", 410)
        self._validate_restore(rel, data, strict=False)
        return self.journal.write_file(rel, path, data, expect_sha=last["new_sha"], op="undo", target=last["id"])

    def revert(self, rel):
        parts = clean_rel(rel)
        rel = "/".join(parts)
        path = self._target(rel)
        shipped = self.journal.shipped_sha(rel)
        data = self.journal.get_blob(shipped)
        if data is None:
            raise PanelError("missing_backup", "The panel has no copy of the shipped version of that file.", 410)
        cur = self.journal.current_sha(rel)
        if cur == shipped:
            raise PanelError("unchanged", "The file already has the shipped text.", 409)
        self._validate_restore(rel, data, strict=False)
        return self.journal.write_file(rel, path, data, expect_sha=cur, op="revert")
