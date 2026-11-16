#!/usr/bin/env python3
"""Trip Desk CLI — the skill's offline gate.

    python3 skills/trip-planner/scripts/trip.py check <slug>
    python3 skills/trip-planner/scripts/trip.py profile set <slug> --category entry --value "..." --source "..."
    python3 skills/trip-planner/scripts/trip.py passmath <slug> --offers <file.json>
    python3 skills/trip-planner/scripts/trip.py rules <slug> --rules <file.json>

Exit codes: 0 ok · 1 refused (a gate failed) · 2 usage or bad input — including a slug
with no trip workspace, which is never reported as success.
Nothing here books, holds, pays or guarantees anything. Exactly one command goes online,
and only to a keyless public endpoint: `fetch` (holidays, climate normals, reference
rates, a Wikivoyage summary, OpenStreetMap points of interest), each URL guarded,
byte-capped and bounded by a wall-clock deadline.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

# The CLIs import modules that use `datetime.UTC` and 3.11+ typing. macOS
# /usr/bin/python3 is 3.9, so a fallback needs a clear message, not a traceback.
if sys.version_info < (3, 11):
    sys.stderr.write(
        "ERROR: %s needs Python 3.11 or newer (found %d.%d). Run it with "
        "\"${KIROCREW_RUNTIME_PYTHON:-python3}\" from a KiroCrew session.\n"
        % ("trip.py", sys.version_info[0], sys.version_info[1])
    )
    raise SystemExit(2)

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tripdesk import evidence as evidence_mod  # noqa: E402
from tripdesk import compare as compare_mod  # noqa: E402
from tripdesk import fetch as fetch_mod  # noqa: E402
from tripdesk import limits  # noqa: E402
from tripdesk import media as media_mod  # noqa: E402
from tripdesk import passmath  # noqa: E402
from tripdesk import preferences as preferences_mod  # noqa: E402
from tripdesk import pricecards as pricecards_mod  # noqa: E402
from tripdesk import profile as profile_mod  # noqa: E402
from tripdesk import rules as rules_mod  # noqa: E402
from tripdesk import skeleton as skeleton_mod  # noqa: E402
from tripdesk import stay as stay_mod  # noqa: E402
from tripdesk import workspace  # noqa: E402
from tripdesk import paths  # noqa: E402


def _emit(data) -> None:
    # allow_nan=False: NaN and Infinity are not JSON, and every command's stdout is read
    # by a machine. A non-finite number is refused at the door instead (see _load_json
    # callers and cmd_record), so this can only fire on a value that slipped in.
    print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))


def _no_non_finite(name: str):
    """`json.loads` accepts NaN and Infinity; every other JSON reader rejects them."""
    raise ValueError(f"{name} is not a number JSON can carry")


def _load_json(path: str) -> dict:
    try:
        # `parse_constant` refuses NaN/Infinity, which Python's json accepts and every
        # other JSON reader rejects. They would otherwise reach `_emit` and print tokens
        # no strict parser can read.
        loaded = json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=_no_non_finite)
    except (OSError, ValueError) as exc:
        print(f"cannot read {path}: {exc}", file=sys.stderr)
        raise SystemExit(2)
    if not isinstance(loaded, dict):
        # A JSON array or a bare string is readable and still not an answer: every file
        # these commands take is an object with named fields.
        print(f"cannot use {path}: expected a JSON object, found {type(loaded).__name__}", file=sys.stderr)
        raise SystemExit(2)
    return loaded


def _shape(value, *, expect: type, what: str, where: str, slug: str | None = None) -> bool:
    """Whether a payload's part has the shape the code below will use.

    A file with the wrong shape inside it used to reach the module that consumes it and die
    there: `{"stops": ["Tokyo"]}` raised `AttributeError: 'str' object has no attribute
    'get'` out of `skeleton.validate`, and `skeleton set` had already written the payload to
    the workspace — so every later `check` crashed the same way and the trip could only be
    repaired by hand.
    """
    if isinstance(value, expect):
        return True
    _emit({"ok": False, "slug": slug,
           "error": f"{where}: {what} must be {'an object' if expect is dict else 'a list'}"})
    return False


def _require_workspace(slug: str) -> bool:
    """A trip exists once its intake does. Every command that reads or writes one checks.

    Without this, a command run against a slug nobody created reports success — an empty
    status, a written evidence line — and `mkdir` politely creates a phantom trip that
    the next command then treats as real. The check is deliberately about `request.json`,
    the first artifact of a trip, so a half-created directory is not mistaken for one.
    """
    base = workspace.dir_for(slug)
    if base.is_dir() and (base / "request.json").is_file():
        return True
    _emit({"ok": False, "slug": slug,
           "error": f"no trip workspace for {slug!r} — "
                    f"`trip.py init {slug} --file <request.json>` creates one"})
    return False


def cmd_init(args) -> int:
    import datetime as _dt

    now = _dt.datetime.now(_dt.UTC).replace(microsecond=0).isoformat()
    request = _load_json(args.file) if args.file else {}
    request.setdefault("slug", args.slug)
    # `created_at` is the trip's first stamp; `run_started_at` is the window the clock
    # measures, which `clock --new-run` restarts. Nothing used to write either, so the
    # declared wall-clock limit could never be exceeded and no PARTIAL.md was produced —
    # and once one field was written, every *resumed* run measured from the trip's first
    # minute and was told it had overrun.
    request.setdefault("created_at", now)
    request.setdefault("run_started_at", now)
    if args.destination:
        request.setdefault("destination", args.destination)
    if args.route_shape:
        request.setdefault("route_shape", args.route_shape)
    if getattr(args, "comparison_mode", None):
        # full_comparison.is_full() reads request.comparison_mode; nothing used to
        # write it, so the ten-lane gate could only be triggered by a hand-edited file.
        request["comparison_mode"] = args.comparison_mode
    if request.get("slug") != args.slug:
        _emit({
            "ok": False,
            "slug": args.slug,
            "error": f"request.json slug must match {args.slug!r}",
        })
        return 2
    intake_problems = workspace.request_problems(request)
    if intake_problems:
        _emit({
            "ok": False,
            "slug": args.slug,
            "error": "intake is incomplete; initialize only with a complete request file",
            "errors": intake_problems,
        })
        return 2
    base = workspace.dir_for(args.slug)
    # Every file a trip can hold, not just the three `init` writes: `--force` used to leave
    # `plan.json`, `options.json`, `sources.jsonl` and the artifact from the previous trip,
    # and `check` then passed a workspace describing two different journeys at once.
    WORKSHELF = (
        "request.json", "profile.json", "skeleton.json", "options.json", "plan.json",
        "sources.jsonl", "stays.json", "pricecards.md", "PROVENANCE.md", "trip.html",
        "render.json", "history.jsonl", "PARTIAL.md", "watch.json", "sources.jsonl.lock",
    )
    existing = [name for name in WORKSHELF if (base / name).is_file()]
    if existing and not args.force:
        # `init` writes the intake, an empty profile and an empty skeleton. Run against a
        # trip already under way it would replace a sourced profile with `unknown`.
        _emit({"ok": False, "slug": args.slug,
               "error": f"{args.slug} already exists ({', '.join(existing)}) — "
                        f"re-run with `--force` to start it over, or change it with "
                        f"`profile set` / `skeleton set`"})
        return 2
    moved_to = None
    if existing:
        # Starting over means starting over — and nothing is deleted to do it. The previous
        # trip's files are kept together under the trip directory, which is the only way a
        # reader can still tell what the workspace was before.
        stamp = now.replace(":", "").replace("-", "")[:15]
        target = base / f"superseded-{stamp}"
        target.mkdir(parents=True, exist_ok=True)
        for name in existing:
            (base / name).rename(target / name)
        moved_to = f"data/trips/{args.slug}/superseded-{stamp}"
    base.mkdir(parents=True, exist_ok=True)
    workspace.write(args.slug, "request.json", request)
    workspace.write(args.slug, "profile.json", profile_mod.empty(request.get("destination", args.slug), args.country or []))
    workspace.write(args.slug, "skeleton.json", skeleton_mod.empty(args.route_shape, "", ""))
    _emit({"created": args.slug, "dir": str(base), "started": moved_to is not None,
           **({"superseded": moved_to, "moved": existing} if moved_to else {})})
    return 0


def cmd_profile(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    data = workspace.load(args.slug)
    if args.action == "show":
        result = profile_mod.completeness(data["profile"] or {})
        _emit(result)
        return 0 if result["ok"] else 1
    if not (args.category and args.value):
        print("profile set needs --category and --value", file=sys.stderr)
        return 2
    try:
        item = profile_mod.entry(
            args.value,
            source=args.source,
            url=args.url,
            reason=args.reason,
            retrieved_at=args.retrieved_at,
            valid_from=args.valid_from,
            valid_to=args.valid_to,
        )
    except ValueError as exc:
        _emit({"ok": False, "slug": args.slug, "error": str(exc)})
        return 2
    profile = data["profile"] or profile_mod.empty(args.slug)
    profile_mod.set_category(profile, args.category, item)
    workspace.write(args.slug, "profile.json", profile)
    _emit({"set": args.category, "value": item["value"]})
    return 0


def cmd_skeleton(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    if args.action == "set":
        if not args.file:
            print("skeleton set needs --file", file=sys.stderr)
            return 2
        payload = _load_json(args.file)
        for key in ("stops", "legs"):
            if key in payload and not _shape(payload[key], expect=list, what=key, where=args.file, slug=args.slug):
                return 2
            for index, entry in enumerate(payload.get(key) or []):
                if not _shape(entry, expect=dict, what=f"{key}[{index}]", where=args.file, slug=args.slug):
                    return 2
        # Nothing is written until the payload can be used: a bad `skeleton set` used to
        # leave the workspace uncheckable and unrenderable.
        workspace.write(args.slug, "skeleton.json", payload)
    data = workspace.load(args.slug)["skeleton"] or {}
    problems = skeleton_mod.validate(data)
    _emit({"summary": skeleton_mod.summary(data), "problems": problems})
    return 0 if not problems else 1


def cmd_check(args) -> int:
    from tripdesk import lint as lint_mod  # noqa: PLC0415

    result = workspace.check(args.slug)
    loaded = workspace.load(args.slug)
    plan = loaded.get("plan")
    lint = lint_mod.lint_plan(plan, stays=loaded.get("stays"))
    result["lint"] = lint
    if getattr(args, "strict", False) and not lint["ok"]:
        result["ok"] = False
        result.setdefault("errors", []).extend(lint["errors"])
    _emit(result)
    return 0 if result["ok"] else 1


def cmd_status(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    _emit(workspace.status(args.slug))
    return 0


def cmd_sources(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    log = evidence_mod.EvidenceLog(workspace.dir_for(args.slug) / "sources.jsonl")
    records = log.all()
    _emit(
        {
            "count": len(records),
            "by_kind": {k: sum(1 for r in records if r.get("kind") == k) for k in evidence_mod.KINDS},
            "blocked": [r["id"] for r in records if r.get("status") == "blocked"],
            "urls": log.sources(),
            "records": records,
        }
    )
    return 0


def cmd_passmath(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    payload = _load_json(args.offers)
    for key in ("legs", "offers"):
        if key in payload and not _shape(payload[key], expect=list, what=key, where=args.offers, slug=args.slug):
            return 2
        for index, entry in enumerate(payload.get(key) or []):
            if not _shape(entry, expect=dict, what=f"{key}[{index}]", where=args.offers, slug=args.slug):
                return 2
            for money in ("price", "fare"):
                if money in entry and not _shape(entry[money], expect=dict,
                                                what=f"{key}[{index}].{money}", where=args.offers, slug=args.slug):
                    return 2
    legs = payload.get("legs") or []
    offers = payload.get("offers") or []
    if not offers:
        # `ranked(legs, [])` returns an empty list, and an empty list used to be reported as
        # `ok: true` — the transport arithmetic said it had run and passed when the file
        # named nothing to compare.
        _emit({"ok": False, "slug": args.slug,
               "error": "the offers file names no offers — nothing to compare a pass against"})
        return 1
    try:
        result = passmath.assess(legs, offers[0]) if len(offers) == 1 else {"ranked": passmath.ranked(legs, offers)}
    except passmath.PassMathError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 1
    _emit({"ok": True, **result})
    return 0


def cmd_rules(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    payload = _load_json(args.rules)
    if "dates" in payload and not _shape(payload["dates"], expect=list, what="dates", where=args.rules,
                                         slug=args.slug):
        return 2
    # A string here was iterated per character: `"dates": "2027-03-21"` produced ten "dates"
    # ("2", "0", "2", "7", …) and answered `ok: true`.
    for index, stamp in enumerate(payload.get("dates") or []):
        if not isinstance(stamp, str) or not rules_mod.is_iso_day(stamp):
            _emit({"ok": False, "slug": args.slug,
                   "error": f"{args.rules}: dates[{index}] must be an ISO date (YYYY-MM-DD), got {stamp!r}"})
            return 2
    if not (payload.get("dates") or []):
        # A green verdict over zero evaluated dates is the mirror of `{"rules": {}}`, which
        # is refused: the command exists to say whether a date is covered.
        _emit({"ok": False, "slug": args.slug,
               "error": "the rules file names no dates — nothing to resolve the rules against"})
        return 1
    rule_map = payload.get("rules")
    if not _shape(rule_map, expect=dict, what="rules", where=args.rules, slug=args.slug):
        return 2
    if not rule_map:
        # `{"rules": {}}` used to answer `ok: true` — a green verdict about no rules at all,
        # on the one check that decides whether an entry or tax-refund rule applies.
        _emit({"ok": False, "slug": args.slug,
               "error": "the rules file names no rules — nothing to resolve against the travel dates"})
        return 1
    for key, versions in rule_map.items():
        if not _shape(versions, expect=list, what=f"rules.{key}", where=args.rules, slug=args.slug):
            return 2
        for index, version in enumerate(versions):
            if not _shape(version, expect=dict, what=f"rules.{key}[{index}]", where=args.rules, slug=args.slug):
                return 2
    try:
        sets = [rules_mod.rule(key, versions) for key, versions in rule_map.items()]
    except rules_mod.RuleError as exc:
        # A malformed rule set used to raise out of the command as a traceback, which is
        # the one thing this CLI promises never to do.
        _emit({"ok": False, "slug": args.slug, "error": str(exc)})
        return 2
    result = rules_mod.timeline(sets, payload.get("dates") or [])
    _emit(result)
    return 0 if result["ok"] else 1


def cmd_pricecards(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    data = workspace.load(args.slug)
    text = pricecards_mod.build(args.slug, data["request"] or {}, data["skeleton"] or {},
                                data["plan"] or {}, data["options"] or {})
    target = workspace.dir_for(args.slug) / "pricecards.md"
    target.write_text(text, encoding="utf-8")
    _emit({"slug": args.slug, "pricecards": "data/trips/" + args.slug + "/pricecards.md",
           "cards": text.count("\n## "), "bytes": len(text.encode("utf-8"))})
    return 0


def _stages_done(history: Path) -> tuple[list[str], list[int]]:
    """The stages the run has finished, and any line of the log that is not a stage.

    The log is append-only and a host tool can write to it; a `null` or a list used to come
    back as `TypeError: 'NoneType' object is not subscriptable` from `advance` and `clock`.
    A broken line is named by number instead, and the readable ones still count.
    """
    done: list[str] = []
    broken: list[int] = []
    if not history.is_file():
        return done, broken
    for number, line in enumerate(history.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            broken.append(number)
            continue
        stage = entry.get("stage") if isinstance(entry, dict) else None
        if stage and stage not in done:
            done.append(str(stage))
        elif not stage:
            broken.append(number)
    return done, broken


def cmd_advance(args) -> int:
    import datetime as _dt

    if not _require_workspace(args.slug):
        return 2
    history = workspace.dir_for(args.slug) / "history.jsonl"
    # Read before writing: a command that refuses must not have changed the state it refused.
    _, broken = _stages_done(history)
    line = json.dumps({"stage": args.stage, "note": args.note,
                       "at": _dt.datetime.now(_dt.UTC).replace(microsecond=0).isoformat()})
    with history.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    done, _ = _stages_done(history)
    # A resume re-runs a stage, and the log is append-only by design — but the *report* of
    # what finished is a set: "Stages finished: intake, intake" is not progress.
    _emit({"slug": args.slug, "stages_done": done,
           "stages_remaining": [s for s in limits.STAGES if s not in done],
           **({"history_lines_not_stages": broken} if broken else {})})
    return 0


def cmd_clock(args) -> int:
    import datetime as _dt

    if not _require_workspace(args.slug):
        return 2
    if args.limit_minutes < 1:
        # A limit of zero or less is not a limit: it wrote a PARTIAL.md reading
        # "0.0 minutes of 0" beside `over_limit: true`.
        _emit({"ok": False, "slug": args.slug,
               "error": f"--limit-minutes must be at least one minute, got {args.limit_minutes}"})
        return 2
    data = workspace.load(args.slug)
    history = workspace.dir_for(args.slug) / "history.jsonl"
    done, broken = _stages_done(history)
    request = data["request"] or {}
    partial = workspace.dir_for(args.slug) / "PARTIAL.md"
    superseded = None
    if args.new_run:
        # A resumed run measures its own window. The previous window's partial plan is kept
        # under a dated name: it was true when it was written, and it is not this run's.
        now = _dt.datetime.now(_dt.UTC).replace(microsecond=0)
        request = {**request, "run_started_at": now.isoformat()}
        workspace.write(args.slug, "request.json", request)
        if partial.is_file():
            stamp = now.isoformat().replace(":", "").replace("-", "")[:15]
            kept = partial.with_name(f"PARTIAL-{stamp}.md")
            partial.rename(kept)
            superseded = f"data/trips/{args.slug}/{kept.name}"
    started = args.started_at or request.get("run_started_at") or request.get("created_at")
    result = limits.clock(started, limit_minutes=args.limit_minutes, stages_done=done)
    if broken:
        result["history_lines_not_stages"] = broken
    if superseded:
        result["previous_partial_kept"] = superseded
    if result["over_limit"]:
        partial.write_text(limits.partial_plan(args.slug, result), encoding="utf-8")
        result["partial_plan"] = f"data/trips/{args.slug}/PARTIAL.md"
    _emit(result)
    return 1 if result["over_limit"] else 0


def cmd_fetch(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    data = workspace.load(args.slug)
    log = data["evidence"]
    try:
        if args.what == "fx":
            symbols = tuple(s.strip().upper() for s in (args.symbols or "USD").split(",") if s.strip())
            table = fetch_mod.fx_rates(args.base, symbols)
            claim = (
                f"Reference rates published for {table['date']}: {table['base']} → "
                + ", ".join(f"1 {table['base']} = {rate} {code}" for code, rate in table["rates"].items())
                + ". Published daily rates, not a card or ATM rate: the spread is still unknown spend."
            )
            url = fetch_mod.FX.format(base=args.base.upper(), symbols=",".join(symbols))
            record = log.commit(claim=claim, url=url, source="published reference rates (keyless)",
                             kind="fetched", fact="background")
            _emit({"ok": True, "slug": args.slug, "what": "fx", "recorded": record["id"],
                   "date": table["date"], "rates": table["rates"], "url": url})
            return 0
        if args.what == "wikivoyage":
            summary = fetch_mod.wikivoyage_summary(args.title)
            claim = (
                f"Guide context for {summary['title']}: {summary['extract'][:400]}"
                f" [{summary['licence']}]"
            )
            record = log.commit(claim=claim, url=summary["url"] or fetch_mod.WIKIVOYAGE.format(lang="en", title=args.title),
                             source="Wikivoyage summary endpoint (keyless, CC BY-SA)", kind="fetched",
                             fact="background")
            _emit({"ok": True, "slug": args.slug, "what": "wikivoyage", "recorded": record["id"],
                   "title": summary["title"], "url": summary["url"]})
            return 0
        if args.what == "pois":
            found = fetch_mod.pois(args.lat, args.lon, radius_m=args.radius, key=args.key,
                                   value=args.value, limit=args.limit)
            claim = (
                f"{len(found)} {args.value} within {args.radius} m of {args.lat},{args.lon} in OpenStreetMap: "
                + "; ".join(f"{p['name']} ({p['kind']})" for p in found[:10])
                + ". © OpenStreetMap contributors (ODbL). Existence only — no hours, no price, no booking."
            )
            url = fetch_mod.OVERPASS.format(query="(query recorded in the claim)")
            record = log.commit(claim=claim, url=url, source="OpenStreetMap via Overpass (keyless, ODbL)",
                             kind="fetched", fact="background")
            _emit({"ok": True, "slug": args.slug, "what": "pois", "recorded": record["id"],
                   "count": len(found), "sample": found[:5]})
            return 0
        if args.what == "holidays":
            url = fetch_mod.HOLIDAYS.format(year=args.year, country=args.country.upper())
            items = fetch_mod.holidays(args.country, args.year)
            months = [args.month] if args.month else []
            picked = [i for i in items if not months or int(str(i["date"])[5:7]) in months]
            claim = (
                f"{len(picked)} public holidays recorded for {args.country.upper()} in {args.year}"
                + (f" in month(s) {', '.join(str(m) for m in months)}" if months else "")
                + ": " + "; ".join(f"{i['date']} {i['name']}" for i in picked[:10])
                + ". A national list does not settle a city's shop or museum hours: check the official authority when a closure matters."
            )
            record = log.commit(claim=claim, url=url,
                             source="date.nager.at public-holidays endpoint (keyless, not the authority)",
                             kind="fetched", fact="background")
            _emit({"ok": True, "slug": args.slug, "what": "holidays", "recorded": record["id"],
                   "count": len(picked), "sample": picked[:5], "url": url})
            return 0
        normals = fetch_mod.climate_normals(args.lat, args.lon, args.start, args.end)
        # Climate normals default to the month the trip ends in: the point of the number is
        # the weather the traveller will meet.
        month = args.month or int(str(args.end)[5:7])
        summary = fetch_mod.month_summary(normals, month)
        url = fetch_mod.CLIMATE.format(lat=args.lat, lon=args.lon, start=args.start, end=args.end)
        units = normals.get("units") or {}
        claim = (
            f"Climate normals at {args.lat},{args.lon} over {args.start}–{args.end}: month {month} "
            f"mean temperature {summary['mean_temperature']} {units.get('temperature_2m_mean') or ''}, "
            f"normal monthly precipitation {summary['precipitation_total']} {units.get('precipitation_sum') or ''} "
            f"across {summary['samples']} sample(s). A normal, not a forecast."
        )
        record = log.commit(claim=claim, url=url, source="open-meteo archive endpoint (keyless)",
                         kind="fetched", fact="background")
        _emit({"ok": True, "slug": args.slug, "what": "climate", "recorded": record["id"],
               "summary": summary, "units": units, "url": url})
        return 0
    except fetch_mod.FetchError as exc:
        _emit({"ok": False, "slug": args.slug, "what": args.what, "error": str(exc)})
        return 1


def cmd_media(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    try:
        entry = media_mod.record_image(
            paths.data_dir(), args.slug, args.file, licence=args.licence,
            source_url=args.source_url, author=args.author, title=args.title,
        )
    except media_mod.LicenceError as exc:
        _emit({"ok": False, "slug": args.slug, "error": str(exc)})
        return 2
    target = media_mod.path_for(paths.data_dir(), args.slug)
    _emit({"slug": args.slug, "recorded": entry,
           "file": str(target.relative_to(paths.data_dir().parent))})
    return 0


def cmd_retention(args) -> int:
    _emit(media_mod.retention_report(paths.data_dir(), keep_trips=args.keep))
    return 0


def _compare_stay_group(group: dict, *, known_ids: set[str], where: str) -> dict:
    """Build one city/date comparison and preserve every displayed decision."""
    candidates = group.get("candidates") or []
    if not candidates:
        raise stay_mod.StayError(f"{where}: no candidates")
    for key in ("nights", "party"):
        if not group.get(key):
            raise stay_mod.StayError(
                f"{where}: must state {key} — every candidate is priced for one stay "
                "of one length for one party")
    built = []
    for index, item in enumerate(candidates):
        if not isinstance(item, dict):
            raise stay_mod.StayError(f"{where}: candidates[{index}] must be an object")
        for money in ("price", "fees", "deposit"):
            if money in item and not isinstance(item[money], dict):
                raise stay_mod.StayError(f"{where}: candidates[{index}].{money} must be an object")
        for rid in item.get("evidence") or []:
            if rid not in known_ids:
                raise stay_mod.StayError(
                    f"{where}: candidates[{index}] cites {rid!r}, which is not in sources.jsonl")
        built.append(stay_mod.candidate(
            item.get("kind", "hotel"), str(item.get("name") or "unnamed"),
            price=item.get("price") or {}, basis=item.get("basis", ""),
            nights=item.get("nights", group["nights"]),
            party=item.get("party", group["party"]),
            fees=item.get("fees"), deposit=item.get("deposit"),
            kitchen=bool(item.get("kitchen")), min_nights=item.get("min_nights"),
            cancellation=item.get("cancellation"), private=item.get("private"),
            url=item.get("url"), evidence=item.get("evidence"),
            provider=item.get("provider"), room_type=item.get("room_type"),
            beds=item.get("beds"), distance=item.get("distance"),
            included=item.get("included"), rating=item.get("rating"),
            book_url=item.get("book_url"), terms_url=item.get("terms_url"),
            price_complete=item.get("price_complete"), image=item.get("image"),
        ))
    comparison = stay_mod.compare(built, currency=group.get("currency"))
    result = stay_mod.verdict(
        comparison,
        preferences=group.get("preferences"),
        food_saving_per_person_per_day=group.get("food_saving_per_person_per_day"),
    )
    return {
        "plan_id": str(group.get("plan_id") or "").strip(),
        "city": str(group.get("city") or "").strip(),
        "checkin": group.get("checkin"),
        "checkout": group.get("checkout"),
        "currency": comparison["currency"],
        "nights": comparison["nights"],
        "party": comparison["party"],
        "spread": comparison["spread"],
        "preferences": group.get("preferences") or {},
        "candidates": [
            {"rank": row["rank"], "kind": row["kind"], "name": row["name"],
             "provider": row.get("provider"), "room_type": row.get("room_type"),
             "beds": row.get("beds"), "distance": row.get("distance"),
             "included": row.get("included"), "rating": row.get("rating"),
             "total": row["effective"]["total"], "per_person": row["effective"]["per_person"],
             "per_night": row["effective"]["per_night"],
             "per_person_per_night": row["effective"]["per_person_per_night"],
             "private": row["private"], "kitchen": row["kitchen"],
             "cancellation": row["cancellation"], "url": row["url"],
             "book_url": row.get("book_url"), "terms_url": row.get("terms_url"),
             "price_complete": row.get("price_complete"),
             "image": row.get("image") or {},
             "evidence": list(row["evidence"] or [])}
            for row in comparison["rows"]
        ],
        "choice": result["choice"], "why": result["why"], "notes": result["notes"],
        "disqualified": result["disqualified"], "caveat": result["caveat"],
    }


def cmd_stay(args) -> int:
    """Compare stays across types from a candidates file, and say which to take."""
    if not _require_workspace(args.slug):
        return 2
    payload = _load_json(args.candidates)
    known_ids = {record["id"] for record in workspace.load(args.slug)["evidence"].all()}
    groups = payload.get("stays") if isinstance(payload.get("stays"), list) else None
    if groups is not None:
        if not groups:
            _emit({"ok": False, "error": "the candidates file has no city stays"})
            return 2
        import datetime as _dt

        try:
            artifacts = []
            for index, group in enumerate(groups):
                if not isinstance(group, dict):
                    raise stay_mod.StayError(f"stays[{index}] must be an object")
                artifacts.append(_compare_stay_group(
                    group, known_ids=known_ids, where=f"stays[{index}]"))
        except stay_mod.StayError as exc:
            _emit({"ok": False, "error": str(exc)})
            return 1
        stays = {
            "schema": 2,
            "slug": args.slug,
            "as_of": _dt.datetime.now(_dt.UTC).date().isoformat(),
            "stays": artifacts,
        }
        written = workspace.dir_for(args.slug) / "stays.json"
        written.write_text(json.dumps(stays, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        ok = all(group.get("choice") for group in artifacts)
        _emit({
            "ok": ok,
            "stays": f"data/trips/{args.slug}/stays.json",
            "city_groups": [
                {
                    "city": group["city"], "checkin": group["checkin"],
                    "checkout": group["checkout"], "nights": group["nights"],
                    "currency": group["currency"], "spread": group["spread"],
                    "choice": group["choice"], "why": group["why"],
                    "candidates": group["candidates"],
                }
                for group in artifacts
            ],
        })
        return 0 if ok else 1

    candidates = payload.get("candidates") or []
    if not candidates:
        print("the candidates file has no candidates", file=sys.stderr)
        return 2
    for key in ("nights", "party"):
        if not payload.get(key):
            # A missing `nights` used to default to 1, so every per-night figure in the
            # comparison was the whole stay divided by one night.
            _emit({"ok": False, "slug": args.slug,
                   "error": f"the candidates file must state {key} — every candidate is priced "
                            "for one stay of one length for one party"})
            return 2
    for index, item in enumerate(candidates):
        if not _shape(item, expect=dict, what=f"candidates[{index}]", where=args.candidates, slug=args.slug):
            return 2
        for money in ("price", "fees", "deposit"):
            if money in item and not _shape(item[money], expect=dict,
                                            what=f"candidates[{index}].{money}", where=args.candidates, slug=args.slug):
                return 2
        # The citation is checked where it is written. `check` does not open `stays.json`
        # (documented), so an id that does not exist used to reach the page as nine
        # "(missing)" spans under a green gate.
        for rid in item.get("evidence") or []:
            if rid not in known_ids:
                _emit({"ok": False, "slug": args.slug,
                       "error": f"candidates[{index}] cites {rid!r}, which is not in sources.jsonl "
                                "— record it first (`trip.py record`) or fix the id"})
                return 2
    try:
        built = []
        for item in candidates:
            built.append(stay_mod.candidate(
                item.get("kind", "hotel"), str(item.get("name") or "unnamed"),
                price=item.get("price") or {}, basis=item.get("basis", ""),
                nights=item.get("nights", payload["nights"]),
                party=item.get("party", payload["party"]),
                fees=item.get("fees"), deposit=item.get("deposit"),
                kitchen=bool(item.get("kitchen")), min_nights=item.get("min_nights"),
                cancellation=item.get("cancellation"), private=item.get("private"),
                url=item.get("url"), evidence=item.get("evidence"),
                provider=item.get("provider"), room_type=item.get("room_type"),
                beds=item.get("beds"), distance=item.get("distance"),
                included=item.get("included"), rating=item.get("rating"),
                book_url=item.get("book_url"), terms_url=item.get("terms_url"),
                price_complete=item.get("price_complete"), image=item.get("image"),
            ))
        comparison = stay_mod.compare(built, currency=payload.get("currency"))
        result = stay_mod.verdict(
            comparison,
            preferences=payload.get("preferences"),
            food_saving_per_person_per_day=payload.get("food_saving_per_person_per_day"),
        )
    except stay_mod.StayError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 1
    import datetime as _dt

    # The comparison is left behind, not only printed: the rendered plan and its
    # provenance both read it back, so which kind of stay was taken and what it beat
    # survives the terminal that produced it.
    stays = {
        "slug": args.slug,
        "as_of": _dt.datetime.now(_dt.UTC).date().isoformat(),
        "currency": comparison["currency"],
        "nights": comparison["nights"],
        "party": comparison["party"],
        "spread": comparison["spread"],
        "preferences": payload.get("preferences") or {},
        "candidates": [
            {"rank": row["rank"], "kind": row["kind"], "name": row["name"],
             "total": row["effective"]["total"], "per_person": row["effective"]["per_person"],
             "per_night": row["effective"]["per_night"],
             "per_person_per_night": row["effective"]["per_person_per_night"],
             "private": row["private"], "kitchen": row["kitchen"],
             "provider": row.get("provider"), "room_type": row.get("room_type"),
             "beds": row.get("beds"), "distance": row.get("distance"),
             "included": row.get("included"), "rating": row.get("rating"),
             "cancellation": row["cancellation"], "url": row["url"],
             "book_url": row.get("book_url"), "terms_url": row.get("terms_url"),
             "price_complete": row.get("price_complete"),
             "image": row.get("image") or {},
             "evidence": list(row["evidence"] or [])}
            for row in comparison["rows"]
        ],
        "choice": result["choice"], "why": result["why"], "notes": result["notes"],
        "disqualified": result["disqualified"], "caveat": result["caveat"],
    }
    written = workspace.dir_for(args.slug) / "stays.json"
    written.write_text(json.dumps(stays, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not result["choice"]:
        # A refusal, said with the ranking it came from: exit 1 (a gate), not 2 (usage).
        _emit({"ok": False, "slug": args.slug, "stays": "data/trips/" + args.slug + "/stays.json",
               "error": result["why"], "disqualified": result["disqualified"],
               "table": stays["candidates"]})
        return 1
    _emit({"ok": True,
           "stays": "data/trips/" + args.slug + "/stays.json",
           "comparison": {k: comparison[k] for k in ("currency", "nights", "party", "spread")},
           "table": [
               {"rank": row["rank"], "kind": row["kind"], "name": row["name"],
                "total": row["effective"]["total"], "per_person": row["effective"]["per_person"],
                "per_night": row["effective"]["per_night"], "private": row["private"],
                "kitchen": row["kitchen"], "cancellation": row["cancellation"],
                "provider": row.get("provider"), "room_type": row.get("room_type"),
                "book_url": row.get("book_url")}
               for row in comparison["rows"]
           ],
           "verdict": {k: result[k] for k in ("choice", "why", "notes", "caveat")},
           "disqualified": result["disqualified"]})
    return 0


def cmd_preferences(args) -> int:
    try:
        if args.action == "show":
            _emit({"ok": True, "profile": preferences_mod.load()})
            return 0
        if not args.file:
            _emit({"ok": False, "error": "preferences save requires --file"})
            return 2
        _emit({"ok": True, "profile": preferences_mod.save(args.file)})
        return 0
    except preferences_mod.PreferenceError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 2


def cmd_compare(args) -> int:
    """Rank the shortlist, and record which alternative was chosen — with a reason."""
    import datetime as _dt

    data = workspace.load(args.slug)
    alternatives = (data["options"] or {}).get("alternatives") or []
    party = len((data["request"] or {}).get("party") or []) or 1
    nights = skeleton_mod.nights_total(data["skeleton"] or {}) or 1
    try:
        ranking = compare_mod.rank(alternatives, party=party, nights=nights)
        if args.choose:
            plan = compare_mod.record(
                data["plan"] or {}, ranking, args.choose, args.why or "",
                at=_dt.datetime.now(_dt.UTC).replace(microsecond=0).isoformat())
            workspace.write(args.slug, "plan.json", plan)
    except compare_mod.CompareError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 1
    chosen = (workspace.load(args.slug)["plan"] or {}).get("chosen")
    _emit({"ok": True, "party": ranking["party"], "nights": ranking["nights"],
           "currency": ranking["currency"], "spread": ranking["spread"],
           "table": [{k: row[k] for k in ("rank", "id", "summary", "total", "per_person", "per_day", "terms")}
                     for row in ranking["rows"]],
           "chosen": chosen})
    return 0


def cmd_record(args) -> int:
    """Record one evidence line — the only way a price the owner read enters the plan."""
    if not _require_workspace(args.slug):
        return 2
    price = None
    if args.price_amount is not None:
        if not (args.price_currency and args.price_as_of):
            print("a price needs --price-currency and --price-as-of", file=sys.stderr)
            return 2
        if not math.isfinite(args.price_amount) or args.price_amount < 0:
            _emit({"ok": False, "slug": args.slug,
                   "error": f"--price-amount must be a finite number that is not negative, "
                            f"got {args.price_amount!r}"})
            return 2
        price = {
            "amount": args.price_amount,
            "currency": args.price_currency,
            "as_of": args.price_as_of,
            "terms": args.price_terms or "not read",
            "total_included": [part.strip() for part in (args.price_includes or "").split(",") if part.strip()],
        }
        if not price["total_included"]:
            print("a price must state what it includes (--price-includes \"taxes,bag\")", file=sys.stderr)
            return 2
    log = evidence_mod.EvidenceLog(workspace.dir_for(args.slug) / "sources.jsonl")
    try:
        # `commit`, not `add` + `save`: another command (a host tool, a second session) may
        # be writing the same spine, and this one reads it, allocates an id and writes it.
        record = log.commit(
            claim=args.claim, url=args.url, source=args.source or "", kind=args.kind,
            trust=args.trust, retrieved_at=args.retrieved_at, status=args.status, price=price,
            fact=args.fact, valid_from=getattr(args, "valid_from", None),
            valid_to=getattr(args, "valid_to", None),
        )
    except evidence_mod.EvidenceError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 1
    _emit({"ok": True, "id": record["id"], "kind": record["kind"], "status": record["status"],
           "has_price": bool(price), "url": record["url"]})
    return 0


def _export_pdf(html_path: Path, pdf_path: Path) -> tuple[bool, str]:
    """Render self-contained HTML to A4 PDF via headless Google Chrome."""
    import shutil
    import subprocess

    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not Path(chrome).is_file():
        chrome = shutil.which("chromium") or shutil.which("google-chrome") or ""
    if not chrome:
        return False, "headless Chrome/Chromium not found"
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not pdf_path.is_file():
        return False, (proc.stderr or proc.stdout or "chrome pdf failed").strip()[:300]
    return True, ""


def cmd_render(args) -> int:
    try:
        from render_trip_artifact import RenderError, render_checked  # noqa: PLC0415
    except ImportError:
        print("the artifact renderer is not in this build", file=sys.stderr)
        return 2
    if not _require_workspace(args.slug):
        return 2
    try:
        res = render_checked(
            args.slug,
            declared=list(getattr(args, "degradation", None) or []),
            edition=args.edition,
        )
    except RenderError as exc:
        _emit({"ok": False, "slug": args.slug, "error": str(exc)})
        return 2
    if getattr(args, "pdf", False):
        html_rel = res.get("artifact") or f"data/trips/{args.slug}/trip.html"
        html_path = paths.data_dir().parent / html_rel
        pdf_path = html_path.with_suffix(".pdf")
        ok, err = _export_pdf(html_path, pdf_path)
        if not ok:
            _emit({"ok": False, "slug": args.slug, "error": f"pdf_export_failed: {err}", **res})
            return 2
        res["pdf"] = str(pdf_path.relative_to(paths.data_dir().parent))
        res["pdf_bytes"] = pdf_path.stat().st_size
    _emit(res)
    return 0


def cmd_template(args) -> int:
    from tripdesk import lint as lint_mod  # noqa: PLC0415

    tpls = lint_mod.templates()
    kind = getattr(args, "kind", "all")
    if kind == "all":
        _emit({"ok": True, "templates": tpls})
    else:
        _emit({"ok": True, "kind": kind, "template": tpls[kind]})
    return 0


def cmd_approve_final(args) -> int:
    if not _require_workspace(args.slug):
        return 2
    try:
        approval = workspace.approve_final(args.slug, args.approved)
    except ValueError as exc:
        _emit({"ok": False, "slug": args.slug, "error": str(exc)})
        return 2
    _emit({
        "ok": True,
        "slug": args.slug,
        "approved_at": approval["approved_at"],
        "route": approval["route"],
        "total": approval["total"],
        "final_only": True,
    })
    return 0


def cmd_export(args) -> int:
    import shutil

    source = workspace.dir_for(args.slug)
    if not _require_workspace(args.slug):
        return 2
    target = Path(args.to).expanduser() / args.slug
    shutil.copytree(source, target, dirs_exist_ok=True)
    _emit({"exported": str(target), "from": str(source)})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="trip.py", description="Trip Desk workspace gate")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create a trip workspace")
    init.add_argument("slug")
    init.add_argument("--destination")
    init.add_argument("--country", action="append")
    init.add_argument("--route-shape")
    init.add_argument("--file", help="a request.json to seed the intake")
    init.add_argument("--comparison-mode", choices=("full_routes",),
                      help="require the full-route comparison gate (country-scale trips)")
    init.add_argument("--force", action="store_true",
                      help="start the trip over even though it already has an intake, profile or skeleton")
    init.set_defaults(func=cmd_init)

    prof = sub.add_parser("profile", help="read or set the destination profile")
    prof.add_argument("action", choices=("show", "set"))
    prof.add_argument("slug")
    prof.add_argument("--category")
    prof.add_argument("--value")
    prof.add_argument("--source", default="")
    prof.add_argument("--url")
    prof.add_argument("--reason")
    prof.add_argument("--retrieved-at", dest="retrieved_at")
    prof.add_argument("--valid-from", dest="valid_from")
    prof.add_argument("--valid-to", dest="valid_to")
    prof.set_defaults(func=cmd_profile)

    skel = sub.add_parser("skeleton", help="read, set or validate the route skeleton")
    skel.add_argument("action", choices=("show", "set"))
    skel.add_argument("slug")
    skel.add_argument("--file")
    skel.set_defaults(func=cmd_skeleton)

    pref = sub.add_parser(
        "preferences",
        help="read or save reusable traveller preferences shared across trips",
    )
    pref.add_argument("action", choices=("show", "save"))
    pref.add_argument("--file", help="a small JSON object of allowed preference fields")
    pref.set_defaults(func=cmd_preferences)

    for name, func, help_text in (
        ("check", cmd_check, "run the end-to-end gate"),
        ("status", cmd_status, "what the workspace holds"),
        ("sources", cmd_sources, "every evidence line, with its URL"),
        ("render", cmd_render, "build the HTML artifact and day cards"),
        ("approve-final", cmd_approve_final, "record the owner's approval for the full edition"),
    ):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("slug")
        if name == "check":
            cmd.add_argument("--strict", action="store_true", help="fail if anti-slop cliché lint finds errors")
        if name == "render":
            # A degradation the workspace cannot show: whether Ego Lite is installed and
            # connected is a fact about the host, so the agent that knows declares it and the
            # page and `render.json` carry it. The other two labels are derived from files.
            cmd.add_argument("--degradation", action="append",
                             choices=("browser-unavailable", "heuristic-only", "partial"),
                             help="a degradation to record on the page and in render.json: "
                                  "browser-unavailable means Ego Lite is not installed or connected")
            cmd.add_argument(
                "--edition",
                choices=("full", "pocket", "culture"),
                default="pocket",
                help="pocket (default) writes the reviewable carried field guide; "
                     "culture writes the full on-location cultural guide; full writes "
                     "the audit edition and must be requested only after review",
            )
            cmd.add_argument(
                "--pdf",
                action="store_true",
                help="also export a vector A4 PDF with clickable links via headless Chrome",
            )
        if name == "approve-final":
            cmd.add_argument(
                "--approved",
                required=True,
                help="the owner's exact approval wording for this route, price and location set",
            )
        cmd.set_defaults(func=func)

    pm = sub.add_parser("passmath", help="pass versus point-to-point")
    pm.add_argument("slug")
    pm.add_argument("--offers", required=True)
    pm.set_defaults(func=cmd_passmath)

    rules_cmd = sub.add_parser("rules", help="what applies on each travel date")
    rules_cmd.add_argument("slug")
    rules_cmd.add_argument("--rules", required=True)
    rules_cmd.set_defaults(func=cmd_rules)

    cards = sub.add_parser("pricecards", help="prepare the searches the plan could not run itself")
    cards.add_argument("slug")
    cards.set_defaults(func=cmd_pricecards)

    advance = sub.add_parser("advance", help="record a finished stage")
    advance.add_argument("slug")
    advance.add_argument("--stage", required=True, choices=limits.STAGES)
    advance.add_argument("--note", default="")
    advance.set_defaults(func=cmd_advance)

    clock = sub.add_parser("clock", help="elapsed time against the run limit")
    clock.add_argument("slug")
    clock.add_argument("--limit-minutes", dest="limit_minutes", type=int,
                       default=limits.DEFAULT_LIMIT_MINUTES,
                       help="the run's wall-clock window in minutes, at least 1")
    clock.add_argument("--new-run", action="store_true",
                       help="this is a new run: start the window now and keep any earlier PARTIAL.md under a dated name")
    clock.add_argument("--started-at", dest="started_at",
                       help="judge this window instead of the recorded one (ISO timestamp)")
    clock.set_defaults(func=cmd_clock)

    fetch_cmd = sub.add_parser("fetch", help="record keyless facts: holidays, climate, fx, guide context, POIs")
    fetch_cmd.add_argument("slug")
    fetch_cmd.add_argument("--what", required=True, choices=("holidays", "climate", "fx", "wikivoyage", "pois"))
    fetch_cmd.add_argument("--country", default="PT")
    fetch_cmd.add_argument("--year", type=int, default=2027)
    fetch_cmd.add_argument("--month", type=int, default=None,
                           help="holidays: filter to this month (default: the whole year); "
                                "climate: the month to summarise (default: the month --end falls in)")
    fetch_cmd.add_argument("--lat", type=float, default=0.0)
    fetch_cmd.add_argument("--lon", type=float, default=0.0)
    fetch_cmd.add_argument("--start", default="2015-01-01")
    fetch_cmd.add_argument("--end", default="2024-12-31")
    fetch_cmd.add_argument("--base", default="EUR")
    fetch_cmd.add_argument("--symbols", default="USD")
    fetch_cmd.add_argument("--title", default="")
    fetch_cmd.add_argument("--radius", type=int, default=800)
    fetch_cmd.add_argument("--key", default="tourism")
    fetch_cmd.add_argument("--value", default="museum")
    fetch_cmd.add_argument("--limit", type=int, default=20)
    fetch_cmd.set_defaults(func=cmd_fetch)

    media_cmd = sub.add_parser("media", help="record an image's licence beside it")
    media_cmd.add_argument("slug")
    media_cmd.add_argument("--file", required=True)
    media_cmd.add_argument("--licence", required=True)
    media_cmd.add_argument("--source-url", dest="source_url", required=True)
    media_cmd.add_argument("--author")
    media_cmd.add_argument("--title")
    media_cmd.set_defaults(func=cmd_media)

    retention = sub.add_parser("retention", help="what exceeds the keep-window or the media cap (report only)")
    retention.add_argument("--keep", type=int, default=media_mod.KEEP_TRIPS)
    retention.set_defaults(func=cmd_retention)

    stay = sub.add_parser("stay", help="compare stays across types and say which to take")
    stay.add_argument("slug")
    stay.add_argument("--candidates", required=True, help="a JSON file of candidate stays")
    stay.set_defaults(func=cmd_stay)

    compare = sub.add_parser("compare", help="rank the shortlist and record the choice")
    compare.add_argument("slug")
    compare.add_argument("--choose", help="the alternative id to record as chosen")
    compare.add_argument("--why", help="why this one, in your own words (required with --choose)")
    compare.set_defaults(func=cmd_compare)

    record = sub.add_parser("record", help="record one evidence line (a price you read, a rule, a fact)")
    record.add_argument("slug")
    record.add_argument("--claim", required=True)
    record.add_argument("--source", default="")
    record.add_argument("--url")
    record.add_argument("--kind", default="fetched", choices=evidence_mod.KINDS)
    record.add_argument("--fact", default=None, choices=evidence_mod.FACT_TYPES,
                        help="what the line is about: venue (14 d), advisory (7 d) or background (30 d); "
                             "a price carries its own 24 h / 72 h bound")
    record.add_argument("--trust", default="not-applicable", choices=evidence_mod.TRUST)
    record.add_argument("--status", default="read", choices=evidence_mod.STATUS)
    record.add_argument("--retrieved-at", dest="retrieved_at")
    record.add_argument("--valid-from", dest="valid_from")
    record.add_argument("--valid-to", dest="valid_to")
    record.add_argument("--price-amount", dest="price_amount", type=float)
    record.add_argument("--price-currency", dest="price_currency")
    record.add_argument("--price-as-of", dest="price_as_of")
    record.add_argument("--price-terms", dest="price_terms")
    record.add_argument("--price-includes", dest="price_includes",
                        help="comma-separated: what the price covers")
    record.set_defaults(func=cmd_record)

    export = sub.add_parser("export", help="copy the workspace somewhere safe")
    export.add_argument("slug")
    export.add_argument("--to", required=True)
    export.set_defaults(func=cmd_export)

    tpl = sub.add_parser("template", help="print deterministic slot-filled JSON templates")
    tpl.add_argument("--kind", choices=("all", "request", "day_slot"), default="all")
    tpl.set_defaults(func=cmd_template)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except KeyError as exc:
        print(f"unknown category or field: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
