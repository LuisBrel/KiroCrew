"""Governed arXiv portfolio, opportunity-card, and Buzz-outbox services.

The existing ``arxiv_publications`` watchlist remains the bounded discovery
primitive.  This module adds the portfolio layer above it: versioned query
groups, deterministic exclusions/caps, human-reviewable opportunity cards,
and a local Buzz-compatible publication artifact.  It never imports paper
text into knowledge automatically and never sends external Buzz traffic unless
the caller explicitly selects ``buzz_cli`` and deployment credentials exist.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

from .store import utc_now


class ScholarlyPortfolioError(RuntimeError):
    pass


_REVIEW_DECISIONS = {
    "triage": "triaged",
    "second-look": "second-look",
    "reproduce": "reproduce",
    "prototype": "prototype",
    "monitor": "monitor",
    "defer": "deferred",
    "discard": "discarded",
    "human-review": "human_reviewed",
    # A user may approve a card for publication, but the card is not marked
    # externally published until Buzz returns a verified receipt.
    "publish": "human_reviewed",
}


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str | None:
    """Hash a deployment-pinned executable without exposing its contents."""

    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def _sha256_markdown(value: str) -> str:
    """Hash the exact reviewed Markdown artifact used for delivery."""

    return _sha256_text(value)


def _parse_time(value: str) -> datetime:
    normalized = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _safe_text(value: Any, limit: int = 2000) -> str:
    return " ".join(str(value or "").split())[:limit]


def _markdown_text(value: Any, limit: int = 2000) -> str:
    """Render hostile external text as inert Markdown text."""
    text = _safe_text(value, limit)
    for marker in ("\\", "`", "*", "_", "#", "[", "]", "<", ">", "|", "!"):
        text = text.replace(marker, "\\" + marker)
    return text


def _canonical_arxiv_key(record: dict[str, Any]) -> tuple[str, str | None]:
    return str(record.get("arxiv_id", "")).casefold(), record.get("version")


class BuzzPublicationAdapter:
    """Render a reviewed digest and optionally hand it to the Buzz CLI."""

    def __init__(self, root: Path, config: dict[str, Any]):
        self.root = root
        self.config = config
        self.delivery = dict(config.get("delivery") or {})

    def _outbox(self) -> Path:
        configured = str(self.delivery.get("output_dir") or "agents/exports/buzz/scholarly")
        target = (self.root / configured).resolve()
        if self.root not in target.parents and target != self.root:
            raise ScholarlyPortfolioError("Buzz outbox must remain inside the LifeOS root")
        target.mkdir(parents=True, exist_ok=True)
        return target

    @staticmethod
    def _atomic_write(path: Path, content: str) -> None:
        fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(name, path)
        finally:
            try:
                os.unlink(name)
            except FileNotFoundError:
                pass

    def publish(self, *, title: str, markdown: str, payload: dict[str, Any]) -> dict[str, Any]:
        mode = str(self.delivery.get("mode") or "local_outbox")
        if mode not in {"local_outbox", "buzz_cli"}:
            raise ScholarlyPortfolioError("unsupported Buzz delivery mode")
        outbox = self._outbox()
        digest = _sha256_text(markdown)
        stem = f"scholarly-digest-{payload['publication_id']}"
        markdown_path = outbox / f"{stem}.md"
        json_path = outbox / f"{stem}.json"
        self._atomic_write(markdown_path, markdown)
        self._atomic_write(json_path, json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")

        delivery_status = "local_ready"
        message = "saved to the local Buzz outbox"
        event_id = None
        if mode == "buzz_cli":
            if not bool(self.delivery.get("external_delivery_enabled")):
                delivery_status = "blocked"
                message = "Buzz CLI delivery is disabled by configuration"
            else:
                event_id, message = self._send_cli(markdown, markdown_path)
                delivery_status = "sent" if event_id else "failed"
        return {
            "delivery_mode": mode,
            "delivery_status": delivery_status,
            "message": message,
            "event_id": event_id,
            "markdown_path": str(markdown_path),
            "json_path": str(json_path),
            "markdown_sha256": digest,
        }

    def _send_cli(self, markdown: str, markdown_path: Path) -> tuple[str | None, str]:
        channel_env = str(self.delivery.get("buzz_channel_id_env") or "BUZZ_SCHOLARLY_CHANNEL_ID")
        channel_id = os.environ.get(channel_env)
        allowed_channels = {
            str(value)
            for value in self.delivery.get("allowed_channel_ids", [])
            if str(value)
        }
        if allowed_channels and channel_id not in allowed_channels:
            return None, "Buzz CLI channel is not on the configured allow-list"
        key_file = os.environ.get("BUZZ_PRIVATE_KEY_FILE")
        if bool(self.delivery.get("require_owner_only_key_file")) and not key_file:
            return None, "Buzz CLI requires BUZZ_PRIVATE_KEY_FILE by deployment policy"
        private_key = None
        if key_file:
            private_key = self._read_private_key_file(key_file)
        if not private_key and not bool(self.delivery.get("require_owner_only_key_file")):
            private_key = os.environ.get("BUZZ_PRIVATE_KEY")
        if not channel_id or not private_key:
            credential_hint = (
                "BUZZ_PRIVATE_KEY_FILE"
                if bool(self.delivery.get("require_owner_only_key_file"))
                else "BUZZ_PRIVATE_KEY or BUZZ_PRIVATE_KEY_FILE"
            )
            return None, f"Buzz CLI requires {channel_env} and {credential_hint}"
        executable = self._resolve_cli_executable()
        if executable is None:
            return None, "Buzz CLI executable is not pinned, missing, or failed integrity verification"
        command = [executable, "messages", "send", "--channel", channel_id, "--content", "-", "--file", str(markdown_path)]
        if bool(self.delivery.get("broadcast")):
            command.append("--broadcast")
        env = {"PATH": os.environ.get("PATH", ""), "BUZZ_PRIVATE_KEY": private_key}
        for key in ("BUZZ_RELAY_URL", "BUZZ_AUTH_TAG"):
            if os.environ.get(key):
                env[key] = os.environ[key]
        try:
            result = subprocess.run(
                command,
                input=markdown,
                text=True,
                capture_output=True,
                timeout=30,
                env=env,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return None, f"Buzz CLI execution failed: {type(exc).__name__}"
        if result.returncode != 0:
            return None, "Buzz CLI rejected the message"
        try:
            body = json.loads(result.stdout or "{}")
        except json.JSONDecodeError:
            body = {}
        event_id = body.get("event_id") or body.get("id") or body.get("message_id")
        return (str(event_id) if event_id else None), "sent through the Buzz CLI"

    def _resolve_cli_executable(self) -> str | None:
        """Resolve the Buzz binary and enforce the deployment pin when required."""

        configured_path = self.delivery.get("buzz_cli_path")
        expected_hash = str(self.delivery.get("buzz_cli_sha256") or "").casefold()
        require_pin = bool(
            self.delivery.get(
                "require_pinned_executable",
                bool(self.delivery.get("external_delivery_enabled")),
            )
        )
        if require_pin:
            if not isinstance(configured_path, str) or not configured_path:
                return None
            path = Path(configured_path).expanduser()
            try:
                mode = path.stat().st_mode & 0o777
            except OSError:
                return None
            if not path.is_absolute() or path.is_symlink() or not path.is_file():
                return None
            if mode & 0o022 or not os.access(path, os.X_OK):
                return None
            if len(expected_hash) != 64 or any(char not in "0123456789abcdef" for char in expected_hash):
                return None
            if _sha256_file(path) != expected_hash:
                return None
            return str(path)

        executable = shutil.which(str(self.delivery.get("buzz_cli") or "buzz"))
        return executable or None

    @staticmethod
    def _read_private_key_file(value: str) -> str | None:
        """Read an explicitly supplied, owner-only key file without logging it."""

        try:
            path = Path(value).expanduser()
            if not path.is_absolute() or path.is_symlink():
                return None
            mode = path.stat().st_mode & 0o777
            if mode & 0o077:
                return None
            key = path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError):
            return None
        if not key or len(key) > 512 or "\n" in key or "\r" in key:
            return None
        return key


class ScholarlyPortfolioGateway:
    def __init__(self, root: str | Path, store: Any, scholarly_gateway: Any):
        self.root = Path(root).resolve()
        self.store = store
        self.scholarly_gateway = scholarly_gateway
        self.config_path = self.root / "config" / "scholarly_breakthrough_portfolio.json"

    def _config(self) -> dict[str, Any]:
        try:
            config = json.loads(self.config_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ScholarlyPortfolioError("scholarly portfolio configuration is unavailable") from exc
        if config.get("version") != 1 or not config.get("portfolio_id"):
            raise ScholarlyPortfolioError("unsupported scholarly portfolio configuration")
        watchlists = config.get("watchlists")
        if not isinstance(watchlists, list) or not watchlists:
            raise ScholarlyPortfolioError("scholarly portfolio has no watchlists")
        return config

    def status(self, *, limit: int = 500) -> dict[str, Any]:
        config = self._config()
        cards = self.store.query(["scholarly_opportunity_card"], max_sensitivity="ordinary", limit=limit)
        runs = self.store.query(["scholarly_portfolio_run"], max_sensitivity="private", limit=limit)
        publications = self.store.query(["scholarly_buzz_publication"], max_sensitivity="ordinary", limit=limit)
        archives = self.store.query(["scholarly_paper_archive"], max_sensitivity="ordinary", limit=limit)
        counts: dict[str, int] = {}
        for row in cards:
            state = str(row["payload"].get("review_state", "unknown"))
            counts[state] = counts.get(state, 0) + 1
        return {
            "view": "scholarly-radar-status",
            "portfolio_id": config["portfolio_id"],
            "title": config.get("title"),
            "status": config.get("status"),
            "watchlist_count": len(config["watchlists"]),
            "active_watchlist_count": sum(1 for item in config["watchlists"] if item.get("enabled")),
            "deferred_watchlist_count": sum(1 for item in config["watchlists"] if not item.get("enabled")),
            "card_count": len(cards),
            "card_state_counts": dict(sorted(counts.items())),
            "run_count": len(runs),
            "publication_count": len(publications),
            "paper_archive_count": len(archives),
            "delivery": dict(config.get("delivery") or {}),
            "paper_archive": dict(config.get("paper_archive") or {}),
            "raw_content_exposed": False,
            "automatic_application": False,
        }

    def _groups(self, group_ids: Iterable[str] | None = None) -> list[dict[str, Any]]:
        config = self._config()
        allowed = set(group_ids or [])
        groups = [
            item for item in config["watchlists"]
            if item.get("enabled") and (not allowed or item.get("id") in allowed)
        ]
        if allowed and len(groups) != len(allowed):
            missing = sorted(allowed - {item.get("id") for item in groups})
            raise ScholarlyPortfolioError("unknown or disabled portfolio watchlist: " + ", ".join(missing))
        return sorted(groups, key=lambda item: (int(item.get("tier", 3)), -int(item.get("priority", 0)), str(item.get("id"))))

    def _hard_exclusion_reasons(self, record: dict[str, Any], config: dict[str, Any], group: dict[str, Any]) -> list[str]:
        categories = set(record.get("categories") or [])
        reasons = []
        excluded_categories = set(config.get("hard_exclusions", {}).get("categories") or [])
        excluded_categories.update(group.get("exclude_categories") or [])
        for category in sorted(categories & excluded_categories):
            reasons.append(f"excluded_category:{category}")
        title = str(record.get("title") or "").casefold()
        terms = list(config.get("hard_exclusions", {}).get("title_terms") or [])
        for term in terms:
            if str(term).casefold() in title:
                reasons.append(f"excluded_term:{term}")
        return reasons

    @staticmethod
    def _matches_group(record: dict[str, Any], group: dict[str, Any]) -> bool:
        categories = set(record.get("categories") or [])
        required = set(group.get("include_categories") or [])
        return not required or bool(categories & required)

    def _existing_card_keys(self) -> set[tuple[str, str | None]]:
        return {
            (str(row["payload"].get("arxiv_id", "")).casefold(), row["payload"].get("version"))
            for row in self.store.query(["scholarly_opportunity_card"], max_sensitivity="ordinary", limit=10000)
        }

    def _new_card(self, record: dict[str, Any], group: dict[str, Any], discovery_id: str, config: dict[str, Any], run_id: str) -> dict[str, Any]:
        now = utc_now()
        card_id = str(uuid4())
        scoring = {
            "capability_delta": 0,
            "evidence_quality": 0,
            "artifact_openness": 0,
            "composability": 0,
            "follow_on_velocity": 0,
            "opportunity_value": 0,
            "scientific_follow_up": 0,
            "visibility_signal": 0,
            "false_positive_risk": 0,
        }
        return {
            "card_id": card_id,
            "schema_version": 1,
            "portfolio_id": config["portfolio_id"],
            "group_id": group["id"],
            "tier": int(group["tier"]),
            "priority": int(group.get("priority", 0)),
            "arxiv_id": record["arxiv_id"],
            "version": record.get("version"),
            "title": record["title"],
            "authors": list(record.get("authors") or []),
            "categories": list(record.get("categories") or []),
            "primary_category": record.get("primary_category"),
            "abs_url": record["abs_url"],
            "pdf_url": record["pdf_url"],
            "discovery_ids": [discovery_id],
            "discovered_at": now,
            "published_at": record["published_at"],
            "updated_at": record["updated_at"],
            "matched_rules": list(group.get("concepts") or []) + [f"tier:{group['tier']}", f"run:{run_id}"],
            "exclusion_reasons": [],
            "review_state": "discovered",
            "review_decision": None,
            "review_notes": [],
            "confidence": "low",
            "advisory_score": float(int(group.get("priority", 0)) / 10),
            "scoring": scoring,
            "capability_delta": "",
            "why_now": "",
            "limitations": ["arXiv metadata discovery is not validation; abstract text is not persisted by the discovery layer."],
            "scientific_outcomes": list(group.get("outcomes") or []),
            "business_outcomes": list(group.get("outcomes") or []),
            "buzz_route": "none",
            "reviewed_at": None,
            "published_to_buzz_at": None,
            "created_at": now,
            "updated_at": now,
            "publication_id": None,
            "publication_state": "not_ready",
        }

    def refresh(
        self,
        grant_id: str,
        *,
        actor: str = "source_verifier",
        provider_id: str | None = None,
        group_ids: Iterable[str] | None = None,
        force: bool = False,
        from_submitted_at: str | None = None,
        until_submitted_at: str | None = None,
    ) -> dict[str, Any]:
        if actor != "source_verifier":
            raise ScholarlyPortfolioError("only the source verifier may refresh the scholarly portfolio")
        config = self._config()
        groups = self._groups(group_ids)
        if not groups:
            raise ScholarlyPortfolioError("no active watchlists selected")
        started = utc_now()
        run_id = str(uuid4())
        existing_keys = self._existing_card_keys()
        now_dt = datetime.now(timezone.utc)
        recent_runs = self.store.query(["scholarly_portfolio_run"], max_sensitivity="private", limit=1000)
        last_group_completed: dict[str, datetime] = {}
        for previous in recent_runs:
            try:
                completed_at = _parse_time(previous["payload"].get("completed_at", ""))
            except (TypeError, ValueError):
                continue
            for previous_group in previous["payload"].get("group_results", []):
                group_id = previous_group.get("group_id")
                if previous_group.get("status") == "completed" and group_id:
                    last_group_completed[group_id] = max(last_group_completed.get(group_id, completed_at), completed_at)
        tier_caps = {
            1: int(config.get("caps", {}).get("tier_1_per_run", 12)),
            2: int(config.get("caps", {}).get("tier_2_per_run", 8)),
            3: int(config.get("caps", {}).get("tier_3_per_run", 5)),
        }
        selected_counts = {1: 0, 2: 0, 3: 0}
        global_selected = 0
        open_cards = sum(
            1 for row in self.store.query(["scholarly_opportunity_card"], max_sensitivity="ordinary", limit=10000)
            if row["payload"].get("review_state") not in {"discarded", "published"}
        )
        global_cap = int(config.get("caps", {}).get("global_daily_candidates", 50))
        open_cap = int(config.get("caps", {}).get("global_open_cards", 100))
        group_results: list[dict[str, Any]] = []
        card_ids: list[str] = []
        totals = {key: 0 for key in ["observed", "eligible", "excluded", "duplicates", "deferred", "created_cards", "errors"]}
        candidates: list[tuple[dict[str, Any], dict[str, Any], str]] = []
        statuses: list[str] = []

        for group in groups:
            result = {"group_id": group["id"], "tier": int(group["tier"]), "status": "completed", "discovery_id": None, "observed": 0, "eligible": 0, "excluded": 0, "duplicates": 0, "deferred": 0, "created_cards": 0, "error": None}
            previous_at = last_group_completed.get(group["id"])
            if not force and previous_at and now_dt - previous_at < timedelta(days=int(group.get("cadence_days") or 1)):
                result["status"] = "skipped"
                result["error"] = "not_due"
                group_results.append(result)
                continue
            try:
                start = from_submitted_at
                end = until_submitted_at
                if not start and not end:
                    end_dt = datetime.now(timezone.utc)
                    start_dt = end_dt - timedelta(days=int(group.get("cadence_days") or config.get("default_lookback_days", 7)))
                    start, end = start_dt.isoformat(), end_dt.isoformat()
                discovery_id = self.scholarly_gateway.discover_publications(
                    grant_id,
                    actor=actor,
                    query=group["query"],
                    provider_id=provider_id or config.get("default_provider_id"),
                    max_results=min(100, int(group.get("max_results", 10))),
                    from_submitted_at=start,
                    until_submitted_at=end,
                    use_cache=True,
                )
                result["discovery_id"] = discovery_id
                row = self.store.get(discovery_id)
                records = list((row or {}).get("payload", {}).get("records") or [])
                result["observed"] = len(records)
                totals["observed"] += len(records)
                for record in records:
                    reasons = self._hard_exclusion_reasons(record, config, group)
                    if reasons or not self._matches_group(record, group):
                        result["excluded"] += 1
                        totals["excluded"] += 1
                        continue
                    key = _canonical_arxiv_key(record)
                    if key in existing_keys:
                        result["duplicates"] += 1
                        totals["duplicates"] += 1
                        continue
                    candidates.append((record, group, discovery_id))
                    result["eligible"] += 1
                    totals["eligible"] += 1
            except Exception as exc:
                result["status"] = "failed"
                result["error"] = f"{type(exc).__name__}: {_safe_text(exc, 450)}"
                totals["errors"] += 1
                statuses.append("failed")
            group_results.append(result)

        candidates.sort(key=lambda item: (int(item[1].get("tier", 3)), -int(item[1].get("priority", 0)), item[0].get("updated_at", ""), item[0].get("arxiv_id", "")))
        seen_canonical: set[str] = set()
        for record, group, discovery_id in candidates:
            canonical = str(record.get("arxiv_id", "")).casefold()
            if canonical in seen_canonical:
                totals["duplicates"] += 1
                continue
            seen_canonical.add(canonical)
            tier = int(group.get("tier", 3))
            if selected_counts[tier] >= tier_caps[tier] or global_selected >= global_cap or open_cards + global_selected >= open_cap:
                totals["deferred"] += 1
                for row in group_results:
                    if row["group_id"] == group["id"]:
                        row["deferred"] += 1
                        break
                continue
            card = self._new_card(record, group, discovery_id, config, run_id)
            card_id = self.store.put("scholarly_opportunity_card", card, sensitivity="ordinary", privacy_mode="normal", actor=actor)
            self.store.link(card_id, discovery_id, "derived_into", actor=actor)
            selected_counts[tier] += 1
            global_selected += 1
            card_ids.append(card_id)
            existing_keys.add(_canonical_arxiv_key(record))
            totals["created_cards"] += 1
            for row in group_results:
                if row["group_id"] == group["id"]:
                    row["created_cards"] += 1
                    break

        run_status = "completed" if not statuses and not totals["errors"] else ("partial" if card_ids or totals["observed"] else "failed")
        payload = {
            "run_id": run_id,
            "portfolio_id": config["portfolio_id"],
            "provider_id": provider_id or config.get("default_provider_id"),
            "grant_id": grant_id,
            "status": run_status,
            "started_at": started,
            "completed_at": utc_now(),
            "group_results": group_results,
            "card_ids": card_ids,
            "counts": totals,
            "raw_content_persisted": False,
            "automatic_application": False,
            "initiated_by": actor,
        }
        self.store.put("scholarly_portfolio_run", payload, object_id=run_id, sensitivity="private", privacy_mode="private", actor=actor)
        for group in group_results:
            if group.get("discovery_id"):
                self.store.link(run_id, group["discovery_id"], "has_run", actor=actor)
        for card_id in card_ids:
            self.store.link(run_id, card_id, "produced", actor=actor)
        return {"run_id": run_id, **payload}

    def cards(self, *, states: Iterable[str] | None = None, limit: int = 500) -> list[dict[str, Any]]:
        rows = self.store.query(["scholarly_opportunity_card"], max_sensitivity="ordinary", limit=limit)
        allowed = set(states or [])
        if allowed:
            rows = [row for row in rows if row["payload"].get("review_state") in allowed]
        return rows

    def review_card(self, card_id: str, decision: str, *, principal: str, notes: str | None = None) -> dict[str, Any]:
        if principal != "user":
            raise PermissionError("opportunity-card review requires the user")
        if decision not in _REVIEW_DECISIONS:
            raise ScholarlyPortfolioError("unsupported opportunity-card decision")
        row = self.store.get(card_id)
        if not row or row["object_type"] != "scholarly_opportunity_card":
            raise ScholarlyPortfolioError("opportunity card not found")
        payload = dict(row["payload"])
        next_state = _REVIEW_DECISIONS[decision]
        if decision == "publish" and payload.get("review_state") not in {"human_reviewed", "published"}:
            raise ScholarlyPortfolioError("only human-reviewed cards may be published")
        now = utc_now()
        payload["review_state"] = next_state
        payload["review_decision"] = decision
        route_by_decision = {
            "second-look": "review-thread",
            "reproduce": "review-thread",
            "prototype": "review-thread",
            "monitor": "weekly-digest",
            "defer": "none",
            "discard": "none",
            "publish": "weekly-digest",
        }
        if decision in route_by_decision:
            payload["buzz_route"] = route_by_decision[decision]
        if notes:
            payload["review_notes"] = [*payload.get("review_notes", []), _safe_text(notes)]
        payload["updated_at"] = now
        if next_state == "human_reviewed":
            payload["reviewed_at"] = now
            if decision == "publish":
                payload["publication_state"] = "approved"
        self.store.put("scholarly_opportunity_card", payload, object_id=card_id, sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=principal)
        return {"card_id": card_id, "review_state": next_state, "decision": decision}

    def assess_card(
        self,
        card_id: str,
        *,
        principal: str,
        capability_delta: str,
        why_now: str = "",
        confidence: str = "low",
        scoring: dict[str, Any] | None = None,
        scientific_outcomes: Iterable[str] | None = None,
        business_outcomes: Iterable[str] | None = None,
        limitations: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        if principal != "user":
            raise PermissionError("opportunity-card assessment requires the user")
        if confidence not in {"low", "medium", "high"}:
            raise ScholarlyPortfolioError("invalid opportunity-card confidence")
        row = self.store.get(card_id)
        if not row or row["object_type"] != "scholarly_opportunity_card":
            raise ScholarlyPortfolioError("opportunity card not found")
        payload = dict(row["payload"])
        fields = {
            "capability_delta": _safe_text(capability_delta),
            "why_now": _safe_text(why_now),
            "confidence": confidence,
        }
        if scoring is not None:
            allowed = {"capability_delta", "evidence_quality", "artifact_openness", "composability", "follow_on_velocity", "opportunity_value", "scientific_follow_up", "visibility_signal", "false_positive_risk"}
            if set(scoring) - allowed:
                raise ScholarlyPortfolioError("unknown opportunity-card scoring dimension")
            normalized = dict(payload["scoring"])
            for key, value in scoring.items():
                value_int = int(value)
                if not 0 <= value_int <= 5:
                    raise ScholarlyPortfolioError("opportunity-card scores must be between 0 and 5")
                normalized[key] = value_int
            fields["scoring"] = normalized
            s = normalized
            fields["advisory_score"] = float(
                2 * s["capability_delta"] + 2 * s["evidence_quality"]
                + s["artifact_openness"] + s["composability"]
                + s["follow_on_velocity"] + s["opportunity_value"]
                + s["scientific_follow_up"] + s["visibility_signal"]
                - 2 * s["false_positive_risk"]
            )
        if scientific_outcomes is not None:
            fields["scientific_outcomes"] = [_safe_text(item, 300) for item in list(scientific_outcomes)[:20]]
        if business_outcomes is not None:
            fields["business_outcomes"] = [_safe_text(item, 300) for item in list(business_outcomes)[:20]]
        if limitations is not None:
            fields["limitations"] = [_safe_text(item, 1000) for item in list(limitations)[:50]]
        payload.update(fields)
        payload["updated_at"] = utc_now()
        self.store.put("scholarly_opportunity_card", payload, object_id=card_id, sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=principal)
        return {"card_id": card_id, "advisory_score": payload["advisory_score"], "confidence": payload["confidence"]}

    def render_digest(self, *, card_ids: Iterable[str] | None = None, title: str = "Scholarly Breakthrough Digest") -> tuple[str, list[str], dict[str, Any]]:
        wanted = list(dict.fromkeys(card_ids or []))
        rows = self.cards(states={"human_reviewed", "published"}, limit=500)
        if wanted:
            selected = [row for row in rows if row["id"] in set(wanted)]
        else:
            selected = rows[:25]
        if not selected:
            raise ScholarlyPortfolioError("no human-reviewed opportunity cards are ready for publication")
        selected.sort(key=lambda row: (-int(row["payload"].get("priority", 0)), row["payload"].get("title", "")))
        ids = [row["id"] for row in selected]
        # Keep the blank-line shape used by the earlier timestamp-stripped
        # idempotency hash so existing local publication receipts remain stable.
        lines = [f"# {_markdown_text(title, 500)}", "", "", "Reviewed opportunity cards:", ""]
        records = []
        for index, row in enumerate(selected, 1):
            card = row["payload"]
            lines.extend([
                f"## {index}. {_markdown_text(card['title'], 1000)}",
                f"- **Watchlist:** `{_markdown_text(card['group_id'], 200)}` (Tier {card['tier']})",
                f"- **arXiv:** [{_markdown_text(card['arxiv_id'], 100)}]({card['abs_url']})",
                f"- **Categories:** {_markdown_text(', '.join(card['categories']), 500)}",
                f"- **Confidence:** {_markdown_text(card['confidence'], 50)} · **Advisory score:** {card['advisory_score']}",
                f"- **Capability delta:** {_markdown_text(card['capability_delta'] or 'Not yet assessed; this is a review prompt.')}",
                f"- **Scientific outcomes:** {_markdown_text(', '.join(card['scientific_outcomes']) or 'To be assessed.', 2000)}",
                f"- **Business/product outcomes:** {_markdown_text(', '.join(card['business_outcomes']) or 'To be assessed.', 2000)}",
                f"- **Limitations:** {_markdown_text('; '.join(card['limitations']), 3000)}",
                "",
            ])
            records.append({"card_id": row["id"], "title": card["title"], "arxiv_id": card["arxiv_id"], "abs_url": card["abs_url"], "review_state": card["review_state"]})
        return "\n".join(lines) + "\n", ids, {"title": title, "cards": records}

    def publish_digest(
        self,
        *,
        principal: str,
        card_ids: Iterable[str] | None = None,
        title: str = "Scholarly Breakthrough Digest",
        external_approval_sha256: str | None = None,
    ) -> dict[str, Any]:
        if principal != "user":
            raise PermissionError("publishing a scholarly digest requires the user")
        config = self._config()
        markdown, ids, summary = self.render_digest(card_ids=card_ids, title=title)
        markdown_sha256 = _sha256_markdown(markdown)
        delivery = dict(config.get("delivery") or {})
        if delivery.get("mode") == "buzz_cli" and bool(delivery.get("external_delivery_enabled")):
            approval = str(external_approval_sha256 or "").casefold()
            if not re.fullmatch(r"[0-9a-f]{64}", approval) or approval != markdown_sha256:
                raise ScholarlyPortfolioError(
                    "external Buzz delivery requires --confirm-reviewed-sha256 matching the exact digest"
                )
        idempotency_key = _sha256_text(json.dumps({
            "portfolio_id": config["portfolio_id"],
            "card_ids": ids,
            "title": title,
            "markdown_sha256": markdown_sha256,
        }, sort_keys=True))
        existing = next(
            (
                row for row in self.store.query(
                    ["scholarly_buzz_publication"], max_sensitivity="ordinary", limit=500
                )
                if row["payload"].get("idempotency_key") == idempotency_key
            ),
            None,
        )
        if existing and existing["payload"].get("delivery_status") in {"local_ready", "sent"}:
            return {"publication_id": existing["id"], "status": "already_published", **existing["payload"]}
        publication_id = existing["id"] if existing else str(uuid4())
        summary["publication_id"] = publication_id
        summary["portfolio_id"] = config["portfolio_id"]
        summary["generated_at"] = utc_now()
        delivery = BuzzPublicationAdapter(self.root, config).publish(title=title, markdown=markdown, payload=summary)
        payload = {
            "publication_id": publication_id,
            "portfolio_id": config["portfolio_id"],
            "card_ids": ids,
            "title": title,
            "delivery_mode": delivery["delivery_mode"],
            "delivery_status": delivery["delivery_status"],
            "idempotency_key": idempotency_key,
            "markdown_sha256": delivery["markdown_sha256"],
            "markdown_path": delivery["markdown_path"],
            "json_path": delivery["json_path"],
            "external_delivery": bool(delivery.get("event_id")),
            "buzz_event_id": delivery.get("event_id"),
            "delivery_message": delivery["message"],
            "created_at": utc_now(),
            "created_by": principal,
        }
        self.store.put("scholarly_buzz_publication", payload, object_id=publication_id, sensitivity="ordinary", privacy_mode="normal", actor=principal)
        card_publication_state = {
            "sent": "sent",
            "local_ready": "outbox_ready",
            "blocked": "blocked",
            "failed": "failed",
        }[delivery["delivery_status"]]
        for card_id in ids:
            row = self.store.get(card_id)
            if row:
                updated = dict(row["payload"])
                updated["buzz_route"] = "weekly-digest"
                updated["publication_id"] = publication_id
                updated["publication_state"] = card_publication_state
                if delivery["delivery_status"] == "sent":
                    updated["published_to_buzz_at"] = utc_now()
                    updated["review_state"] = "published"
                updated["updated_at"] = utc_now()
                self.store.put("scholarly_opportunity_card", updated, object_id=card_id, sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=principal)
                self.store.link(publication_id, card_id, "summarized_into", actor=principal)
        return {"publication_id": publication_id, **payload}
