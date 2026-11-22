#!/usr/bin/env python3
"""Thin CLI wrapper over backend.portfolio.Portfolio."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[3]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from backend.core import PanelError  # noqa: E402
from backend.portfolio import Portfolio  # noqa: E402


def _print(obj: object, as_json: bool) -> None:
    if as_json:
        print(json.dumps(obj, indent=2, ensure_ascii=False))
        return
    if isinstance(obj, dict) and "summary" in obj:
        s = obj["summary"]
        print(f"WIP: {s['wip_active']}/{s['wip_cap']} active | "
              f"Projects week: {s['project_logged_week_min']}/{s['project_active_budget_min']}m | "
              f"Goals week: {s['goal_logged_week_min']}/{s['goal_budget_week_min']}m")
        print(f"Guardrail [{s['guardrail']['status']}]: {s['guardrail']['message']}")
        if s.get("up_next"):
            u = s["up_next"]
            print(f"Up Next: [{u['project_id']}] {u['step_title']} ({u['step_id']})")
        else:
            print("Up Next: No unblocked step on active projects.")
    else:
        print(json.dumps(obj, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Personal Crew Projects & Goals Portfolio CLI")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show full portfolio state")
    sub.add_parser("next", help="Show single next unblocked step + guardrail")
    sub.add_parser("allocate", help="Show weekly time allocation summary")

    p_seed = sub.add_parser("seed", help="Seed default projects & goals if missing")
    p_seed.add_argument("--force", action="store_true")

    p_ap = sub.add_parser("add-project", help="Add a project")
    p_ap.add_argument("--name", required=True)
    p_ap.add_argument("--id", dest="project_id", default=None)
    p_ap.add_argument("--category", default="engineering")
    p_ap.add_argument("--status", default="queued")
    p_ap.add_argument("--priority", default="medium")
    p_ap.add_argument("--budget", type=int, default=60)
    p_ap.add_argument("--repo", default="")
    p_ap.add_argument("--ext", default="")
    p_ap.add_argument("--notes", default="")

    p_up = sub.add_parser("update-project", help="Update a project")
    p_up.add_argument("--id", required=True)
    p_up.add_argument("--status", default=None)
    p_up.add_argument("--priority", default=None)
    p_up.add_argument("--budget", type=int, default=None)
    p_up.add_argument("--repo", default=None)
    p_up.add_argument("--notes", default=None)

    p_sw = sub.add_parser("swap", help="Swap an active project with another")
    p_sw.add_argument("--activate", required=True)
    p_sw.add_argument("--pause", required=True)
    p_sw.add_argument("--pause-to", default="queued")

    p_sa = sub.add_parser("step-add", help="Add a step to a project")
    p_sa.add_argument("--project", required=True)
    p_sa.add_argument("--title", required=True)
    p_sa.add_argument("--id", dest="step_id", default=None)
    p_sa.add_argument("--blocked-by", action="append", default=[])

    p_ss = sub.add_parser("step-status", help="Set step status")
    p_ss.add_argument("--project", required=True)
    p_ss.add_argument("--step", required=True)
    p_ss.add_argument("--status", required=True)
    p_ss.add_argument("--follow-up", default=None)

    p_fu = sub.add_parser("followup-add", help="Add a follow-up to a project")
    p_fu.add_argument("--project", required=True)
    p_fu.add_argument("--text", required=True)

    p_lt = sub.add_parser("log-time", help="Log minutes to a project or goal")
    p_lt.add_argument("--id", required=True)
    p_lt.add_argument("--min", type=int, required=True)
    p_lt.add_argument("--kind", default="project", choices=("project", "goal"))
    p_lt.add_argument("--step", default="")
    p_lt.add_argument("--note", default="")

    p_lc = sub.add_parser("log-cost", help="Log EUR expense to a project or goal")
    p_lc.add_argument("--id", required=True)
    p_lc.add_argument("--eur", type=float, required=True)
    p_lc.add_argument("--kind", default="project", choices=("project", "goal"))
    p_lc.add_argument("--note", default="")

    p_gu = sub.add_parser("goal-update", help="Update a goal")
    p_gu.add_argument("--id", required=True)
    p_gu.add_argument("--status", default=None)
    p_gu.add_argument("--progress", type=int, default=None)
    p_gu.add_argument("--next-action", default=None)
    p_gu.add_argument("--budget", type=int, default=None)

    p_lr = sub.add_parser("learn", help="Record a durable decision or heuristic")
    p_lr.add_argument("note")
    p_lr.add_argument("--section", default="Decisions")

    args = parser.parse_args(argv)
    pf = Portfolio(APP_ROOT)

    try:
        if args.cmd == "status":
            _print(pf.view(), args.json)
        elif args.cmd == "next":
            v = pf.view()
            _print({"up_next": v["summary"]["up_next"], "guardrail": v["summary"]["guardrail"],
                    "wip": f"{v['summary']['wip_active']}/{v['summary']['wip_cap']}"}, args.json)
        elif args.cmd == "allocate":
            v = pf.view()
            _print({"summary": v["summary"], "projects": [
                {"id": p["id"], "status": p["status"], "week_min": p["week_logged_min"],
                 "budget_min": p["weekly_budget_min"], "total_min": p["total_logged_min"]}
                for p in v["projects"]
            ], "goals": [
                {"id": g["id"], "week_min": g["week_logged_min"],
                 "budget_min": g["weekly_budget_min"], "total_min": g["total_logged_min"]}
                for g in v["goals"]
            ]}, args.json)
        elif args.cmd == "seed":
            _print(pf.seed(force=args.force), args.json)
        elif args.cmd == "add-project":
            _print(pf.add_project(name=args.name, category=args.category, status=args.status,
                                  priority=args.priority, weekly_budget_min=args.budget,
                                  repo_path=args.repo, external_ref=args.ext, notes=args.notes,
                                  project_id=args.project_id), args.json)
        elif args.cmd == "update-project":
            _print(pf.update_project(args.id, status=args.status, priority=args.priority,
                                     weekly_budget_min=args.budget, repo_path=args.repo,
                                     notes=args.notes), args.json)
        elif args.cmd == "swap":
            _print(pf.swap_projects(args.activate, args.pause, args.pause_to), args.json)
        elif args.cmd == "step-add":
            _print(pf.add_step(args.project, args.title, args.step_id, args.blocked_by), args.json)
        elif args.cmd == "step-status":
            _print(pf.set_step_status(args.project, args.step, args.status, args.follow_up), args.json)
        elif args.cmd == "followup-add":
            _print(pf.add_followup(args.project, args.text), args.json)
        elif args.cmd == "log-time":
            _print(pf.log_time(args.id, args.min, args.kind, args.step, args.note), args.json)
        elif args.cmd == "log-cost":
            _print(pf.log_cost(args.id, args.eur, args.kind, args.note), args.json)
        elif args.cmd == "goal-update":
            _print(pf.update_goal(args.id, status=args.status, progress_pct=args.progress,
                                  next_action=args.next_action, weekly_budget_min=args.budget), args.json)
        elif args.cmd == "learn":
            _print(pf.learn(args.note, args.section), args.json)
    except PanelError as exc:
        print(f"ERROR [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
