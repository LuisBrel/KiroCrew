#!/usr/bin/env python3
"""Life OS engine — deterministic state, sprint pace, logging and memory.

The agent never does this arithmetic in its head: it calls this script and
quotes the result. Everything here is stdlib-only and Python 3.9 compatible so
it runs under both macOS python3 and KiroCrew's bundled runtime.

Data lives in <app>/data/life-os/ (preserved across app updates):
    sprint.json          current 14-day module sprint
    daily/YYYY-MM-DD.json  one record per day
    kpi.csv              the Google Sheet row, rewritten per day
    memory.md            append-only durable lessons ("learn")

Override the data directory with LIFEOS_DATA for tests or a dry run.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Europe/Madrid")
except Exception:  # pragma: no cover - older runtime without tzdata
    TZ = None

SKILL = Path(__file__).resolve().parents[1]
APP = SKILL.parents[1]
CONFIG = SKILL / "config"
DATA = Path(os.environ.get("LIFEOS_DATA") or (APP / "data" / "life-os"))

CSV_HEADER = [
    "Date",
    "Alert_State",
    "Sleep_Hrs",
    "Stress_1_10",
    "Weight_kg",
    "Waist_cm",
    "Potato_Protein_Diet",
    "Walk_km",
    "Workout_Done",
    "IU_Morning_Hrs",
    "IU_1710_Examples",
    "Book_Pages",
    "German_Mins",
    "Violin_Mins",
    "Clean_Dopamine",
    "Daily_Score_",
]

LIFT_LABELS = {
    "upper-a": "Upper A",
    "lower-a": "Lower A",
    "upper-b": "Upper B",
    "lower-b": "Lower B",
    "a-series": "A-series",
    "mobility": "Mobility",
    "none": "None",
}


# --------------------------------------------------------------------------- io


def now() -> datetime:
    return datetime.now(TZ) if TZ else datetime.now()


def today() -> date:
    return now().date()


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_json(path: Path, obj) -> None:
    write_text(path, json.dumps(obj, indent=2, sort_keys=True) + "\n")


def targets() -> dict:
    return read_json(CONFIG / "targets.json", {})


def queue() -> list:
    return read_json(CONFIG / "sprint-queue.json", {"queue": []}).get("queue", [])


def plan_table() -> dict:
    return read_json(CONFIG / "plan.json", {})


def ensure() -> None:
    for d in (DATA, DATA / "daily"):
        d.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------------ state


def compute_state(sleep_h, stress) -> tuple:
    """GREEN / YELLOW / RED exactly as the master parameters define them."""
    red, yellow = [], []
    if sleep_h is not None:
        if sleep_h < 5.5:
            red.append("sleep < 5.5 h")
        elif sleep_h < 6.5:
            yellow.append("sleep < 6.5 h")
    if stress is not None:
        if stress >= 8:
            red.append("stress >= 8")
        elif stress >= 6:
            yellow.append("stress >= 6")
    if red:
        return "RED", red
    if yellow:
        return "YELLOW", yellow
    return "GREEN", ["sleep >= 6.5 h and stress <= 5"]


def is_weekend(d: date) -> bool:
    return d.weekday() >= 5


def blocks_for(d: date, state: str) -> list:
    table = plan_table()
    if is_weekend(d):
        return table.get("weekend", {}).get("GREEN", [])
    day = table.get("weekday", {})
    return day.get(state) or day.get("GREEN") or []


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def next_action(blocks: list, at: datetime) -> dict:
    """Current block, else the next one, else the first block of tomorrow."""
    cur = at.hour * 60 + at.minute
    for b in blocks:
        if _minutes(b["start"]) <= cur < _minutes(b["end"]):
            return dict(b, status="now")
    for b in blocks:
        if _minutes(b["start"]) > cur:
            return dict(b, status="next")
    return dict(blocks[0], status="tomorrow") if blocks else {}


# ----------------------------------------------------------------------- sprint


def sprint_path() -> Path:
    return DATA / "sprint.json"


def sprint() -> dict:
    s = read_json(sprint_path(), {})
    if not s:
        s = {
            "start": today().isoformat(),
            "code": "DLBAIICV01",
            "module": "Introduction to Computer Vision",
            "ects": 5,
            "units_done": 1,
            "units_total": 5,
            "exam_date": None,
            "ects_done_total": 30,
        }
        write_json(sprint_path(), s)
    return s


def sprint_day(s: dict) -> int:
    try:
        start = date.fromisoformat(s.get("start", ""))
    except ValueError:
        return 1
    return (today() - start).days + 1


def sprint_line(s: dict) -> str:
    day = sprint_day(s)
    total_days = int(targets().get("sprint_days", 14))
    units_left = max(0, int(s.get("units_total", 5)) - int(s.get("units_done", 0)))
    days_left = max(1, total_days - day + 1)
    out = "Sprint %s day %d/%d — %s (%d ECTS): %d of %d units left" % (
        s.get("code", "?"),
        day,
        total_days,
        s.get("module", "?"),
        int(s.get("ects", 5)),
        units_left,
        int(s.get("units_total", 5)),
    )
    if units_left and day <= total_days:
        out += "; ~%.1f days per unit" % (days_left / units_left)
    if s.get("exam_date"):
        try:
            exam = date.fromisoformat(s["exam_date"])
            out += "; exam in %d days" % (exam - today()).days
        except ValueError:
            pass
    return out


def pace_line(s: dict) -> str:
    t = targets()
    remaining = int(t.get("ects_remaining", 150))
    graduation = date.fromisoformat(t.get("graduation", "2028-03-17"))
    calendar_weeks = (graduation - today()).days / 7.0
    weeks = max(1.0, calendar_weeks)
    per_week = remaining / weeks
    ects_per_module = max(1, int(t.get("ects_per_module", 5)))
    modules = max(0, (remaining + ects_per_module - 1) // ects_per_module)
    slack = calendar_weeks - modules * 2
    timing = ("leave ~%.1f weeks of slack" % slack if slack >= 0
              else "end ~%.1f weeks after graduation" % -slack)
    return "%d ECTS to %s: %.2f ECTS/week, %d modules at %d ECTS (14-day sprints %s)" % (
        remaining, graduation.isoformat(), per_week, modules, ects_per_module, timing,
    )


# ------------------------------------------------------------------------- logs


def daily_files(n: int = 30) -> list:
    files = sorted((DATA / "daily").glob("*.json"))
    return files[-n:]


def rows(n: int = 30) -> list:
    out = []
    for f in daily_files(n):
        r = read_json(f, {})
        if r:
            out.append(r)
    return out


def trend_line(all_rows: list) -> str:
    weights = [(r["date"], r["weight_kg"]) for r in all_rows if r.get("weight_kg")]
    if len(weights) < 2:
        return "weight trend: need at least 2 weigh-ins"
    cut = len(weights) // 2
    first = weights[:cut]
    last = weights[cut:]
    a = sum(w for _, w in first) / len(first)
    b = sum(w for _, w in last) / len(last)
    span_weeks = max(0.5, ((date.fromisoformat(last[-1][0]) - date.fromisoformat(first[0][0])).days or 1) / 7.0)
    delta = b - a
    return "weight %.1f -> %.1f kg over %.1f weeks (%+.2f kg/week)" % (a, b, span_weeks, delta / span_weeks)


def streak(all_rows: list) -> int:
    """Consecutive days with at least one non-negotiable done (never-break-the-chain)."""
    by_date = {r["date"]: r for r in all_rows}
    n, d = 0, today()
    for _ in range(400):
        r = by_date.get(d.isoformat())
        if not r:
            if n == 0:
                d -= timedelta(days=1)
                continue
            break
        done = (
            float(r.get("walk_km") or 0) >= 3.1
            or float(r.get("iu_min") or 0) >= 15
            or float(r.get("violin_min") or 0) > 0
            or (r.get("lift") or "none") not in ("none", "")
        )
        if not done:
            break
        n += 1
        d -= timedelta(days=1)
    return n


def score(row: dict) -> int:
    t = targets()
    s = 0
    s += 20 if row.get("diet") else 0
    s += 15 if float(row.get("walk_km") or 0) >= float(t.get("walk_km", 3.1)) else 0
    s += 25 if float(row.get("iu_morning_h") or 0) >= 1 else 0
    s += 10 if float(row.get("iu_examples") or 0) >= 1 else 0
    s += 5 if float(row.get("book_pages") or 0) >= 20 else 0
    s += 5 if float(row.get("german_min") or 0) >= 20 else 0
    s += 10 if float(row.get("violin_min") or 0) >= 5 else 0
    s += 10 if row.get("clean") else 0
    return s


# ---------------------------------------------------------------------- commands


def cmd_status(args) -> int:
    ensure()
    s = sprint()
    all_rows = rows(30)
    rec = read_json(DATA / "daily" / (today().isoformat() + ".json"), {})
    state = rec.get("alert_state") or "GREEN"
    blocks = blocks_for(today(), state)
    nxt = next_action(blocks, now())
    payload = {
        "date": today().isoformat(),
        "now": now().strftime("%H:%M"),
        "alert_state": state,
        "state_reason": rec.get("state_reason") or "",
        "sprint": sprint_line(s),
        "pace": pace_line(s),
        "next": nxt,
        "trend": trend_line(all_rows),
        "streak_days": streak(all_rows),
        "logged": bool(rec),
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    print("%s  %s  %s" % (payload["date"], payload["alert_state"], payload["now"]))
    if payload["state_reason"]:
        print("why: " + payload["state_reason"])
    print(payload["sprint"])
    print(payload["next"].get("label", ""), "(%s-%s)" % (payload["next"].get("start", ""), payload["next"].get("end", "")))
    if payload["next"].get("note"):
        print("  " + payload["next"]["note"])
    print(payload["trend"])
    print("streak: %d day(s)" % payload["streak_days"])
    return 0


def cmd_plan(args) -> int:
    ensure()
    d = today() if not args.date else date.fromisoformat(args.date)
    sleep_h = args.sleep
    stress = args.stress
    rec = read_json(DATA / "daily" / (d.isoformat() + ".json"), {})
    sleep_h = sleep_h if sleep_h is not None else rec.get("sleep_h")
    stress = stress if stress is not None else rec.get("stress")
    state, why = compute_state(sleep_h, stress)
    blocks = blocks_for(d, state)
    if args.json:
        print(json.dumps({"date": d.isoformat(), "state": state, "why": why, "blocks": blocks}, indent=2))
        return 0
    print("%s — %s (%s)" % (d.isoformat(), state, "; ".join(why)))
    for b in blocks:
        print("%s-%s  %-10s %s" % (b["start"], b["end"], b["id"], b["label"]))
    return 0


def cmd_log(args) -> int:
    ensure()
    d = date.fromisoformat(args.date) if args.date else today()
    path = DATA / "daily" / (d.isoformat() + ".json")
    rec = read_json(path, {"date": d.isoformat()})
    rec["date"] = d.isoformat()

    fields = {
        "sleep_h": args.sleep,
        "stress": args.stress,
        "weight_kg": args.weight,
        "waist_cm": args.waist,
        "walk_km": args.walk,
        "iu_min": args.iu_min,
        "iu_morning_h": args.iu_morning_h,
        "iu_examples": args.iu_examples,
        "book_pages": args.pages,
        "german_min": args.german,
        "violin_min": args.violin,
        "calories": args.calories,
        "protein_g": args.protein,
    }
    for k, v in fields.items():
        if v is not None:
            rec[k] = v
    if args.lift:
        rec["lift"] = args.lift
    if args.diet is not None:
        rec["diet"] = bool(args.diet)
    if args.clean is not None:
        rec["clean"] = bool(args.clean)
    if args.clean is None and "clean" not in rec:
        rec["clean"] = False

    state, why = compute_state(rec.get("sleep_h"), rec.get("stress"))
    rec["alert_state"] = state
    rec["state_reason"] = "; ".join(why)
    rec["score"] = score(rec)

    write_json(path, rec)
    _rewrite_csv()
    if args.json:
        print(json.dumps(rec, indent=2))
    else:
        print("%s  %s  score %d/100" % (d.isoformat(), state, rec["score"]))
        if rec.get("protein_g") is not None and float(rec["protein_g"]) < 200:
            print("protein floor missed: %.0f g of 200 g" % float(rec["protein_g"]))
        if rec.get("calories") is not None and not (2300 <= float(rec["calories"]) <= 2550):
            print("calories outside the 2,400 +/- 150 band")
    return 0


def _rewrite_csv() -> None:
    existing = {}
    path = DATA / "kpi.csv"
    if path.exists():
        try:
            with path.open(newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    if row.get("Date"):
                        existing[row["Date"]] = row
        except OSError:
            existing = {}
    for r in rows(400):
        existing[r["date"]] = {
            "Date": r["date"],
            "Alert_State": r.get("alert_state", ""),
            "Sleep_Hrs": r.get("sleep_h", ""),
            "Stress_1_10": r.get("stress", ""),
            "Weight_kg": r.get("weight_kg", ""),
            "Waist_cm": r.get("waist_cm", ""),
            "Potato_Protein_Diet": 1 if r.get("diet") else 0,
            "Walk_km": r.get("walk_km", ""),
            "Workout_Done": LIFT_LABELS.get(r.get("lift", "none"), r.get("lift", "")),
            "IU_Morning_Hrs": r.get("iu_morning_h", ""),
            "IU_1710_Examples": r.get("iu_examples", ""),
            "Book_Pages": r.get("book_pages", ""),
            "German_Mins": r.get("german_min", ""),
            "Violin_Mins": r.get("violin_min", ""),
            "Clean_Dopamine": 1 if r.get("clean") else 0,
            "Daily_Score_": r.get("score", ""),
        }
    ensure()
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_HEADER)
        w.writeheader()
        for key in sorted(existing):
            w.writerow(existing[key])
    os.replace(tmp, path)


def cmd_sprint(args) -> int:
    ensure()
    s = sprint()
    if args.start:
        s["start"] = date.fromisoformat(args.start).isoformat()
    if args.module:
        s["module"] = args.module
    if args.code:
        s["code"] = args.code
    if args.units_done is not None:
        s["units_done"] = args.units_done
    if args.units_total is not None:
        s["units_total"] = args.units_total
    if args.exam:
        s["exam_date"] = None if args.exam == "none" else date.fromisoformat(args.exam).isoformat()
    if args.ects_done is not None:
        s["ects_done_total"] = args.ects_done
    write_json(sprint_path(), s)
    if args.json:
        print(json.dumps(s, indent=2))
        return 0
    print(sprint_line(s))
    print(pace_line(s))
    nxt = [m for m in queue() if m.get("state") in ("active", "next")][:2]
    for m in nxt:
        print("  %s  %s (%d ECTS)" % (m["code"], m["title"], int(m["ects"])))
    return 0


def cmd_review(args) -> int:
    ensure()
    week = rows(7)
    if not week:
        print("no daily records yet — log one with: lifeos.py log --sleep 7 --stress 3")
        return 0
    avg_sleep = sum(float(r.get("sleep_h") or 0) for r in week) / len(week)
    scores = [int(r.get("score") or 0) for r in week]
    misses = []
    t = targets()
    days = len(week)
    if sum(float(r.get("book_pages") or 0) for r in week) < days * float(t.get("book_pages", 20)):
        misses.append("reading under %.0f pages/day" % float(t.get("book_pages", 20)))
    if sum(float(r.get("german_min") or 0) for r in week) < days * 20:
        misses.append("German under 20 min/day")
    if sum(float(r.get("violin_min") or 0) for r in week) < (5.0 * 25 * days / 7.0):
        misses.append("violin below 25 min x5 per week")
    clean = sum(1 for r in week if r.get("clean"))
    print("last %d days: avg %.1f h sleep, score %.0f/100, %d/%d clean days" % (len(week), avg_sleep, sum(scores) / len(scores), clean, len(week)))
    print(trend_line(rows(30)))
    print("streak: %d day(s)" % streak(rows(30)))
    print(sprint_line(sprint()))
    if misses:
        print("missed: " + ", ".join(misses))
    print("one question: which single block did you skip, and what was in front of it?")
    return 0


def cmd_learn(args) -> int:
    ensure()
    path = DATA / "memory.md"
    if not path.exists():
        write_text(path, "# Life OS — durable lessons\n\nAppend-only. One line per lesson, dated.\n\n")
    write_text(path, path.read_text(encoding="utf-8") + "- %s: %s\n" % (today().isoformat(), args.text.strip()))
    print("learned: " + args.text.strip())
    return 0


def cmd_memory(args) -> int:
    path = DATA / "memory.md"
    print(path.read_text(encoding="utf-8") if path.exists() else "no lessons recorded yet")
    return 0


def cmd_seed(args) -> int:
    ensure()
    s = sprint()
    sprint_path()
    write_json(sprint_path(), s)
    mem = DATA / "memory.md"
    if not mem.exists():
        write_text(
            mem,
            "# Life OS — durable lessons\n\nAppend-only. One line per lesson, dated.\n\n"
            "- 2026-11-13: state is computed from sleep and stress, never guessed.\n",
        )
    _rewrite_csv()
    print("seeded %s" % DATA)
    print(sprint_line(s))
    return 0


# --------------------------------------------------------------------------- cli


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="lifeos", description="Life OS deterministic engine")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="today's state, next action, sprint and trend")

    pl = sub.add_parser("plan", help="today's blocks for a state")
    pl.add_argument("--date")
    pl.add_argument("--sleep", type=float)
    pl.add_argument("--stress", type=int)

    lg = sub.add_parser("log", help="write or update one day")
    lg.add_argument("--date")
    lg.add_argument("--sleep", type=float, help="hours slept")
    lg.add_argument("--stress", type=int, help="1-10")
    lg.add_argument("--weight", type=float, help="kg, morning")
    lg.add_argument("--waist", type=float, help="cm, Sunday")
    lg.add_argument("--walk", type=float, help="km")
    lg.add_argument("--lift", choices=sorted(LIFT_LABELS))
    lg.add_argument("--iu-min", dest="iu_min", type=int)
    lg.add_argument("--iu-morning-h", dest="iu_morning_h", type=float)
    lg.add_argument("--iu-examples", dest="iu_examples", type=int)
    lg.add_argument("--pages", type=int)
    lg.add_argument("--german", type=int)
    lg.add_argument("--violin", type=int)
    lg.add_argument("--calories", type=float)
    lg.add_argument("--protein", type=float)
    lg.add_argument("--diet", type=int, choices=[0, 1])
    lg.add_argument("--clean", type=int, choices=[0, 1])

    sp = sub.add_parser("sprint", help="show or update the active module sprint")
    sp.add_argument("--start")
    sp.add_argument("--code")
    sp.add_argument("--module")
    sp.add_argument("--units-done", dest="units_done", type=int)
    sp.add_argument("--units-total", dest="units_total", type=int)
    sp.add_argument("--exam")
    sp.add_argument("--ects-done", dest="ects_done", type=int)

    sub.add_parser("review", help="seven-day review")
    sub.add_parser("seed", help="create data directory and defaults")

    ln = sub.add_parser("learn", help="append one durable lesson")
    ln.add_argument("text")
    sub.add_parser("memory", help="print durable lessons")
    return p


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    json_flag = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    args = build_parser().parse_args(argv)
    args.json = json_flag or getattr(args, "json", False)
    handler = {
        "status": cmd_status,
        "plan": cmd_plan,
        "log": cmd_log,
        "sprint": cmd_sprint,
        "review": cmd_review,
        "seed": cmd_seed,
        "learn": cmd_learn,
        "memory": cmd_memory,
    }[args.cmd]
    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
