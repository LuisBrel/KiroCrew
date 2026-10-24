"""Deterministic, local-only household finance storage and analysis.

The module stores bills, usage intervals, payments, expenses, debts, recurring
payments and budgets in one private ledger. It never contacts a provider and
never handles credentials or payment-card data.
"""

from __future__ import annotations

import csv
import hashlib
import json
import mimetypes
import os
import re
import shutil
import statistics
import tempfile
from collections.abc import Iterable
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

SCHEMA = 2
ENV_DATA_DIR = "FINANCE_DATA_DIR"
APP_ROOT = Path(__file__).resolve().parents[4]
MAX_INPUT_BYTES = 20 * 1024 * 1024
MAX_ROWS_PER_IMPORT = 100_000
MAX_TEXT = 500
MAX_LINE_ITEMS = 30
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
MONTHLY_FACTORS = {
    "daily": Decimal("30.4375"),
    "weekly": Decimal("4.34524"),
    "monthly": Decimal(1),
    "quarterly": Decimal("0.333333"),
    "yearly": Decimal("0.0833333"),
}
FORBIDDEN_KEY_PARTS = {
    "password",
    "passwd",
    "secret",
    "token",
    "cookie",
    "authorization",
    "credential",
    "card_number",
    "cardnumber",
    "cvv",
    "cvc",
    "pin",
    "iban",
    "account_number",
    "routing_number",
    "sort_code",
}
ROOT_KEYS = {
    "schema",
    "currency",
    "providers",
    "bills",
    "meter_readings",
    "usage",
    "payments",
    "expenses",
    "obligations",
    "recurring",
    "budgets",
    "absences",
    "service_terms",
    "protection_events",
    "provider_messages",
    "consumption_profiles",
}
ROW_FIELDS = {
    "providers": {"id", "name", "kind", "account_ref"},
    "bills": {
        "id",
        "provider_id",
        "period_start",
        "period_end",
        "issue_date",
        "due_date",
        "amount",
        "currency",
        "usage_kwh",
        "status",
        "estimated",
        "paid_amount",
        "payment_status",
        "line_items",
        "adjustments",
        "source",
    },
    "meter_readings": {
        "id",
        "provider_id",
        "cups",
        "meter_serial",
        "at",
        "reading_kwh",
        "kind",
        "source",
    },
    "usage": {
        "id",
        "provider_id",
        "cups",
        "start",
        "end",
        "kwh",
        "cost",
        "currency",
        "resolution",
        "price_period",
        "source",
    },
    "payments": {
        "id",
        "bill_id",
        "date",
        "amount",
        "currency",
        "status",
        "method_label",
        "source",
    },
    "expenses": {
        "id",
        "date",
        "category",
        "description",
        "amount",
        "currency",
        "recurring_id",
        "source",
    },
    "obligations": {
        "id",
        "name",
        "kind",
        "currency",
        "remaining_principal",
        "installment_amount",
        "annual_rate_percent",
        "next_due",
        "remaining_installments",
        "cadence",
        "payment_plan",
        "status",
    },
    "recurring": {
        "id",
        "name",
        "category",
        "amount",
        "currency",
        "cadence",
        "next_due",
        "status",
    },
    "budgets": {
        "id",
        "category",
        "period_start",
        "period_end",
        "amount",
        "currency",
    },
    "absences": {"id", "label", "start", "end", "source"},
    "service_terms": {
        "id",
        "provider_id",
        "effective_from",
        "effective_to",
        "tariff",
        "access_tariff",
        "commercial_product",
        "contracted_power_kw",
        "contracted_power_p1_kw",
        "contracted_power_p2_kw",
        "meter_serial",
        "billing_frequency",
        "source",
    },
    "protection_events": {
        "id",
        "provider_id",
        "start",
        "end",
        "kind",
        "note",
        "source",
    },
    "provider_messages": {
        "id",
        "provider_id",
        "date",
        "kind",
        "reference",
        "summary",
        "response",
        "source",
    },
    "consumption_profiles": {
        "id",
        "provider_id",
        "from",
        "to",
        "hourly_average",
        "weekday_hourly_average",
        "source",
    },
}

HIGH_RISK_ACTIONS = {
    "payment": {
        "label": "Pay a bill or instalment",
        "reason": "Money leaves the owner's account and cannot be undone by this app.",
    },
    "complaint_or_inspection": {
        "label": "Send a complaint or accept an inspection charge",
        "reason": "This creates or accepts an external obligation with the provider.",
    },
    "tariff_or_power_change": {
        "label": "Change the tariff or contracted power",
        "reason": "This changes the supply contract and may affect future bills.",
    },
    "debt_or_credit_application": {
        "label": "Apply for debt or credit",
        "reason": "This creates a new financial commitment and may affect the owner's credit.",
    },
    "bank_change": {
        "label": "Change bank or payment details",
        "reason": "This changes where money is collected and is a credential-adjacent action.",
    },
}


class FinanceError(ValueError):
    """Unsafe, malformed or inconsistent finance input."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(value: datetime) -> str:
    return (
        value.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def data_root(override: str | Path | None = None) -> Path:
    configured = (
        Path(override).expanduser()
        if override
        else Path(os.environ.get(ENV_DATA_DIR) or (APP_ROOT / "data" / "finance"))
    )
    return configured


def ledger_path(root: str | Path | None = None) -> Path:
    return data_root(root) / "ledger.json"


def _private_dir(path: Path) -> None:
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def _atomic_text(path: Path, text: str) -> None:
    _private_dir(path.parent)
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(text, encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(path)


def _atomic_json(path: Path, value: Any) -> None:
    _atomic_text(
        path, json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


@contextmanager
def ledger_lock(root: str | Path | None = None):
    """Serialize read-merge-write mutations of the private ledger."""
    path = data_root(root) / ".ledger.lock"
    _private_dir(path.parent)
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


def _empty_ledger(currency: str = "EUR") -> dict:
    return {
        "schema": SCHEMA,
        "currency": _currency(currency),
        "created_at": iso(utc_now()),
        "updated_at": iso(utc_now()),
        "providers": [],
        "bills": [],
        "meter_readings": [],
        "usage": [],
        "payments": [],
        "expenses": [],
        "obligations": [],
        "recurring": [],
        "budgets": [],
        "absences": [],
        "service_terms": [],
        "protection_events": [],
        "provider_messages": [],
        "consumption_profiles": [],
        "documents": [],
        "imports": [],
    }


def init_ledger(root: str | Path | None = None, currency: str = "EUR") -> dict:
    target = ledger_path(root)
    with ledger_lock(root):
        if target.exists():
            return load_ledger(root)
        ledger = _empty_ledger(currency)
        _atomic_json(target, ledger)
        return ledger


def load_ledger(root: str | Path | None = None) -> dict:
    target = ledger_path(root)
    if not target.is_file():
        raise FinanceError("no finance ledger yet; run `finance.py init` first")
    if target.stat().st_size > MAX_INPUT_BYTES:
        raise FinanceError("ledger is larger than the supported limit")
    try:
        value = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FinanceError(f"ledger is unreadable: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema") not in {1, SCHEMA}:
        raise FinanceError("ledger schema is unsupported")
    # Schema 2 adds optional contract, protection and provider-message rows.
    # Older schema-1 ledgers are upgraded in memory and rewritten only on the
    # next validated mutation, so opening a ledger is not itself a write.
    if value.get("schema") == 1:
        for kind in ROW_FIELDS:
            value.setdefault(kind, [])
        value.setdefault("documents", [])
        value.setdefault("imports", [])
        value["schema"] = SCHEMA
    for kind in ROW_FIELDS:
        value.setdefault(kind, [])
    value.setdefault("documents", [])
    value.setdefault("imports", [])
    return value


def _clean_text(value: object, label: str, limit: int = MAX_TEXT) -> str:
    if value is None:
        return ""
    if not isinstance(value, (str, int, float)):
        raise FinanceError(f"{label} must be text")
    text = " ".join(str(value).replace("\x00", " ").split())
    if len(text) > limit:
        raise FinanceError(f"{label} must be at most {limit} characters")
    return text


def _id(value: object, label: str) -> str:
    text = _clean_text(value, label, 80).casefold()
    if not ID_RE.fullmatch(text):
        raise FinanceError(
            f"{label} must be a lowercase id such as electricity-2027-03"
        )
    return text


def _stable_id(prefix: str, value: dict) -> str:
    digest = hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode(
            "utf-8"
        )
    ).hexdigest()[:16]
    return f"{prefix}-{digest}"


def _currency(value: object, label: str = "currency") -> str:
    text = _clean_text(value or "EUR", label, 3).upper()
    if not re.fullmatch(r"[A-Z]{3}", text):
        raise FinanceError(f"{label} must be a three-letter ISO code")
    return text


def _number(value: object, label: str, *, nonnegative: bool = False) -> float:
    if value is None or value == "":
        raise FinanceError(f"{label} is required")
    text = str(value).strip().replace("\u00a0", "").replace(" ", "")
    for symbol in ("€", "£", "$"):
        text = text.replace(symbol, "")
    for code in ("EUR", "USD", "GBP"):
        text = re.sub(code, "", text, flags=re.IGNORECASE)
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise FinanceError(f"{label} must be a number") from exc
    if not number.is_finite():
        raise FinanceError(f"{label} must be finite")
    if nonnegative and number < 0:
        raise FinanceError(f"{label} must not be negative")
    return float(number.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _integer(
    value: object, label: str, *, minimum: int = 0, maximum: int = 100_000
) -> int:
    try:
        number = int(str(value))
    except (TypeError, ValueError) as exc:
        raise FinanceError(f"{label} must be a whole number") from exc
    if not minimum <= number <= maximum:
        raise FinanceError(f"{label} must be between {minimum} and {maximum}")
    return number


def _date_text(value: object, label: str, *, datetime_ok: bool = False) -> str:
    text = _clean_text(value, label, 64)
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        pass
    for pattern in (
        r"(\d{2})/(\d{2})/(\d{4})",
        r"(\d{2})-(\d{2})-(\d{4})",
        r"(\d{4})/(\d{2})/(\d{2})",
    ):
        match = re.fullmatch(pattern, text)
        if not match:
            continue
        try:
            if pattern.startswith(r"(\d{4})"):
                year, month, day = map(int, match.groups())
            else:
                day, month, year = map(int, match.groups())
            return date(year, month, day).isoformat()
        except ValueError:
            raise FinanceError(f"{label} must be a valid date") from None
    if datetime_ok:
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError as exc:
            raise FinanceError(f"{label} must be an ISO date/time") from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.isoformat(timespec="seconds")
    raise FinanceError(f"{label} must be a date such as 2027-03-31")


def _reject_secret_keys(value: Any, where: str = "input") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            folded = re.sub(r"[^a-z0-9]+", "_", str(key).casefold()).strip("_")
            if any(part in folded for part in FORBIDDEN_KEY_PARTS):
                raise FinanceError(
                    f"{where}.{key} looks like a credential or payment identifier; "
                    "never store it here"
                )
            _reject_secret_keys(child, f"{where}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_secret_keys(child, f"{where}[{index}]")
    elif isinstance(value, str):
        compact = value.strip()
        field = where.rsplit(".", 1)[-1].split("[", 1)[0]
        canonical = re.sub(r"[\s-]+", "", compact).upper()
        if field != "cups" and re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", canonical):
            raise FinanceError(
                f"{where} looks like an IBAN; never store bank-account identifiers here"
            )
        digits = re.sub(r"[\s-]+", "", compact)
        if (
            field not in {"cups", "meter_serial"}
            and re.fullmatch(r"\d{13,19}", digits)
            and _luhn_valid(digits)
        ):
            raise FinanceError(
                f"{where} looks like a payment-card number; never store card data here"
            )


def _luhn_valid(digits: str) -> bool:
    total = 0
    parity = len(digits) % 2
    for index, character in enumerate(digits):
        value = int(character)
        if index % 2 == parity:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def _normalise_line_items(value: object, where: str) -> list[dict]:
    if value in (None, []):
        return []
    if not isinstance(value, list):
        raise FinanceError(f"{where}.line_items must be a list")
    if len(value) > MAX_LINE_ITEMS:
        raise FinanceError(f"{where}.line_items has too many entries")
    rows = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise FinanceError(f"{where}.line_items[{index}] must be an object")
        label = _clean_text(
            item.get("label"), f"{where}.line_items[{index}].label", 120
        )
        if not label:
            raise FinanceError(f"{where}.line_items[{index}].label is required")
        rows.append(
            {
                "label": label,
                "amount": _number(
                    item.get("amount"), f"{where}.line_items[{index}].amount"
                ),
            }
        )
    return rows


def _cups(value: object, label: str) -> str:
    text = re.sub(r"[\s-]+", "", _clean_text(value, label, 48)).upper()
    if text and not re.fullmatch(r"ES[A-Z0-9]{16,22}", text):
        raise FinanceError(f"{label} must be a Spanish CUPS beginning with ES")
    return text


def _normalise_row(
    kind: str, raw: dict, default_currency: str, root_data: Path
) -> dict:
    if not isinstance(raw, dict):
        raise FinanceError(f"{kind} entry must be an object")
    _reject_secret_keys(raw, kind)
    unknown = sorted(set(raw) - ROW_FIELDS[kind])
    if unknown:
        raise FinanceError(f"{kind} has unknown field(s): {', '.join(unknown)}")
    row = dict(raw)
    row["id"] = _id(row.get("id") or _stable_id(kind.rstrip("s"), raw), f"{kind}.id")
    if kind == "providers":
        row["name"] = _clean_text(row.get("name"), "providers.name", 160)
        if not row["name"]:
            raise FinanceError("providers.name is required")
        row["kind"] = _clean_text(
            row.get("kind") or "other", "providers.kind", 40
        ).casefold()
        row["account_ref"] = _clean_text(
            row.get("account_ref"), "providers.account_ref", 32
        )
        if row["account_ref"] and re.search(r"\d{12,}", row["account_ref"]):
            raise FinanceError(
                "providers.account_ref must be masked; do not store a full account number"
            )
        return row
    if kind == "bills":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown", "bills.provider_id"
        )
        row["period_start"] = _date_text(row.get("period_start"), "bills.period_start")
        row["period_end"] = _date_text(row.get("period_end"), "bills.period_end")
        if row["period_end"] < row["period_start"]:
            raise FinanceError("bills.period_end must not precede period_start")
        row["issue_date"] = (
            _date_text(row["issue_date"], "bills.issue_date")
            if row.get("issue_date")
            else ""
        )
        row["due_date"] = (
            _date_text(row["due_date"], "bills.due_date") if row.get("due_date") else ""
        )
        row["amount"] = _number(row.get("amount"), "bills.amount")
        row["currency"] = _currency(
            row.get("currency") or default_currency, "bills.currency"
        )
        row["usage_kwh"] = (
            _number(row.get("usage_kwh"), "bills.usage_kwh", nonnegative=True)
            if row.get("usage_kwh") not in (None, "")
            else None
        )
        row["status"] = _clean_text(
            row.get("status") or "issued", "bills.status", 40
        ).casefold()
        row["estimated"] = bool(row.get("estimated", False))
        row["paid_amount"] = (
            _number(
                row.get("paid_amount"),
                "bills.paid_amount",
                nonnegative=True,
            )
            if row.get("paid_amount") not in (None, "")
            else 0.0
        )
        row["payment_status"] = _clean_text(
            row.get("payment_status") or "",
            "bills.payment_status",
            40,
        ).casefold()
        row["line_items"] = _normalise_line_items(row.get("line_items"), "bills")
        row["adjustments"] = _normalise_line_items(
            row.get("adjustments"), "bills"
        )
        row["source"] = _clean_text(row.get("source"), "bills.source", 200)
        return row
    if kind == "meter_readings":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown", "meter_readings.provider_id"
        )
        row["cups"] = _cups(row.get("cups"), "meter_readings.cups")
        row["meter_serial"] = _clean_text(
            row.get("meter_serial"), "meter_readings.meter_serial", 60
        )
        row["at"] = _date_text(row.get("at"), "meter_readings.at", datetime_ok=True)
        row["reading_kwh"] = _number(
            row.get("reading_kwh"), "meter_readings.reading_kwh", nonnegative=True
        )
        row["kind"] = _clean_text(
            row.get("kind") or "actual", "meter_readings.kind", 30
        ).casefold()
        row["source"] = _clean_text(row.get("source"), "meter_readings.source", 200)
        return row
    if kind == "usage":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown", "usage.provider_id"
        )
        row["cups"] = _cups(row.get("cups"), "usage.cups")
        raw_start = str(row.get("start") or "")
        raw_end = str(row.get("end") or "")
        row["start"] = _date_text(row.get("start"), "usage.start", datetime_ok=True)
        start_dt = _parse_dt(row["start"])
        if raw_end:
            row["end"] = _date_text(row.get("end"), "usage.end", datetime_ok=True)
            if "T" not in raw_end and " " not in raw_end:
                row["end"] = datetime.combine(
                    date.fromisoformat(row["end"]),
                    time.min,
                    tzinfo=start_dt.tzinfo,
                ).isoformat(timespec="seconds")
        else:
            try:
                day = date.fromisoformat(_date_text(raw_start, "usage.start"))
            except FinanceError as exc:
                raise FinanceError(
                    "usage.end is required when usage.start is a date/time"
                ) from exc
            row["end"] = datetime.combine(
                day + timedelta(days=1),
                time.min,
                tzinfo=start_dt.tzinfo,
            ).isoformat(timespec="seconds")
        end_dt = _parse_dt(row["end"])
        if end_dt <= start_dt:
            raise FinanceError("usage.end must be after usage.start")
        row["kwh"] = _number(row.get("kwh"), "usage.kwh", nonnegative=True)
        row["cost"] = (
            _number(row.get("cost"), "usage.cost")
            if row.get("cost") not in (None, "")
            else None
        )
        row["currency"] = _currency(
            row.get("currency") or default_currency, "usage.currency"
        )
        duration_hours = (end_dt - start_dt).total_seconds() / 3600
        resolution = _clean_text(
            row.get("resolution")
            or (
                "day"
                if not raw_end or ("T" not in raw_start and " " not in raw_start)
                else "hour"
            ),
            "usage.resolution",
            20,
        ).casefold()
        if resolution not in {"day", "month", "hour", "interval"}:
            raise FinanceError("usage.resolution must be day, month, hour or interval")
        if not row.get("resolution") and duration_hours >= 12:
            resolution = "day"
        row["resolution"] = resolution
        row["price_period"] = _clean_text(
            row.get("price_period"), "usage.price_period", 40
        ).casefold()
        row["source"] = _clean_text(row.get("source"), "usage.source", 200)
        return row
    if kind == "payments":
        row["bill_id"] = _id(row.get("bill_id"), "payments.bill_id")
        row["date"] = _date_text(row.get("date"), "payments.date")
        row["amount"] = _number(row.get("amount"), "payments.amount")
        row["currency"] = _currency(
            row.get("currency") or default_currency, "payments.currency"
        )
        row["status"] = _clean_text(
            row.get("status") or "paid", "payments.status", 40
        ).casefold()
        row["method_label"] = _clean_text(
            row.get("method_label"), "payments.method_label", 80
        )
        row["source"] = _clean_text(row.get("source"), "payments.source", 200)
        return row
    if kind == "expenses":
        row["date"] = _date_text(row.get("date"), "expenses.date")
        row["category"] = _clean_text(
            row.get("category") or "other", "expenses.category", 80
        ).casefold()
        row["description"] = _clean_text(row.get("description"), "expenses.description")
        row["amount"] = _number(row.get("amount"), "expenses.amount")
        row["currency"] = _currency(
            row.get("currency") or default_currency, "expenses.currency"
        )
        row["recurring_id"] = (
            _id(row["recurring_id"], "expenses.recurring_id")
            if row.get("recurring_id")
            else ""
        )
        row["source"] = _clean_text(row.get("source"), "expenses.source", 200)
        return row
    if kind == "obligations":
        row["name"] = _clean_text(row.get("name"), "obligations.name", 160)
        if not row["name"]:
            raise FinanceError("obligations.name is required")
        row["kind"] = _clean_text(
            row.get("kind") or "debt", "obligations.kind", 50
        ).casefold()
        row["currency"] = _currency(
            row.get("currency") or default_currency, "obligations.currency"
        )
        row["remaining_principal"] = _number(
            row.get("remaining_principal"),
            "obligations.remaining_principal",
            nonnegative=True,
        )
        row["installment_amount"] = _number(
            row.get("installment_amount"),
            "obligations.installment_amount",
            nonnegative=True,
        )
        row["annual_rate_percent"] = (
            _number(
                row.get("annual_rate_percent"),
                "obligations.annual_rate_percent",
                nonnegative=True,
            )
            if row.get("annual_rate_percent") not in (None, "")
            else None
        )
        row["next_due"] = (
            _date_text(row["next_due"], "obligations.next_due")
            if row.get("next_due")
            else ""
        )
        row["remaining_installments"] = _integer(
            row.get("remaining_installments") or 0,
            "obligations.remaining_installments",
            maximum=1_000,
        )
        cadence = _clean_text(
            row.get("cadence") or "monthly", "obligations.cadence", 20
        ).casefold()
        if cadence not in {"weekly", "monthly", "quarterly", "yearly", "custom"}:
            raise FinanceError("obligations.cadence is unsupported")
        row["cadence"] = cadence
        row["payment_plan"] = _clean_text(
            row.get("payment_plan"), "obligations.payment_plan"
        )
        row["status"] = _clean_text(
            row.get("status") or "active", "obligations.status", 40
        ).casefold()
        return row
    if kind == "recurring":
        row["name"] = _clean_text(row.get("name"), "recurring.name", 160)
        if not row["name"]:
            raise FinanceError("recurring.name is required")
        row["category"] = _clean_text(
            row.get("category") or "other", "recurring.category", 80
        ).casefold()
        row["amount"] = _number(row.get("amount"), "recurring.amount", nonnegative=True)
        row["currency"] = _currency(
            row.get("currency") or default_currency, "recurring.currency"
        )
        cadence = _clean_text(
            row.get("cadence") or "monthly", "recurring.cadence", 20
        ).casefold()
        if cadence not in MONTHLY_FACTORS:
            raise FinanceError(
                "recurring.cadence must be daily, weekly, monthly, quarterly or yearly"
            )
        row["cadence"] = cadence
        row["next_due"] = (
            _date_text(row["next_due"], "recurring.next_due")
            if row.get("next_due")
            else ""
        )
        row["status"] = _clean_text(
            row.get("status") or "active", "recurring.status", 40
        ).casefold()
        return row
    if kind == "budgets":
        row["category"] = _clean_text(
            row.get("category"), "budgets.category", 80
        ).casefold()
        if not row["category"]:
            raise FinanceError("budgets.category is required")
        row["period_start"] = _date_text(
            row.get("period_start"), "budgets.period_start"
        )
        row["period_end"] = _date_text(row.get("period_end"), "budgets.period_end")
        if row["period_end"] < row["period_start"]:
            raise FinanceError("budgets.period_end must not precede period_start")
        row["amount"] = _number(row.get("amount"), "budgets.amount", nonnegative=True)
        row["currency"] = _currency(
            row.get("currency") or default_currency, "budgets.currency"
        )
        return row
    if kind == "absences":
        row["label"] = _clean_text(row.get("label") or "away", "absences.label", 120)
        row["start"] = _date_text(row.get("start"), "absences.start", datetime_ok=True)
        row["end"] = _date_text(row.get("end"), "absences.end", datetime_ok=True)
        if row["end"] <= row["start"]:
            raise FinanceError("absences.end must be after absences.start")
        row["source"] = _clean_text(row.get("source"), "absences.source", 200)
        return row
    if kind == "service_terms":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown", "service_terms.provider_id"
        )
        row["effective_from"] = _date_text(
            row.get("effective_from"), "service_terms.effective_from"
        )
        row["effective_to"] = (
            _date_text(row["effective_to"], "service_terms.effective_to")
            if row.get("effective_to")
            else ""
        )
        if row["effective_to"] and row["effective_to"] < row["effective_from"]:
            raise FinanceError(
                "service_terms.effective_to must not precede effective_from"
            )
        row["tariff"] = _clean_text(
            row.get("tariff"), "service_terms.tariff", 160
        )
        row["access_tariff"] = _clean_text(
            row.get("access_tariff"),
            "service_terms.access_tariff",
            160,
        )
        row["commercial_product"] = _clean_text(
            row.get("commercial_product"),
            "service_terms.commercial_product",
            160,
        )
        row["contracted_power_kw"] = (
            _number(
                row.get("contracted_power_kw"),
                "service_terms.contracted_power_kw",
                nonnegative=True,
            )
            if row.get("contracted_power_kw") not in (None, "")
            else None
        )
        for key in ("contracted_power_p1_kw", "contracted_power_p2_kw"):
            row[key] = (
                _number(
                    row.get(key),
                    f"service_terms.{key}",
                    nonnegative=True,
                )
                if row.get(key) not in (None, "")
                else None
            )
        row["meter_serial"] = _clean_text(
            row.get("meter_serial"), "service_terms.meter_serial", 60
        )
        frequency = _clean_text(
            row.get("billing_frequency") or "monthly",
            "service_terms.billing_frequency",
            30,
        ).casefold()
        if frequency not in {"monthly", "bimonthly", "quarterly", "other"}:
            raise FinanceError("service_terms.billing_frequency is unsupported")
        row["billing_frequency"] = frequency
        row["source"] = _clean_text(
            row.get("source"), "service_terms.source", 200
        )
        return row
    if kind == "protection_events":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown", "protection_events.provider_id"
        )
        row["start"] = _date_text(
            row.get("start"), "protection_events.start", datetime_ok=True
        )
        row["end"] = _date_text(
            row.get("end"), "protection_events.end", datetime_ok=True
        )
        if row["end"] <= row["start"]:
            raise FinanceError("protection_events.end must be after start")
        event_kind = _clean_text(
            row.get("kind") or "unknown",
            "protection_events.kind",
            40,
        ).casefold()
        if event_kind not in {
            "breakers-off",
            "supply-disconnected",
            "empty-property",
            "unknown",
        }:
            raise FinanceError("protection_events.kind is unsupported")
        row["kind"] = event_kind
        row["note"] = _clean_text(
            row.get("note"), "protection_events.note", 1_000
        )
        row["source"] = _clean_text(
            row.get("source"), "protection_events.source", 200
        )
        return row
    if kind == "provider_messages":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown", "provider_messages.provider_id"
        )
        row["date"] = _date_text(row.get("date"), "provider_messages.date")
        row["kind"] = _clean_text(
            row.get("kind") or "message",
            "provider_messages.kind",
            40,
        ).casefold()
        row["reference"] = _clean_text(
            row.get("reference"), "provider_messages.reference", 120
        )
        row["summary"] = _clean_text(
            row.get("summary"), "provider_messages.summary", 1_000
        )
        row["response"] = _clean_text(
            row.get("response"), "provider_messages.response", 2_000
        )
        row["source"] = _clean_text(
            row.get("source"), "provider_messages.source", 200
        )
        return row
    if kind == "consumption_profiles":
        row["provider_id"] = _id(
            row.get("provider_id") or "unknown",
            "consumption_profiles.provider_id",
        )
        row["from"] = _date_text(
            row.get("from"), "consumption_profiles.from"
        )
        row["to"] = _date_text(row.get("to"), "consumption_profiles.to")
        if row["to"] < row["from"]:
            raise FinanceError("consumption_profiles.to must not precede from")

        def _series(value: object, label: str, expected: int | None) -> list:
            if not isinstance(value, list):
                raise FinanceError(f"{label} must be a list")
            if expected is not None and len(value) != expected:
                raise FinanceError(f"{label} must contain {expected} values")
            rows = []
            for index, item in enumerate(value):
                if isinstance(item, list):
                    if len(item) != 24:
                        raise FinanceError(
                            f"{label}[{index}] must contain 24 hourly values"
                        )
                    rows.append(
                        [
                            _number(
                                child,
                                f"{label}[{index}]",
                                nonnegative=True,
                            )
                            for child in item
                        ]
                    )
                else:
                    rows.append(
                        _number(
                            item,
                            f"{label}[{index}]",
                            nonnegative=True,
                        )
                    )
            return rows

        row["hourly_average"] = _series(
            row.get("hourly_average"),
            "consumption_profiles.hourly_average",
            24,
        )
        weekdays = row.get("weekday_hourly_average") or []
        row["weekday_hourly_average"] = _series(
            weekdays,
            "consumption_profiles.weekday_hourly_average",
            7 if weekdays else None,
        )
        row["source"] = _clean_text(
            row.get("source"), "consumption_profiles.source", 200
        )
        return row
    raise FinanceError(f"unsupported import kind: {kind}")


def _validate_fragment(fragment: dict, default_currency: str, root_data: Path) -> dict:
    if not isinstance(fragment, dict):
        raise FinanceError("import file must be a JSON object")
    _reject_secret_keys(fragment)
    if fragment.get("schema") not in (None, 1, SCHEMA):
        raise FinanceError(f"import schema must be 1 or {SCHEMA}")
    unknown = sorted(set(fragment) - ROOT_KEYS)
    if unknown:
        raise FinanceError(f"import has unknown field(s): {', '.join(unknown)}")
    currency = _currency(fragment.get("currency") or default_currency)
    normalised: dict[str, Any] = {"currency": currency}
    total = 0
    for kind in ROW_FIELDS:
        rows = fragment.get(kind) or []
        if not isinstance(rows, list):
            raise FinanceError(f"{kind} must be a list")
        total += len(rows)
        if total > MAX_ROWS_PER_IMPORT:
            raise FinanceError("import has too many rows")
        normalised[kind] = [
            _normalise_row(kind, row, currency, root_data) for row in rows
        ]
    return normalised


def _merge_rows(
    existing: list[dict], incoming: Iterable[dict]
) -> tuple[list[dict], int, int]:
    by_id = {row["id"]: row for row in existing}
    added = replaced = 0
    for row in incoming:
        if row["id"] in by_id:
            replaced += 1
        else:
            added += 1
        by_id[row["id"]] = row
    return sorted(by_id.values(), key=lambda row: row["id"]), added, replaced


def _validate_references(ledger: dict) -> None:
    providers = {row["id"] for row in ledger["providers"]}
    missing = sorted(
        {
            row["provider_id"]
            for kind in (
                "bills",
                "meter_readings",
                "usage",
                "service_terms",
                "protection_events",
                "provider_messages",
                "consumption_profiles",
            )
            for row in ledger[kind]
            if row.get("provider_id") not in providers
        }
    )
    if missing:
        raise FinanceError(
            "provider_id is missing from providers: " + ", ".join(missing)
        )
    bills = {row["id"] for row in ledger["bills"]}
    missing_bills = sorted(
        {
            row["bill_id"]
            for row in ledger["payments"]
            if row.get("bill_id") not in bills
        }
    )
    if missing_bills:
        raise FinanceError(
            "payments reference missing bills: " + ", ".join(missing_bills)
        )
    missing_document_providers = sorted(
        {
            row["provider_id"]
            for row in ledger.get("documents") or []
            if row.get("provider_id") and row["provider_id"] not in providers
        }
    )
    if missing_document_providers:
        raise FinanceError(
            "documents reference missing providers: "
            + ", ".join(missing_document_providers)
        )


def _read_json_import(root: str | Path | None, source: str | Path) -> tuple[dict, bytes]:
    path = Path(source).expanduser()
    if not path.is_file():
        raise FinanceError("import file not found")
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise FinanceError("import file is larger than 20 MB")
    raw = path.read_bytes()
    try:
        fragment = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError):
        raise FinanceError("import file is not valid JSON") from None
    ledger = load_ledger(root) if ledger_path(root).exists() else _empty_ledger()
    normalised = _validate_fragment(fragment, ledger["currency"], data_root(root))
    return normalised, raw


def create_import_preview(
    root: str | Path | None,
    source: str | Path,
) -> dict:
    """Validate an import and write a private, reviewable pre-ledger preview."""
    normalised, raw = _read_json_import(root, source)
    digest = hashlib.sha256(raw).hexdigest()
    preview_id = "preview-" + digest[:20]
    ledger = load_ledger(root) if ledger_path(root).exists() else _empty_ledger()
    proposed = dict(ledger)
    counts = {}
    changed_ids = {}
    for kind in ROW_FIELDS:
        merged, added, replaced = _merge_rows(
            list(ledger.get(kind) or []), normalised[kind]
        )
        proposed[kind] = merged
        counts[kind] = {
            "read": len(normalised[kind]),
            "added": added,
            "replaced": replaced,
        }
        incoming = {row["id"] for row in normalised[kind]}
        changed_ids[kind] = (
            sorted(incoming)
            if merged != list(ledger.get(kind) or [])
            else []
        )
    _validate_references(proposed)
    analysis = analyze(proposed, as_of=utc_now())
    anomalies = [
        {
            "kind": row.get("kind"),
            "id": row.get("id") or row.get("bill_id") or row.get("date"),
        }
        for row in analysis.get("anomalies") or []
    ]
    preview = {
        "schema": SCHEMA,
        "preview_id": preview_id,
        "created_at": iso(utc_now()),
        "source_sha256": digest,
        "source_name": Path(source).name[:240],
        "fragment": normalised,
        "counts": counts,
        "changed_ids": changed_ids,
        "anomalies": anomalies,
        "review": {
            "status": "pending",
            "ledger_changed": False,
            "note": "Review this private preview, then explicitly promote it.",
        },
    }
    destination = data_root(root) / "import-previews" / f"{preview_id}.json"
    _atomic_json(destination, preview)
    return {
        "ok": True,
        "preview_id": preview_id,
        "preview": "$DATA/finance/import-previews/" + destination.name,
        "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
        "counts": counts,
        "anomalies": anomalies,
        "ledger_changed": False,
        "no_change": not any(changed_ids.values()),
    }


def promote_import_preview(
    root: str | Path | None,
    preview_id: str,
    *,
    confirm: bool = False,
) -> dict:
    """Apply a reviewed private preview. The flag is a latch, not approval."""
    if not confirm:
        raise FinanceError("review the private preview, then pass --confirm-promote")
    clean = _id(preview_id, "preview_id")
    path = data_root(root) / "import-previews" / f"{clean}.json"
    if not path.is_file():
        raise FinanceError("import preview not found")
    try:
        preview = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise FinanceError("import preview is unreadable") from None
    if not isinstance(preview, dict) or preview.get("preview_id") != clean:
        raise FinanceError("import preview identity is invalid")
    changed_ids = preview.get("changed_ids")
    if isinstance(changed_ids, dict) and not any(
        bool(value) for value in changed_ids.values()
    ):
        preview["review"] = {
            "status": "no-op",
            "ledger_changed": False,
            "promoted_at": iso(utc_now()),
        }
        _atomic_json(path, preview)
        return {
            "ok": True,
            "preview_id": clean,
            "counts": {},
            "ledger_changed": False,
            "no_change": True,
        }
    fragment = preview.get("fragment")
    if not isinstance(fragment, dict):
        raise FinanceError("import preview has no validated fragment")
    with ledger_lock(root):
        ledger = load_ledger(root) if ledger_path(root).exists() else _empty_ledger()
        normalised = _validate_fragment(fragment, ledger["currency"], data_root(root))
        counts = {}
        for kind in ROW_FIELDS:
            merged, added, replaced = _merge_rows(
                list(ledger.get(kind) or []), normalised[kind]
            )
            ledger[kind] = merged
            counts[kind] = {
                "read": len(normalised[kind]),
                "added": added,
                "replaced": replaced,
            }
        _validate_references(ledger)
        ledger["updated_at"] = iso(utc_now())
        ledger.setdefault("imports", []).append(
            {
                "sha256": str(preview.get("source_sha256") or ""),
                "file": str(preview.get("source_name") or "reviewed-preview")[:240],
                "imported_at": ledger["updated_at"],
                "counts": counts,
                "source_kept": False,
                "preview_id": clean,
            }
        )
        ledger["imports"] = ledger["imports"][-500:]
        _atomic_json(ledger_path(root), ledger)
    preview["review"] = {
        "status": "promoted",
        "ledger_changed": True,
        "promoted_at": iso(utc_now()),
    }
    _atomic_json(path, preview)
    return {
        "ok": True,
        "preview_id": clean,
        "counts": counts,
        "ledger_changed": True,
    }


def import_bundle(
    root: str | Path | None,
    source: str | Path,
    *,
    keep_source: bool = False,
) -> dict:
    path = Path(source).expanduser()
    normalised, raw = _read_json_import(root, path)
    with ledger_lock(root):
        ledger = load_ledger(root) if ledger_path(root).exists() else _empty_ledger()
        counts = {}
        for kind in ROW_FIELDS:
            merged, added, replaced = _merge_rows(ledger[kind], normalised[kind])
            ledger[kind] = merged
            counts[kind] = {
                "read": len(normalised[kind]),
                "added": added,
                "replaced": replaced,
            }
        _validate_references(ledger)
        digest = hashlib.sha256(raw).hexdigest()
        ledger["updated_at"] = iso(utc_now())
        receipt = {
            "sha256": digest,
            "file": path.name,
            "imported_at": ledger["updated_at"],
            "counts": counts,
            "source_kept": False,
        }
        if keep_source:
            destination = (
                data_root(root) / "imports" / f"{digest}{path.suffix.lower()[:10]}"
            )
            _private_dir(destination.parent)
            shutil.copyfile(path, destination)
            destination.chmod(0o600)
            receipt["source_kept"] = True
        ledger.setdefault("imports", []).append(receipt)
        ledger["imports"] = ledger["imports"][-500:]
        _validate_references(ledger)
        _atomic_json(ledger_path(root), ledger)
    return {"ok": True, "sha256": digest, "counts": counts, "source_kept": keep_source}


def _norm_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().casefold()).strip("_")


def _row_get(row: dict, *names: str):
    for name in names:
        value = row.get(_norm_header(name))
        if value not in (None, ""):
            return value
    return None


def import_csv(
    root: str | Path | None,
    source: str | Path,
    *,
    kind: str,
    provider_id: str = "",
    currency: str = "",
) -> dict:
    if kind not in {"bills", "usage", "expenses"}:
        raise FinanceError(
            "CSV import supports bills, usage and expenses; use JSON for other records"
        )
    path = Path(source).expanduser()
    if not path.is_file():
        raise FinanceError(f"CSV file not found: {path.name}")
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise FinanceError("CSV file is larger than 20 MB")
    preview = load_ledger(root) if ledger_path(root).exists() else _empty_ledger()
    default_currency = _currency(currency or preview["currency"])
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeError as exc:
        raise FinanceError("CSV must be UTF-8") from exc
    reader = csv.DictReader(text.splitlines())
    if not reader.fieldnames:
        raise FinanceError("CSV has no header row")
    rows = []
    for index, source_row in enumerate(reader, 1):
        if index > MAX_ROWS_PER_IMPORT:
            raise FinanceError("CSV has too many rows")
        row = {
            _norm_header(key): value
            for key, value in source_row.items()
            if key is not None
        }
        row_id = _row_get(row, "id")
        if kind == "bills":
            provider_ref = (
                provider_id
                or _row_get(row, "provider_id", "proveedor", "provider")
                or "unknown"
            )
            amount = _row_get(row, "amount", "total", "importe", "factura")
            items = []
            for label, value in (
                (
                    "Base charge",
                    _row_get(row, "base_charge", "potencia", "termino_fijo"),
                ),
                ("Energy charge", _row_get(row, "energy_charge", "energia", "consumo")),
                ("Taxes", _row_get(row, "taxes", "impuestos", "iva")),
                ("Other", _row_get(row, "other_charge", "otros")),
            ):
                if value not in (None, ""):
                    items.append({"label": label, "amount": value})
            item = {
                "id": row_id or _stable_id("bill", row),
                "provider_id": provider_ref,
                "period_start": _row_get(row, "period_start", "inicio", "desde"),
                "period_end": _row_get(row, "period_end", "fin", "hasta"),
                "issue_date": _row_get(row, "issue_date", "fecha_factura"),
                "due_date": _row_get(row, "due_date", "fecha_vencimiento", "vence"),
                "amount": amount,
                "currency": _row_get(row, "currency", "moneda") or default_currency,
                "usage_kwh": _row_get(row, "usage_kwh", "consumo_kwh", "kwh"),
                "status": _row_get(row, "status", "estado") or "issued",
                "estimated": str(
                    _row_get(row, "estimated", "estimada") or ""
                ).casefold()
                in {"1", "true", "yes", "si", "sí"},
                "line_items": items,
                "source": f"CSV:{path.name}",
            }
        elif kind == "usage":
            item = {
                "id": row_id or _stable_id("usage", row),
                "provider_id": provider_id
                or _row_get(row, "provider_id", "proveedor", "provider")
                or "unknown",
                "cups": _row_get(row, "cups") or "",
                "start": _row_get(
                    row, "start", "timestamp", "datetime", "fecha_inicio", "desde"
                ),
                "end": _row_get(row, "end", "hasta", "fecha_fin"),
                "kwh": _row_get(row, "kwh", "consumo", "consumption"),
                "cost": _row_get(row, "cost", "coste", "importe"),
                "currency": _row_get(row, "currency", "moneda") or default_currency,
                "source": f"CSV:{path.name}",
            }
        else:
            item = {
                "id": row_id or _stable_id("expense", row),
                "date": _row_get(row, "date", "fecha"),
                "category": _row_get(row, "category", "categoria", "categoría")
                or "other",
                "description": _row_get(
                    row, "description", "descripcion", "descripción", "concepto"
                )
                or "",
                "amount": _row_get(row, "amount", "importe", "total"),
                "currency": _row_get(row, "currency", "moneda") or default_currency,
                "source": f"CSV:{path.name}",
            }
        rows.append(_normalise_row(kind, item, default_currency, data_root(root)))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with ledger_lock(root):
        ledger = load_ledger(root) if ledger_path(root).exists() else _empty_ledger()
        merged, added, replaced = _merge_rows(ledger[kind], rows)
        ledger[kind] = merged
        _validate_references(ledger)
        ledger["updated_at"] = iso(utc_now())
        ledger.setdefault("imports", []).append(
            {
                "sha256": digest,
                "file": path.name,
                "imported_at": ledger["updated_at"],
                "counts": {
                    kind: {"read": len(rows), "added": added, "replaced": replaced}
                },
                "source_kept": False,
            }
        )
        _atomic_json(ledger_path(root), ledger)
    return {
        "ok": True,
        "sha256": digest,
        "counts": {kind: {"read": len(rows), "added": added, "replaced": replaced}},
    }


def create_csv_preview(
    root: str | Path | None,
    source: str | Path,
    *,
    kind: str,
    provider_id: str = "",
    currency: str = "",
) -> dict:
    """Validate CSV on a disposable copy and persist a private review preview."""
    if kind not in {"bills", "usage", "expenses"}:
        raise FinanceError("CSV preview supports bills, usage and expenses")
    path = Path(source).expanduser()
    if not path.is_file():
        raise FinanceError("CSV file not found")
    data = data_root(root)
    _private_dir(data)
    with tempfile.TemporaryDirectory(prefix=".csv-preview-", dir=data) as temporary:
        temp_root = Path(temporary)
        if ledger_path(root).is_file():
            shutil.copyfile(ledger_path(root), temp_root / "ledger.json")
            (temp_root / "ledger.json").chmod(0o600)
        else:
            init_ledger(temp_root)
        before = load_ledger(temp_root)
        receipt = import_csv(
            temp_root,
            path,
            kind=kind,
            provider_id=provider_id,
            currency=currency,
        )
        after = load_ledger(temp_root)
    digest = str(receipt["sha256"])
    preview_id = "preview-" + digest[:20]
    changed_ids = (
        []
        if after[kind] == before.get(kind, [])
        else sorted(
            {
                row["id"]
                for row in after[kind]
                if row not in before.get(kind, [])
            }
        )
    )
    fragment = {
        "schema": SCHEMA,
        "currency": after["currency"],
        kind: [row for row in after[kind] if row["id"] in changed_ids],
    }
    analysis = analyze(after)
    anomalies = [
        {
            "kind": row.get("kind"),
            "id": row.get("id") or row.get("bill_id") or row.get("date"),
        }
        for row in analysis.get("anomalies") or []
    ]
    preview = {
        "schema": SCHEMA,
        "preview_id": preview_id,
        "created_at": iso(utc_now()),
        "source_sha256": digest,
        "source_name": path.name[:240],
        "fragment": fragment,
        "counts": receipt["counts"],
        "changed_ids": {kind: changed_ids},
        "anomalies": anomalies,
        "review": {
            "status": "pending",
            "ledger_changed": False,
            "note": "Review this private CSV preview, then explicitly promote it.",
        },
    }
    destination = data / "import-previews" / f"{preview_id}.json"
    _atomic_json(destination, preview)
    return {
        "ok": True,
        "preview_id": preview_id,
        "preview": "$DATA/finance/import-previews/" + destination.name,
        "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
        "counts": receipt["counts"],
        "anomalies": anomalies,
        "ledger_changed": False,
        "no_change": not bool(changed_ids),
    }


def attach_document(
    root: str | Path | None,
    source: str | Path,
    *,
    label: str,
    kind: str = "bill",
    provider_id: str = "",
    period_start: str = "",
    period_end: str = "",
    confirm_sensitive: bool = False,
) -> dict:
    if not confirm_sensitive:
        raise FinanceError(
            "raw bills, contracts and images may contain an IBAN, card number or "
            "other sensitive identifier; review the file and rerun with "
            "--confirm-sensitive only after the owner approves storing it"
        )
    path = Path(source).expanduser()
    if not path.is_file():
        raise FinanceError(f"document not found: {path.name}")
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise FinanceError("document is larger than 20 MB")
    clean_label = _clean_text(label, "label", 160)
    if not clean_label:
        raise FinanceError("label is required")
    clean_kind = _clean_text(kind or "bill", "kind", 40).casefold()
    if clean_kind not in {
        "bill",
        "consumption",
        "contract",
        "payment-plan",
        "dispute-response",
        "other",
    }:
        raise FinanceError("document kind is unsupported")
    provider = _id(provider_id, "provider_id") if provider_id else ""
    start = _date_text(period_start, "period_start") if period_start else ""
    end = _date_text(period_end, "period_end") if period_end else ""
    if start and end and end < start:
        raise FinanceError("period_end must not precede period_start")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    suffix = path.suffix.casefold()
    if not re.fullmatch(r"\.[a-z0-9]{1,10}", suffix):
        suffix = ".bin"
    destination = data_root(root) / "documents" / f"{digest}{suffix}"
    with ledger_lock(root):
        ledger = load_ledger(root)
        if provider and provider not in {row["id"] for row in ledger["providers"]}:
            raise FinanceError(f"provider_id is not recorded: {provider}")
        _private_dir(destination.parent)
        if not destination.exists():
            shutil.copyfile(path, destination)
            destination.chmod(0o600)
        row = {
            "id": f"document-{digest[:20]}",
            "label": clean_label,
            "kind": clean_kind,
            "provider_id": provider,
            "period_start": start,
            "period_end": end,
            "original_name": path.name[:240],
            "media_type": mimetypes.guess_type(path.name)[0]
            or "application/octet-stream",
            "size": path.stat().st_size,
            "sha256": digest,
            "stored_as": destination.name,
            "attached_at": iso(utc_now()),
            "sensitive_contents_confirmed": True,
        }
        ledger["documents"] = [
            existing
            for existing in ledger.get("documents", [])
            if existing.get("id") != row["id"]
        ]
        ledger["documents"].append(row)
        ledger["documents"].sort(key=lambda item: item["attached_at"])
        ledger["updated_at"] = row["attached_at"]
        _atomic_json(ledger_path(root), ledger)
    return {
        "ok": True,
        "document": {
            key: row[key]
            for key in (
                "id",
                "label",
                "kind",
                "period_start",
                "period_end",
                "media_type",
                "size",
                "sha256",
                "attached_at",
            )
        },
        "stored_as": "$DATA/finance/documents/" + destination.name,
    }


def _decimal(value: object) -> Decimal:
    return Decimal(str(value or 0))


def _round(value: Decimal | float, digits: int = 2) -> float:
    number = value if isinstance(value, Decimal) else Decimal(str(value))
    return float(number.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def _parse_dt(value: str) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def _parse_date(value: str) -> date:
    return date.fromisoformat(str(value))


def _median(values: Iterable[float]) -> float | None:
    rows = list(values)
    return statistics.median(rows) if rows else None


def _month_key(value: str) -> str:
    return str(value)[:7]


def _allocate_hourly(start: datetime, end: datetime, kwh: float) -> dict[str, float]:
    seconds = max(1.0, (end - start).total_seconds())
    result: dict[str, float] = {}
    cursor = start
    while cursor < end:
        boundary = cursor.replace(minute=0, second=0, microsecond=0) + timedelta(
            hours=1
        )
        segment_end = min(end, boundary)
        share = kwh * ((segment_end - cursor).total_seconds() / seconds)
        key = cursor.strftime("%H")
        result[key] = result.get(key, 0.0) + share
        cursor = segment_end
    return result


def _allocate_daily(
    start: datetime,
    end: datetime,
    kwh: float,
    cost: float,
) -> dict[str, tuple[float, float]]:
    """Split an interval across its local calendar days without dropping endpoints."""
    seconds = max(1.0, (end - start).total_seconds())
    result: dict[str, tuple[float, float]] = {}
    cursor = start
    while cursor < end:
        next_midnight = datetime.combine(
            cursor.date() + timedelta(days=1),
            time.min,
            tzinfo=cursor.tzinfo,
        )
        segment_end = min(end, next_midnight)
        share = (segment_end - cursor).total_seconds() / seconds
        key = cursor.date().isoformat()
        prior_kwh, prior_cost = result.get(key, (0.0, 0.0))
        result[key] = (prior_kwh + kwh * share, prior_cost + cost * share)
        cursor = segment_end
    return result


def _interval_coverage_seconds(
    start: datetime, end: datetime, rows: Iterable[dict]
) -> float:
    """Seconds covered by at least one observed usage row in a target window."""
    clipped = []
    for row in rows:
        row_start, row_end = _parse_dt(row["start"]), _parse_dt(row["end"])
        overlap_start = max(start, row_start)
        overlap_end = min(end, row_end)
        if overlap_end > overlap_start:
            clipped.append((overlap_start, overlap_end))
    if not clipped:
        return 0.0
    clipped.sort(key=lambda item: item[0])
    total = 0.0
    merged_start, merged_end = clipped[0]
    for overlap_start, overlap_end in clipped[1:]:
        if overlap_start <= merged_end:
            merged_end = max(merged_end, overlap_end)
            continue
        total += (merged_end - merged_start).total_seconds()
        merged_start, merged_end = overlap_start, overlap_end
    total += (merged_end - merged_start).total_seconds()
    return max(0.0, total)


def _usage_rows_and_conflicts(ledger: dict) -> tuple[list[dict], list[dict]]:
    """Remove exact duplicates and identify unresolved overlapping intervals."""
    unique: dict[tuple, dict] = {}
    anomalies = []
    for row in ledger["usage"]:
        key = (
            row["provider_id"],
            iso(_parse_dt(row["start"])),
            iso(_parse_dt(row["end"])),
            float(row["kwh"]),
            row.get("currency"),
            row.get("resolution"),
            row.get("price_period") or "",
        )
        if key in unique:
            anomalies.append(
                {
                    "kind": "duplicate_usage_interval",
                    "interval_id": row["id"],
                    "kept_id": unique[key]["id"],
                    "note": "An exact duplicate interval was excluded from aggregate totals.",
                }
            )
            continue
        unique[key] = row
    rows = list(unique.values())
    by_scope: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        by_scope.setdefault(
            (row["provider_id"], row.get("price_period") or ""),
            [],
        ).append(row)
    for (provider_id, price_period), scoped in sorted(by_scope.items()):
        timed = sorted(
            (
                (_parse_dt(row["start"]), _parse_dt(row["end"]), row)
                for row in scoped
            ),
            key=lambda item: (item[0], item[1], item[2]["id"]),
        )
        prior: tuple[datetime, dict] | None = None
        for start, end, row in timed:
            if prior is not None and start < prior[0]:
                anomalies.append(
                    {
                        "kind": "usage_interval_overlap",
                        "provider_id": provider_id,
                        "price_period": price_period,
                        "intervals": [prior[1]["id"], row["id"]],
                        "note": (
                            "Overlapping usage intervals are unresolved and were not "
                            "summed into totals."
                        ),
                    }
                )
            if prior is None or end > prior[0]:
                prior = (end, row)
    return rows, anomalies


def _observed_window(
    start: datetime,
    end: datetime,
    ledger: dict,
    rows: list[dict] | None = None,
) -> dict:
    usage_rows = rows if rows is not None else ledger["usage"]
    coverage = _interval_coverage_seconds(start, end, usage_rows)
    expected = max(1.0, (end - start).total_seconds())
    ratio = min(1.0, coverage / expected)
    kwh = 0.0
    cost = 0.0
    cost_seen = False
    for row in usage_rows:
        usage_start, usage_end = _parse_dt(row["start"]), _parse_dt(row["end"])
        overlap_start = max(start, usage_start)
        overlap_end = min(end, usage_end)
        if overlap_end <= overlap_start:
            continue
        share = (overlap_end - overlap_start).total_seconds() / max(
            1.0, (usage_end - usage_start).total_seconds()
        )
        kwh += float(row["kwh"]) * share
        if row.get("cost") is not None:
            cost += float(row["cost"]) * share
            cost_seen = True
    if coverage <= 0:
        coverage_status = "missing"
    elif ratio >= 0.999:
        coverage_status = "complete"
    else:
        coverage_status = "partial"
    return {
        "kwh": _round(kwh, 3) if coverage > 0 else None,
        "cost": _round(cost) if coverage > 0 and cost_seen else None,
        "coverage": coverage_status,
        "coverage_percent": _round(ratio * 100, 1),
    }


def _usage_analysis(ledger: dict) -> dict:
    usage_rows, anomalies = _usage_rows_and_conflicts(ledger)
    aggregation_blocked = any(
        row["kind"] == "usage_interval_overlap" for row in anomalies
    )
    by_day: dict[str, dict] = {}
    by_month: dict[str, dict] = {}
    by_hour = {f"{hour:02d}": 0.0 for hour in range(24)}
    hourly_intervals = 0
    for row in usage_rows if not aggregation_blocked else []:
        start, end = _parse_dt(row["start"]), _parse_dt(row["end"])
        kwh = float(row["kwh"])
        cost = float(row["cost"]) if row.get("cost") is not None else 0.0
        if row.get("resolution") == "month":
            month = start.date().isoformat()[:7]
            item = by_month.setdefault(
                month, {"kwh": 0.0, "cost": 0.0, "intervals": 0}
            )
            item["kwh"] += kwh
            item["cost"] += cost
            item["intervals"] += 1
            continue
        for day, (day_kwh, day_cost) in _allocate_daily(start, end, kwh, cost).items():
            month = day[:7]
            for bucket, key in ((by_day, day), (by_month, month)):
                item = bucket.setdefault(key, {"kwh": 0.0, "cost": 0.0, "intervals": 0})
                item["kwh"] += day_kwh
                item["cost"] += day_cost
                item["intervals"] += 1
        if row.get("resolution") != "day":
            hourly_intervals += 1
            for hour, share in _allocate_hourly(start, end, kwh).items():
                by_hour[hour] += share
    days = []
    for day, item in sorted(by_day.items()):
        days.append(
            {
                "date": day,
                "kwh": _round(item["kwh"], 3),
                "cost": _round(item["cost"]),
                "intervals": item["intervals"],
            }
        )
    median_day = _median(row["kwh"] for row in days)
    if median_day is not None:
        deviations = [abs(row["kwh"] - median_day) for row in days]
        mad = _median(deviations) or 0.0
        threshold = max(median_day * 1.5, median_day + max(5.0, mad * 3))
        for row in days:
            if row["kwh"] > threshold:
                anomalies.append(
                    {
                        "kind": "usage_spike",
                        "date": row["date"],
                        "kwh": row["kwh"],
                        "baseline_kwh": round(median_day, 3),
                        "note": "Daily consumption is materially above the observed typical day.",
                    }
                )
    absence_rows = []
    for absence in ledger["absences"]:
        start, end = _parse_dt(absence["start"]), _parse_dt(absence["end"])
        observed = (
            {
                "kwh": None,
                "cost": None,
                "coverage": "overlap-unresolved",
                "coverage_percent": 0.0,
            }
            if aggregation_blocked
            else _observed_window(start, end, ledger, usage_rows)
        )
        item = {
            "id": absence["id"],
            "label": absence["label"],
            "start": absence["start"],
            "end": absence["end"],
            **observed,
        }
        absence_rows.append(item)
        if item["kwh"] is not None and item["kwh"] > 0.1:
            anomalies.append(
                {
                    "kind": "usage_during_reported_absence",
                    "absence_id": absence["id"],
                    "date": absence["start"][:10],
                    "kwh": item["kwh"],
                    "note": "Meter data shows consumption during a period the owner reported being away.",
                }
            )
    protection_rows = []
    for event in ledger["protection_events"]:
        start, end = _parse_dt(event["start"]), _parse_dt(event["end"])
        observed = (
            {
                "kwh": None,
                "cost": None,
                "coverage": "overlap-unresolved",
                "coverage_percent": 0.0,
            }
            if aggregation_blocked
            else _observed_window(start, end, ledger, usage_rows)
        )
        item = {
            "id": event["id"],
            "provider_id": event["provider_id"],
            "kind": event["kind"],
            "start": event["start"],
            "end": event["end"],
            "note": event.get("note") or "",
            **observed,
        }
        protection_rows.append(item)
        if item["kwh"] is not None and item["kwh"] > 0.1:
            anomalies.append(
                {
                    "kind": "usage_while_protection_off_or_empty",
                    "event_id": event["id"],
                    "date": event["start"][:10],
                    "kwh": item["kwh"],
                    "coverage": item["coverage"],
                    "note": (
                        "Meter data records consumption while the owner reported the "
                        "breakers off, supply disconnected or the property empty."
                    ),
                }
            )
    total_kwh = (
        _round(sum(float(row["kwh"]) for row in usage_rows), 3)
        if usage_rows and not aggregation_blocked
        else None
    )
    priced_rows = [row for row in usage_rows if row.get("cost") is not None]
    return {
        "intervals": len(usage_rows),
        "recorded_rows": len(ledger["usage"]),
        "duplicate_intervals_removed": sum(
            row["kind"] == "duplicate_usage_interval" for row in anomalies
        ),
        "overlap_conflicts": [
            row for row in anomalies if row["kind"] == "usage_interval_overlap"
        ],
        "aggregation_blocked": aggregation_blocked,
        "total_kwh": total_kwh,
        "total_cost": (
            _round(sum(float(row["cost"]) for row in priced_rows))
            if priced_rows and not aggregation_blocked
            else None
        ),
        "days": days,
        "months": [
            {
                "month": month,
                "kwh": _round(item["kwh"], 3),
                "cost": _round(item["cost"]),
                "intervals": item["intervals"],
            }
            for month, item in sorted(by_month.items())
        ],
        "hourly_kwh": {hour: _round(value, 3) for hour, value in by_hour.items()},
        "hourly_available": hourly_intervals > 0,
        "hourly_intervals": hourly_intervals,
        "peak_hours": [
            row[0]
            for row in sorted(by_hour.items(), key=lambda item: item[1], reverse=True)[
                :3
            ]
            if row[1] > 0 and hourly_intervals > 0
        ],
        "absence_periods": absence_rows,
        "protection_off_periods": protection_rows,
        "anomalies": anomalies,
        "coverage_note": (
            "Missing or unresolved-overlap usage is unavailable, never zero."
        ),
    }


def _meter_analysis(ledger: dict) -> dict:
    groups: dict[tuple[str, str, str], list[dict]] = {}
    for row in ledger["meter_readings"]:
        key = (row["provider_id"], row["cups"], row["meter_serial"])
        groups.setdefault(key, []).append(row)
    readings = []
    anomalies = []
    for (provider_id, cups, serial), rows in sorted(groups.items()):
        rows = sorted(rows, key=lambda row: row["at"])
        previous: dict | None = None
        for row in rows:
            delta: float | None = (
                float(row["reading_kwh"]) - float(previous["reading_kwh"])
                if previous is not None
                else None
            )
            readings.append(
                {
                    "id": row["id"],
                    "provider_id": provider_id,
                    "cups": cups,
                    "meter_serial": serial,
                    "at": row["at"],
                    "reading_kwh": row["reading_kwh"],
                    "kind": row["kind"],
                    "delta_kwh": _round(delta, 3) if delta is not None else None,
                }
            )
            if delta is not None and delta < 0:
                anomalies.append(
                    {
                        "kind": "meter_reading_decrease",
                        "reading_id": row["id"],
                        "previous_id": previous["id"] if previous is not None else "",
                        "delta_kwh": _round(delta, 3),
                        "note": "A cumulative meter reading fell; check for a meter change or recording error.",
                    }
                )
            previous = row
    return {"readings": readings, "anomalies": anomalies}


def _profile_analysis(ledger: dict) -> dict:
    rows = []
    for profile in ledger["consumption_profiles"]:
        hourly = [float(value) for value in profile["hourly_average"]]
        ranked = sorted(
            enumerate(hourly), key=lambda item: item[1], reverse=True
        )
        rows.append(
            {
                **profile,
                "hourly_average": [_round(value, 3) for value in hourly],
                "peak_hours": [
                    f"{hour:02d}" for hour, value in ranked[:3] if value > 0
                ],
                "coverage_note": (
                    "Provider aggregate average; it is not an interval total and "
                    "is not added to recorded kWh."
                ),
            }
        )
    return {"profiles": rows}


def _bill_reconciliation(
    ledger: dict,
) -> tuple[
    list[dict],
    list[dict],
    dict[str, list[str]],
    set[tuple[str, str]],
]:
    unique: dict[tuple, dict] = {}
    anomalies = []
    members: dict[str, list[str]] = {}
    for row in ledger["bills"]:
        key = (
            row["provider_id"],
            row["currency"],
            row["period_start"],
            row["period_end"],
            round(float(row["amount"]), 2),
        )
        if key in unique:
            kept = unique[key]
            members.setdefault(kept["id"], [kept["id"]]).append(row["id"])
            anomalies.append(
                {
                    "kind": "duplicate_bill",
                    "bill_id": row["id"],
                    "kept_id": kept["id"],
                    "note": "An exact duplicate bill was excluded from balance totals.",
                }
            )
            continue
        unique[key] = row
        members.setdefault(row["id"], [row["id"]])
    rows = list(unique.values())
    blocked_scopes: set[tuple[str, str]] = set()
    by_scope: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        by_scope.setdefault((row["provider_id"], row["currency"]), []).append(row)
    for (provider_id, currency), scoped in sorted(by_scope.items()):
        scoped.sort(key=lambda row: (row["period_start"], row["period_end"], row["id"]))
        prior: dict | None = None
        for row in scoped:
            if (
                prior is not None
                and row["period_start"] <= prior["period_end"]
            ):
                anomalies.append(
                    {
                        "kind": "bill_period_overlap",
                        "provider_id": provider_id,
                        "currency": currency,
                        "bills": [prior["id"], row["id"]],
                        "balance_blocked": True,
                        "note": (
                            "Overlapping invoices are unresolved; balance totals are "
                            "unavailable until they are reconciled."
                        ),
                    }
                )
                blocked_scopes.add((provider_id, currency))
            if prior is None or row["period_end"] > prior["period_end"]:
                prior = row
    return rows, anomalies, members, blocked_scopes


def _bill_rows_and_conflicts(ledger: dict) -> tuple[list[dict], list[dict]]:
    rows, anomalies, _members, _blocked = _bill_reconciliation(ledger)
    return rows, anomalies


def _bill_analysis(ledger: dict) -> dict:
    bill_rows, duplicate_anomalies, _members, _blocked = _bill_reconciliation(ledger)
    bills = sorted(
        bill_rows,
        key=lambda row: (
            row.get("period_end") or "",
            row.get("issue_date") or "",
            row["id"],
        ),
    )
    if not bills:
        return {
            "latest": None,
            "baseline": None,
            "amount_delta": None,
            "usage_delta_kwh": None,
            "line_item_deltas": [],
            "why_high": ["No bills are recorded."],
            "anomalies": [],
        }
    latest = bills[-1]
    previous = [
        row
        for row in bills[:-1]
        if row["provider_id"] == latest["provider_id"]
        and row["currency"] == latest["currency"]
    ][-6:]
    baseline_amount = _median(float(row["amount"]) for row in previous)
    baseline_usage = _median(
        float(row["usage_kwh"]) for row in previous if row.get("usage_kwh") is not None
    )
    amount_delta = (
        float(latest["amount"]) - baseline_amount
        if baseline_amount is not None
        else None
    )
    usage_delta = (
        float(latest["usage_kwh"]) - baseline_usage
        if latest.get("usage_kwh") is not None and baseline_usage is not None
        else None
    )
    reason_lines = []
    if baseline_amount is None:
        reason_lines.append(
            "No comparable previous bill is available, so the increase cannot be baseline-tested."
        )
    else:
        assert amount_delta is not None
        pct = (amount_delta / baseline_amount * 100) if baseline_amount else None
        reason_lines.append(
            f"Latest bill is {_round(Decimal(str(amount_delta)))} {latest['currency']} "
            f"versus the previous median"
            + (f" ({pct:+.1f}%)." if pct is not None else ".")
        )
    if usage_delta is not None:
        reason_lines.append(
            f"Recorded usage differs by {_round(Decimal(str(usage_delta)), 3)} kWh from the previous median."
        )
    previous_items: dict[str, list[float]] = {}
    for bill in previous:
        for item in bill.get("line_items") or []:
            previous_items.setdefault(item["label"], []).append(float(item["amount"]))
    item_deltas = []
    for item in latest.get("line_items") or []:
        base = _median(previous_items.get(item["label"], []))
        item_deltas.append(
            {
                "label": item["label"],
                "amount": _round(float(item["amount"])),
                "baseline": _round(base) if base is not None else None,
                "delta": _round(float(item["amount"]) - base)
                if base is not None
                else None,
            }
        )
    item_deltas.sort(key=lambda row: abs(row["delta"] or 0), reverse=True)
    for row in item_deltas[:3]:
        if row["delta"] is not None and abs(row["delta"]) >= 0.01:
            reason_lines.append(
                f"{row['label']} changed by {row['delta']:+.2f} {latest['currency']}."
            )
    if latest.get("estimated"):
        reason_lines.append(
            "The bill is marked as an estimate rather than an actual meter reading."
        )
    anomalies: list[dict[str, Any]] = list(duplicate_anomalies)
    for bill in bills:
        items = bill.get("line_items") or []
        if items:
            total = sum(float(item["amount"]) for item in items)
            if abs(total - float(bill["amount"])) > 0.05:
                anomalies.append(
                    {
                        "kind": "bill_line_item_mismatch",
                        "bill_id": bill["id"],
                        "line_total": _round(total),
                        "bill_total": _round(float(bill["amount"])),
                        "note": "Line items do not reconstruct the invoice total; request the fee breakdown.",
                    }
                )
    return {
        "latest": latest,
        "baseline": {
            "bills_used": len(previous),
            "median_amount": _round(baseline_amount)
            if baseline_amount is not None
            else None,
            "median_usage_kwh": _round(baseline_usage, 3)
            if baseline_usage is not None
            else None,
        },
        "amount_delta": _round(amount_delta) if amount_delta is not None else None,
        "usage_delta_kwh": _round(usage_delta, 3) if usage_delta is not None else None,
        "line_item_deltas": item_deltas,
        "why_high": reason_lines,
        "anomalies": anomalies,
    }


def _service_terms_analysis(ledger: dict, as_of: date) -> dict:
    current = []
    for row in sorted(
        ledger["service_terms"],
        key=lambda item: (item["effective_from"], item["id"]),
    ):
        if row["effective_from"] > as_of.isoformat():
            continue
        if row.get("effective_to") and row["effective_to"] < as_of.isoformat():
            continue
        current.append(row)
    by_provider: dict[str, dict] = {}
    for row in current:
        by_provider[row["provider_id"]] = row
    return {
        "current": [by_provider[key] for key in sorted(by_provider)],
        "history": sorted(
            ledger["service_terms"],
            key=lambda item: (
                item["provider_id"],
                item["effective_from"],
                item["id"],
            ),
        ),
        "coverage": "complete" if by_provider else "missing",
    }


def _payment_analysis(ledger: dict, as_of: date) -> dict:
    currency_groups: dict[str, dict] = {}
    rows = []
    bill_rows, _conflicts, members, blocked_scopes = _bill_reconciliation(ledger)
    bills_by_id = {row["id"]: row for row in ledger["bills"]}
    for bill in bill_rows:
        currency = bill["currency"]
        bill_ids = set(members.get(bill["id"]) or [bill["id"]])
        recorded_payments = sum(
            float(payment["amount"])
            for payment in ledger["payments"]
            if payment["bill_id"] in bill_ids
            and payment.get("status") in {"paid", "received", "settled"}
        )
        metadata_paid = max(
            (
                float(bills_by_id[bill_id].get("paid_amount") or 0)
                for bill_id in bill_ids
                if bill_id in bills_by_id
            ),
            default=0.0,
        )
        paid = max(recorded_payments, metadata_paid)
        blocked = (bill["provider_id"], currency) in blocked_scopes
        outstanding = (
            None if blocked else max(0.0, float(bill["amount"]) - paid)
        )
        due = bill.get("due_date") or ""
        if blocked:
            status = "overlap-unresolved"
        elif outstanding <= 0:
            status = "paid"
        elif due and due < as_of.isoformat():
            status = "overdue"
        elif due:
            status = "upcoming"
        else:
            status = "due-date-missing"
        item = {
            "bill_id": bill["id"],
            "currency": currency,
            "amount": _round(float(bill["amount"])),
            "paid": _round(paid),
            "outstanding": _round(outstanding) if outstanding is not None else None,
            "due_date": due or None,
            "status": status,
            "bill_ids": sorted(bill_ids),
        }
        rows.append(item)
        group = currency_groups.setdefault(
            currency,
            {
                "billed": 0.0,
                "paid": 0.0,
                "outstanding": 0.0,
                "blocked": False,
            },
        )
        group["billed"] += float(bill["amount"])
        group["paid"] += paid
        if blocked:
            group["blocked"] = True
        else:
            group["outstanding"] += outstanding
    return {
        "rows": rows,
        "by_currency": [
            {
                "currency": currency,
                "billed": None if value["blocked"] else _round(value["billed"]),
                "paid": None if value["blocked"] else _round(value["paid"]),
                "outstanding": (
                    None if value["blocked"] else _round(value["outstanding"])
                ),
                "balance_status": (
                    "overlap-unresolved" if value["blocked"] else "calculated"
                ),
            }
            for currency, value in sorted(currency_groups.items())
        ],
        "upcoming": [
            row
            for row in rows
            if row["status"] == "upcoming"
            and row["due_date"]
            and row["due_date"] <= (as_of + timedelta(days=45)).isoformat()
        ],
        "overdue": [row for row in rows if row["status"] == "overdue"],
        "blocked": [row for row in rows if row["status"] == "overlap-unresolved"],
        "undated": [row for row in rows if row["status"] == "due-date-missing"],
        "payment_records": len(ledger["payments"]),
    }


def _provider_message_analysis(ledger: dict) -> dict:
    rows = sorted(
        ledger["provider_messages"],
        key=lambda row: (row["date"], row["id"]),
    )
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["kind"]] = counts.get(row["kind"], 0) + 1
    return {
        "count": len(rows),
        "by_kind": dict(sorted(counts.items())),
        "items": rows[-30:],
        "coverage_note": (
            "Only messages supplied or explicitly read into the private ledger are shown."
        ),
    }


def _expense_analysis(ledger: dict) -> dict:
    by_month: dict[str, dict] = {}
    by_category: dict[str, float] = {}
    for row in ledger["expenses"]:
        month = _month_key(row["date"])
        category = row["category"]
        amount = float(row["amount"])
        month_row = by_month.setdefault(month, {"total": 0.0, "categories": {}})
        month_row["total"] += amount
        month_row["categories"][category] = (
            month_row["categories"].get(category, 0.0) + amount
        )
        by_category[category] = by_category.get(category, 0.0) + amount
    return {
        "total": _round(sum(by_category.values())),
        "by_month": [
            {
                "month": month,
                "total": _round(row["total"]),
                "categories": {
                    key: _round(value)
                    for key, value in sorted(row["categories"].items())
                },
            }
            for month, row in sorted(by_month.items())
        ],
        "by_category": [
            {"category": key, "amount": _round(value)}
            for key, value in sorted(
                by_category.items(), key=lambda item: item[1], reverse=True
            )
        ],
    }


def _add_cadence(value: date, cadence: str) -> date | None:
    if cadence == "weekly":
        return value + timedelta(days=7)
    if cadence == "monthly":
        month = value.month + 1
        year = value.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        day = min(value.day, 28)
        return date(year, month, day)
    if cadence == "quarterly":
        month = value.month + 3
        year = value.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        return date(year, month, min(value.day, 28))
    if cadence == "yearly":
        return date(value.year + 1, value.month, min(value.day, 28))
    return None


def _obligation_analysis(ledger: dict, as_of: date) -> dict:
    schedule = []
    total_remaining = 0.0
    overdue = []
    for row in ledger["obligations"]:
        if row.get("status") != "active":
            continue
        principal = float(row["remaining_principal"])
        installment_amount = float(row["installment_amount"])
        if principal <= 0 or installment_amount <= 0:
            continue
        total_remaining += principal
        if row.get("next_due") and row["next_due"] < as_of.isoformat():
            overdue.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "due_date": row["next_due"],
                    "amount": row["installment_amount"],
                }
            )
        if not row.get("next_due"):
            continue
        due = _parse_date(row["next_due"])
        remaining = row["remaining_installments"]
        count = remaining or 1
        for index in range(min(count, 24)):
            if due > as_of + timedelta(days=90):
                break
            schedule.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "due_date": due.isoformat(),
                    "amount": row["installment_amount"],
                    "installment": index + 1,
                }
            )
            next_due = _add_cadence(due, row["cadence"])
            if next_due is None:
                break
            due = next_due
    return {
        "remaining_principal": _round(total_remaining),
        "next_90_days": sorted(
            schedule, key=lambda row: (row["due_date"], row["name"])
        ),
        "overdue": overdue,
    }


def _recurring_analysis(ledger: dict) -> dict:
    rows = []
    for row in ledger["recurring"]:
        if row.get("status") != "active":
            continue
        factor = MONTHLY_FACTORS[row["cadence"]]
        monthly = _decimal(row["amount"]) * factor
        rows.append(
            {
                "id": row["id"],
                "name": row["name"],
                "category": row["category"],
                "amount": row["amount"],
                "cadence": row["cadence"],
                "monthly_equivalent": _round(monthly),
                "next_due": row.get("next_due") or None,
            }
        )
    rows.sort(key=lambda row: row["monthly_equivalent"], reverse=True)
    return {
        "monthly_equivalent_total": _round(
            sum(_decimal(row["monthly_equivalent"]) for row in rows)
        ),
        "items": rows,
    }


def _budget_analysis(ledger: dict) -> list[dict]:
    result = []
    provider_kinds = {
        row["id"]: row.get("kind") or "other" for row in ledger["providers"]
    }
    bill_rows, _bill_anomalies, _members, blocked_scopes = _bill_reconciliation(
        ledger
    )
    for budget in ledger["budgets"]:
        expense_spend = sum(
            float(row["amount"])
            for row in ledger["expenses"]
            if row["category"] == budget["category"]
            and budget["period_start"] <= row["date"] <= budget["period_end"]
        )
        bill_spend = 0.0
        bill_blocked = False
        for bill in bill_rows:
            effective_date = bill.get("issue_date") or bill["period_end"]
            provider_kind = provider_kinds.get(bill["provider_id"], "other")
            category_matches = budget["category"] == provider_kind or (
                budget["category"] == "utilities"
                and provider_kind in {"electricity", "gas", "water"}
            )
            if (
                category_matches
                and budget["period_start"] <= effective_date <= budget["period_end"]
            ):
                if (bill["provider_id"], bill["currency"]) in blocked_scopes:
                    bill_blocked = True
                else:
                    bill_spend += float(bill["amount"])
        spent = None if bill_blocked else expense_spend + bill_spend
        remaining = (
            None if spent is None else float(budget["amount"]) - spent
        )
        result.append(
            {
                "id": budget["id"],
                "category": budget["category"],
                "period_start": budget["period_start"],
                "period_end": budget["period_end"],
                "budget": _round(float(budget["amount"])),
                "spent": _round(spent) if spent is not None else None,
                "remaining": _round(remaining) if remaining is not None else None,
                "over_budget": remaining < 0 if remaining is not None else None,
                "balance_status": (
                    "overlap-unresolved" if bill_blocked else "calculated"
                ),
            }
        )
    return result


def _ledger_as_of(ledger: dict, now: datetime) -> dict:
    """A copy with dated observations after *now* excluded from historical analysis."""
    cutoff = now.date().isoformat()
    result = dict(ledger)
    result["bills"] = [
        row
        for row in ledger["bills"]
        if (row.get("issue_date") or row.get("period_end") or "") <= cutoff
    ]
    result["usage"] = [row for row in ledger["usage"] if _parse_dt(row["start"]) <= now]
    result["meter_readings"] = [
        row for row in ledger["meter_readings"] if _parse_dt(row["at"]) <= now
    ]
    result["payments"] = [
        row for row in ledger["payments"] if row.get("date", "") <= cutoff
    ]
    result["expenses"] = [
        row for row in ledger["expenses"] if row.get("date", "") <= cutoff
    ]
    result["budgets"] = [
        row for row in ledger["budgets"] if row.get("period_start", "") <= cutoff
    ]
    result["absences"] = [
        row for row in ledger["absences"] if _parse_dt(row["start"]) <= now
    ]
    result["service_terms"] = [
        row for row in ledger["service_terms"] if row["effective_from"] <= cutoff
    ]
    result["protection_events"] = [
        row for row in ledger["protection_events"] if _parse_dt(row["start"]) <= now
    ]
    result["provider_messages"] = [
        row for row in ledger["provider_messages"] if row["date"] <= cutoff
    ]
    result["consumption_profiles"] = [
        row for row in ledger["consumption_profiles"] if row["from"] <= cutoff
    ]
    return result


def _unresolved_items(
    ledger: dict,
    bills: dict,
    usage: dict,
    payments: dict,
    service_terms: dict,
    budgets: list[dict],
    obligations: dict,
) -> list[dict]:
    rows: list[dict] = []
    if not ledger["bills"]:
        rows.append(
            {
                "id": "bills-missing",
                "label": "No bill has been imported.",
                "evidence_needed": "A complete invoice PDF or reviewed bill rows.",
            }
        )
    elif bills["baseline"]["bills_used"] == 0:
        rows.append(
            {
                "id": "bill-baseline-missing",
                "label": "The latest bill has no comparable earlier bill.",
                "evidence_needed": "At least one earlier invoice for the same provider.",
            }
        )
    if not ledger["usage"]:
        rows.append(
            {
                "id": "usage-missing",
                "label": "Consumption is unavailable, not zero.",
                "evidence_needed": "A provider interval export or readable consumption table.",
            }
        )
    if any(row.get("estimated") for row in ledger["bills"]):
        rows.append(
            {
                "id": "estimated-reading",
                "label": "At least one bill uses an estimated reading.",
                "evidence_needed": "The actual meter read and its date.",
            }
        )
    if service_terms["coverage"] != "complete":
        rows.append(
            {
                "id": "service-terms-missing",
                "label": "Current tariff and contracted-power terms are not recorded.",
                "evidence_needed": "Contract or invoice tariff and power terms with effective dates.",
            }
        )
    else:
        for term in service_terms["current"]:
            has_power = any(
                term.get(key) is not None
                for key in (
                    "contracted_power_kw",
                    "contracted_power_p1_kw",
                    "contracted_power_p2_kw",
                )
            )
            has_tariff = any(
                term.get(key) not in (None, "")
                for key in ("tariff", "access_tariff", "commercial_product")
            )
            missing = [
                label
                for key, label in (
                    ("meter_serial", "meter serial"),
                )
                if term.get(key) in (None, "")
            ]
            if not has_tariff:
                missing.append("tariff")
            if not has_power:
                missing.append("contracted power")
            if missing:
                rows.append(
                    {
                        "id": "service-term-fields-" + term["id"],
                        "label": (
                            f"{term['provider_id']} is missing "
                            + ", ".join(missing)
                            + "."
                        ),
                        "evidence_needed": "The exact provider contract or invoice field.",
                    }
                )
    if payments["undated"]:
        rows.append(
            {
                "id": "payment-due-date-missing",
                "label": "One or more outstanding bills have no due date.",
                "evidence_needed": "The provider invoice due date or payment schedule.",
            }
        )
    if not budgets:
        rows.append(
            {
                "id": "budgets-missing",
                "label": "No owner-configured budget is recorded.",
                "evidence_needed": "A private budget category, period and amount supplied by the owner.",
            }
        )
    if not obligations["next_90_days"] and not ledger["obligations"]:
        rows.append(
            {
                "id": "debts-instalments-missing",
                "label": "No debts, instalments or payment plans are recorded.",
                "evidence_needed": "Owner-supplied private CSV/JSON or approved local schedule.",
            }
        )
    return rows


def _action_queue(
    latest_bill: dict | None,
    anomalies: list[dict],
    payments: dict,
    unresolved: list[dict],
    service_terms: dict,
    savings_candidates: list[dict],
) -> list[dict]:
    queue = [
        {
            "id": "review-local-evidence",
            "label": "Review the source register and extraction drafts locally.",
            "status": "READ ONLY",
        },
        {
            "id": "verify-service-terms",
            "label": "Verify tariff, contracted power, meter and effective dates.",
            "status": "READ ONLY"
            if service_terms["coverage"] == "complete"
            else "BLOCKED",
            "reason": (
                "Current terms are recorded."
                if service_terms["coverage"] == "complete"
                else "The current contract fields are missing."
            ),
        },
    ]
    if latest_bill:
        queue.append(
            {
                "id": "review-latest-bill",
                "label": "Review the latest invoice against its charge lines.",
                "status": "READ ONLY",
            }
        )
    if unresolved:
        queue.append(
            {
                "id": "collect-missing-evidence",
                "label": "Collect the listed missing evidence.",
                "status": "READ ONLY",
            }
        )
    if payments["overdue"] or payments["upcoming"]:
        queue.append(
            {
                "id": "payment-decision",
                "label": "Decide whether to pay an outstanding bill or instalment.",
                "status": "OWNER APPROVAL REQUIRED",
                "risk": "payment",
                "note": "This app never pays. Exact action approval is required immediately before payment.",
            }
        )
    if anomalies:
        queue.append(
            {
                "id": "complaint-or-inspection-decision",
                "label": "Decide whether to send a complaint or accept an inspection charge.",
                "status": "OWNER APPROVAL REQUIRED",
                "risk": "complaint_or_inspection",
                "note": "This app never sends or accepts it. Exact action approval is required.",
            }
        )
    if savings_candidates:
        queue.append(
            {
                "id": "tariff-power-decision",
                "label": "Review whether any saving candidate warrants a tariff or power change.",
                "status": "OWNER APPROVAL REQUIRED",
                "risk": "tariff_or_power_change",
                "note": "This app never changes the contract. Verify terms and approve the exact change separately.",
            }
        )
    return queue


def analyze(ledger: dict, *, as_of: datetime | None = None) -> dict:
    now = as_of or utc_now()
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    ledger = _ledger_as_of(ledger, now)
    bills = _bill_analysis(ledger)
    analysis_bills, _bill_conflicts = _bill_rows_and_conflicts(ledger)
    usage = _usage_analysis(ledger)
    meters = _meter_analysis(ledger)
    profiles = _profile_analysis(ledger)
    expenses = _expense_analysis(ledger)
    obligations = _obligation_analysis(ledger, now.date())
    recurring = _recurring_analysis(ledger)
    budgets = _budget_analysis(ledger)
    payments = _payment_analysis(ledger, now.date())
    service_terms = _service_terms_analysis(ledger, now.date())
    provider_messages = _provider_message_analysis(ledger)
    anomalies = bills["anomalies"] + usage["anomalies"] + meters["anomalies"]
    flexible = [
        row
        for row in expenses["by_category"]
        if row["category"]
        not in {
            "housing",
            "rent",
            "mortgage",
            "utilities",
            "debt",
            "insurance",
            "taxes",
        }
    ][:5]
    savings_candidates = []
    for row in flexible:
        savings_candidates.append(
            {
                "kind": "category_review",
                "category": row["category"],
                "observed_total": row["amount"],
                "why": "Largest non-fixed spending category in the recorded expenses.",
            }
        )
    for row in recurring["items"][:5]:
        savings_candidates.append(
            {
                "kind": "recurring_review",
                "name": row["name"],
                "monthly_equivalent": row["monthly_equivalent"],
                "why": "Large recurring commitment; compare contract terms before changing it.",
            }
        )
    warnings = []
    if not analysis_bills:
        warnings.append("No bills recorded.")
    if not ledger["usage"]:
        warnings.append(
            "No consumption intervals recorded; hourly and daily patterns are unavailable."
        )
    if bills["latest"] and bills["baseline"]["bills_used"] == 0:
        warnings.append("The latest bill has no comparable previous bill.")
    if any(row.get("estimated") for row in ledger["bills"]):
        warnings.append(
            "At least one bill is estimated; request the actual meter reading."
        )
    if service_terms["coverage"] != "complete":
        warnings.append("Current tariff and contracted-power terms are unavailable.")
    unresolved = _unresolved_items(
        ledger,
        bills,
        usage,
        payments,
        service_terms,
        budgets,
        obligations,
    )
    return {
        "schema": 2,
        "generated_at": iso(now),
        "currency": ledger["currency"],
        "ledger_updated_at": ledger.get("updated_at"),
        "source_freshness": {
            "ledger_updated_at": ledger.get("updated_at"),
            "latest_import_at": (
                ledger["imports"][-1]["imported_at"] if ledger["imports"] else None
            ),
            "latest_document_at": (
                ledger["documents"][-1]["attached_at"]
                if ledger["documents"]
                else None
            ),
            "latest_bill_period_end": (
                bills["latest"]["period_end"] if bills["latest"] else None
            ),
            "latest_usage_interval_end": (
                max((row["end"] for row in ledger["usage"]), default=None)
            ),
        },
        "summary": {
            "providers": len(ledger["providers"]),
            "bills": len(analysis_bills),
            "usage_intervals": len(ledger["usage"]),
            "hourly_profiles": len(profiles["profiles"]),
            "expenses": len(ledger["expenses"]),
            "obligations": len(ledger["obligations"]),
            "recurring": len(ledger["recurring"]),
            "recorded_usage_kwh": usage["total_kwh"],
            "recorded_expenses": expenses["total"],
            "remaining_debt": obligations["remaining_principal"],
        },
        "coverage": {
            "bills": "recorded" if ledger["bills"] else "missing",
            "usage": "recorded" if ledger["usage"] else "missing",
            "hourly": "recorded" if usage["hourly_available"] else "unavailable",
            "service_terms": service_terms["coverage"],
            "debts": "recorded" if ledger["obligations"] else "missing",
            "budgets": "recorded" if budgets else "missing",
            "payments": "recorded" if ledger["payments"] else "no-payment-records",
        },
        "latest_bill": bills["latest"],
        "bill_history": sorted(
            analysis_bills,
            key=lambda row: (
                row.get("period_end") or "",
                row.get("issue_date") or "",
                row["id"],
            ),
        ),
        "bill_baseline": bills["baseline"],
        "bill_deltas": {
            "amount": bills["amount_delta"],
            "usage_kwh": bills["usage_delta_kwh"],
            "line_items": bills["line_item_deltas"],
        },
        "why_latest_bill_is_high": bills["why_high"],
        "consumption": usage,
        "hourly_profiles": profiles["profiles"],
        "meter_readings": meters,
        "expenses": expenses,
        "obligations": obligations,
        "recurring": recurring,
        "budgets": budgets,
        "payments": payments,
        "service_terms": service_terms,
        "provider_messages": provider_messages,
        "anomalies": anomalies,
        "savings_candidates": savings_candidates,
        "warnings": warnings,
        "unresolved": unresolved,
        "action_queue": _action_queue(
            bills["latest"],
            anomalies,
            payments,
            unresolved,
            service_terms,
            savings_candidates,
        ),
        "high_risk_actions": [
            {
                "id": key,
                **value,
                "status": "OWNER APPROVAL REQUIRED",
                "write_enabled": False,
                "approval_flag_is_not_approval": True,
            }
            for key, value in HIGH_RISK_ACTIONS.items()
        ],
        "method": "Deterministic arithmetic over user-provided records; no model was used for calculation.",
    }


def _artifact_id(now: datetime) -> str:
    return "analysis-" + now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _unique_path(parent: Path, stem: str, suffix: str) -> Path:
    candidate = parent / f"{stem}{suffix}"
    counter = 2
    while candidate.exists():
        candidate = parent / f"{stem}-{counter}{suffix}"
        counter += 1
    return candidate


def _write_analysis_unlocked(root: str | Path | None, result: dict) -> dict:
    destination = data_root(root) / "artifacts"
    _private_dir(destination)
    now = _parse_dt(result["generated_at"])
    stem = _artifact_id(now)
    json_path = _unique_path(destination, stem, ".json")
    md_path = json_path.with_suffix(".md")
    if md_path.exists():
        md_path = _unique_path(destination, json_path.stem, ".md")
    payload = {**result, "artifact_id": json_path.stem}
    _atomic_json(json_path, payload)
    _atomic_text(md_path, render_markdown(payload))
    digest = hashlib.sha256(json_path.read_bytes()).hexdigest()
    index = destination / "index.jsonl"
    _private_dir(index.parent)
    with index.open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "id": json_path.stem,
                    "created_at": result["generated_at"],
                    "json": json_path.name,
                    "markdown": md_path.name,
                    "sha256": digest,
                },
                sort_keys=True,
            )
            + "\n"
        )
    index.chmod(0o600)
    return {
        "ok": True,
        "artifact_id": json_path.stem,
        "json": "$DATA/finance/artifacts/" + json_path.name,
        "markdown": "$DATA/finance/artifacts/" + md_path.name,
        "sha256": digest,
    }


def _money_text(amount: object, currency: str) -> str:
    if amount is None:
        return "unavailable"
    try:
        value = f"{float(str(amount)):,.2f}"
    except (TypeError, ValueError):
        return f"{amount} {currency}"
    return f"{currency} {value}"


def _quantity_text(value: object, unit: str) -> str:
    return f"{value} {unit}" if isinstance(value, (int, float)) else "unavailable"


def render_markdown(result: dict) -> str:
    currency = result.get("currency") or "EUR"
    lines = [
        f"# Household finance review — {result['generated_at'][:10]}",
        "",
        "Deterministic analysis of local, user-provided records. No utility account was accessed.",
        "",
        "## Snapshot",
        "",
        f"- Bills: {result['summary']['bills']}",
        f"- Consumption intervals: {result['summary']['usage_intervals']}",
        f"- Recorded usage: {_quantity_text(result['summary']['recorded_usage_kwh'], 'kWh')}",
        f"- Recorded expenses: {_money_text(result['summary']['recorded_expenses'], currency)}",
        f"- Remaining debt: {_money_text(result['summary']['remaining_debt'], currency)}",
        "",
        "## Latest bill",
        "",
    ]
    latest = result.get("latest_bill")
    if latest:
        lines += [
            f"- {_money_text(latest['amount'], latest['currency'])} for {latest['period_start']} to {latest['period_end']}",
            f"- Usage: {latest.get('usage_kwh') if latest.get('usage_kwh') is not None else 'not recorded'} kWh",
        ]
    else:
        lines.append("- No bill recorded.")
    lines += ["", "### Why it changed", ""]
    for item in result.get("why_latest_bill_is_high") or [
        "No comparison is available."
    ]:
        lines.append(f"- {item}")
    deltas = (result.get("bill_deltas") or {}).get("line_items") or []
    if deltas:
        lines += ["", "### Charge-line comparison", ""]
        for row in deltas[:8]:
            delta = row.get("delta")
            suffix = f"; change {delta:+.2f}" if isinstance(delta, (int, float)) else ""
            lines.append(
                f"- {row['label']}: {_money_text(row['amount'], currency)}{suffix}"
            )
    lines += ["", "## Consumption patterns", ""]
    consumption = result.get("consumption") or {}
    lines.append(
        f"- Total recorded: {_quantity_text(consumption.get('total_kwh'), 'kWh')}; "
        f"peak hours: {', '.join(consumption.get('peak_hours') or []) or 'not available'}."
    )
    for row in (consumption.get("months") or [])[-6:]:
        lines.append(
            f"- {row['month']}: {row['kwh']} kWh, {_money_text(row['cost'], currency)}"
        )
    for row in consumption.get("absence_periods") or []:
        lines.append(
            f"- During “{row['label']}” ({row['start'][:10]} to {row['end'][:10]}): "
            f"{_quantity_text(row['kwh'], 'kWh')} recorded; "
            f"coverage {row['coverage']} ({row['coverage_percent']}%)."
        )
    for row in consumption.get("protection_off_periods") or []:
        lines.append(
            f"- During protection-off/empty event “{row['kind']}” "
            f"({row['start'][:10]} to {row['end'][:10]}): "
            f"{_quantity_text(row['kwh'], 'kWh')} recorded; "
            f"coverage {row['coverage']} ({row['coverage_percent']}%)."
        )
    lines += ["", "## Tariff, meter and payments", ""]
    terms = (result.get("service_terms") or {}).get("current") or []
    if terms:
        for row in terms:
            power_parts = []
            if row.get("contracted_power_p1_kw") is not None:
                power_parts.append(
                    f"P1 {_quantity_text(row.get('contracted_power_p1_kw'), 'kW')}"
                )
            if row.get("contracted_power_p2_kw") is not None:
                power_parts.append(
                    f"P2 {_quantity_text(row.get('contracted_power_p2_kw'), 'kW')}"
                )
            if not power_parts:
                power_parts.append(
                    _quantity_text(row.get("contracted_power_kw"), "kW")
                )
            lines.append(
                f"- {row['provider_id']}: tariff {row.get('tariff') or 'unavailable'}; "
                f"contracted power {' / '.join(power_parts)}; "
                f"meter {row.get('meter_serial') or 'unavailable'}; "
                f"effective {row['effective_from']}."
            )
    else:
        lines.append("- Current tariff, power and meter terms are unavailable.")
    payments = result.get("payments") or {}
    for row in payments.get("by_currency") or []:
        lines.append(
            f"- {row['currency']}: billed {_money_text(row['billed'], row['currency'])}; "
            f"paid {_money_text(row['paid'], row['currency'])}; "
            f"outstanding {_money_text(row['outstanding'], row['currency'])}."
        )
    for row in payments.get("overdue") or []:
        lines.append(
            f"- Overdue candidate: {row['bill_id']} — "
            f"{_money_text(row['outstanding'], row['currency'])} due {row['due_date']}."
        )
    lines += ["", "## Expenses and commitments", ""]
    for row in (result.get("expenses") or {}).get("by_category", [])[:8]:
        lines.append(f"- {row['category']}: {_money_text(row['amount'], currency)}")
    for row in (result.get("recurring") or {}).get("items", [])[:8]:
        lines.append(
            f"- Recurring: {row['name']} — {_money_text(row['monthly_equivalent'], currency)}/month equivalent"
        )
    for row in (result.get("obligations") or {}).get("next_90_days", [])[:12]:
        lines.append(
            f"- Due {row['due_date']}: {row['name']} {_money_text(row['amount'], currency)}"
        )
    lines += ["", "## Budgets", ""]
    for row in result.get("budgets") or []:
        if row.get("remaining") is None:
            lines.append(
                f"- {row['category']}: budget {row.get('budget')} "
                f"{currency}; balance unavailable because invoice periods overlap."
            )
        else:
            lines.append(
                f"- {row['category']}: spent {_money_text(row['spent'], currency)} of "
                f"{_money_text(row['budget'], currency)}; "
                f"{'over' if row['over_budget'] else 'remaining'} "
                f"{_money_text(abs(row['remaining']), currency)}"
            )
    if not result.get("budgets"):
        lines.append("- No budgets recorded.")
    lines += ["", "## Checks and anomalies", ""]
    for item in result.get("anomalies") or []:
        lines.append(f"- **{item['kind']}** — {item['note']}")
    if not result.get("anomalies"):
        lines.append("- No deterministic anomaly crossed its rule.")
    for item in result.get("warnings") or []:
        lines.append(f"- Warning: {item}")
    lines += ["", "## Savings candidates", ""]
    for item in result.get("savings_candidates") or []:
        lines.append(
            f"- **{item.get('category') or item.get('name')}** — {item['why']}"
        )
    lines += ["", "## Missing evidence", ""]
    for item in result.get("unresolved") or []:
        lines.append(f"- {item['label']} Needed: {item['evidence_needed']}")
    if not result.get("unresolved"):
        lines.append("- No deterministic evidence gap was recorded.")
    lines += ["", "## Action queue", ""]
    for item in result.get("action_queue") or []:
        lines.append(f"- **{item['status']}** — {item['label']}")
    lines += [
        "",
        "## Boundary",
        "",
        "- These are arithmetic findings, not financial or legal advice.",
        "- Nothing was paid, disputed, cancelled, booked or sent.",
        "- Verify every disputed fee and contract term against the provider's written record.",
        "",
    ]
    return "\n".join(lines)


def ledger_status(root: str | Path | None = None) -> dict:
    root_data = data_root(root)
    ledger = load_ledger(root)
    artifacts = root_data / "artifacts"
    history = []
    index = artifacts / "index.jsonl"
    if index.is_file():
        for line in index.read_text(encoding="utf-8").splitlines()[-20:]:
            try:
                history.append(json.loads(line))
            except ValueError:
                pass
    return {
        "ok": True,
        "ledger": "$DATA/finance/ledger.json",
        "currency": ledger["currency"],
        "updated_at": ledger.get("updated_at"),
        "counts": {
            kind: len(ledger.get(kind) or [])
            for kind in (
                "providers",
                "bills",
                "meter_readings",
                "usage",
                "payments",
                "expenses",
                "obligations",
                "recurring",
                "budgets",
                "absences",
                "service_terms",
                "protection_events",
                "provider_messages",
                "consumption_profiles",
                "documents",
            )
        },
        "artifacts": history,
    }


@contextmanager
def artifact_lock(root: str | Path | None):
    """Serialize artifact index appends in this process family."""
    path = data_root(root) / "artifacts" / ".lock"
    _private_dir(path.parent)
    handle = path.open("a+", encoding="utf-8")
    try:
        try:
            path.chmod(0o600)
        except OSError:
            pass
        try:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        except (ImportError, OSError):
            pass
        yield
    finally:
        try:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except (ImportError, OSError):
            pass
        handle.close()


def write_analysis(root: str | Path | None, result: dict) -> dict:
    with artifact_lock(root):
        return _write_analysis_unlocked(root, result)
