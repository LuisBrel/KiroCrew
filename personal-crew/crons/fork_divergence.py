#!/usr/bin/env python3
"""Cron: Fork Divergence Report -- deterministic, zero-LLM.

Compares origin/main (nibelung-vault fork of KiroCrew) against upstream/main
(kirodotdev/KiroCrew) and delivers a compact summary: ahead/behind counts,
newest upstream commits, and the most-affected files. Also saves a dated
markdown copy under workspace/reports/.

Registers as: crons/fork_divergence.py:main
Suggested schedule: Sunday and Wednesday mornings.
"""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

REPO = Path("/Users/luisbrel/kirocrew-build")
TIMEOUT = 180


def _git(*args: str) -> tuple[int, str]:
    try:
        res = subprocess.run(
            ["git", "-C", str(REPO), *args],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
    except Exception as exc:  # never crash the scheduler
        return 1, f"git failed: {exc}"
    return res.returncode, (res.stdout or res.stderr).strip()


def _fmt():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(
        "imessage_format", Path(__file__).resolve().with_name("imessage_format.py"))
    _m = _ilu.module_from_spec(_spec)
    sys.modules[_spec.name] = _m
    _spec.loader.exec_module(_m)
    return _m


def _alert(ctx, title: str, raw: str) -> None:
    """ALERT bubble with sanitized cause; falls back to plain text."""
    try:
        f = _fmt()
        cause = f.sanitize_error(raw)
        for b in f.format_message("ALERT", title, [f.Section(items=[
            f.Item(lead=cause, bullet=False)])]):
            ctx.notify(b)
    except Exception:
        ctx.notify(f"{title}: {str(raw)[:300]}")


def main(ctx) -> None:
    # Best-effort refresh; the report uses whatever refs exist if fetch fails.
    _git("fetch", "--all", "--quiet")

    rc, counts = _git(
        "rev-list", "--left-right", "--count", "origin/main...upstream/main"
    )
    if rc != 0:
        _alert(ctx, "Fork divergence check failed", str(counts))
        return
    parts = counts.split()
    ahead, behind = (parts[0], parts[1]) if len(parts) == 2 else ("?", "?")

    _, log = _git(
        "log", "--oneline", "--no-merges", "--max-count=25",
        "origin/main..upstream/main",
    )
    _, stat = _git("diff", "--stat", "origin/main...upstream/main")

    date = datetime.now().strftime("%Y-%m-%d")
    lines = [
        f"🔀 **Fork Divergence -- {date}**",
        "",
        f"**Ahead of upstream:** {ahead} commits  ·  **Behind upstream:** {behind} commits",
        "",
    ]
    if log and not log.startswith("git failed"):
        lines.append("**Newest upstream commits:**")
        for ln in log.splitlines()[:12]:
            lines.append(f"  • {ln}")
    if stat and not stat.startswith("git failed"):
        tail = stat.strip().splitlines()[-12:]
        lines.append("")
        lines.append("**Most-affected files (diffstat tail):**")
        lines.append("```")
        lines.extend(tail)
        lines.append("```")

    out_dir = Path.home() / ".kiro" / "crew" / "workspace" / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = out_dir / f"fork-divergence-{date}.md"
    doc.write_text("\n".join(lines), encoding="utf-8")

    lines.append("")
    lines.append(f"_Saved: {doc}_")
    ctx.notify("\n".join(lines))
