"""Bounded, deterministic cash-flow scenarios, not financial facts or advice."""
from __future__ import annotations
import json
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext

SCHEMA = "venture.finance-scenario.v1"
INPUT_KEYS = {"name", "currency", "opening_cash", "monthly_revenue", "monthly_cost",
              "months", "assumptions", "sources"}
MONEY = re.compile(r"^(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?$")


class ScenarioError(ValueError):
    pass


def _text(value, label, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or any(ord(c)<32 and c not in '\n\t' for c in value):
        raise ScenarioError("invalid " + label)
    return value.strip()


def _money(value, label):
    # Strings avoid platform floating-point coercion; booleans and NaN never pass.
    if not isinstance(value, str) or not MONEY.fullmatch(value):
        raise ScenarioError(label + " must be a nonnegative decimal string with at most two decimal places")
    return Decimal(value)


def calculate(inputs):
    if not isinstance(inputs, dict) or set(inputs) != INPUT_KEYS:
        raise ScenarioError("scenario fields must be exactly: " + ", ".join(sorted(INPUT_KEYS)))
    name = _text(inputs["name"], "name", 160)
    currency = inputs["currency"]
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise ScenarioError("currency must be an explicit three-letter code")
    months = inputs["months"]
    if type(months) is not int or not 1 <= months <= 120:
        raise ScenarioError("months must be an integer from 1 to 120")
    assumptions = inputs["assumptions"]
    sources = inputs["sources"]
    if not isinstance(assumptions, list) or not 1 <= len(assumptions) <= 20:
        raise ScenarioError("supply 1–20 explicit assumptions")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 20:
        raise ScenarioError("supply 1–20 source references (or explicitly label owner estimates)")
    assumptions = [_text(x, "assumption", 1000) for x in assumptions]
    sources = [_text(x, "source reference", 1000) for x in sources]
    with localcontext() as ctx:
        ctx.prec = 50
        cash = _money(inputs["opening_cash"], "opening_cash")
        revenue = _money(inputs["monthly_revenue"], "monthly_revenue")
        cost = _money(inputs["monthly_cost"], "monthly_cost")
        def fmt(d):
            with localcontext() as formatting:
                formatting.prec = 50
                return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))
        net = revenue - cost
        burn = max(cost - revenue, Decimal(0))
        rows = [{"month": m, "cash": fmt(cash + net*m), "revenue": fmt(revenue),
                 "cost": fmt(cost), "net": fmt(net)} for m in range(1, months+1)]
        runway = fmt(cash / burn) if burn else None
    normalized = {"name": name, "currency": currency, "opening_cash": fmt(cash),
                  "monthly_revenue": fmt(revenue), "monthly_cost": fmt(cost), "months": months,
                  "assumptions": assumptions, "sources": sources}
    return {"schema": SCHEMA, "classification": "forecast-not-actuals", "inputs": normalized,
            "formula": "cash(month) = opening_cash + month * (monthly_revenue - monthly_cost)",
            "net_monthly": fmt(net), "burn_monthly": fmt(burn), "runway_months": runway,
            "runway_note": "No finite depletion from these constant assumptions" if not burn else "Linear estimate, not a guarantee",
            "months": rows, "financial_commitment_authorized": False,
            "model": "constant-monthly-cashflow", "limitations": [
                "No taxes, interest, timing variation, seasonality or one-off costs unless included in inputs.",
                "Input source references are owner assertions, not independently verified facts."]}


def parse_saved(content):
    if not isinstance(content, str) or len(content.encode()) > 128*1024:
        raise ScenarioError("invalid scenario artifact content")
    try:
        record = json.loads(content, parse_constant=lambda s: (_ for _ in ()).throw(ScenarioError("nonfinite JSON")))
    except (ValueError, TypeError, RecursionError) as exc:
        raise ScenarioError("scenario artifact is not valid JSON") from exc
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise ScenarioError("not a Venture scenario artifact")
    # Recompute, do not trust a saved derived result or a model's arithmetic.
    computed = calculate(record.get("inputs"))
    for key in ("classification", "net_monthly", "burn_monthly", "runway_months", "months", "financial_commitment_authorized"):
        if record.get(key) != computed[key]:
            raise ScenarioError("stored scenario derivation differs: " + key)
    return computed


SUBSCRIPTIONS_SCHEMA = "venture.finance-subscriptions.v1"
SUB_INPUT_KEYS = {"name", "currency", "items", "notes"}
SUB_ITEM_KEYS = {"service", "billing_cycle", "standard_cost", "actual_cost", "status", "discount_note", "renewal_date"}


def calculate_subscriptions(inputs):
    if not isinstance(inputs, dict) or set(inputs) != SUB_INPUT_KEYS:
        raise ScenarioError("subscription fields must be exactly: " + ", ".join(sorted(SUB_INPUT_KEYS)))
    name = _text(inputs["name"], "name", 160)
    currency = inputs["currency"]
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise ScenarioError("currency must be an explicit three-letter code")
    notes = inputs["notes"]
    if not isinstance(notes, list) or len(notes) > 20:
        raise ScenarioError("notes must be a list of up to 20 strings")
    notes = [_text(x, "note", 500) for x in notes]
    raw_items = inputs["items"]
    if not isinstance(raw_items, list) or not 1 <= len(raw_items) <= 30:
        raise ScenarioError("supply 1–30 subscription or fixed-cost items")
    normalized_inputs = []
    normalized_items = []
    with localcontext() as ctx:
        ctx.prec = 50
        def fmt(d):
            with localcontext() as formatting:
                formatting.prec = 50
                return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))
        m_std_total = Decimal(0)
        m_act_total = Decimal(0)
        active_count = 0
        limited_count = 0
        for item in raw_items:
            if not isinstance(item, dict) or set(item) != SUB_ITEM_KEYS:
                raise ScenarioError("each item must have: " + ", ".join(sorted(SUB_ITEM_KEYS)))
            service = _text(item["service"], "service", 160)
            cycle = item["billing_cycle"]
            if cycle not in {"monthly", "annual"}:
                raise ScenarioError("billing_cycle must be monthly or annual")
            status = item["status"]
            if status not in {"active", "limited", "paused"}:
                raise ScenarioError("status must be active, limited or paused")
            std = _money(item["standard_cost"], "standard_cost")
            act = _money(item["actual_cost"], "actual_cost")
            discount_note = _text(item["discount_note"], "discount_note", 300) if item["discount_note"] else "none"
            renewal_date = _text(item["renewal_date"], "renewal_date", 64) if item["renewal_date"] else "unknown"
            divisor = Decimal(12) if cycle == "annual" else Decimal(1)
            m_std = std / divisor
            m_act = act / divisor
            if status != "paused":
                m_std_total += m_std
                m_act_total += m_act
            if status == "active":
                active_count += 1
            elif status == "limited":
                limited_count += 1
            normalized_inputs.append({
                "service": service, "billing_cycle": cycle,
                "standard_cost": fmt(std), "actual_cost": fmt(act),
                "status": status, "discount_note": discount_note, "renewal_date": renewal_date,
            })
            normalized_items.append({
                "service": service, "billing_cycle": cycle,
                "standard_cost": fmt(std), "actual_cost": fmt(act),
                "monthly_actual": fmt(m_act), "status": status,
                "discount_note": discount_note, "renewal_date": renewal_date,
            })
        savings = max(m_std_total - m_act_total, Decimal(0))
        annual_total = m_act_total * Decimal(12)
    return {
        "schema": SUBSCRIPTIONS_SCHEMA,
        "classification": "owner-entered-ledger-not-bank-actuals",
        "inputs": {"name": name, "currency": currency, "items": normalized_inputs, "notes": notes},
        "items": normalized_items,
        "monthly_standard_total": fmt(m_std_total),
        "monthly_actual_total": fmt(m_act_total),
        "monthly_savings": fmt(savings),
        "annual_actual_total": fmt(annual_total),
        "active_count": active_count,
        "limited_count": limited_count,
        "financial_commitment_authorized": False,
    }


def parse_saved_subscriptions(content):
    if not isinstance(content, str) or len(content.encode()) > 128*1024:
        raise ScenarioError("invalid subscription ledger content")
    try:
        record = json.loads(content, parse_constant=lambda s: (_ for _ in ()).throw(ScenarioError("nonfinite JSON")))
    except (ValueError, TypeError, RecursionError) as exc:
        raise ScenarioError("subscription ledger is not valid JSON") from exc
    if not isinstance(record, dict) or record.get("schema") != SUBSCRIPTIONS_SCHEMA:
        raise ScenarioError("not a Venture subscription ledger artifact")
    computed = calculate_subscriptions(record.get("inputs"))
    for key in ("classification", "monthly_standard_total", "monthly_actual_total", "monthly_savings", "annual_actual_total", "financial_commitment_authorized"):
        if record.get(key) != computed[key]:
            raise ScenarioError("stored subscription ledger differs: " + key)
    return computed
