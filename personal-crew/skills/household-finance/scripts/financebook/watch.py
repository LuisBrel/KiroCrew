"""Deterministic, owner-configured finance threshold checks.

No model is called. A config is disabled unless the owner has explicitly supplied
and confirmed every threshold, schedule and delivery target.
"""

from __future__ import annotations

import hashlib
import json
import os
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import core

CONFIG_SCHEMA = 1
MAX_EVENTS = 100
CLAIM_TTL = timedelta(minutes=15)


class WatchError(core.FinanceError):
    """A finance watcher configuration or state cannot run safely."""


@contextmanager
def _state_lock(root: str | Path | None):
    path = default_state_path(root).with_suffix(".lock")
    core._private_dir(path.parent)
    with path.open("a+", encoding="utf-8") as handle:
        try:
            path.chmod(0o600)
        except OSError:
            pass
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _read_state(root: str | Path | None) -> dict:
    path = default_state_path(root)
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def default_config_path(root: str | Path | None = None) -> Path:
    return core.data_root(root) / "alerts" / "budget-watch" / "config.json"


def default_state_path(root: str | Path | None = None) -> Path:
    return core.data_root(root) / "alerts" / "budget-watch" / "state.json"


def _number(value: object, label: str, *, minimum: float = 0) -> float:
    number = core._number(value, label, nonnegative=True)
    if number < minimum:
        raise WatchError(f"{label} must be at least {minimum:g}")
    return number


def validate_config(raw: object) -> dict:
    if not isinstance(raw, dict):
        raise WatchError("watcher config must be a JSON object")
    core._reject_secret_keys(raw, "watcher")
    allowed = {
        "schema",
        "slug",
        "enabled",
        "owner_confirmed",
        "schedule",
        "delivery",
        "thresholds",
    }
    if set(raw) - allowed:
        raise WatchError("watcher config contains an unknown field")
    if raw.get("schema", CONFIG_SCHEMA) != CONFIG_SCHEMA:
        raise WatchError("watcher schema must be 1")
    if raw.get("slug") != "budget-watch":
        raise WatchError("watcher slug must be budget-watch")
    enabled = raw.get("enabled", False)
    confirmed = raw.get("owner_confirmed", False)
    if not isinstance(enabled, bool) or not isinstance(confirmed, bool):
        raise WatchError("enabled and owner_confirmed must be booleans")
    if enabled and not confirmed:
        raise WatchError(
            "watcher cannot be enabled without an exact owner-confirmed configuration"
        )
    schedule = raw.get("schedule")
    if not isinstance(schedule, dict) or set(schedule) != {"every_minutes"}:
        raise WatchError("schedule must contain only every_minutes")
    every_minutes = core._integer(
        schedule.get("every_minutes"),
        "schedule.every_minutes",
        minimum=15,
        maximum=10_080,
    )
    delivery = raw.get("delivery")
    if not isinstance(delivery, dict) or set(delivery) != {
        "mode",
        "cooldown_minutes",
    }:
        raise WatchError("delivery must contain mode and cooldown_minutes")
    if delivery.get("mode") != "owner-imessage":
        raise WatchError("delivery mode must be owner-imessage")
    cooldown = core._integer(
        delivery.get("cooldown_minutes"),
        "delivery.cooldown_minutes",
        minimum=0,
        maximum=10_080,
    )
    thresholds = raw.get("thresholds")
    if not isinstance(thresholds, dict):
        raise WatchError("thresholds must be an object")
    allowed_thresholds = {
        "budget_usage_percent",
        "bill_increase_percent",
        "unusual_consumption",
        "upcoming_installments",
        "overdue_payments",
        "savings_opportunities",
    }
    if set(thresholds) - allowed_thresholds:
        raise WatchError("thresholds contain an unsupported rule")
    clean_thresholds: dict = {}
    budget_rows = thresholds.get("budget_usage_percent") or []
    if not isinstance(budget_rows, list) or len(budget_rows) > 50:
        raise WatchError("budget_usage_percent must be a bounded list")
    clean_thresholds["budget_usage_percent"] = []
    for row in budget_rows:
        if not isinstance(row, dict) or set(row) != {"budget_id", "threshold_percent"}:
            raise WatchError("budget threshold fields are invalid")
        clean_thresholds["budget_usage_percent"].append(
            {
                "budget_id": core._id(row.get("budget_id"), "budget_id"),
                "threshold_percent": _number(
                    row.get("threshold_percent"),
                    "budget threshold_percent",
                    minimum=1,
                ),
            }
        )
    bill_rows = thresholds.get("bill_increase_percent") or []
    if not isinstance(bill_rows, list) or len(bill_rows) > 20:
        raise WatchError("bill_increase_percent must be a bounded list")
    clean_thresholds["bill_increase_percent"] = []
    for row in bill_rows:
        if not isinstance(row, dict) or set(row) != {
            "provider_id",
            "threshold_percent",
        }:
            raise WatchError("bill increase threshold fields are invalid")
        clean_thresholds["bill_increase_percent"].append(
            {
                "provider_id": core._id(row.get("provider_id"), "provider_id"),
                "threshold_percent": _number(
                    row.get("threshold_percent"),
                    "bill threshold_percent",
                    minimum=1,
                ),
            }
        )
    unusual = thresholds.get("unusual_consumption") or {}
    if not isinstance(unusual, dict) or set(unusual) - {"minimum_kwh"}:
        raise WatchError("unusual_consumption fields are invalid")
    clean_thresholds["unusual_consumption"] = (
        {"minimum_kwh": _number(unusual["minimum_kwh"], "minimum_kwh", minimum=0.1)}
        if "minimum_kwh" in unusual
        else {}
    )
    upcoming = thresholds.get("upcoming_installments") or {}
    if not isinstance(upcoming, dict) or set(upcoming) - {"days_before"}:
        raise WatchError("upcoming_installments fields are invalid")
    clean_thresholds["upcoming_installments"] = (
        {
            "days_before": core._integer(
                upcoming.get("days_before"),
                "days_before",
                minimum=1,
                maximum=90,
            )
        }
        if upcoming
        else {}
    )
    overdue = thresholds.get("overdue_payments", False)
    if not isinstance(overdue, bool):
        raise WatchError("overdue_payments must be a boolean")
    clean_thresholds["overdue_payments"] = overdue
    savings = thresholds.get("savings_opportunities") or {}
    if not isinstance(savings, dict) or set(savings) - {"minimum_monthly_amount"}:
        raise WatchError("savings_opportunities fields are invalid")
    clean_thresholds["savings_opportunities"] = (
        {
            "minimum_monthly_amount": _number(
                savings["minimum_monthly_amount"],
                "minimum_monthly_amount",
                minimum=0.01,
            )
        }
        if "minimum_monthly_amount" in savings
        else {}
    )
    if not any(
        value
        for value in clean_thresholds.values()
        if value not in (False, {}, [])
    ):
        raise WatchError("at least one owner-configured threshold is required")
    return {
        "schema": CONFIG_SCHEMA,
        "slug": "budget-watch",
        "enabled": enabled,
        "owner_confirmed": confirmed,
        "schedule": {"every_minutes": every_minutes},
        "delivery": {"mode": "owner-imessage", "cooldown_minutes": cooldown},
        "thresholds": clean_thresholds,
    }


def install_config(
    root: str | Path | None,
    source: str | Path,
    *,
    replace: bool = False,
) -> dict:
    path = Path(source).expanduser()
    if not path.is_file():
        raise WatchError("watcher config file is missing")
    if path.stat().st_size > 256 * 1024:
        raise WatchError("watcher config is too large")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise WatchError("watcher config is unreadable") from None
    config = validate_config(raw)
    # Installation never enables a new watcher. Enabling is a separate exact owner
    # configuration readback and is not provided by this installer.
    config["enabled"] = False
    destination = default_config_path(root)
    core._private_dir(destination.parent)
    if destination.exists() and not replace:
        raise WatchError("watcher config exists; review and replace explicitly")
    if destination.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = destination.with_name(f"config.superseded-{stamp}.json")
        destination.replace(backup)
    core._atomic_json(destination, config)
    return {
        "ok": True,
        "slug": config["slug"],
        "enabled": False,
        "schedule": config["schedule"],
        "delivery": config["delivery"],
        "path": "$DATA/finance/alerts/budget-watch/config.json",
    }


def _event_id(kind: str, identity: str) -> str:
    return hashlib.sha256(f"{kind}:{identity}".encode("utf-8")).hexdigest()[:20]


def _threshold_events(analysis: dict, config: dict, now: datetime) -> list[dict]:
    thresholds = config["thresholds"]
    events: list[dict] = []
    budgets = {row["id"]: row for row in analysis.get("budgets") or []}
    for rule in thresholds["budget_usage_percent"]:
        row = budgets.get(rule["budget_id"])
        if not row or not row.get("budget"):
            continue
        percent = float(row["spent"]) / float(row["budget"]) * 100
        if percent >= rule["threshold_percent"]:
            events.append(
                {
                    "id": _event_id("budget", rule["budget_id"] + now.date().isoformat()),
                    "kind": "budget_usage",
                    "label": f"Budget {row['category']} reached {percent:.1f}%.",
                    "observed_percent": round(percent, 1),
                    "threshold_percent": rule["threshold_percent"],
                }
            )
    latest = analysis.get("latest_bill")
    for rule in thresholds["bill_increase_percent"]:
        if not latest or latest.get("provider_id") != rule["provider_id"]:
            continue
        baseline = (analysis.get("bill_baseline") or {}).get("median_amount")
        if not baseline:
            continue
        percent = (float(latest["amount"]) - float(baseline)) / float(baseline) * 100
        if percent >= rule["threshold_percent"]:
            events.append(
                {
                    "id": _event_id("bill", latest["id"]),
                    "kind": "bill_increase",
                    "label": f"The latest bill increased {percent:.1f}% over the recorded median.",
                    "observed_percent": round(percent, 1),
                    "threshold_percent": rule["threshold_percent"],
                }
            )
    minimum_kwh = thresholds["unusual_consumption"].get("minimum_kwh")
    if minimum_kwh is not None:
        for row in analysis.get("anomalies") or []:
            if row.get("kind") not in {
                "usage_spike",
                "usage_during_reported_absence",
                "usage_while_protection_off_or_empty",
            }:
                continue
            if float(row.get("kwh") or 0) < minimum_kwh:
                continue
            identity = str(
                row.get("date")
                or row.get("absence_id")
                or row.get("event_id")
                or len(events)
            )
            events.append(
                {
                    "id": _event_id("usage", identity),
                    "kind": "unusual_consumption",
                    "label": f"Recorded unusual consumption: {row.get('kwh')} kWh.",
                    "observed_kwh": row.get("kwh"),
                    "minimum_kwh": minimum_kwh,
                }
            )
    days_before = thresholds["upcoming_installments"].get("days_before")
    if days_before:
        cutoff = now.date() + timedelta(days=days_before)
        for row in (analysis.get("obligations") or {}).get("next_90_days") or []:
            due = date.fromisoformat(row["due_date"])
            if now.date() <= due <= cutoff:
                events.append(
                    {
                        "id": _event_id(
                            "installment",
                            f"{row['id']}:{row['due_date']}",
                        ),
                        "kind": "upcoming_installment",
                        "label": f"{row['name']} is due {row['due_date']}.",
                        "due_date": row["due_date"],
                    }
                )
    if thresholds["overdue_payments"]:
        for row in (analysis.get("payments") or {}).get("overdue") or []:
            events.append(
                {
                    "id": _event_id("overdue", row["bill_id"]),
                    "kind": "overdue_payment",
                    "label": f"A recorded bill payment is overdue since {row['due_date']}.",
                    "due_date": row["due_date"],
                }
            )
        for row in (analysis.get("obligations") or {}).get("overdue") or []:
            events.append(
                {
                    "id": _event_id("overdue-obligation", row["id"]),
                    "kind": "overdue_payment",
                    "label": f"{row['name']} has a recorded past-due instalment.",
                    "due_date": row["due_date"],
                }
            )
    minimum_saving = thresholds["savings_opportunities"].get(
        "minimum_monthly_amount"
    )
    if minimum_saving is not None:
        for row in analysis.get("savings_candidates") or []:
            amount = row.get("monthly_equivalent")
            if isinstance(amount, (int, float)) and amount >= minimum_saving:
                identity = str(row.get("id") or row.get("name") or row.get("category"))
                events.append(
                    {
                        "id": _event_id("saving", identity),
                        "kind": "savings_opportunity",
                        "label": "A recorded recurring cost meets the owner's review threshold.",
                        "observed_monthly_amount": amount,
                        "minimum_monthly_amount": minimum_saving,
                    }
                )
    return events[:MAX_EVENTS]


def check(
    root: str | Path | None,
    *,
    now: datetime | None = None,
    preview: bool = True,
) -> dict:
    path = default_config_path(root)
    if not path.is_file():
        return {
            "ok": True,
            "enabled": False,
            "events": 0,
            "status": "disabled-no-config",
        }
    try:
        config = validate_config(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        raise WatchError("watcher config is unreadable") from exc
    if not config["enabled"]:
        return {
            "ok": True,
            "enabled": False,
            "events": 0,
            "status": "disabled",
        }
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    ledger = core.load_ledger(root)
    analysis = core.analyze(ledger, as_of=now)
    events = _threshold_events(analysis, config, now)
    state_path = default_state_path(root)
    cooldown = timedelta(minutes=config["delivery"]["cooldown_minutes"])

    def pending_from(state: dict) -> list[dict]:
        sent = state.get("sent") if isinstance(state.get("sent"), dict) else {}
        claims = state.get("claims") if isinstance(state.get("claims"), dict) else {}
        pending = []
        for event in events:
            prior = sent.get(event["id"])
            if prior:
                try:
                    at = datetime.fromisoformat(str(prior).replace("Z", "+00:00"))
                except ValueError:
                    at = None
                if at and now - at < cooldown:
                    continue
            claimed = claims.get(event["id"])
            if claimed and not preview:
                try:
                    claimed_at = datetime.fromisoformat(
                        str(claimed).replace("Z", "+00:00")
                    )
                except ValueError:
                    claimed_at = None
                if claimed_at and now - claimed_at < CLAIM_TTL:
                    continue
            pending.append(event)
        return pending

    if preview:
        pending = pending_from(_read_state(root))
    else:
        with _state_lock(root):
            state = _read_state(root)
            pending = pending_from(state)
            claims = (
                state.get("claims") if isinstance(state.get("claims"), dict) else {}
            )
            claimed_at = now.isoformat(timespec="seconds")
            for event in pending:
                claims[event["id"]] = claimed_at
            state["schema"] = 1
            state["last_ok_at"] = claimed_at
            state["last_good_analysis_at"] = analysis["generated_at"]
            state["claims"] = dict(sorted(claims.items())[-500:])
            core._atomic_json(state_path, state)
    return {
        "ok": True,
        "enabled": True,
        "events": len(events),
        "pending": pending,
        "status": "ready" if pending else "quiet",
        "last_good_analysis_at": analysis["generated_at"],
        "checked_at": now.isoformat(timespec="seconds"),
    }


def acknowledge(
    root: str | Path | None,
    events: list[dict],
    *,
    now: datetime | None = None,
) -> None:
    if not isinstance(events, list):
        raise WatchError("watcher acknowledgement must be a list")
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    path = default_state_path(root)
    with _state_lock(root):
        prior = _read_state(root)
        sent = prior.get("sent") if isinstance(prior.get("sent"), dict) else {}
        claims = prior.get("claims") if isinstance(prior.get("claims"), dict) else {}
        for event in events:
            if isinstance(event, dict) and core.ID_RE.fullmatch(
                str(event.get("id") or "")
            ):
                sent[event["id"]] = now.isoformat(timespec="seconds")
                claims.pop(event["id"], None)
        core._atomic_json(
            path,
            {
                "schema": 1,
                "last_ok_at": now.isoformat(timespec="seconds"),
                "last_good_analysis_at": prior.get("last_good_analysis_at"),
                "events": events[-50:],
                "sent": dict(sorted(sent.items())[-500:]),
                "claims": claims,
            },
        )


def release(
    root: str | Path | None,
    events: list[dict],
) -> None:
    """Release failed delivery claims so the next run can retry."""
    if not isinstance(events, list):
        raise WatchError("watcher release must be a list")
    with _state_lock(root):
        state = _read_state(root)
        claims = state.get("claims") if isinstance(state.get("claims"), dict) else {}
        for event in events:
            if isinstance(event, dict):
                claims.pop(str(event.get("id") or ""), None)
        state["schema"] = 1
        state["claims"] = claims
        core._atomic_json(default_state_path(root), state)


def mark_failure(root: str | Path | None, reason: str) -> None:
    path = default_state_path(root)
    with _state_lock(root):
        prior = _read_state(root)
        prior["last_failure_at"] = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )
        prior["last_failure_reason"] = "checks-failed"
        core._atomic_json(path, prior)
