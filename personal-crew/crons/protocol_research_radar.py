#!/usr/bin/env python3
"""Cron: Protocol Research Breakthrough Radar -- scheduled, versioned artifact.

The Radar used to be a skill package. It is a *schedule*, not a capability the
model invokes, so it is a cron: this module is the thin, deterministic
KiroCrew cron wrapper (zero model tokens) around the one fixed launch boundary,
`crons/protocol-research-breakthrough-radar/bin/run-scan.sh`, which drives the
engine bundled in this same app at `personal-protocol/lifeos-engine`. Both moved
here from the agents repository on 2026-10-01. Every path is resolved from this
file's own location (the kirocrew_apps checkout or the installed app), never from
AGENTS_ROOT or a home-directory default.

It never browses, downloads, archives or reads papers, and it fails closed if the
launcher is missing or stops with the retirement guard (exit 78). Each run writes
a dated markdown artifact under this app's `data/radar/` (git-ignored) for human review and
reports only structured counts.

Registers as: crons/protocol_research_radar.py:main
Suggested schedule: on demand, e.g. weekly Mon 09:00.
"""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(__file__).resolve().parent / "protocol-research-breakthrough-radar" / "bin" / "run-scan.sh"
RADAR_DIR = APP_ROOT / "data" / "radar"
TIMEOUT = 1700


def _run_scan() -> tuple[int, str]:
    """Run the fixed launcher. Never raises; returns (exit_code, output)."""
    if not LAUNCHER.exists():
        return 78, f"launcher not found: {LAUNCHER}"
    try:
        res = subprocess.run(
            ["bash", str(LAUNCHER)],
            capture_output=True, text=True, timeout=TIMEOUT, cwd=str(APP_ROOT),
        )
    except subprocess.TimeoutExpired:
        return 1, "timed out after 1700s"
    except OSError as exc:
        return 1, f"exec failed: {exc}"
    if res.returncode != 0:
        # keep the reason: a failure after partial stdout must not lose stderr
        return res.returncode, "\n".join(p for p in (res.stdout.strip(), res.stderr.strip()) if p)
    return res.returncode, (res.stdout or res.stderr).strip()


def main(ctx) -> None:
    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")

    code, output = _run_scan()

    summary = [f"📡 **Research radar — {date}**"]
    if code == 78:
        summary.append("⚠️ blocked (fail-closed): retirement guard or missing runtime")
        summary.append(f"  {output[:400]}")
    elif code in (3, 4):
        # with-keychain-env.sh: 3 = wrong default keychain, 4 = a Keychain item is missing
        summary.append(f"⚠️ blocked (fail-closed): Keychain requirement unmet (exit {code})")
        summary.append(f"  {output[:400]}")
    elif code != 0:
        summary.append(f"⚠️ scan failed (exit {code})")
        summary.append(f"  {output[:400]}")
    else:
        summary.append("  scan complete — see the dated artifact")
        if output:
            summary.append("")
            summary.extend("  " + ln for ln in output.splitlines()[:20])

    saved = RADAR_DIR / f"{date}.md"
    try:
        saved.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join([
            f"# 📡 Research radar — {date}",
            "",
            f"- Generated: {stamp}",
            f"- Launcher: `{LAUNCHER}`",
            f"- Exit code: {code}",
            "",
            "## Launcher output",
            "",
            "```",
            output or "(no output)",
            "```",
            "",
            "_Human review is required before any paper is downloaded, archived, or "
            "used as canonical knowledge._",
            "",
        ])
        saved.write_text(body, encoding="utf-8")
        (saved.parent / "latest.md").write_text(body, encoding="utf-8")
        summary.append(f"  saved: `{saved}`")
    except OSError as exc:
        summary.append(f"⚠️ could not save artifact: {exc}")

    ctx.notify("\n".join(summary))


class _MockCtx:
    def notify(self, message: str) -> None:
        print(message)


if __name__ == "__main__":
    main(_MockCtx())
