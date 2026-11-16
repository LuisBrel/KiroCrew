"""Render one trip workspace as a single self-contained HTML page.

Properties that are requirements, not preferences:

* **Everything inline.** No stylesheet link, no image tag, no font, no script. The
  page opens from a phone with no network and looks the same; a test asserts it.
* **Every fact carries its link and its read date**, inline, and the closing
  Sources & evidence section is generated from `sources.jsonl` so it cannot drift
  from what the plan actually used.
* **Owner-read stays visibly separate from fetched**, and a blocked source is shown
  as blocked — never as an empty section.
* **The unverified label is printed where the venue is**, not in a footnote.

Day cards are the same page: a print stylesheet turns each day into its own sheet.
"""

from __future__ import annotations

import base64
import html
import json
import mimetypes
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

from render_route_svg import route_svg, route_stops_with_date_windows
from tripdesk import full_comparison, media, paths, workspace


class RenderError(RuntimeError):
    """A workspace the artifact cannot be built from — said plainly, never a traceback."""

EDITIONS = ("full", "pocket", "culture")
LABEL_UNVERIFIED = "⚠ unverified — call first"
CSS = """
:root{color-scheme:light dark;--ink:#242824;--dim:#656b63;--line:#dadcd3;--bg:#f7f6f2;--card:#ffffff;--subtle:#eeede7;--sage:#dce3d4;--accent:#506344;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--ink:#f4f4e9;--dim:#b5bbb2;--line:#3a4138;--bg:#20251f;--card:#282e27;--subtle:#242a23;--sage:#2e382b;--accent:#7a946b;--warn:#e0b060}}
*{box-sizing:border-box}
body{margin:0;padding:24px;background:var(--bg);color:var(--ink);font:16px/1.55 Arial,Helvetica,-apple-system,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1040px;margin:0 auto}
h1{font-family:Georgia,"Times New Roman",serif;font-size:1.75rem;margin:0 0 4px;letter-spacing:-.01em}
h2{font-family:Georgia,"Times New Roman",serif;font-size:1.25rem;margin:28px 0 10px;border-bottom:1px solid var(--line);padding-bottom:6px}
h3{font-size:1rem;margin:18px 0 6px}
.meta{color:var(--dim);font-size:.92rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:.94rem}
th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}
th{color:var(--dim);font-weight:600}
.warn{color:var(--warn);font-weight:600}
.blocked{color:var(--warn)}
a{color:var(--accent)}
ul{margin:6px 0 6px 1.1rem;padding:0}
.variant{border-left:3px solid var(--line);padding-left:10px;margin:8px 0}
.variant>b{display:block;font-size:.86rem;color:var(--dim);text-transform:uppercase;letter-spacing:.04em}
.day-jump{display:flex;flex-wrap:wrap;gap:7px;margin:10px 0 18px}
.day-jump a{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:5px 10px;text-decoration:none;background:var(--card);font-size:.82rem;font-weight:650}
.schedule-overview{table-layout:fixed}
.schedule-overview th:nth-child(1){width:13%}
.schedule-overview th:nth-child(2){width:16%}
.schedule-overview th:nth-child(3),.schedule-overview th:nth-child(4),.schedule-overview th:nth-child(5){width:19%}
.schedule-overview th:nth-child(6){width:14%}
.day-head{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;margin:4px 0 12px}
.day-head h2{border:0;margin:2px 0 5px;padding:0}
.day-kicker{font-size:.74rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--accent)}
.day-facts{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.day-fact{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:3px 9px;font-size:.78rem;background:color-mix(in srgb,var(--bg) 75%,var(--card))}
.day-safety{font-size:.82rem;color:var(--dim);margin:8px 0 0}
.day-safety b{color:var(--ink)}
.day-program,.pace-grid{margin:10px 0}
.program-label{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin:10px 0 4px}
.program-label h3{margin:0}
.period-block{display:grid;grid-template-columns:102px minmax(0,1fr);gap:12px;border-top:1px solid var(--line);padding:10px 0}
.period-block:first-of-type{border-top:0}
.period-heading{font-size:.76rem;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:var(--dim);padding-top:4px}
.period-items{margin:0;padding-left:1.15rem}
.period-items>li{margin:0 0 10px}
.period-items>li:last-child{margin-bottom:0}
.effort-chip{display:inline-block;border-radius:999px;padding:2px 7px;margin:4px 4px 0 0;font-size:.74rem;font-weight:700;background:color-mix(in srgb,var(--accent) 14%,var(--card));color:var(--accent)}
.alternative-list{margin:6px 0 0;padding:8px 10px;border-radius:10px;background:color-mix(in srgb,var(--accent) 5%,var(--card));border:1px solid var(--line)}
.alternative-list>b{display:block;font-size:.76rem;text-transform:uppercase;letter-spacing:.05em;color:var(--dim)}
.alternative-list ul{margin:5px 0 0;padding:0;list-style:none}
.alternative-list li{margin:4px 0}
.day-swap-grid{display:grid;gap:12px;margin:12px 0}
.day-swap-card{border:1px solid var(--line);border-radius:14px;background:color-mix(in srgb,var(--accent) 4%,var(--card));padding:13px 14px}
.day-swap-card>h3{margin:2px 0 4px}
.day-swap-card .timeline{margin-top:8px}
.day-swap-card .period-block:first-child{border-top:0}
.day-swap-sources{margin-top:8px;padding-top:7px;border-top:1px solid var(--line)}
.pace-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.pace-card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.pace-card h3{margin:0}
.pace-card .variant{border-left:0;padding-left:0;margin:5px 0}
figure{margin:10px 0}
.decision-intro{max-width:720px}
.plan-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:14px 0 22px}
.plan-card{position:relative;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;min-width:0;box-shadow:0 8px 24px rgba(0,0,0,.05)}
.plan-card.selected{border-color:var(--accent);box-shadow:0 0 0 2px color-mix(in srgb,var(--accent) 24%,transparent),0 10px 28px rgba(0,0,0,.07)}
.plan-card h3{margin:8px 0 4px;font-size:1.12rem;line-height:1.3}
.plan-card .route-svg{overflow:hidden;border-radius:10px;background:color-mix(in srgb,var(--accent) 6%,var(--card));padding:2px 4px}
.plan-card .route-svg svg{display:block;max-height:170px}
.plan-route-line{display:flex;flex-wrap:wrap;align-items:stretch;gap:6px;margin:12px 0}
.plan-route-step{display:grid;gap:1px;min-width:76px;padding:7px 9px;border:1px solid var(--line);border-radius:10px;background:color-mix(in srgb,var(--accent) 5%,var(--card))}
.plan-route-step b{font-size:.82rem}.plan-route-step small{color:var(--dim);font-size:.7rem}
.plan-route-leg{display:grid;place-items:center;min-width:34px;color:var(--dim);font-size:.62rem;line-height:1.15;text-align:center}
.route-stop-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:14px 0}
.route-stop-card{position:relative;padding:14px 14px 13px 50px;border:1px solid var(--line);border-radius:14px;background:var(--card)}
.route-stop-index{position:absolute;left:14px;top:14px;display:grid;place-items:center;width:25px;height:25px;border-radius:50%;background:var(--accent);color:var(--card);font-size:.72rem;font-weight:800}
.route-stop-card h3{margin:0 0 3px;font-size:1rem}.route-stop-card p{margin:5px 0}
.route-stop-facts{display:flex;flex-wrap:wrap;gap:5px;margin:9px 0 0}.route-stop-facts span{padding:4px 8px;border-radius:999px;background:color-mix(in srgb,var(--accent) 7%,var(--card));font-size:.7rem;color:var(--dim)}
.leg-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:14px 0}
.leg-card{padding:13px 14px;border:1px solid var(--line);border-radius:14px;background:var(--card)}
.leg-card h3{margin:2px 0 4px;font-size:.98rem}.leg-card .meta{margin:4px 0}
.kicker{font-size:.72rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
.tag-stack{position:absolute;right:12px;top:12px;display:flex;flex-wrap:wrap;justify-content:flex-end;gap:4px;max-width:55%}
.plan-tag{border-radius:999px;background:var(--accent);color:#fff;padding:3px 9px;font-size:.72rem;font-weight:700}
.plan-tag.lowest{background:var(--warn)}
.price{font-size:1.35rem;font-weight:750;margin:7px 0 1px}
.pills{display:flex;flex-wrap:wrap;gap:6px;margin:9px 0}
.pill{border:1px solid var(--line);border-radius:999px;padding:3px 8px;font-size:.78rem;background:color-mix(in srgb,var(--bg) 75%,var(--card))}
.best-for{border-left:3px solid var(--accent);padding-left:9px}
.best-for+.best-for{border-left:0;padding-left:0;margin-top:0}
.travel-brief{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 18px;border:1px solid var(--line);border-radius:12px;background:var(--card);padding:12px 14px;margin:14px 0}
.travel-brief div{min-width:0}
.travel-brief b{display:block;font-size:.76rem;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
.trip-summary{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin:14px 0}
.summary-tile{padding:11px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card)}
.summary-tile b{display:block;font-size:1.05rem;color:var(--ink)}
.summary-tile span{display:block;margin-top:2px;color:var(--dim);font-size:.78rem}
.plan-card h4{margin:14px 0 5px;font-size:.82rem;text-transform:uppercase;letter-spacing:.06em;color:var(--dim)}
.plan-card ul{padding-left:1rem}
.plan-card li{margin:5px 0}
.tradeoffs{border-top:1px solid var(--line);margin-top:12px;padding-top:8px}
.plan-card details{border-top:1px solid var(--line);margin-top:12px;padding-top:9px}
.plan-card summary{cursor:pointer;color:var(--accent);font-weight:650}
.coverage-help{max-width:760px}
.coverage-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
.coverage-item{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:var(--card)}
.coverage-item b{display:block}
.status{display:inline-block;border-radius:999px;padding:2px 8px;font-size:.73rem;font-weight:700;margin-top:5px}
.status.checked{background:#dff1e6;color:#205d3d}
.status.blocked{background:#fae9c5;color:#714800}
.status.not_applicable{background:#e8e8ee;color:#4f4f5a}
.city-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.print-activity-gallery{display:none}
.city-card{overflow:hidden;background:var(--card);border:1px solid var(--line);border-radius:16px}
.city-visual{aspect-ratio:16/9;background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 24%,var(--card)),color-mix(in srgb,var(--warn) 16%,var(--card)));display:flex;align-items:flex-end;padding:14px}
.city-visual img{display:block;width:100%;height:100%;object-fit:cover}
.city-visual.has-image{padding:0}
.city-visual .fallback{font-size:2rem;font-weight:800;color:var(--accent)}
.city-body{padding:14px 16px 16px}
.city-body h3{margin-top:0}
.city-hook{font-size:1.05rem;font-weight:700;margin:2px 0 7px}
.city-plans{font-size:.76rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}
.city-plan-note{border-left:3px solid var(--line);padding-left:9px;margin:8px 0}
.city-plan-note b{color:var(--accent)}
.pocket-intro{border:1px solid var(--line);border-radius:16px;background:var(--card);padding:18px 20px;margin:18px 0}
.pocket-intro h2{margin:0;border:0;padding:0}
.pocket-intro p{max-width:72ch}
.pocket-nav{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}
.pocket-nav a{display:inline-block;padding:5px 10px;border:1px solid var(--line);border-radius:999px;text-decoration:none;background:var(--bg);font-size:.82rem;font-weight:700}
.pocket-stay-list{display:grid;gap:8px;margin:12px 0}
.pocket-stay-card{display:grid;grid-template-columns:minmax(120px,24%) minmax(0,1fr);gap:12px;border:1px solid var(--line);border-radius:12px;background:var(--card);padding:11px 13px}
.pocket-stay-card h3{margin:0;font-size:.96rem}
.pocket-stay-card p{margin:2px 0}
.pocket-pace-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:8px 0 2px}
.pocket-pace{border:1px solid var(--line);border-radius:10px;padding:8px 10px;background:var(--card)}
.pocket-pace b{display:block;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em;color:var(--accent)}
.pocket-pace p{margin:3px 0 0;font-size:.82rem;line-height:1.35}
.day-source-line{margin:5px 0 0;padding-top:4px;border-top:1px solid var(--line);color:var(--dim);font-size:.72rem;line-height:1.3;overflow-wrap:anywhere}
.city-nearby{margin:10px 0;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:color-mix(in srgb,var(--accent) 4%,var(--card))}
.city-nearby h4{margin:0 0 6px;font-size:.8rem;text-transform:uppercase;letter-spacing:.06em;color:var(--dim)}
.city-nearby ul{margin:0;padding-left:1.1rem}.city-nearby li{margin:6px 0}
.culture-guide-list{display:grid;gap:16px;margin:14px 0}
.culture-guide-card{border:1px solid var(--line);border-radius:16px;background:var(--card);padding:16px 18px}
.culture-guide-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px}
.culture-guide-head h3{margin:0;font-size:1.2rem}
.culture-kind{font-size:.72rem;color:var(--dim);font-weight:750;letter-spacing:.055em;text-transform:uppercase}
.culture-tell{margin:12px 0;padding:12px 14px;border-left:4px solid var(--accent);border-radius:0 12px 12px 0;background:color-mix(in srgb,var(--accent) 6%,var(--card))}
.culture-tell b{display:block;font-size:.74rem;color:var(--dim);letter-spacing:.055em;text-transform:uppercase;margin-bottom:4px}
.culture-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:12px 0}
.culture-section{padding:12px;border:1px solid var(--line);border-radius:12px;background:color-mix(in srgb,var(--accent) 2%,var(--card))}
.culture-section h4{margin:0 0 6px;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em;color:var(--dim)}
.culture-section p:last-child,.culture-mini p:last-child{margin-bottom:0}
.culture-details,.culture-respect,.culture-talking-points{margin:9px 0;padding-left:1.15rem}
.culture-details li,.culture-respect li,.culture-talking-points li{margin:5px 0}
.culture-micro-list,.culture-story-list,.culture-phrase-list{display:grid;gap:9px;margin:10px 0}
.culture-mini,.culture-story,.culture-phrase{border:1px solid var(--line);border-radius:11px;padding:10px 12px;background:var(--card)}
.culture-mini h4,.culture-story h4,.culture-phrase h4{margin:0 0 4px;font-size:.94rem}
.culture-story-type{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:999px;border:1px solid var(--line);font-size:.68rem;color:var(--dim);text-transform:uppercase;letter-spacing:.04em}
.culture-phrase-grid{display:grid;grid-template-columns:minmax(110px,.7fr) minmax(0,1.3fr);gap:10px}
.culture-phrase strong{display:block}
.culture-source-line{margin-top:10px;font-size:.86rem;color:var(--dim);overflow-wrap:anywhere}
.print-context{display:none}
.place-link{font-weight:700}
.map-hint{margin-left:4px;font-size:.68em;font-weight:650;color:var(--dim);text-transform:uppercase;letter-spacing:.04em}
.custom-choice-list,.dependency-list{display:grid;gap:10px;margin:12px 0}
.custom-choice,.dependency-card{border:1px solid var(--line);border-radius:12px;background:var(--card);padding:11px 13px}
.custom-choice dt{font-size:.76rem;font-weight:750;text-transform:uppercase;letter-spacing:.05em;color:var(--accent)}
.custom-choice dd{margin:3px 0 7px}
.dependency-card h3{margin:0 0 4px;font-size:1rem}
.dependency-card p{margin:3px 0}
.dependency-status{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:2px 7px;font-size:.72rem;font-weight:750;text-transform:uppercase;letter-spacing:.04em}
.dependency-status.verified,.dependency-status.registered{background:color-mix(in srgb,var(--accent) 12%,var(--card))}
.dependency-status.blocked,.dependency-status.needed{background:color-mix(in srgb,var(--warn) 12%,var(--card))}
.stay-city{border-top:1px solid var(--line);margin-top:18px;padding-top:8px}
.reason-list{list-style:none;padding:0;margin:12px 0;display:grid;gap:10px}
.reason-card{display:grid;grid-template-columns:34px minmax(0,1fr);gap:10px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
.reason-index{font-weight:800;color:var(--accent)}
.reason-card p{margin:0 0 7px}
.reason-card p:last-of-type{margin-bottom:0}
.reason-sources{margin-top:8px;padding-top:7px;border-top:1px solid var(--line)}
.research-log{margin:10px 0;padding:12px 14px;background:var(--card);border:1px solid var(--line);border-radius:12px}
.research-log summary{cursor:pointer;font-weight:700}
.research-log ul{margin:10px 0 0;padding-left:1.2rem}
.booking-facts{display:grid;gap:4px;margin-top:6px}
.booking-facts div{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:7px}
.booking-facts b{color:var(--dim);font-size:.82em;text-transform:uppercase;letter-spacing:.04em}
.booking-facts span,.prose-block,.stay-choice,.unknown-spend{overflow-wrap:break-word}
.prose-block{max-width:74ch;text-wrap:pretty}
.options-table .prose-block,.provider-table .prose-block,.evidence-table .prose-block{margin:0 0 .35em;max-width:none}
.options-table .prose-block:last-child,.provider-table .prose-block:last-child,.evidence-table .prose-block:last-child{margin-bottom:0}
.stay-choice{margin:10px 0;padding:12px 14px;background:var(--card);border:1px solid var(--line);border-radius:12px}
.stay-choice p:last-child,.unknown-spend p:last-child{margin-bottom:0}
.unknown-spend{margin:10px 0;padding:12px 14px;background:var(--card);border:1px solid var(--line);border-radius:12px}
.unknown-spend>b{display:block;margin-bottom:6px;color:var(--warn)}
.table-wrap{max-width:100%;overflow-x:auto;overscroll-behavior-inline:contain;-webkit-overflow-scrolling:touch}
.responsive-table tbody,.responsive-table tr,.responsive-table td{min-width:0}
.options-table,.stay-table{table-layout:fixed}
.provider-table,.evidence-table{table-layout:fixed}
.provider-table th:nth-child(1){width:11%}
.provider-table th:nth-child(2){width:20%}
.provider-table th:nth-child(3){width:41%}
.provider-table th:nth-child(4){width:28%}
.evidence-table th:nth-child(1){width:13%}
.evidence-table th:nth-child(2){width:49%}
.evidence-table th:nth-child(3){width:25%}
.evidence-table th:nth-child(4){width:13%}
.evidence-table td:first-child{white-space:nowrap;padding-right:12px;font-size:.84em}
.options-table th:nth-child(1){width:27%}
.options-table th:nth-child(2){width:13%}
.options-table th:nth-child(3){width:27%}
.options-table th:nth-child(4){width:33%}
.stay-table th:nth-child(1){width:14%}
.stay-table th:nth-child(2){width:24%}
.stay-table th:nth-child(3){width:16%}
.stay-table th:nth-child(4){width:24%}
.stay-table th:nth-child(5){width:22%}
.badge-red{display:inline-block;border-radius:999px;padding:2px 9px;font-size:.74rem;font-weight:800;background:#fee2e2;color:#b91c1c;border:1px solid #fca5a5}
.badge-honey{display:inline-block;border-radius:999px;padding:2px 9px;font-size:.74rem;font-weight:800;background:#fef3c7;color:#92400e;border:1px solid #fcd34d}
.cover-page{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px 22px;margin:12px 0 20px}
.cover-hero{border-radius:12px;overflow:hidden;border:1px solid var(--line);margin-bottom:14px;background:linear-gradient(135deg,#eeede7 0%,#dce3d4 55%,#f5e6c8 100%);padding:22px 24px;position:relative}
.cover-hero-kicker{font-size:.74rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#506344;margin-bottom:4px}
.cover-hero-title{font-family:Georgia,"Times New Roman",serif;font-size:1.55rem;font-weight:700;color:#242824;margin:0 0 6px}
.cover-hero-sub{font-size:.92rem;color:#656b63;margin:0}
.legend-row{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 14px}
.toc-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px}
.toc-item{display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--line);border-radius:10px;background:var(--bg);text-decoration:none;color:var(--ink);font-size:.86rem;font-weight:650}
.toc-item b{color:var(--accent);font-family:monospace}
@media(max-width:700px){.toc-grid{grid-template-columns:1fr}}
@media print{.cover-page{page-break-after:always;break-after:page}}
@media(max-width:860px){.plan-grid,.route-stop-grid,.leg-grid{grid-template-columns:1fr}.coverage-grid{grid-template-columns:1fr}.city-grid{grid-template-columns:1fr}.travel-brief{grid-template-columns:1fr}.trip-summary{grid-template-columns:repeat(2,minmax(0,1fr))}.pace-grid{grid-template-columns:1fr}.evidence-table{min-width:760px}.table-wrap table:not(.responsive-table):not(.schedule-overview){min-width:520px}}
@media(max-width:700px){.responsive-table{display:block;width:100%;min-width:0;table-layout:auto}.table-wrap table.responsive-table{min-width:0}.responsive-table tr{display:block;border:1px solid var(--line);border-radius:12px;background:var(--card);margin:10px 0;padding:8px 12px}.responsive-table tr:first-child{display:none}.responsive-table td{display:grid;grid-template-columns:minmax(88px,30%) minmax(0,1fr);gap:12px;border-bottom:1px solid var(--line);padding:8px 0;overflow-wrap:anywhere}.responsive-table td:last-child{border-bottom:0;padding-bottom:2px}.responsive-table td::before{content:attr(data-label);color:var(--dim);font-size:.76rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase}.responsive-table td>.cell-value{grid-column:2;min-width:0}.responsive-table td>.cell-value .meta{margin-top:3px}}
@media(max-width:520px){.booking-facts div{grid-template-columns:1fr}.reason-card{grid-template-columns:1fr}.reason-index{font-size:.78rem}.period-block{grid-template-columns:1fr;gap:3px}.period-heading{padding-top:0}.schedule-overview{min-width:0}}
@media(prefers-color-scheme:dark){.status.checked{background:#173c29;color:#a8e7c1}.status.blocked{background:#4a350e;color:#ffe0a0}.status.not_applicable{background:#303038;color:#d0d0d8}}
@media print{:root{color-scheme:light;--ink:#000;--dim:#333;--line:#aaa;--bg:#fff;--card:#fff;--accent:#000;--warn:#000}body{background:#fff;color:#000;padding:0}main{max-width:none}h2{page-break-after:avoid}tr{page-break-inside:avoid;break-inside:avoid}.card,.variant,.plan-card,.reason-card,.coverage-item,.unknown-spend,.period-block,.pace-card{page-break-inside:avoid}.daycard{page-break-before:always}.day-swaps{break-before:page;page-break-before:always}.day-swap-card,.day-swap-card .period-block{break-inside:auto;page-break-inside:auto}.plan-grid,.pace-grid{grid-template-columns:1fr}.plan-card details{display:block}.table-wrap{overflow:visible}.travel-brief{display:block;padding:9px 12px;page-break-inside:auto;break-inside:auto}.travel-brief div{display:grid;grid-template-columns:145px minmax(0,1fr);gap:9px;padding:3px 0;page-break-inside:avoid}.travel-brief b{font-size:.72rem;margin:0}.options-table,.stay-table,.schedule-overview{display:block;width:100%;min-width:0;table-layout:auto}.options-table tbody,.options-table tr,.options-table td,.stay-table tbody,.stay-table tr,.stay-table td,.schedule-overview tbody,.schedule-overview tr,.schedule-overview td{display:block;min-width:0}.options-table tr,.stay-table tr,.schedule-overview tr{border:1px solid #aaa;border-radius:8px;margin:8px 0;padding:8px 10px;page-break-inside:avoid}.options-table tr:first-child,.stay-table tr:first-child,.schedule-overview tr:first-child{display:none}.options-table td,.stay-table td,.schedule-overview td{display:grid;grid-template-columns:120px minmax(0,1fr);gap:10px;border-bottom:1px solid #ccc;padding:6px 0}.options-table td:last-child,.stay-table td:last-child,.schedule-overview td:last-child{border-bottom:0}.options-table td::before,.stay-table td::before,.schedule-overview td::before{content:attr(data-label);font-weight:700;color:#333}}
"""


def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


PRINT_OVERRIDES = """
@media print{
  @page{size:A4;margin:10mm}
  body{font-size:11pt;line-height:1.42;background:#ffffff !important;color:#242824 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  a[href]::after{content:none !important}
  .decision-board>h2,.decision-board>.decision-intro{display:none}
  .plan-card{page-break-before:always;break-before:page;page-break-inside:avoid;break-inside:avoid}
  .route-stop-card,.leg-card,.custom-choice,.dependency-card,.pocket-stay-card,.trip-summary{
    page-break-inside:avoid;break-inside:avoid
  }
  .culture-guide-card{break-inside:auto;page-break-inside:auto}
  .culture-guide-head,.culture-tell,.culture-section,.culture-mini,.culture-story,
  .culture-phrase{page-break-inside:avoid;break-inside:avoid}
  .culture-guide-head,.culture-tell h4,.culture-section h4,.culture-mini h4,
  .culture-story h4{page-break-after:avoid;break-after:avoid}
  .route-stop-card h3,.leg-card h3,.custom-choice dt,.dependency-card h3,
  .pocket-stay-card h3{page-break-after:avoid;break-after:avoid}
  p,li{orphans:2;widows:2}
  .city-gallery{page-break-before:always;break-before:page}
  .city-card{display:inline-block;width:100%;margin:0 0 10px;page-break-inside:avoid;break-inside:avoid}
  .stay-section,.evidence-section{page-break-before:always;break-before:page}
  .stay-section>h2,.stay-section>p,.image-gallery>h2{page-break-after:avoid;break-after:avoid}
  .stay-section>h2,.stay-section>p{display:none}
  .stay-city{page-break-before:auto;break-before:auto;page-break-inside:avoid;break-inside:avoid;margin:14px 0}
  .stay-city h3,.evidence-section h2,.evidence-section h3{page-break-after:avoid;break-after:avoid}
  .stay-city>p,.evidence-section>p{page-break-after:avoid;break-after:avoid}
  .plan-grid,.city-grid{display:block}
  .plan-card details,.city-card details{display:none}
  .city-card .city-visual.source-only{display:none}
  .city-card .city-visual.has-image{height:140px;aspect-ratio:auto}
  .city-card .city-plan-note{display:none}
  .image-gallery figure{page-break-inside:avoid;break-inside:avoid;margin:0 0 12px}
  .image-gallery figure img{display:block;width:auto;max-width:100%;max-height:330px;margin:0 auto;object-fit:contain}
  .daycard{font-size:9.5pt;line-height:1.28}
  .daycard .day-head{padding:8px 10px;margin-bottom:5px}
  .daycard .day-head h2{font-size:13pt;margin:1px 0 3px}
  .daycard .day-facts{margin-top:4px}
  .daycard .day-fact{font-size:7pt;padding:2px 7px}
  .daycard .day-safety{font-size:7.6pt;margin:5px 0 0}
  .day-head{page-break-after:avoid;break-after:avoid}
  .daycard .period-block,.pace-card,.pace-card .variant,.pace-card li{page-break-inside:auto;break-inside:auto}
  .daycard .period-block{padding:4px 0;gap:7px}
  .daycard .period-items>li{page-break-inside:avoid;break-inside:avoid}
  .daycard .period-items{margin:0}
  .daycard .period-items>li{margin-bottom:3px}
  .daycard .travel-brief{padding:6px 8px;margin:7px 0}
  .daycard .program-label{margin:5px 0 1px}
  .daycard .alternative-list{padding:6px 8px;margin-top:4px}
  .daycard .meta{font-size:8.1pt}
  .pace-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;page-break-before:auto;break-before:auto;margin-top:6px}
  .pace-card{margin:5px 0;padding:7px 9px;font-size:8.5pt;line-height:1.2;page-break-inside:avoid;break-inside:avoid}
  .pace-card h3{font-size:10pt;margin:0 0 2px}
  .pace-card ul{margin:2px 0}
  .pace-card li{margin:1px 0}
  .pace-card h3{page-break-after:avoid;break-after:avoid}
  .item-source{display:none}
  .booking-facts{font-size:.78em}
  .booking-facts div{display:inline}
  .booking-facts b{margin-right:4px}
  .booking-facts div+div::before{content:" · ";font-weight:700}
  .pace-card .booking-facts,.pace-card .pills,.pace-card .meta:last-child{display:none}
  .print-activity-gallery{display:block;page-break-before:auto;break-before:auto}
  .print-activity-city{display:block;width:100%;margin:0 0 10px;page-break-inside:auto;break-inside:auto}
  .print-activity-city>h3,.print-activity-city>.meta{page-break-after:avoid;break-after:avoid}
  .print-activity-city li{page-break-inside:avoid;break-inside:avoid}
}
"""

POCKET_OVERRIDES = """
body.pocket .evidence-section{display:none}
@media print{
  body.pocket .daycard{page-break-before:auto;break-before:auto;page-break-inside:auto;break-inside:auto}
  body.pocket .day-swaps{page-break-before:auto;break-before:auto}
  body.pocket .daycard+.daycard{margin-top:14px}
  body.pocket .pocket-intro{page-break-after:avoid;break-after:avoid}
  body.pocket .pocket-nav{display:none}
  body.pocket .pocket-stay-list,
  body.pocket .pocket-stay-card{page-break-inside:avoid;break-inside:avoid}
  body.pocket .daycard .item-source{display:none}
  body.pocket .daycard .booking-facts{font-size:8pt;break-inside:avoid;page-break-inside:avoid}
  body.pocket .daycard .alternative-list{display:block;font-size:8pt;padding:6px 8px;margin-top:4px;break-inside:avoid;page-break-inside:avoid}
  body.pocket .daycard .alternative-list .prose-block,
  body.pocket .daycard .alternative-list .meta{display:none}
  body.pocket .daycard .alternative-list>li{break-inside:avoid;page-break-inside:avoid}
  body.pocket .period-heading::after{content:" · " attr(data-context);font-size:7.2pt;color:#555;letter-spacing:.02em}
  body.pocket .day-swaps{display:block}
  body.pocket .pocket-pace-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:6px;break-inside:avoid;page-break-inside:avoid}
  body.pocket .pocket-pace{break-inside:avoid;page-break-inside:avoid}
  body.pocket .day-source-line,
  body.pocket .pocket-stay-source,
  body.pocket .culture-source-line,
  body.pocket .dependency-source,
  body.pocket .reason-sources{display:none}
  body.pocket .daycard .pace-card .item-source{display:none}
  body.pocket .culture-guide-list{gap:8px;margin:6px 0}
  body.pocket .culture-guide-card{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 10px;padding:8px 10px;border-radius:10px;font-size:8.4pt;line-height:1.25;overflow-wrap:anywhere;break-inside:auto;page-break-inside:auto}
  body.pocket .culture-guide-head,
  body.pocket .culture-guide-card>p.prose-block,
  body.pocket .culture-micro-list{grid-column:1/-1}
  body.pocket .culture-guide-head h3{font-size:10.5pt}
  body.pocket .culture-tell{margin:4px 0;padding:5px 7px}
  body.pocket .culture-guide-card>.culture-section{margin:0}
  body.pocket .culture-grid,
  body.pocket .culture-story-list,
  body.pocket .culture-phrase-list,
  body.pocket .culture-story-title,
  body.pocket .culture-phrase-title{display:none}
  body.pocket .culture-section{padding:5px 7px;border-radius:8px;break-inside:avoid;page-break-inside:avoid}
  body.pocket .culture-section h4{font-size:7.2pt;margin-bottom:2px}
  body.pocket .culture-details,body.pocket .culture-respect,
  body.pocket .culture-talking-points{margin:3px 0;padding-left:.85rem}
  body.pocket .culture-details li,body.pocket .culture-respect li,
  body.pocket .culture-talking-points li{margin:1px 0}
  body.pocket .culture-micro-list{grid-template-columns:repeat(2,minmax(0,1fr));gap:4px;margin:4px 0}
  body.pocket .culture-mini{padding:5px 7px}
  body.pocket .culture-mini h4{font-size:8pt;margin-bottom:1px}
  body.pocket .culture-mini div.meta{display:none}
  body.pocket .print-context{display:inline}
  body.pocket .culture-guide-card>h4{page-break-after:avoid;break-after:avoid}
}
@media(max-width:520px){
  .pocket-stay-card{grid-template-columns:1fr}
  .pocket-pace-grid{grid-template-columns:1fr}
  .culture-grid,.culture-phrase-grid{grid-template-columns:1fr}
}
"""

CULTURE_OVERRIDES = """
body.culture main > *{display:none}
body.culture main > h1,
body.culture main > .culture-page-meta,
body.culture main > .culture-cover,
body.culture main > .culture-guides{display:block}
body.culture .culture-cover{border:1px solid var(--line);border-radius:14px;background:var(--card);padding:14px 16px;margin:16px 0}
body.culture .culture-cover h2{margin:0;border:0;padding:0}
body.culture .culture-guide-card{display:block;font-size:9.2pt;line-height:1.34;break-inside:auto;page-break-inside:auto}
body.culture .culture-grid{display:grid}
body.culture .culture-story-list,
body.culture .culture-phrase-list{display:grid}
body.culture .culture-story-title,
body.culture .culture-phrase-title{display:block}
body.culture .culture-source-line{display:block;font-size:7.5pt}
@media print{
  body.culture .pocket-nav{display:none}
  body.culture .culture-guide-card{padding:9px 11px;margin:0 0 8px}
  body.culture .culture-guide-card:first-child{break-before:auto;page-break-before:auto}
  body.culture .culture-guide-head,
  body.culture .culture-tell,
  body.culture .culture-section,
  body.culture .culture-mini,
  body.culture .culture-story,
  body.culture .culture-phrase{break-inside:avoid;page-break-inside:avoid}
}
"""


def _as_dict(value) -> dict:
    """A value used as an object, or `{}`. A hand-edited file is the normal way this goes wrong."""
    return value if isinstance(value, dict) else {}


def _as_list(value) -> list:
    return value if isinstance(value, list) else []


def _safe_url(value) -> str:
    """A URL that may become a link, or nothing.

    `url` is an allow-listed field that leaves an untrusted page, so it reaches this
    renderer as attacker-influenced text. Escaping is not enough: `html.escape` leaves
    the scheme alone, and a `javascript:` or `data:text/html` href is a click that runs
    code inside the published plan. Anything but the three schemes a plan legitimately
    cites is rendered as inert text.
    """
    text = str(value or "").strip()
    if not text:
        return ""
    scheme = text.split(":", 1)[0].lower() if ":" in text else ""
    if scheme in ("http", "https", "mailto"):
        return text
    # A relative link inside the workspace is not a citation target either; treat a
    # scheme-less value as text, never as an href.
    return ""


def _map_url(place: object) -> str:
    name = " ".join(str(place or "").split())
    return "https://www.google.com/maps/search/?api=1&query=" + quote(name) if name else ""


def _place_href(
    place: object,
    explicit: object = "",
    culture_by_place: dict[str, dict] | None = None,
) -> str:
    """A verified page when present, otherwise an explicitly usable map search."""
    direct = _safe_url(explicit)
    if direct.startswith(("http://", "https://")):
        return direct
    key = " ".join(str(place or "").split()).casefold()
    guide = (culture_by_place or {}).get(key) or {}
    guide_url = _safe_url(guide.get("url"))
    if guide_url.startswith(("http://", "https://")):
        return guide_url
    return _map_url(place)


def _place_anchor(
    place: object,
    *,
    explicit: object = "",
    culture_by_place: dict[str, dict] | None = None,
) -> str:
    label = _esc(place)
    href = _place_href(place, explicit, culture_by_place)
    if not href:
        return label
    if href.startswith("https://www.google.com/maps/search/"):
        return (
            f'<a class="place-link map-link" href="{_esc(href)}" '
            f'aria-label="Open map search for {_esc(place)}" title="Map search">'
            f'{label}<span class="map-hint">map</span></a>'
        )
    return f'<a class="place-link" href="{_esc(href)}">{label}</a>'


def _entry_links(entry: dict, records: dict[str, dict]) -> list[str]:
    links = []
    for evidence_id in _ids(entry):
        record = records.get(evidence_id) or {}
        url = _safe_url(record.get("url"))
        if url:
            links.append(url)
    return links


def _link(rid: str, records: dict[str, dict]) -> str:
    rec = records.get(rid)
    if not rec:
        return f'<span class="warn">{_esc(rid)} (missing)</span>'
    url = rec.get("url") or ""
    safe = _safe_url(url)
    when = str(rec.get("retrieved_at") or "")[:10]
    kind = rec.get("kind")
    tag = f'{_esc(kind)} · {_esc(when)}'
    host = urlsplit(safe).netloc.removeprefix("www.") if safe else ""
    label = f"{_esc(rid)} · {_esc(host or rec.get('source') or 'source')}"
    if rec.get("status") == "blocked":
        link = f'<a href="{_esc(safe)}">{label}</a>' if safe else label
        return f'<span class="blocked">blocked</span> · {link} <span class="meta">({tag})</span>'
    if safe:
        return f'<a href="{_esc(safe)}">{label}</a> <span class="meta">({tag})</span>'
    label = _esc(url) if url else _esc(rec.get("source"))
    warn = ' <span class="warn">(not linkable)</span>' if url else ""
    return f'{label} <span class="meta">({tag})</span>{warn}'


def _full_edition_marker(available: bool, *, label: str = "the complete edition") -> str:
    """A working link only when the audit edition actually exists."""
    if available:
        return f'<a href="trip.html">{_esc(label)}</a>'
    return f"{_esc(label)} (available on request after review)"


def _compact_day_sources(
    day: dict,
    records: dict[str, dict],
    *,
    full_edition_available: bool,
) -> str:
    """One traceable source line for a carried day, instead of a URL under every item."""
    ids: list[str] = []
    variant_items = _as_dict(day.get("variants"))
    for variant in ("balanced", "chill", "active"):
        for item in _as_list(_as_dict(variant_items.get(variant)).get("items")):
            if not isinstance(item, dict):
                continue
            for evidence_id in _ids(item):
                if evidence_id not in ids:
                    ids.append(evidence_id)
            for alternative in _as_list(item.get("alternatives")):
                if isinstance(alternative, dict):
                    for evidence_id in _ids(alternative):
                        if evidence_id not in ids:
                            ids.append(evidence_id)
    for swap in _as_list(day.get("alternate_days")):
        if not isinstance(swap, dict):
            continue
        for evidence_id in _ids(swap):
            if evidence_id not in ids:
                ids.append(evidence_id)
        for item in _as_list(swap.get("items")):
            if not isinstance(item, dict):
                continue
            for evidence_id in _ids(item):
                if evidence_id not in ids:
                    ids.append(evidence_id)
    links = []
    for evidence_id in ids:
        record = records.get(evidence_id)
        if not record:
            links.append(f'<span class="warn">{_esc(evidence_id)} missing</span>')
            continue
        url = _safe_url(record.get("url"))
        label = _esc(evidence_id)
        links.append(f'<a href="{_esc(url)}">{label}</a>' if url else label)
    return (
        '<p class="day-source-line"><b>Sources</b> '
        + (", ".join(links) if links else "none recorded")
        + " · full dates and claims in "
        + _full_edition_marker(full_edition_available)
        + "</p>"
    )


def _ids(entry) -> list[str]:
    found = _as_dict(entry).get("evidence") or []
    if isinstance(found, str):
        return [found]
    if not isinstance(found, list):
        return []
    return [str(x) for x in found]


def _date_of(entry: dict, records: dict[str, dict]) -> str:
    """The day the evidence behind a line was read, so the line can print its own date."""
    for rid in _ids(entry):
        rec = records.get(rid)
        if rec:
            return str(rec.get("retrieved_at") or "")[:10]
    return ""


def _route_chips(route: dict) -> str:
    stops = [s for s in _as_list(route.get("stops")) if isinstance(s, dict)]
    bits = []
    for stop in stops:
        place = str(stop.get("place") or "").strip()
        if place:
            bits.append(f'<span class="pill">{_esc(place)} · {_esc(stop.get("nights"))}n</span>')
    return "".join(bits)


def _travel_brief(request: dict) -> str:
    """Show optional trip inputs that materially change discovery and ranking."""
    parameters = _as_dict(request.get("parameters") or request.get("preferences"))
    if not parameters:
        return ""
    labels = {
        "pace": "Pace",
        "interests": "Interests",
        "must_haves": "Must include",
        "deal_breakers": "Avoid / deal-breakers",
        "stay_preferences": "Stay preferences",
        "lodging_types": "Stay types to compare",
        "transport": "Transport preference",
        "accessibility": "Accessibility and mobility",
        "dietary": "Dietary needs",
        "day_start": "Preferred day start",
        "day_end": "Preferred day end",
        "nightlife": "Evening and night interests",
        "max_ascent_m": "Maximum hike ascent (m)",
        "max_gradient_percent": "Maximum trail gradient (%)",
        "hike_preference": "Hike and walking preference",
        "alternatives_per_day": "Alternatives requested each day",
        "schedule_style": "Daily programme style",
        "booking_style": "Booking preference",
        "notes": "Other constraints",
    }
    cards = []
    for key, label in labels.items():
        value = parameters.get(key)
        if isinstance(value, list):
            value = ", ".join(str(item).strip() for item in value if str(item).strip())
        elif isinstance(value, dict):
            value = ", ".join(
                f"{str(name).replace('_', ' ')}: {item}"
                for name, item in value.items() if item not in (None, "", [])
            )
        if str(value or "").strip():
            cards.append(f'<div><b>{_esc(label)}</b>{_esc(value)}</div>')
    if not cards:
        return ""
    return (
        '<section class="travel-brief" aria-label="Travel brief">'
        + "".join(cards)
        + "</section>"
    )


_PROSE_ABBREVIATIONS = (
    "e.g.", "i.e.", "etc.", "vs.", "mr.", "mrs.", "ms.", "dr.", "prof.",
    "st.", "no.", "u.s.", "u.k.", "u.n.",
)


def _split_long_prose(block: str, limit: int) -> list[str]:
    """Break an over-long sentence at punctuation while preserving every word."""
    if len(block) <= limit:
        return [block]
    pieces = [
        part.strip()
        for part in re.split(r"(?<=[;:])\s+", block)
        if part.strip()
    ]
    if len(pieces) > 1:
        split: list[str] = []
        for piece in pieces:
            split.extend(_split_long_prose(piece, limit))
        return split
    if len(pieces) == 1 and len(block) > limit + 80:
        pieces = [
            part.strip()
            for part in re.split(r"(?<=,)\s+", block)
            if part.strip()
        ]
    if len(pieces) == 1:
        # A sentence may carry no punctuation for hundreds of characters. Bound it
        # at word boundaries too, rather than letting that one path bypass the limit.
        pieces = [
            part.strip()
            for part in re.findall(r"\S+(?:\s+|$)", block)
            if part.strip()
        ]
    packed: list[str] = []
    current = ""
    for piece in pieces:
        combined = f"{current} {piece}".strip()
        if current and len(combined) > limit:
            packed.append(current)
            current = piece
        else:
            current = combined
    if current:
        packed.append(current)
    return packed


def _prose_blocks(text: object, *, limit: int = 300) -> list[str]:
    """Turn authored prose into bounded, readable blocks without changing its words."""
    paragraphs = [
        " ".join(line.split())
        for line in str(text or "").splitlines()
        if line.strip()
    ]
    blocks: list[str] = []
    for paragraph in paragraphs:
        sentences: list[str] = []
        for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“⚠])", paragraph):
            part = part.strip()
            if not part:
                continue
            if sentences and sentences[-1].casefold().endswith(_PROSE_ABBREVIATIONS):
                sentences[-1] = f"{sentences[-1]} {part}"
            else:
                sentences.append(part)
        for sentence in sentences:
            blocks.extend(_split_long_prose(sentence, limit))
    return blocks


def _prose_html(text: object, class_name: str = "prose-block") -> str:
    return "".join(
        f'<p class="{_esc(class_name)}">{_esc(block)}</p>'
        for block in _prose_blocks(text)
    )


def _labeled_prose_html(label: str, text: object, class_name: str) -> str:
    """Keep a label on the first bounded block, not on every continuation."""
    return "".join(
        f'<p class="{_esc(class_name)}">'
        f'{"<b>" + _esc(label) + "</b> — " if index == 0 else ""}{_esc(block)}</p>'
        for index, block in enumerate(_prose_blocks(text))
    )


def _decision_board(
    alternatives: list[dict],
    records: dict[str, dict],
    chosen: dict,
    fallback_route: dict,
    culture_by_place: dict[str, dict] | None = None,
) -> str:
    cards = []
    chosen_id = str(chosen.get("id") or "")
    priced = [
        (str(alt.get("id") or ""), float(_as_dict(_as_dict(alt.get("total")).get("price")).get("amount")))
        for alt in alternatives
        if isinstance(alt, dict)
        and isinstance(_as_dict(_as_dict(alt.get("total")).get("price")).get("amount"), (int, float))
    ]
    lowest_id = min(priced, key=lambda item: item[1])[0] if priced else ""
    for index, alt in enumerate(alternatives, 1):
        if not isinstance(alt, dict):
            continue
        alt_id = str(alt.get("id") or "")
        route = _as_dict(alt.get("route"))
        if not route and alt_id == chosen_id:
            route = fallback_route
        total = _as_dict(_as_dict(alt.get("total")).get("price"))
        nights = sum(
            int(stop.get("nights") or 0)
            for stop in _as_list(route.get("stops"))
            if isinstance(stop, dict)
        )
        per_day = ""
        if nights and isinstance(total.get("amount"), (int, float)):
            per_day = f' · {round(float(total["amount"]) / nights):,} {_esc(total.get("currency"))}/night'
        label = str(alt.get("label") or f"Plan {chr(64 + index)}")
        best_for = str(alt.get("best_for") or "")
        highlights = [h for h in _as_list(alt.get("highlights")) if isinstance(h, dict)]
        providers = [p for p in _as_list(alt.get("providers")) if isinstance(p, dict)]
        tradeoffs = [str(t).strip() for t in _as_list(alt.get("tradeoffs")) if str(t).strip()]
        selected = alt_id == chosen_id
        tags = []
        if selected:
            tags.append('<span class="plan-tag">Selected</span>')
        if alt_id == lowest_id:
            tags.append('<span class="plan-tag lowest">Lowest total</span>')
        selected_class = " selected" if selected else ""
        route_chips = (
            _route_chips(route)
            or '<span class="pill">Route not recorded</span>'
        )
        route_line = _plan_route_line(route, culture_by_place=culture_by_place)
        cards.append(
            f'<article class="plan-card{selected_class}" data-plan-id="{_esc(alt_id)}">'
            + (f'<div class="tag-stack">{"".join(tags)}</div>' if tags else "")
            + f'<div class="kicker">Plan {chr(64 + index)}</div>'
            f'<h3>{_esc(label)}</h3>'
            f'<div class="plan-summary">{_prose_html(alt.get("summary"), "prose-block meta")}</div>'
            + (_labeled_prose_html("Best for", best_for, "best-for") if best_for else "")
            + f'<div class="price">{_esc(total.get("amount"))} {_esc(total.get("currency"))}</div>'
            f'<div class="meta">{nights} nights{per_day}</div>'
            + (route_line or f'<div class="pills">{route_chips}</div>')
            + '<h4>Researched highlights</h4><ul>'
            + "".join(
                f'<li><b>{_esc(item.get("name"))}</b>'
                f'{(" · " + _esc(item.get("area"))) if item.get("area") else ""}'
                f'{_prose_html(item.get("why"), "meta prose-block")}'
                f'<div class="meta">{", ".join(_link(r, records) for r in _ids(item))}</div></li>'
                for item in highlights[:6]
            )
            + '</ul>'
            + ('<div class="tradeoffs"><h4>Tradeoffs</h4><ul>'
               + "".join(f"<li>{_esc(item)}</li>" for item in tradeoffs[:4])
               + "</ul></div>" if tradeoffs else "")
            + ('<details><summary>Providers and sources</summary><ul>'
               + "".join(
                   f'<li><b>{_esc(p.get("category"))}</b> · {_esc(p.get("name"))}'
                   f'{_prose_html(p.get("what"), "meta prose-block")}'
                   f'<div class="meta">{", ".join(_link(r, records) for r in _ids(p))}</div></li>'
                   for p in providers[:8]
               )
               + "</ul></details>")
            + "</article>"
        )
    return (
        '<section class="decision-board" aria-labelledby="decision-title">'
        '<h2 id="decision-title">Choose the shape of the trip</h2>'
        '<p class="decision-intro meta">Each plan is a complete route with its own cities, '
        'nights, activities and service providers. Prices are dated research, not bookings; '
        'open a card’s sources before deciding.</p>'
        f'<div class="plan-grid">{"".join(cards)}</div></section>'
    )


def _plan_route_line(
    route: dict,
    *,
    culture_by_place: dict[str, dict] | None = None,
) -> str:
    """A readable route summary for a narrow alternative card.

    The complete atlas is shown once for the selected route. Repeating it inside every
    decision card made its labels too small to read.
    """
    stops = [stop for stop in _as_list(route.get("stops")) if isinstance(stop, dict)]
    if not stops:
        return ""
    legs = [leg for leg in _as_list(route.get("legs")) if isinstance(leg, dict)]
    by_edge = {
        (str(leg.get("from") or ""), str(leg.get("to") or "")): leg
        for leg in legs
    }
    bits = []
    for index, stop in enumerate(stops):
        nights = int(stop.get("nights") or 0)
        bits.append(
            f'<div class="plan-route-step" data-place="{_esc(stop.get("place"))}">'
            f'<b>{_place_anchor(stop.get("place"), explicit=stop.get("url"), culture_by_place=culture_by_place)}</b>'
            f'<small>{nights} night{"s" if nights != 1 else ""}</small></div>'
        )
        if index >= len(stops) - 1:
            continue
        leg = by_edge.get((str(stop.get("place") or ""), str(stops[index + 1].get("place") or "")), {})
        minutes = int(leg.get("minutes") or 0)
        mode = str(leg.get("mode") or "transfer").lower()
        duration = (
            f"{minutes // 60}h" if minutes and minutes % 60 == 0
            else f"{minutes // 60}h{minutes % 60:02d}" if minutes >= 60
            else f"{minutes}m" if minutes
            else ""
        )
        bits.append(
            f'<div class="plan-route-leg" aria-label="{_esc(mode)} {_esc(duration)}">'
            f'{_esc(mode)}<br>{_esc(duration)}</div>'
        )
    return f'<div class="plan-route-line" aria-label="Route at a glance">{"".join(bits)}</div>'


def _route_stop_cards(
    stops: list[dict],
    *,
    culture_by_place: dict[str, dict] | None = None,
) -> str:
    cards = []
    for index, stop in enumerate(stops, 1):
        if not isinstance(stop, dict):
            continue
        start = str(stop.get("start") or stop.get("checkin") or "").strip()
        end = str(stop.get("end") or stop.get("checkout") or "").strip()
        dates = f"{start} → {end}" if start and end else (start or end or "dates not recorded")
        trips = [
            str(item).strip()
            for item in _as_list(stop.get("day_trips"))
            if str(item).strip()
        ]
        facts = [dates, str(stop.get("tz") or "time zone not recorded")]
        if trips:
            facts.append(f"Day trips: {', '.join(trips)}")
        cards.append(
            f'<article class="route-stop-card" data-place="{_esc(stop.get("place"))}">'
            f'<span class="route-stop-index">{index}</span>'
            f'<h3>{_place_anchor(stop.get("place"), explicit=stop.get("url"), culture_by_place=culture_by_place)}</h3>'
            f'<p class="meta">{_esc(stop.get("nights"))} night'
            f'{"s" if int(stop.get("nights") or 0) != 1 else ""}</p>'
            f'<p>{_esc(stop.get("theme") or "Theme not recorded")}</p>'
            f'<div class="route-stop-facts">'
            + "".join(f'<span>{_esc(fact)}</span>' for fact in facts)
            + "</div></article>"
        )
    return f'<div class="route-stop-grid">{"".join(cards)}</div>' if cards else ""


def _format_destination(raw: Any, fallback: str = "Trip") -> str:
    """Format request destination whether string or {primary, secondary} dict."""
    if isinstance(raw, dict):
        primary = str(raw.get("primary") or "").strip()
        secondary = str(raw.get("secondary") or "").strip()
        if secondary and primary:
            return f"{secondary} → {primary}"
        return primary or secondary or fallback
    text = str(raw or "").strip()
    return text or fallback


def _human_ts(value) -> str:
    """Format ISO timestamps or dates into clean human-readable strings."""
    text = str(value or "").strip()
    if not text:
        return "not recorded"
    try:
        dt = datetime.fromisoformat(text)
        if "T" in text:
            tz = dt.tzname() or ""
            tz_str = f" ({tz})" if tz and not tz.startswith("UTC") else (f" ({text[-6:]})" if len(text) > 19 and text[-6] in "+-" else "")
            return dt.strftime("%a %-d %b %Y · %H:%M") + tz_str
        return dt.strftime("%a %-d %b %Y")
    except ValueError:
        return text


def _route_leg_cards(legs: list[dict], records: dict[str, dict]) -> str:
    cards = []
    for index, leg in enumerate(legs, 1):
        if not isinstance(leg, dict):
            continue
        minutes = _leg_minutes(leg)
        duration = _duration_label(minutes)
        price = _as_dict(leg.get("price"))
        price_line = ""
        if price.get("amount") is not None:
            price_line = (
                f'<p><b>{_esc(price.get("amount"))} {_esc(price.get("currency"))}</b>'
                f'{" · " + _esc(price.get("terms")) if price.get("terms") else ""}</p>'
            )
        source = ", ".join(_link(rid, records) for rid in _ids(leg))
        mode = str(leg.get("mode") or "transfer").lower()
        mode_cls = "badge-red" if mode in ("air", "flight") else "pill"
        cards.append(
            f'<article class="leg-card">'
            f'<div class="kicker">Leg {index}</div>'
            f'<h3>{_esc(leg.get("from"))} → {_esc(leg.get("to"))}</h3>'
            f'<p class="pills"><span class="{mode_cls}">{_esc(leg.get("mode") or "transfer")}</span>'
            f'<span class="pill">{_esc(duration)}</span>'
            f'{"<span class=badge-honey>travel day</span>" if leg.get("travel_day") else ""}</p>'
            f'<p class="meta"><b>Departs:</b> {_esc(_human_ts(leg.get("depart")))}<br>'
            f'<b>Arrives:</b> {_esc(_human_ts(leg.get("arrive")))}</p>'
            f'<p class="meta">{_esc(_human_ts(leg.get("arrival_date")))} '
            f'{_esc(leg.get("tz_offset") or "")}</p>'
            f'{price_line}'
            f'{f"<p class=meta>{source}</p>" if source else ""}'
            "</article>"
        )
    return f'<div class="leg-grid">{"".join(cards)}</div>' if cards else ""


def _leg_minutes(leg: dict) -> int | None:
    """Duration from an explicit value or from timezone-aware ISO endpoints."""
    explicit = leg.get("minutes")
    if isinstance(explicit, (int, float)) and not isinstance(explicit, bool) and explicit > 0:
        return int(round(explicit))
    depart = str(leg.get("depart") or "").strip()
    arrive = str(leg.get("arrive") or "").strip()
    if not depart or not arrive:
        return None
    try:
        start = datetime.fromisoformat(depart.replace("Z", "+00:00"))
        end = datetime.fromisoformat(arrive.replace("Z", "+00:00"))
    except ValueError:
        return None
    if start.tzinfo is None or end.tzinfo is None:
        return None
    minutes = int(round((end - start).total_seconds() / 60))
    return minutes if minutes > 0 else None


def _duration_label(minutes: int | None) -> str:
    if minutes is None:
        return "duration not recorded"
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours} h {rest} min"
    if hours:
        return f"{hours} h"
    return f"{rest} min"


def _trip_summary(skeleton: dict, alternatives: list[dict], plan: dict) -> str:
    stops = [stop for stop in _as_list(skeleton.get("stops")) if isinstance(stop, dict)]
    if not stops:
        return ""
    chosen = _as_dict(plan.get("chosen"))
    chosen_alt = next(
        (alt for alt in alternatives if str(alt.get("id")) == str(chosen.get("id"))),
        {},
    )
    total = _as_dict(_as_dict(chosen_alt.get("total")).get("price"))
    day_trips = []
    seen: set[str] = set()
    for stop in stops:
        for value in _as_list(stop.get("day_trips")):
            label = str(value).strip()
            if label and label.casefold() not in seen:
                seen.add(label.casefold())
                day_trips.append(label)
    nights = sum(int(stop.get("nights") or 0) for stop in stops)
    route = " → ".join(str(stop.get("place") or "") for stop in stops if stop.get("place"))
    total_value = (
        f'{total.get("amount")} {total.get("currency")}'
        if total.get("amount") is not None else "Total under review"
    )
    tiles = [
        (f"{nights + 1} days", f"{nights} nights"),
        (f"{len(stops)} bases", route or "route not recorded"),
        (
            f"{len(stops) + len(day_trips)} researched places",
            " · ".join(day_trips[:3]) + (" …" if len(day_trips) > 3 else ""),
        ),
        (
            total_value,
            "recommended plan total for the party",
        ),
    ]
    return (
        '<section class="trip-summary" aria-label="Trip at a glance">'
        + "".join(
            f'<div class="summary-tile"><b>{_esc(value)}</b><span>{_esc(note)}</span></div>'
            for value, note in tiles if value
        )
        + "</section>"
    )


def _pocket_stays(
    stay_groups: list[dict],
    records: dict[str, dict],
    *,
    chosen_plan_id: str = "",
    route: dict | None = None,
    full_edition_available: bool,
) -> str:
    """One decision per city for the carried field guide.

    The complete comparison stays in ``trip.html``. The pocket edition repeats the
    selected stay, its total basis, cancellation reality and direct public link so
    it remains useful offline without turning every city into a multi-page table.
    """
    ordered_stops = [
        stop for stop in _as_list(_as_dict(route).get("stops")) if isinstance(stop, dict)
    ]
    cards = []
    used: set[int] = set()
    for stop in ordered_stops:
        city = str(stop.get("place") or "")
        nights = stop.get("nights")
        group_index = next(
            (
                index for index, candidate in enumerate(stay_groups)
                if index not in used
                and isinstance(candidate, dict)
                and str(candidate.get("city") or candidate.get("place") or "").casefold()
                == city.casefold()
                and (nights is None or candidate.get("nights") == nights)
                and (
                    not str(candidate.get("plan_id") or "").strip()
                    or str(candidate.get("plan_id")) == chosen_plan_id
                )
            ),
            None,
        )
        if group_index is None:
            continue
        used.add(group_index)
        group = stay_groups[group_index]
        choice = _as_dict(group.get("choice"))
        if not choice:
            continue
        effective = _as_dict(choice.get("effective"))
        total = effective.get("total")
        currency = effective.get("currency") or group.get("currency")
        total_line = (
            f"{total} {currency}" if total is not None and currency else "total not recorded"
        )
        completeness = (
            "full total read"
            if choice.get("price_complete") is True
            else "displayed total; fee breakdown unread"
            if choice.get("price_complete") is False
            else "fee completeness not recorded"
        )
        url = _safe_url(choice.get("book_url") or choice.get("url"))
        link = f' <a href="{_esc(url)}">Open listing</a>' if url else ""
        evidence = ", ".join(_link(rid, records) for rid in _ids(choice))
        cond = choice.get("conditions") or group.get("conditions") or "2 adults · Private en-suite toilet"
        nights_num = max(1, int(group.get("nights") or 1))
        per_night = (
            f" (~{round(float(total) / nights_num)} {currency}/night)"
            if isinstance(total, (int, float)) and currency
            else ""
        )
        alt_rows = []
        for alt_item in [a for a in _as_list(group.get("alternatives") or group.get("candidates")) if isinstance(a, dict)][:2]:
            alt_eff = _as_dict(alt_item.get("effective"))
            alt_total = alt_eff.get("total") if alt_eff.get("total") is not None else alt_item.get("total")
            alt_cur = alt_eff.get("currency") or alt_item.get("currency") or currency or "EUR"
            alt_price = f"{alt_total} {alt_cur}" if alt_total is not None else "rate band"
            alt_url = _safe_url(alt_item.get("book_url") or alt_item.get("url"))
            alt_link = f' · <a href="{_esc(alt_url)}">Link</a>' if alt_url else ""
            alt_cond = alt_item.get("conditions") or cond
            alt_rows.append(
                f'<li><b>{_esc(alt_item.get("kind") or "Alternative")}:</b> {_esc(alt_item.get("name"))} '
                f'— <b>{_esc(alt_price)}</b> <span class="meta">({_esc(alt_cond)})</span>'
                + (f' <span class="meta">{_esc(alt_item.get("tradeoff") or "")}</span>' if alt_item.get("tradeoff") else "")
                + f'{alt_link}</li>'
            )
        alts_html = f'<ul class="meta" style="margin-top:6px">{"".join(alt_rows)}</ul>' if alt_rows else ""
        cards.append(
            '<article class="pocket-stay-card">'
            f'<div><h3>{_esc(group.get("city") or group.get("place"))}</h3>'
            f'<p class="meta">{_esc(_human_ts(group.get("checkin")) or "date not recorded")} → '
            f'{_esc(_human_ts(group.get("checkout")) or "date not recorded")} · '
            f'{_esc(group.get("nights") or "?")} night(s)</p>'
            f'<p class="badge-honey" style="display:inline-block;margin-top:4px">{_esc(cond)}</p></div>'
            f'<div><p><b>{_esc(choice.get("kind"))}: {_esc(choice.get("name"))}</b> · '
            f'<span class="badge-red">{_esc(total_line)}{_esc(per_night)}</span></p>'
            f'<p class="meta">{_esc(completeness)} · '
            f'{_esc(choice.get("cancellation") or "cancellation not read")}{link}</p>'
            + alts_html
            + (f'<p class="meta pocket-stay-source">{evidence}</p>' if evidence else "")
            + "</div></article>"
        )
    if not cards:
        return ""
    return (
        '<section class="pocket-stays"><h2 id="sec-stays">Places to stay, by city</h2>'
        '<p class="meta">Filtered for <b>2 adults · private en-suite toilet &amp; bathroom</b>, '
        'showing selected stays, scanned total/nightly rates, cancellation rules, and 2 alternatives per base.</p>'
        + f'<div class="pocket-stay-list">{"".join(cards)}</div></section>'
    )


def _research_coverage(plan: dict, records: dict[str, dict]) -> str:
    research = _as_dict(plan.get("research"))
    coverage = _as_dict(research.get("coverage"))
    if not coverage:
        return ""
    # One definition of the ten lanes, in tripdesk/full_comparison.py: the copy
    # that used to live here said "Availability and booking" where the gate says
    # "Availability and booking routes", and neither reader could tell.
    labels = full_comparison.COVERAGE_CATEGORIES
    cards = []
    for key, label in labels.items():
        entry = _as_dict(coverage.get(key))
        if not entry:
            continue
        status = str(entry.get("status") or "unknown")
        status_class = status if status in ("checked", "blocked", "not_applicable") else "blocked"
        gaps = [str(g) for g in _as_list(entry.get("gaps")) if str(g).strip()]
        sources = ", ".join(_link(r, records) for r in _ids(entry))
        reason = str(entry.get("why") or "")
        cards.append(
            f'<div class="coverage-item"><b>{_esc(label)}</b>'
            f'<span class="status {status_class}">{_esc(status.replace("_", " "))}</span>'
            + _prose_html(reason, "meta prose-block")
            + (f'<div class="meta">{sources}</div>' if sources else "")
            + (f'<ul class="warn">{"".join(f"<li>{_esc(g)}</li>" for g in gaps)}</ul>' if gaps else "")
            + "</div>"
        )
    providers = [p for p in _as_list(research.get("providers")) if isinstance(p, dict)]
    provider_html = ""
    if providers:
        provider_html = (
            '<h3>Providers considered</h3><div class="table-wrap">'
            '<table class="provider-table responsive-table"><tr><th>Category</th><th>Provider</th>'
            "<th>What was checked</th><th>Source</th></tr>"
            + "".join(
                f'<tr><td data-label="Category"><div class="cell-value">{_esc(p.get("category"))}</div></td>'
                f'<td data-label="Provider"><div class="cell-value">{_esc(p.get("name"))}</div></td>'
                f'<td data-label="What was checked"><div class="cell-value">'
                f'{_prose_html(p.get("what"), "prose-block")}</div></td>'
                f'<td data-label="Source"><div class="cell-value">'
                f'{", ".join(_link(r, records) for r in _ids(p))}</div></td></tr>'
                for p in providers
            )
            + "</table></div>"
        )
    notes = str(research.get("scan_notes") or "")
    note_blocks = _prose_blocks(notes)
    note_html = ""
    if note_blocks:
        note_html = (
            f'<details class="research-log" open><summary>Research log · '
            f'{len(note_blocks)} finding{"s" if len(note_blocks) != 1 else ""}</summary><ul>'
            + "".join(f'<li class="prose-block">{_esc(note)}</li>' for note in note_blocks)
            + "</ul></details>"
        )
    return (
        '<section class="research-coverage"><h2>Research coverage</h2>'
        '<p class="coverage-help meta">This page records what each research lane reached and '
        'what it did not. “Checked” means sources were read, not that every result was found; '
        'blocked lanes stay visible so a gap cannot disappear.</p>'
        + note_html
        + f'<div class="coverage-grid">{"".join(cards)}</div>{provider_html}</section>'
    )


def _customization_section(plan: dict) -> str:
    customization = _as_dict(plan.get("customization"))
    choices = [
        choice for choice in _as_list(customization.get("choices"))
        if isinstance(choice, dict)
        and str(choice.get("topic") or "").strip()
        and str(choice.get("choice") or "").strip()
    ][:12]
    if not choices:
        return ""
    cards = []
    for choice in choices:
        why = str(choice.get("why") or "").strip()
        cards.append(
            '<div class="custom-choice"><dl>'
            f'<dt>{_esc(choice.get("topic"))}</dt>'
            f'<dd>{_esc(choice.get("choice"))}'
            + (f'<p class="meta">{_esc(why)}</p>' if why else "")
            + "</dd>"
            + "</dl></div>"
        )
    return (
        '<section class="customization"><h2>Customized for this trip</h2>'
        '<p class="meta">These choices came from research followed by your answers, '
        'not from generic defaults.</p>'
        f'<div class="custom-choice-list">{"".join(cards)}</div></section>'
    )


def _dependency_section(plan: dict, records: dict[str, dict]) -> str:
    dependencies = [
        row for row in _as_list(plan.get("dependencies"))
        if isinstance(row, dict) and str(row.get("name") or "").strip()
    ][:32]
    if not dependencies:
        return ""
    cards = []
    for row in dependencies:
        status = str(row.get("status") or "needed")
        status_class = status if status in {"not_needed", "needed", "registered", "verified", "blocked"} else "needed"
        url = _safe_url(row.get("url"))
        link = f'<p class="meta"><a href="{_esc(url)}">Open official page</a></p>' if url else ""
        contact = str(row.get("contact") or "").strip()
        contact_html = f'<p class="meta"><b>Contact</b> {_esc(contact)}</p>' if contact else ""
        evidence = ", ".join(_link(rid, records) for rid in _ids(row))
        evidence_html = (
            f'<p class="meta dependency-source"><b>Sources</b> {evidence}</p>'
            if evidence else ""
        )
        cards.append(
            '<article class="dependency-card">'
            f'<span class="dependency-status {_esc(status_class)}">'
            f'{_esc(status.replace("_", " "))}</span>'
            f'<h3>{_esc(row.get("provider") or "Provider")} · {_esc(row.get("name"))}</h3>'
            f'<p class="meta"><b>{_esc(str(row.get("kind") or "need").replace("_", " ").title())}</b>'
            f' · owner: {_esc(row.get("owner") or "traveller")}</p>'
            + _prose_html(row.get("why"), "meta prose-block")
            + contact_html + link
            + f'<p><b>Next</b> {_esc(row.get("next_action") or "owner to review")}</p>'
            + evidence_html
            + "</article>"
        )
    return (
        '<section class="dependencies"><h2>Accounts, contacts &amp; registrations</h2>'
        '<p class="meta">Only dependencies identified by the research are listed. '
        'Credentials, passwords and payment details are never stored.</p>'
        f'<div class="dependency-list">{"".join(cards)}</div></section>'
    )


def _culture_section(
    plan: dict,
    records: dict[str, dict],
) -> tuple[str, dict[str, dict]]:
    """Sourced on-location notes: what to notice, why it matters and what to say."""
    guides = [
        guide for guide in _as_list(plan.get("culture_guides"))
        if isinstance(guide, dict) and str(guide.get("place") or "").strip()
    ][:50]
    by_place = {
        " ".join(str(guide.get("place") or "").split()).casefold(): guide
        for guide in guides
    }
    if not guides:
        return "", by_place
    cards = []
    for guide in guides:
        place = " ".join(str(guide.get("place") or "").split())
        kind = str(guide.get("kind") or "place").replace("_", " ")
        heading = _place_anchor(place, explicit=guide.get("url"))
        sections = []
        for label, key in (
            ("History in context", "history"),
            ("People and customs", "people_and_customs"),
            ("Daily life to notice", "daily_life"),
            ("Food, craft and local identity", "food_and_craft"),
        ):
            text = guide.get(key)
            if str(text or "").strip():
                sections.append(
                    f'<section class="culture-section"><h4>{_esc(label)}</h4>'
                    f'{_prose_html(text, "prose-block")}</section>'
                )
        small_details = [
            str(value).strip() for value in _as_list(guide.get("small_details"))
            if str(value).strip()
        ][:16]
        respect = [
            str(value).strip() for value in _as_list(guide.get("respect"))
            if str(value).strip()
        ][:12]
        talking = [
            str(value).strip() for value in _as_list(guide.get("talking_points"))
            if str(value).strip()
        ][:12]
        details_html = (
            '<h4>Small things worth noticing</h4><ul class="culture-details">'
            + "".join(f"<li>{_esc(value)}</li>" for value in small_details)
            + "</ul>"
            if small_details else ""
        )
        respect_html = (
            '<h4>Read the room</h4><ul class="culture-respect">'
            + "".join(f"<li>{_esc(value)}</li>" for value in respect)
            + "</ul>"
            if respect else ""
        )
        talking_html = (
            '<h4>Tell your girlfriend</h4><ul class="culture-talking-points">'
            + "".join(f"<li>{_esc(value)}</li>" for value in talking)
            + "</ul>"
            if talking else ""
        )
        stories = []
        for story in _as_list(guide.get("stories")):
            if not isinstance(story, dict):
                continue
            story_type = str(story.get("type") or "fact").replace("_", " ")
            stories.append(
                '<article class="culture-story">'
                f'<h4>{_esc(story.get("title"))}'
                f'<span class="culture-story-type">{_esc(story_type)}</span></h4>'
                f'{_prose_html(story.get("text"), "prose-block")}'
                f'<div class="meta">{", ".join(_link(rid, records) for rid in _ids(story))}</div>'
                "</article>"
            )
        context = f'<span class="print-context">{_esc(place)} · </span>'
        stories_html = (
            f'<h4 class="culture-story-title">{context}Stories and living memory</h4>'
            f'<div class="culture-story-list">{"".join(stories)}</div>'
            if stories else ""
        )
        phrases = []
        for phrase in _as_list(guide.get("phrases")):
            if not isinstance(phrase, dict):
                continue
            pronunciation = str(phrase.get("pronunciation") or "").strip()
            phrases.append(
                '<div class="culture-phrase culture-phrase-grid">'
                f'<div><strong>{_esc(phrase.get("phrase"))}</strong>'
                + (f'<span class="meta">{_esc(pronunciation)}</span>' if pronunciation else "")
                + "</div>"
                f'<div>{_esc(phrase.get("meaning"))}</div></div>'
            )
        phrases_html = (
            f'<h4 class="culture-phrase-title">{context}Say it here</h4>'
            f'<div class="culture-phrase-list">{"".join(phrases)}</div>'
            if phrases else ""
        )
        micro = []
        for item in _as_list(guide.get("micro_places")):
            if not isinstance(item, dict):
                continue
            micro.append(
                '<article class="culture-mini">'
                f'<h4>{_place_anchor(item.get("name"), explicit=item.get("url"))}</h4>'
                f'{_prose_html(item.get("why"), "meta prose-block")}'
                + (
                    f'<div class="meta">{", ".join(_link(rid, records) for rid in _ids(item))}</div>'
                    if _ids(item) else ""
                )
                + "</article>"
            )
        micro_html = (
            f'<h4>{context}Micro-places nearby</h4>'
            f'<div class="culture-micro-list">{"".join(micro)}</div>'
            if micro else ""
        )
        source_line = ", ".join(_link(rid, records) for rid in _ids(guide))
        cards.append(
            f'<article class="culture-guide-card" data-place="{_esc(place)}">'
            '<div class="culture-guide-head">'
            f'<h3>{heading}</h3><span class="culture-kind">{_esc(kind)}</span></div>'
            f'{_prose_html(guide.get("intro"), "prose-block")}'
            '<div class="culture-tell"><b>In sixty seconds</b>'
            f'{_prose_html(guide.get("tell_it_in_60_seconds"), "prose-block")}</div>'
            f'<div class="culture-grid">{"".join(sections)}</div>'
            + (f'<div class="culture-section">{details_html}{respect_html}{talking_html}</div>'
               if details_html or respect_html or talking_html else "")
            + stories_html + phrases_html + micro_html
            + (f'<div class="culture-source-line">Sources: {source_line}</div>' if source_line else "")
            + "</article>"
        )
    return (
        (
            '<section class="culture-guides" id="culture-guides">'
            '<h2>On location: cultural field notes</h2>'
            '<p class="meta">Short, sourced briefings for the places you will actually stand in: '
            'history, people, customs, small street-level details and something to say to each other. '
            'Small details are observation prompts; conversation points are prompts for interpretation. '
            'Legends and interpretation are labelled separately from sourced facts.</p>'
        )
        + f'<div class="culture-guide-list">{"".join(cards)}</div></section>',
        by_place,
    )


def _stay_group_html(group: dict, records: dict[str, dict]) -> str:
    """One city/date comparison, with type, terms, features and usable links."""
    candidates = [c for c in _as_list(group.get("candidates")) if isinstance(c, dict)]
    if not candidates:
        return ""
    city = str(group.get("city") or group.get("place") or "Stay")
    rows = []
    for cand in candidates:
        features = [
            "room to itself" if cand.get("private") else "shared",
            *(str(x) for x in _as_list(cand.get("included")) if str(x).strip()),
        ]
        if cand.get("kitchen"):
            features.append("kitchen")
        if cand.get("price_complete") is True:
            features.append("full total read")
        elif cand.get("price_complete") is False:
            features.append("card total only: fee breakdown unread")
        links = []
        for label, key in (("Book / search", "book_url"), ("Terms", "terms_url"), ("Source", "url")):
            safe = _safe_url(cand.get(key))
            if safe:
                links.append(f'<a href="{_esc(safe)}">{label}</a>')
        image = _as_dict(cand.get("image"))
        image_url = _safe_url(image.get("url") or image.get("source_url"))
        if image_url:
            links.append(f'<a href="{_esc(image_url)}">Photo and listing</a>')
        image_credit = str(image.get("credit") or "").strip()
        evidence = ", ".join(_link(rid, records) for rid in _as_list(cand.get("evidence")))
        rows.append(
            f'<tr><td data-label="Type"><div class="cell-value">{_esc(cand.get("kind"))}<div class="meta">'
            f'{_esc(cand.get("room_type") or cand.get("beds") or "room type not recorded")}</div></div></td>'
            f'<td data-label="Property"><div class="cell-value"><b>{_esc(cand.get("name"))}</b>'
            f'<div class="meta">{_esc(cand.get("provider") or "provider not recorded")}'
            f'{" · " + _esc(cand.get("distance")) if cand.get("distance") else ""}</div>'
            f'<div class="meta">{_esc(cand.get("cancellation") or "cancellation not read")}</div></div></td>'
            f'<td data-label="Total"><div class="cell-value">{_esc(cand.get("total"))} {_esc(group.get("currency"))}'
            f'<div class="meta">{_esc(cand.get("per_person_per_night"))} '
            f'{_esc(group.get("currency"))} pp/night</div></div></td>'
            f'<td data-label="What it has"><div class="cell-value">'
            f'{_esc(", ".join(features) or "features not read")}</div></td>'
            f'<td data-label="Links and sources"><div class="cell-value">'
            f'{" · ".join(links) or "no public link"}'
            f'{f"<div class=meta>{_esc(image_credit)}</div>" if image_credit else ""}'
            f'<div class="meta">{evidence}</div></div></td></tr>'
        )
    choice = _as_dict(group.get("choice"))
    choice_line = ""
    if choice:
        chosen = next(
            (
                cand for cand in candidates
                if str(cand.get("name") or "") == str(choice.get("name") or "")
                and str(cand.get("kind") or "") == str(choice.get("kind") or "")
            ),
            {},
        )
        chosen_url = _safe_url(chosen.get("book_url") or chosen.get("url"))
        chosen_link = (
            f' · <a href="{_esc(chosen_url)}">Open selected stay</a>'
            if chosen_url else ""
        )
        chosen_total = (
            f' · {_esc(chosen.get("total"))} {_esc(group.get("currency"))}'
            if chosen.get("total") is not None else ""
        )
        chosen_terms = str(chosen.get("cancellation") or "").strip()
        chosen_terms_html = (
            f'<div class="meta">Cancellation: {_esc(chosen_terms)}</div>'
            if chosen_terms else ""
        )
        choice_line = (
            f'<div class="stay-choice stay-verdict" data-testid="chosen-stay"><p><b>Best fit — '
            f'{_esc(choice.get("kind"))}: {_esc(choice.get("name"))}</b>'
            f'{chosen_total}{chosen_link}</p>{chosen_terms_html}'
            f'{_prose_html(group.get("why"))}</div>'
        )
    notes = "".join(
        _prose_html(note, "meta prose-block stay-note")
        for note in _as_list(group.get("notes"))
    )
    ruled_out = "".join(
        f'<div class="stay-choice stay-ruled-out"><p class="meta"><b>Ruled out: '
        f'{_esc(item.get("name"))} ({_esc(item.get("kind"))})</b></p>'
        f'{_prose_html(item.get("why"), "meta prose-block")}</div>'
        for item in _as_list(group.get("disqualified"))
        if isinstance(item, dict)
    )
    return (
        f'<section class="stay-city"><h3>{_esc(city)} · {_esc(group.get("nights"))} night(s)</h3>'
        f'<p class="meta">{_esc(group.get("checkin") or "date not recorded")} → '
        f'{_esc(group.get("checkout") or "date not recorded")} · '
        f'{_esc(group.get("party"))} traveller(s) · {_esc(group.get("currency"))} · '
        f'spread {_esc(group.get("spread"))}</p>'
        f'<div class="table-wrap"><table class="stay-table responsive-table"><tr><th>Type</th><th>Property</th>'
        f'<th>Total</th><th>What it has</th><th>Links and sources</th></tr>'
        f'{"".join(rows)}</table></div>'
        f'{choice_line}{notes}{ruled_out}</section>'
    )


def _city_gallery(
    alternatives: list[dict],
    *,
    images: dict[str, dict],
    data_dir: Path,
    stay_groups: list[dict],
    records: dict[str, dict],
    culture_by_place: dict[str, dict] | None = None,
) -> str:
    """One destination card per unique city, independent of destination or country."""
    grouped: dict[str, dict] = {}
    for plan_index, alt in enumerate(alternatives, 1):
        for city in _as_list(alt.get("cities")):
            if not isinstance(city, dict):
                continue
            name = str(city.get("name") or "").strip()
            if not name:
                continue
            item = grouped.setdefault(name, {"entries": []})
            item["entries"].append({"plan": f"Plan {chr(64 + plan_index)}", "city": city})
    cards = []
    print_activity_cards = []
    for name, item in grouped.items():
        entries = [
            {"plan": entry["plan"], "city": _as_dict(entry["city"])}
            for entry in _as_list(item.get("entries"))
            if isinstance(entry, dict)
        ]
        if not entries:
            continue
        city = entries[0]["city"]
        image = next(
            (
                _as_dict(entry["city"].get("image"))
                for entry in entries
                if _as_dict(entry["city"].get("image")).get("file")
                or _as_dict(entry["city"].get("image")).get("source_url")
            ),
            {},
        )
        visual = ""
        file_name = str(image.get("file") or "")
        record = images.get(file_name)
        if file_name and record and (data_dir / "media" / file_name).is_file():
            raw = (data_dir / "media" / file_name).read_bytes()
            mime = mimetypes.guess_type(file_name)[0] or "image/png"
            credit = " — ".join(
                str(x) for x in (record.get("title"), record.get("author"), record.get("licence")) if x
            )
            source = _safe_url(record.get("source_url") or image.get("source_url"))
            visual = (
                f'<div class="city-visual has-image"><img alt="{_esc(image.get("alt") or name)}" '
                f'src="data:{mime};base64,{base64.b64encode(raw).decode("ascii")}"></div>'
                f'<p class="meta">Photo: {_esc(credit or "credit not recorded")}'
                + (f' · <a href="{_esc(source)}">source</a>' if source else "")
                + "</p>"
            )
        else:
            source = _safe_url(image.get("source_url"))
            visual = (
                f'<div class="city-visual source-only"><span class="fallback">'
                f'{_esc(name[:2].upper())}</span></div>'
                + (
                    f'<p class="meta"><a href="{_esc(source)}">View city photo and licensing source</a></p>'
                    if source else '<p class="meta">No licensed city image recorded.</p>'
                )
            )
        known_values: list[str] = []
        seen_known: set[str] = set()
        trip_values: list[str] = []
        seen_trips: set[str] = set()
        nearby_rows: list[dict] = []
        seen_nearby: set[tuple[str, str]] = set()
        city_source_ids: list[str] = []
        seen_city_sources: set[str] = set()
        activity_rows: list[dict] = []
        seen_activities: set[tuple[str, str]] = set()
        plan_notes = []

        def common_entry_value(key: str) -> str:
            values = {
                str(entry["city"].get(key) or "").strip()
                for entry in entries
                if str(entry["city"].get(key) or "").strip()
            }
            return next(iter(values)) if len(values) == 1 else ""

        common_hook = common_entry_value("hook")
        common_best_for = common_entry_value("best_for")

        def stay_line(entry_city: dict, *, plan_label: str = "") -> str:
            nights = entry_city.get("nights")
            group = next(
                (
                    candidate
                    for candidate in stay_groups
                    if str(candidate.get("city") or candidate.get("place") or "").casefold()
                    == name.casefold()
                    and (nights is None or candidate.get("nights") == nights)
                    and candidate.get("choice")
                ),
                None,
            )
            if not group:
                return ""
            choice = _as_dict(group.get("choice"))
            total = _as_dict(choice.get("effective")).get("total")
            amount = (
                f" · {total} {group.get('currency')}"
                if total is not None and group.get("currency") else ""
            )
            completeness = (
                " · full total"
                if choice.get("price_complete") is True
                else " · displayed total; fees unread"
                if choice.get("price_complete") is False
                else ""
            )
            prefix = f"{plan_label} " if plan_label else "Stay shortlist winner: "
            url = _safe_url(choice.get("book_url") or choice.get("url"))
            link = (
                f' · <a href="{_esc(url)}">open accommodation</a>'
                if url else ""
            )
            return (
                f'<div class="meta"><b>{_esc(prefix)}</b>'
                f'{_esc(choice.get("kind"))} — {_esc(choice.get("name"))}'
                f'{_esc(amount + completeness)}{link}</div>'
            )

        for entry in entries:
            entry_city = entry["city"]
            for rid in _ids(entry_city):
                if rid not in seen_city_sources:
                    seen_city_sources.add(rid)
                    city_source_ids.append(rid)
            for value in _as_list(entry_city.get("known_for")):
                label = str(value).strip()
                if label and label.casefold() not in seen_known:
                    seen_known.add(label.casefold())
                    known_values.append(label)
            for value in _as_list(entry_city.get("day_trips")):
                label = str(value).strip()
                if label and label.casefold() not in seen_trips:
                    seen_trips.add(label.casefold())
                    trip_values.append(label)
            for nearby in _as_list(entry_city.get("nearby")):
                if not isinstance(nearby, dict):
                    continue
                signature = (
                    str(nearby.get("name") or "").strip().casefold(),
                    str(nearby.get("url") or "").strip().casefold(),
                )
                if signature[0] and signature not in seen_nearby:
                    seen_nearby.add(signature)
                    nearby_rows.append(nearby)
            for activity in _as_list(entry_city.get("activities")):
                if not isinstance(activity, dict):
                    continue
                signature = (
                    str(activity.get("name") or "").strip().casefold(),
                    str(activity.get("url") or "").strip().casefold(),
                )
                if signature not in seen_activities:
                    seen_activities.add(signature)
                    activity_rows.append(activity)
            if len(entries) > 1:
                entry_stay = stay_line(
                    entry_city, plan_label=f'{entry["plan"]} stay:'
                )
                entry_pitch = _prose_html(entry_city.get("pitch"))
                entry_hook = str(entry_city.get("hook") or "").strip()
                entry_best_for = str(entry_city.get("best_for") or "").strip()
                entry_hook_html = (
                    _prose_html(entry_hook, "city-hook")
                    if entry_hook and entry_hook != common_hook else ""
                )
                entry_best_html = (
                    _labeled_prose_html("Best for", entry_best_for, "meta prose-block")
                    if entry_best_for and entry_best_for != common_best_for else ""
                )
                plan_notes.append(
                    f'<div class="city-plan-note"><b>{_esc(entry["plan"])} · '
                    f'{_esc(entry_city.get("nights"))} night(s)</b> '
                    f'{entry_hook_html}{entry_pitch}{entry_best_html}'
                    f'{entry_stay}</div>'
                )
        known = "".join(
            f'<span class="pill">{_esc(value)}</span>'
            for value in known_values
        )
        day_trips = (
            '<p class="meta"><b>Nearby days</b></p><div class="pills">'
            + "".join(
                f'<a class="pill place-link" href="{_esc(_place_href(value, culture_by_place=culture_by_place))}">'
                f'{_esc(value)}</a>'
                for value in trip_values
            )
            + "</div>"
            if trip_values else ""
        )
        nearby_html = ""
        if nearby_rows:
            nearby_html = (
                '<div class="city-nearby"><h4>Nearby day-trip menu</h4><ul>'
                + "".join(
                    f'<li><b>{_place_anchor(nearby.get("name"), explicit=nearby.get("url"), culture_by_place=culture_by_place)}</b>'
                    f'{_prose_html(nearby.get("why"), "meta prose-block")}'
                    + (
                        f'<div class="meta"><a href="{_esc(_safe_url(nearby.get("url")))}">Open official guide</a></div>'
                        if _safe_url(nearby.get("url")) else ""
                    )
                    + f'<div class="meta">{", ".join(_link(rid, records) for rid in _ids(nearby))}</div>'
                    + "</li>"
                    for nearby in nearby_rows
                )
                + "</ul></div>"
            )
        city_sources = (
            '<p class="meta"><b>City context sources</b> · '
            + ", ".join(_link(rid, records) for rid in city_source_ids)
            + "</p>"
            if city_source_ids else ""
        )
        activities = "".join(
            f'<li><b>{_place_anchor(activity.get("name"), explicit=activity.get("url"), culture_by_place=culture_by_place)}</b>'
            f'{_prose_html(activity.get("why"), "meta prose-block")}'
            + (
                f'<div class="meta"><a href="{_esc(_safe_url(activity.get("url")))}">Open activity</a></div>'
                if _safe_url(activity.get("url")) else ""
            )
            + f'<div class="meta">{", ".join(_link(rid, records) for rid in _as_list(activity.get("evidence")))}</div>'
            + "</li>"
            for activity in activity_rows
        )
        city_stay = stay_line(city) if len(entries) == 1 else ""
        pitch_line = (
            _prose_html(city.get("pitch"))
            if len(entries) == 1 else ""
        )
        cards.append(
            f'<article class="city-card" data-city="{_esc(name)}">{visual}'
            f'<div class="city-body"><div class="city-plans">'
            f'{_esc(" + ".join(entry["plan"] for entry in entries))}</div>'
            f'<h3>{_place_anchor(name, explicit=city.get("url"), culture_by_place=culture_by_place)}'
            + (
                f' · {_esc(city.get("nights"))} night(s)'
                if len(entries) == 1 else " · route options"
            )
            + '</h3>'
            f'{_prose_html(common_hook, "city-hook") if common_hook else ""}'
            f'{pitch_line}'
            f'{_labeled_prose_html("Best for", common_best_for, "meta prose-block") if common_best_for else ""}'
            f'{day_trips}'
            f'{nearby_html}'
            f'{city_sources}'
            f'{"".join(plan_notes)}'
            f'<div class="pills">{known}</div>{city_stay}'
            f'<details><summary>Things to do and source links</summary><ul>{activities}</ul></details>'
            "</div></article>"
        )
        if activity_rows:
            print_activity_cards.append(
                f'<article class="print-activity-city" data-city="{_esc(name)}">'
                f'<div class="city-plans">{_esc(" + ".join(entry["plan"] for entry in entries))}</div>'
                f'<h3>{_place_anchor(name, explicit=city.get("url"), culture_by_place=culture_by_place)} · things to do</h3>'
                '<p class="meta">Dated activity links and evidence are repeated here so the print '
                'edition keeps the same catalogue as the expandable screen cards.</p>'
                f'<ul>{activities}</ul></article>'
            )
    if not cards:
        return ""
    if print_activity_cards:
        print_activity_cards[0] = print_activity_cards[0].replace(
            ">",
            "><h2>City activity and source index</h2>"
            '<p class="meta">Links remain clickable in the PDF and the same evidence '
            "appears in the provider tables.</p>",
            1,
        )
    return (
        '<section class="city-gallery"><h2>Cities in play</h2>'
        '<p class="meta">Each destination gets a hook, a plan-specific reason to go, known-for cues, '
        'activity links and the best-fitting stay from the city comparison.</p>'
        f'<div class="city-grid">{"".join(cards)}</div></section>'
        + (
            '<section class="print-activity-gallery">'
            f'{"".join(print_activity_cards)}</section>'
            if print_activity_cards else ""
        )
    )


def _read_json(path: Path) -> dict:
    """A workspace file that may not exist yet — `{}` when absent, `None` when unreadable.

    The two are different, and treating them as one is how a payload with no licence, a
    comparison with an unreadable file or an intake that is a list each disappear in
    silence from a page that says nothing is missing.
    """
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return None
    # A list or a string is readable and is not the object the page needs: treat it like an
    # unreadable file, because "the intake is a list" and "the intake is missing" lead a
    # person to the same repair.
    return loaded if isinstance(loaded, dict) else None


def _required_json(path: Path, what: str) -> dict:
    """A file the page cannot be built without: unreadable is a refusal, not an empty section."""
    loaded = _read_json(path)
    if loaded is None:
        raise RenderError(f"{path.name} exists but is not readable JSON — repair it or {what}")
    return loaded


def _period_for_start(value: object) -> str:
    text = str(value or "").strip()
    try:
        hour = int(text.split(":", 1)[0])
    except (TypeError, ValueError):
        return "flexible"
    if hour < 11:
        return "morning"
    if hour < 14:
        return "midday"
    if hour < 17:
        return "afternoon"
    if hour < 21:
        return "evening"
    return "night"


def _period_label(value: object) -> str:
    return {
        "morning": "Morning",
        "midday": "Midday",
        "afternoon": "Afternoon",
        "evening": "Evening",
        "night": "Night",
        "flexible": "Flexible",
    }.get(str(value or "").lower(), "Flexible")


def _ordered_items(value) -> list[dict]:
    items = [item for item in _as_list(value) if isinstance(item, dict)]
    return sorted(items, key=lambda item: (str(item.get("start") or "99:99"), str(item.get("name") or "")))


def _timeline(items: list[dict], records: dict[str, dict], context: str = "") -> str:
    groups: dict[str, list[dict]] = {}
    for item in items:
        period = str(item.get("period") or "").lower()
        if period not in {"morning", "midday", "afternoon", "evening", "night"}:
            period = _period_for_start(item.get("start"))
        groups.setdefault(period, []).append(item)
    blocks = []
    for period in ("morning", "midday", "afternoon", "evening", "night", "flexible"):
        group = groups.get(period) or []
        if not group:
            continue
        blocks.append(
            f'<div class="period-block" data-period="{_esc(period)}">'
            f'<div class="period-heading" data-context="{_esc(context)}">'
            f'{_esc(_period_label(period))}</div>'
            f'<ol class="period-items">{"".join(_item(item, records) for item in group)}</ol>'
            "</div>"
        )
    return "".join(blocks)


def _day_swaps(day: dict, records: dict[str, dict], day_number: int) -> str:
    """Render complete replacement days, not only one-slot substitutions."""
    swaps = [swap for swap in _as_list(day.get("alternate_days")) if isinstance(swap, dict)]
    cards = []
    for swap in swaps:
        items = _ordered_items(swap.get("items"))
        if not items:
            continue
        evidence = ", ".join(_link(rid, records) for rid in _ids(swap))
        cards.append(
            '<article class="day-swap-card">'
            '<div class="kicker">Whole-day swap</div>'
            f'<h3>{_esc(swap.get("title") or swap.get("place") or "Alternate day")}</h3>'
            f'<p class="meta"><b>{_esc(swap.get("place") or "Elsewhere")}</b></p>'
            + _prose_html(swap.get("summary"), "meta prose-block")
            + (
                '<div class="timeline">'
                + _timeline(items, records, f"Day {day_number} · {day.get('date')} · "
                                            f"{swap.get('place') or 'whole-day swap'}")
                + "</div>"
            )
            + (f'<div class="meta day-swap-sources">source: {evidence}</div>' if evidence else "")
            + "</article>"
        )
    if not cards:
        return ""
    return (
        '<div class="day-swaps"><div class="program-label">'
        '<h3>Swap the whole day</h3><span class="meta">complete timed alternatives</span></div>'
        f'<div class="day-swap-grid">{"".join(cards)}</div></div>'
    )


def _schedule_overview(plan: dict) -> str:
    days = [day for day in _as_list(plan.get("days")) if isinstance(day, dict)]
    if not days:
        return ""
    rows = []
    links = []
    for index, day in enumerate(days, 1):
        date = str(day.get("date") or "")
        anchor = f"day-{date}"
        links.append(
            f'<a href="#{_esc(anchor)}">Day {index} · {_esc(date[5:] if date else "?")}</a>'
        )
        balanced = _ordered_items(_as_dict(_as_dict(day.get("variants")).get("balanced")).get("items"))
        grouped: dict[str, list[str]] = {}
        for item in balanced:
            period = str(item.get("period") or "").lower()
            if period not in {"morning", "midday", "afternoon", "evening", "night"}:
                period = _period_for_start(item.get("start"))
            grouped.setdefault(period, []).append(str(item.get("name") or "Untitled"))

        def names(*periods: str) -> str:
            found = []
            for period in periods:
                found.extend(grouped.get(period) or [])
            return " · ".join(found[:2]) or "Open / rest"

        rows.append(
            f'<tr data-day="{_esc(date)}"><td data-label="Day"><div class="cell-value">'
            f'<a href="#{_esc(anchor)}"><b>Day {index}</b></a><div class="meta">{_esc(date)}</div></div></td>'
            f'<td data-label="Base"><div class="cell-value">{_esc(day.get("place"))}</div></td>'
            f'<td data-label="Morning"><div class="cell-value">{_esc(names("morning", "midday"))}</div></td>'
            f'<td data-label="Afternoon"><div class="cell-value">{_esc(names("afternoon"))}</div></td>'
            f'<td data-label="Evening / night"><div class="cell-value">{_esc(names("evening", "night"))}</div></td>'
            f'<td data-label="Pace"><div class="cell-value">{_esc(day.get("day_type") or "balanced")}'
            f'<div class="meta">ends by {_esc(day.get("hard_end") or "not set")}</div></div></td></tr>'
        )
    return (
        '<section class="schedule-overview-section"><h2>Holiday programme at a glance</h2>'
        '<p class="meta">Every day keeps a visible morning-to-night shape. Open a day to see '
        'times, durations, effort, booking state and alternate choices.</p>'
        f'<nav class="day-jump" aria-label="Jump to a day">{"".join(links)}</nav>'
        '<div class="table-wrap"><table class="schedule-overview responsive-table">'
        '<tr><th>Day</th><th>Base</th><th>Morning</th><th>Afternoon</th>'
        f'<th>Evening / night</th><th>Pace</th></tr>{"".join(rows)}</table></div></section>'
    )


def _item(item: dict, records: dict[str, dict]) -> str:
    bits = []
    if item.get("start"):
        bits.append(_esc(item["start"]))
    if item.get("minutes"):
        bits.append(f'{_esc(item["minutes"])} min')
    cost = _as_dict(item.get("cost"))
    if cost.get("amount") is not None:
        # output-format §7: no number without the day it was read — and the day is the one
        # the cited record carries, not the plan's own copy of it, which nothing checks and
        # which printed `read 1999-01-01` beside a record read today.
        written = _date_of(item, records) or str(cost.get("as_of") or "")[:10]
        read = f" (read {_esc(written)})" if written else ""
        # A number with no currency is not a price: say so rather than printing a bare
        # figure the gate has already refused.
        money = f'{cost.get("amount")} {cost.get("currency") or "(no currency recorded)"}'
        bits.append(f"{_esc(money)}{read}".strip())
    address = f' — {_esc(item["address"])}' if item.get("address") else ""
    # "the opening times verified, with the day they were read": the field was required by
    # the output contract and read by nothing, so a venue's hours never reached the card.
    hours = _esc(item.get("hours")) if item.get("hours") else ""
    hours_html = f'<div class="meta">hours: {hours}</div>' if hours else ""
    # Coordinates sit with the stop they belong to, and only when the plan really has
    # them: the card is read at a venue with no signal, where a wrong pin is worse than
    # none. `render_route_svg` stays schematic and invents nothing either.
    spot = item.get("coordinates") if isinstance(item.get("coordinates"), dict) else None
    where = ""
    if spot and spot.get("lat") is not None and spot.get("lon") is not None:
        where = f'<div class="meta">{_esc(spot.get("lat"))}, {_esc(spot.get("lon"))}</div>'
    flags = f' <span class="warn">{LABEL_UNVERIFIED}</span>' if item.get("unverified") else ""
    period = str(item.get("period") or "").lower()
    if period not in {"morning", "midday", "afternoon", "evening", "night"}:
        period = _period_for_start(item.get("start"))
    chips = [f'<span class="effort-chip">{_esc(_period_label(period))}</span>']
    if item.get("local") is True:
        chips.append('<span class="effort-chip">Local experience</span>')
    effort = _as_dict(item.get("effort"))
    if effort:
        effort_bits = [
            str(effort.get("level") or "").strip(),
            f'{effort.get("ascent_m")} m ascent' if effort.get("ascent_m") is not None else "",
            f'{effort.get("gradient_percent")}% grade' if effort.get("gradient_percent") is not None else "",
            str(effort.get("surface") or "").strip(),
        ]
        chips.append(
            f'<span class="effort-chip">{_esc(" · ".join(bit for bit in effort_bits if bit))}</span>'
        )
    scheduling = _esc(item.get("scheduling")) if item.get("scheduling") else ""
    scheduling_html = f'<div class="meta">scheduling: {scheduling}</div>' if scheduling else ""
    alternatives = [alt for alt in _as_list(item.get("alternatives")) if isinstance(alt, dict)]
    alternatives_html = ""
    if alternatives:
        rows = []
        for alternative in alternatives:
            alt_bits = []
            if alternative.get("start"):
                alt_bits.append(str(alternative.get("start")))
            if alternative.get("minutes"):
                alt_bits.append(f'{alternative.get("minutes")} min')
            alt_url = _safe_url(alternative.get("url"))
            links = ", ".join(_link(rid, records) for rid in _ids(alternative))
            alt_href = (
                alt_url
                or next(iter(_entry_links(alternative, records)), "")
                or _map_url(alternative.get("name"))
            )
            rows.append(
                f'<li><b>{_place_anchor(alternative.get("name"), explicit=alt_href)}</b>'
                + (f' · {_esc(" · ".join(alt_bits))}' if alt_bits else "")
                + _prose_html(alternative.get("why"), "meta prose-block")
                + (f'<div class="meta"><a href="{_esc(alt_url)}">Open alternate</a></div>' if alt_url else "")
                + (f'<div class="meta">{links}</div>' if links else "")
                + "</li>"
            )
        alternatives_html = (
            '<div class="alternative-list"><b>Alternative for this slot</b><ul>'
            f'{"".join(rows)}</ul></div>'
        )
    # A booking written as prose ("call Casa Kyoto on the day, in Japanese") is a plausible
    # authoring shape, and it took the whole artifact down with
    # `'str' object has no attribute 'items'`.
    raw_booking = item.get("booking")
    booking = raw_booking if isinstance(raw_booking, dict) else ({"note": str(raw_booking)} if raw_booking else {})
    # The key is attacker-influenced too: a booking dict from a page or a writer can put
    # a tag in the key, and escaping only the value left `<script>` alive in the artifact.
    booking_labels = {
        "route": "Route",
        "language": "Language",
        "no_show": "No-show",
        "note": "Note",
    }
    booking_html = ""
    if booking:
        rows = "".join(
            f"<div><b>{_esc(booking_labels.get(str(key), str(key).replace('_', ' ')))}</b>"
            f"<span>{_esc(value)}</span></div>"
            for key, value in booking.items() if value
        )
        if rows:
            booking_html = f'<div class="booking-facts">{rows}</div>'
    evidence = ", ".join(_link(rid, records) for rid in _ids(item))
    item_href = (
        _safe_url(item.get("url"))
        or next(iter(_entry_links(item, records)), "")
        or _map_url(item.get("name"))
    )
    return (
        f'<li><b>{_place_anchor(item.get("name"), explicit=item_href)}</b>{address}{flags}'
        f'<div class="pills">{"".join(chips)}</div>'
        f'{hours_html}'
        f'{where}'
        f'<div class="meta">{" · ".join(bits)}</div>'
        f'{scheduling_html}'
        + booking_html
        + alternatives_html
        + (f'<div class="meta item-source">source: {evidence}</div>' if evidence else "")
        + "</li>"
    )


def render(
    slug: str,
    *,
    declared: list[str] | None = None,
    edition: str = "full",
    _approval_verified: bool = False,
) -> dict:
    if edition not in EDITIONS:
        raise RenderError(
            f"unknown edition {edition!r}; choose one of {', '.join(EDITIONS)}")
    pocket = edition in {"pocket", "culture"}
    culture_only = edition == "culture"
    if edition == "full" and not _approval_verified:
        problem = workspace.final_approval_problem(slug)
        if problem:
            raise RenderError(problem)
    base = workspace.dir_for(slug)
    if not (base / "request.json").is_file():
        # Writing the page would otherwise fail later and less clearly: the artifact's
        # first line is the destination and the dates, and there is nowhere to put it.
        raise RenderError(
            f"no trip workspace for {slug!r} — "
            f"`trip.py init {slug} --file <request.json>` creates one"
        )
    if not _read_json(base / "request.json"):
        # The file is there and cannot be read as an intake: `check` refuses this workspace,
        # and the renderer used to publish a page for it — an artifact whose header read
        # "from · window → · 0 travellers · budget ()".
        raise RenderError(
            "request.json exists but is not a readable intake — check refuses this workspace, "
            "so there is nothing to render")
    data = workspace.load(slug)
    full_edition_available = (
        (base / "trip.html").is_file()
        and not workspace.final_approval_problem(slug)
    )
    culture_edition_available = (base / "trip-culture.html").is_file()
    # `or {}` keeps a non-empty list or string, so a single wrong-typed top-level value used
    # to reach the first `.get()` and end the render in a traceback. Everything the page
    # reads is coerced here; the gate names the type it should have been.
    request = _as_dict(data["request"])
    profile = _as_dict(data["profile"])
    skeleton = _as_dict(data["skeleton"])
    options = _as_dict(data["options"])
    plan = _as_dict(data["plan"])
    # First record wins for an id: the appendix used to keep the last, so a duplicated id
    # pointed the plan's citations at a claim that was not the one it was composed from.
    records: dict[str, dict] = {}
    for record in data["evidence"].all():
        records.setdefault(record["id"], record)
    culture_html, culture_by_place = _culture_section(plan, records)

    parties = request.get("party") if isinstance(request.get("party"), list) else []
    budget_request = _as_dict(request.get("budget"))
    budget_line = (
        "budget to be chosen from the researched price bands"
        if (
            budget_request.get("basis") == "research_first"
            and budget_request.get("amount") in (None, "")
        )
        else (
            f'budget {_esc(budget_request.get("amount"))} '
            f'{_esc(budget_request.get("currency"))} '
            f'({_esc(budget_request.get("basis"))})'
        )
    )
    date_line = (
        f'{_esc(request.get("date_start"))} → {_esc(request.get("date_end"))}'
        if request.get("date_kind") == "fixed"
        else f'window {_esc(request.get("window_earliest"))} → {_esc(request.get("window_latest"))}'
    )

    out: list[str] = []
    programme_days = len(_as_list(plan.get("days")))
    hotel_nights = sum(
        int(stop.get("nights") or 0)
        for stop in _as_list(skeleton.get("stops"))
        if isinstance(stop, dict)
    )
    dest_title = _format_destination(request.get("destination"), slug)
    out.append(
        f'<h1>{_esc(dest_title)}</h1>'
        f'<p class="meta culture-page-meta">from {_esc(request.get("departure"))} · {date_line} · '
        # A party the intake did not record as a list is not zero travellers: the page says
        # so and the gate's banner above gives the reason.
        f'{(str(len(parties)) + " traveller" + ("" if len(parties) == 1 else "s")) if parties else "party not recorded"} · '
        f'{budget_line}</p>'
    )
    if pocket and not culture_only:
        route_stops = [
            stop for stop in _as_list(skeleton.get("stops")) if isinstance(stop, dict)
        ]
        route_line = " → ".join(
            f'{_place_anchor(stop.get("place"), explicit=stop.get("url"), culture_by_place=culture_by_place)} '
            f'{stop.get("nights")}n'
            for stop in route_stops
            if stop.get("place")
        )
        out.append(
            '<section class="pocket-intro">'
            '<h2>Pocket field guide</h2>'
            '<p>Carry this version for the route, stay decisions, day-by-day '
            'programme, booking essentials, compact alternatives and cultural quick '
            "cards. Full alternatives and evidence claims stay in "
            + _full_edition_marker(full_edition_available)
            + ".</p>"
            + (
                f'<p class="meta">{programme_days} ground-programme days after the '
                f'overnight outbound · {hotel_nights} hotel nights.</p>'
                if programme_days and hotel_nights else ""
            )
            + (f'<p><b>Route</b> — {route_line}</p>' if route_line else "")
            + (
                '<p class="pocket-nav">'
                + (
                    '<a href="#culture-guides">Jump to cultural quick cards</a>'
                    if culture_html else ""
                )
                + (
                    '<a href="trip-culture.html">Open the full culture guide</a>'
                    if culture_edition_available else ""
                )
                + '</p>'
                if culture_html else ""
            )
            + '</section>'
        )
    elif culture_only:
        out.append(
            '<section class="culture-cover">'
            '<h2>On-location cultural field guide</h2>'
            '<p>History, people, customs, small street-level details, local stories, '
            'respect notes and practical phrases for the selected cities and day trips. '
            'This is the rich reading edition; the compact trip guide keeps the same '
            'route and programme without this long cultural detail.</p>'
            + (
                f'<p class="meta">{programme_days} ground-programme days after the '
                f'overnight outbound · {hotel_nights} hotel nights.</p>'
                if programme_days and hotel_nights else ""
            )
            + '<p class="pocket-nav"><a href="trip-pocket.html">'
            'Return to the compact trip guide</a></p>'
            '</section>'
        )
    summary = _trip_summary(
        skeleton,
        [alt for alt in _as_list(options.get("alternatives")) if isinstance(alt, dict)],
        plan,
    )
    if not culture_only:
        dest_label = _esc(request.get("destination") or "Trip")
        if isinstance(request.get("destination"), dict):
            d = request["destination"]
            dest_label = _esc(f"{d.get('secondary', '')} → {d.get('primary', '')}".strip(" →"))
        hero_banner = (
            '<div class="cover-hero">'
            '<div class="cover-hero-kicker">Field Guide &amp; Itinerary</div>'
            f'<div class="cover-hero-title">{dest_label}</div>'
            '<p class="cover-hero-sub">GPS Terrain Map · Daily &amp; Weekly Programme · Landmarks &amp; Workshops · Alternatives · Costs</p>'
            '</div>'
        )
        toc_items = [
            ("#sec-summary", "01", "Trip Overview & Brief"),
            ("#sec-map", "02", "GPS Terrain Map & Bases"),
            ("#sec-legs", "03", "Flights, Trains & Transfers"),
            ("#sec-programme", "04", "Daily & Weekly Programme"),
            ("#sec-stays", "05", "Places to Stay"),
            ("#sec-budget", "06", "Budget & Costs"),
        ]
        toc_html = "".join(
            f'<a class="toc-item" href="{href}"><b>{num}</b><span>{label}</span></a>'
            for href, num, label in toc_items
        )
        out.append(
            '<section class="cover-page" id="sec-intro">'
            f'{hero_banner}'
            '<p class="meta"><b>How to read this guide:</b> Each day includes timed slots, short activity descriptions, '
            'verified landmarks/workshops, and concrete alternatives.</p>'
            '<div class="legend-row">'
            '<span class="badge-red">Critical time / flight / timed booking</span>'
            '<span class="badge-honey">Travel day / tip / alternative swap</span>'
            '<span class="pill">Confirmed rail / standard slot</span>'
            '</div>'
            f'<div class="toc-grid">{toc_html}</div>'
            '</section>'
        )
    if summary:
        out.append(f'<div id="sec-summary">{summary}</div>')
    customization = _customization_section(plan)
    if customization:
        out.append(customization)
    dependencies = _dependency_section(plan, records)
    if dependencies:
        out.append(dependencies)
    chosen_plan_id = str(_as_dict(plan.get("chosen")).get("id") or "")
    chosen_total = next(
        (
            _as_dict(_as_dict(alt.get("total")).get("price")).get("amount")
            for alt in [a for a in _as_list(options.get("alternatives")) if isinstance(a, dict)]
            if str(alt.get("id") or "") == chosen_plan_id
        ),
        None,
    )
    ceiling = budget_request.get("amount")
    if (
        isinstance(chosen_total, (int, float))
        and not isinstance(chosen_total, bool)
        and isinstance(ceiling, (int, float))
        and not isinstance(ceiling, bool)
        and chosen_total > ceiling
    ):
        out.append(
            f'<p class="warn"><b>Budget gap</b> — the selected planning total is '
            f'{_esc(f"{chosen_total - ceiling:.2f}")} '
            f'{_esc(budget_request.get("currency") or "")} above the '
            f'{_esc(budget_request.get("currency") or "")} {_esc(f"{ceiling:.2f}")} '
            'ceiling. The live fare and ticket gates must close before treating this as final.</p>'
        )
    brief = _travel_brief(request)
    if brief:
        out.append(brief)

    unknown_categories = [name for name, item in _as_dict(profile.get("categories")).items()
                          if str(_as_dict(item).get("value", "")).lower() == "unknown"]
    if unknown_categories:
        out.append(f'<p class="warn">Could not confirm: {_esc(", ".join(sorted(unknown_categories)))}</p>')

    # The degradation labels, derived from the workspace rather than declared: the docs say
    # these may never be silent, and nothing in the engine could see them before. Each is a
    # fact about the files — no page driven, a page classified without a model, an earlier
    # run stopped at its limit — and each is printed at the top and written to render.json.
    cards = sorted((data["dir"] / "cards").glob("*.json")) if (data["dir"] / "cards").is_dir() else []
    # Two of the three labels are derived from files, because the files prove them:
    # `heuristic-only` from a card's own trust, `partial` from a PARTIAL.md. The third —
    # `browser-unavailable` — is a fact about the host (is Ego Lite installed and
    # connected?), not about the workspace, so it is *declared* by the agent that knows
    # (`render --degradation browser-unavailable`) rather than inferred. An inference from
    # "no card was built" would have printed "no page was driven" over a plan whose pages
    # were read through the browser lane without the pipeline — a false claim on the page.
    DECLARED_GLOSS = {
        "browser-unavailable": "browser-unavailable — Ego Lite is not installed or not connected: "
                               "keyless sources and price cards only",
        "heuristic-only": "heuristic-only — content classification ran without a local model",
        "partial": "partial — a destination or a source the routes could not reach",
    }
    degradation: list[str] = [DECLARED_GLOSS.get(label, label) for label in (declared or [])]
    heuristic_only = 0
    for path in cards:
        card = _read_json(path)
        if _as_dict(card).get("trust") == "heuristic-only":
            heuristic_only += 1
    if heuristic_only:
        degradation.append(f"heuristic-only — {heuristic_only} page(s) were classified without "
                           "a local model, so the content classification is weaker")
    if not cards:
        # A fact, not a label: the plan carries no quarantined page, so its claims come from
        # keyless reads, the owner's own reads or the agent's own records.
        degradation.append("no page in this plan went through the quarantine pipeline — its "
                           "claims are keyless reads, the owner's reads and the agent's records")
    if (data["dir"] / "PARTIAL.md").is_file():
        degradation.append("partial — an earlier run stopped at its wall-clock limit; read "
                           "PARTIAL.md for the stages it did not reach")
    for label in degradation:
        out.append(f'<p class="warn">{_esc(label)}</p>')

    # The page is what gets opened, and `render` used to publish a plan the gate refuses —
    # a missing variant simply absent, no notice anywhere. The verdict travels with it now:
    # a refused plan is still rendered (a partial page is useful) and says so at the top.
    verdict = workspace.check(slug)
    if not verdict["ok"]:
        errors = verdict["errors"]
        out.append(f'<p class="warn">This plan does not pass its own gate — {len(errors)} '
                   f'problem(s). It is published because it is still the best available record, '
                   f'not because it is finished.</p><ul>'
                   + "".join(f'<li class="warn">{_esc(e)}</li>' for e in errors[:12])
                   + (f'<li class="warn">… and {len(errors) - 12} more</li>' if len(errors) > 12 else "")
                   + "</ul>")

    comparison = _as_dict(options.get("comparison"))
    alternatives = [a for a in _as_list(options.get("alternatives")) if isinstance(a, dict)]
    chosen = _as_dict(plan.get("chosen"))
    if not pocket and comparison.get("mode") == "full_routes" and alternatives:
        out.append(_decision_board(
            alternatives,
            records,
            chosen,
            skeleton,
            culture_by_place,
        ))
    stay_preview = _read_json(data["dir"] / "stays.json")
    stay_preview_groups = (
        stay_preview.get("stays")
        if isinstance(stay_preview, dict) and isinstance(stay_preview.get("stays"), list)
        else stay_preview.get("groups")
        if isinstance(stay_preview, dict) and isinstance(stay_preview.get("groups"), list)
        else None
    )
    stay_groups_preview = (
        [group for group in stay_preview_groups if isinstance(group, dict)]
        if stay_preview is not None and stay_preview_groups is not None else []
    )
    if not pocket:
        out.append(_city_gallery(
            alternatives,
            images=media.licensed_images(paths.data_dir(), slug),
            data_dir=data["dir"],
            stay_groups=stay_groups_preview,
            records=records,
            culture_by_place=culture_by_place,
        ))
        out.append(_research_coverage(plan, records))

    out.append('<h2 id="sec-map">Selected route in detail</h2>')
    # No `_esc` here: `route_svg` escapes its own caption, and escaping twice printed
    # `A&amp;B &quot;x&quot;` for a destination named `A&B "x"`.
    out.append(f"<figure>{route_svg(skeleton, title=dest_title)}</figure>")
    skeleton_stops = route_stops_with_date_windows(skeleton)
    if skeleton_stops:
        out.append(
            '<details class="card"><summary><b>City-by-city route details &amp; day trips</b></summary>'
            '<p class="meta">Each base shows its date window, theme and researched day trips; '
            'the map above stays schematic and never invents a travel time.</p>'
            + _route_stop_cards(
                skeleton_stops,
                culture_by_place=culture_by_place,
            )
            + "</details>"
        )
    if _as_list(plan.get("legs")):
        legs = [leg for leg in _as_list(plan.get("legs")) if isinstance(leg, dict)]
        out.append(
            '<h3 id="sec-legs">How the route connects</h3>'
            + _route_leg_cards(legs, records)
        )
    car_segments = [c for c in _as_list(plan.get("car_rental")) if isinstance(c, dict)]
    if isinstance(plan.get("car_rental"), dict):
        car_segments = [plan["car_rental"]]
    if car_segments:
        car_cards = []
        for seg in car_segments:
            seg_url = _safe_url(seg.get("url"))
            seg_link = f' · <a href="{_esc(seg_url)}">Rental search</a>' if seg_url else ""
            waypoints = " → ".join(str(w) for w in _as_list(seg.get("waypoints")) if w)
            car_cards.append(
                '<article class="card">'
                f'<p><span class="badge-honey">Strategic Car Rental</span> '
                f'<b>{_esc(seg.get("title") or seg.get("route") or "Scenic driving segment")}</b></p>'
                f'<p class="meta"><b>Pickup → Drop-off:</b> {_esc(seg.get("pickup"))} → {_esc(seg.get("dropoff"))} · '
                f'{_esc(_human_ts(seg.get("start")))} → {_esc(_human_ts(seg.get("end")))}</p>'
                + (f'<p class="meta"><b>Scenic route:</b> {_esc(waypoints)}</p>' if waypoints else "")
                + f'<p class="meta"><b>Vehicle &amp; Cost:</b> {_esc(seg.get("vehicle") or "Compact automatic")} · '
                f'<span class="badge-red">{_esc(seg.get("cost") or "EUR/JPY band")}</span></p>'
                f'<p class="meta"><b>Driving Requirements:</b> {_esc(seg.get("requirements") or "1949 Geneva IDP + physical licence + passport + ETC card")}{seg_link}</p>'
                + (f'<p>{_esc(seg.get("why"))}</p>' if seg.get("why") else "")
                + "</article>"
            )
        out.append("<h3>Strategic Car-Rental &amp; Scenic Drive Segment</h3>" + "".join(car_cards))
    countdown = [c for c in _as_list(plan.get("booking_countdown")) if isinstance(c, dict)]
    if countdown:
        cd_rows = "".join(
            f'<tr><td><span class="badge-red">{_esc(row.get("window"))}</span></td>'
            f'<td><b>{_esc(row.get("item"))}</b></td>'
            f'<td>{_esc(row.get("action"))}</td></tr>'
            for row in countdown
        )
        out.append(
            "<h3>Pre-Departure Booking Countdown &amp; Digital Handshake</h3>"
            '<div class="table-wrap"><table>'
            '<tr><th>Trigger</th><th>Booking / Setup</th><th>Critical Rule &amp; Action</th></tr>'
            f"{cd_rows}</table></div>"
        )
    out.append(f'<div id="sec-programme">{_schedule_overview(plan)}</div>')

    images = media.licensed_images(paths.data_dir(), slug)
    missing_media = media.missing_images(paths.data_dir(), slug)
    if not pocket and images:
        out.append('<section class="image-gallery"><h2>Images</h2>')
        for name, record in sorted(images.items()):
            raw = (data["dir"] / "media" / name).read_bytes()
            mime = mimetypes.guess_type(name)[0] or "image/png"
            credit = " — ".join(x for x in (record.get("title"), record.get("author"), record.get("licence")) if x)
            source = _safe_url(record.get("source_url"))
            source_html = (f' · <a href="{_esc(source)}">source</a>' if source
                           else f' · source: {_esc(record.get("source_url") or "not recorded")}')
            out.append(
                f'<figure><img alt="{_esc(record.get("title") or name)}" '
                f'src="data:{mime};base64,{base64.b64encode(raw).decode("ascii")}" style="max-width:100%">'
                f'<figcaption class="meta">{_esc(credit)}{source_html} · '
                f'read {_esc(str(record.get("retrieved_at"))[:10])}</figcaption></figure>'
            )
        out.append("</section>")
    if not pocket and missing_media:
        # An image that was recorded and is no longer there keeps its credit on the page:
        # the promise was made, and dropping it silently is how a licence disappears.
        out.append("<h2>Images recorded, not shown</h2>")
        for entry in missing_media:
            credit = " — ".join(x for x in (entry.get("title"), entry.get("author"), entry.get("licence")) if x)
            out.append(f'<p class="meta">{_esc(entry.get("file"))} — {_esc(credit or "no credit recorded")} · '
                       f'the file is not in media/ any more, so the plan does not show it</p>')
    unlicensed = media.unlicensed_images(paths.data_dir(), slug)
    if not pocket and unlicensed:
        # An image whose file is present but whose licence is not recorded is not inlined —
        # and that used to happen in silence, so a credited picture simply was not there.
        if not missing_media:
            out.append("<h2>Images recorded, not shown</h2>")
        for entry in unlicensed:
            out.append(f'<p class="meta">{_esc(entry.get("file"))} — the recorded line states no '
                       f'licence, so it is not published; record one with `trip.py media`</p>')

    if not pocket and options.get("alternatives"):
        out.append("<h2>Options compared</h2>")
        rows = []
        for alt in [a for a in _as_list(options.get("alternatives")) if isinstance(a, dict)]:
            if not isinstance(alt, dict):
                continue
            total = _as_dict(_as_dict(alt.get("total")).get("price"))
            included = ", ".join(str(x) for x in _as_list(total.get("total_included")))
            as_of = _date_of(_as_dict(alt.get("total")), records) or str(total.get("as_of") or "")[:10]
            source_ids = _ids(alt)
            source_links = [_link(rid, records) for rid in source_ids[:6]]
            remaining = len(source_ids) - len(source_links)
            source_cell = ", ".join(source_links)
            if remaining:
                source_cell += (
                    f'<div class="meta">+{remaining} more in Sources &amp; evidence</div>'
                )
            rows.append(
                f'<tr><td data-label="Option"><div class="cell-value">'
                f'{_prose_html(alt.get("summary"), "prose-block")}</div></td>'
                f'<td data-label="Total"><div class="cell-value">'
                f'{_esc(total.get("amount"))} {_esc(total.get("currency"))}'
                f'<div class="meta">as of {_esc(as_of or "no read date")}</div></div></td>'
                f'<td data-label="Terms"><div class="cell-value">{_esc(total.get("terms"))}'
                f'<div class="meta">{_esc(included)}</div></div></td>'
                f'<td data-label="Sources"><div class="cell-value">{source_cell}</div></td></tr>'
            )
        out.append(
            '<div class="table-wrap"><table class="options-table responsive-table">'
            f'<tr><th>Option</th><th>Total</th><th>Terms</th><th>Sources</th></tr>'
            f'{"".join(rows)}</table></div>'
        )

    # Somewhere to sleep was compared across kinds, so the delivered plan carries the
    # comparison rather than only the number it settled on: a private room against a
    # dorm bed against a hotel room is the decision a traveller actually makes.
    stays = _read_json(data["dir"] / "stays.json")
    if stays is None:
        # A truncated comparison used to remove the whole section in silence, leaving a plan
        # that looked cheaper for having lost its alternatives.
        raise RenderError(
            "stays.json exists but is not readable JSON — repair it or re-run `trip.py stay`")
    stay_groups = (
        stays.get("stays")
        if isinstance(stays.get("stays"), list)
        else stays.get("groups")
        if isinstance(stays.get("groups"), list)
        else None
    )
    if stay_groups and pocket:
        chosen_alt = next(
            (alt for alt in alternatives if str(alt.get("id")) == str(chosen.get("id"))),
            {},
        )
        out.append(_pocket_stays(
            stay_groups,
            records,
            chosen_plan_id=str(chosen.get("id") or ""),
            route=_as_dict(chosen_alt.get("route")) or skeleton,
            full_edition_available=full_edition_available,
        ))
    if stay_groups and not pocket:
        if not isinstance(stay_groups, list) or not all(isinstance(group, dict) for group in stay_groups):
            raise RenderError(
                "stays.json is not a city comparison list — repair it or re-run `trip.py stay`")
        out.append('<section class="stay-section">')
        out.append('<h2 id="sec-stays">Places to stay, by city</h2>')
        out.append(
            '<p class="meta">Every type is put on the same total-for-this-stay footing. '
            'The cheapest is not automatically the best: the tradeoffs and links stay beside it.</p>'
        )
        for group in stay_groups:
            rendered = _stay_group_html(group, records)
            if rendered:
                out.append(rendered)
        out.append("</section>")
    candidates = stays.get("candidates")
    if candidates and not (isinstance(candidates, list) and all(isinstance(c, dict) for c in candidates)):
        raise RenderError(
            "stays.json is not a candidate list — repair it or re-run `trip.py stay`")
    if candidates and not pocket:
        out.append("<h2>Where to sleep</h2>")
        nights, party = _esc(stays.get("nights")), _esc(stays.get("party"))
        out.append(f'<p class="meta">{nights} night(s) for {party} · '
                   f'{_esc(stays.get("currency"))} · compared on {_esc(stays.get("as_of"))}</p>')
        rows = []
        for cand in [c for c in _as_list(stays.get("candidates")) if isinstance(c, dict)]:
            # The same words the reference uses: the flag is about the room, not the kind.
            has = ["room to itself" if cand.get("private") else "shared room"]
            if cand.get("kitchen"):
                has.append("kitchen")
            image = _as_dict(cand.get("image"))
            image_url = _safe_url(image.get("url") or image.get("source_url"))
            image_link = (
                f'<a href="{_esc(image_url)}">Photo and listing</a>'
                if image_url else ""
            )
            image_credit = str(image.get("credit") or "").strip()
            rows.append(
                f'<tr><td data-label="Kind"><div class="cell-value">'
                f'{_esc(cand.get("kind"))}</div></td>'
                f'<td data-label="Stay"><div class="cell-value">{_esc(cand.get("name"))}'
                f'<div class="meta">{_esc(cand.get("cancellation") or "terms not read")}</div></div></td>'
                f'<td data-label="Total for the stay"><div class="cell-value">'
                f'{_esc(cand.get("total"))} {_esc(stays.get("currency"))}'
                f'<div class="meta">{_esc(cand.get("per_person_per_night"))} {_esc(stays.get("currency"))}'
                f' per person per night</div></div></td>'
                f'<td data-label="What it has"><div class="cell-value">'
                f'{_esc(", ".join(has))}</div></td>'
                f'<td data-label="Sources"><div class="cell-value">'
                f'{image_link + (" · " if image_link and _as_list(cand.get("evidence")) else "")}'
                f'{", ".join(_link(r, records) for r in (cand.get("evidence") or [])) or ("" if image_link else "—")}'
                f'{f"<div class=meta>{_esc(image_credit)}</div>" if image_credit else ""}'
                f'</div></td></tr>'
            )
        out.append(
            '<div class="table-wrap"><table class="stay-table responsive-table">'
            '<tr><th>Kind</th><th>Stay</th><th>Total for the stay</th><th>What it has</th>'
            f'<th>Sources</th></tr>{"".join(rows)}</table></div>'
        )
        choice = stays.get("choice") or {}
        if choice:
            chosen = next(
                (
                    cand for cand in candidates
                    if str(cand.get("name") or "") == str(choice.get("name") or "")
                    and str(cand.get("kind") or "") == str(choice.get("kind") or "")
                ),
                {},
            )
            chosen_url = _safe_url(chosen.get("book_url") or chosen.get("url"))
            chosen_link = (
                f' · <a href="{_esc(chosen_url)}">Open selected stay</a>'
                if chosen_url else ""
            )
            chosen_total = (
                f' · {_esc(chosen.get("total"))} {_esc(stays.get("currency"))}'
                if chosen.get("total") is not None else ""
            )
            chosen_terms = str(chosen.get("cancellation") or "").strip()
            out.append(
                f'<div class="stay-choice stay-verdict" data-testid="chosen-stay"><p><b>'
                f'{_esc(choice.get("kind"))} — {_esc(choice.get("name"))}</b>'
                f'{chosen_total}{chosen_link}</p>'
                f'{f"<div class=meta>Cancellation: {_esc(chosen_terms)}</div>" if chosen_terms else ""}'
                f'{_prose_html(stays.get("why"))}</div>'
            )
        for note in _as_list(stays.get("notes")):
            out.append(_prose_html(note, "meta prose-block stay-note"))
        for gone in [g for g in _as_list(stays.get("disqualified")) if isinstance(g, dict)]:
            out.append(
                f'<div class="stay-choice stay-ruled-out"><p class="meta"><b>Ruled out: '
                f'{_esc(gone.get("name"))} ({_esc(gone.get("kind"))})</b></p>'
                f'{_prose_html(gone.get("why"), "meta prose-block")}</div>'
            )
        if not choice:
            out.append('<p class="meta">nothing satisfied the stated preferences — no stay is chosen</p>')

    # The profile's emergency numbers belong on the card itself: the card is what gets
    # carried to a venue with no signal, and the appendix is not where anyone looks then.
    emergency = _as_dict(_as_dict(profile.get("categories")).get("emergency_numbers")).get("value")
    rich_schedule = plan.get("schedule_schema") == 2
    for day_number, day in enumerate(_as_list(plan.get("days")), 1):
        if not isinstance(day, dict):
            continue
        alternate = _as_dict(day.get("weather_alternate"))
        swap = alternate.get("swaps_with")
        day_id = f'day-{day.get("date")}'
        title = str(day.get("title") or day.get("place") or "Trip day")
        summary = str(day.get("summary") or "")
        note = f'If the weather turns: swap with {swap}' if swap else "Indoor day: the weather does not change it"
        weather_reason = str(alternate.get("reason") or "").rstrip(". ")
        facts = [
            f'{day_number} of {len(_as_list(plan.get("days")))}',
            str(day.get("place") or "Base not recorded"),
            str(day.get("day_type") or "balanced"),
            f'hard end {day.get("hard_end") or "not set"}',
        ]
        out.append(
            f'<section class="daycard" id="{_esc(day_id)}" data-day="{_esc(day.get("date"))}">'
            '<header class="day-head">'
            f'<div class="day-kicker">Day {day_number} · {_esc(day.get("date"))}</div>'
            f'<h2>{_esc(title)}</h2>'
            + (_prose_html(summary, "meta prose-block") if summary else "")
            + f'<div class="day-facts">{"".join(f"<span class=day-fact>{_esc(fact)}</span>" for fact in facts if fact)}</div>'
            + (f'<p class="day-safety"><b>Emergency numbers</b> {_esc(emergency)}</p>' if emergency else "")
            + _prose_html(f"{note} — {weather_reason}.", "meta prose-block")
            + '<div class="day-facts" style="margin-top:6px">'
            '<a class="day-fact" href="#sec-intro">↑ Index</a>'
            '<a class="day-fact" href="#sec-map">Map</a>'
            '<a class="day-fact" href="#sec-stays">Stays</a>'
            '<a class="day-fact" href="#sec-budget">Budget</a>'
            '</div>'
            + "</header>"
        )
        variants = _as_dict(day.get("variants"))
        balanced = _ordered_items(_as_dict(variants.get("balanced")).get("items"))
        out.append(
            '<div class="day-program"><div class="program-label">'
            '<h3>Recommended programme</h3><span class="meta">balanced pace</span></div>'
            '<div class="timeline">'
            + _timeline(balanced, records,
                        f"Day {day_number} · {day.get('date')} · {day.get('place')}")
            + "</div></div>"
        )
        out.append(_day_swaps(day, records, day_number))
        pace_keys = ("chill", "active")
        pace_cards = []
        for variant in pace_keys:
            items = _ordered_items(_as_dict(variants.get(variant)).get("items"))
            if not items:
                continue
            if pocket:
                labels = " → ".join(
                    str(item.get("name") or "Stop") for item in items[:5]
                )
                starts = [
                    str(item.get("start") or "") for item in items if item.get("start")
                ]
                timing = f'{starts[0]}–{starts[-1]}' if starts else "flexible"
                pace_cards.append(
                    f'<article class="pocket-pace"><b>{_esc(variant.title())}</b>'
                    f'<p>{_esc(timing)} · {len(items)} stop{"s" if len(items) != 1 else ""} · '
                    f'{_esc(labels)}</p></article>'
                )
                continue
            pace_cards.append(
                f'<article class="pace-card"><h3>{_esc(variant.title())} alternative</h3>'
                f'<div class="variant"><ul>{"".join(_item(item, records) for item in items)}</ul></div>'
                "</article>"
            )
        if not rich_schedule:
            # Legacy workspaces only carry the three variants, so show the balanced items
            # in the timeline and the remaining shapes as explicit pace alternatives.
            pass
        if pace_cards:
            out.append(
                f'<div class="{"pocket-pace-grid" if pocket else "pace-grid"}" '
                'aria-label="Alternative daily pace">'
                + "".join(pace_cards)
                + "</div>"
            )
        if pocket:
            out.append(_compact_day_sources(
                day,
                records,
                full_edition_available=full_edition_available,
            ))
        out.append("</section>")

    if culture_html:
        out.append(culture_html)

    budget = _as_dict(plan.get("budget"))
    if budget:
        out.append('<h2 id="sec-budget">Budget</h2>')
        rows = "".join(
            f'<tr><td>{_esc(line.get("category"))}</td><td>{_esc(line.get("amount"))} {_esc(line.get("currency"))}'
            + (f'<div class="meta">{"read " + _esc(_date_of(line, records)) if _date_of(line, records) else "estimate"}</div>')
            + "</td></tr>"
            for line in [x for x in _as_list(budget.get("lines")) if isinstance(x, dict)]
        )
        raw_total = budget.get("total")
        if isinstance(raw_total, dict):
            rows += f'<tr><th>Total</th><th>{_esc(raw_total.get("amount"))} {_esc(raw_total.get("currency"))}'
            # The total is a sum of the lines above, so its date is theirs: the newest day
            # any of them was read, or "estimate" when the number is partly a guess.
            budget_lines = [line for line in _as_list(budget.get("lines")) if isinstance(line, dict)]
            dates = sorted(d for d in (_date_of(line, records) for line in budget_lines) if d)
            if budget_lines:
                rows += (f'<div class="meta">a sum of the lines above, read '
                         f'{_esc(dates[-1] if dates else "on no recorded day")}'
                         f'{" — partly an estimate" if any(line.get("estimate") for line in budget_lines) else ""}</div>')
            currency = raw_total.get("currency") or ""
            if raw_total.get("per_person") is not None:
                rows += f'<div class="meta">{_esc(raw_total.get("per_person"))} {_esc(currency)} per person</div>'
            if raw_total.get("per_day") is not None:
                rows += f'<div class="meta">{_esc(raw_total.get("per_day"))} {_esc(currency)} per day</div>'
            rows += "</th></tr>"
        elif raw_total:
            # The checker refuses this shape; the renderer still must not die on it.
            rows += f'<tr><th>Total</th><th>{_esc(raw_total)}</th></tr>'
        out.append(f'<div class="table-wrap"><table>{rows}</table></div>')
        out.append(
            '<div class="unknown-spend"><b>Not knowable from here</b>'
            + _prose_html(budget.get("unknown_spend"), "meta prose-block")
            + (f'<p class="meta" style="margin-top:6px"><b>Recommended Contingency Buffer:</b> {_esc(budget.get("contingency"))}</p>' if budget.get("contingency") else "")
            + "</div>"
        )

    if _as_list(plan.get("pitch")):
        out.append("<h2>Why this plan</h2>")
        reasons = [e for e in _as_list(plan.get("pitch")) if isinstance(e, dict)]
        out.append('<ol class="reason-list">')
        for index, entry in enumerate(reasons, 1):
            links = ", ".join(_link(r, records) for r in _ids(entry))
            sentences = "".join(
                f'<p class="prose-block">{_esc(sentence)}</p>'
                for sentence in _prose_blocks(entry.get("sentence"))
            )
            out.append(
                f'<li class="reason-card"><span class="reason-index">{index:02d}</span>'
                f'<div><div>{sentences}</div>'
                + (f'<div class="reason-sources meta">Sources: {links}</div>' if links else "")
                + "</div></li>"
            )
        out.append("</ol>")

    emergency = _as_dict(_as_dict(profile.get("categories")).get("emergency_numbers")).get("value")
    if pocket:
        out.append(
            '<section class="pocket-intro" aria-label="Evidence edition">'
            '<h2>Evidence and full comparisons</h2>'
            f'<p>{len(records)} dated evidence record(s) support this plan. The interactive '
            'page keeps source links and read dates beside the claims; the print view stays '
            'clean. Complete claims, rejected options, city galleries, provider tables and '
            'every stay candidate are in '
            + _full_edition_marker(full_edition_available, label="the full edition")
            + ".</p></section>"
        )
    out.append('<section class="evidence-section"><h2>Sources &amp; evidence</h2>')
    if emergency:
        out.append(f'<p class="meta">Emergency numbers: {_esc(emergency)}</p>')
    historical_records = [
        record for record in records.values()
        if record.get("superseded_by") or record.get("superseded_reason")
    ]
    for kind in ("official-doc", "fetched", "owner-read"):
        group = [
            record for record in records.values()
            if record.get("kind") == kind
            and not (record.get("superseded_by") or record.get("superseded_reason"))
        ]
        if not group:
            continue
        label = {"official-doc": "Official documents", "fetched": "Read while planning", "owner-read": "Read by the owner in their own browser"}[kind]
        out.append(f"<h3>{label}</h3>")
        rows = []
        for rec in sorted(group, key=lambda r: r["id"]):
            status = f'<span class="blocked">{_esc(rec.get("status"))}</span>' if rec.get("status") != "read" else "read"
            rows.append(
                f'<tr><td data-label="ID"><div class="cell-value">{_esc(rec["id"])}</div></td>'
                f'<td data-label="Claim"><div class="cell-value">'
                f'{_prose_html(rec.get("claim"), "prose-block")}</div></td>'
                f'<td data-label="Source"><div class="cell-value">{_link(rec["id"], records)}</div></td>'
                f'<td data-label="Status"><div class="cell-value">{status}'
                f'<div class="meta">trust: {_esc(str(rec.get("trust")))}</div></div></td></tr>'
            )
        out.append(
            '<div class="table-wrap"><table class="evidence-table responsive-table">'
            f'<tr><th>id</th><th>Claim</th><th>Source</th><th>Status</th></tr>'
            f'{"".join(rows)}</table></div>'
        )
    if historical_records:
        out.append("<h3>Historical sources retained for audit</h3>")
        out.append(
            '<p class="meta">These earlier reads remain visible, but they are not current '
            'prices or plan facts. The current read is named where one exists.</p>'
        )
        rows = []
        for rec in sorted(historical_records, key=lambda item: item["id"]):
            replacement = rec.get("superseded_by")
            reason = str(rec.get("superseded_reason") or "").strip()
            detail = " · ".join(
                value for value in (
                    f"superseded by {replacement}" if replacement else "",
                    reason,
                ) if value
            )
            rows.append(
                f'<tr><td data-label="ID"><div class="cell-value">{_esc(rec["id"])}</div></td>'
                f'<td data-label="Earlier claim"><div class="cell-value">'
                f'{_prose_html(rec.get("claim"), "prose-block")}</div></td>'
                f'<td data-label="Source"><div class="cell-value">{_link(rec["id"], records)}</div></td>'
                f'<td data-label="Status"><div class="cell-value"><span class="blocked">historical</span>'
                f'<div class="meta">{_esc(detail or "not used by the current plan")}</div></div></td></tr>'
            )
        out.append(
            '<div class="table-wrap"><table class="evidence-table responsive-table">'
            f'<tr><th>id</th><th>Earlier claim</th><th>Source</th><th>Status</th></tr>'
            f'{"".join(rows)}</table></div>'
        )
    out.append("</section>")

    title = (
        f'{request.get("destination", slug)} — on-location cultural field guide'
        if culture_only
        else f'{request.get("destination", slug)} — trip plan'
    )
    body_class = (
        ' class="pocket culture"' if culture_only
        else ' class="pocket"' if pocket
        else ""
    )
    edition_css = POCKET_OVERRIDES if pocket else ""
    if culture_only:
        edition_css += CULTURE_OVERRIDES
    page = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(title)}</title>\n"
        f"<style>{CSS}{PRINT_OVERRIDES}{edition_css}</style>\n"
        f"</head>\n<body{body_class}>\n<main>\n"
        + "\n".join(out)
        + "\n</main>\n</body>\n</html>\n"
    )
    target = data["dir"] / (
        "trip-culture.html" if culture_only
        else "trip-pocket.html" if pocket
        else "trip.html"
    )
    target.write_text(page, encoding="utf-8")
    # The pitch also ships as its own file: the plan is what you travel on, this is what
    # you read afterwards to see what was considered, what was rejected and on what
    # grounds. Every line of it cites an evidence id, as the artifact's does.
    provenance = [f"# Provenance — {request.get('destination', slug)}", "",
                  f"{request.get('date_start')} → {request.get('date_end')} · from "
                  f"{request.get('departure')} · "
                  f"{str(len(parties)) + ' traveller(s)' if parties else 'party not recorded'}", ""]
    chosen = _as_dict(plan.get("chosen"))
    if chosen:
        provenance += ["## What was chosen, and why", "",
                       f"- **{chosen.get('summary') or chosen.get('id')}** — {chosen.get('total')} "
                       f"{chosen.get('currency')}",
                       f"- because: {chosen.get('why')}"]
        for cheaper in [c for c in _as_list(chosen.get("cheaper_than_chosen")) if isinstance(c, dict)]:
            provenance.append(
                f"- a cheaper option was available: {cheaper.get('summary')} "
                f"({cheaper.get('total')} {chosen.get('currency')}) — it was not taken")
        provenance.append("")
    if comparison.get("mode") == "full_routes" and alternatives:
        provenance += ["## Alternative trip shapes", ""]
        for alt in alternatives:
            route = _as_dict(alt.get("route"))
            route_text = " → ".join(
                f"{stop.get('place')} {stop.get('nights')}n"
                for stop in _as_list(route.get("stops"))
                if isinstance(stop, dict)
            )
            total = _as_dict(_as_dict(alt.get("total")).get("price"))
            provenance.append(
                f"- **{alt.get('label') or alt.get('id')}** — {route_text or 'route not recorded'} — "
                f"{total.get('amount')} {total.get('currency')}: {alt.get('best_for') or alt.get('summary')}"
            )
            for tradeoff in _as_list(alt.get("tradeoffs")):
                if str(tradeoff).strip():
                    provenance.append(f"  - tradeoff: {tradeoff}")
        provenance.append("")
    city_seen: set[str] = set()
    city_lines: list[str] = []
    for alt in alternatives:
        for city in _as_list(alt.get("cities")):
            if not isinstance(city, dict):
                continue
            name = str(city.get("name") or "").strip()
            if not name or name in city_seen:
                continue
            city_seen.add(name)
            city_lines.append(
                f"- **{name}** — {city.get('hook')} {city.get('pitch')} "
                f"Known for: {', '.join(str(x) for x in _as_list(city.get('known_for')))}."
            )
    if city_lines:
        provenance += ["## Cities in play", "", *city_lines, ""]
    research = _as_dict(plan.get("research"))
    coverage = _as_dict(research.get("coverage"))
    if coverage:
        provenance += ["## Research coverage", ""]
        for category, entry in sorted(coverage.items()):
            entry = _as_dict(entry)
            gaps = [str(g) for g in _as_list(entry.get("gaps")) if str(g).strip()]
            provenance.append(
                f"- **{category}** — {entry.get('status') or 'unknown'}"
                + (f"; gaps: {'; '.join(gaps)}" if gaps else "")
            )
        if research.get("scan_notes"):
            provenance += ["", str(research.get("scan_notes"))]
        provenance.append("")
    if stay_groups_preview:
        provenance += ["## Places to stay, by city", ""]
        for group in stay_groups_preview:
            choice = _as_dict(group.get("choice"))
            provenance.append(
                f"- **{group.get('city') or group.get('place')} · {group.get('nights')} night(s)** — "
                f"{choice.get('kind')} / {choice.get('name')}: {group.get('why')}"
            )
            for candidate in _as_list(group.get("candidates")):
                if isinstance(candidate, dict):
                    provenance.append(
                        f"  - {candidate.get('kind')}: {candidate.get('name')} — "
                        f"{candidate.get('total')} {group.get('currency')}; "
                        f"{candidate.get('cancellation') or 'terms not read'}"
                    )
        provenance.append("")
    stay_choice = stays.get("choice") or {}
    if stay_choice:
        effective = stay_choice.get("effective") or {}
        provenance += ["## Where to sleep", "",
                       f"- **{stay_choice.get('kind')} — {stay_choice.get('name')}** — "
                       f"{effective.get('total')} {stays.get('currency')} for {stays.get('nights')} "
                       f"night(s), {stays.get('party')} traveller(s)",
                       f"- because: {stays.get('why')}"]
        for gone in stays.get("disqualified") or []:
            provenance.append(f"- ruled out: {gone.get('name')} ({gone.get('kind')}) — {gone.get('why')}")
        cheapest = (stays.get("candidates") or [{}])[0]
        preferences = ", ".join(stays.get("preferences") or {})
        if cheapest.get("name") and cheapest.get("name") != stay_choice.get("name"):
            provenance.append(
                f"- the cheapest of the {len(stays.get('candidates') or [])} compared was not taken: "
                f"{cheapest.get('kind')} — {cheapest.get('name')} ({cheapest.get('total')} "
                f"{stays.get('currency')}); the stated preferences were: {preferences or 'none'}")
        elif not preferences:
            provenance.append("- no preferences were stated, so the cheapest of them was taken")
        provenance.append("")
    if _as_list(plan.get("pitch")):
        provenance += ["## Why this plan", ""]
        for entry in [e for e in _as_list(plan.get("pitch")) if isinstance(e, dict)]:
            provenance.append(f"- {entry.get('sentence')} [{' '.join(_ids(entry))}]")
        provenance.append("")
    historical_count = sum(
        1 for record in records.values()
        if record.get("superseded_by") or record.get("superseded_reason")
    )
    provenance += [
        "## Sources", "",
        f"{len(records)} line(s), each with the day it was read; "
        f"{historical_count} are retained as historical and are not current plan facts:", "",
    ]
    for record in sorted(records.values(), key=lambda r: r["id"]):
        if record.get("superseded_by") or record.get("superseded_reason"):
            replacement = record.get("superseded_by")
            status = f" **[historical{' → ' + str(replacement) if replacement else ''}]**"
        else:
            status = "" if record.get("status") == "read" else f" **[{record.get('status')}]**"
        provenance.append(f"- `{record['id']}` ({record.get('kind')}) {record.get('claim')}{status} — "
                          f"{record.get('url') or record.get('source')} "
                          f"[{str(record.get('retrieved_at'))[:10]}]")
    provenance += ["", "## What is not known", "",
                   "- " + str(_as_dict(plan.get("budget")).get("unknown_spend") or "nothing was recorded"),
                   "- the check proves the plan is complete, cited and labelled, never that a fact is true",
                   ""]
    if not pocket:
        (data["dir"] / "PROVENANCE.md").write_text("\n".join(provenance), encoding="utf-8")
    # The artifact path is reported relative to the app root: a workspace file must
    # never carry the machine's own layout.
    try:
        relative = target.relative_to(paths.data_dir().parent)
    except ValueError:
        relative = Path("data") / "trips" / slug / "trip.html"
    result = {
        "slug": slug,
        "edition": edition,
        "artifact": str(relative),
        "bytes": len(page.encode("utf-8")),
        "days": len(_as_list(plan.get("days"))),
        "plans": len(alternatives) if comparison.get("mode") == "full_routes" else None,
        "cities": len({
            str(city.get("name"))
            for alt in alternatives
            for city in _as_list(alt.get("cities"))
            if isinstance(city, dict) and city.get("name")
        }),
        "stay_cities": len(stay_groups_preview),
        "evidence_lines": len(records),
        "historical_evidence": historical_count,
        "blocked": [
            record["id"] for record in records.values()
            if record.get("status") == "blocked"
            and not (record.get("superseded_by") or record.get("superseded_reason"))
        ],
        "historical_blocked": [
            record["id"] for record in records.values()
            if record.get("status") == "blocked"
            and (record.get("superseded_by") or record.get("superseded_reason"))
        ],
        "unverified_items": sum(
            1
            for day in [d for d in _as_list(plan.get("days")) if isinstance(d, dict)]
            for variant in _as_dict(day.get("variants")).values()
            for item in [i for i in _as_list(_as_dict(variant).get("items")) if isinstance(i, dict)]
            if item.get("unverified")
        ),
        "images": len(images),
        "pages_driven": len(cards),
        "degradation": degradation,
        "check_ok": verdict["ok"],
        "check_errors": verdict["errors"],
        "research_categories": len(_as_dict(_as_dict(plan.get("research")).get("coverage"))),
        "provenance": f"data/trips/{slug}/PROVENANCE.md" if not pocket else None,
    }
    manifest = "render-culture.json" if culture_only else "render.json"
    (data["dir"] / manifest).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def render_checked(
    slug: str,
    *,
    declared: list[str] | None = None,
    edition: str = "full",
) -> dict:
    """Public renderer entry point. Full output always passes the owner gate."""
    return render(slug, declared=declared, edition=edition)


if __name__ == "__main__":
    import sys

    try:
        print(json.dumps(render_checked(sys.argv[1]), indent=2))
    except RenderError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        raise SystemExit(2) from exc
