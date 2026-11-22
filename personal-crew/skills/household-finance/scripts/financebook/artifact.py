"""Self-contained, owner-only HTML dashboard for deterministic finance analysis."""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

from . import core

MADRID_TZ = ZoneInfo("Europe/Madrid")
_MONTH_NAMES = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def _human_ts(value: object) -> str:
    text = str(value or "").strip()
    if not text or text == "unavailable":
        return "unavailable"
    try:
        norm = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        local = dt.astimezone(MADRID_TZ)
        tz_abbr = local.tzname() or "CET"
        return f"{local.day:02d} {_MONTH_NAMES[local.month - 1]} {local.year}, {local.strftime('%H:%M')} {tz_abbr}"
    except ValueError:
        return text


def _human_date(value: object) -> str:
    text = str(value or "").strip()
    if not text or text == "unavailable":
        return "unavailable"
    if "T" in text:
        return _human_ts(text)
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", text[:10])
    if m:
        yr, mo, dy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12:
            return f"{dy:02d} {_MONTH_NAMES[mo - 1]} {yr}"
    return text


def _month_year(value: object) -> str:
    text = str(value or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})", text)
    if m:
        yr, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{_MONTH_NAMES[mo - 1]} {yr}"
    return text or "unavailable"

SLUG = "personal-finance-overview"
NAME = "Personal Finance Overview"
DESCRIPTION = "Owner-only household finance and energy dashboard built from local evidence."
STATE_SCHEMA = 1


class ArtifactError(core.FinanceError):
    """A private finance artifact cannot be rendered or published safely."""


def _e(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _money(value: object, currency: str = "EUR") -> str:
    try:
        return f"{float(value):,.2f} {currency}"
    except (TypeError, ValueError):
        return "unavailable"


def _metric(
    value: object,
    unit: str,
    *,
    digits: int = 1,
) -> str:
    try:
        return f"{float(value):,.{digits}f} {unit}"
    except (TypeError, ValueError):
        return "unavailable"


def _bars(
    rows: list[dict[str, Any]],
    *,
    label_key: str,
    value_key: str,
    title: str,
    unit: str,
    maximum_rows: int = 15,
) -> str:
    clean = []
    for row in rows[-maximum_rows:]:
        try:
            value = float(row.get(value_key))
        except (TypeError, ValueError):
            continue
        raw_lbl = str(row.get(label_key) or "")
        disp_lbl = _month_year(raw_lbl) if re.match(r"^\d{4}-\d{2}$", raw_lbl) else raw_lbl
        clean.append((disp_lbl, value))
    if not clean:
        return '<p class="unavailable">Trend unavailable: no comparable recorded values.</p>'
    width, height = 720, 230
    left, right, top, bottom = 42, 12, 18, 42
    vals = [v for _, v in clean]
    peak = max(vals, default=0) or 1
    mean_v = statistics.mean(vals) if vals else 0
    stdev_v = statistics.pstdev(vals) if len(vals) > 2 else 0
    outlier_cut = mean_v + 1.5 * stdev_v if stdev_v > 0 else float("inf")
    plot_w = width - left - right
    plot_h = height - top - bottom
    gap = 5
    bar_w = max(4, (plot_w - gap * (len(clean) - 1)) / len(clean))
    chart_id = "chart-" + hashlib.sha256(title.encode("utf-8")).hexdigest()[:10]
    pieces = [
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-labelledby="{chart_id}">',
        f'<title id="{chart_id}">{_e(title)}</title>',
        '<line class="axis" x1="42" y1="188" x2="708" y2="188" />',
    ]
    for index, (label, value) in enumerate(clean):
        bar_h = max(1.0, float(value) / peak * plot_h)
        x = left + index * (bar_w + gap)
        y = top + plot_h - bar_h
        cls = "bar peak" if value > outlier_cut else "bar"
        pieces.append(
            f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="3">'
            f"<title>{_e(label)}: {_e(_metric(value, unit))}</title></rect>"
        )
        if len(clean) <= 12 or index in {0, len(clean) // 2, len(clean) - 1}:
            tick_txt = label[:8] if len(clean) > 8 else label
            pieces.append(
                f'<text class="tick" x="{x + bar_w / 2:.1f}" y="207" text-anchor="middle">{_e(tick_txt)}</text>'
            )
    pieces.append("</svg>")
    return "".join(pieces)


def _hour_profile(profiles: list[dict[str, Any]]) -> str:
    if not profiles:
        return '<p class="unavailable">Hourly profile unavailable: no provider aggregate was recorded.</p>'
    profile = profiles[-1]
    rows = []
    for index, value in enumerate(profile.get("hourly_average") or []):
        if isinstance(value, (int, float)):
            rows.append({"hour": f"{index:02d}", "value": value})
    chart = _bars(
        rows,
        label_key="hour",
        value_key="value",
        title="Average hourly electricity consumption",
        unit="kWh",
        maximum_rows=24,
    )
    return (
        chart
        + f'<p class="source">Provider aggregate {_e(profile.get("from"))} to {_e(profile.get("to"))}; '
        "it is not added to the recorded interval total.</p>"
    )


def _table(headers: list[str], rows: list[list[object]], *, caption: str) -> str:
    if not rows:
        return f'<p class="unavailable">{_e(caption)}: unavailable.</p>'
    head = "".join(f"<th scope=\"col\">{_e(item)}</th>" for item in headers)
    body = "".join(
        "<tr>"
        + "".join(f"<td>{_e(item)}</td>" for item in row)
        + "</tr>"
        for row in rows
    )
    return (
        '<div class="table-wrap"><table>'
        f"<caption>{_e(caption)}</caption><thead><tr>{head}</tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
    )


def _status_class(status: str) -> str:
    return {
        "READ ONLY": "read",
        "OWNER APPROVAL REQUIRED": "approval",
        "BLOCKED": "blocked",
    }.get(status, "blocked")


def _summary_cards(analysis: dict[str, Any]) -> str:
    latest = analysis.get("latest_bill") or {}
    payments = analysis.get("payments") or {}
    outstanding = (payments.get("by_currency") or [{}])[0].get("outstanding")
    usage = (analysis.get("consumption") or {}).get("total_kwh")
    debt = (analysis.get("summary") or {}).get("remaining_debt")
    cards = [
        (
            "Outstanding bills",
            _money(outstanding, (payments.get("by_currency") or [{}])[0].get("currency", "EUR")),
            "From recorded bills and payment state",
        ),
        (
            "Latest bill",
            _money(latest.get("amount"), latest.get("currency", "EUR")),
            f"Period ends {latest.get('period_end') or 'unavailable'}",
        ),
        (
            "Recorded consumption",
            _metric(usage, "kWh"),
            "Unavailable is not zero",
        ),
        (
            "Remaining debt",
            _money(debt, analysis.get("currency", "EUR")),
            "Owner-supplied obligations only",
        ),
    ]
    return "".join(
        '<article class="metric-card">'
        f'<p class="eyebrow">{_e(label)}</p><p class="metric">{_e(value)}</p>'
        f'<p class="source">{_e(source)}</p></article>'
        for label, value, source in cards
    )


def render_html(
    analysis: dict[str, Any],
    *,
    version: int,
    history: list[dict[str, Any]] | None = None,
) -> str:
    """Render a phone-first dashboard with no external resource or script."""
    if not isinstance(analysis, dict):
        raise ArtifactError("finance analysis must be an object")
    currency = str(analysis.get("currency") or "EUR")
    freshness = analysis.get("source_freshness") or {}
    latest = analysis.get("latest_bill") or {}
    consumption = analysis.get("consumption") or {}
    payments = analysis.get("payments") or {}
    terms = (analysis.get("service_terms") or {}).get("current") or []
    obligations = analysis.get("obligations") or {}
    budgets = analysis.get("budgets") or []
    anomalies = analysis.get("anomalies") or []
    savings = analysis.get("savings_candidates") or []
    unresolved = analysis.get("unresolved") or []
    queue = analysis.get("action_queue") or []
    risks = analysis.get("high_risk_actions") or []

    bill_rows = [
        [
            _human_date(row.get("period_end") or row.get("issue_date") or "unavailable"),
            _money(row.get("amount"), row.get("currency", currency)),
            _metric(row.get("usage_kwh"), "kWh"),
            row.get("payment_status") or row.get("status") or "unavailable",
        ]
        for row in (analysis.get("bill_history") or [])[-18:]
    ]
    # Cross-join bill_history by YYYY-MM so Monthly consumption always shows Cost when bills exist
    cost_by_ym: dict[str, float] = {}
    for b in analysis.get("bill_history") or []:
        ym = str(b.get("period_end") or b.get("period_start") or b.get("issue_date") or "")[:7]
        if len(ym) == 7 and b.get("amount") is not None:
            try:
                cost_by_ym[ym] = cost_by_ym.get(ym, 0.0) + float(b["amount"])
            except (TypeError, ValueError):
                pass
    raw_months = consumption.get("months") or []
    month_kwh_vals = [float(r["kwh"]) for r in raw_months if r.get("kwh") is not None]
    m_mean = statistics.mean(month_kwh_vals) if month_kwh_vals else 0.0
    m_std = statistics.pstdev(month_kwh_vals) if len(month_kwh_vals) > 2 else 0.0
    m_peak_cut = m_mean + 1.5 * m_std if m_std > 0 else float("inf")
    month_rows = []
    for row in raw_months:
        ym = str(row.get("month") or "")
        cost_val = row.get("cost") if row.get("cost") is not None else cost_by_ym.get(ym[:7])
        kwh_val = row.get("kwh")
        flag = "PEAK" if (kwh_val is not None and float(kwh_val) > m_peak_cut) else "Normal"
        month_rows.append([
            _month_year(ym),
            _metric(kwh_val, "kWh"),
            _money(cost_val, currency) if cost_val is not None else "unavailable",
            flag,
        ])
    day_rows = [
        [_human_date(row.get("date")), _metric(row.get("kwh"), "kWh")]
        for row in (consumption.get("days") or [])[-31:]
    ]
    service_rows = []
    for row in terms:
        powers = []
        if row.get("contracted_power_p1_kw") is not None:
            powers.append(f"P1 {_metric(row.get('contracted_power_p1_kw'), 'kW')}")
        if row.get("contracted_power_p2_kw") is not None:
            powers.append(f"P2 {_metric(row.get('contracted_power_p2_kw'), 'kW')}")
        if not powers and row.get("contracted_power_kw") is not None:
            powers.append(_metric(row.get("contracted_power_kw"), "kW"))
        service_rows.append(
            [
                row.get("provider_id"),
                row.get("tariff") or "unavailable",
                row.get("access_tariff") or "unavailable",
                row.get("commercial_product") or "unavailable",
                " / ".join(powers) or "unavailable",
                row.get("meter_serial") or "unavailable",
                row.get("effective_from"),
                row.get("billing_frequency") or "unavailable",
            ]
        )
    upcoming_rows = [
        [
            row.get("due_date"),
            row.get("name"),
            _money(row.get("amount"), currency),
            row.get("installment"),
        ]
        for row in (obligations.get("next_90_days") or [])
    ]
    upcoming_bill_rows = [
        [
            row.get("due_date"),
            row.get("status"),
            _money(row.get("amount"), row.get("currency", currency)),
            _money(row.get("outstanding"), row.get("currency", currency))
            if row.get("outstanding") is not None
            else "unavailable",
        ]
        for row in (
            (payments.get("overdue") or [])
            + (payments.get("upcoming") or [])
            + (payments.get("blocked") or [])
        )
    ]
    budget_rows = [
        [
            row.get("category"),
            _money(row.get("budget"), currency),
            _money(row.get("spent"), currency),
            "balance unavailable"
            if row.get("over_budget") is None
            else (
                "over by " + _money(abs(row.get("remaining", 0)), currency)
                if row.get("over_budget")
                else _money(row.get("remaining"), currency) + " left"
            ),
        ]
        for row in budgets
    ]
    anomaly_rows = [
        [row.get("kind"), row.get("note") or row.get("date") or row.get("bill_id")]
        for row in anomalies
    ]
    savings_rows = [
        [
            row.get("category") or row.get("name"),
            row.get("why"),
            _money(
                row.get("observed_total", row.get("monthly_equivalent")),
                currency,
            )
            if row.get("observed_total", row.get("monthly_equivalent")) is not None
            else "qualitative",
        ]
        for row in savings
    ]
    provider_message_rows = [
        [
            row.get("date"),
            row.get("kind"),
            row.get("reference") or "not provided",
            row.get("response") or row.get("summary"),
            row.get("source"),
        ]
        for row in (analysis.get("provider_messages") or {}).get("items") or []
    ]
    history = history or []
    history_rows = [
        [
            f"v{row.get('version')}",
            _human_ts(row.get("created_at")),
            row.get("analysis_id"),
            str(row.get("sha256") or "")[:12],
        ]
        for row in history[-10:]
    ]
    queue_html = "".join(
        '<li class="action ' + _status_class(str(row.get("status") or "BLOCKED")) + '">'
        f'<span class="label">{_e(row.get("status") or "BLOCKED")}</span>'
        f'<strong>{_e(row.get("label"))}</strong>'
        + (
            f'<span>{_e(row.get("reason") or row.get("note"))}</span>'
            if row.get("reason") or row.get("note")
            else ""
        )
        + "</li>"
        for row in queue
    )
    unresolved_html = "".join(
        f"<li><strong>{_e(row.get('label'))}</strong> "
        f"<span>{_e(row.get('evidence_needed'))}</span></li>"
        for row in unresolved
    ) or "<li>No deterministic evidence gap was recorded.</li>"
    risk_html = "".join(
        f'<li><strong>{_e(row.get("label"))}</strong> '
        f'<span>{_e(row.get("reason"))}</span></li>'
        for row in risks
    )
    protection = consumption.get("protection_off_periods") or []
    protection_rows = [
        [
            row.get("kind"),
            row.get("start"),
            row.get("end"),
            _metric(row.get("kwh"), "kWh"),
            f"{row.get('coverage')} ({row.get('coverage_percent')}%)",
        ]
        for row in protection
    ]
    absence_rows = [
        [
            row.get("label"),
            row.get("start"),
            row.get("end"),
            _metric(row.get("kwh"), "kWh"),
            f"{row.get('coverage')} ({row.get('coverage_percent')}%)",
        ]
        for row in consumption.get("absence_periods") or []
    ]
    generated = _human_ts(analysis.get("generated_at") or "unavailable")
    latest_doc_ts = _human_ts(freshness.get("latest_document_at") or freshness.get("latest_import_at") or "unavailable")
    readiness = (
        "PARTIAL"
        if unresolved or not consumption.get("intervals")
        else "READY"
    )
    # Identify weird / peak months & high-cost 2.0TD Punta hours
    peak_months = [r[0] for r in month_rows if len(r) > 3 and r[3] == "PEAK"]
    peak_hours_list = [str(h) for h in (consumption.get("peak_hours") or [])]
    punta_hours = {"10", "11", "12", "13", "18", "19", "20", "21"}
    llano_hours = {"08", "09", "14", "15", "16", "17", "22", "23"}
    peak_in_punta = [h for h in peak_hours_list if h[:2].zfill(2) in punta_hours]
    peak_in_llano = [h for h in peak_hours_list if h[:2].zfill(2) in llano_hours]
    tariff_rows = [
        ["Punta (P1 · Most expensive)", "Mon–Fri 10:00–14:00 & 18:00–22:00", ", ".join(peak_in_punta) or "none in top peaks", "Shift heavy appliances away from these windows"],
        ["Llano (P2 · Medium rate)", "Mon–Fri 08:00–10:00, 14:00–18:00, 22:00–00:00", ", ".join(peak_in_llano) or "none in top peaks", "Moderate rate; check contracted P2 power headroom"],
        ["Valle (P3 · Cheapest rate)", "Mon–Fri 00:00–08:00 + All Weekend & Holidays", "Ideal for washer, dishwasher, EV/water heater", "Lowest energy & power cost window"],
    ]
    css = """
    :root{
      --bg:#f7f6f2;--card:#eeede7;--soft:#f7f6f2;--text:#242824;--muted:#656b63;
      --border:#dadcd3;--accent:#506344;--accent-soft:#dce3d4;--peak:#9c3a2c;
      color-scheme:light dark;
    }
    *{box-sizing:border-box}
    body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 Arial,Helvetica,-apple-system,sans-serif}
    .theme-toggle{position:absolute;opacity:0;pointer-events:none}
    .theme-toggle:checked ~ main{
      --bg:#20251f;--card:#282e27;--soft:#20251f;--text:#f4f4e9;--muted:#b2b8ae;
      --border:#394037;--accent:#63725b;--accent-soft:#313b2d;--peak:#d97b6c;
    }
    .theme-toggle:checked ~ .page-bg{background:#20251f}
    @media(prefers-color-scheme:dark){
      :root{
        --bg:#20251f;--card:#282e27;--soft:#20251f;--text:#f4f4e9;--muted:#b2b8ae;
        --border:#394037;--accent:#63725b;--accent-soft:#313b2d;--peak:#d97b6c;
      }
      .theme-toggle:checked ~ main{
        --bg:#f7f6f2;--card:#eeede7;--soft:#f7f6f2;--text:#242824;--muted:#656b63;
        --border:#dadcd3;--accent:#506344;--accent-soft:#dce3d4;--peak:#9c3a2c;
      }
    }
    main{max-width:1120px;margin:auto;padding:24px;background:var(--bg);color:var(--text);min-height:100vh}
    header{padding:24px 28px;border-radius:16px;background:var(--card);border:1px solid var(--border)}
    .head-top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
    .theme-btn{cursor:pointer;display:inline-flex;align-items:center;gap:6px;padding:6px 14px;border-radius:999px;background:var(--accent-soft);color:var(--text);border:1px solid var(--border);font-size:.8rem;font-weight:600}
    h1,h2,h3{font-family:Georgia,serif;line-height:1.2;margin:0 0 10px;color:var(--text)}
    h1{font-size:clamp(1.7rem,4.5vw,2.4rem)}
    h2{font-size:clamp(1.25rem,3vw,1.6rem);margin-top:6px}
    h3{font-size:1.05rem;font-family:Arial,Helvetica,sans-serif;font-weight:700;margin-top:8px}
    section{padding:22px 26px;margin-top:18px;background:var(--card);border:1px solid var(--border);border-radius:16px}
    .meta,.source{color:var(--muted);font-size:.86rem}
    .mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
    .badge{display:inline-block;padding:3px 11px;border-radius:999px;background:var(--accent-soft);border:1px solid var(--border);font-weight:700;font-size:.76rem}
    .badge.peak{background:transparent;border-color:var(--peak);color:var(--peak)}
    .metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:18px}
    .metric-card{padding:16px;border-radius:12px;background:var(--soft);border:1px solid var(--border)}
    .eyebrow{text-transform:uppercase;letter-spacing:.06em;font-size:.72rem;color:var(--muted);margin:0}
    .metric{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:clamp(1.2rem,2.6vw,1.6rem);font-weight:700;margin:6px 0}
    .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
    .chart{display:block;width:100%;height:auto;min-height:150px;background:var(--soft);border:1px solid var(--border);border-radius:10px;padding:6px}
    .axis{stroke:var(--border);stroke-width:1}
    .bar{fill:var(--accent)}
    .bar.peak{fill:var(--peak)}
    .tick{fill:var(--muted);font-size:10px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
    .table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;margin-top:12px}
    table{width:100%;border-collapse:collapse;font-size:.89rem}
    caption{text-align:left;font-weight:700;padding:0 0 8px;color:var(--text)}
    th,td{padding:10px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}
    th{font-size:.74rem;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
    .actions,.evidence{list-style:none;padding:0;display:grid;gap:10px}
    .action{display:grid;gap:3px;padding:12px 14px;border-left:4px solid var(--border);border-radius:10px;background:var(--soft)}
    .action.read{border-color:var(--accent)}.action.approval{border-color:#9e6b24}.action.blocked{border-color:var(--peak)}
    .label{font-size:.72rem;font-weight:800;letter-spacing:.04em}
    .unavailable{font-style:italic;color:var(--muted)}
    footer{text-align:center;padding:24px 4px 40px;color:var(--muted);font-size:.84rem}
    @media(max-width:760px){main{padding:12px}.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.grid{grid-template-columns:1fr}section{padding:16px}header{padding:18px}}
    @media(max-width:430px){.metrics{grid-template-columns:1fr}th,td{padding:8px 6px}}
    @media print{body,main{background:#fff;color:#000}.metrics{grid-template-columns:repeat(4,1fr)}section{break-inside:avoid}}
    """
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; script-src 'none'; base-uri 'none'; form-action 'none'">
<title>{_e(NAME)}</title>
<style>{css}</style>
</head>
<body>
<input type="checkbox" id="lm-night" class="theme-toggle" aria-label="Toggle Pearl and Night theme">
<main>
<header>
<div class="head-top">
  <span class="badge">PRIVATE · OWNER ONLY · ZERO CLOUD LEAK</span>
  <label for="lm-night" class="theme-btn">Pearl / Night</label>
</div>
<h1 style="margin-top:12px">{_e(NAME)}</h1>
<p class="meta">Version v{version} · Generated <span class="mono">{_e(generated)}</span> · Readiness <span class="badge">{_e(readiness)}</span></p>
<div class="metrics">{_summary_cards(analysis)}</div>
</header>

<section aria-labelledby="latest">
<h2 id="latest">Latest bill and explanation</h2>
<p><strong>{_money(latest.get("amount"), latest.get("currency", currency))}</strong>
for <span class="mono">{_e(_human_date(latest.get("period_start") or "unavailable"))}</span> to <span class="mono">{_e(_human_date(latest.get("period_end") or "unavailable"))}</span>.</p>
<ul>{"".join(f"<li>{_e(item)}</li>" for item in analysis.get("why_latest_bill_is_high") or ["No bill explanation is available."])}</ul>
<p class="source">Bill source: {_e(latest.get("source") or "not recorded")} · latest document/import: <span class="mono">{_e(latest_doc_ts)}</span></p>
</section>

<section aria-labelledby="trends">
<h2 id="trends">Bill and consumption trends</h2>
<p class="meta">Terracotta bars highlight unusual peak months (&gt; mean + 1.5σ).{(" Peak months flagged: " + ", ".join(peak_months) + ".") if peak_months else ""}</p>
<div class="grid">
<div>
<h3>Latest bill history</h3>
{_bars(analysis.get("bill_history") or [], label_key="period_end", value_key="amount", title="Recorded electricity bill trend", unit=currency)}
</div>
<div>
<h3>Monthly kWh</h3>
{_bars(consumption.get("months") or [], label_key="month", value_key="kwh", title="Recorded monthly consumption trend", unit="kWh")}
</div>
</div>
{_table(["Bill period end","Amount","Usage","State"], bill_rows, caption="Bill history")}
{_table(["Month","Consumption","Cost","Pattern"], month_rows, caption="Monthly consumption")}
{_table(["Day","Consumption"], day_rows, caption="Daily consumption (latest 31 recorded days)")}
</section>

<section aria-labelledby="patterns">
<h2 id="patterns">Usage patterns, peak windows &amp; most expensive hours</h2>
<div class="grid">
<div><h3>Hourly average</h3>{_hour_profile(analysis.get("hourly_profiles") or [])}</div>
<div>
<h3>Peak hours &amp; tariff sensitivity</h3>
<p><strong>Highest recorded hours:</strong> <span class="mono">{_e(", ".join(consumption.get("peak_hours") or []) or "unavailable")}</span></p>
<p class="source">Missing intervals are unavailable, never zero. Hourly availability: {_e("yes" if consumption.get("hourly_available") else "no")}.</p>
</div>
</div>
{_table(["2.0TD Tariff Period","Schedule (Europe/Madrid)","Your Peak Hours Hit","Guidance"], tariff_rows, caption="When electricity is most expensive vs cheapest")}
{_table(["Event","Start","End","Recorded usage","Coverage"], protection_rows, caption="Consumption while protections were off or property was empty")}
{_table(["Absence","Start","End","Recorded usage","Coverage"], absence_rows, caption="Reported absence periods")}
</section>

<section aria-labelledby="contract">
<h2 id="contract">Tariff, contracted power and meter</h2>
{_table(["Provider","Tariff","Access tariff","Commercial product","Contracted power","Meter","Effective from","Billing"], service_rows, caption="Current service terms")}
</section>

<section aria-labelledby="money">
<h2 id="money">Payments, debt and budgets</h2>
{_table(["Due date","Status","Bill amount","Outstanding"], upcoming_bill_rows, caption="Upcoming, overdue or unresolved bill payments")}
{_table(["Due date","Commitment","Amount","Instalment"], upcoming_rows, caption="Upcoming instalments and payment-plan dates")}
<p><strong>Remaining debt:</strong> {_money((analysis.get("summary") or {}).get("remaining_debt"), currency)}
<br><strong>Overdue bill records:</strong> {len(payments.get("overdue") or [])}
<br><strong>Upcoming bill records:</strong> {len(payments.get("upcoming") or [])}</p>
{_table(["Category","Budget","Spent","Remaining"], budget_rows, caption="Budget usage")}
</section>

<section aria-labelledby="checks">
<h2 id="checks">Anomalies and savings opportunities</h2>
{_table(["Check","Detail"], anomaly_rows, caption="Unusual usage or charge candidates")}
{_table(["Candidate","Why review","Recorded value"], savings_rows, caption="Savings candidates, not guaranteed savings")}
</section>

<section aria-labelledby="messages">
<h2 id="messages">Provider messages and claim history</h2>
{_table(["Date","Kind","Reference","Response summary","Source"], provider_message_rows, caption="Provider responses and claim references")}
</section>

<section aria-labelledby="evidence">
<h2 id="evidence">Required evidence and unresolved questions</h2>
<ul class="evidence">{unresolved_html}</ul>
</section>

<section aria-labelledby="actions">
<h2 id="actions">Action queue</h2>
<ul class="actions">{queue_html or _BLOCKED_ACTION_HTML}</ul>
</section>

<section aria-labelledby="risk">
<h2 id="risk">High-risk boundary</h2>
<p>Every item below requires a separate exact owner approval immediately before that action. This app implements none of them, and a confirmation flag is not approval.</p>
<ul class="evidence">{risk_html}</ul>
</section>

<section aria-labelledby="versions">
<h2 id="versions">Private artifact history</h2>
{_table(["Version","Created","Analysis","Hash prefix"], history_rows, caption="Owner-only artifact versions")}
</section>

<footer>Deterministic local result. No cloud model received the ledger. No payment, complaint, inspection acceptance, contract change, credit application or bank change was performed.</footer>
</main>
</body>
</html>
"""


_BLOCKED_ACTION_HTML = '<li class="action blocked"><strong>BLOCKED</strong> No action is available.</li>'


def _dashboard_dir(root: str | Path | None) -> Path:
    return core.data_root(root) / "artifacts" / "dashboard"


def _state_path(root: str | Path | None) -> Path:
    return _dashboard_dir(root) / "state.json"


def _html_path(root: str | Path | None) -> Path:
    return _dashboard_dir(root) / f"{SLUG}.html"


def _load_state(root: str | Path | None) -> dict[str, Any]:
    path = _state_path(root)
    if not path.is_file():
        return {
            "schema": STATE_SCHEMA,
            "slug": SLUG,
            "version": 0,
            "content_fingerprint": "",
            "sha256": "",
            "html": f"{SLUG}.html",
            "history": [],
        }
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ArtifactError("finance dashboard state is unreadable") from None
    if (
        not isinstance(state, dict)
        or state.get("schema") != STATE_SCHEMA
        or state.get("slug") != SLUG
    ):
        raise ArtifactError("finance dashboard state identity is invalid")
    return state


def _fingerprint(analysis: dict[str, Any]) -> str:
    stable = dict(analysis)
    stable.pop("generated_at", None)
    encoded = json.dumps(
        stable,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def write_artifact(
    root: str | Path | None,
    analysis: dict[str, Any],
    *,
    analysis_id: str = "",
) -> dict[str, Any]:
    directory = _dashboard_dir(root)
    core._private_dir(directory)
    state = _load_state(root)
    fingerprint = _fingerprint(analysis)
    path = _html_path(root)
    if fingerprint == state.get("content_fingerprint") and path.is_file():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return {
            "ok": True,
            "slug": SLUG,
            "version": int(state.get("version") or 0),
            "path": "$DATA/finance/artifacts/dashboard/" + path.name,
            "sha256": digest,
            "analysis_id": state.get("analysis_id") or analysis_id,
            "readiness": "ready",
            "changed": False,
        }
    version = int(state.get("version") or 0) + 1
    created_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    history = list(state.get("history") or [])
    candidate_history = history + [
        {
            "version": version,
            "created_at": created_at,
            "analysis_id": analysis_id,
            "sha256": "",
        }
    ]
    rendered = render_html(
        analysis,
        version=version,
        history=candidate_history,
    )
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(rendered, encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    candidate_history[-1]["sha256"] = digest
    state = {
        "schema": STATE_SCHEMA,
        "slug": SLUG,
        "version": version,
        "content_fingerprint": fingerprint,
        "sha256": digest,
        "html": path.name,
        "analysis_id": analysis_id,
        "created_at": created_at,
        "history": candidate_history[-50:],
    }
    core._atomic_json(_state_path(root), state)
    return {
        "ok": True,
        "slug": SLUG,
        "version": version,
        "path": "$DATA/finance/artifacts/dashboard/" + path.name,
        "sha256": digest,
        "analysis_id": analysis_id,
        "readiness": "ready",
        "changed": True,
    }


def refresh(
    root: str | Path | None,
    *,
    as_of: datetime | None = None,
) -> dict[str, Any]:
    ledger = core.load_ledger(root)
    analysis = core.analyze(ledger, as_of=as_of)
    analysis_receipt = core.write_analysis(root, analysis)
    return write_artifact(
        root,
        analysis,
        analysis_id=str(analysis_receipt["artifact_id"]),
    )


def _parse_published_version(output: str) -> int | None:
    match = re.search(r"\bversion=(\d+)", output)
    return int(match.group(1)) if match else None


def publish(
    root: str | Path | None,
    *,
    runner: Callable[..., subprocess.CompletedProcess] | None = None,
) -> dict[str, Any]:
    """Publish only through KiroCrew's fixed localhost artifact CLI."""
    state = _load_state(root)
    path = _html_path(root)
    if not path.is_file() or not state.get("version"):
        raise ArtifactError("render the private finance dashboard before publishing")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != state.get("sha256"):
        raise ArtifactError("private finance dashboard changed after its version was recorded")
    run = runner or subprocess.run
    executable = shutil.which("kirocrew") or os.environ.get("KIROCREW_CLI", "")
    if not executable:
        for candidate in (
            os.path.expanduser("~/.local/bin/kirocrew"),
            "/Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend/bin/kirocrew",
        ):
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                executable = candidate
                break
    if not executable and runner is not None:
        executable = "kirocrew"
    if not executable:
        raise ArtifactError("the KiroCrew local artifact CLI is unavailable")

    def invoke(args: list[str]) -> subprocess.CompletedProcess:
        try:
            return run(
                [executable, "artifact", *args],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            raise ArtifactError("KiroCrew artifact publication failed") from None

    def validate_private_html(metadata: object, *, stage: str) -> dict[str, Any]:
        if not isinstance(metadata, dict) or metadata.get("slug") != SLUG:
            raise ArtifactError(f"KiroCrew artifact {stage} identity did not match the stable slug")
        if str(metadata.get("kind") or "") != "html":
            raise ArtifactError(f"KiroCrew artifact {stage} kind is not html")
        if (
            metadata.get("publication")
            or metadata.get("sharing")
            or metadata.get("is_public") is True
        ):
            raise ArtifactError(
                f"KiroCrew artifact {stage} is shared or published; refusing to write private finance data"
            )
        return metadata

    probe = invoke(["show", SLUG, "--meta"])
    previous_remote_version = 0
    if probe.returncode == 0:
        try:
            metadata = json.loads(probe.stdout)
        except ValueError:
            raise ArtifactError("KiroCrew artifact metadata was invalid") from None
        metadata = validate_private_html(metadata, stage="metadata")
        candidate_previous = metadata.get("version")
        if isinstance(candidate_previous, int) and candidate_previous > 0:
            previous_remote_version = candidate_previous
        else:
            raise ArtifactError("KiroCrew artifact metadata has no valid version")
        published = invoke(["update", SLUG, "--content-file", str(path)])
        action = "updated"
    else:
        published = invoke(
            [
                "save",
                "--name",
                NAME,
                "--slug",
                SLUG,
                "--kind",
                "html",
                "--content-file",
                str(path),
                "--description",
                DESCRIPTION,
                "--tags",
                "finance,personal-crew,private",
            ]
        )
        action = "created"
    if published.returncode != 0:
        raise ArtifactError("KiroCrew refused the private finance artifact")
    readback = invoke(["show", SLUG, "--meta"])
    if readback.returncode != 0:
        raise ArtifactError("KiroCrew artifact read-back failed")
    try:
        metadata = json.loads(readback.stdout)
    except ValueError:
        raise ArtifactError("KiroCrew artifact read-back was invalid") from None
    metadata = validate_private_html(metadata, stage="read-back")
    remote_version = metadata.get("version")
    if not isinstance(remote_version, int) or remote_version < 1:
        raise ArtifactError("KiroCrew artifact read-back has no valid version")
    if action == "updated" and remote_version <= previous_remote_version:
        raise ArtifactError("KiroCrew artifact read-back did not record the update")
    content_readback = invoke(["show", SLUG])
    if content_readback.returncode != 0:
        raise ArtifactError("KiroCrew artifact content read-back failed")
    local_text = path.read_text(encoding="utf-8").rstrip("\n")
    remote_text = str(content_readback.stdout or "").rstrip("\n")
    if remote_text != local_text:
        raise ArtifactError("KiroCrew artifact content read-back did not match the private HTML")
    return {
        "ok": True,
        "slug": SLUG,
        "version": int(state["version"]),
        "published_version": remote_version,
        "sha256": digest,
        "analysis_id": state.get("analysis_id") or "",
        "content_sha256_match": True,
        "action": action,
        "readiness": "owner-only-artifact-updated",
    }
