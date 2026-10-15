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
from pathlib import Path

from render_route_svg import route_svg
from tripdesk import media, paths, workspace


class RenderError(RuntimeError):
    """A workspace the artifact cannot be built from — said plainly, never a traceback."""

LABEL_UNVERIFIED = "⚠ unverified — call first"
CSS = """
:root{color-scheme:light dark;--ink:#1c1c1e;--dim:#5a5a60;--line:#d8d8dd;--bg:#fbfbfd;--card:#fff;--accent:#2f6f4f;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--ink:#e9e9ee;--dim:#a0a0a8;--line:#3a3a42;--bg:#131316;--card:#1b1b20;--warn:#e0b060}}
*{box-sizing:border-box}
body{margin:0;padding:24px;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
main{max-width:920px;margin:0 auto}
h1{font-size:1.6rem;margin:0 0 4px}
h2{font-size:1.15rem;margin:28px 0 8px;border-bottom:1px solid var(--line);padding-bottom:6px}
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
figure{margin:10px 0}
@media print{body{background:#fff;color:#000;padding:0}main{max-width:none}h2{page-break-after:avoid}.card,.variant{page-break-inside:avoid}.daycard{page-break-before:always}}
"""


def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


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


def _link(rid: str, records: dict[str, dict]) -> str:
    rec = records.get(rid)
    if not rec:
        return f'<span class="warn">{_esc(rid)} (missing)</span>'
    url = rec.get("url") or ""
    safe = _safe_url(url)
    when = str(rec.get("retrieved_at") or "")[:10]
    kind = rec.get("kind")
    tag = f'{_esc(kind)} · {_esc(when)}'
    if rec.get("status") == "blocked":
        return f'<span class="blocked">blocked · {_esc(url)}</span>'
    if safe:
        return f'<a href="{_esc(safe)}">{_esc(safe)}</a> <span class="meta">({tag})</span>'
    label = _esc(url) if url else _esc(rec.get("source"))
    warn = ' <span class="warn">(not linkable)</span>' if url else ""
    return f'{label} <span class="meta">({tag})</span>{warn}'


def _ids(entry: dict) -> list[str]:
    found = (entry or {}).get("evidence") or []
    return [str(x) for x in (found if isinstance(found, list) else [found])]


def _date_of(entry: dict, records: dict[str, dict]) -> str:
    """The day the evidence behind a line was read, so the line can print its own date."""
    for rid in _ids(entry):
        rec = records.get(rid)
        if rec:
            return str(rec.get("retrieved_at") or "")[:10]
    return ""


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


def _item(item: dict, records: dict[str, dict]) -> str:
    bits = []
    if item.get("start"):
        bits.append(_esc(item["start"]))
    if item.get("minutes"):
        bits.append(f'{_esc(item["minutes"])} min')
    cost = item.get("cost") or {}
    if cost.get("amount") is not None:
        # output-format §7: no number without the day it was read — and the day is the one
        # the cited record carries, not the plan's own copy of it, which nothing checks and
        # which printed `read 1999-01-01` beside a record read today.
        written = _date_of(item, records) or str(cost.get("as_of") or "")[:10]
        read = f" (read {_esc(written)})" if written else ""
        bits.append(f'{_esc(cost.get("amount"))} {_esc(cost.get("currency", ""))}{read}'.strip())
    address = f' — {_esc(item["address"])}' if item.get("address") else ""
    # Coordinates sit with the stop they belong to, and only when the plan really has
    # them: the card is read at a venue with no signal, where a wrong pin is worse than
    # none. `render_route_svg` stays schematic and invents nothing either.
    spot = item.get("coordinates") if isinstance(item.get("coordinates"), dict) else None
    where = ""
    if spot and spot.get("lat") is not None and spot.get("lon") is not None:
        where = f'<div class="meta">{_esc(spot.get("lat"))}, {_esc(spot.get("lon"))}</div>'
    flags = f' <span class="warn">{LABEL_UNVERIFIED}</span>' if item.get("unverified") else ""
    booking = item.get("booking") or {}
    # The key is attacker-influenced too: a booking dict from a page or a writer can put
    # a tag in the key, and escaping only the value left `<script>` alive in the artifact.
    book_bits = " · ".join(f"{_esc(k)}: {_esc(v)}" for k, v in booking.items() if v)
    evidence = ", ".join(_link(rid, records) for rid in _ids(item))
    return (
        f'<li><b>{_esc(item.get("name"))}</b>{address}{flags}'
        f'{where}'
        f'<div class="meta">{" · ".join(bits)}</div>'
        + (f'<div class="meta">booking — {book_bits}</div>' if book_bits else "")
        + (f'<div class="meta">source: {evidence}</div>' if evidence else "")
        + "</li>"
    )


def render(slug: str) -> dict:
    base = workspace.dir_for(slug)
    if not (base / "request.json").is_file():
        # Writing the page would otherwise fail later and less clearly: the artifact's
        # first line is the destination and the dates, and there is nowhere to put it.
        raise RenderError(f"no trip workspace for {slug!r} — `trip.py init {slug}` creates one")
    if not _read_json(base / "request.json"):
        # The file is there and cannot be read as an intake: `check` refuses this workspace,
        # and the renderer used to publish a page for it — an artifact whose header read
        # "from · window → · 0 travellers · budget ()".
        raise RenderError(
            "request.json exists but is not a readable intake — check refuses this workspace, "
            "so there is nothing to render")
    data = workspace.load(slug)
    request = data["request"] or {}
    profile = data["profile"] or {}
    skeleton = data["skeleton"] or {}
    options = data["options"] or {}
    plan = data["plan"] or {}
    # First record wins for an id: the appendix used to keep the last, so a duplicated id
    # pointed the plan's citations at a claim that was not the one it was composed from.
    records: dict[str, dict] = {}
    for record in data["evidence"].all():
        records.setdefault(record["id"], record)

    parties = request.get("party") or []
    budget_request = request.get("budget") or {}
    date_line = (
        f'{_esc(request.get("date_start"))} → {_esc(request.get("date_end"))}'
        if request.get("date_kind") == "fixed"
        else f'window {_esc(request.get("window_earliest"))} → {_esc(request.get("window_latest"))}'
    )

    out: list[str] = []
    out.append(
        f'<h1>{_esc(request.get("destination", slug))}</h1>'
        f'<p class="meta">from {_esc(request.get("departure"))} · {date_line} · '
        f'{len(parties)} traveller{"s" if len(parties) != 1 else ""} · '
        f'budget {_esc(budget_request.get("amount"))} {_esc(budget_request.get("currency"))} '
        f'({_esc(budget_request.get("basis"))})</p>'
    )

    unknown_categories = [name for name, item in (profile.get("categories") or {}).items() if str((item or {}).get("value", "")).lower() == "unknown"]
    if unknown_categories:
        out.append(f'<p class="warn">Could not confirm: {_esc(", ".join(sorted(unknown_categories)))}</p>')

    out.append("<h2>Route</h2>")
    out.append(f"<figure>{route_svg(skeleton, title=_esc(request.get('destination', '')))}</figure>")
    if skeleton.get("stops"):
        rows = "".join(
            f'<tr><td>{_esc(s.get("place"))}</td><td>{_esc(s.get("nights"))}</td><td>{_esc((s.get("tz") or ""))}</td></tr>'
            for s in skeleton["stops"]
        )
        out.append(f'<table><tr><th>Stop</th><th>Nights</th><th>Zone</th></tr>{rows}</table>')

    if plan.get("legs"):
        rows = "".join(
            f'<tr><td>{_esc(l.get("from"))} → {_esc(l.get("to"))}</td><td>{_esc(l.get("mode"))}</td>'
            f'<td>{_esc(l.get("depart"))}</td><td>{_esc(l.get("arrive"))}</td><td>{_esc(l.get("arrival_date"))} {_esc(l.get("tz_offset"))}</td>'
            f'<td>{_esc((l.get("price") or {}).get("amount"))} {_esc((l.get("price") or {}).get("currency"))}'
            f'{" · " + _esc((l.get("price") or {}).get("terms")) if (l.get("price") or {}).get("terms") else ""}</td></tr>'
            for l in plan["legs"]
        )
        out.append(f'<table><tr><th>Leg</th><th>Mode</th><th>Departs</th><th>Arrives</th><th>Arrival date · zone</th><th>Total</th></tr>{rows}</table>')

    images = media.licensed_images(paths.data_dir(), slug)
    missing_media = media.missing_images(paths.data_dir(), slug)
    if images:
        out.append("<h2>Images</h2>")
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
    if missing_media:
        # An image that was recorded and is no longer there keeps its credit on the page:
        # the promise was made, and dropping it silently is how a licence disappears.
        out.append("<h2>Images recorded, not shown</h2>")
        for entry in missing_media:
            credit = " — ".join(x for x in (entry.get("title"), entry.get("author"), entry.get("licence")) if x)
            out.append(f'<p class="meta">{_esc(entry.get("file"))} — {_esc(credit or "no credit recorded")} · '
                       f'the file is not in media/ any more, so the plan does not show it</p>')
    unlicensed = media.unlicensed_images(paths.data_dir(), slug)
    if unlicensed:
        # An image whose file is present but whose licence is not recorded is not inlined —
        # and that used to happen in silence, so a credited picture simply was not there.
        if not missing_media:
            out.append("<h2>Images recorded, not shown</h2>")
        for entry in unlicensed:
            out.append(f'<p class="meta">{_esc(entry.get("file"))} — the recorded line states no '
                       f'licence, so it is not published; record one with `trip.py media`</p>')

    if options.get("alternatives"):
        out.append("<h2>Options compared</h2>")
        rows = []
        for alt in options["alternatives"]:
            total = (alt.get("total") or {}).get("price") or {}
            included = ", ".join(total.get("total_included") or [])
            as_of = _date_of(alt.get("total") or {}, records) or str(total.get("as_of") or "")[:10]
            rows.append(
                f'<tr><td>{_esc(alt.get("summary"))}</td>'
                f'<td>{_esc(total.get("amount"))} {_esc(total.get("currency"))}<div class="meta">as of {_esc(as_of or "no read date")}</div></td>'
                f'<td>{_esc(total.get("terms"))}<div class="meta">{_esc(included)}</div></td>'
                f'<td>{", ".join(_link(r, records) for r in _ids(alt))}</td></tr>'
            )
        out.append(f'<table><tr><th>Option</th><th>Total</th><th>Terms</th><th>Sources</th></tr>{"".join(rows)}</table>')

    # Somewhere to sleep was compared across kinds, so the delivered plan carries the
    # comparison rather than only the number it settled on: a private room against a
    # dorm bed against a hotel room is the decision a traveller actually makes.
    stays = _read_json(data["dir"] / "stays.json")
    if stays is None:
        # A truncated comparison used to remove the whole section in silence, leaving a plan
        # that looked cheaper for having lost its alternatives.
        raise RenderError(
            "stays.json exists but is not readable JSON — repair it or re-run `trip.py stay`")
    candidates = stays.get("candidates")
    if candidates and not (isinstance(candidates, list) and all(isinstance(c, dict) for c in candidates)):
        raise RenderError(
            "stays.json is not a candidate list — repair it or re-run `trip.py stay`")
    if candidates:
        out.append("<h2>Where to sleep</h2>")
        nights, party = _esc(stays.get("nights")), _esc(stays.get("party"))
        out.append(f'<p class="meta">{nights} night(s) for {party} · '
                   f'{_esc(stays.get("currency"))} · compared on {_esc(stays.get("as_of"))}</p>')
        rows = []
        for cand in stays["candidates"]:
            # The same words the reference uses: the flag is about the room, not the kind.
            has = ["room to itself" if cand.get("private") else "shared room"]
            if cand.get("kitchen"):
                has.append("kitchen")
            rows.append(
                f'<tr><td>{_esc(cand.get("kind"))}</td><td>{_esc(cand.get("name"))}'
                f'<div class="meta">{_esc(cand.get("cancellation") or "terms not read")}</div></td>'
                f'<td>{_esc(cand.get("total"))}<div class="meta">{_esc(cand.get("per_person_per_night"))} per person per night</div></td>'
                f'<td>{_esc(", ".join(has))}</td>'
                f'<td>{", ".join(_link(r, records) for r in (cand.get("evidence") or [])) or "—"}</td></tr>'
            )
        out.append(f'<table><tr><th>Kind</th><th>Stay</th><th>Total for the stay</th><th>What it has</th>'
                   f'<th>Sources</th></tr>{"".join(rows)}</table>')
        choice = stays.get("choice") or {}
        if choice:
            out.append(f'<p><b>{_esc(choice.get("kind"))} — {_esc(choice.get("name"))}</b>: '
                       f'{_esc(stays.get("why"))}</p>')
        for note in stays.get("notes") or []:
            out.append(f'<p class="meta">{_esc(note)}</p>')
        for gone in stays.get("disqualified") or []:
            out.append(f'<p class="meta">ruled out: {_esc(gone.get("name"))} ({_esc(gone.get("kind"))}) — '
                       f'{_esc(gone.get("why"))}</p>')
        if not choice:
            out.append('<p class="meta">nothing satisfied the stated preferences — no stay is chosen</p>')

    # The profile's emergency numbers belong on the card itself: the card is what gets
    # carried to a venue with no signal, and the appendix is not where anyone looks then.
    emergency = ((profile.get("categories") or {}).get("emergency_numbers") or {}).get("value")
    for day in plan.get("days") or []:
        alternate = day.get("weather_alternate") or {}
        swap = alternate.get("swaps_with")
        # One day is one printed card: the sheet break belongs to the day, not to each
        # variant, or a seven-day trip prints twenty-one sheets.
        out.append('<section class="daycard">')
        out.append(f'<h2>{_esc(day.get("date"))} · {_esc(day.get("place"))}</h2>')
        note = f'If the weather turns: swap with {_esc(swap)}' if swap else "Indoor day: the weather does not change it"
        out.append(f'<p class="meta">{note} — {_esc(alternate.get("reason"))}. Hard end {_esc(day.get("hard_end"))}.</p>')
        card_facts = []
        if emergency:
            card_facts.append(f'Emergency numbers {_esc(emergency)}')
        card_facts.append("booking reference ____")
        out.append(f'<p class="meta">{_esc(" · ".join(card_facts))}</p>')
        for variant in ("balanced", "chill", "active"):
            items = ((day.get("variants") or {}).get(variant) or {}).get("items") or []
            if not items:
                continue
            out.append(f'<div class="variant"><b>{variant}</b><ul>{"".join(_item(i, records) for i in items)}</ul></div>')
        out.append("</section>")

    budget = plan.get("budget") or {}
    if budget:
        out.append("<h2>Budget</h2>")
        rows = "".join(
            f'<tr><td>{_esc(line.get("category"))}</td><td>{_esc(line.get("amount"))} {_esc(line.get("currency"))}'
            + (f'<div class="meta">{"read " + _esc(_date_of(line, records)) if _date_of(line, records) else "estimate"}</div>')
            + "</td></tr>"
            for line in budget.get("lines") or []
        )
        raw_total = budget.get("total")
        if isinstance(raw_total, dict):
            rows += f'<tr><th>Total</th><th>{_esc(raw_total.get("amount"))} {_esc(raw_total.get("currency"))}'
            # The total is a sum of the lines above, so its date is theirs: the newest day
            # any of them was read, or "estimate" when the number is partly a guess.
            dates = sorted(d for d in (_date_of(line, records) for line in budget.get("lines") or []) if d)
            if budget.get("lines"):
                rows += (f'<div class="meta">a sum of the lines above, read '
                         f'{_esc(dates[-1] if dates else "on no recorded day")}'
                         f'{" — partly an estimate" if any(line.get("estimate") for line in budget["lines"]) else ""}</div>')
            if raw_total.get("per_person") is not None:
                rows += f'<div class="meta">{_esc(raw_total.get("per_person"))} per person</div>'
            if raw_total.get("per_day") is not None:
                rows += f'<div class="meta">{_esc(raw_total.get("per_day"))} per day</div>'
            rows += "</th></tr>"
        elif raw_total:
            # The checker refuses this shape; the renderer still must not die on it.
            rows += f'<tr><th>Total</th><th>{_esc(raw_total)}</th></tr>'
        out.append(f"<table>{rows}</table>")
        out.append(f'<p class="meta">Not knowable from here: {_esc(budget.get("unknown_spend"))}</p>')

    if plan.get("pitch"):
        out.append("<h2>Why this plan</h2>")
        for entry in plan["pitch"]:
            links = ", ".join(_link(r, records) for r in _ids(entry))
            out.append(f'<p>{_esc(entry.get("sentence"))} <span class="meta">[{links}]</span></p>')

    emergency = ((profile.get("categories") or {}).get("emergency_numbers") or {}).get("value")
    out.append("<h2>Sources &amp; evidence</h2>")
    if emergency:
        out.append(f'<p class="meta">Emergency numbers: {_esc(emergency)}</p>')
    for kind in ("official-doc", "fetched", "owner-read"):
        group = [r for r in records.values() if r.get("kind") == kind]
        if not group:
            continue
        label = {"official-doc": "Official documents", "fetched": "Read while planning", "owner-read": "Read by the owner in their own browser"}[kind]
        out.append(f"<h3>{label}</h3>")
        rows = []
        for rec in sorted(group, key=lambda r: r["id"]):
            status = f'<span class="blocked">{_esc(rec.get("status"))}</span>' if rec.get("status") != "read" else "read"
            rows.append(
                f'<tr><td>{_esc(rec["id"])}</td><td>{_esc(rec.get("claim"))}</td>'
                f'<td>{_link(rec["id"], records)}</td><td>{status}</td><td>{_esc(str(rec.get("trust")))}</td></tr>'
            )
        out.append(f'<table><tr><th>id</th><th>Claim</th><th>Source</th><th>Status</th><th>Trust</th></tr>{"".join(rows)}</table>')

    title = f'{request.get("destination", slug)} — trip plan'
    page = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(title)}</title>\n<style>{CSS}</style>\n</head>\n<body>\n<main>\n"
        + "\n".join(out)
        + "\n</main>\n</body>\n</html>\n"
    )
    target = data["dir"] / "trip.html"
    target.write_text(page, encoding="utf-8")
    # The pitch also ships as its own file: the plan is what you travel on, this is what
    # you read afterwards to see what was considered, what was rejected and on what
    # grounds. Every line of it cites an evidence id, as the artifact's does.
    provenance = [f"# Provenance — {request.get('destination', slug)}", "",
                  f"{request.get('date_start')} → {request.get('date_end')} · from "
                  f"{request.get('departure')} · {len(parties)} traveller(s)", ""]
    chosen = plan.get("chosen") or {}
    if chosen:
        provenance += ["## What was chosen, and why", "",
                       f"- **{chosen.get('summary') or chosen.get('id')}** — {chosen.get('total')} "
                       f"{chosen.get('currency')}",
                       f"- because: {chosen.get('why')}"]
        for cheaper in chosen.get("cheaper_than_chosen") or []:
            provenance.append(
                f"- a cheaper option was available: {cheaper.get('summary')} "
                f"({cheaper.get('total')} {chosen.get('currency')}) — it was not taken")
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
    if plan.get("pitch"):
        provenance += ["## Why this plan", ""]
        for entry in plan["pitch"]:
            provenance.append(f"- {entry.get('sentence')} [{' '.join(_ids(entry))}]")
        provenance.append("")
    provenance += ["## Sources", "",
                   f"{len(records)} line(s), each with the day it was read:", ""]
    for record in sorted(records.values(), key=lambda r: r["id"]):
        status = "" if record.get("status") == "read" else f" **[{record.get('status')}]**"
        provenance.append(f"- `{record['id']}` ({record.get('kind')}) {record.get('claim')}{status} — "
                          f"{record.get('url') or record.get('source')} "
                          f"[{str(record.get('retrieved_at'))[:10]}]")
    provenance += ["", "## What is not known", "",
                   "- " + str((plan.get("budget") or {}).get("unknown_spend") or "nothing was recorded"),
                   "- the check proves the plan is complete, cited and labelled, never that a fact is true",
                   ""]
    (data["dir"] / "PROVENANCE.md").write_text("\n".join(provenance), encoding="utf-8")
    # The artifact path is reported relative to the app root: a workspace file must
    # never carry the machine's own layout.
    try:
        relative = target.relative_to(paths.data_dir().parent)
    except ValueError:
        relative = Path("data") / "trips" / slug / "trip.html"
    result = {
        "slug": slug,
        "artifact": str(relative),
        "bytes": len(page.encode("utf-8")),
        "days": len(plan.get("days") or []),
        "evidence_lines": len(records),
        "blocked": [r["id"] for r in records.values() if r.get("status") == "blocked"],
        "unverified_items": sum(
            1
            for day in plan.get("days") or []
            for variant in (day.get("variants") or {}).values()
            for item in (variant or {}).get("items") or []
            if item.get("unverified")
        ),
        "images": len(images),
        "provenance": f"data/trips/{slug}/PROVENANCE.md",
    }
    (data["dir"] / "render.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    import sys

    print(json.dumps(render(sys.argv[1]), indent=2))
