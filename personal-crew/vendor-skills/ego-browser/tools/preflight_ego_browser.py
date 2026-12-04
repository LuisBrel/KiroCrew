"""Preflight for the ego-browser skill: is Ego Lite installed, connected, and is the router intact?

Usage: python3 tools/preflight_ego_browser.py [--no-connect] [--timeout SECONDS] [--json]

Exit codes (stable):
  0   ready; WARN lines may follow (a second ego-browser copy, a newer vendor version)
  78  not usable: the router SKILL.md was overwritten or this folder is a link;
      an unmanaged second ego-browser copy can bypass this router;
      EGO_BROWSER_BIN is set but is not an executable file; the ego-browser command
      is not installed; or this OS has no Ego Lite and no command was found
  75  installed but not connected (Ego Lite not running, or onboarding unfinished)
  2   bad arguments

The command is looked up in this order: the EGO_BROWSER_BIN environment variable,
then PATH, then the onboarding default ~/.local/bin/ego-browser (references/install.md).
It runs at most one local command, `ego-browser nodejs -e "console.log(...)"`, under
a hard timeout. It installs, launches and downloads nothing, and only reads: the
app's Info.plist for its version (macOS) and the SKILL.md of other ego-browser
copies that the Ego Lite app writes into agent skill folders. The LinkedIn records
(the app's data/linkedin/, tools/linkedin/desk_paths.py) are user data: it reports
where they are and warns when files sit in an old location an app update wipes, but
never opens one.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "tools" / "linkedin"))
import desk_paths  # noqa: E402
ROUTER_MARKER = "personal-crew-local-router"
READY = "ego-browser ready"
EX_OK = 0
EX_NOT_USABLE = 78
EX_NOT_CONNECTED = 75
ENV_BIN = "EGO_BROWSER_BIN"
# Ego Lite ships for macOS only as of 2026-10-01 (Windows closed beta, Linux on the
# roadmap: github.com/citrolabs/ego-lite README). A command found on another OS is used.
SUPPORTED_PLATFORMS = ("darwin",)
# Written by scripts/install.sh (v1.5).
APP_BUNDLES = ("/Applications/ego lite.app", "~/Applications/ego lite.app")
# Where the Ego Lite app and `npx skills add` put their own ego-browser copy
# (lite.ego.app quick start; citrolabs/ego-lite issue #393). Read, never written.
OTHER_COPY_DIRS = ("~/.agents/skills", "~/.claude/skills", "~/.codex/skills",
                   "~/.pi/agent/skills", "~/.kiro/skills", "~/.kiro/crew/skills",
                   "~/.gemini/config/skills", "~/.gemini/antigravity-cli/skills")


def router_problem(skill_dir: Path = SKILL_DIR) -> str:
    """Return why the router cannot be trusted, or "" when it is intact."""
    router = skill_dir / "SKILL.md"
    if skill_dir.is_symlink() or router.is_symlink():
        return "the skill folder or SKILL.md is a symlink; the app's copy must be a real file"
    if not router.is_file():
        return "SKILL.md is missing"
    if ROUTER_MARKER not in router.read_text(encoding="utf-8", errors="replace"):
        return "SKILL.md lost the Personal Crew router marker (a vendor upgrade may have overwritten it)"
    if not (skill_dir / "references" / "vendor-SKILL.md").is_file():
        return "references/vendor-SKILL.md is missing"
    return ""


def _executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def locate_binary(env=None) -> tuple[str, str]:
    """(path, problem). problem is set only when EGO_BROWSER_BIN is set and unusable."""
    env = os.environ if env is None else env
    configured = (env.get(ENV_BIN) or "").strip()
    if configured:
        path = Path(configured).expanduser()
        if _executable(path):
            return str(path), ""
        return "", f"{ENV_BIN}={configured} is not an executable file"
    found = shutil.which("ego-browser")
    if found:
        return found, ""
    fallback = Path.home() / ".local" / "bin" / "ego-browser"
    return (str(fallback), "") if _executable(fallback) else ("", "")


def find_binary() -> str:
    """The ego-browser command, or "" (kept for callers that only need the path)."""
    return locate_binary()[0]


def front_matter_version(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    head = re.match(r"\A---\r?\n(.*?)\r?\n---", text, re.S)
    found = re.search(r'(?m)^\s*version:\s*["\']?([0-9][\w.\-]*)', head.group(1)) if head else None
    return found.group(1) if found else ""


def version_key(value: str) -> tuple:
    return tuple(int(p) if p.isdigit() else 0 for p in re.split(r"[.\-]", value)) if value else ()


def app_version() -> str:
    """CFBundleShortVersionString of the installed Ego Lite app, read from its Info.plist."""
    if sys.platform != "darwin":
        return ""
    for bundle in APP_BUNDLES:
        plist = Path(bundle).expanduser() / "Contents" / "Info.plist"
        try:
            with plist.open("rb") as fh:
                data = plistlib.load(fh)
        except (OSError, plistlib.InvalidFileException, ValueError):
            continue
        version = data.get("CFBundleShortVersionString") or data.get("CFBundleVersion")
        if version:
            return str(version)
    return ""


def other_copies(skill_dir: Path = SKILL_DIR, dirs=None) -> list[dict]:
    """ego-browser copies outside this app that an agent may load instead of this router."""
    ours = skill_dir.resolve()
    found = []
    for base in OTHER_COPY_DIRS if dirs is None else dirs:
        entry = Path(base).expanduser() / "ego-browser"
        if not (entry.exists() or entry.is_symlink()):
            continue
        try:
            if entry.resolve() == ours:
                continue
        except OSError:
            pass
        skill = entry / "SKILL.md"
        text = skill.read_text(encoding="utf-8", errors="replace") if skill.is_file() else ""
        installed = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew" / "vendor-skills" / "ego-browser"
        if (entry.is_symlink() and installed.is_dir() and not installed.is_symlink()
                and entry.resolve() == installed.resolve() and ROUTER_MARKER in text):
            # Source-tree preflight may see the canonical installed router.
            continue
        found.append({"path": str(entry), "version": front_matter_version(skill),
                      "router": ROUTER_MARKER in text})
    return found


def warnings(skill_dir: Path = SKILL_DIR, copies=None) -> list[str]:
    ours = front_matter_version(skill_dir / "references" / "vendor-SKILL.md")
    out = []
    for copy in other_copies(skill_dir) if copies is None else copies:
        kind = "another Personal Crew router copy" if copy["router"] else f"vendor {copy['version'] or '?'}"
        out.append(f"second ego-browser copy at {copy['path']} ({kind}); an agent that loads it "
                   "bypasses this router. Move it aside only with the user's yes.")
        if not copy["router"] and version_key(copy["version"]) > version_key(ours):
            out.append(f"vendor {copy['version']} at {copy['path']} is newer than ours ({ours}): "
                       f"python3 tools/refresh_ego_browser.py --from {copy['path']}")
    return out


def vendor_drift(skill_dir: Path = SKILL_DIR, vendor_path: Path | None = None) -> list[str]:
    """Report changed vendor-owned files, including changes without a version bump."""
    vendor_path = vendor_path or Path.home() / ".local" / "share" / "ego" / "ego-skills" / "SKILL.md"
    current = skill_dir / "references" / "vendor-SKILL.md"
    if not vendor_path.is_file():
        return ["Ego vendor skill is unavailable; vendor drift could not be checked."]
    vendor_root = vendor_path.parent
    pairs = [(vendor_path, current, "SKILL.md")]
    for rel in ("references/api.md", "references/install.md", "references/clearing-state.md", "scripts/install.sh"):
        upstream = vendor_root / rel
        if upstream.is_file():
            pairs.append((upstream, skill_dir / rel, rel))
    tree = vendor_root / "learnings"
    try:
        if tree.is_dir():
            for upstream in sorted(tree.rglob("*")):
                if upstream.is_file():
                    rel = upstream.relative_to(vendor_root)
                    pairs.append((upstream, skill_dir / rel, rel.as_posix()))
                    if len(pairs) > 500:
                        return ["Vendor skill has too many files to compare; inspect it before refreshing."]
        changed = []
        if tree.is_dir():
            local_tree = skill_dir / "learnings"
            for local in sorted(local_tree.rglob("*")) if local_tree.is_dir() else ():
                if local.is_file() and not (tree / local.relative_to(local_tree)).is_file():
                    changed.append("learnings/" + local.relative_to(local_tree).as_posix() + " (removed upstream)")
                    if len(changed) > 500:
                        return ["Vendor skill has too many files to compare; inspect it before refreshing."]
        for upstream, local, label in pairs:
            if not local.is_file():
                changed.append(label)
                continue
            if upstream.stat().st_size > 1_000_000 or local.stat().st_size > 1_000_000:
                return ["Vendor skill contains a file too large to compare; inspect it before refreshing."]
            if hashlib.sha256(upstream.read_bytes()).digest() != hashlib.sha256(local.read_bytes()).digest():
                changed.append(label)
    except OSError:
        return ["Vendor skill comparison failed; inspect the installed vendor copy."]
    if changed:
        names = ", ".join(changed[:8]) + (f" (+{len(changed) - 8} more)" if len(changed) > 8 else "")
        return [f"Ego vendor content differs from the shared copy ({names}; vendor {front_matter_version(vendor_path) or '?'}; "
                f"shared {front_matter_version(current) or '?'}). Review with "
                f"python3 tools/refresh_ego_browser.py --from {vendor_root}"]
    return []


def linkedin_records(skill_dir: Path = SKILL_DIR) -> tuple[str, list[str]]:
    """(records folder or its problem, warnings). Checks names only, never file contents."""
    try:
        root = str(desk_paths.state_root(skill_root=skill_dir))
    except desk_paths.StateRootError as exc:
        return f"unknown ({exc})", []
    found = []
    for old in desk_paths.legacy_roots_for(skill_dir):
        if old.is_dir() and any(p.is_file() for p in old.rglob("*")):
            found.append(f"LinkedIn records still at {old}, which an app update wipes; move them into "
                         f"{root} (Mac runbook step R9-3). Do not delete them.")
    return root, found


def check(no_connect: bool, timeout: float) -> dict:
    records, records_warnings = linkedin_records()
    result = {"status": "", "exit": EX_NOT_USABLE, "binary": "", "message": "",
              "vendor_version": front_matter_version(SKILL_DIR / "references" / "vendor-SKILL.md"),
              "app_version": "", "warnings": list(records_warnings), "linkedin_records": records}
    problem = router_problem()
    if problem:
        result.update(status="not-usable", message=f"router check failed: {problem}. "
                      "Restore SKILL.md from git; do not run browser work.")
        return result
    binary, problem = locate_binary()
    if problem:
        result.update(status="not-usable", message=f"{problem}. Fix or unset it; see references/install.md.")
        return result
    if not binary:
        if sys.platform not in SUPPORTED_PLATFORMS:
            result.update(status="unsupported", message=(
                f"Ego Lite ships for macOS only and no ego-browser command was found on {sys.platform}. "
                "LinkedIn drafting still works; publish by hand (references/linkedin/browser-ops.md "
                f"Appendix A). Set {ENV_BIN} if a build is installed elsewhere."))
        else:
            result.update(status="not-installed", message=(
                f"the ego-browser command was not found ({ENV_BIN}, PATH, ~/.local/bin). Ego Lite is "
                "not installed or onboarding is unfinished; see references/install.md. Do not install "
                "it without the user's yes."))
        return result
    copies = other_copies()
    result.update(
        binary=binary,
        app_version=app_version(),
        warnings=result["warnings"] + warnings(copies=copies) + vendor_drift(),
    )
    if copies:
        result.update(
            status="not-usable",
            message=(
                "an unmanaged ego-browser copy can bypass this router; move it aside "
                "only with the user's yes, then rerun the preflight"
            ),
        )
        return result
    if no_connect:
        result.update(status="installed", exit=EX_OK, message=f"{binary} (connection not checked)")
        return result
    try:
        proc = subprocess.run([binary, "nodejs", "-e", f"console.log('{READY}')"],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        result.update(status="not-connected", exit=EX_NOT_CONNECTED, message=(
            f"no answer within {timeout:.0f} s. Ask the user to open Ego Lite and finish onboarding, "
            "then rerun this preflight once."))
        return result
    except OSError as exc:
        result.update(status="not-installed", message=f"{binary} could not start "
                      f"({exc.__class__.__name__}); see references/install.md.")
        return result
    # Ego Lite 0.5.1.13 relays the node console output on stderr; newer builds
    # may use stdout. Accept the ready marker on either stream, exit code zero.
    if proc.returncode == 0 and (READY in (proc.stdout or "") or READY in (proc.stderr or "")):
        result.update(status="ready", exit=EX_OK, message=binary)
        return result
    first = ((proc.stderr or proc.stdout or "").strip().splitlines() or [""])[0][:200]
    result.update(status="not-connected", exit=EX_NOT_CONNECTED, message=(
        f"exit {proc.returncode}: {first} -- ask the user to open Ego Lite and finish onboarding, "
        "then rerun this preflight once."))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-connect", action="store_true", help="check installation only")
    parser.add_argument("--timeout", type=float, default=20.0, help="connection check cap, seconds (max 60)")
    parser.add_argument("--json", action="store_true", help="print one JSON object instead of text")
    args = parser.parse_args(argv)
    result = check(args.no_connect, max(1.0, min(args.timeout, 60.0)))
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        versions = ", ".join(v for v in (
            f"vendor skill {result['vendor_version']}" if result["vendor_version"] else "",
            f"Ego Lite app {result['app_version']}" if result["app_version"] else "") if v)
        print(f"PREFLIGHT {result['status']}: {result['message']}" + (f" [{versions}]" if versions else ""))
        for line in result["warnings"]:
            print(f"WARN {line}")
    return result["exit"]


if __name__ == "__main__":
    sys.exit(main())
