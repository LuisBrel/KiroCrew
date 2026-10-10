"""The site-pack safety tiers as data, and the gate every action passes.

Usage:
  python3 tools/sites/tiers.py gmail.send          # tier and rule for one action
  python3 tools/sites/tiers.py --site youtube      # every action of one site

The gate is advice the agent applies, not a lock: it answers whether the facts the
agent states are enough for the action's tier. It never treats a flag as Luis's yes;
`approved` must mean he said yes to this exact preview in this conversation.

Exit codes: 0 found, 2 unknown site or action.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

TABLE_PATH = Path(__file__).resolve().with_name("tiers.json")
TIERS = ("T0", "T1", "T2")


def load(path: Path = TABLE_PATH) -> dict:
    table = json.loads(path.read_text(encoding="utf-8"))
    for site, actions in table["sites"].items():
        for action, tier in actions.items():
            if tier not in TIERS:
                raise ValueError(f"{site}.{action}: unknown tier {tier!r}")
    return table


def tier_of(action_id: str, table: dict | None = None) -> str:
    """'gmail.send' -> 'T2'. Raises KeyError for an unknown site or action."""
    table = table or load()
    site, _, action = action_id.partition(".")
    if not action:
        raise KeyError(f"action id must be <site>.<action>: {action_id!r}")
    return table["sites"][site][action]


@dataclass(frozen=True)
class Decision:
    allowed: bool
    tier: str
    reason: str


def gate(action_id: str, *, task_authorized: bool = False, approved: bool = False,
         count: int = 1, confirmed_count: int | None = None, table: dict | None = None) -> Decision:
    """Whether an action may run now.

    task_authorized: Luis asked for this kind of action in this task (enough for T1).
    approved: Luis said yes to this exact preview, after seeing it (needed for T2).
    count / confirmed_count: a bulk action (count > 1) runs only when Luis confirmed
    that same count; this applies to T1 and T2 alike.
    """
    try:
        tier = tier_of(action_id, table)
    except KeyError:
        return Decision(False, "", f"unknown action {action_id!r}: treat it as T2 and ask")
    if count < 1:
        return Decision(False, tier, "count must be at least 1")
    if tier == "T0":
        return Decision(True, tier, "read only")
    if count > 1 and confirmed_count != count:
        return Decision(False, tier, f"bulk action on {count} items: Luis must confirm the count {count}")
    if tier == "T1":
        if not task_authorized:
            return Decision(False, tier, "T1 needs this task's authorization for this kind of edit")
        return Decision(True, tier, "authorized edit to Luis's own item; read back after")
    if not approved:
        return Decision(False, tier, "T2 needs a preview and Luis's explicit yes on this exact action")
    return Decision(True, tier, "approved; run once, then read back")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    table = load()
    if len(argv) == 2 and argv[0] == "--site":
        actions = table["sites"].get(argv[1])
        if actions is None:
            print(f"tiers: unknown site {argv[1]!r}; one of {', '.join(table['sites'])}")
            return 2
        for action, tier in actions.items():
            print(f"{tier}  {argv[1]}.{action}")
        return 0
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        tier = tier_of(argv[0], table)
    except KeyError:
        print(f"tiers: unknown action {argv[0]!r}: treat it as T2 and ask Luis")
        return 2
    print(f"{argv[0]}: {tier}. {table['tiers'][tier]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
