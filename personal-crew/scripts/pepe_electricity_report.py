#!/usr/bin/env python3
"""Build the clean max-2-page electricity report from real finance data.

Reads the latest finance analysis JSON + pattern stats, adapts them to the
Gemini-designed generator's payload shape, renders HTML via
generate_electricity_report.render_html, writes the dashboard artifact.
Deterministic except the optional narrative line (local LFM2.5, facts-only).
Never emits CUPS/IBAN/names. Amounts stay local.
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data" / "finance"
ARTIFACTS = DATA_DIR / "artifacts"
DASHBOARD = ARTIFACTS / "dashboard"
GEN_PATH = HERE / "generate_electricity_report.py"
OUT_HTML = DASHBOARD / "electricity-weekly-report.html"
LLM_URL = "http://127.0.0.1:8199/v1/chat/completions"
LLM_MODEL = "LFM2.5-24B-A2B-MLX-4bit"

# 2.0TD weekday bands (Spain): P3 00-07 + weekends, P2 08-09/14-17/22-23, P1 rest.
def band(weekday: int, hour: int) -> str:  # weekday Mon=0..Sun=6
    if weekday >= 5 or hour < 8 or hour >= 22:
        return "P3"
    if hour in (8, 9) or 14 <= hour <= 17:
        return "P2"
    return "P1"


def _load_generator():
    spec = importlib.util.spec_from_file_location("pepe_gen", GEN_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _latest_analysis() -> dict:
    files = sorted(ARTIFACTS.glob("analysis-*.json"), reverse=True)
    if not files:
        raise FileNotFoundError("no finance analysis JSON found")
    return json.loads(files[0].read_text(encoding="utf-8"))


def _pattern_stats() -> dict:
    p = DASHBOARD / "pepe-pattern-report.json"
    if p.is_file():
        try:
            return (json.loads(p.read_text(encoding="utf-8")) or {}).get("stats") or {}
        except (ValueError, OSError):
            return {}
    return {}


def _split_bill(latest: dict) -> dict:
    """Energy/Power/Taxes/Fees from line_items (labels vary; match loosely)."""
    energy = power = taxes = fees = 0.0
    for li in latest.get("line_items") or []:
        label = str(li.get("label") or "").lower()
        amt = float(li.get("amount") or 0)
        if "power" in label or "potencia" in label:
            power += amt
        elif "vat" in label or "tax" in label or "impuesto" in label:
            taxes += amt
        elif "fee" in label or "other" in label:
            fees += amt
        else:
            energy += amt
    return energy, power, taxes, fees


def build_payload(analysis: dict, stats: dict) -> dict:
    latest = analysis.get("latest_bill") or {}
    history = analysis.get("bill_history") or []
    energy, power, taxes, fees = _split_bill(latest)

    # Period kWh by band: prefer real intervals; fall back to heatmap shares.
    period_by_band = {"P1": 0.0, "P2": 0.0, "P3": 0.0}
    _iv = (analysis.get("consumption") or {}).get("intervals")
    intervals = _iv if isinstance(_iv, list) else []
    for iv in intervals:
        try:
            d = date.fromisoformat(str(iv.get("date") or iv.get("day") or "")[:10])
            h = int(iv.get("hour", 0))
            period_by_band[band(d.weekday(), h)] += float(iv.get("kwh") or 0)
        except (ValueError, TypeError):
            continue
    period_total = float(latest.get("usage_kwh") or 0) or sum(period_by_band.values())
    if sum(period_by_band.values()) <= 0 and period_total > 0:
        share = stats.get("tariff_share") or {}
        period_by_band = {
            "P1": period_total * float(share.get("Punta (P1)", 25.5)) / 100.0,
            "P2": period_total * float(share.get("Llano (P2)", 25.0)) / 100.0,
            "P3": period_total * float(share.get("Valle (P3)", 49.5)) / 100.0,
        }

    # Split energy EUR across bands by kWh share (line items have no band split).
    tot = sum(period_by_band.values()) or 1.0
    eb = {b: round(energy * period_by_band[b] / tot, 2) for b in ("P1", "P2", "P3")}

    amounts = sorted(float(b.get("amount") or 0) for b in history if b.get("amount"))
    prior_med = float(statistics.median(amounts)) if amounts else float(latest.get("amount") or 0)

    # Monthly series: pattern monthly_rows preferred, else consumption.months.
    monthly = []
    for r in stats.get("monthly_rows") or []:
        monthly.append({"month": str(r.get("label") or r.get("ym") or "")[:7],
                        "kwh": float(r.get("kwh") or 0)})
    if not monthly:
        for m in ((analysis.get("consumption") or {}).get("months") or []):
            monthly.append({"month": str(m.get("month") or "")[:7], "kwh": float(m.get("kwh") or 0)})
    monthly = [m for m in monthly if m["kwh"] > 0][-8:]

    # Last 7 days x 24h from heatmap (rows=hour, cols=weekday Mon..Sun averages).
    heat = stats.get("heatmap") or []
    days = []
    if len(heat) == 24:
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for wd in range(7):
            d = monday + timedelta(days=wd)
            days.append({
                "date": d.strftime("%a %d %b"),
                "short": f"{names[wd]} {d.day}",
                "is_weekend": wd >= 5,
                "hours": [round(float(heat[h][wd]), 3) if wd < len(heat[h]) else 0.0 for h in range(24)],
            })

    share = stats.get("tariff_share") or {}
    valle_hist = float(share.get("Valle (P3)", 49.5))
    # Historical overnight baseline: heatmap 02-06h mean (W).
    overnight_w = 170
    if len(heat) == 24:
        vals = [float(heat[h][wd]) for h in range(2, 6) for wd in range(7) if wd < len(heat[h])]
        if vals:
            overnight_w = round(statistics.mean(vals) * 1000)

    ps = stats.get("power_study") or {}
    contracted_kw = (float(ps["current_power"][0]) / 1000.0) if ps.get("current_power") else 4.6

    rates = {"P1": 0.19, "P2": 0.138, "P3": 0.09}
    if period_by_band["P1"] > 0 and eb["P1"] > 0:
        rates["P1"] = round(eb["P1"] / period_by_band["P1"], 4)
    if period_by_band["P2"] > 0 and eb["P2"] > 0:
        rates["P2"] = round(eb["P2"] / period_by_band["P2"], 4)
    if period_by_band["P3"] > 0 and eb["P3"] > 0:
        rates["P3"] = round(eb["P3"] / period_by_band["P3"], 4)

    p_start, p_end = str(latest.get("period_start") or ""), str(latest.get("period_end") or "")
    return {
        "is_sample": False,
        "week_label": date.today().strftime("%d %b %Y"),
        "meter_window": "last 7 days (pattern heatmap)",
        "bill_period": f"{p_start} to {p_end}",
        "generated_date": date.today().strftime("%d %b %Y"),
        "tariff": "2.0TD",
        "contracted_kw": contracted_kw,
        "rates_eur_kwh": rates,
        "bill": {"energy_by_band_eur": eb, "power_eur": round(power, 2),
                 "taxes_eur": round(taxes, 2), "fees_eur": round(fees, 2),
                 "prior_median_eur": prior_med},
        "period_kwh_by_band": {k: round(v, 1) for k, v in period_by_band.items()},
        "historical_valle_median_pct": valle_hist,
        "historical_overnight_w": overnight_w,
        "monthly_kwh": monthly,
        "days": days,
    }


def _narrative_line(payload: dict) -> str:
    """One facts-only sentence from local LFM2.5; empty on any failure."""
    try:
        facts = {
            "period_kwh_by_band": payload["period_kwh_by_band"],
            "bill_eur": round(sum(payload["bill"]["energy_by_band_eur"].values())
                              + payload["bill"]["power_eur"] + payload["bill"]["taxes_eur"]
                              + payload["bill"]["fees_eur"], 2),
            "prior_median_eur": payload["bill"]["prior_median_eur"],
            "monthly_kwh_last3": payload["monthly_kwh"][-3:],
        }
        body = {"model": LLM_MODEL, "temperature": 0.1, "top_k": 50, "repetition_penalty": 1.05,
                "max_tokens": 3000, "stream": False,
                "messages": [
                    {"role": "system", "content": "Write ONE factual sentence (max 35 words) summarising electricity use vs history from the JSON. No advice, no invented numbers."},
                    {"role": "user", "content": json.dumps(facts)}]}
        req = __import__("urllib.request").Request(
            LLM_URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with __import__("urllib.request").urlopen(req, timeout=120) as r:
            rep = json.loads(r.read())
        txt = ((rep.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return " ".join(txt.split())[:400]
    except Exception:
        return ""


def main() -> dict:
    analysis = _latest_analysis()
    stats = _pattern_stats()
    payload = build_payload(analysis, stats)
    gen = _load_generator()
    html_text = gen.render_html(payload)
    DASHBOARD.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html_text, encoding="utf-8")
    return {"ok": True, "report_html": str(OUT_HTML), "bytes": len(html_text),
            "period_kwh_by_band": payload["period_kwh_by_band"],
            "narrative": _narrative_line(payload)}


if __name__ == "__main__":
    print(json.dumps(main()))
