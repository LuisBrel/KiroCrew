#!/usr/bin/env python3
"""Bring the engine's registered checkout up to this app's engine.bundle (fast-forward only).

    python scripts/sync_engine_checkout.py [--checkout PATH] [--bundle PATH]

The engine runs from its own registered git checkout, never from the app's engine/ folder
(README, Engine). This script is how the app updates that checkout, so nobody edits it by
hand. Defaults: the bundle beside this app (``<app>/engine.bundle``) and the engine's
canonical checkout, ``Desktop/_CONTENT/video-pipeline`` under the home folder (the path
the engine itself hardcodes in tools/session_workspace.py).

It refuses, changing nothing, unless the checkout is a git checkout of its own, on branch
main, with ``git status --porcelain`` empty, whose ``configs/repository-identity.json``
names this folder as the canonical root and whose origin (fetch and push) is that
repository's GitHub URL. Then it fetches main from the bundle (objects and FETCH_HEAD
only; no ref, remote or config is written), fast-forwards with ``git merge --ff-only``,
and checks HEAD is the bundle's main. It never forces, resets, stashes, pushes or touches
origin. Exit 0 with one ``OK:`` line on stdout; exit 2 with one ``REFUSED:`` line on
stderr, with no branch, working file, remote or setting changed (a refusal after the
fetch leaves only unreferenced objects and FETCH_HEAD); exit 3 when git itself failed or
timed out.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DEFAULT_BUNDLE = APP / "engine.bundle"
DEFAULT_CHECKOUT = Path.home() / "Desktop" / "_CONTENT" / "video-pipeline"
GIT_TIMEOUT = 120
FETCH_TIMEOUT = 600


class Refused(Exception):
    """The checkout is not in a state this script may change; nothing was changed."""


class GitFailed(Exception):
    """git exited non-zero or timed out."""


def _git(args: list[str], cwd: Path | None = None, timeout: int = GIT_TIMEOUT, check: bool = True) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        proc = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise GitFailed(f"git {args[0]} timed out after {timeout} s") from exc
    except OSError as exc:
        raise GitFailed(f"git could not run: {exc}") from exc
    if check and proc.returncode != 0:
        raise GitFailed(f"git {' '.join(args[:2])} failed: {proc.stderr.strip()[:300]}")
    return proc.stdout.strip() if proc.returncode == 0 else ""


def bundle_main(bundle: Path) -> str:
    if not bundle.is_file():
        raise Refused(f"engine.bundle not found: {bundle}")
    for line in _git(["bundle", "list-heads", str(bundle), "refs/heads/main"]).splitlines():
        sha, _, ref = line.partition(" ")
        if ref == "refs/heads/main" and len(sha) == 40:
            return sha
    raise Refused(f"engine.bundle has no refs/heads/main: {bundle}")


def check_checkout(checkout: Path) -> tuple[str, list[str]]:
    """Refuse unless ``checkout`` is a clean, registered checkout of main. Returns (HEAD, origin URLs)."""
    if not (checkout / ".git").is_dir() or checkout.is_symlink():
        raise Refused(f"not a git checkout with its own .git folder: {checkout}")
    top = _git(["rev-parse", "--show-toplevel"], cwd=checkout)
    if Path(top).resolve() != checkout.resolve():
        raise Refused(f"not the top of its git checkout: {checkout}")
    identity_path = checkout / "configs" / "repository-identity.json"
    try:
        identity = json.loads(identity_path.read_text(encoding="utf-8"))
        repository = identity["repository"]
        canonical = identity["canonicalRoot"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Refused(f"cannot read the engine's repository identity {identity_path}: {exc}") from None
    if not isinstance(canonical, str) or Path(canonical) not in (checkout.absolute(), checkout.resolve()):
        raise Refused(f"this folder is not the engine's canonical root ({canonical}): {checkout}")
    allowed = {f"git@github.com:{repository}.git", f"https://github.com/{repository}.git"}
    fetch_urls = _git(["remote", "get-url", "--all", "origin"], cwd=checkout, check=False).splitlines()
    push_urls = _git(["remote", "get-url", "--push", "--all", "origin"], cwd=checkout, check=False).splitlines()
    if not fetch_urls or not push_urls or not set(fetch_urls + push_urls) <= allowed or len(push_urls) != 1:
        raise Refused(f"origin is missing or not {repository} on GitHub (fetch {fetch_urls}, push {push_urls})")
    branch = _git(["symbolic-ref", "--quiet", "--short", "HEAD"], cwd=checkout, check=False)
    if branch != "main":
        raise Refused(f"not on branch main (on {branch or 'a detached HEAD'}): {checkout}")
    if _git(["status", "--porcelain"], cwd=checkout):
        raise Refused(f"uncommitted changes or untracked files; commit or move them first: {checkout}")
    return _git(["rev-parse", "HEAD"], cwd=checkout), fetch_urls + push_urls


def sync(checkout: Path, bundle: Path) -> str:
    target = bundle_main(bundle)
    head, origin = check_checkout(checkout)
    if head == target:
        return f"OK: {checkout} already at {target[:12]} (the bundle's main)"
    _git(["fetch", "--no-tags", "--quiet", str(bundle), "refs/heads/main"], cwd=checkout, timeout=FETCH_TIMEOUT)
    fetched = _git(["rev-parse", "FETCH_HEAD"], cwd=checkout)
    if fetched != target:
        raise Refused(f"fetched {fetched[:12]} but the bundle's main is {target[:12]}")
    ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", "FETCH_HEAD", "HEAD"], cwd=checkout,
                              capture_output=True, timeout=GIT_TIMEOUT).returncode == 0
    if ancestor:
        raise Refused(f"main at {head[:12]} is ahead of the bundle's main {target[:12]}; nothing to do by hand here")
    behind = subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", "FETCH_HEAD"], cwd=checkout,
                            capture_output=True, timeout=GIT_TIMEOUT).returncode == 0
    if not behind:
        raise Refused(f"main at {head[:12]} has diverged from the bundle's main {target[:12]}")
    _git(["merge", "--ff-only", "--quiet", "FETCH_HEAD"], cwd=checkout)
    now = _git(["rev-parse", "HEAD"], cwd=checkout)
    if now != target:
        raise GitFailed(f"after the fast-forward HEAD is {now[:12]}, not the bundle's main {target[:12]}")
    after = (_git(["remote", "get-url", "--all", "origin"], cwd=checkout).splitlines()
             + _git(["remote", "get-url", "--push", "--all", "origin"], cwd=checkout).splitlines())
    if after != origin:
        raise GitFailed(f"origin changed during the update: {after}")
    return f"OK: {checkout} fast-forwarded {head[:12]}..{target[:12]} from {bundle}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--checkout", type=Path, default=DEFAULT_CHECKOUT)
    parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE)
    args = parser.parse_args(argv)
    try:
        print(sync(args.checkout.expanduser(), args.bundle.expanduser()))
        return 0
    except Refused as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    except (GitFailed, subprocess.TimeoutExpired) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
