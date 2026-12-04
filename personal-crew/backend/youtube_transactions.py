"""Durable, one-use intent records for future verified Ego Lite writes.

This module does not click YouTube or expose a route. Callers must obtain both
the preview and the result from a trusted, exact-page browser executor; user
input or a model response is not browser evidence.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone

from .core import PanelError, lock_for

_HANDLE = re.compile(r"^@[A-Za-z0-9._-]{3,30}$")
_CHANNEL = re.compile(r"^(?:UC[A-Za-z0-9_-]{22}|@[A-Za-z0-9._-]{3,30})$")
_PLAYLIST = re.compile(r"^[A-Za-z0-9_-]{2,64}$")
_TOKEN = re.compile(r"^[a-f0-9]{48}$")


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _intent(value):
    if not isinstance(value, dict) or set(value) != {"action", "account", "target", "target_label", "current", "proposed"}:
        raise PanelError("youtube_intent_invalid", "The reviewed action is incomplete.")
    action, account, target, current, proposed = (value[k] for k in ("action", "account", "target", "current", "proposed"))
    if not isinstance(action, str):
        raise PanelError("youtube_intent_invalid", "The action name is invalid.")
    if not isinstance(account, str) or not _HANDLE.fullmatch(account):
        raise PanelError("youtube_intent_invalid", "A verified exact account handle is required.")
    label = value["target_label"]
    if not isinstance(label, str) or not label.strip() or label != label.strip() or len(label) > 200 or re.search(r"[\x00-\x1f\x7f]", label):
        raise PanelError("youtube_intent_invalid", "A visible target name is required.")
    if action in {"subscribe", "unsubscribe"}:
        expected = ("Subscribe", "Subscribed") if action == "subscribe" else ("Subscribed", "Subscribe")
        if not isinstance(target, str) or not _CHANNEL.fullmatch(target) or (current, proposed) != expected:
            raise PanelError("youtube_intent_invalid", "The channel or subscription transition is invalid.")
    elif action in {"playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom"}:
        if (not isinstance(target, str) or not _PLAYLIST.fullmatch(target)
                or not isinstance(current, dict) or not isinstance(proposed, dict)
                or set(current) != {"title", "privacy", "video_ids"} or set(proposed) != set(current)
                or current.get("title") != label or proposed.get("title") != label
                or current.get("privacy") != "private" or proposed.get("privacy") != "private"):
            raise PanelError("youtube_intent_invalid", "An exact private playlist transition is required.")
        before, after = current.get("video_ids"), proposed.get("video_ids")
        if (not isinstance(before, list) or not isinstance(after, list)
                or not (0 if action == "playlist_add" else 1 if action == "playlist_remove" else 2) <= len(before) <= (99 if action == "playlist_add" else 100)
                or any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", x) for x in before)
                or len(set(before)) != len(before)
                or any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", x) for x in after)
                or len(set(after)) != len(after)):
            raise PanelError("youtube_intent_invalid", "The playlist video order is invalid.")
        if action == "playlist_add":
            valid = len(after) == len(before) + 1 and after[:-1] == before and after[-1] not in before
        elif action == "playlist_remove":
            valid = len(after) == len(before) - 1 and all(x in before for x in after) and [x for x in before if x in after] == after
        elif action == "playlist_move_top":
            valid = len(after) == len(before) and all(x in before for x in after) and after != before and after[1:] == [x for x in before if x != after[0]]
        else:
            valid = len(after) == len(before) and all(x in before for x in after) and after != before and after[:-1] == [x for x in before if x != after[-1]]
        if not valid:
            raise PanelError("youtube_intent_invalid", "An exact single-video playlist transition is required.")
    elif action in {"playlist_copy", "playlist_move"}:
        keys = {"source_id", "source_label", "source", "destination", "video_id"}
        if (not isinstance(current, dict) or not isinstance(proposed, dict) or set(current) != keys
                or set(proposed) != keys or any(current[k] != proposed[k] for k in keys - ({"destination", "source"} if action == "playlist_move" else {"destination"}))
                or not isinstance(current["source_id"], str) or current["source_id"] == target
                or not isinstance(current["video_id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", current["video_id"])
                or not isinstance(current["source"], dict) or not isinstance(current["source"].get("video_ids"), list)
                or current["source"]["video_ids"].count(current["video_id"]) != 1):
            raise PanelError("youtube_intent_invalid", "An exact source and destination copy is required.")
        source_after = {**current["source"], "video_ids": [v for v in current["source"]["video_ids"] if v != current["video_id"]]}
        _intent({"action": "playlist_remove", "account": account, "target": current["source_id"],
                 "target_label": current["source_label"], "current": current["source"], "proposed": source_after})
        if action == "playlist_move" and proposed["source"] != source_after:
            raise PanelError("youtube_intent_invalid", "The move must remove exactly the copied source video.")
        _intent({"action": "playlist_add", "account": account, "target": target, "target_label": label,
                 "current": current["destination"], "proposed": proposed["destination"]})
        if proposed["destination"]["video_ids"][-1] != current["video_id"]:
            raise PanelError("youtube_intent_invalid", "The copied video does not match the source.")
    elif action == "playlist_rename":
        if (not isinstance(target, str) or not _PLAYLIST.fullmatch(target)
                or not isinstance(current, dict) or set(current) != {"title", "privacy"}
                or not isinstance(proposed, dict) or set(proposed) != {"title", "privacy"}
                or current.get("privacy") != "private" or proposed.get("privacy") != "private"):
            raise PanelError("youtube_intent_invalid", "An exact private playlist transition is required.")
        for title in (current.get("title"), proposed.get("title")):
            if not isinstance(title, str) or not title.strip() or title != title.strip() or len(title) > 120 or re.search(r"[\x00-\x1f\x7f]", title):
                raise PanelError("youtube_intent_invalid", "Playlist title is invalid.")
        if label != current["title"]:
            raise PanelError("youtube_intent_invalid", "The target name does not match the current playlist title.")
        if current == proposed:
            raise PanelError("youtube_intent_invalid", "The playlist title is unchanged.")
    else:
        raise PanelError("youtube_intent_invalid", "This action has no verified execution protocol.")
    return json.loads(_canonical(value))


def _move_copied(intent):
    """The only safe intermediate state: destination changed, source intact."""
    return {**intent["current"], "destination": intent["proposed"]["destination"]}


class YouTubeTransactions:
    """Persist one-use approvals using Radar's private, cross-process lock."""

    def __init__(self, radar):
        self.radar = radar

    def prepare(self, browser_observed_intent, *, now=None):
        intent = _intent(browser_observed_intent)
        when = now or datetime.now(timezone.utc)
        if when.tzinfo is None:
            raise ValueError("timezone-aware timestamp required")
        ident = secrets.token_hex(24)
        digest = hashlib.sha256(_canonical(intent).encode()).hexdigest()
        row = {"id": ident, "intent": intent, "digest": digest, "status": "prepared",
               "created_at": when.astimezone(timezone.utc).isoformat(),
               "expires_at": (when + timedelta(minutes=5)).astimezone(timezone.utc).isoformat()}
        def change(doc):
            rows = doc["youtube"].setdefault("execution_transactions", [])
            if not isinstance(rows, list) or len(rows) >= 300:
                raise PanelError("youtube_transactions_full", "Review or archive old execution records before proceeding.", 409)
            rows.append(row)
            return dict(row)
        return self.radar._mutate(change)

    def claim(self, ident, reviewed_digest, *, now=None, allowed_actions=None, operation_space=None, durable_lease=False, resume=False):
        if not isinstance(ident, str) or not _TOKEN.fullmatch(ident) or not isinstance(reviewed_digest, str):
            raise PanelError("youtube_intent_invalid", "The reviewed action identifier is invalid.")
        when = now or datetime.now(timezone.utc)
        if when.tzinfo is None:
            raise ValueError("timezone-aware timestamp required")
        if operation_space is not None and (not isinstance(operation_space, str) or not re.fullmatch(r"Personal Crew · YouTube native [a-f0-9]{16}", operation_space)):
            raise PanelError("youtube_intent_invalid", "The browser operation identifier is invalid.")
        claim = secrets.token_hex(24)
        def change(doc):
            rows = doc["youtube"].get("execution_transactions", [])
            row = next((x for x in rows if isinstance(x, dict) and x.get("id") == ident), None)
            if not row or row.get("status") != ("partial" if resume is True else "prepared"):
                raise PanelError("youtube_intent_used", "This reviewed action is unavailable or already claimed.", 409)
            if resume and row.get("intent", {}).get("action") != "playlist_move":
                raise PanelError("youtube_intent_used", "This action cannot be resumed.", 409)
            if allowed_actions is not None and (not isinstance(row.get("intent"), dict) or row["intent"].get("action") not in allowed_actions):
                raise PanelError("youtube_native_unavailable", "This action has no connected execution protocol.", 422)
            # The current Ego integration uses one signed-in browser profile.
            # A lost worker remains executing and blocks further mutations until
            # its outcome can be reconciled, rather than silently expiring a lease.
            if any(isinstance(other, dict) and other is not row and other.get("status") in {"executing", "uncertain", "partial"} for other in rows):
                raise PanelError("youtube_execution_busy", "Another YouTube write has an unresolved outcome.", 409)
            try:
                expiry = datetime.fromisoformat(row["expires_at"])
                actual = hashlib.sha256(_canonical(_intent(row["intent"])).encode()).hexdigest()
                valid = (expiry.tzinfo is not None and (resume or when < expiry) and hmac.compare_digest(actual, row["digest"])
                         and hmac.compare_digest(actual, reviewed_digest))
            except (ValueError, KeyError, TypeError, PanelError):
                valid = False
            if not valid:
                raise PanelError("youtube_intent_stale", "The preview expired or changed; review it again.", 409)
            previous_space = row.get("operation_space") if resume else None
            row.update(status="executing", claimed_at=when.astimezone(timezone.utc).isoformat(),
                       claim_hash=hashlib.sha256(claim.encode()).hexdigest())
            if operation_space is not None:
                row["operation_space"] = operation_space
            if durable_lease and row["intent"]["action"] == "playlist_move":
                row["lease_version"] = 1
                row.pop("quiescent_since", None)
            return {"id": ident, "intent": row["intent"], "claim": claim, "resume": resume,
                    "previous_operation_space": previous_space}
        return self.radar._mutate(change)

    def checkpoint_move_copy(self, ident, claim, observed):
        """Persist exact proof of the copy before authorizing source removal."""
        def change(doc):
            row = next((x for x in doc["youtube"].get("execution_transactions", [])
                        if isinstance(x, dict) and x.get("id") == ident), None)
            if (not row or row.get("status") != "executing" or not isinstance(claim, str)
                    or not isinstance(row.get("claim_hash"), str)
                    or not hmac.compare_digest(row["claim_hash"], hashlib.sha256(claim.encode()).hexdigest())):
                raise PanelError("youtube_intent_used", "The move execution is no longer available.", 409)
            intent = _intent(row["intent"])
            digest = hashlib.sha256(_canonical(intent).encode()).hexdigest()
            expected = {"account": intent["account"], "target": intent["target"], "state": _move_copied(intent)} if intent["action"] == "playlist_move" else None
            if not hmac.compare_digest(digest, row.get("digest", "")) or observed != expected:
                raise PanelError("youtube_intent_stale", "The copied state was not verified; source removal is blocked.", 409)
            row["phase"] = "copied"
            row["copy_verified_at"] = datetime.now(timezone.utc).isoformat()
            return {"id": ident, "phase": "copied"}
        return self.radar._mutate(change)

    def partial_move_candidate(self, ident, digest):
        if not isinstance(ident, str) or not _TOKEN.fullmatch(ident) or not isinstance(digest, str):
            raise PanelError("youtube_intent_invalid", "The move identifier is invalid.")
        with lock_for(self.radar.path):
            row = next((x for x in self.radar._read()["youtube"].get("execution_transactions", [])
                        if isinstance(x, dict) and x.get("id") == ident), None)
            if not row or row.get("status") != "partial":
                raise PanelError("youtube_intent_used", "This partial move is no longer available.", 409)
            intent = _intent(row.get("intent"))
            actual = hashlib.sha256(_canonical(intent).encode()).hexdigest()
            space = row.get("operation_space")
            if (intent["action"] != "playlist_move" or not isinstance(row.get("digest"), str)
                    or not hmac.compare_digest(actual, digest) or not hmac.compare_digest(actual, row["digest"])
                    or not isinstance(space, str) or not re.fullmatch(r"Personal Crew · YouTube native [a-f0-9]{16}", space)):
                raise PanelError("youtube_intent_stale", "The partial move cannot be verified.", 409)
            return {"id": ident, "intent": intent, "digest": actual, "operation_space": space}

    def keep_move_copy(self, candidate, observed):
        intent = _intent(candidate.get("intent"))
        expected = {"account": intent["account"], "target": intent["target"], "state": _move_copied(intent)}
        if intent["action"] != "playlist_move" or observed != expected:
            raise PanelError("youtube_reconcile_ambiguous", "Both playlists no longer match the copied state; the move remains blocked.", 409)
        def change(doc):
            row = next((x for x in doc["youtube"].get("execution_transactions", [])
                        if isinstance(x, dict) and x.get("id") == candidate.get("id")), None)
            if (not row or row.get("status") != "partial" or row.get("intent") != intent
                    or row.get("digest") != candidate.get("digest") or row.get("operation_space") != candidate.get("operation_space")):
                raise PanelError("youtube_reconcile_stale", "The partial move changed while it was checked.", 409)
            row.update(status="copied_only", resolved_at=datetime.now(timezone.utc).isoformat())
            return {"id": row["id"], "status": "copied_only"}
        return self.radar._mutate(change)

    def reconciliation_candidate(self, ident, *, now=None, lease_fd=None):
        """Check a completed uncertain action or a leased, quiescent move worker."""
        if not isinstance(ident, str) or not _TOKEN.fullmatch(ident):
            raise PanelError("youtube_intent_invalid", "The action identifier is invalid.")
        when = now or datetime.now(timezone.utc)
        if when.tzinfo is None:
            raise ValueError("timezone-aware timestamp required")
        with lock_for(self.radar.path):
            rows = self.radar._read()["youtube"].get("execution_transactions", [])
            row = next((x for x in rows if isinstance(x, dict) and x.get("id") == ident), None)
            leased_move = bool(row and row.get("lease_version") == 1 and row.get("intent", {}).get("action") == "playlist_move")
            if not row or (row.get("status") not in {"uncertain", "executing"} if leased_move else row.get("status") != "uncertain"):
                raise PanelError("youtube_reconcile_unavailable", "Only an uncertain action or a leased interrupted move can be checked.", 409)
            space = row.get("operation_space")
            if not isinstance(space, str) or not re.fullmatch(r"Personal Crew · YouTube native [a-f0-9]{16}", space):
                raise PanelError("youtube_reconcile_unavailable", "This older action needs manual review because its browser space was not recorded.", 409)
            try:
                intent = _intent(row["intent"])
                digest = hashlib.sha256(_canonical(intent).encode()).hexdigest()
                if not hmac.compare_digest(digest, row["digest"]):
                    raise ValueError
                if leased_move:
                    from .youtube_leases import assert_move_lease
                    assert_move_lease(self.radar, ident, lease_fd)
                    quiet = row.get("quiescent_since")
                    if not quiet:
                        def mark(doc):
                            current = next((x for x in doc["youtube"].get("execution_transactions", []) if isinstance(x, dict) and x.get("id") == ident), None)
                            if not current or current.get("status") != row.get("status") or current.get("digest") != digest:
                                raise PanelError("youtube_reconcile_stale", "The action changed while checking its worker.", 409)
                            current["quiescent_since"] = when.astimezone(timezone.utc).isoformat()
                        self.radar._mutate(mark)
                        raise PanelError("youtube_reconcile_wait", "The worker is quiet. Recheck after 150 seconds so any late browser action can settle.", 409)
                    finished = datetime.fromisoformat(quiet)
                else:
                    finished = datetime.fromisoformat(row["finished_at"])
                if finished.tzinfo is None or when < finished + timedelta(seconds=150):
                    raise ValueError
            except PanelError:
                raise
            except (ValueError, TypeError, KeyError):
                raise PanelError("youtube_reconcile_wait", "The action is too recent or its record is invalid; no recovery was attempted.", 409) from None
            return {"id": ident, "intent": intent, "digest": digest, "operation_space": space, "status": row["status"]}

    def resolve_reconciliation(self, candidate, observed):
        """Apply trusted read-only evidence without dispatching another write."""
        intent = _intent(candidate.get("intent"))
        current = {"account": intent["account"], "target": intent["target"], "state": intent["current"]}
        proposed = {"account": intent["account"], "target": intent["target"], "state": intent["proposed"]}
        copied = ({"account": intent["account"], "target": intent["target"], "state": _move_copied(intent)}
                  if intent["action"] == "playlist_move" else None)
        if observed not in (current, proposed) and (copied is None or observed != copied):
            raise PanelError("youtube_reconcile_ambiguous", "The account or current state differs from both reviewed states; the write remains blocked.", 409)
        def change(doc):
            row = next((x for x in doc["youtube"].get("execution_transactions", []) if isinstance(x, dict) and x.get("id") == candidate.get("id")), None)
            if (not row or row.get("status") != candidate.get("status", "uncertain") or row.get("operation_space") != candidate.get("operation_space")
                    or row.get("digest") != candidate.get("digest") or row.get("intent") != intent):
                raise PanelError("youtube_reconcile_stale", "The action changed during recovery; it remains blocked.", 409)
            row["status"] = "verified" if observed == proposed else "partial" if copied is not None and observed == copied else "not_applied"
            if row["status"] == "partial":
                row["phase"] = "copied"
            row["reconciled_at"] = datetime.now(timezone.utc).isoformat()
            if intent["action"] == "playlist_move":
                row["last_reconciliation"] = {"status": row["status"], "at": row["reconciled_at"],
                                              "quiescent_since": row.get("quiescent_since")}
            row.pop("claim_hash", None)
            return {"id": row["id"], "status": row["status"]}
        return self.radar._mutate(change)

    def finish(self, ident, claim, *, observed=None, pre_dispatch_failure=False):
        if not isinstance(ident, str) or not _TOKEN.fullmatch(ident) or not isinstance(claim, str) or not _TOKEN.fullmatch(claim):
            raise PanelError("youtube_intent_invalid", "Execution receipt is invalid.")
        def change(doc):
            row = next((x for x in doc["youtube"].get("execution_transactions", [])
                        if isinstance(x, dict) and x.get("id") == ident), None)
            if (not row or row.get("status") != "executing" or not isinstance(row.get("claim_hash"), str)
                    or not hmac.compare_digest(row["claim_hash"], hashlib.sha256(claim.encode()).hexdigest())):
                raise PanelError("youtube_intent_used", "This execution receipt is unavailable or already resolved.", 409)
            intent = _intent(row["intent"])
            actual = hashlib.sha256(_canonical(intent).encode()).hexdigest()
            if not isinstance(row.get("digest"), str) or not hmac.compare_digest(actual, row["digest"]):
                raise PanelError("youtube_intent_stale", "The action record changed during execution; reconcile it manually.", 409)
            expected = {"account": intent["account"], "target": intent["target"], "state": intent["proposed"]}
            # Anything other than exact independent read-back remains uncertain.
            row["status"] = ("partial" if pre_dispatch_failure is True and intent["action"] == "playlist_move" and row.get("phase") == "copied"
                             else "aborted" if pre_dispatch_failure is True else "verified" if observed == expected else "uncertain")
            row["finished_at"] = datetime.now(timezone.utc).isoformat()
            row.pop("claim_hash", None)
            return {"id": ident, "status": row["status"]}
        return self.radar._mutate(change)
