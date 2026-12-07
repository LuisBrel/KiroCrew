#!/usr/bin/env python3
"""CLI / Agent bridge to inspect or batch-restock SOMATIC Pantry Inventory & Apple Reminders."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from db import get_connection, init_db, madrid_today_iso
from plan_engine import (
    batch_restock_pantry,
    compute_week_plan_and_shopping,
)
from reminders_bridge import export_shopping_to_reminders

LIVE_DB_PATH = Path.home() / ".kiro" / "crew" / "apps" / "somatic" / "data" / "somatic.db"


def main() -> int:
    parser = argparse.ArgumentParser(description="SOMATIC Pantry & Shopping CLI")
    parser.add_argument("--db", default=str(LIVE_DB_PATH if LIVE_DB_PATH.exists() else ROOT / "data" / "somatic.db"))
    parser.add_argument("--week", type=int, default=1)
    parser.add_argument("--status", action="store_true", help="Print pantry stock & weekly shopping list JSON")
    parser.add_argument("--json", dest="json_payload", help="JSON array of bought items to restock")
    parser.add_argument("--file", dest="json_file", help="Path to JSON file with bought items array")
    parser.add_argument("--mode", choices=["add", "set"], default="add")
    parser.add_argument("--export-reminders", dest="reminders_list", help="Export deficit shopping list to Apple Reminders list")
    args = parser.parse_args()

    conn = get_connection(args.db)
    try:
        init_db(conn)

        if args.json_payload or args.json_file:
            raw = Path(args.json_file).read_text(encoding="utf-8") if args.json_file else args.json_payload
            items = json.loads(raw)
            if not isinstance(items, list):
                raise SystemExit("Expected JSON array of grocery items")
            res = batch_restock_pantry(conn, items, mode=args.mode)
            conn.commit()
            print(json.dumps({"restock": res}, indent=2))

        plan = compute_week_plan_and_shopping(conn, max(1, min(24, args.week)), madrid_today_iso())

        if args.reminders_list:
            lines = [it["reminder_text"] for it in plan["shopping_list"]["items"]]
            rem = export_shopping_to_reminders(args.reminders_list, lines)
            print(json.dumps({"reminders_export": rem}, indent=2))

        if args.status or (not args.json_payload and not args.json_file and not args.reminders_list):
            print(json.dumps({
                "week_number": plan["week_number"],
                "shopping_list": plan["shopping_list"],
                "pantry_in_plan": [p for p in plan["pantry"] if p["weekly_need_grams"] > 0],
            }, indent=2))

    finally:
        conn.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
