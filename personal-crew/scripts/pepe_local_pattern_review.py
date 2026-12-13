#!/usr/bin/env python3
"""100% Local Pepe Energy All-Time Pattern & Bill Review via Local Occamy (127.0.0.1:8199).

Reads private local consumption-all-time.json, api-extended.json, and latest
analysis-*.json. Sends structured facts ONLY to loopback oMLX (occamy-1.0-oq6e-mtp)
and writes a Luis Machado Pearl/Night HTML report into
data/finance/artifacts/dashboard/pepe-pattern-report.html (0600).
Prints ONLY value-free metadata to stdout.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import statistics
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

APP_ROOT = Path(os.environ.get("PERSONAL_CREW_APP_ROOT", Path(__file__).resolve().parents[1])).expanduser()
DATA_DIR = APP_ROOT / "data" / "finance"
ARTIFACTS_DIR = DATA_DIR / "artifacts"
DASHBOARD_DIR = ARTIFACTS_DIR / "dashboard"
OMLX_URL = "http://127.0.0.1:8199/v1/chat/completions"
MODEL_ID = "LFM2.5-24B-A2B-MLX-4bit"  # was occamy (dead); LFM2.5 always-thinks, needs >=4096 out
MADRID_TZ = ZoneInfo("Europe/Madrid")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_PUNTA_HOURS = {10, 11, 12, 13, 18, 19, 20, 21}
_LLANO_HOURS = {8, 9, 14, 15, 16, 17, 22, 23}


def _e(v: object) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def _human_ts(val: object) -> str:
    text = str(val or "").strip()
    if not text:
        return "unavailable"
    try:
        norm = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        loc = dt.astimezone(MADRID_TZ)
        return f"{loc.day:02d} {_MONTHS[loc.month - 1]} {loc.year}, {loc.strftime('%H:%M')} {loc.tzname() or 'CET'}"
    except ValueError:
        return text


def _human_date(val: object) -> str:
    text = str(val or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12:
            return f"{d:02d} {_MONTHS[mo - 1]} {y}"
    return text or "unavailable"


def _month_year(val: object) -> str:
    text = str(val or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})", text)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{_MONTHS[mo - 1]} {y}"
    return text or "unavailable"


def _latest_raw_dir() -> Path:
    raw_root = DATA_DIR / "raw" / "pepe"
    dirs = sorted([d for d in raw_root.iterdir() if d.is_dir()], reverse=True)
    if not dirs:
        raise FileNotFoundError("No raw Pepe scan directory found")
    for d in dirs:
        if (d / "consumption-all-time.json").is_file() and (d / "api-extended.json").is_file():
            return d
    return dirs[0]


def _latest_analysis() -> dict:
    files = sorted(ARTIFACTS_DIR.glob("analysis-*.json"), reverse=True)
    return json.loads(files[0].read_text(encoding="utf-8")) if files else {}


def _tariff_period(weekday_idx: int, hour: int) -> str:
    if weekday_idx >= 5:
        return "Valle (P3)"
    if hour in _PUNTA_HOURS:
        return "Punta (P1)"
    if hour in _LLANO_HOURS:
        return "Llano (P2)"
    return "Valle (P3)"


def _compute_stats(consumption: dict, ext: dict, analysis: dict) -> dict:
    daily_rows: list[dict] = []
    seen_dates: set[str] = set()
    for rng, entry in sorted((consumption.get("daily") or {}).items()):
        body = (entry or {}).get("body") or {}
        ym = str(body.get("from") or rng)[:7]
        for row in body.get("days") or []:
            if not isinstance(row, dict):
                continue
            raw_day = str(row.get("day") or row.get("date") or "").strip()
            if not raw_day:
                continue
            dt = f"{ym}-{int(raw_day):02d}" if raw_day.isdigit() else raw_day[:10]
            val = row.get("value") if row.get("value") is not None else row.get("total_consumption")
            if isinstance(val, dict):
                val = val.get("consumption")
            if dt and val is not None and dt not in seen_dates:
                try:
                    seen_dates.add(dt)
                    wd = datetime.fromisoformat(dt).weekday()
                    daily_rows.append({"date": dt, "kwh": float(val), "weekday": wd})
                except (TypeError, ValueError):
                    pass
    daily_rows.sort(key=lambda r: r["date"])
    vals = [r["kwh"] for r in daily_rows]
    d_mean = statistics.mean(vals) if vals else 0.0
    d_std = statistics.pstdev(vals) if len(vals) > 2 else 0.0
    d_spike_cut = d_mean + 1.5 * d_std if d_std > 0 else float("inf")

    # Cross-join bills by YYYY-MM
    bills = analysis.get("bill_history") or []
    cost_by_ym: dict[str, float] = {}
    bill_kwh_by_ym: dict[str, float] = {}
    for b in bills:
        ym = str(b.get("period_end") or b.get("period_start") or b.get("issue_date") or "")[:7]
        if len(ym) == 7:
            if b.get("amount") is not None:
                cost_by_ym[ym] = cost_by_ym.get(ym, 0.0) + float(b["amount"])
            if b.get("usage_kwh") is not None:
                bill_kwh_by_ym[ym] = bill_kwh_by_ym.get(ym, 0.0) + float(b["usage_kwh"])

    # Monthly rollup from daily + analysis.consumption.months
    by_month: dict[str, list[float]] = {}
    for r in daily_rows:
        by_month.setdefault(r["date"][:7], []).append(r["kwh"])
    for m in (analysis.get("consumption") or {}).get("months") or []:
        ym = str(m.get("month") or "")[:7]
        if ym and ym not in by_month and m.get("kwh") is not None:
            by_month[ym] = [float(m["kwh"])]

    monthly_rows = []
    for ym in sorted(by_month.keys()):
        vs = by_month[ym]
        total_kwh = sum(vs)
        cost_eur = cost_by_ym.get(ym)
        monthly_rows.append({
            "ym": ym,
            "label": _month_year(ym),
            "days": len(vs),
            "kwh": round(total_kwh, 2),
            "mean_day_kwh": round(statistics.mean(vs), 2),
            "max_day_kwh": round(max(vs), 2),
            "cost_eur": round(cost_eur, 2) if cost_eur is not None else None,
        })
    m_kwhs = [r["kwh"] for r in monthly_rows]
    m_mean = statistics.mean(m_kwhs) if m_kwhs else 0.0
    m_std = statistics.pstdev(m_kwhs) if len(m_kwhs) > 2 else 0.0
    m_spike_cut = m_mean + 1.5 * m_std if m_std > 0 else float("inf")
    for r in monthly_rows:
        r["is_peak"] = r["kwh"] > m_spike_cut

    # Average heatmap across all captured heatmap windows (24h x 7d)
    hm_sum = [[0.0] * 7 for _ in range(24)]
    hm_cnt = [[0] * 7 for _ in range(24)]
    for entry in (consumption.get("heatmap") or {}).values():
        body = (entry or {}).get("body") or {}
        mat = body.get("consumptions_average") or []
        if len(mat) == 24:
            for h in range(24):
                row = mat[h] or []
                if len(row) == 7:
                    for w in range(7):
                        try:
                            hm_sum[h][w] += float(row[w])
                            hm_cnt[h][w] += 1
                        except (TypeError, ValueError):
                            pass
    heatmap = [
        [round(hm_sum[h][w] / hm_cnt[h][w], 3) if hm_cnt[h][w] else 0.0 for w in range(7)]
        for h in range(24)
    ]

    # Tariff period shares & top peak slots
    period_totals = {"Punta (P1)": 0.0, "Llano (P2)": 0.0, "Valle (P3)": 0.0}
    slots = []
    for h in range(24):
        for w in range(7):
            v = heatmap[h][w]
            tp = _tariff_period(w, h)
            period_totals[tp] += v
            slots.append({"weekday": _WEEKDAYS[w], "hour": f"{h:02d}:00–{h+1:02d}:00", "kwh": v, "tariff": tp})
    tot_slot = sum(period_totals.values()) or 1.0
    tariff_share = {k: round(v / tot_slot * 100, 1) for k, v in period_totals.items()}
    top_slots = sorted(slots, key=lambda s: s["kwh"], reverse=True)[:8]
    top_punta_slots = sorted([s for s in slots if s["tariff"] == "Punta (P1)"], key=lambda s: s["kwh"], reverse=True)[:5]

    wkday_vals = [r["kwh"] for r in daily_rows if r["weekday"] < 5]
    wkend_vals = [r["kwh"] for r in daily_rows if r["weekday"] >= 5]
    peak_days = sorted([r for r in daily_rows if r["kwh"] > d_spike_cut], key=lambda r: r["kwh"], reverse=True)[:10]

    # Equipment & power reduction
    eq = (ext.get("/api/v1.2/contracts/electricity/850494/consumption/equipment", {}).get("body") or {}).get("equipment_consumptions") or []
    pr_body = ext.get("/api/v1.2/contracts/electricity/850494/power-reduction", {}).get("body") or {}
    study = pr_body.get("study") or {}

    billed_vals = [float(b["amount"]) for b in bills if b.get("amount") is not None]
    return {
        "generated_at": _human_ts(datetime.now(timezone.utc).isoformat()),
        "days_count": len(daily_rows),
        "date_min": _human_date(daily_rows[0]["date"]) if daily_rows else "-",
        "date_max": _human_date(daily_rows[-1]["date"]) if daily_rows else "-",
        "total_kwh": round(sum(vals), 1) if vals else 0.0,
        "mean_day_kwh": round(d_mean, 2),
        "median_day_kwh": round(statistics.median(vals), 2) if vals else 0.0,
        "max_day": {"date": _human_date(max(daily_rows, key=lambda r: r["kwh"])["date"]), "kwh": round(max(vals), 2)} if daily_rows else None,
        "weekday_mean_kwh": round(statistics.mean(wkday_vals), 2) if wkday_vals else None,
        "weekend_mean_kwh": round(statistics.mean(wkend_vals), 2) if wkend_vals else None,
        "bills_count": len(bills),
        "total_billed_eur": round(sum(billed_vals), 2) if billed_vals else None,
        "avg_bill_eur": round(statistics.mean(billed_vals), 2) if billed_vals else None,
        "monthly_rows": monthly_rows,
        "heatmap": heatmap,
        "tariff_share": tariff_share,
        "top_slots": top_slots,
        "top_punta_slots": top_punta_slots,
        "peak_days": [{"date": _human_date(r["date"]), "weekday": _WEEKDAYS[r["weekday"]], "kwh": round(r["kwh"], 2)} for r in peak_days],
        "anomalies": analysis.get("anomalies") or [],
        "equipment": eq,
        "power_study": {
            "current_power": pr_body.get("current_power"),
            "recommended_power": study.get("recommended_power"),
            "max_demand_p1": study.get("max_power_demand_p1"),
            "max_demand_p2": study.get("max_power_demand_p2"),
            "current_year_savings": study.get("current_year_savings"),
            "next_years_savings": study.get("next_years_savings"),
        },
        "monthly_ranges_ok": sum(1 for v in (consumption.get("monthly") or {}).values() if v.get("status") == 200),
        "daily_ranges_ok": sum(1 for v in (consumption.get("daily") or {}).values() if v.get("status") == 200),
        "heatmap_ranges_ok": sum(1 for v in (consumption.get("heatmap") or {}).values() if v.get("status") == 200),
    }


def _call_local_occamy(stats: dict) -> str:
    compact = {k: v for k, v in stats.items() if k != "heatmap"}
    prompt = (
        "You are a private, local-only household energy & finance analyst. "
        "Analyze the following all-time electricity consumption, monthly cost, 2.0TD Punta/Llano/Valle "
        "tariff exposure, weekday vs weekend pattern, equipment breakdown, and power-demand study JSON. "
        "Write a concise, clear executive briefing with sections (## headings and bullet points) covering:\n"
        "1. When electricity usage is highest during the day and week\n"
        "2. Exposure to the most expensive 2.0TD Punta hours and how to shift load\n"
        "3. Unusual / weird peak months or days and bill anomalies\n"
        "4. Contracted power vs P1/P2 max demand & savings opportunities\n\n"
        f"DATA:\n{json.dumps(compact, ensure_ascii=False)}"
    )
    req_body = json.dumps({
        "model": MODEL_ID,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 16384,
        "temperature": 0.4,
        "top_k": 50, "repetition_penalty": 1.05,
    }).encode("utf-8")
    req = urllib.request.Request(OMLX_URL, data=req_body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    msg = data["choices"][0]["message"]
    return msg.get("content") or msg.get("reasoning_content") or ""


def _svg_bar_chart(rows: list[dict], value_key: str, title: str, unit: str, peak_key: str = "is_peak") -> str:
    clean = [r for r in rows if r.get(value_key) is not None]
    if not clean:
        return '<p class="muted">No recorded values available.</p>'
    w, h, left, right, top, bottom = 720, 220, 44, 14, 18, 42
    peak = max(float(r[value_key]) for r in clean) or 1.0
    pw, ph = w - left - right, h - top - bottom
    gap = 6
    bw = max(6.0, (pw - gap * (len(clean) - 1)) / len(clean))
    out = [
        f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{_e(title)}">',
        f'<line class="axis" x1="{left}" y1="{top + ph}" x2="{w - right}" y2="{top + ph}" />',
    ]
    for i, r in enumerate(clean):
        val = float(r[value_key])
        bh = max(2.0, val / peak * ph)
        x = left + i * (bw + gap)
        y = top + ph - bh
        cls = "bar peak" if r.get(peak_key) else "bar"
        out.append(f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3"><title>{_e(r["label"])}: {val:,.2f} {_e(unit)}</title></rect>')
        if len(clean) <= 10 or i % 2 == 0 or i == len(clean) - 1:
            out.append(f'<text class="tick" x="{x + bw / 2:.1f}" y="{h - 14}" text-anchor="middle">{_e(r["label"])}</text>')
    out.append("</svg>")
    return "".join(out)


def _svg_heatmap(heatmap: list[list[float]]) -> str:
    flat = [v for row in heatmap for v in row]
    peak = max(flat) if flat else 1.0
    peak = peak or 1.0
    cw, ch, gap = 25, 22, 3
    left, top = 46, 26
    w = left + 24 * (cw + gap) + 12
    h = top + 7 * (ch + gap) + 34
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="24-hour by 7-day average electricity consumption heatmap">']
    for hr in range(24):
        if hr % 2 == 0:
            out.append(f'<text class="tick" x="{left + hr * (cw + gap) + cw / 2:.1f}" y="16" text-anchor="middle">{hr:02d}h</text>')
    for wd in range(7):
        y = top + wd * (ch + gap)
        out.append(f'<text class="tick" x="36" y="{y + 15:.1f}" text-anchor="end">{_WEEKDAYS[wd]}</text>')
        for hr in range(24):
            val = heatmap[hr][wd]
            ratio = min(1.0, val / peak)
            # Blend from Limestone/Sage (#dce3d4) to Focus Green (#506344), or Terracotta (#9c3a2c) for top Punta hotspots
            is_punta = wd < 5 and hr in _PUNTA_HOURS
            opacity = 0.14 + 0.86 * ratio
            fill = "#9c3a2c" if (is_punta and ratio >= 0.65) else "#506344"
            x = left + hr * (cw + gap)
            tp = _tariff_period(wd, hr)
            out.append(
                f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="4" fill="{fill}" fill-opacity="{opacity:.2f}">'
                f'<title>{_WEEKDAYS[wd]} {hr:02d}:00–{hr+1:02d}:00 · {val:.3f} kWh · {tp}</title></rect>'
            )
    # 2.0TD Weekday tariff band legend bar underneath
    by = top + 7 * (ch + gap) + 8
    for hr in range(24):
        x = left + hr * (cw + gap)
        col = "#9c3a2c" if hr in _PUNTA_HOURS else ("#8a7038" if hr in _LLANO_HOURS else "#63725b")
        out.append(f'<rect x="{x}" y="{by}" width="{cw}" height="6" rx="2" fill="{col}" opacity="0.85"><title>Weekday {hr:02d}:00: {_tariff_period(0, hr)}</title></rect>')
    out.append(f'<text class="tick" x="{left}" y="{by + 20}">Weekday 2.0TD bar: Terracotta = Punta (Most Expensive) · Ochre = Llano · Sage = Valle (Cheapest)</text>')
    out.append("</svg>")
    return "".join(out)


def _md_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    in_ul = False
    for raw in lines:
        s = raw.strip()
        if not s:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            continue
        if s.startswith("### "):
            if in_ul:
                out.append("</ul>"); in_ul = False
            out.append(f"<h4>{_e(s[4:])}</h4>")
        elif s.startswith("## ") or s.startswith("# "):
            if in_ul:
                out.append("</ul>"); in_ul = False
            txt = s.lstrip("#").strip()
            out.append(f"<h3>{_e(txt)}</h3>")
        elif s.startswith(("- ", "* ")):
            if not in_ul:
                out.append("<ul>"); in_ul = True
            item = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _e(s[2:]))
            out.append(f"<li>{item}</li>")
        else:
            if in_ul:
                out.append("</ul>"); in_ul = False
            para = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _e(s))
            out.append(f"<p>{para}</p>")
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


def _format_eur(value: object) -> str:
    return "{:,.2f} EUR".format(value) if value is not None else "unavailable"


def _render_html(stats: dict, narrative_md: str) -> str:
    month_trs = "".join(
        f'<tr><td class="mono">{_e(r["label"])}</td>'
        f'<td class="mono">{r["kwh"]:,.2f} kWh</td>'
        f'<td class="mono">{_format_eur(r["cost_eur"])}</td>'
        f'<td class="mono">{r["mean_day_kwh"]:,.2f} kWh/day</td>'
        f'<td class="mono">{r["max_day_kwh"]:,.2f} kWh</td>'
        f'<td><span class="pill {"peak" if r["is_peak"] else ""}">{"PEAK" if r["is_peak"] else "Normal"}</span></td></tr>'
        for r in stats["monthly_rows"]
    )
    slot_trs = "".join(
        f'<tr><td>{_e(s["weekday"])}</td><td class="mono">{_e(s["hour"])}</td>'
        f'<td class="mono">{s["kwh"]:.3f} kWh</td>'
        f'<td><span class="pill {"peak" if "Punta" in s["tariff"] else ""}">{_e(s["tariff"])}</span></td></tr>'
        for s in stats["top_slots"]
    )
    eq_trs = "".join(
        f'<tr><td>{_e(item.get("text") or item.get("type"))}</td>'
        f'<td class="mono">{float(item.get("yearly_consumption") or 0):,.1f} kWh/yr</td>'
        f'<td class="mono">{float(item.get("yearly_amount") or 0):,.2f} EUR/yr</td></tr>'
        for item in stats["equipment"]
    )
    peak_day_trs = "".join(
        f'<tr><td class="mono">{_e(d["date"])}</td><td>{_e(d["weekday"])}</td><td class="mono">{d["kwh"]:,.2f} kWh</td></tr>'
        for d in stats["peak_days"]
    ) or '<tr><td colspan="3" class="muted">No daily spikes &gt; mean + 1.5σ detected.</td></tr>'

    ps = stats["power_study"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'none'; base-uri 'none'; form-action 'none'">
<title>Pepe Energy All-Time Pattern &amp; Cost Report</title>
<style>
  :root{{--bg:#f7f6f2;--card:#eeede7;--soft:#f7f6f2;--text:#242824;--muted:#656b63;--border:#dadcd3;--accent:#506344;--sage:#dce3d4;--peak:#9c3a2c}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 Arial,Helvetica,-apple-system,sans-serif}}
  .theme-toggle{{position:absolute;opacity:0;pointer-events:none}}
  .theme-toggle:checked ~ main{{--bg:#20251f;--card:#282e27;--soft:#20251f;--text:#f4f4e9;--muted:#b2b8ae;--border:#394037;--accent:#63725b;--sage:#313b2d;--peak:#d97b6c}}
  @media(prefers-color-scheme:dark){{:root{{--bg:#20251f;--card:#282e27;--soft:#20251f;--text:#f4f4e9;--muted:#b2b8ae;--border:#394037;--accent:#63725b;--sage:#313b2d;--peak:#d97b6c}}.theme-toggle:checked ~ main{{--bg:#f7f6f2;--card:#eeede7;--soft:#f7f6f2;--text:#242824;--muted:#656b63;--border:#dadcd3;--accent:#506344;--sage:#dce3d4;--peak:#9c3a2c}}}}
  main{{max-width:1100px;margin:0 auto;padding:24px;background:var(--bg);color:var(--text);min-height:100vh}}
  .card{{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:22px 26px;margin-bottom:18px}}
  .head-row{{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}}
  .theme-btn{{cursor:pointer;padding:6px 14px;border-radius:999px;background:var(--sage);border:1px solid var(--border);font-size:12px;font-weight:700}}
  h1,h2{{font-family:Georgia,serif;margin:0 0 10px}}
  h3,h4{{margin:14px 0 6px}}
  .pill{{display:inline-block;padding:3px 11px;border-radius:99px;background:var(--sage);border:1px solid var(--border);font-size:12px;font-weight:700}}
  .pill.peak{{background:transparent;border-color:var(--peak);color:var(--peak)}}
  .muted{{color:var(--muted);font-size:13px}}
  .mono{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}}
  .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin-top:16px}}
  .kpi{{background:var(--soft);border:1px solid var(--border);border-radius:12px;padding:14px}}
  .kpi .k{{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}}
  .kpi .v{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:20px;font-weight:700;margin-top:4px}}
  .grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}}
  .chart{{display:block;width:100%;height:auto;background:var(--soft);border:1px solid var(--border);border-radius:10px;padding:8px}}
  .axis{{stroke:var(--border);stroke-width:1}}
  .bar{{fill:var(--accent)}}
  .bar.peak{{fill:var(--peak)}}
  .tick{{fill:var(--muted);font-size:10px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}}
  table{{width:100%;border-collapse:collapse;font-size:14px;margin-top:10px}}
  th,td{{padding:9px 8px;border-bottom:1px solid var(--border);text-align:left}}
  th{{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}}
</style>
</head>
<body>
<input type="checkbox" id="lm-night" class="theme-toggle" aria-label="Toggle Pearl and Night theme">
<main>
  <div class="card">
    <div class="head-row">
      <span class="pill">100% LOCAL · OCCAMY 1.0 · ZERO CLOUD LEAK</span>
      <label for="lm-night" class="theme-btn">Pearl / Night</label>
    </div>
    <h1 style="margin-top:12px">Pepe Energy All-Time Pattern &amp; Cost Report</h1>
    <p class="muted">Updated <span class="mono">{_e(stats["generated_at"])}</span> · Coverage <span class="mono">{_e(stats["date_min"])} → {_e(stats["date_max"])}</span> ({stats["days_count"]} days, {stats["bills_count"]} bills)</p>
    <div class="kpis">
      <div class="kpi"><div class="k">All-Time Usage</div><div class="v">{stats["total_kwh"]:,.1f} kWh</div></div>
      <div class="kpi"><div class="k">Total Billed</div><div class="v">{_format_eur(stats["total_billed_eur"])}</div></div>
      <div class="kpi"><div class="k">Avg Monthly Bill</div><div class="v">{_format_eur(stats["avg_bill_eur"])}</div></div>
      <div class="kpi"><div class="k">Daily Mean / Median</div><div class="v">{stats["mean_day_kwh"]:.2f} / {stats["median_day_kwh"]:.2f} kWh</div></div>
      <div class="kpi"><div class="k">Punta (Expensive) Share</div><div class="v">{stats["tariff_share"].get("Punta (P1)", 0):.1f}%</div></div>
      <div class="kpi"><div class="k">Max Demand (P1 / P2)</div><div class="v">{_e(ps.get("max_demand_p1") or "-")} / {_e(ps.get("max_demand_p2") or "-")} kW</div></div>
    </div>
  </div>

  <div class="card">
    <h2>When Electricity Is Used vs Most Expensive (24h × 7-Day Heatmap)</h2>
    <p class="muted"><strong>Most expensive (2.0TD Punta P1):</strong> Mon–Fri 10:00–14:00 &amp; 18:00–22:00 ({stats["tariff_share"].get("Punta (P1)", 0):.1f}% of your load) · <strong>Medium (Llano P2):</strong> {stats["tariff_share"].get("Llano (P2)", 0):.1f}% · <strong>Cheapest (Valle P3):</strong> 00:00–08:00 &amp; Weekends ({stats["tariff_share"].get("Valle (P3)", 0):.1f}%). Weekday avg: <span class="mono">{stats["weekday_mean_kwh"] or "-"} kWh/d</span> vs Weekend avg: <span class="mono">{stats["weekend_mean_kwh"] or "-"} kWh/d</span>.</p>
    {_svg_heatmap(stats["heatmap"])}
    <div class="grid2" style="margin-top:14px">
      <div>
        <h3>Highest Consumption Hour Slots</h3>
        <table><thead><tr><th>Day</th><th>Hour</th><th>Avg kWh</th><th>2.0TD Rate</th></tr></thead><tbody>{slot_trs}</tbody></table>
      </div>
      <div>
        <h3>Daily Outliers / Weird Spikes (&gt; mean + 1.5σ)</h3>
        <table><thead><tr><th>Date</th><th>Day</th><th>Usage</th></tr></thead><tbody>{peak_day_trs}</tbody></table>
      </div>
    </div>
  </div>

  <div class="card">
    <h2>Monthly Usage &amp; Billed Cost (Month-Year)</h2>
    <div class="grid2">
      <div><h3>Monthly Consumption (kWh)</h3>{_svg_bar_chart(stats["monthly_rows"], "kwh", "Monthly kWh", "kWh")}</div>
      <div><h3>Monthly Billed Cost (EUR)</h3>{_svg_bar_chart(stats["monthly_rows"], "cost_eur", "Monthly Bill Cost", "EUR")}</div>
    </div>
    <table><thead><tr><th>Month</th><th>Total Usage</th><th>Billed Cost</th><th>Daily Avg</th><th>Peak Day</th><th>Pattern</th></tr></thead><tbody>{month_trs}</tbody></table>
  </div>

  <div class="card">
    <h2>Appliances &amp; Contracted Power Study</h2>
    <p class="muted">Contracted power: <span class="mono">{_e(ps.get("current_power"))}</span> · Recommended: <span class="mono">{_e(ps.get("recommended_power"))}</span> · Est. yearly savings: <span class="mono">{_e(ps.get("current_year_savings"))}</span> EUR</p>
    <table><thead><tr><th>Appliance / Category</th><th>Est. Annual kWh</th><th>Est. Annual Cost</th></tr></thead><tbody>{eq_trs}</tbody></table>
  </div>

  <div class="card">
    <h2>Local Occamy Synthesis</h2>
    {_md_to_html(narrative_md)}
  </div>
</main>
</body>
</html>
"""


def main() -> int:
    raw_dir = _latest_raw_dir()
    consumption = json.loads((raw_dir / "consumption-all-time.json").read_text(encoding="utf-8"))
    ext = json.loads((raw_dir / "api-extended.json").read_text(encoding="utf-8"))
    analysis = _latest_analysis()
    stats = _compute_stats(consumption, ext, analysis)
    narrative = _call_local_occamy(stats)

    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(DASHBOARD_DIR, 0o700)
    html_text = _render_html(stats, narrative)
    out_html = DASHBOARD_DIR / "pepe-pattern-report.html"
    out_html.write_text(html_text, encoding="utf-8")
    os.chmod(out_html, 0o600)

    out_json = DASHBOARD_DIR / "pepe-pattern-report.json"
    safe_stats = {k: v for k, v in stats.items()}
    out_json.write_text(json.dumps({"stats": safe_stats, "model": MODEL_ID, "narrative": narrative}, indent=2, ensure_ascii=False), encoding="utf-8")
    os.chmod(out_json, 0o600)

    print(json.dumps({
        "ok": True,
        "model_used": MODEL_ID,
        "days_covered": stats["days_count"],
        "months_covered": len(stats["monthly_rows"]),
        "bills_matched": sum(1 for r in stats["monthly_rows"] if r["cost_eur"] is not None),
        "report_html": "dashboard/pepe-pattern-report.html",
        "report_sha256": hashlib.sha256(html_text.encode("utf-8")).hexdigest()[:16],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
