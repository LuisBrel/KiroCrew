"""Deterministic Pepe Energy API-baseline adapter.

The adapter reads a private capture of Pepe's own read-only responses and emits
only ledger fields needed for finance analysis. It never copies identity, bank,
payment URL or account-address fields into the bundle.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import core


class PepeImportError(core.FinanceError):
    """A Pepe baseline cannot be converted safely."""


def _body(captured: dict, needle: str, required_key: str = "") -> dict:
    matches = []
    for key, row in captured.items():
        if needle not in key or not isinstance(row, dict):
            continue
        body = row.get("body")
        if (
            isinstance(body, dict)
            and (not required_key or required_key in body)
        ):
            matches.append(body)
    if len(matches) != 1:
        raise PepeImportError(f"baseline must contain exactly one {needle} response")
    return matches[0]


def _date(value: object, label: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise PepeImportError(f"{label} is missing")
    try:
        return core._date_text(text[:10], label)
    except core.FinanceError as exc:
        raise PepeImportError(f"{label} is invalid") from exc


def _stable(prefix: str, *parts: object) -> str:
    digest = hashlib.sha256(
        "|".join(str(part or "") for part in parts).encode("utf-8")
    ).hexdigest()[:20]
    return f"{prefix}-{digest}"


def _number_or_none(value: object) -> float | None:
    if value in (None, ""):
        return None
    return float(value)


def _invoice_status(raw: dict) -> tuple[str, float]:
    state = str(raw.get("payment_state") or "").strip().casefold()
    total = float(raw.get("total_amount") or 0)
    residual = _number_or_none(raw.get("residual_amount"))
    if state in {"paid", "pagada", "pagado", "settled"}:
        return "paid", total
    if residual is not None:
        return state or "issued", max(0.0, total - max(0.0, residual))
    return state or "issued", 0.0


def _month_end(month: str) -> str:
    start = date.fromisoformat(month + "-01")
    next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    return next_month.isoformat()


def _price_period(value: object) -> str:
    text = str(value or "").strip().casefold()
    match = re.match(r"(p[123])\b", text)
    return match.group(1) if match else text


def build_bundle(captured: object, *, source_sha256: str = "") -> dict:
    if not isinstance(captured, dict):
        raise PepeImportError("Pepe baseline must be a JSON object")
    invoices_body = _body(captured, "/invoices/by_period")
    contract_body = _body(captured, "/contracts/electricity/", "contract")
    months_body = _body(captured, "/consumption/months")
    heatmap_body = _body(captured, "/consumption/heatmap")

    bundle: dict = {
        "schema": core.SCHEMA,
        "currency": "EUR",
        "providers": [
            {
                "id": "pepe",
                "name": "Pepe Energy",
                "kind": "electricity",
            }
        ],
        "bills": [],
        "usage": [],
        "meter_readings": [],
        "provider_messages": [],
        "service_terms": [],
        "consumption_profiles": [],
    }

    invoice_stream = []
    periods = invoices_body.get("periods")
    if not isinstance(periods, list):
        raise PepeImportError("invoice periods are missing")
    for period in periods:
        if not isinstance(period, dict):
            continue
        if str(period.get("type") or "").casefold() != "electricity":
            continue
        for raw in period.get("invoices") or []:
            if (
                isinstance(raw, dict)
                and not raw.get("voided")
                and str(raw.get("type") or "electricity").casefold()
                == "electricity"
            ):
                invoice_stream.append(raw)
    seen = set()
    for raw in invoice_stream:
        identity = str(raw.get("code") or raw.get("number") or raw.get("id") or "")
        if not identity or identity in seen:
            continue
        seen.add(identity)
        status, paid = _invoice_status(raw)
        lines = []
        for line in raw.get("invoice_lines") or []:
            if not isinstance(line, dict):
                continue
            label = str(line.get("name") or "").strip()
            amount = line.get("amount")
            if label and amount not in (None, ""):
                lines.append({"label": label[:120], "amount": amount})
        try:
            line_total = sum(float(line["amount"]) for line in lines)
            invoice_total = float(raw.get("total_amount") or 0)
        except (TypeError, ValueError):
            line_total = invoice_total = 0
        lines_are_breakdown = bool(lines) and abs(line_total - invoice_total) <= 0.05
        bundle["bills"].append(
            {
                "id": _stable("pepe-bill", identity),
                "provider_id": "pepe",
                "period_start": _date(
                    raw.get("period_start_date"), "invoice period_start"
                ),
                "period_end": _date(
                    raw.get("period_end_date"), "invoice period_end"
                ),
                "issue_date": _date(raw.get("invoice_date"), "invoice date"),
                "due_date": _date(raw.get("date_due"), "invoice due date"),
                "amount": raw.get("total_amount"),
                "currency": "EUR",
                "usage_kwh": raw.get("consumption_kwh"),
                "status": status,
                "estimated": False,
                "paid_amount": paid,
                "payment_status": status,
                "line_items": lines if lines_are_breakdown else [],
                "adjustments": [] if lines_are_breakdown else lines,
                "source": "Pepe Energy API: invoices/by_period",
            }
        )

    contract = contract_body.get("contract")
    if not isinstance(contract, dict):
        raise PepeImportError("electricity contract is missing")
    tariff = contract.get("access_tariff")
    access_tariff_name = (
        str(tariff.get("name") or tariff.get("hourly_discrimination_friendly_name") or "")
        if isinstance(tariff, dict)
        else ""
    )
    commercial_product = ""
    for option in contract_body.get("price_list_options") or []:
        if isinstance(option, dict) and option.get("current"):
            commercial_product = str(
                option.get("friendly_name") or option.get("code") or ""
            ).strip()
            if commercial_product:
                break
    tariff_name = commercial_product or access_tariff_name
    activation = contract.get("activation_date") or contract.get("create_date")
    bundle["service_terms"].append(
        {
            "id": _stable(
                "pepe-term",
                contract.get("code") or contract.get("activation_date") or tariff_name,
            ),
            "provider_id": "pepe",
            "effective_from": _date(activation, "contract activation date"),
            "tariff": tariff_name,
                "access_tariff": access_tariff_name,
                "commercial_product": commercial_product,
            "contracted_power_kw": None,
            "contracted_power_p1_kw": contract.get("power_p1_kw"),
            "contracted_power_p2_kw": contract.get("power_p2_kw"),
            "meter_serial": "",
            "billing_frequency": "monthly",
            "source": "Pepe Energy API: electricity contract",
        }
    )

    month_periods = months_body.get("periods")
    if not isinstance(month_periods, list):
        raise PepeImportError("monthly consumption periods are missing")
    for period in month_periods:
        if not isinstance(period, dict):
            continue
        price_period = str(
            (period.get("period") or {}).get("period_name")
            if isinstance(period.get("period"), dict)
            else ""
        ).strip().casefold()
        for row in period.get("months") or []:
            if not isinstance(row, dict):
                continue
            month = str(row.get("month") or "")[:7]
            if len(month) != 7:
                continue
            value = row.get("value")
            consumption = (
                value.get("consumption")
                if isinstance(value, dict)
                else value
            )
            try:
                kwh = core._number(
                    consumption,
                    "Pepe monthly consumption",
                    nonnegative=True,
                )
            except core.FinanceError:
                # A missing month is unavailable. It is omitted, never stored as 0.
                continue
            bundle["usage"].append(
                {
                    "id": _stable("pepe-month", month, price_period),
                    "provider_id": "pepe",
                    "cups": "",
                    "start": month + "-01",
                    "end": _month_end(month),
                    "kwh": kwh,
                    "cost": None,
                    "currency": "EUR",
                    "resolution": "month",
                    "price_period": _price_period(price_period),
                    "source": "Pepe Energy API: consumption/months",
                }
            )

    average = heatmap_body.get("consumptions_average")
    if (
        heatmap_body.get("has_data") is not False
        and isinstance(average, list)
        and len(average) == 24
    ):
        weekday_matrix = []
        for hours in average:
            if not isinstance(hours, list) or len(hours) != 7:
                raise PepeImportError("heatmap must contain 24 hourly rows of 7 days")
            weekday_matrix.append([float(value) for value in hours])
        hourly = [
            sum(row) / 7 for row in weekday_matrix
        ]
        by_weekday = [
            [weekday_matrix[hour][day] for hour in range(24)]
            for day in range(7)
        ]
        bundle["consumption_profiles"].append(
            {
                "id": _stable(
                    "pepe-hourly",
                    heatmap_body.get("from"),
                    heatmap_body.get("to"),
                ),
                "provider_id": "pepe",
                "from": _date(heatmap_body.get("from"), "heatmap start"),
                "to": _date(heatmap_body.get("to"), "heatmap end"),
                "hourly_average": hourly,
                "weekday_hourly_average": by_weekday,
                "source": "Pepe Energy API: consumption/heatmap",
            }
        )

    try:
        validated = core._validate_fragment(
            bundle,
            "EUR",
            core.data_root(),
        )
    except core.FinanceError as exc:
        raise PepeImportError("Pepe baseline did not produce a valid finance bundle") from exc
    validated["_source_sha256"] = source_sha256
    return validated


def _merge_ocr_drafts(root: str | Path | None, bundle: dict) -> dict:
    drafts = []
    allowed_providers = {
        str(row.get("id") or "")
        for row in bundle.get("providers") or []
        if isinstance(row, dict)
    }
    ocr_root = core.data_root(root) / "ocr"
    for path in sorted(ocr_root.glob("*/draft.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        candidate = row.get("candidate_bundle") if isinstance(row, dict) else None
        candidate_providers = set()
        if isinstance(candidate, dict):
            candidate_providers = {
                str(provider.get("id") or "")
                for provider in candidate.get("providers") or []
                if isinstance(provider, dict)
            }
        if isinstance(candidate, dict) and candidate_providers & allowed_providers:
            drafts.append(candidate)
    if not drafts:
        return bundle

    bills = {
        (row["period_start"], row["period_end"], row["currency"]): row
        for row in bundle["bills"]
    }
    latest_terms = {}
    meter_readings = {
        (
            row.get("provider_id"),
            row.get("at"),
            row.get("reading_kwh"),
            row.get("meter_serial") or "",
            row.get("kind") or "",
        ): row
        for row in bundle.get("meter_readings") or []
    }
    provider_messages = {
        row.get("id"): row for row in bundle.get("provider_messages") or []
    }
    usage = {
        (str(row["start"])[:7], str(row.get("price_period") or "")): row
        for row in bundle["usage"]
    }
    for draft in drafts:
        for incoming in draft.get("bills") or []:
            if incoming.get("provider_id") not in allowed_providers:
                continue
            key = (
                incoming.get("period_start"),
                incoming.get("period_end"),
                incoming.get("currency", "EUR"),
            )
            target = bills.get(key)
            if target is None:
                candidates = [
                    row
                    for candidate_key, row in bills.items()
                    if candidate_key[2] == key[2]
                    and row.get("period_start")
                    and row.get("period_end")
                    and incoming.get("period_start")
                    and incoming.get("period_end")
                    and max(row["period_start"], incoming["period_start"])
                    < min(row["period_end"], incoming["period_end"])
                    and abs(
                        float(row.get("amount") or 0)
                        - float(incoming.get("amount") or 0)
                    )
                    <= 0.05
                ]
                if not candidates:
                    candidates = [
                        row
                        for candidate_key, row in bills.items()
                        if candidate_key[2] == key[2]
                        and abs(
                            float(row.get("amount") or 0)
                            - float(incoming.get("amount") or 0)
                        )
                        <= 0.05
                        and row.get("issue_date")
                        and incoming.get("issue_date")
                        and str(row["issue_date"])[:7]
                        == str(incoming["issue_date"])[:7]
                    ]
                if len(candidates) == 1:
                    target = candidates[0]
            if target is None:
                bills[key] = incoming
                continue
            if incoming.get("line_items"):
                target["line_items"] = incoming["line_items"]
            for field in ("issue_date", "due_date"):
                if not target.get(field) and incoming.get(field):
                    target[field] = incoming[field]
            if target.get("usage_kwh") is None and incoming.get("usage_kwh") is not None:
                target["usage_kwh"] = incoming["usage_kwh"]
            if incoming.get("estimated"):
                target["estimated"] = True
            target["source"] = (
                str(target.get("source") or "Pepe Energy API")
                + "; local PDF extraction"
            )
        for term in draft.get("service_terms") or []:
            if term.get("provider_id") not in allowed_providers:
                continue
            latest_terms[term.get("effective_from") or ""] = term
        for row in draft.get("usage") or []:
            if row.get("provider_id") not in allowed_providers:
                continue
            key = (
                str(row.get("start") or "")[:7],
                _price_period(row.get("price_period")),
            )
            usage.setdefault(key, row)
        for row in draft.get("meter_readings") or []:
            if row.get("provider_id") not in allowed_providers:
                continue
            key = (
                row.get("provider_id"),
                row.get("at"),
                row.get("reading_kwh"),
                row.get("meter_serial") or "",
                row.get("kind") or "",
            )
            meter_readings.setdefault(key, row)
        for row in draft.get("provider_messages") or []:
            if row.get("provider_id") not in allowed_providers:
                continue
            provider_messages.setdefault(row.get("id"), row)

    api_terms = bundle.get("service_terms") or []
    if api_terms and latest_terms:
        target = api_terms[0]
        incoming = latest_terms[sorted(latest_terms)[-1]]
        for field in (
            "tariff",
            "access_tariff",
            "commercial_product",
            "contracted_power_kw",
            "contracted_power_p1_kw",
            "contracted_power_p2_kw",
            "meter_serial",
            "billing_frequency",
        ):
            if target.get(field) in (None, "") and incoming.get(field) not in (None, ""):
                target[field] = incoming[field]
        if incoming.get("meter_serial") or incoming.get("tariff"):
            target["source"] = (
                str(target.get("source") or "Pepe Energy API")
                + "; local invoice confirmation"
            )
    bundle["bills"] = sorted(
        bills.values(),
        key=lambda row: (row.get("period_end") or "", row.get("id") or ""),
    )
    bundle["usage"] = sorted(
        usage.values(),
        key=lambda row: (row.get("start") or "", row.get("price_period") or ""),
    )
    bundle["meter_readings"] = sorted(
        meter_readings.values(),
        key=lambda row: (row.get("at") or "", row.get("id") or ""),
    )
    bundle["provider_messages"] = sorted(
        provider_messages.values(),
        key=lambda row: (row.get("date") or "", row.get("id") or ""),
    )
    return bundle


def preview_file(
    root: str | Path | None,
    baseline: str | Path,
    *,
    with_ocr: bool = False,
) -> dict:
    path = Path(baseline).expanduser()
    if not path.is_file():
        raise PepeImportError("Pepe baseline file is missing")
    if path.stat().st_size > core.MAX_INPUT_BYTES:
        raise PepeImportError("Pepe baseline is larger than the local limit")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        captured = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError):
        raise PepeImportError("Pepe baseline is not valid JSON") from None
    bundle = build_bundle(
        captured,
        source_sha256=digest,
    )
    bundle.pop("_source_sha256", None)
    if with_ocr:
        bundle = _merge_ocr_drafts(root, bundle)
        try:
            bundle = core._validate_fragment(bundle, "EUR", core.data_root(root))
        except core.FinanceError as exc:
            raise PepeImportError(
                "OCR enrichment did not produce a valid finance bundle"
            ) from exc
    sources = core.data_root(root) / "sources"
    core._private_dir(sources)
    stored = sources / f"pepe-api-{digest}.json"
    if not stored.exists():
        shutil.copyfile(path, stored)
        stored.chmod(0o600)
    preview_path = (
        core.data_root(root)
        / "import-previews"
        / f"pepe-source-{digest[:20]}.json"
    )
    core._atomic_json(preview_path, bundle)
    receipt = core.create_import_preview(root, preview_path)
    receipt["source"] = "pepe-api-baseline"
    receipt["source_stored"] = f"sources/{stored.name}"
    return receipt
