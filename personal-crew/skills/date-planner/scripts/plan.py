#!/usr/bin/env python3
"""Plan checker and state store for date-planner. Gate 3 and Gate 4.

The two things this script exists to do:

1. Do the arithmetic humans and models get wrong. Stop durations plus travel
   against the window. Arrival before last entry and before the kitchen closes.
   Buffers between stops. Total spend including tips and transit. A return trip
   that is still running. A rain plan for every outdoor stop. Every one of these
   is a number, and a number is checkable — so it is checked, not judged.

2. Refuse to book. Nothing is committed without --approved, and it exits 2
   without it. Money and another person's expectations are involved.

Usage
    python plan.py init
    python plan.py new --slug lisbon-friday --city Lisbon --date 2026-08-14 \\
        --budget 90 --party 2 --mood low-key
    python plan.py add-stop --slug lisbon-friday --name "Bar X" --kind drinks \\
        --arrive 19:15 --minutes 35 --cost 12 --travel-next 12 --travel-mode walk \\
        --verified 2026-07-28 --source "https://example.com" --closes 00:00
    python plan.py check state/plans/lisbon-friday.json
    python plan.py approve --slug lisbon-friday --approved
    python plan.py log --slug lisbon-friday --outcome good --note "..."
    python plan.py recall [--city Lisbon] [--limit 5]
    python plan.py partner set --likes "tiled facades" --avoid "loud rooms"
    python plan.py debrief --slug lisbon-friday
    python plan.py self-test

Exit codes
    0  success / plan is sound
    1  a check failed
    2  usage error, or a refusal (missing --approved)
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import shutil
import sys
import tempfile

from _shared.source_verification import (
    ISO_DATE_RE as ISO_DATE,
    age_days,
    parse_iso_date,
)

# --------------------------------------------------------------------------
# Thresholds. references/plan-craft.md owns these; SKILL.md wins on conflict.
# --------------------------------------------------------------------------

MIN_BUFFER_MIN = 15           # slack between stops
MIN_BUFFER_BOOKED_MIN = 25    # slack before a reservation
MAX_STOPS = 3                 # SKILL.md: two to three. Never four.
KITCHEN_MARGIN_MIN = 45       # be seated this long before the kitchen closes
LAST_ENTRY_MARGIN_MIN = 15    # arrive this long before last entry
BUDGET_TOLERANCE = 0.10       # 10% over is a warning, not a failure
TIP_RATE = 0.10               # added to food and drink when tips are expected
VERIFY_STALE_DAYS = 14        # hours checked longer ago than this are stale
MAX_TOTAL_MIN = 300           # a 5-hour plan is a day out, flag it

KINDS = ("dinner", "lunch", "drinks", "coffee", "activity", "culture",
         "outdoor", "walk", "show", "dessert", "other")
MOODS = ("low-key", "romantic", "adventurous", "cultured", "playful",
         "celebratory", "restorative", "long-distance", "repair", "general")
OUTCOMES = ("great", "good", "mixed", "poor", "cancelled")

HHMM = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")

FILES = {"history": "history.jsonl", "ideas": "ideas.jsonl"}
PARTNER = "partner.md"
PLANS_DIR = "plans"


def _make_output_safe():
    """Never crash while printing a finding.

    A Windows console defaults to cp1252, so echoing a flagged emoji or a smart
    quote raises UnicodeEncodeError and the script dies while reporting the very
    character it found. `errors="replace"` keeps the report readable and the exit
    code meaningful. No-op on a UTF-8 console.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except (ValueError, OSError):
            pass


_make_output_safe()


class UserError(Exception):
    pass


# --------------------------------------------------------------------------
# Rules, for --explain
# --------------------------------------------------------------------------

RULES = {
    "TIME001": "A stop's arrival is before the previous stop has finished. Stop "
               "duration plus travel time must fit before the next arrival. This "
               "is the error that produces plans nobody can actually walk.",
    "TIME002": "Buffer between stops is under %d minutes (%d before a booked "
               "stop). Slack is not waste: it absorbs a slow kitchen and it is "
               "where the conversation happens. references/plan-craft.md."
               % (MIN_BUFFER_MIN, MIN_BUFFER_BOOKED_MIN),
    "TIME003": "Arrival is after the venue's last entry, or too close to it. "
               "Verify the last-entry time, not just closing time — they differ "
               "at most museums and many kitchens.",
    "TIME004": "Seated less than %d minutes before the kitchen closes. Closing "
               "time is not the same as last order; a table taken 20 minutes "
               "before the kitchen shuts is a rushed meal."
               % KITCHEN_MARGIN_MIN,
    "TIME005": "The plan runs past the stated hard end time.",
    "TIME006": "The plan runs longer than %d minutes. That is a day out, not an "
               "evening. Cut a stop." % MAX_TOTAL_MIN,
    "TIME007": "A stop ends after the venue closes. Closing time is when the "
               "doors lock, not when you can still be sitting there — a plan "
               "that runs past it ends with someone stacking chairs.",
    "TIME008": "No return-trip check. Every plan states how the evening ends and "
               "whether the last service still runs. On a first date this is a "
               "safety feature, not a convenience.",
    "STOP001": "More than %d stops. A packed plan reads as a tour and cannot "
               "absorb a delay. references/plan-craft.md." % MAX_STOPS,
    "STOP002": "More than one booked stop. Two reservations in one evening is a "
               "schedule, and a schedule cannot bend.",
    "STOP003": "No stops at all. A plan with no stops is a mood board; nothing "
               "downstream can be checked, so every other rule is skipped.",
    "VERIFY001": "A stop has no verification source or date. GATE 2 has no "
                 "override: an unverified venue is either dropped or labelled "
               "'⚠ unverified — call first' in the output.",
    "VERIFY002": "Verification is over %d days old. Hours change, and places "
                 "close. Re-check." % VERIFY_STALE_DAYS,
    "VERIFY003": "A booked stop has no reservation lead time recorded. 'Book "
                 "this' without saying how far ahead is not actionable.",
    "MONEY001": "Estimated total exceeds the stated budget by more than %d%%."
                % int(BUDGET_TOLERANCE * 100),
    "MONEY002": "No budget was stated. Ask, or state the assumption in the plan.",
    "MONEY003": "A stop has no cost estimate. 'Free' is a valid answer; blank is "
                "not, because the budget cannot be checked.",
    "WEATHER001": "An outdoor stop has no rain alternative. In most cities that "
                  "is a coin flip. references/plan-craft.md.",
    "META001": "No mood set. Mood governs structure, not just venue choice.",
    "META002": "No city set. A plan without a city cannot be verified.",
    "META003": "The date is in the past. Usually a relative date was resolved "
               "against the wrong week, which also means every closure and "
               "opening-hour check was made for the wrong day.",
    "META004": "A dietary or accessibility constraint is recorded but no stop "
               "notes how it is met. That is the constraint failing silently at "
               "the table.",
}


# --------------------------------------------------------------------------
# Time helpers
# --------------------------------------------------------------------------

_NOW_OVERRIDE = None


def now():
    if _NOW_OVERRIDE is not None:
        return _NOW_OVERRIDE
    return datetime.datetime.now().replace(microsecond=0)


def stamp():
    return now().strftime("%Y-%m-%dT%H:%M:%S")


def today():
    return now().strftime("%Y-%m-%d")


def parse_date(text, field="date"):
    if parse_iso_date(text) is None:
        raise UserError(
            "%s must be an ISO date like 2026-08-14, got %r. \"Friday\" and "
            "\"next weekend\" are rejected on purpose: a stored plan outlives "
            "the conversation, and day-of-week is exactly what closures depend "
            "on." % (field, text))
    return parse_iso_date(text)


def parse_time(text, field="time"):
    """'19:15' -> minutes since midnight."""
    m = HHMM.match((text or "").strip())
    if not m:
        raise UserError("%s must be HH:MM in 24-hour form, got %r" % (field, text))
    return int(m.group(1)) * 60 + int(m.group(2))


def fmt_time(minutes):
    """Minutes since midnight -> 'HH:MM', wrapping past midnight."""
    minutes = int(round(minutes))
    day = minutes // 1440
    minutes %= 1440
    out = "%02d:%02d" % (minutes // 60, minutes % 60)
    return out + ("+1" if day else "")


def normalize_closing(close_min, open_min):
    """A closing time earlier than the opening time means after midnight."""
    if close_min is None:
        return None
    return close_min + 1440 if close_min < open_min else close_min


def wrap_past_midnight(arrive, prev_arrive):
    """A stop more than 12 h before the previous arrival is the next day.

    Plans cross midnight (dinner 22:00, bar 00:45), so clock times keep
    increasing: 00:45 after 23:30 is 00:45+1.
    """
    while prev_arrive is not None and arrive + 12 * 60 < prev_arrive:
        arrive += 1440
    return arrive


def evening_order(stop):
    """Sort key for stops: before 06:00 is after midnight, as normalize_cutoff reads it."""
    t = parse_time(stop["arrive"])
    return t + 1440 if t < 6 * 60 else t


def normalize_cutoff(cutoff_min, arrive_min):
    """Normalize a last-entry or kitchen-close time against an arrival.

    Unlike a closing time, a cutoff EARLIER than the arrival is the whole point
    of the check — "last entry 19:00, you arrive 19:15" is the failure being
    looked for. So it only wraps past midnight when the cutoff is genuinely in
    the small hours (before 06:00), which is how a late kitchen is written.
    Treating a cutoff like a closing time silently converted every
    arrive-too-late error into a pass.
    """
    if cutoff_min is None:
        return None
    if cutoff_min < 6 * 60 <= arrive_min:
        return cutoff_min + 1440
    return cutoff_min


def days_since(iso_date):
    parse_date(iso_date)
    return age_days(today(), iso_date)


# --------------------------------------------------------------------------
# Store
# --------------------------------------------------------------------------

class Store(object):
    def __init__(self, root):
        self.root = os.path.abspath(root)

    def path(self, *p):
        return os.path.join(self.root, *p)

    def exists(self):
        return os.path.isdir(self.path(PLANS_DIR))

    def require(self):
        if not self.exists():
            raise UserError("no state store at %s. Run `python plan.py init` first."
                            % self.root)

    def init(self):
        created = []
        for d in (self.root, self.path(PLANS_DIR)):
            if not os.path.isdir(d):
                os.makedirs(d)
                created.append(os.path.relpath(d, self.root) or ".")
        for name in FILES.values():
            p = self.path(name)
            if not os.path.exists(p):
                with open(p, "a", encoding="utf-8"):
                    pass
                created.append(name)
        if not os.path.exists(self.path(PARTNER)):
            with io.open(self.path(PARTNER), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(PARTNER_STUB)
            created.append(PARTNER)
        return created

    def plan_path(self, slug):
        if not re.match(r"^[a-z0-9][a-z0-9-]{1,60}$", slug or ""):
            raise UserError("slug must be lowercase-with-hyphens, got %r" % slug)
        return self.path(PLANS_DIR, slug + ".json")

    def load_plan(self, slug):
        p = self.plan_path(slug)
        if not os.path.isfile(p):
            raise UserError("no plan %r at %s. `plan.py new --slug %s ...` first."
                            % (slug, p, slug))
        with io.open(p, "r", encoding="utf-8") as fh:
            try:
                return json.load(fh)
            except ValueError as exc:
                raise UserError("%s is not valid JSON: %s" % (p, exc))

    def save_plan(self, plan):
        p = self.plan_path(plan["slug"])
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(plan, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        return p

    def append(self, key, record):
        with io.open(self.path(FILES[key]), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
        return record

    def read(self, key):
        p = self.path(FILES[key])
        if not os.path.exists(p):
            return []
        out = []
        with io.open(p, "r", encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        sys.stderr.write("warning: %s line %d is not valid JSON; skipped\n" % (FILES[key], n))
        return out

    def line_count(self, key):
        p = self.path(FILES[key])
        if not os.path.exists(p):
            return 0
        with io.open(p, "r", encoding="utf-8") as fh:
            return sum(1 for line in fh if line.strip())


PARTNER_STUB = """\
# Partner notes

A preferences file, not a dossier. Record what helps planning and nothing else.
Never health details, finances, third-party secrets, or anything the other
person would be unhappy to read. See references/ethics.md.

## Likes
- <specific things: a cuisine, a neighbourhood, a kind of evening>

## Avoid
- <loud rooms? crowds? surprises? late nights?>

## Constraints
dietary:        <none | vegetarian | allergies: ...>
accessibility:  <none | ...>
alcohol:        <fine | prefers not | none>
hard end time:  <usually none | weeknights by 23:00>

## What worked
- <date>  <what, and why it landed>

## Never repeat
- <what fell flat, and why>

## Dates that matter
- <ISO date>  <what it is>
"""


# --------------------------------------------------------------------------
# The checker
# --------------------------------------------------------------------------

class Finding(object):
    __slots__ = ("rule", "severity", "where", "message")

    def __init__(self, rule, severity, where, message):
        self.rule = rule
        self.severity = severity
        self.where = where
        self.message = message


def _f(findings, rule, severity, where, message):
    findings.append(Finding(rule, severity, where, message))


def check_plan(plan):
    """Return a list of Findings. ERROR blocks, WARN needs a justification."""
    findings = []
    stops = plan.get("stops") or []

    # --- metadata -------------------------------------------------------
    if not plan.get("city"):
        _f(findings, "META002", "ERROR", "plan", "no city set")
    if not plan.get("mood"):
        _f(findings, "META001", "WARN", "plan", "no mood set")
    elif plan["mood"] not in MOODS:
        _f(findings, "META001", "WARN", "plan",
           "mood %r is not one of the nine (%s)" % (plan["mood"], ", ".join(MOODS)))
    if plan.get("date"):
        try:
            if parse_date(plan["date"]) < now().date():
                _f(findings, "META003", "WARN", "plan",
                   "the date %s is in the past" % plan["date"])
        except UserError as exc:
            _f(findings, "META003", "ERROR", "plan", str(exc))

    budget = plan.get("budget")
    if budget in (None, "", 0):
        _f(findings, "MONEY002", "WARN", "plan",
           "no budget stated — ask, or write the assumption at the top of the plan")

    # --- stop count -----------------------------------------------------
    if not stops:
        _f(findings, "STOP003", "ERROR", "plan", "no stops")
        return findings
    if len(stops) > MAX_STOPS:
        _f(findings, "STOP001", "ERROR", "plan",
           "%d stops; the maximum is %d" % (len(stops), MAX_STOPS))
    booked = [s for s in stops if s.get("booked")]
    if len(booked) > 1:
        _f(findings, "STOP002", "WARN", "plan",
           "%d booked stops: %s" % (len(booked),
                                    ", ".join(s.get("name", "?") for s in booked)))

    # --- per-stop and sequencing ---------------------------------------
    prev_end = None
    prev_arrive = None
    prev_name = None
    prev_travel = 0
    total_cost = 0.0
    tipped_cost = 0.0
    first_arrive = None
    last_end = None

    for i, s in enumerate(stops):
        name = s.get("name") or "stop %d" % (i + 1)
        where = "stop %d (%s)" % (i + 1, name)

        try:
            arrive = parse_time(s.get("arrive", ""), "arrive")
        except UserError as exc:
            _f(findings, "TIME001", "ERROR", where, str(exc))
            continue
        # A plan that crosses midnight keeps increasing minutes, so a later stop
        # with a smaller clock time is the next day.
        arrive = wrap_past_midnight(arrive, prev_arrive)
        prev_arrive = arrive
        minutes = int(s.get("minutes") or 0)
        end = arrive + minutes
        if first_arrive is None:
            first_arrive = arrive
        last_end = end

        # Sequencing
        if prev_end is not None:
            gap = arrive - (prev_end + prev_travel)
            need = MIN_BUFFER_BOOKED_MIN if s.get("booked") else MIN_BUFFER_MIN
            if gap < 0:
                _f(findings, "TIME001", "ERROR", where,
                   "arrives %s but %s ends %s and travel is %d min — short by %d min"
                   % (fmt_time(arrive), prev_name, fmt_time(prev_end),
                      prev_travel, -gap))
            elif gap < need:
                _f(findings, "TIME002", "WARN", where,
                   "only %d min of slack after travel (want >= %d%s)"
                   % (gap, need, ", booked stop" if s.get("booked") else ""))

        # Venue hours
        opens = s.get("opens")
        closes = s.get("closes")
        if closes:
            try:
                close_min = normalize_closing(parse_time(closes, "closes"),
                                              arrive % 1440)
                close_abs = close_min + (arrive // 1440) * 1440
                if end > close_abs:
                    _f(findings, "TIME007", "ERROR", where,
                       "ends %s but the venue closes %s"
                       % (fmt_time(end), fmt_time(close_abs)))
            except UserError as exc:
                _f(findings, "TIME007", "ERROR", where, str(exc))
        if opens:
            try:
                open_min = parse_time(opens, "opens") + (arrive // 1440) * 1440
                if arrive < open_min:
                    _f(findings, "TIME003", "ERROR", where,
                       "arrives %s but the venue opens %s"
                       % (fmt_time(arrive), fmt_time(open_min)))
            except UserError as exc:
                _f(findings, "TIME003", "ERROR", where, str(exc))

        last_entry = s.get("last_entry")
        if last_entry:
            try:
                le = normalize_cutoff(parse_time(last_entry, "last_entry"),
                                      arrive % 1440) + (arrive // 1440) * 1440
                if arrive > le:
                    _f(findings, "TIME003", "ERROR", where,
                       "arrives %s, after last entry %s"
                       % (fmt_time(arrive), fmt_time(le)))
                elif le - arrive < LAST_ENTRY_MARGIN_MIN:
                    _f(findings, "TIME003", "WARN", where,
                       "arrives only %d min before last entry %s"
                       % (le - arrive, fmt_time(le)))
            except UserError as exc:
                _f(findings, "TIME003", "ERROR", where, str(exc))

        kitchen = s.get("kitchen_closes")
        if kitchen:
            try:
                kc = normalize_cutoff(parse_time(kitchen, "kitchen_closes"),
                                      arrive % 1440) + (arrive // 1440) * 1440
                if arrive > kc:
                    _f(findings, "TIME004", "ERROR", where,
                       "seated %s, after the kitchen closes %s"
                       % (fmt_time(arrive), fmt_time(kc)))
                elif kc - arrive < KITCHEN_MARGIN_MIN:
                    _f(findings, "TIME004", "WARN", where,
                       "seated only %d min before the kitchen closes %s (want >= %d)"
                       % (kc - arrive, fmt_time(kc), KITCHEN_MARGIN_MIN))
            except UserError as exc:
                _f(findings, "TIME004", "ERROR", where, str(exc))

        # Verification — Gate 2
        if not s.get("verified") or not s.get("source"):
            if s.get("unverified_ok"):
                _f(findings, "VERIFY001", "WARN", where,
                   "unverified, and marked as such — it must be labelled "
                   "'⚠ unverified — call first' in the output")
            else:
                _f(findings, "VERIFY001", "ERROR", where,
                   "no verification source or date (Gate 2 has no override)")
        else:
            try:
                age = days_since(s["verified"])
                if age > VERIFY_STALE_DAYS:
                    _f(findings, "VERIFY002", "WARN", where,
                       "verified %d days ago (%s)" % (age, s["verified"]))
                elif age < 0:
                    _f(findings, "VERIFY002", "WARN", where,
                       "verification date %s is in the future" % s["verified"])
            except UserError as exc:
                _f(findings, "VERIFY002", "ERROR", where, str(exc))

        if s.get("booked") and not s.get("book_lead"):
            _f(findings, "VERIFY003", "WARN", where,
               "booked but no lead time recorded — say how far ahead")

        # Money
        cost = s.get("cost")
        if cost is None:
            _f(findings, "MONEY003", "WARN", where,
               "no cost estimate (use 0 for free, not blank)")
        else:
            total_cost += float(cost)
            if (s.get("kind") in ("dinner", "lunch", "drinks", "dessert", "coffee")
                    and plan.get("tips_expected", True)):
                tipped_cost += float(cost) * TIP_RATE

        # Weather
        if s.get("kind") in ("outdoor", "walk") or s.get("outdoor"):
            if not s.get("rain_alternative"):
                _f(findings, "WEATHER001", "ERROR", where,
                   "outdoor with no rain alternative")

        prev_end = end
        prev_name = name
        prev_travel = int(s.get("travel_next") or 0)

    # --- window and totals ---------------------------------------------
    if plan.get("hard_end") and last_end is not None:
        try:
            he = parse_time(plan["hard_end"], "hard_end")
            if first_arrive is not None and he < first_arrive % 1440:
                he += 1440
            he += (first_arrive // 1440) * 1440 if first_arrive else 0
            if last_end > he:
                _f(findings, "TIME005", "ERROR", "plan",
                   "ends %s, past the hard end %s"
                   % (fmt_time(last_end), fmt_time(he)))
        except UserError as exc:
            _f(findings, "TIME005", "ERROR", "plan", str(exc))

    if first_arrive is not None and last_end is not None:
        span = last_end - first_arrive
        if span > MAX_TOTAL_MIN:
            _f(findings, "TIME006", "WARN", "plan",
               "%d minutes end to end (%.1f hours)" % (span, span / 60.0))

    if not plan.get("return_trip"):
        _f(findings, "TIME008", "WARN", "plan",
           "no return-trip note — state how the evening ends and whether the "
           "last service still runs")

    transit = float(plan.get("transit_cost") or 0)
    estimated = total_cost + tipped_cost + transit
    plan["_estimated_total"] = round(estimated, 2)
    if budget:
        limit = float(budget) * (1 + BUDGET_TOLERANCE)
        if estimated > limit:
            _f(findings, "MONEY001", "ERROR", "plan",
               "estimated %.2f (stops %.2f + tips %.2f + transit %.2f) vs budget "
               "%.2f" % (estimated, total_cost, tipped_cost, transit, float(budget)))
        elif estimated > float(budget):
            _f(findings, "MONEY001", "WARN", "plan",
               "estimated %.2f is over the %.2f budget but within %d%%"
               % (estimated, float(budget), int(BUDGET_TOLERANCE * 100)))

    # --- constraints ----------------------------------------------------
    constraints = plan.get("constraints") or []
    if constraints:
        notes = " ".join(json.dumps(s, ensure_ascii=False) for s in stops).lower()
        for c in constraints:
            token = re.sub(r"[^a-z]+", "", str(c).lower())[:12]
            if token and token not in re.sub(r"[^a-z]+", "", notes):
                _f(findings, "META004", "WARN", "plan",
                   "constraint %r is not addressed by any stop" % c)

    return findings


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def cmd_init(store, args):
    created = store.init()
    print("state store: %s" % store.root)
    print("created: %s" % (", ".join(created) if created else "(nothing new)"))
    print()
    print("Next: fill %s before planning anything." % store.path(PARTNER))
    return 0


def cmd_new(store, args):
    store.require()
    parse_date(args.date, "--date")
    if args.mood and args.mood not in MOODS:
        raise UserError("--mood must be one of: %s" % ", ".join(MOODS))
    p = store.plan_path(args.slug)
    if os.path.exists(p) and not args.force:
        raise UserError("plan %r already exists at %s. Use --force to replace it."
                        % (args.slug, p))
    plan = {
        "slug": args.slug,
        "created_at": stamp(),
        "city": args.city,
        "area": args.area or "",
        "date": args.date,
        "mood": args.mood or "",
        "occasion": args.occasion or "",
        "party": int(args.party or 2),
        "budget": float(args.budget) if args.budget else None,
        "currency": args.currency or "EUR",
        "transit_cost": float(args.transit_cost or 0),
        "tips_expected": not args.no_tips,
        "hard_end": args.hard_end or "",
        "constraints": [c.strip() for c in (args.constraint or [])],
        "start_from": args.start_from or "",
        "return_trip": "",
        "stops": [],
        "approved": False,
        "status": "draft",
    }
    store.save_plan(plan)
    print("created %s" % p)
    print("  %s, %s, mood=%s, budget=%s %s for %d"
          % (plan["city"], plan["date"], plan["mood"] or "(unset)",
             plan["budget"], plan["currency"], plan["party"]))
    print()
    print("Add stops with `plan.py add-stop`, then run `plan.py check`.")
    return 0


def cmd_add_stop(store, args):
    store.require()
    plan = store.load_plan(args.slug)
    if args.kind and args.kind not in KINDS:
        raise UserError("--kind must be one of: %s" % ", ".join(KINDS))
    parse_time(args.arrive, "--arrive")
    if args.verified:
        parse_date(args.verified, "--verified")
    stop = {
        "name": args.name,
        "kind": args.kind or "other",
        "address": args.address or "",
        "arrive": args.arrive,
        "minutes": int(args.minutes),
        "cost": float(args.cost) if args.cost is not None else None,
        "travel_next": int(args.travel_next or 0),
        "travel_mode": args.travel_mode or "",
        "booked": bool(args.booked),
        "book_lead": args.book_lead or "",
        "opens": args.opens or "",
        "closes": args.closes or "",
        "last_entry": args.last_entry or "",
        "kitchen_closes": args.kitchen_closes or "",
        "verified": args.verified or "",
        "source": args.source or "",
        "unverified_ok": bool(args.unverified_ok),
        "outdoor": bool(args.outdoor),
        "rain_alternative": args.rain_alternative or "",
        "note": args.note or "",
    }
    if args.replace is not None:
        idx = args.replace - 1
        if idx < 0 or idx >= len(plan["stops"]):
            raise UserError("--replace %d is out of range (%d stops)"
                            % (args.replace, len(plan["stops"])))
        plan["stops"][idx] = stop
    else:
        plan["stops"].append(stop)
    plan["stops"].sort(key=evening_order)  # 00:30 comes after 23:00, not before 18:00
    # Any edit invalidates a previous approval. Gate 4 covers one exact plan.
    if plan.get("approved"):
        plan["approved"] = False
        plan["status"] = "draft"
        print("NOTE: the plan changed, so the previous approval no longer applies.")
    store.save_plan(plan)
    print("%s: %d stop(s)" % (args.slug, len(plan["stops"])))
    for i, s in enumerate(plan["stops"], 1):
        print("  %d  %s  %-28s %3d min  %s"
              % (i, s["arrive"], s["name"][:28], s["minutes"],
                 "BOOKED" if s["booked"] else ""))
    return 0


def cmd_set(store, args):
    store.require()
    plan = store.load_plan(args.slug)
    if args.return_trip is not None:
        plan["return_trip"] = args.return_trip
    if args.hard_end is not None:
        parse_time(args.hard_end, "--hard-end")
        plan["hard_end"] = args.hard_end
    if args.budget is not None:
        plan["budget"] = float(args.budget)
    if args.transit_cost is not None:
        plan["transit_cost"] = float(args.transit_cost)
    if args.mood is not None:
        if args.mood not in MOODS:
            raise UserError("--mood must be one of: %s" % ", ".join(MOODS))
        plan["mood"] = args.mood
    if args.fallback is not None:
        plan["fallback"] = args.fallback
    if plan.get("approved"):
        plan["approved"] = False
        plan["status"] = "draft"
        print("NOTE: the plan changed, so the previous approval no longer applies.")
    store.save_plan(plan)
    print("updated %s" % args.slug)
    return 0


def cmd_check(store, args):
    path = args.path
    if not os.path.isfile(path):
        # Accept a slug as well as a path, since that is what people type.
        try:
            path = store.plan_path(path)
        except UserError:
            pass
        if not os.path.isfile(path):
            raise UserError("no such plan file: %s" % args.path)
    with io.open(path, "r", encoding="utf-8") as fh:
        try:
            plan = json.load(fh)
        except ValueError as exc:
            raise UserError("%s is not valid JSON: %s" % (path, exc))

    findings = check_plan(plan)
    errors = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARN"]

    print("%s" % path)
    print("  %s, %s, mood=%s, %d stop(s), party of %s"
          % (plan.get("city", "?"), plan.get("date", "?"), plan.get("mood") or "unset",
             len(plan.get("stops") or []), plan.get("party", "?")))
    if plan.get("_estimated_total") is not None:
        print("  estimated total: %.2f %s (budget %s)"
              % (plan["_estimated_total"], plan.get("currency", ""),
                 plan.get("budget") if plan.get("budget") else "unset"))
    print()
    for f in errors + warns:
        print("  %-5s %-10s %-22s %s" % (f.severity, f.rule, f.where, f.message))
    if not findings:
        print("  no findings")
    print()
    print("  %d ERROR, %d WARN" % (len(errors), len(warns)))
    if findings:
        print("  plan.py explain <RULE_ID> for the rationale.")

    # A timeline is the most useful thing to print, because it makes a timing
    # error obvious even when the rule text does not.
    stops = plan.get("stops") or []
    if stops:
        print()
        print("  Timeline")
        clock = None
        prev_a = None
        for i, s in enumerate(stops, 1):
            try:
                a = wrap_past_midnight(parse_time(s["arrive"]), prev_a)
            except UserError:
                continue  # already reported as TIME001 above
            prev_a = a
            end = a + int(s.get("minutes") or 0)
            gap = ""
            if clock is not None:
                slack = a - clock
                gap = "   (%+d min slack)" % slack
            print("    %s-%s  %-26s %s%s"
                  % (fmt_time(a), fmt_time(end), s.get("name", "?")[:26],
                     "BOOKED" if s.get("booked") else "", gap))
            if s.get("travel_next"):
                print("        %s %d min -> " % (s.get("travel_mode") or "travel",
                                                 s["travel_next"]))
            clock = end + int(s.get("travel_next") or 0)
    if errors:
        return 1
    if warns and not args.warn_ok:
        return 1
    return 0


def cmd_approve(store, args):
    store.require()
    plan = store.load_plan(args.slug)
    findings = check_plan(plan)
    errors = [f for f in findings if f.severity == "ERROR"]
    if args.force:
        # Gate 2 has no override: --force passes every other ERROR, never VERIFY001.
        errors = [f for f in errors if f.rule == "VERIFY001"]
    if errors:
        sys.stderr.write(
            "REFUSED: %d blocking finding(s). Run `plan.py check %s` and fix them "
            "before approving.\n" % (len(errors), args.slug))
        for f in errors[:5]:
            sys.stderr.write("  %s %s: %s\n" % (f.rule, f.where, f.message))
        return 1

    if not args.approved:
        # Gate 4. Money and another person's expectations are involved.
        sys.stderr.write(
            "REFUSED: Gate 4 not satisfied.\n\n"
            "  Nothing is booked, bought, or sent without --approved, and\n"
            "  --approved means the user saw the exact details and said yes.\n\n"
            "  Show them, plainly:\n"
            "    - the timeline with every address and time\n"
            "    - what needs booking, by whom, and by when\n"
            "    - the estimated total and what is not included\n"
            "    - anything still unverified\n"
            "    - the exact text of any message to another person\n\n"
            "  Then re-run with --approved. Approval covers this plan once.\n")
        return 2

    plan["approved"] = True
    plan["approved_at"] = stamp()
    plan["status"] = "approved"
    store.save_plan(plan)
    print("%s approved at %s" % (args.slug, plan["approved_at"]))
    unverified = [s["name"] for s in plan["stops"] if not s.get("verified")]
    if unverified:
        print("  still unverified, tell the user to call: %s" % ", ".join(unverified))
    booked = [s for s in plan["stops"] if s.get("booked")]
    for s in booked:
        print("  BOOK: %s%s" % (s["name"],
                                " (%s)" % s["book_lead"] if s.get("book_lead") else ""))
    return 0


def _next_history_number(store):
    """One past the highest H<n> id or the line count, so a skipped line never frees its id."""
    nums = [int(r["id"][1:]) for r in store.read("history")
            if isinstance(r.get("id"), str) and re.fullmatch(r"H\d+", r["id"])]
    return max(nums + [store.line_count("history")]) + 1


def cmd_log(store, args):
    store.require()
    plan = store.load_plan(args.slug)
    if args.outcome not in OUTCOMES:
        raise UserError("--outcome must be one of: %s" % ", ".join(OUTCOMES))
    rec = {
        "id": "H%d" % (_next_history_number(store)),
        "logged_at": stamp(),
        "slug": args.slug,
        "city": plan.get("city", ""),
        "date": plan.get("date", ""),
        "mood": plan.get("mood", ""),
        "occasion": plan.get("occasion", ""),
        "outcome": args.outcome,
        "venues": [s.get("name", "") for s in plan.get("stops") or []],
        "kinds": [s.get("kind", "") for s in plan.get("stops") or []],
        "spent": float(args.spent) if args.spent is not None else None,
        "note": (args.note or "")[:400],
        "repeat": bool(args.repeat),
        "never_again": bool(args.never_again),
    }
    store.append("history", rec)
    plan["status"] = "done"
    store.save_plan(plan)
    print("%s logged: %s" % (rec["id"], args.outcome))
    if rec["never_again"]:
        print("  recorded as do-not-repeat; add the reason to %s" % PARTNER)
    return 0


def cmd_recall(store, args):
    store.require()
    rows = store.read("history")
    if args.city:
        rows = [r for r in rows if (r.get("city") or "").lower() == args.city.lower()]
    if args.mood:
        rows = [r for r in rows if r.get("mood") == args.mood]
    rows.sort(key=lambda r: r.get("date") or "", reverse=True)
    if args.limit:
        rows = rows[: args.limit]
    if not rows:
        print("no history yet" + (" for %s" % args.city if args.city else ""))
        return 0
    print("%d past plan(s)" % len(rows))
    for r in rows:
        flag = ""
        if r.get("never_again"):
            flag = "  DO NOT REPEAT"
        elif r.get("repeat"):
            flag = "  worth repeating"
        print("  %s  %-8s %-10s %s%s"
              % (r.get("date", "?"), r.get("outcome", "?"), r.get("mood", ""),
                 ", ".join(r.get("venues") or [])[:50], flag))
        if r.get("note"):
            print("      %s" % r["note"][:76])
    # A repeated venue is the most useful thing to surface: it is how a plan
    # stops feeling thought-through.
    counts = {}
    for r in store.read("history"):
        for v in r.get("venues") or []:
            counts[v] = counts.get(v, 0) + 1
    repeats = sorted(((n, v) for v, n in counts.items() if n > 1), reverse=True)
    if repeats:
        print()
        print("  already used more than once: %s"
              % ", ".join("%s (%dx)" % (v, n) for n, v in repeats[:6]))
    return 0


def cmd_debrief(store, args):
    store.require()
    plan = store.load_plan(args.slug)
    print("Debrief — %s (%s, %s)" % (args.slug, plan.get("city"), plan.get("date")))
    print()
    print("Ask, then record with `plan.py log` and update %s:" % PARTNER)
    for q in ("What worked, specifically?",
              "What would you not repeat?",
              "Was the pacing right — too rushed, too slack?",
              "What did it actually cost?",
              "Anything new to remember about what they like?"):
        print("  - %s" % q)
    print()
    print("Then: python plan.py log --slug %s --outcome <%s> --spent <n> --note \"...\""
          % (args.slug, "|".join(OUTCOMES)))
    return 0


def cmd_partner_set(store, args):
    store.require()
    p = store.path(PARTNER)
    with io.open(p, "r", encoding="utf-8") as fh:
        body = fh.read()
    added = []
    for section, values in (("## Likes", args.likes or []),
                            ("## Avoid", args.avoid or []),
                            ("## Never repeat", args.never or [])):
        for v in values:
            line = "- %s" % v.strip()
            if line in body.splitlines():  # whole lines: "- wine" is not "- wine bars"
                continue
            idx = body.find(section)
            if idx == -1:
                body += "\n%s\n%s\n" % (section, line)
            else:
                nl = body.find("\n", idx)
                body = body[:nl + 1] + line + "\n" + body[nl + 1:]
            added.append("%s %s" % (section, v))
    if args.worked:
        line = "- %s  %s" % (today(), args.worked)
        idx = body.find("## What worked")
        if idx == -1:
            body += "\n## What worked\n%s\n" % line
        else:
            nl = body.find("\n", idx)
            body = body[:nl + 1] + line + "\n" + body[nl + 1:]
        added.append("what worked")
    with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)
    print("updated %s (%d addition(s))" % (p, len(added)))
    for a in added:
        print("  %s" % a)
    return 0


def cmd_explain(args):
    key = args.rule.strip().upper()
    if key not in RULES:
        sys.stderr.write("unknown rule %r. Known: %s\n"
                         % (args.rule, ", ".join(sorted(RULES))))
        return 2
    print("%s" % key)
    words, line = RULES[key].split(), ""
    for w in words:
        if len(line) + len(w) + 1 > 74:
            print("  %s" % line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        print("  %s" % line)
    return 0


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

VALID_PLAN = {
    "slug": "lisbon-friday",
    "created_at": "2026-07-28T09:00:00",
    "city": "Lisbon",
    "date": "2026-08-14",
    "mood": "low-key",
    "party": 2,
    # 100, not 90: the checker adds tips and transit, which is the point of
    # references/budget.md — a budget that ignores the tail is not a budget.
    "budget": 100.0,
    "currency": "EUR",
    "transit_cost": 6.0,
    "tips_expected": True,
    "hard_end": "23:30",
    "constraints": ["vegetarian"],
    "return_trip": "last metro from Baixa-Chiado 01:00, checked 2026-07-28",
    "approved": False,
    "status": "draft",
    "stops": [
        {"name": "Bar A", "kind": "drinks", "address": "Rua X 1",
         "arrive": "19:15", "minutes": 35, "cost": 12.0, "travel_next": 12,
         "travel_mode": "walk", "booked": False, "closes": "00:00",
         "verified": "2026-07-28", "source": "https://example.com/a",
         "rain_alternative": "indoor room at the back", "outdoor": False,
         "note": "quiet street, outside seating"},
        # 20:30, not 20:15: 35 min at the bar plus a 12 min walk from 19:15
        # lands at 20:02, and a booked stop wants 25 min of slack.
        {"name": "Restaurant B", "kind": "dinner", "address": "Rua Y 2",
         "arrive": "20:30", "minutes": 90, "cost": 58.0, "travel_next": 8,
         "travel_mode": "walk", "booked": True, "book_lead": "book by Wednesday",
         "closes": "23:30", "kitchen_closes": "22:30",
         "verified": "2026-07-28", "source": "https://example.com/b",
         "note": "vegetarian: 4 mains"},
        # 22:30, not 22:15: dinner ends 22:00 and the walk is 8 min, so 22:15
        # leaves 7 minutes of slack — under the 15-minute floor.
        {"name": "Cafe C", "kind": "dessert", "address": "Rua Z 3",
         "arrive": "22:30", "minutes": 45, "cost": 9.0, "travel_next": 0,
         "travel_mode": "walk", "booked": False, "closes": "01:00",
         "verified": "2026-07-28", "source": "https://example.com/c"},
    ],
}

BROKEN_PLAN = {
    "slug": "broken",
    "created_at": "2026-07-28T09:00:00",
    "city": "",
    "date": "2020-01-01",
    "mood": "",
    "party": 2,
    "budget": 50.0,
    "currency": "EUR",
    "transit_cost": 0,
    "stops": [
        {"name": "Museum", "kind": "culture", "arrive": "17:30", "minutes": 90,
         "cost": 20.0, "travel_next": 30, "last_entry": "17:00",
         "closes": "18:00", "verified": "2020-01-01",
         "source": "https://example.com/m"},
        {"name": "Dinner", "kind": "dinner", "arrive": "18:40", "minutes": 90,
         "cost": 70.0, "travel_next": 5, "booked": True,
         "kitchen_closes": "19:00"},
        {"name": "Park walk", "kind": "outdoor", "arrive": "20:20", "minutes": 40,
         "cost": None, "travel_next": 0, "outdoor": True},
        {"name": "Bar", "kind": "drinks", "arrive": "21:10", "minutes": 60,
         "cost": 30.0, "booked": True},
    ],
}


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def _run(store, argv):
    out, err = io.StringIO(), io.StringIO()
    real_out, real_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        code = main(["--root", store.root] + argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
    finally:
        sys.stdout, sys.stderr = real_out, real_err
    return code, out.getvalue(), err.getvalue()


def self_test():
    global _NOW_OVERRIDE
    tmp = tempfile.mkdtemp(prefix="plan-test-")
    passed = failed = 0

    def check(name, cond, detail=""):
        nonlocal passed, failed
        if cond:
            passed += 1
        else:
            failed += 1
            print("FAIL  %s%s" % (name, ": " + detail if detail else ""))

    def rules_of(plan):
        return set(f.rule for f in check_plan(json.loads(json.dumps(plan))))

    def fires(name, rule, plan):
        got = rules_of(plan)
        check(name, rule in got, "fired %s" % sorted(got))

    def quiet(name, rule, plan):
        got = rules_of(plan)
        check(name, rule not in got, "wrongly fired %s" % rule)

    def mutate(base, **kw):
        p = json.loads(json.dumps(base))
        p.update(kw)
        return p

    def with_stop(base, index, **kw):
        p = json.loads(json.dumps(base))
        p["stops"][index].update(kw)
        return p

    try:
        _NOW_OVERRIDE = datetime.datetime(2026, 7, 28, 9, 0, 0)

        # --- time helpers ------------------------------------------------
        check("parse_time", parse_time("19:15") == 19 * 60 + 15)
        check("parse_time midnight", parse_time("00:00") == 0)
        check("parse_time 23:59", parse_time("23:59") == 23 * 60 + 59)
        for bad in ("25:00", "19:60", "7pm", "1915", "", "19:5"):
            try:
                parse_time(bad)
                check("rejects time %r" % bad, False)
            except UserError:
                check("rejects time %r" % bad, True)
        check("fmt_time round trip", fmt_time(parse_time("19:15")) == "19:15")
        check("fmt_time past midnight", fmt_time(25 * 60) == "01:00+1",
              fmt_time(25 * 60))
        check("closing after midnight normalizes",
              normalize_closing(parse_time("01:00"), parse_time("19:00")) == 25 * 60)
        check("closing before opening stays",
              normalize_closing(parse_time("23:00"), parse_time("19:00")) == 23 * 60)
        for bad in ("14/08/2026", "2026-8-14", "Friday", "", "2026-02-30"):
            try:
                parse_date(bad)
                check("rejects date %r" % bad, False)
            except UserError:
                check("rejects date %r" % bad, True)

        # --- the valid plan is genuinely clean ---------------------------
        findings = check_plan(json.loads(json.dumps(VALID_PLAN)))
        check("valid fixture has no findings at all", not findings,
              "; ".join("%s %s %s" % (f.rule, f.where, f.message) for f in findings))

        # --- the broken plan trips the right rules -----------------------
        broken_rules = rules_of(BROKEN_PLAN)
        for rule in ("TIME001", "TIME003", "TIME004", "STOP001", "STOP002",
                     "VERIFY001", "VERIFY002", "MONEY001", "MONEY003",
                     "WEATHER001", "META001", "META002", "META003", "TIME008"):
            check("broken fixture trips %s" % rule, rule in broken_rules,
                  "got %s" % sorted(broken_rules))

        # --- timing ------------------------------------------------------
        fires("overlapping stops", "TIME001",
              with_stop(VALID_PLAN, 1, arrive="19:40"))
        # Dinner ends 22:00 + 8 min walk = 22:08 available. 22:15 leaves 7 min,
        # which is positive (so not TIME001) but under the 15-minute floor.
        fires("thin slack", "TIME002", with_stop(VALID_PLAN, 2, arrive="22:15"))
        quiet("adequate slack is quiet", "TIME002", VALID_PLAN)
        fires("after last entry", "TIME003",
              with_stop(VALID_PLAN, 0, last_entry="19:00"))
        fires("too close to last entry", "TIME003",
              with_stop(VALID_PLAN, 0, last_entry="19:20"))
        quiet("comfortable last entry", "TIME003",
              with_stop(VALID_PLAN, 0, last_entry="20:30"))
        fires("arriving before opening", "TIME003",
              with_stop(VALID_PLAN, 0, opens="20:00"))
        fires("kitchen closes too soon", "TIME004",
              with_stop(VALID_PLAN, 1, kitchen_closes="20:30"))
        fires("seated after the kitchen closed", "TIME004",
              with_stop(VALID_PLAN, 1, kitchen_closes="20:00"))
        quiet("45 min before the kitchen closes is fine", "TIME004", VALID_PLAN)
        fires("past the hard end", "TIME005", mutate(VALID_PLAN, hard_end="22:00"))
        quiet("inside the hard end", "TIME005", VALID_PLAN)
        fires("ends after closing", "TIME007",
              with_stop(VALID_PLAN, 1, closes="21:00"))
        quiet("a venue closing after midnight is fine", "TIME007",
              with_stop(VALID_PLAN, 2, closes="01:00"))
        fires("no return trip", "TIME008", mutate(VALID_PLAN, return_trip=""))
        long_plan = json.loads(json.dumps(VALID_PLAN))
        long_plan["stops"][2]["minutes"] = 400
        long_plan["stops"][2]["closes"] = ""
        long_plan["hard_end"] = ""
        fires("a five-hour plan is flagged", "TIME006", long_plan)

        # --- stops -------------------------------------------------------
        four = json.loads(json.dumps(VALID_PLAN))
        four["stops"].append({"name": "D", "kind": "other", "arrive": "23:00",
                              "minutes": 30, "cost": 0, "verified": "2026-07-28",
                              "source": "x"})
        fires("four stops", "STOP001", four)
        fires("two bookings", "STOP002", with_stop(VALID_PLAN, 0, booked=True))
        quiet("one booking is fine", "STOP002", VALID_PLAN)
        fires("no stops", "STOP003", mutate(VALID_PLAN, stops=[]))

        # --- Gate 2 ------------------------------------------------------
        fires("unverified stop", "VERIFY001",
              with_stop(VALID_PLAN, 0, verified="", source=""))
        unv = with_stop(VALID_PLAN, 0, verified="", source="", unverified_ok=True)
        got = [f for f in check_plan(unv) if f.rule == "VERIFY001"]
        check("acknowledged-unverified is a WARN not an ERROR",
              got and got[0].severity == "WARN",
              str([(f.rule, f.severity) for f in got]))
        fires("stale verification", "VERIFY002",
              with_stop(VALID_PLAN, 0, verified="2026-06-01"))
        fires("future verification date", "VERIFY002",
              with_stop(VALID_PLAN, 0, verified="2026-09-01"))
        quiet("fresh verification", "VERIFY002", VALID_PLAN)
        fires("booked with no lead time", "VERIFY003",
              with_stop(VALID_PLAN, 1, book_lead=""))

        # --- money -------------------------------------------------------
        fires("over budget", "MONEY001", mutate(VALID_PLAN, budget=50.0))
        quiet("inside budget", "MONEY001", VALID_PLAN)
        # Estimated total is 92.90. A budget of 90 is 3.2% over: inside the 10%
        # tolerance, so a WARN. A budget of 80 is 16% over, so an ERROR.
        over = mutate(VALID_PLAN, budget=90.0)
        got = [f for f in check_plan(over) if f.rule == "MONEY001"]
        check("slightly over budget is a WARN",
              got and got[0].severity == "WARN",
              str([(f.rule, f.severity, f.message) for f in got]))
        hard = [f for f in check_plan(mutate(VALID_PLAN, budget=80.0))
                if f.rule == "MONEY001"]
        check("well over budget is an ERROR",
              hard and hard[0].severity == "ERROR",
              str([(f.rule, f.severity) for f in hard]))
        fires("no budget", "MONEY002", mutate(VALID_PLAN, budget=None))
        fires("missing cost", "MONEY003", with_stop(VALID_PLAN, 0, cost=None))
        quiet("zero cost is a real answer", "MONEY003",
              with_stop(VALID_PLAN, 0, cost=0))
        # Tips must actually be included, or the budget check is decorative.
        p = json.loads(json.dumps(VALID_PLAN))
        check_plan(p)
        expected = 12 + 58 + 9 + (12 + 58 + 9) * TIP_RATE + 6
        check("tips and transit are in the total",
              abs(p["_estimated_total"] - expected) < 0.01,
              "%.2f vs %.2f" % (p["_estimated_total"], expected))
        p2 = mutate(VALID_PLAN, tips_expected=False)
        check_plan(p2)
        check("no-tips plans exclude the tip",
              abs(p2["_estimated_total"] - (12 + 58 + 9 + 6)) < 0.01,
              "%.2f" % p2["_estimated_total"])

        # --- weather -----------------------------------------------------
        fires("outdoor with no rain plan", "WEATHER001",
              with_stop(VALID_PLAN, 2, kind="outdoor", rain_alternative=""))
        quiet("outdoor with a rain plan", "WEATHER001",
              with_stop(VALID_PLAN, 2, kind="outdoor",
                        rain_alternative="the covered market opposite"))
        fires("walk counts as outdoor", "WEATHER001",
              with_stop(VALID_PLAN, 2, kind="walk", rain_alternative=""))

        # --- metadata ----------------------------------------------------
        fires("no mood", "META001", mutate(VALID_PLAN, mood=""))
        fires("bad mood", "META001", mutate(VALID_PLAN, mood="vibes"))
        fires("no city", "META002", mutate(VALID_PLAN, city=""))
        fires("past date", "META003", mutate(VALID_PLAN, date="2020-05-05"))
        fires("unaddressed constraint", "META004",
              mutate(VALID_PLAN, constraints=["wheelchair access"]))
        quiet("addressed constraint is quiet", "META004", VALID_PLAN)

        # --- CLI ---------------------------------------------------------
        S = Store(os.path.join(tmp, "s"))
        code, out, _ = _run(S, ["init"])
        check("init exits 0", code == 0, out)
        check("init creates plans/", os.path.isdir(S.path(PLANS_DIR)))
        check("init creates partner.md", os.path.isfile(S.path(PARTNER)))

        code, out, err = _run(S, ["new", "--slug", "test-plan", "--city", "Lisbon",
                                  "--date", "2026-08-14", "--budget", "90",
                                  "--mood", "low-key", "--party", "2"])
        check("new exits 0", code == 0, out + err)
        check("new writes the file", os.path.isfile(S.plan_path("test-plan")))
        code, _, _ = _run(S, ["new", "--slug", "test-plan", "--city", "X",
                              "--date", "2026-08-14"])
        check("new refuses to overwrite", code == 2, "exit=%d" % code)
        code, _, _ = _run(S, ["new", "--slug", "Bad Slug", "--city", "X",
                              "--date", "2026-08-14"])
        check("new rejects a bad slug", code == 2, "exit=%d" % code)
        code, _, _ = _run(S, ["new", "--slug", "moody", "--city", "X",
                              "--date", "2026-08-14", "--mood", "chill"])
        check("new rejects a bad mood", code == 2, "exit=%d" % code)

        code, out, err = _run(S, ["add-stop", "--slug", "test-plan", "--name", "Bar A",
                                  "--kind", "drinks", "--arrive", "19:15",
                                  "--minutes", "35", "--cost", "12",
                                  "--travel-next", "12", "--travel-mode", "walk",
                                  "--verified", "2026-07-28", "--source", "http://x",
                                  "--closes", "00:00"])
        check("add-stop exits 0", code == 0, out + err)
        # 20:30: the bar ends 19:50 and the walk is 12 min, so a booked stop
        # needs 25 min of slack on top of 20:02.
        code, _, _ = _run(S, ["add-stop", "--slug", "test-plan", "--name", "R B",
                              "--kind", "dinner", "--arrive", "20:30",
                              "--minutes", "90", "--cost", "58", "--booked",
                              "--book-lead", "book by Wednesday",
                              "--kitchen-closes", "22:30", "--closes", "23:30",
                              "--verified", "2026-07-28", "--source", "http://y"])
        check("second add-stop exits 0", code == 0)
        code, out, _ = _run(S, ["set", "--slug", "test-plan", "--return-trip",
                                "last metro 01:00"])
        check("set exits 0", code == 0, out)

        code, out, _ = _run(S, ["check", "test-plan"])
        check("check accepts a slug", code == 0, out)
        check("check prints a timeline", "Timeline" in out, out)

        # Gate 4
        code, out, err = _run(S, ["approve", "--slug", "test-plan"])
        check("GATE 4: approve without --approved exits 2", code == 2, "exit=%d" % code)
        check("GATE 4: the refusal explains itself",
              "REFUSED" in err and "Gate 4" in err, err)
        plan = S.load_plan("test-plan")
        check("GATE 4: nothing approved on refusal", not plan.get("approved"))
        code, out, err = _run(S, ["approve", "--slug", "test-plan", "--approved"])
        check("approve with --approved exits 0", code == 0, out + err)
        check("approve lists what to book", "BOOK:" in out, out)
        plan = S.load_plan("test-plan")
        check("approval is recorded", plan.get("approved") is True)

        # Editing invalidates approval — approval covers one exact plan.
        code, out, _ = _run(S, ["add-stop", "--slug", "test-plan", "--name", "Cafe C",
                                "--kind", "dessert", "--arrive", "22:00",
                                "--minutes", "45", "--cost", "9",
                                "--verified", "2026-07-28", "--source", "http://z",
                                "--closes", "01:00"])
        plan = S.load_plan("test-plan")
        check("editing revokes approval", not plan.get("approved"), out)
        check("the revocation is announced", "no longer applies" in out, out)

        # approve refuses on a broken plan
        B = Store(os.path.join(tmp, "b"))
        _run(B, ["init"])
        B.save_plan(dict(BROKEN_PLAN, slug="broken"))
        code, out, err = _run(B, ["approve", "--slug", "broken", "--approved"])
        check("approve refuses a plan with errors", code == 1, "exit=%d" % code)
        check("the refusal names the findings", "REFUSED" in err, err)

        # check exit codes
        code, out, _ = _run(B, ["check", "broken"])
        check("check exits 1 on a broken plan", code == 1, "exit=%d" % code)
        V = Store(os.path.join(tmp, "v"))
        _run(V, ["init"])
        V.save_plan(json.loads(json.dumps(VALID_PLAN)))
        code, out, _ = _run(V, ["check", "lisbon-friday"])
        check("check exits 0 on the valid plan", code == 0, out)

        # history
        code, out, _ = _run(V, ["log", "--slug", "lisbon-friday", "--outcome", "good",
                                "--spent", "88", "--note", "the walk was the best bit",
                                "--repeat"])
        check("log exits 0", code == 0, out)
        code, out, _ = _run(V, ["log", "--slug", "lisbon-friday", "--outcome", "brilliant"])
        check("log rejects an unknown outcome", code == 2, "exit=%d" % code)
        code, out, _ = _run(V, ["recall"])
        check("recall exits 0", code == 0, out)
        check("recall shows the entry", "lisbon" in out.lower() or "Bar A" in out, out)
        code, out, _ = _run(V, ["recall", "--city", "Nowhere"])
        check("recall filters by city", "no history" in out, out)
        code, out, _ = _run(V, ["debrief", "--slug", "lisbon-friday"])
        check("debrief exits 0", code == 0, out)

        # partner notes
        code, out, _ = _run(V, ["partner", "set", "--likes", "tiled facades",
                                "--avoid", "loud rooms"])
        check("partner set exits 0", code == 0, out)
        with io.open(V.path(PARTNER), "r", encoding="utf-8") as fh:
            body = fh.read()
        check("partner likes recorded", "tiled facades" in body)
        check("partner avoid recorded", "loud rooms" in body)
        code, out, _ = _run(V, ["partner", "set", "--likes", "tiled facades"])
        with io.open(V.path(PARTNER), "r", encoding="utf-8") as fh:
            body2 = fh.read()
        check("partner set does not duplicate", body2.count("tiled facades") == 1,
              str(body2.count("tiled facades")))

        # explain
        code, _, _ = _run(V, ["explain", "TIME002"])
        check("explain exits 0", code == 0)
        code, _, _ = _run(V, ["explain", "NOPE999"])
        check("explain rejects an unknown rule", code == 2)

        # robustness
        code, _, err = _run(V, ["check", "does-not-exist"])
        check("check on a missing plan exits 2", code == 2, err)
        bad = V.path(PLANS_DIR, "corrupt.json")
        with io.open(bad, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        code, _, err = _run(V, ["check", "corrupt"])
        check("check on corrupt json exits 2", code == 2, err)
        check("a plan with no stops key does not crash",
              check_plan({"slug": "x", "city": "Y"}) is not None)
        check("an empty dict does not crash", check_plan({}) is not None)
        check("every rule has an explanation",
              all(len(v) > 40 for v in RULES.values()),
              str([k for k, v in RULES.items() if len(v) <= 40]))
        # Every rule must be reachable by some input, or it is dead code that
        # reads like coverage. Each rule below is exercised by a case above.
        exercised = set()
        for plan in (VALID_PLAN, BROKEN_PLAN,
                     mutate(VALID_PLAN, stops=[]),
                     mutate(VALID_PLAN, budget=None),
                     mutate(VALID_PLAN, hard_end="22:00"),
                     mutate(VALID_PLAN, constraints=["wheelchair access"]),
                     mutate(VALID_PLAN, return_trip=""),
                     with_stop(VALID_PLAN, 0, last_entry="19:00"),
                     with_stop(VALID_PLAN, 1, closes="21:00"),
                     with_stop(VALID_PLAN, 1, book_lead=""),
                     long_plan):
            exercised |= rules_of(plan)
        unreachable = set(RULES) - exercised
        check("no rule id is unreachable", not unreachable, str(sorted(unreachable)))

    finally:
        _NOW_OVERRIDE = None
        shutil.rmtree(tmp, ignore_errors=True)

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(
        prog="plan.py",
        description="date-planner plan checker and state store (Gate 3 and Gate 4).")
    p.add_argument("--root", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state"),
                   help="state folder (default: this skill's state/, which .gitignore excludes)")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("init", help="create the state store")

    n = sub.add_parser("new", help="start a plan")
    n.add_argument("--slug", required=True)
    n.add_argument("--city", required=True)
    n.add_argument("--date", required=True, help="ISO date")
    n.add_argument("--mood", help="one of: %s" % ", ".join(MOODS))
    n.add_argument("--occasion")
    n.add_argument("--party", type=int, default=2)
    n.add_argument("--budget", type=float)
    n.add_argument("--currency")
    n.add_argument("--transit-cost", type=float, default=0)
    n.add_argument("--no-tips", action="store_true",
                   help="tips are not customary here")
    n.add_argument("--hard-end", help="HH:MM")
    n.add_argument("--area")
    n.add_argument("--start-from")
    n.add_argument("--constraint", action="append",
                   help="dietary/accessibility/other (repeatable)")
    n.add_argument("--force", action="store_true")

    a = sub.add_parser("add-stop", help="add or replace a stop")
    a.add_argument("--slug", required=True)
    a.add_argument("--name", required=True)
    a.add_argument("--kind", help="one of: %s" % ", ".join(KINDS))
    a.add_argument("--address")
    a.add_argument("--arrive", required=True, help="HH:MM")
    a.add_argument("--minutes", required=True, type=int)
    a.add_argument("--cost", type=float)
    a.add_argument("--travel-next", type=int, default=0)
    a.add_argument("--travel-mode", help="walk | metro | taxi | drive")
    a.add_argument("--booked", action="store_true")
    a.add_argument("--book-lead", help="e.g. 'book by Wednesday'")
    a.add_argument("--opens", help="HH:MM")
    a.add_argument("--closes", help="HH:MM")
    a.add_argument("--last-entry", help="HH:MM")
    a.add_argument("--kitchen-closes", help="HH:MM")
    a.add_argument("--verified", help="ISO date the hours were checked")
    a.add_argument("--source", help="URL or 'phone 2026-07-28'")
    a.add_argument("--unverified-ok", action="store_true",
                   help="acknowledge it is unverified; it must be labelled in the output")
    a.add_argument("--outdoor", action="store_true")
    a.add_argument("--rain-alternative")
    a.add_argument("--note")
    a.add_argument("--replace", type=int, metavar="N", help="replace stop N (1-based)")

    s = sub.add_parser("set", help="update plan-level fields")
    s.add_argument("--slug", required=True)
    s.add_argument("--return-trip")
    s.add_argument("--hard-end")
    s.add_argument("--budget", type=float)
    s.add_argument("--transit-cost", type=float)
    s.add_argument("--mood")
    s.add_argument("--fallback")

    c = sub.add_parser("check", help="run the timing and budget checks (Gate 3)")
    c.add_argument("path", help="plan file or slug")
    c.add_argument("--warn-ok", action="store_true")

    ap = sub.add_parser("approve", help="record approval (Gate 4)")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--approved", action="store_true",
                    help="REQUIRED: the user saw the exact plan and approved it")
    ap.add_argument("--force", action="store_true",
                    help="approve despite blocking findings, except VERIFY001 (Gate 2 has no "
                         "override); the user must ask")

    l = sub.add_parser("log", help="record how it went")
    l.add_argument("--slug", required=True)
    l.add_argument("--outcome", required=True, help="one of: %s" % ", ".join(OUTCOMES))
    l.add_argument("--spent", type=float)
    l.add_argument("--note")
    l.add_argument("--repeat", action="store_true")
    l.add_argument("--never-again", action="store_true")

    r = sub.add_parser("recall", help="what has been done before")
    r.add_argument("--city")
    r.add_argument("--mood")
    r.add_argument("--limit", type=int)

    d = sub.add_parser("debrief", help="the questions to ask afterwards")
    d.add_argument("--slug", required=True)

    pa = sub.add_parser("partner", help="partner preference notes")
    pas = pa.add_subparsers(dest="sub")
    pset = pas.add_parser("set")
    pset.add_argument("--likes", action="append")
    pset.add_argument("--avoid", action="append")
    pset.add_argument("--never", action="append")
    pset.add_argument("--worked")

    e = sub.add_parser("explain", help="a rule's rationale")
    e.add_argument("rule")

    sub.add_parser("self-test", help="run the embedded test suite")
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 2
    if args.cmd == "self-test":
        return self_test()
    if args.cmd == "explain":
        return cmd_explain(args)
    store = Store(args.root)
    table = {
        "init": cmd_init, "new": cmd_new, "add-stop": cmd_add_stop,
        "set": cmd_set, "check": cmd_check, "approve": cmd_approve,
        "log": cmd_log, "recall": cmd_recall, "debrief": cmd_debrief,
    }
    try:
        if args.cmd == "partner":
            if getattr(args, "sub", None) != "set":
                parser.parse_args(["partner", "--help"])
                return 2
            return cmd_partner_set(store, args)
        return table[args.cmd](store, args)
    except UserError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
