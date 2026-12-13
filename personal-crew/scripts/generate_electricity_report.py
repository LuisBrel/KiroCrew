import argparse
import html
import json
import statistics
from pathlib import Path
from typing import Any

# Spain 2.0TD weekday hourly bands (00..23):
# P3 Valle: 00-07 | P2 Llano: 08-09, 14-17, 22-23 | P1 Punta: 10-13, 18-21
# Weekends (Sat, Sun) & national holidays: all 24h are P3 Valle.
WEEKDAY_BANDS = [
    "P3", "P3", "P3", "P3", "P3", "P3", "P3", "P3",
    "P2", "P2",
    "P1", "P1", "P1", "P1",
    "P2", "P2", "P2", "P2",
    "P1", "P1", "P1", "P1",
    "P2", "P2",
]

BAND_LABELS = {"P1": "P1 Punta", "P2": "P2 Llano", "P3": "P3 Valle"}

# Privacy guard: never allow PII keys into rendered output
FORBIDDEN_KEYS = {"cups", "iban", "name", "customer_name", "account_number", "dni", "nie", "address"}


def sample_payload(normal_mode: bool = False) -> dict[str, Any]:
    """Return clearly labelled SAMPLE data for a Spanish 2.0TD Pepe Energy household."""
    if normal_mode:
        days = [
            {"date": "Mon 7 Dec",  "short": "Mon 7",  "is_weekend": False, "hours": [0.18,0.17,0.17,0.16,0.16,0.17,0.19,0.34, 0.46,0.34, 0.28,0.26,0.30,0.36, 0.34,0.28,0.26,0.30, 0.56,0.74,0.68,0.52, 0.42,0.28]},
            {"date": "Tue 8 Dec",  "short": "Tue 8",  "is_weekend": False, "hours": [0.18,0.17,0.17,0.17,0.16,0.17,0.19,0.32, 0.44,0.32, 0.26,0.24,0.28,0.34, 0.32,0.26,0.24,0.28, 0.58,0.82,0.72,0.50, 0.40,0.26]},
            {"date": "Wed 9 Dec",  "short": "Wed 9",  "is_weekend": False, "hours": [0.18,0.17,0.17,0.16,0.16,0.17,0.19,0.34, 0.44,0.34, 0.28,0.26,0.32,0.40, 0.34,0.28,0.26,0.30, 0.54,0.76,0.66,0.48, 0.38,0.26]},
            {"date": "Thu 10 Dec", "short": "Thu 10", "is_weekend": False, "hours": [0.17,0.17,0.16,0.16,0.16,0.17,0.19,0.32, 0.42,0.32, 0.26,0.26,0.30,0.36, 0.32,0.26,0.24,0.30, 0.56,0.78,0.68,0.50, 0.40,0.26]},
            {"date": "Fri 11 Dec", "short": "Fri 11", "is_weekend": False, "hours": [0.18,0.17,0.17,0.16,0.16,0.17,0.20,0.34, 0.46,0.34, 0.28,0.26,0.32,0.38, 0.34,0.28,0.26,0.32, 0.54,0.72,0.64,0.50, 0.42,0.28]},
            {"date": "Sat 12 Dec", "short": "Sat 12", "is_weekend": True,  "hours": [0.20,0.18,0.17,0.17,0.16,0.17,0.18,0.24, 0.34,0.48, 0.66,0.96,1.28,0.98, 0.72,0.48,0.38,0.42, 0.56,0.64,0.58,0.46, 0.38,0.26]},
            {"date": "Sun 13 Dec", "short": "Sun 13", "is_weekend": True,  "hours": [0.20,0.18,0.17,0.16,0.16,0.17,0.18,0.22, 0.32,0.44, 0.62,0.88,1.18,0.92, 0.68,0.44,0.36,0.40, 0.52,0.60,0.54,0.44, 0.36,0.24]},
        ]
        return {
            "is_sample": True,
            "week_label": "7 Dec 2026",
            "meter_window": "7–13 Dec 2026",
            "bill_period": "14 Nov–13 Dec 2026 (30d)",
            "generated_date": "13 Dec 2026",
            "tariff": "2.0TD",
            "contracted_kw": 4.6,
            "rates_eur_kwh": {"P1": 0.190, "P2": 0.138, "P3": 0.090},
            "bill": {
                "energy_by_band_eur": {"P1": 6.84, "P2": 7.73, "P3": 13.50},
                "power_eur": 17.90,
                "taxes_eur": 10.22,
                "fees_eur": 1.50,
                "prior_median_eur": 56.80,
            },
            "period_kwh_by_band": {"P1": 36.0, "P2": 56.0, "P3": 150.0},
            "historical_valle_median_pct": 62.5,
            "historical_overnight_w": 170,
            "monthly_kwh": [
                {"month": "May", "kwh": 218}, {"month": "Jun", "kwh": 234},
                {"month": "Jul", "kwh": 256}, {"month": "Aug", "kwh": 248},
                {"month": "Sep", "kwh": 226}, {"month": "Oct", "kwh": 232},
                {"month": "Nov", "kwh": 240}, {"month": "Dec", "kwh": 242},
            ],
            "days": days,
        }

    days = [
        {"date": "Mon 7 Dec",  "short": "Mon 7",  "is_weekend": False, "hours": [0.25,0.24,0.23,0.23,0.22,0.23,0.25,0.38, 0.56,0.42, 0.34,0.30,0.38,0.46, 0.38,0.32,0.30,0.36, 0.78,1.22,1.94,0.92, 0.44,0.28]},
        {"date": "Tue 8 Dec",  "short": "Tue 8",  "is_weekend": False, "hours": [0.25,0.24,0.23,0.24,0.23,0.23,0.25,0.36, 0.52,0.38, 0.32,0.28,0.34,0.44, 0.36,0.30,0.28,0.34, 0.88,2.48,1.18,0.74, 0.40,0.28]},
        {"date": "Wed 9 Dec",  "short": "Wed 9",  "is_weekend": False, "hours": [0.25,0.24,0.24,0.23,0.23,0.24,0.25,0.38, 0.54,0.40, 0.34,0.32,0.56,1.76, 0.46,0.32,0.30,0.36, 0.72,1.08,0.94,0.68, 0.38,0.26]},
        {"date": "Thu 10 Dec", "short": "Thu 10", "is_weekend": False, "hours": [0.24,0.24,0.23,0.23,0.22,0.23,0.25,0.36, 0.50,0.38, 0.32,0.30,0.36,0.44, 0.38,0.32,0.28,0.38, 0.84,2.16,1.12,0.72, 0.40,0.28]},
        {"date": "Fri 11 Dec", "short": "Fri 11", "is_weekend": False, "hours": [0.25,0.24,0.24,0.23,0.23,0.24,0.26,0.40, 0.56,0.42, 0.34,0.32,0.40,0.50, 0.40,0.34,0.30,0.38, 0.76,1.18,0.98,0.74, 0.46,0.32]},
        {"date": "Sat 12 Dec", "short": "Sat 12", "is_weekend": True,  "hours": [0.26,0.24,0.24,0.24,0.23,0.23,0.24,0.28, 0.38,0.54, 0.76,1.12,1.88,1.24, 0.88,0.58,0.44,0.48, 0.68,0.76,0.68,0.56, 0.44,0.30]},
        {"date": "Sun 13 Dec", "short": "Sun 13", "is_weekend": True,  "hours": [0.26,0.24,0.24,0.23,0.23,0.23,0.24,0.26, 0.36,0.48, 0.68,0.98,1.38,1.08, 0.78,0.52,0.42,0.46, 0.62,0.72,0.64,0.52, 0.40,0.28]},
    ]
    return {
        "is_sample": True,
        "week_label": "7 Dec 2026",
        "meter_window": "7–13 Dec 2026",
        "bill_period": "14 Nov–13 Dec 2026 (30d)",
        "generated_date": "13 Dec 2026",
        "tariff": "2.0TD",
        "contracted_kw": 4.6,
        "rates_eur_kwh": {"P1": 0.190, "P2": 0.138, "P3": 0.090},
        "bill": {
            "energy_by_band_eur": {"P1": 12.73, "P2": 10.56, "P3": 13.55},
            "power_eur": 17.90,
            "taxes_eur": 12.16,
            "fees_eur": 1.50,
            "prior_median_eur": 61.20,
        },
        "period_kwh_by_band": {"P1": 67.0, "P2": 76.5, "P3": 150.5},
        "historical_valle_median_pct": 62.5,
        "historical_overnight_w": 170,
        "monthly_kwh": [
            {"month": "May", "kwh": 218}, {"month": "Jun", "kwh": 234},
            {"month": "Jul", "kwh": 256}, {"month": "Aug", "kwh": 248},
            {"month": "Sep", "kwh": 226}, {"month": "Oct", "kwh": 232},
            {"month": "Nov", "kwh": 262}, {"month": "Dec", "kwh": 294},
        ],
        "days": days,
    }


def sanitize_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Strip any forbidden personal identifier fields defensively."""
    return {k: v for k, v in data.items() if k.lower() not in FORBIDDEN_KEYS}


def analyze(data: dict[str, Any]) -> dict[str, Any]:
    """Compute KPIs, real data-only anomalies, heatmap reading, and concrete shifts."""
    rates = data["rates_eur_kwh"]
    bill = data["bill"]
    eb = bill["energy_by_band_eur"]
    energy_eur = round(eb["P1"] + eb["P2"] + eb["P3"], 2)
    power_eur = float(bill["power_eur"])
    taxes_eur = float(bill["taxes_eur"])
    fees_eur = float(bill["fees_eur"])
    bill_total = round(energy_eur + power_eur + taxes_eur + fees_eur, 2)
    prior_bill_med = float(bill["prior_median_eur"])
    bill_delta_pct = (bill_total - prior_bill_med) / prior_bill_med * 100.0

    pk = data["period_kwh_by_band"]
    period_kwh = float(pk["P1"] + pk["P2"] + pk["P3"])
    eff_rate = bill_total / period_kwh if period_kwh else 0.0
    p1_share = pk["P1"] / period_kwh * 100.0
    p3_share = pk["P3"] / period_kwh * 100.0
    hist_valle = float(data["historical_valle_median_pct"])
    valle_delta_pts = p3_share - hist_valle

    months = data["monthly_kwh"][-8:]
    prior_months = [m["kwh"] for m in months[:-1]]
    prior_kwh_med = float(statistics.median(prior_months))
    kwh_delta_pct = (period_kwh - prior_kwh_med) / prior_kwh_med * 100.0

    days = data["days"]
    weekly_total = sum(sum(d["hours"]) for d in days)
    overnight_vals = [d["hours"][h] for d in days for h in range(2, 6)]
    overnight_w = round(sum(overnight_vals) / len(overnight_vals) * 1000)
    hist_overnight_w = int(data["historical_overnight_w"])
    overnight_delta_pct = (overnight_w - hist_overnight_w) / hist_overnight_w * 100.0

    hourly_sums = [sum(d["hours"][h] for d in days) for h in range(24)]
    peak_h = max(range(24), key=lambda h: hourly_sums[h])
    quiet_h = min(range(24), key=lambda h: hourly_sums[h])

    all_hours = []
    wk_p1_eve_kwh = wk_p1_eve_eur = wk_total_eur = wk_eve_all_kwh = wk_wknd_mid_kwh = 0.0
    p1_eve_peaks, p1_mid_peaks = [], []

    for d in days:
        for h, kwh in enumerate(d["hours"]):
            band = "P3" if d["is_weekend"] else WEEKDAY_BANDS[h]
            cost = kwh * rates[band]
            wk_total_eur += cost
            all_hours.append((kwh, d["date"], d["short"], h, band, cost))
            if 18 <= h < 22:
                wk_eve_all_kwh += kwh
                if not d["is_weekend"]:
                    wk_p1_eve_kwh += kwh
                    wk_p1_eve_eur += cost
                    if kwh >= 1.50:
                        p1_eve_peaks.append((kwh, d["short"], h))
            if not d["is_weekend"] and 10 <= h < 14 and kwh >= 1.40:
                p1_mid_peaks.append((kwh, d["short"], h))
            if d["is_weekend"] and 11 <= h < 15:
                wk_wknd_mid_kwh += kwh

    top5 = sorted(all_hours, key=lambda x: x[0], reverse=True)[:5]
    max_single_kwh, max_single_date, _, max_single_h, max_single_band, _ = top5[0]
    median_hour_kwh = statistics.median(x[0] for x in all_hours)

    # Anomaly detection (strict thresholds, max 3 bullets, zero invented causes)
    anomalies: list[str] = []
    if kwh_delta_pct > 20.0:
        anomalies.append(
            f'<strong>Period kWh exceeded +20% threshold:</strong> '
            f'<span class="mono">{period_kwh:.1f} kWh</span> vs '
            f'<span class="mono">{prior_kwh_med:.0f} kWh</span> prior 7-month median '
            f'(<span class="mono">{kwh_delta_pct:+.1f}%</span>).'
        )
    if abs(valle_delta_pts) > 10.0:
        direction = "dropped" if valle_delta_pts < 0 else "shifted"
        anomalies.append(
            f'<strong>Valle (P3) share {direction} &gt;10 pts:</strong> '
            f'<span class="mono">{p3_share:.1f}%</span> vs '
            f'<span class="mono">{hist_valle:.1f}%</span> historical median '
            f'(<span class="mono">{valle_delta_pts:+.1f} pts</span>); Punta (P1) is '
            f'<span class="mono">{p1_share:.1f}%</span>.'
        )
    if overnight_delta_pct >= 20.0 or max_single_kwh >= max(1.80, median_hour_kwh * 4.5):
        parts = []
        if overnight_delta_pct >= 20.0:
            parts.append(
                f'<span class="mono">02:00–06:00</span> floor averaged '
                f'<span class="mono">{overnight_w} W</span> vs '
                f'<span class="mono">{hist_overnight_w} W</span> baseline '
                f'(<span class="mono">{overnight_delta_pct:+.0f}%</span>)'
            )
        if max_single_kwh >= max(1.80, median_hour_kwh * 4.5):
            parts.append(
                f'single-hour peak hit <span class="mono">{max_single_kwh:.2f} kWh</span> '
                f'on {html.escape(max_single_date)} <span class="mono">{max_single_h:02d}:00</span> ({max_single_band})'
            )
        anomalies.append(f'<strong>Base load / peak spike:</strong> {"; ".join(parts)}.')

    # Data-grounded usage shift cards (max 4, kind, strictly from observed numbers)
    shifts: list[dict[str, str]] = []
    if p1_eve_peaks:
        p1_eve_peaks.sort(reverse=True)
        examples = ", ".join(
            f'{html.escape(day)} <span class="mono">{hr:02d}:00</span> (<span class="mono">{val:.2f} kWh</span>)'
            for val, day, hr in p1_eve_peaks[:3]
        )
        spike_kwh_mo = sum(v for v, _, _ in p1_eve_peaks) * 4.3
        low_save = max(1.0, round(spike_kwh_mo * 0.5 * (rates["P1"] - rates["P2"]), 1))
        high_save = max(low_save + 0.5, round(spike_kwh_mo * 0.8 * (rates["P1"] - rates["P3"]), 1))
        shifts.append({
            "title": "Delay evening peak cycles out of P1 Punta",
            "body": (
                f'{examples} ran at P1 rates. Running flexible loads after '
                f'<span class="mono">22:00</span> (P2) or <span class="mono">00:00–08:00</span> / weekends (P3) lowers unit cost.'
            ),
            "when": "After 22:00 or weekends",
            "save": f"Est. €{low_save:.2f}–€{high_save:.2f} / mo",
        })

    if p1_mid_peaks:
        val, day, hr = sorted(p1_mid_peaks, reverse=True)[0]
        low_s = max(0.5, round(val * 4.3 * (rates["P1"] - rates["P2"]), 1))
        high_s = max(low_s + 0.4, round(val * 4.3 * (rates["P1"] - rates["P3"]), 1))
        shifts.append({
            "title": "Nudge weekday midday spike past 14:00",
            "body": (
                f'{html.escape(day)} <span class="mono">{hr:02d}:00–{hr+1:02d}:00</span> used '
                f'<span class="mono">{val:.2f} kWh</span> inside the <span class="mono">10:00–14:00</span> Punta window. '
                f'Starting one hour later lands in Llano (P2, <span class="mono">14:00–18:00</span>) or hold for Sat/Sun (P3).'
            ),
            "when": "14:00–18:00 or Sat/Sun",
            "save": f"Est. €{low_s:.2f}–€{high_s:.2f} / mo",
        })

    if overnight_w > hist_overnight_w + 25:
        extra_w = overnight_w - hist_overnight_w
        extra_kwh_mo = (extra_w / 1000.0) * 24 * 30
        blended = (rates["P1"] + rates["P2"] + rates["P3"]) / 3.0
        low_s = round(extra_kwh_mo * 0.50 * blended, 1)
        high_s = round(extra_kwh_mo * 0.75 * blended, 1)
        shifts.append({
            "title": "Check overnight standby base load",
            "body": (
                f'Your <span class="mono">02:00–06:00</span> floor averaged <span class="mono">{overnight_w} W</span> '
                f'(<span class="mono">{overnight_w/1000:.2f} kWh/h</span>), up <span class="mono">~{extra_w} W</span> vs the '
                f'<span class="mono">{hist_overnight_w} W</span> baseline. A quick check of always-on plugs confirms if that draw is needed.'
            ),
            "when": "02:00–06:00 check once",
            "save": f"Est. €{low_s:.2f}–€{high_s:.2f} / mo",
        })

    power_share_pct = power_eur / bill_total * 100.0 if bill_total else 0.0
    if power_share_pct >= 20.0 and float(data["contracted_kw"]) >= 3.45:
        ckw = float(data["contracted_kw"])
        est_05kw = (power_eur / ckw) * 0.5
        shifts.append({
            "title": "Review contracted power (potencia)",
            "body": (
                f'Power is <span class="mono">{power_share_pct:.1f}%</span> of your bill '
                f'(<span class="mono">€{power_eur:.2f}/mo</span> at <span class="mono">{ckw:.1f} kW</span>), while this week’s top hourly draw was '
                f'<span class="mono">{max_single_kwh:.2f} kWh</span>. A <span class="mono">0.5 kW</span> lower potencia may fit — verify 12-month 15-min max demand first.'
            ),
            "when": "Before next billing cycle",
            "save": f"Est. €{est_05kw*0.9:.2f}–€{est_05kw*1.15:.2f} / mo",
        })

    if not shifts:
        shifts.append({
            "title": "Keep current Valle (P3) scheduling",
            "body": (
                f'Cheap Valle (P3) already covers <span class="mono">{p3_share:.1f}%</span> of period usage '
                f'and overnight draw sits near baseline (<span class="mono">{overnight_w} W</span>). No urgent shifts needed this week.'
            ),
            "when": "Maintain current routine",
            "save": "On track",
        })

    return {
        "energy_eur": energy_eur, "power_eur": power_eur, "taxes_eur": taxes_eur, "fees_eur": fees_eur,
        "energy_p1": eb["P1"], "energy_p2": eb["P2"], "energy_p3": eb["P3"],
        "bill_total": bill_total, "prior_bill_med": prior_bill_med, "bill_delta_pct": bill_delta_pct,
        "period_kwh": period_kwh, "prior_kwh_med": prior_kwh_med, "kwh_delta_pct": kwh_delta_pct,
        "eff_rate": eff_rate, "p3_share": p3_share, "p3_kwh": pk["P3"],
        "hist_valle": hist_valle, "valle_delta_pts": valle_delta_pts,
        "months": months, "weekly_total": weekly_total,
        "overnight_w": overnight_w, "peak_h": peak_h, "quiet_h": quiet_h,
        "peak_day_avg": hourly_sums[peak_h] / 7.0,
        "peak_wk_kwh": hourly_sums[peak_h],
        "peak_share_pct": hourly_sums[peak_h] / weekly_total * 100.0 if weekly_total else 0.0,
        "quiet_avg": hourly_sums[quiet_h] / 7.0,
        "wk_eve_all_pct": wk_eve_all_kwh / weekly_total * 100.0 if weekly_total else 0.0,
        "wk_wknd_pct": wk_wknd_mid_kwh / weekly_total * 100.0 if weekly_total else 0.0,
        "wk_p1_eve_kwh": wk_p1_eve_kwh,
        "wk_p1_eve_kwh_pct": wk_p1_eve_kwh / weekly_total * 100.0 if weekly_total else 0.0,
        "wk_p1_eve_eur_pct": wk_p1_eve_eur / wk_total_eur * 100.0 if wk_total_eur else 0.0,
        "top5": top5, "anomalies": anomalies[:3], "shifts": shifts[:4],
    }


def svg_monthly_bars(months: list[dict[str, Any]], prior_med: float) -> str:
    w, h = 680, 166
    pad_l, pad_r, pad_t, pad_b = 44, 16, 22, 28
    plot_w, plot_h = w - pad_l - pad_r, h - pad_t - pad_b
    max_val = max(300.0, max(m["kwh"] for m in months) * 1.12)
    step = 100 if max_val <= 400 else 200
    y_ticks = list(range(0, int(max_val) + 1, step))

    def y_pos(v: float) -> float:
        return pad_t + plot_h * (1.0 - v / max_val)

    out = [
        f'<svg class="chart-svg chart-monthly" viewBox="0 0 {w} {h}" role="img" aria-labelledby="mc-t mc-d" xmlns="http://www.w3.org/2000/svg">',
        '  <title id="mc-t">Monthly electricity usage, last 8 months</title>',
        f'  <desc id="mc-d">Bar chart of the last {len(months)} months in kWh with prior median {prior_med:.0f} kWh and latest month {months[-1]["month"]} at {months[-1]["kwh"]} kWh.</desc>',
    ]
    for tick in y_ticks:
        y = y_pos(tick)
        cls = "svg-axis-base" if tick == 0 else "svg-grid"
        out.append(f'  <line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" class="{cls}"/>')
        out.append(f'  <text x="{pad_l - 8}" y="{y + 3.5:.1f}" text-anchor="end" class="svg-tick">{tick}</text>')
    out.append(f'  <text x="{pad_l - 8}" y="{pad_t - 9}" text-anchor="end" class="svg-unit">kWh</text>')

    slot = plot_w / len(months)
    bar_w = min(44.0, slot * 0.56)
    for i, m in enumerate(months):
        cx = pad_l + slot * (i + 0.5)
        x = cx - bar_w / 2
        y = y_pos(m["kwh"])
        bh = y_pos(0) - y
        latest = i == len(months) - 1
        out.append(f'  <rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="3" class="{"svg-bar-latest" if latest else "svg-bar-hist"}"/>')
        out.append(f'  <text x="{cx:.1f}" y="{y - 5:.1f}" text-anchor="middle" class="svg-bar-val{" svg-bar-val-latest" if latest else ""}">{m["kwh"]:.0f}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{h - 9}" text-anchor="middle" class="svg-month{" svg-month-latest" if latest else ""}">{html.escape(m["month"])}</text>')

    my = y_pos(prior_med)
    out.append(f'  <line x1="{pad_l}" y1="{my:.1f}" x2="{w - pad_r}" y2="{my:.1f}" class="svg-median-line"/>')
    out.append(f'  <rect x="{pad_l + 6}" y="{my - 19:.1f}" width="138" height="15" rx="7.5" class="svg-median-pill"/>')
    out.append(f'  <text x="{pad_l + 75}" y="{my - 8.5:.1f}" text-anchor="middle" class="svg-median-text">Prior median: {prior_med:.0f} kWh</text>')
    out.append("</svg>")
    return "\n".join(out)


def svg_heatmap(days: list[dict[str, Any]], weekly_total: float) -> str:
    w, h = 680, 212
    left_w, right_w, cell_gap = 54, 56, 2
    cell_w = (w - left_w - right_w - cell_gap * 23) / 24.0
    cell_h, row_gap = 18, 3
    band_y, band_h, hour_y, grid_y = 6, 15, 33, 40

    def bucket(v: float) -> str:
        if v < 0.30: return "hm-0"
        if v < 0.60: return "hm-1"
        if v < 1.00: return "hm-2"
        if v < 1.50: return "hm-3"
        return "hm-4"

    out = [
        f'<svg class="chart-svg chart-heatmap" viewBox="0 0 {w} {h}" role="img" aria-labelledby="hm-t hm-d" xmlns="http://www.w3.org/2000/svg">',
        '  <title id="hm-t">24-hour by 7-day electricity usage heatmap with 2.0TD tariff bands</title>',
        f'  <desc id="hm-d">Weekly smart-meter heatmap totaling {weekly_total:.1f} kWh across 7 days and 24 hours, shaded by 2.0TD Punta, Llano, and Valle bands.</desc>',
        f'  <text x="{left_w - 6}" y="{band_y + 11}" text-anchor="end" class="svg-hm-axis-lbl">2.0TD</text>',
    ]
    for h0, h1, code, lbl in [
        (0, 7, "P3", "P3 Valle (00–07)"), (8, 9, "P2", "P2"), (10, 13, "P1", "P1 Punta"),
        (14, 17, "P2", "P2 Llano"), (18, 21, "P1", "P1 Punta"), (22, 23, "P2", "P2"),
    ]:
        x0 = left_w + h0 * (cell_w + cell_gap)
        x1 = left_w + h1 * (cell_w + cell_gap) + cell_w
        out.append(f'  <rect x="{x0:.1f}" y="{band_y}" width="{x1 - x0:.1f}" height="{band_h}" rx="3" class="hm-band-{code.lower()}"/>')
        out.append(f'  <text x="{(x0 + x1) / 2:.1f}" y="{band_y + 10.5}" text-anchor="middle" class="hm-band-txt-{code.lower()}">{lbl}</text>')

    for hr in range(0, 24, 2):
        cx = left_w + hr * (cell_w + cell_gap) + cell_w / 2
        out.append(f'  <text x="{cx:.1f}" y="{hour_y}" text-anchor="middle" class="svg-tick">{hr:02d}</text>')
    out.append(f'  <text x="{w - 2}" y="{hour_y}" text-anchor="end" class="svg-hm-axis-lbl">Day kWh</text>')

    grid_bot = grid_y + len(days) * cell_h + (len(days) - 1) * row_gap
    for b in (8, 10, 14, 18, 22):
        bx = left_w + b * (cell_w + cell_gap) - cell_gap / 2
        out.append(f'  <line x1="{bx:.1f}" y1="{grid_y - 2}" x2="{bx:.1f}" y2="{grid_bot + 1}" class="svg-band-guide"/>')

    for r, d in enumerate(days):
        ry = grid_y + r * (cell_h + row_gap)
        wk = bool(d["is_weekend"])
        day_lbl = f'{d["short"]}*' if wk else d["short"]
        out.append(f'  <text x="{left_w - 6}" y="{ry + 12.5:.1f}" text-anchor="end" class="svg-hm-day{" svg-hm-day-wknd" if wk else ""}">{html.escape(day_lbl)}</text>')
        for hr, v in enumerate(d["hours"]):
            cx = left_w + hr * (cell_w + cell_gap)
            band = "P3" if wk else WEEKDAY_BANDS[hr]
            out.append(
                f'  <rect x="{cx:.1f}" y="{ry:.1f}" width="{cell_w:.1f}" height="{cell_h}" rx="2.5" class="hm-cell {bucket(v)}">'
                f'<title>{html.escape(d["date"])} {hr:02d}:00–{(hr+1)%24:02d}:00: {v:.2f} kWh ({band})</title></rect>'
            )
            if v >= 1.75:
                out.append(f'  <text x="{cx + cell_w/2:.1f}" y="{ry + 12.2:.1f}" text-anchor="middle" class="hm-peak-val">{v:.1f}</text>')
        out.append(f'  <text x="{w - 2}" y="{ry + 12.5:.1f}" text-anchor="end" class="svg-hm-total">{sum(d["hours"]):.1f}</text>')

    leg_y = grid_bot + 11
    out.append(f'  <text x="{left_w}" y="{leg_y + 10}" class="svg-hm-note">*Sat &amp; Sun: all 24h billed as P3 Valle · Weekly total: {weekly_total:.1f} kWh</text>')
    lx = w - 268
    for cls, lbl in [("hm-0", "&lt;0.3"), ("hm-1", "0.3–0.6"), ("hm-2", "0.6–1.0"), ("hm-3", "1.0–1.5"), ("hm-4", "≥1.5 kWh")]:
        out.append(f'  <rect x="{lx}" y="{leg_y}" width="11" height="11" rx="2" class="hm-cell {cls}"/>')
        out.append(f'  <text x="{lx + 14}" y="{leg_y + 9.5}" class="svg-hm-leg">{lbl}</text>')
        lx += 50 if cls != "hm-4" else 64
    out.append("</svg>")
    return "\n".join(out)


def svg_cost_split(m: dict[str, Any]) -> str:
    w, h, bar_y, bar_h = 680, 40, 6, 26
    total = m["bill_total"] or 1.0
    items = [
        ("Energy", m["energy_eur"], "cs-energy"),
        ("Power",  m["power_eur"],  "cs-power"),
        ("Taxes",  m["taxes_eur"],  "cs-taxes"),
        ("Fees",   m["fees_eur"],   "cs-fees"),
    ]
    out = [
        f'<svg class="chart-svg chart-costsplit" viewBox="0 0 {w} {h}" role="img" aria-labelledby="cs-t cs-d" xmlns="http://www.w3.org/2000/svg">',
        '  <title id="cs-t">Bill cost breakdown stacked bar</title>',
        f'  <desc id="cs-d">Total €{total:.2f}: Energy €{m["energy_eur"]:.2f}, Power €{m["power_eur"]:.2f}, Taxes €{m["taxes_eur"]:.2f}, Fees €{m["fees_eur"]:.2f}.</desc>',
        '  <defs><clipPath id="cs-clip"><rect x="0" y="6" width="680" height="26" rx="5"/></clipPath></defs>',
        '  <g clip-path="url(#cs-clip)">',
    ]
    cur_x = 0.0
    for idx, (name, eur, cls) in enumerate(items):
        seg_w = (w - cur_x) if idx == len(items) - 1 else round(w * (eur / total), 1)
        pct = eur / total * 100.0
        out.append(f'    <rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" class="{cls}"><title>{name}: €{eur:.2f} ({pct:.1f}%)</title></rect>')
        if idx > 0:
            out.append(f'    <line x1="{cur_x:.1f}" y1="{bar_y}" x2="{cur_x:.1f}" y2="{bar_y + bar_h}" class="cs-sep"/>')
        if seg_w >= 68:
            lbl_cls = "cs-bar-lbl-light" if cls in ("cs-energy", "cs-taxes") else "cs-bar-lbl-dark"
            out.append(f'    <text x="{cur_x + seg_w/2:.1f}" y="{bar_y + 16.5}" text-anchor="middle" class="{lbl_cls}">{name} {pct:.0f}%</text>')
        cur_x += seg_w
    out.append("  </g>")
    out.append(f'  <rect x="0.5" y="{bar_y + 0.5}" width="{w - 1}" height="{bar_h - 1}" rx="5" class="cs-frame"/>')
    out.append("</svg>")
    return "\n".join(out)


def render_html(raw_data: dict[str, Any]) -> str:
    data = sanitize_payload(raw_data)
    m = analyze(data)
    is_sample = bool(data.get("is_sample", False))
    sample_badge = '<span class="pill pill--sample">Sample</span>' if is_sample else ""
    sample_footer = " · SAMPLE numbers" if is_sample else ""
    sample_head = "SAMPLE · " if is_sample else ""

    bill_arrow = "↑" if m["bill_delta_pct"] >= 0 else "↓"
    kwh_arrow = "↑" if m["kwh_delta_pct"] >= 0 else "↓"
    valle_arrow = "↑" if m["valle_delta_pts"] >= 0 else "↓"

    if m["anomalies"]:
        verdict_status = f'{len(m["anomalies"])} data {"anomaly" if len(m["anomalies"]) == 1 else "anomalies"} flagged'
        verdict_body = '<ul class="verdict-list">\n' + "\n".join(f"              <li>{b}</li>" for b in m["anomalies"]) + "\n            </ul>"
    else:
        verdict_status = "In normal range"
        verdict_body = (
            f'<p class="verdict-normal-text"><strong>Nothing unusual — usage in normal range.</strong> '
            f'Period consumption was <span class="mono">{m["period_kwh"]:.1f} kWh</span> vs '
            f'<span class="mono">{m["prior_kwh_med"]:.0f} kWh</span> prior median (<span class="mono">{m["kwh_delta_pct"]:+.1f}%</span>), '
            f'and cheap Valle (P3) share held at <span class="mono">{m["p3_share"]:.1f}%</span> vs '
            f'<span class="mono">{m["hist_valle"]:.1f}%</span> median (<span class="mono">{m["valle_delta_pts"]:+.1f} pts</span>).</p>'
        )

    top5_rows = "\n".join(
        f'              <tr>'
        f'<td data-label="Date">{html.escape(day)}</td>'
        f'<td data-label="Hour" class="mono">{hr:02d}:00–{(hr+1)%24:02d}:00</td>'
        f'<td data-label="Band"><span class="band-pill band-pill--{band.lower()}">{BAND_LABELS[band]}</span></td>'
        f'<td data-label="Usage" class="num mono">{kwh:.2f} kWh</td>'
        f'<td data-label="Est. energy" class="num mono">€{cost:.2f}</td>'
        f'</tr>'
        for kwh, day, _, hr, band, cost in m["top5"]
    )

    shift_cards = "\n".join(
        f'            <div class="shift-card">\n'
        f'              <div>\n'
        f'                <h3 class="shift-title">{idx}. {html.escape(card["title"])}</h3>\n'
        f'                <p class="shift-body">{card["body"]}</p>\n'
        f'              </div>\n'
        f'              <div class="shift-foot">\n'
        f'                <span class="shift-when">When: {html.escape(card["when"])}</span>\n'
        f'                <span class="shift-save">{html.escape(card["save"])}</span>\n'
        f'              </div>\n'
        f'            </div>'
        for idx, card in enumerate(m["shifts"], start=1)
    )

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="pearl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Electricity — Week of {html.escape(data["week_label"])} ({html.escape(data["tariff"])}{" · SAMPLE" if is_sample else ""})</title>
  <style>
    :root, [data-theme="pearl"] {{
      --bg: #f7f6f2; --page-bg: #fbfaf7; --surface: #eeede7;
      --text: #242824; --text-secondary: #525850; --text-muted: #656b63;
      --divider: #dadcd3; --sage: #dce3d4; --accent: #506344;
      --accent-hover: #3e4e34; --on-accent: #f7f6f2;
      --p1-bg: #242824; --p1-fg: #f7f6f2;
      --p2-bg: #eeede7; --p2-fg: #242824; --p2-bd: #656b63;
      --p3-bg: #dce3d4; --p3-fg: #242824; --p3-bd: #506344;
      --hm-0: #f0efe9; --hm-1: #d5dfd0; --hm-2: #a5b899; --hm-3: #6c825e; --hm-4: #3b4d31; --hm-stroke: #dadcd3;
      --cs-energy: #506344; --cs-power: #95a789; --cs-taxes: #474d46; --cs-fees: #d4d7cd;
      --bar-hist: #c5cec0; --bar-latest: #506344; --median-line: #242824;
      --shadow-sheet: 0 1px 3px rgba(36, 40, 36, 0.06), 0 8px 24px rgba(36, 40, 36, 0.04);
      --focus-ring: 0 0 0 3px rgba(80, 99, 68, 0.36);
      --font-serif: Georgia, "Times New Roman", serif;
      --font-sans: Arial, Helvetica, -apple-system, BlinkMacSystemFont, sans-serif;
      --font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
    }}
    [data-theme="night"] {{
      --bg: #20251f; --page-bg: #252b24; --surface: #2d342c;
      --text: #f4f4e9; --text-secondary: #cfd5cb; --text-muted: #b8bfb4;
      --divider: #3e473c; --sage: #313d2d; --accent: #9cb38e;
      --accent-hover: #b2c7a5; --on-accent: #20251f;
      --p1-bg: #f4f4e9; --p1-fg: #20251f;
      --p2-bg: #2d342c; --p2-fg: #f4f4e9; --p2-bd: #8f988b;
      --p3-bg: #354430; --p3-fg: #f4f4e9; --p3-bd: #9cb38e;
      --hm-0: #293028; --hm-1: #374534; --hm-2: #506647; --hm-3: #749065; --hm-4: #a5be96; --hm-stroke: #3c453b;
      --cs-energy: #9cb38e; --cs-power: #627757; --cs-taxes: #d0d5cc; --cs-fees: #434c42;
      --bar-hist: #4a5647; --bar-latest: #9cb38e; --median-line: #f4f4e9;
      --shadow-sheet: 0 2px 12px rgba(0, 0, 0, 0.35);
      --focus-ring: 0 0 0 3px rgba(156, 179, 142, 0.45);
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--bg); color: var(--text); font-family: var(--font-sans); font-size: 14px; line-height: 1.48; overflow-x: hidden; }}
    .mono {{ font-family: var(--font-mono); font-variant-numeric: tabular-nums; }}
    .sr-only {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0,0,0,0); clip-path: inset(50%); border: 0; }}
    .screen-toolbar {{ max-width: 860px; margin: 14px auto 12px; padding: 10px 14px; background: var(--surface); border: 1px solid var(--divider); border-radius: 12px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; }}
    .toolbar-note {{ font-size: 12px; color: var(--text-secondary); }}
    .toolbar-actions {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .ui-btn {{ appearance: none; display: inline-flex; align-items: center; justify-content: center; min-height: 44px; min-width: 44px; padding: 8px 15px; border-radius: 99px; border: 1px solid var(--divider); background: var(--page-bg); color: var(--text); font: 600 13px/1.2 var(--font-sans); cursor: pointer; transition: background-color 140ms ease, border-color 140ms ease; }}
    .ui-btn:hover {{ border-color: var(--accent); background: var(--sage); }}
    .ui-btn:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; box-shadow: var(--focus-ring); }}
    .ui-btn--primary {{ background: var(--accent); border-color: var(--accent); color: var(--on-accent); }}
    .ui-btn--primary:hover {{ background: var(--accent-hover); border-color: var(--accent-hover); color: var(--on-accent); }}
    .report-shell {{ max-width: 860px; margin: 0 auto 32px; padding: 0 12px; }}
    .report-page {{ background: var(--page-bg); border: 1px solid var(--divider); border-radius: 12px; box-shadow: var(--shadow-sheet); padding: 24px 28px; margin-bottom: 20px; }}
    .report-page:last-of-type {{ margin-bottom: 0; }}
    .report-header {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px 16px; padding-bottom: 12px; border-bottom: 1.5px solid var(--text); margin-bottom: 16px; }}
    .report-title {{ margin: 0; font-family: var(--font-serif); font-size: 23px; font-weight: 700; line-height: 1.2; }}
    .report-subtitle {{ margin: 4px 0 0; font-size: 12.5px; color: var(--text-secondary); }}
    .header-badges {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .pill {{ display: inline-flex; align-items: center; padding: 4px 11px; border-radius: 99px; font-size: 11.5px; font-weight: 700; letter-spacing: 0.03em; white-space: nowrap; }}
    .pill--tariff {{ background: var(--accent); color: var(--on-accent); }}
    .pill--sample {{ background: var(--surface); color: var(--text); border: 1px solid var(--divider); text-transform: uppercase; }}
    .pill--page {{ color: var(--text-secondary); border: 1px solid var(--divider); }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 16px; }}
    .kpi-tile {{ background: var(--surface); border: 1px solid var(--divider); border-radius: 8px; padding: 11px 12px; min-width: 0; }}
    .kpi-label {{ margin: 0 0 4px; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); }}
    .kpi-value {{ margin: 0; font-family: var(--font-mono); font-variant-numeric: tabular-nums; font-size: 21px; font-weight: 700; line-height: 1.15; }}
    .kpi-meta {{ margin: 4px 0 0; font-size: 11.5px; line-height: 1.3; color: var(--text-secondary); }}
    .delta-strong {{ font-weight: 700; color: var(--text); }}
    .section-block {{ margin-bottom: 16px; break-inside: avoid; page-break-inside: avoid; }}
    .section-block:last-child {{ margin-bottom: 0; }}
    .section-head {{ display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 4px 12px; margin-bottom: 8px; }}
    .section-title {{ margin: 0; font-family: var(--font-serif); font-size: 15.5px; font-weight: 700; }}
    .section-note {{ margin: 0; font-size: 11.5px; color: var(--text-secondary); }}
    .verdict-box {{ background: var(--surface); border: 1px solid var(--divider); border-left: 4px solid var(--accent); border-radius: 8px; padding: 11px 14px; }}
    .verdict-header {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 6px; }}
    .verdict-status {{ padding: 2px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: var(--sage); color: var(--text); border: 1px solid var(--divider); }}
    .verdict-list {{ margin: 0; padding-left: 18px; font-size: 12.8px; line-height: 1.44; }}
    .verdict-list li {{ margin-bottom: 4px; }}
    .verdict-list li:last-child {{ margin-bottom: 0; }}
    .verdict-normal-text {{ margin: 0; font-size: 13px; line-height: 1.45; }}
    .chart-frame {{ background: var(--page-bg); border: 1px solid var(--divider); border-radius: 8px; padding: 10px 12px 8px; }}
    .chart-svg {{ display: block; width: 100%; height: auto; }}
    .svg-grid {{ stroke: var(--divider); stroke-width: 1; }}
    .svg-axis-base {{ stroke: var(--text-muted); stroke-width: 1.2; }}
    .svg-tick {{ fill: var(--text-secondary); font-family: var(--font-mono); font-size: 10px; }}
    .svg-unit {{ fill: var(--text-secondary); font-family: var(--font-sans); font-size: 10px; font-weight: 700; }}
    .svg-bar-hist {{ fill: var(--bar-hist); stroke: var(--divider); stroke-width: 0.75; }}
    .svg-bar-latest {{ fill: var(--bar-latest); }}
    .svg-bar-val {{ fill: var(--text-secondary); font-family: var(--font-mono); font-size: 10.5px; font-weight: 600; }}
    .svg-bar-val-latest {{ fill: var(--text); font-weight: 700; }}
    .svg-month {{ fill: var(--text-secondary); font-family: var(--font-sans); font-size: 11px; }}
    .svg-month-latest {{ fill: var(--text); font-weight: 700; }}
    .svg-median-line {{ stroke: var(--median-line); stroke-width: 1.4; stroke-dasharray: 4 3; }}
    .svg-median-pill {{ fill: var(--page-bg); stroke: var(--text-muted); stroke-width: 0.9; }}
    .svg-median-text {{ fill: var(--text); font-family: var(--font-mono); font-size: 9.5px; font-weight: 700; }}
    .hm-band-p1 {{ fill: var(--p1-bg); }}
    .hm-band-txt-p1 {{ fill: var(--p1-fg); font-family: var(--font-sans); font-size: 9.2px; font-weight: 700; }}
    .hm-band-p2 {{ fill: var(--p2-bg); stroke: var(--p2-bd); stroke-width: 0.8; }}
    .hm-band-txt-p2 {{ fill: var(--p2-fg); font-family: var(--font-sans); font-size: 9.2px; font-weight: 700; }}
    .hm-band-p3 {{ fill: var(--p3-bg); stroke: var(--p3-bd); stroke-width: 0.8; }}
    .hm-band-txt-p3 {{ fill: var(--p3-fg); font-family: var(--font-sans); font-size: 9.2px; font-weight: 700; }}
    .svg-hm-axis-lbl {{ fill: var(--text-secondary); font-family: var(--font-sans); font-size: 9.5px; font-weight: 700; }}
    .svg-band-guide {{ stroke: var(--divider); stroke-width: 0.9; stroke-dasharray: 2 2; }}
    .svg-hm-day {{ fill: var(--text); font-family: var(--font-sans); font-size: 10.5px; font-weight: 600; }}
    .svg-hm-day-wknd {{ fill: var(--accent); font-weight: 700; }}
    .svg-hm-total {{ fill: var(--text); font-family: var(--font-mono); font-size: 10.5px; font-weight: 700; }}
    .hm-cell {{ stroke: var(--hm-stroke); stroke-width: 0.6; }}
    .hm-0 {{ fill: var(--hm-0); }} .hm-1 {{ fill: var(--hm-1); }} .hm-2 {{ fill: var(--hm-2); }} .hm-3 {{ fill: var(--hm-3); }} .hm-4 {{ fill: var(--hm-4); }}
    .hm-peak-val {{ fill: var(--on-accent); font-family: var(--font-mono); font-size: 8.2px; font-weight: 700; }}
    .svg-hm-note {{ fill: var(--text-secondary); font-family: var(--font-sans); font-size: 9.5px; }}
    .svg-hm-leg {{ fill: var(--text-secondary); font-family: var(--font-mono); font-size: 9px; }}
    .cs-energy {{ fill: var(--cs-energy); }} .cs-power {{ fill: var(--cs-power); }} .cs-taxes {{ fill: var(--cs-taxes); }} .cs-fees {{ fill: var(--cs-fees); }}
    .cs-sep {{ stroke: var(--page-bg); stroke-width: 1.5; }} .cs-frame {{ fill: none; stroke: var(--divider); stroke-width: 1; }}
    .cs-bar-lbl-light {{ fill: var(--on-accent); font-family: var(--font-sans); font-size: 10.5px; font-weight: 700; }}
    .cs-bar-lbl-dark {{ fill: #20251f; font-family: var(--font-sans); font-size: 10.5px; font-weight: 700; }}
    [data-theme="night"] .cs-bar-lbl-dark {{ fill: #f4f4e9; }}
    .table-wrap {{ border: 1px solid var(--divider); border-radius: 8px; overflow: hidden; background: var(--page-bg); }}
    .data-table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    .data-table th, .data-table td {{ padding: 7px 10px; text-align: left; border-bottom: 1px solid var(--divider); }}
    .data-table thead th {{ background: var(--surface); color: var(--text-secondary); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }}
    .data-table tbody tr:last-child td {{ border-bottom: 0; }}
    .data-table th.num, .data-table td.num {{ text-align: right; white-space: nowrap; }}
    .band-pill {{ display: inline-block; padding: 2px 8px; border-radius: 99px; font-size: 11px; font-weight: 700; white-space: nowrap; }}
    .band-pill--p1 {{ background: var(--p1-bg); color: var(--p1-fg); }}
    .band-pill--p2 {{ background: var(--p2-bg); color: var(--p2-fg); border: 1px solid var(--p2-bd); }}
    .band-pill--p3 {{ background: var(--p3-bg); color: var(--p3-fg); border: 1px solid var(--p3-bd); }}
    .peak-summary {{ margin: 8px 0 0; padding: 8px 11px; background: var(--surface); border: 1px solid var(--divider); border-radius: 6px; font-size: 12px; }}
    .reading-list {{ margin: 10px 0 0; padding: 10px 14px 10px 28px; background: var(--surface); border: 1px solid var(--divider); border-radius: 8px; font-size: 12.4px; line-height: 1.44; }}
    .reading-list li {{ margin-bottom: 4px; }} .reading-list li:last-child {{ margin-bottom: 0; }}
    .cost-ledger {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin-top: 9px; }}
    .cost-item {{ background: var(--surface); border: 1px solid var(--divider); border-radius: 6px; padding: 8px 10px; min-width: 0; }}
    .cost-item-head {{ display: flex; align-items: center; gap: 6px; margin-bottom: 3px; }}
    .swatch {{ width: 10px; height: 10px; border-radius: 2px; border: 1px solid var(--divider); }}
    .swatch--energy {{ background: var(--cs-energy); }} .swatch--power {{ background: var(--cs-power); }}
    .swatch--taxes {{ background: var(--cs-taxes); }} .swatch--fees {{ background: var(--cs-fees); }}
    .cost-name {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-secondary); }}
    .cost-val {{ margin: 0; font-family: var(--font-mono); font-variant-numeric: tabular-nums; font-size: 15px; font-weight: 700; }}
    .cost-sub {{ margin: 2px 0 0; font-size: 11px; color: var(--text-secondary); }}
    .shifts-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
    .shift-card {{ background: var(--surface); border: 1px solid var(--divider); border-radius: 8px; padding: 10px 12px; display: flex; flex-direction: column; justify-content: space-between; gap: 6px; break-inside: avoid; }}
    .shift-title {{ margin: 0 0 4px; font-size: 13px; font-weight: 700; line-height: 1.3; }}
    .shift-body {{ margin: 0; font-size: 12px; line-height: 1.42; }}
    .shift-foot {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 8px; padding-top: 6px; border-top: 1px solid var(--divider); font-size: 11.5px; }}
    .shift-when {{ color: var(--text-secondary); font-weight: 600; }}
    .shift-save {{ padding: 2px 8px; border-radius: 99px; background: var(--sage); color: var(--text); border: 1px solid var(--divider); font-family: var(--font-mono); font-variant-numeric: tabular-nums; font-size: 11px; font-weight: 700; }}
    .page-running-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px; padding-bottom: 8px; margin-bottom: 12px; border-bottom: 1px solid var(--divider); font-size: 11.5px; color: var(--text-secondary); }}
    .report-footer {{ margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--divider); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 12px; font-size: 11px; color: var(--text-secondary); }}
    @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ transition: none !important; animation: none !important; }} }}
    @media (max-width: 768px) {{
      .report-page {{ padding: 18px; }}
      .kpi-grid, .cost-ledger {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 520px) {{
      .report-page {{ padding: 15px 14px; }}
      .report-title {{ font-size: 19px; }}
      .kpi-grid, .cost-ledger, .shifts-grid {{ grid-template-columns: 1fr; }}
      .data-table thead {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0,0,0,0); }}
      .data-table, .data-table tbody, .data-table tr, .data-table td {{ display: block; width: 100%; }}
      .data-table tr {{ padding: 8px 10px; border-bottom: 1px solid var(--divider); }}
      .data-table tr:last-child {{ border-bottom: 0; }}
      .data-table td {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 3px 0; border: 0; text-align: right; }}
      .data-table td::before {{ content: attr(data-label); font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--text-secondary); }}
    }}
    @page {{ size: A4 portrait; margin: 10mm 12mm; }}
    @media print {{
      :root, [data-theme="pearl"], [data-theme="night"] {{
        --bg: #ffffff; --page-bg: #ffffff; --surface: #f4f3ee; --text: #1c201c;
        --text-secondary: #494f47; --text-muted: #585e56; --divider: #cfd2c8;
        --sage: #e1e8da; --accent: #445739; --on-accent: #ffffff;
        --p1-bg: #1c201c; --p1-fg: #ffffff; --p2-bg: #f4f3ee; --p2-fg: #1c201c; --p2-bd: #585e56;
        --p3-bg: #e1e8da; --p3-fg: #1c201c; --p3-bd: #445739;
        --hm-0: #f3f2ec; --hm-1: #d7e1d1; --hm-2: #a5b899; --hm-3: #6a805c; --hm-4: #384a2f; --hm-stroke: #cfd2c8;
        --cs-energy: #445739; --cs-power: #95a789; --cs-taxes: #474d46; --cs-fees: #d6d9cf;
        --bar-hist: #c7cfc2; --bar-latest: #445739; --median-line: #1c201c;
      }}
      html, body {{ background: #ffffff !important; color: #1c201c !important; font-size: 12.5px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
      .screen-toolbar {{ display: none !important; }}
      .report-shell {{ max-width: none; margin: 0; padding: 0; }}
      .report-page {{ border: 0; border-radius: 0; box-shadow: none; padding: 0; margin: 0; background: #ffffff; }}
      .report-page--1 {{ break-after: page; page-break-after: always; }}
      .report-page--2 {{ break-before: page; page-break-before: always; }}
      .report-header {{ padding-bottom: 8px; margin-bottom: 12px; }}
      .report-title {{ font-size: 20.5px; }}
      .kpi-grid {{ grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 14px; }}
      .kpi-tile {{ padding: 9px 10px; }} .kpi-value {{ font-size: 18.5px; }}
      .report-page--1 .section-block {{ margin-bottom: 15px; }}
      .report-page--2 .section-block {{ margin-bottom: 10px; }}
      .page-running-head {{ padding-bottom: 6px; margin-bottom: 9px; }}
      .section-head {{ margin-bottom: 5px; }}
      .chart-frame {{ padding: 6px 8px 4px; }}
      .chart-heatmap {{ max-height: 54mm; }} .chart-costsplit {{ max-height: 11mm; }}
      .data-table {{ display: table; }}
      .data-table thead {{ position: static; width: auto; height: auto; overflow: visible; clip: auto; display: table-header-group; }}
      .data-table tbody {{ display: table-row-group; }}
      .data-table tr {{ display: table-row; padding: 0; }}
      .data-table th, .data-table td {{ display: table-cell; padding: 6px 8px; font-size: 11.5px; text-align: left; }}
      .data-table td::before {{ content: none; }}
      .data-table th.num, .data-table td.num {{ text-align: right; }}
      .reading-list {{ margin-top: 6px; padding: 7px 11px 7px 22px; font-size: 11.2px; line-height: 1.38; }}
      .reading-list li {{ margin-bottom: 2.5px; }}
      .cost-ledger {{ grid-template-columns: repeat(4, 1fr); gap: 6px; margin-top: 6px; }}
      .cost-item {{ padding: 6px 8px; }} .cost-val {{ font-size: 13.5px; }} .cost-sub {{ font-size: 10px; }}
      .shifts-grid {{ grid-template-columns: repeat(2, 1fr); gap: 7px; }}
      .shift-card {{ padding: 7.5px 9.5px; gap: 5px; }}
      .shift-title {{ font-size: 12px; margin-bottom: 3px; }}
      .shift-body {{ font-size: 11px; line-height: 1.36; }}
      .shift-foot {{ padding-top: 5px; font-size: 10.5px; }}
      .report-footer {{ margin-top: 9px; padding-top: 7px; font-size: 10px; }}
    }}
  </style>
</head>
<body>
  <nav class="screen-toolbar" aria-label="Display controls">
    <span class="toolbar-note">Pepe Energy · {html.escape(data["tariff"])} · Print-safe A4 (2 pages)</span>
    <div class="toolbar-actions">
      <button type="button" id="theme-btn" class="ui-btn" aria-pressed="false">Night theme</button>
      <button type="button" onclick="window.print()" class="ui-btn ui-btn--primary">Print A4 (2 pages)</button>
    </div>
  </nav>

  <main class="report-shell">
    <!-- PAGE 1 -->
    <article class="report-page report-page--1" aria-label="Electricity report page 1 of 2">
      <header class="report-header">
        <div>
          <h1 class="report-title">Electricity — Week of {html.escape(data["week_label"])}</h1>
          <p class="report-subtitle">7-day window: <span class="mono">{html.escape(data["meter_window"])}</span> · Latest bill: <span class="mono">{html.escape(data["bill_period"])}</span> · Pepe Energy</p>
        </div>
        <div class="header-badges">
          <span class="pill pill--tariff">Tariff {html.escape(data["tariff"])}</span>
          {sample_badge}
          <span class="pill pill--page mono">Page 1 / 2</span>
        </div>
      </header>

      <section class="kpi-grid" aria-label="Key electricity metrics">
        <div class="kpi-tile">
          <p class="kpi-label">Latest Bill</p>
          <p class="kpi-value">€{m["bill_total"]:.2f}</p>
          <p class="kpi-meta"><span class="delta-strong">{bill_arrow} {m["bill_delta_pct"]:+.1f}%</span> vs <span class="mono">€{m["prior_bill_med"]:.2f}</span> median</p>
        </div>
        <div class="kpi-tile">
          <p class="kpi-label">Usage This Period</p>
          <p class="kpi-value">{m["period_kwh"]:.1f} kWh</p>
          <p class="kpi-meta"><span class="delta-strong">{kwh_arrow} {m["kwh_delta_pct"]:+.1f}%</span> vs <span class="mono">{m["prior_kwh_med"]:.0f}</span> · 7d: <span class="mono">{m["weekly_total"]:.1f}</span></p>
        </div>
        <div class="kpi-tile">
          <p class="kpi-label">Effective Rate</p>
          <p class="kpi-value">€{m["eff_rate"]:.3f}</p>
          <p class="kpi-meta">per kWh all-in (energy, power, tax)</p>
        </div>
        <div class="kpi-tile">
          <p class="kpi-label">Cheap Valle (P3)</p>
          <p class="kpi-value">{m["p3_share"]:.1f}%</p>
          <p class="kpi-meta"><span class="mono">{m["p3_kwh"]:.1f} kWh</span> · <span class="delta-strong">{valle_arrow} {abs(m["valle_delta_pts"]):.1f} pts</span> vs <span class="mono">{m["hist_valle"]:.1f}%</span></p>
        </div>
      </section>

      <section class="section-block" aria-labelledby="verdict-h">
        <div class="verdict-box">
          <div class="verdict-header">
            <h2 id="verdict-h" class="section-title">Anything weird?</h2>
            <span class="verdict-status">{verdict_status}</span>
          </div>
          {verdict_body}
        </div>
      </section>

      <section class="section-block" aria-labelledby="monthly-h">
        <div class="section-head">
          <h2 id="monthly-h" class="section-title">Monthly usage — last 8 months</h2>
          <p class="section-note">Latest ({html.escape(m["months"][-1]["month"])}: <span class="mono">{m["months"][-1]["kwh"]:.0f} kWh</span>) vs prior median (<span class="mono">{m["prior_kwh_med"]:.0f} kWh</span>)</p>
        </div>
        <div class="chart-frame">
{svg_monthly_bars(m["months"], m["prior_kwh_med"])}
        </div>
      </section>

      <section class="section-block" aria-labelledby="peaks-h">
        <div class="section-head">
          <h2 id="peaks-h" class="section-title">When you consumed most</h2>
          <p class="section-note">Top 5 single-hour intervals · <span class="mono">{html.escape(data["meter_window"])}</span></p>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <caption class="sr-only">Top 5 hourly electricity consumption peaks</caption>
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Hour window</th>
                <th scope="col">Tariff band</th>
                <th scope="col" class="num">Usage</th>
                <th scope="col" class="num">Est. energy</th>
              </tr>
            </thead>
            <tbody>
{top5_rows}
            </tbody>
          </table>
        </div>
        <p class="peak-summary">
          <strong>Peak hour of day (7-day avg):</strong> <span class="mono">{m["peak_h"]:02d}:00–{(m["peak_h"]+1)%24:02d}:00</span> averaged <span class="mono">{m["peak_day_avg"]:.2f} kWh/day</span> (<span class="mono">{m["peak_wk_kwh"]:.2f} kWh</span> weekly, <span class="mono">{m["peak_share_pct"]:.1f}%</span> of total) · <strong>Quietest hour:</strong> <span class="mono">{m["quiet_h"]:02d}:00–{(m["quiet_h"]+1)%24:02d}:00</span> at <span class="mono">{m["quiet_avg"]:.2f} kWh/h</span>.
        </p>
      </section>
    </article>

    <!-- PAGE 2 -->
    <article class="report-page report-page--2" aria-label="Electricity report page 2 of 2">
      <div class="page-running-head">
        <span><strong>Electricity — Week of {html.escape(data["week_label"])}</strong> · Pepe Energy ({html.escape(data["tariff"])})</span>
        <span class="mono">{sample_head}Page 2 / 2</span>
      </div>

      <section class="section-block" aria-labelledby="hm-h">
        <div class="section-head">
          <h2 id="hm-h" class="section-title">24h × 7-day usage heatmap</h2>
          <p class="section-note">Hourly kWh with weekday 2.0TD band shading (<span class="mono">P1</span> Punta · <span class="mono">P2</span> Llano · <span class="mono">P3</span> Valle)</p>
        </div>
        <div class="chart-frame">
{svg_heatmap(data["days"], m["weekly_total"])}
        </div>
        <ol class="reading-list" aria-label="Three-line heatmap reading">
          <li><strong>When the home actually runs:</strong> Main load clusters weekday evenings <span class="mono">18:00–22:00</span> (<span class="mono">{m["wk_eve_all_pct"]:.1f}%</span> of weekly kWh) and weekend middays <span class="mono">11:00–15:00</span> (<span class="mono">{m["wk_wknd_pct"]:.1f}%</span>).</li>
          <li><strong>When it pays most:</strong> Mon–Fri <span class="mono">18:00–22:00</span> accounts for <span class="mono">{m["wk_p1_eve_kwh_pct"]:.1f}%</span> of weekly energy (<span class="mono">{m["wk_p1_eve_kwh"]:.1f} kWh</span>) but <span class="mono">{m["wk_p1_eve_eur_pct"]:.1f}%</span> of weekly energy spend inside P1 Punta.</li>
          <li><strong>Overnight &amp; weekend profile:</strong> <span class="mono">02:00–06:00</span> floor averages <span class="mono">~{m["overnight_w"]} W</span> (<span class="mono">{m["overnight_w"]/1000:.2f} kWh/h</span>); all Saturday &amp; Sunday usage bills at cheap P3 Valle.</li>
        </ol>
      </section>

      <section class="section-block" aria-labelledby="cs-h">
        <div class="section-head">
          <h2 id="cs-h" class="section-title">Latest bill cost split</h2>
          <p class="section-note">Total <span class="mono">€{m["bill_total"]:.2f}</span> ({html.escape(data["bill_period"])}) · energy, power, taxes &amp; fees</p>
        </div>
        <div class="chart-frame">
{svg_cost_split(m)}
        </div>
        <div class="cost-ledger">
          <div class="cost-item">
            <div class="cost-item-head"><span class="swatch swatch--energy" aria-hidden="true"></span><span class="cost-name">Energy</span></div>
            <p class="cost-val">€{m["energy_eur"]:.2f} <span class="cost-sub">({m["energy_eur"]/m["bill_total"]*100:.1f}%)</span></p>
            <p class="cost-sub mono">P1 €{m["energy_p1"]:.2f} · P2 €{m["energy_p2"]:.2f} · P3 €{m["energy_p3"]:.2f}</p>
          </div>
          <div class="cost-item">
            <div class="cost-item-head"><span class="swatch swatch--power" aria-hidden="true"></span><span class="cost-name">Power</span></div>
            <p class="cost-val">€{m["power_eur"]:.2f} <span class="cost-sub">({m["power_eur"]/m["bill_total"]*100:.1f}%)</span></p>
            <p class="cost-sub">Contracted <span class="mono">{data["contracted_kw"]:.1f} kW</span> (potencia)</p>
          </div>
          <div class="cost-item">
            <div class="cost-item-head"><span class="swatch swatch--taxes" aria-hidden="true"></span><span class="cost-name">Taxes</span></div>
            <p class="cost-val">€{m["taxes_eur"]:.2f} <span class="cost-sub">({m["taxes_eur"]/m["bill_total"]*100:.1f}%)</span></p>
            <p class="cost-sub">Electricity tax (IEE) + IVA</p>
          </div>
          <div class="cost-item">
            <div class="cost-item-head"><span class="swatch swatch--fees" aria-hidden="true"></span><span class="cost-name">Fees</span></div>
            <p class="cost-val">€{m["fees_eur"]:.2f} <span class="cost-sub">({m["fees_eur"]/m["bill_total"]*100:.1f}%)</span></p>
            <p class="cost-sub">Meter rental &amp; regulated fees</p>
          </div>
        </div>
      </section>

      <section class="section-block" aria-labelledby="shifts-h">
        <div class="section-head">
          <h2 id="shifts-h" class="section-title">Suggested usage shifts</h2>
          <p class="section-note">Grounded only in the data shown — indicative monthly saving ranges</p>
        </div>
        <div class="shifts-grid">
{shift_cards}
        </div>
      </section>

      <footer class="report-footer">
        <span>Source: Pepe Energy bills + smart-meter hourly intervals · Tariff {html.escape(data["tariff"])} · Anonymised summary</span>
        <span class="mono">Generated: {html.escape(data["generated_date"])}{sample_footer}</span>
      </footer>
    </article>
  </main>

  <script>
    (function () {{
      var btn = document.getElementById('theme-btn');
      if (!btn) return;
      btn.addEventListener('click', function () {{
        var root = document.documentElement;
        var next = root.getAttribute('data-theme') === 'night' ? 'pearl' : 'night';
        root.setAttribute('data-theme', next);
        btn.setAttribute('aria-pressed', next === 'night' ? 'true' : 'false');
        btn.textContent = next === 'night' ? 'Pearl theme' : 'Night theme';
      }});
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate max-2-page A4 Pepe Energy (2.0TD) HTML report.")
    parser.add_argument("-i", "--input", type=Path, help="Optional JSON file with weekly meter + bill data.")
    parser.add_argument("-o", "--output", type=Path, default=Path("electricity_weekly_report.html"), help="Output HTML path.")
    parser.add_argument("--normal-sample", action="store_true", help="Use normal-range SAMPLE data (no anomalies).")
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8")) if args.input else sample_payload(args.normal_sample)
    args.output.write_text(render_html(payload), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()


