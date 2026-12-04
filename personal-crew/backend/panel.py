"""One object per app root that every route handler calls. Plain Python, no aiohttp."""
from __future__ import annotations

import json
import subprocess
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
from .radar import Radar
from . import youtube_ego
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
        self.radar = Radar(root)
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

    def radar_research(self):
        return self.radar.research()

    def radar_report(self, name):
        return self.radar.report(name)

    def radar_youtube(self):
        return self.radar.youtube(self.channels)

    def radar_people(self):
        return self.radar.people()

    def radar_transcript_import(self, payload):
        return self.radar.import_transcript(payload)

    def radar_transcript_summarize(self, video_id, language):
        row = self.radar.transcript(video_id, language)
        source_hash = self.radar.transcript_source_hash(row)
        def render_segment(segment):
            seconds = segment["start_ms"] // 1000
            stamp = f"{seconds // 3600:02}:{(seconds // 60) % 60:02}:{seconds % 60:02}"
            return f"[{stamp}] {segment['text']}"
        text = "\n".join(render_segment(segment) for segment in row["segments"])
        coverage = "full" if len(text) <= 39000 else "excerpt"
        launcher = self.root / "scripts" / "personal_python.sh"
        script = self.root / "skills" / "personal-crew" / "scripts" / "transcript_summary.py"
        try:
            result = subprocess.run([str(launcher), str(script)], input=json.dumps({"title": row.get("title", ""), "text": text[:39000]}, ensure_ascii=False),
                                    capture_output=True, text=True, timeout=150, check=False)
            payload = json.loads(result.stdout)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            raise PanelError("local_summary_unavailable", "The local transcript summary could not be generated.", 503) from None
        if result.returncode != 0 or not isinstance(payload, dict) or payload.get("ok") is not True:
            raise PanelError("local_summary_unavailable", "The local transcript summary could not be generated.", 503)
        return self.radar.save_transcript_draft(row["video_id"], row["language"], source_hash, payload.get("summary"), coverage)

    def radar_youtube_ego(self, action, args=None, apply=False):
        result = youtube_ego.run(action, {} if args is None else args, apply=apply, root=self.root)
        if result.get("mode") == "awaiting_user":
            saved = self.radar.record_youtube_action(action, result.get("target"), result.get("proposed", {}))
            result["review_id"] = saved["id"]
            result["review_status"] = saved["status"]
        return result

    def radar_youtube_action_review(self, ident, status):
        return self.radar.review_youtube_action(ident, status)

    def radar_youtube_native_preview(self, action, args):
        from .youtube_transactions import YouTubeTransactions
        intent = youtube_ego.native_intent(action, args, root=self.root)
        return YouTubeTransactions(self.radar).prepare(intent)

    def radar_youtube_native_apply(self, ident, digest):
        from .youtube_leases import move_lease
        with move_lease(self.radar, ident) as lease_fd:
            return self._radar_youtube_native_apply_locked(ident, digest, lease_fd, resume=False)

    def radar_youtube_native_continue(self, ident, digest):
        """Continue a reviewed partial move; never replay the initial apply."""
        from .youtube_leases import move_lease
        with move_lease(self.radar, ident) as lease_fd:
            return self._radar_youtube_native_apply_locked(ident, digest, lease_fd, resume=True)

    def _radar_youtube_native_apply_locked(self, ident, digest, lease_fd, *, resume):
        """Apply one supported reviewed action; never retry uncertain writes."""
        from .youtube_transactions import YouTubeTransactions
        import secrets
        ledger = YouTubeTransactions(self.radar)
        operation_space = "Personal Crew · YouTube native " + secrets.token_hex(8)
        actions = {"playlist_move"} if resume else {"subscribe", "unsubscribe", "playlist_rename", "playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom", "playlist_copy", "playlist_move"}
        claim = ledger.claim(ident, digest, allowed_actions=actions,
                             operation_space=operation_space, durable_lease=True, resume=resume)
        intent = claim["intent"]
        if intent["action"] == "playlist_move":
            return self._radar_youtube_native_move(ledger, claim, operation_space, lease_fd)
        try:
            url = (youtube_ego._route("open_playlist", {"playlist_id": intent["target"]}, self.root)[0]
                   if intent["action"] in {"playlist_rename", "playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom", "playlist_copy"} else youtube_ego._channel_url(intent["target"], self.root))
        except Exception:
            # No browser process has started; do not leave a permanent
            # executing lock when local route construction fails.
            ledger.finish(ident, claim["claim"], pre_dispatch_failure=True)
            raise
        launcher = self.root / "skills" / "personal-crew" / "scripts" / "laya.sh"
        is_copy = intent["action"] == "playlist_copy"
        child_intent = intent
        source_url = None
        if is_copy:
            expected_source = {"account": intent["account"], "label": intent["current"]["source_label"], "state": intent["current"]["source"]}
            try:
                source_url = youtube_ego._route("open_playlist", {"playlist_id": intent["current"]["source_id"]}, self.root)[0]
                source_read = youtube_ego.native_observation(source_url, "playlist_items", root=self.root)
            except Exception as exc:
                receipt = ledger.finish(ident, claim["claim"], pre_dispatch_failure=True)
                return {**receipt, "action": intent["action"], "target": intent["target"],
                        "handoff_attempted": getattr(exc, "code", "") == "ego_handoff_required",
                        "reason": "source_unverified", "note": "No account click was dispatched."}
            if source_read != expected_source:
                receipt = ledger.finish(ident, claim["claim"], pre_dispatch_failure=True)
                return {**receipt, "action": intent["action"], "target": intent["target"],
                        "handoff_attempted": False, "reason": "source_changed", "note": "No account click was dispatched."}
            child_intent = {"action": "playlist_add", "account": intent["account"], "target": intent["target"],
                            "target_label": intent["target_label"], "current": intent["current"]["destination"],
                            "proposed": intent["proposed"]["destination"]}
        goal = ("Copy the exact reviewed video to the private playlist" if is_copy else
                "Add the exact reviewed video to the private playlist" if intent["action"] == "playlist_add" else
                "Move the exact reviewed video within the private playlist" if intent["action"] in {"playlist_move_top", "playlist_move_bottom"} else
                "Remove the exact reviewed video from the private playlist" if intent["action"] == "playlist_remove" else
                "Rename the exact reviewed private playlist" if intent["action"] == "playlist_rename" else
                ("Subscribe to" if intent["action"] == "subscribe" else "Unsubscribe from") + " the exact reviewed YouTube channel")
        argv = [str(launcher), "ego-read", "--youtube-native-subscribe", "--goal", goal, "--url", url,
                "--space", operation_space]
        result, pre_dispatch = {}, False
        try:
            done = subprocess.run(argv, input=json.dumps(child_intent, ensure_ascii=False), capture_output=True,
                                  text=True, timeout=300, check=False)
            result = json.loads(done.stdout or "{}")
            if not isinstance(result, dict):
                result = {}
            pre_dispatch = done.returncode == 2 and result.get("ok") is False and result.get("dispatch_attempted") is False
            observed = result.get("observed") if done.returncode == 0 and result.get("ok") is True else None
            if is_copy and observed is not None:
                expected_child = {"account": intent["account"], "target": intent["target"], "state": intent["proposed"]["destination"]}
                try:
                    after_source = youtube_ego.native_observation(source_url, "playlist_items", root=self.root)
                except Exception as exc:
                    if getattr(exc, "code", "") == "ego_handoff_required":
                        result["handoff_attempted"] = True
                    after_source = None
                observed = ({"account": intent["account"], "target": intent["target"], "state": intent["proposed"]}
                            if observed == expected_child and after_source == expected_source else None)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            observed = None
        receipt = ledger.finish(ident, claim["claim"], observed=observed, pre_dispatch_failure=pre_dispatch)
        return {**receipt, "action": intent["action"], "target": intent["target"],
                "handoff_attempted": result.get("handoff_attempted") is True,
                "reason": str(result.get("reason") or "")[:100],
                "note": "Verified after reload." if receipt["status"] == "verified" else
                        "No account click was dispatched." if receipt["status"] == "aborted" else
                        "The outcome is uncertain; inspect YouTube before any further write."}

    def _radar_youtube_native_move(self, ledger, claim, operation_space, lease_fd):
        """Copy, persist independent readback, then remove the reviewed source."""
        intent, ident, token = claim["intent"], claim["id"], claim["claim"]
        before, after = intent["current"], intent["proposed"]
        source_url = destination_url = None
        copied = claim.get("resume") is True
        dispatching = False
        result = {}
        def observation(url):
            return youtube_ego.native_observation(url, "playlist_items", root=self.root,
                guard_space=claim.get("previous_operation_space") if claim.get("resume") else None)
        def expected(label, state):
            return {"account": intent["account"], "label": label, "state": state}
        def execute(child, url, goal):
            import os
            from .youtube_leases import ENV_FD
            argv = [str(self.root / "skills/personal-crew/scripts/laya.sh"), "ego-read",
                    "--youtube-native-subscribe", "--goal", goal, "--url", url, "--space", operation_space]
            env = {**os.environ, ENV_FD: str(lease_fd)}
            done = subprocess.run(argv, input=json.dumps(child, ensure_ascii=False), capture_output=True,
                                  text=True, timeout=300, check=False, pass_fds=(lease_fd,), env=env)
            payload = json.loads(done.stdout or "{}")
            if not isinstance(payload, dict):
                payload = {}
            return done.returncode, payload
        try:
            source_url = youtube_ego._route("open_playlist", {"playlist_id": before["source_id"]}, self.root)[0]
            destination_url = youtube_ego._route("open_playlist", {"playlist_id": intent["target"]}, self.root)[0]
            source_before = expected(before["source_label"], before["source"])
            destination_before = expected(intent["target_label"], after["destination"] if copied else before["destination"])
            if observation(source_url) != source_before or observation(destination_url) != destination_before:
                receipt = ledger.finish(ident, token, pre_dispatch_failure=not copied)
                return {**receipt, "action": "playlist_move", "target": intent["target"],
                        "reason": "precondition_changed", "note": "Playlist state changed; no further write was dispatched."}
            if not copied:
                add = {"action": "playlist_add", "account": intent["account"], "target": intent["target"],
                       "target_label": intent["target_label"], "current": before["destination"], "proposed": after["destination"]}
                dispatching = True
                code, result = execute(add, destination_url, "Add the exact reviewed video to the private playlist")
                dispatching = False
                child_expected = {"account": intent["account"], "target": intent["target"], "state": after["destination"]}
                if code != 0 or result.get("ok") is not True or result.get("observed") != child_expected:
                    pre_dispatch = code == 2 and result.get("ok") is False and result.get("dispatch_attempted") is False
                    receipt = ledger.finish(ident, token, pre_dispatch_failure=pre_dispatch)
                    return {**receipt, "action": "playlist_move", "target": intent["target"],
                            "handoff_attempted": result.get("handoff_attempted") is True,
                            "reason": str(result.get("reason") or "copy_unverified")[:100],
                            "note": "Source removal was not attempted; reconcile any uncertain copy."}
                # A copy receipt alone is insufficient: independently reread both.
                dispatching = True  # copy already occurred; failed readback is uncertain
                if observation(source_url) != source_before or observation(destination_url) != expected(intent["target_label"], after["destination"]):
                    raise ValueError("copied state changed")
                intermediate = {**before, "destination": after["destination"]}
                ledger.checkpoint_move_copy(ident, token, {"account": intent["account"], "target": intent["target"], "state": intermediate})
                copied = True
                dispatching = False
            # Never remove the source if the destination no longer matches.
            if observation(destination_url) != expected(intent["target_label"], after["destination"]):
                receipt = ledger.finish(ident, token)
                return {**receipt, "action": "playlist_move", "target": intent["target"],
                        "reason": "destination_changed", "note": "The copied state is no longer exact; source removal was not attempted."}
            remove = {"action": "playlist_remove", "account": intent["account"], "target": before["source_id"],
                      "target_label": before["source_label"], "current": before["source"], "proposed": after["source"]}
            dispatching = True
            code, result = execute(remove, source_url, "Remove the exact reviewed video from the private playlist")
            dispatching = False
            child_expected = {"account": intent["account"], "target": before["source_id"], "state": after["source"]}
            if code != 0 or result.get("ok") is not True or result.get("observed") != child_expected:
                pre_dispatch = code == 2 and result.get("ok") is False and result.get("dispatch_attempted") is False
                receipt = ledger.finish(ident, token, pre_dispatch_failure=pre_dispatch)
                return {**receipt, "action": "playlist_move", "target": intent["target"],
                        "handoff_attempted": result.get("handoff_attempted") is True,
                        "reason": str(result.get("reason") or "removal_unverified")[:100],
                        "note": "The copy was verified; reconcile before any further write."}
            dispatching = True  # source was removed; destination must still match
            if observation(destination_url) != expected(intent["target_label"], after["destination"]):
                raise ValueError("destination changed after removal")
            receipt = ledger.finish(ident, token, observed={"account": intent["account"], "target": intent["target"], "state": after})
            return {**receipt, "action": "playlist_move", "target": intent["target"], "note": "Both playlist states verified after reload."}
        except Exception as exc:
            receipt = ledger.finish(ident, token, pre_dispatch_failure=not dispatching)
            return {**receipt, "action": "playlist_move", "target": intent["target"],
                    "handoff_attempted": getattr(exc, "code", "") == "ego_handoff_required",
                    "reason": "move_unverified", "note": "No further write was attempted; inspect and reconcile the recorded state."}

    def radar_youtube_native_reconcile(self, ident):
        """Re-read a recoverable action; never issue a YouTube mutation."""
        from .youtube_leases import move_lease
        with move_lease(self.radar, ident) as lease_fd:
            return self._radar_youtube_native_reconcile_locked(ident, lease_fd)

    def _radar_youtube_native_reconcile_locked(self, ident, lease_fd):
        from .youtube_transactions import YouTubeTransactions
        ledger = YouTubeTransactions(self.radar)
        candidate = ledger.reconciliation_candidate(ident, lease_fd=lease_fd)
        intent = candidate["intent"]
        if intent["action"] in {"playlist_copy", "playlist_move"}:
            source_url = youtube_ego._route("open_playlist", {"playlist_id": intent["current"]["source_id"]}, self.root)[0]
            dest_url = youtube_ego._route("open_playlist", {"playlist_id": intent["target"]}, self.root)[0]
            source = youtube_ego.native_observation(source_url, "playlist_items", root=self.root, guard_space=candidate["operation_space"])
            dest = youtube_ego.native_observation(dest_url, "playlist_items", root=self.root, guard_space=candidate["operation_space"])
            if (source.get("account") != intent["account"] or dest.get("account") != intent["account"]
                    or source.get("label") != intent["current"]["source_label"] or dest.get("label") != intent["target_label"]):
                raise PanelError("youtube_reconcile_ambiguous", "The account or playlist name changed; the copy remains blocked.", 409)
            state = {**intent["current"], "source": source.get("state"), "destination": dest.get("state")}
            result = ledger.resolve_reconciliation(candidate, {"account": intent["account"], "target": intent["target"], "state": state})
            return {**result, "action": intent["action"], "target": intent["target"],
                    "note": "Read back both playlists without repeating a write."}
        playlist = intent["action"] in {"playlist_rename", "playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom"}
        url = (youtube_ego._route("open_playlist", {"playlist_id": intent["target"]}, self.root)[0]
               if playlist else youtube_ego._channel_url(intent["target"], self.root))
        observed = youtube_ego.native_observation(url, "playlist_items" if intent["action"] in {"playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom"} else "playlist" if playlist else "channel", root=self.root,
                                                   guard_space=candidate["operation_space"])
        valid_labels = {intent["current"]["title"], intent["proposed"]["title"]} if playlist else {intent["target_label"]}
        if observed.get("label") not in valid_labels:
            raise PanelError("youtube_reconcile_ambiguous", "The target name changed; this action remains blocked for manual review.", 409)
        result = ledger.resolve_reconciliation(candidate, {"account": observed.get("account"),
            "target": intent["target"], "state": observed.get("state")})
        return {**result, "action": intent["action"], "target": intent["target"],
                "note": "Read back the proposed state." if result["status"] == "verified" else
                        "Read back the original state; create a new preview before trying again."}

    def radar_youtube_native_keep_copy(self, ident, digest):
        """Close a partial move only after an exact read-only check of both lists."""
        from .youtube_leases import move_lease
        from .youtube_transactions import YouTubeTransactions
        ledger = YouTubeTransactions(self.radar)
        with move_lease(self.radar, ident):
            candidate = ledger.partial_move_candidate(ident, digest)
            intent = candidate["intent"]; before, after = intent["current"], intent["proposed"]
            source_url = youtube_ego._route("open_playlist", {"playlist_id": before["source_id"]}, self.root)[0]
            dest_url = youtube_ego._route("open_playlist", {"playlist_id": intent["target"]}, self.root)[0]
            source = youtube_ego.native_observation(source_url, "playlist_items", root=self.root, guard_space=candidate["operation_space"])
            dest = youtube_ego.native_observation(dest_url, "playlist_items", root=self.root, guard_space=candidate["operation_space"])
            if (source != {"account": intent["account"], "label": before["source_label"], "state": before["source"]}
                    or dest != {"account": intent["account"], "label": intent["target_label"], "state": after["destination"]}):
                raise PanelError("youtube_reconcile_ambiguous", "Both playlists no longer match the copied state; the move remains blocked.", 409)
            result = ledger.keep_move_copy(candidate, {"account": intent["account"], "target": intent["target"],
                                                      "state": {**before, "destination": after["destination"]}})
            return {**result, "action": "playlist_move", "note": "Both copies verified; the move was closed without removing the source."}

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
