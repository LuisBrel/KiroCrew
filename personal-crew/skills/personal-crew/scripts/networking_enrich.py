#!/usr/bin/env python3
"""Locally classify and summarize at most six public networking candidates.

Input is public repository/paper metadata only. Laya and the existing brief
curator run locally; if either model is unavailable, deterministic source text
remains intact. No LinkedIn pages, credentials, or user profile text are read.
"""
from __future__ import annotations

import argparse
import contextlib
import ipaddress
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


def _local_endpoint(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password:
            return False
        host = (parsed.hostname or "").casefold()
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = host == "localhost"
        port = parsed.port
        return loopback and port != 0 and not parsed.query and not parsed.fragment
    except ValueError:
        return False


def _proxy_free_environment() -> dict[str, str]:
    """Keep the local inference child from sending loopback requests to a proxy."""
    env = os.environ.copy()
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        env.pop(key, None)
    env["NO_PROXY"] = "*"
    env["no_proxy"] = "*"
    return env


def enrich(items: list[dict], app_root: Path, model_root: Path) -> dict:
    if not isinstance(items, list) or len(items) > 6 or any(not isinstance(row, dict) for row in items):
        raise ValueError("enrichment accepts at most six candidate records")
    app_root, model_root = app_root.resolve(), model_root.resolve()
    for path in (app_root / "skills/personal-crew/scripts",
                 app_root / "skills/briefing/scripts",
                 model_root / "lib/agent-core",
                 model_root / "skills/briefing/scripts"):
        if path.is_dir() and str(path) not in sys.path:
            sys.path.insert(0, str(path))

    results = [{"topic": None, "summary": None} for _ in items]
    laya_count = 0
    laya_status, laya_error = "unavailable", None
    try:
        import laya_categories
        agent = laya_categories.load_local_classifier(model_root)
        laya_status = "complete"
        for index, row in enumerate(items):
            text = f"{str(row.get('title') or '')[:240]}\n{str(row.get('excerpt') or '')[:1600]}"
            try:
                topic = laya_categories.classify_text(agent, text)
            except Exception as exc:
                laya_status, laya_error = "partial", type(exc).__name__
                continue
            if isinstance(topic, str) and topic in set(laya_categories.LABELS.values()):
                results[index]["topic"] = topic
                laya_count += 1
        if laya_count != len(items) and laya_status == "complete":
            laya_status = "partial"
    except Exception as exc:
        laya_status, laya_error = "unavailable", type(exc).__name__

    summary_count = 0
    summary_status = "summary_launcher_missing"
    summary_model = None
    summary_script = app_root / "skills" / "personal-crew" / "scripts" / "networking_summarize.py"
    launcher = model_root / "scripts" / "personal_python.sh"
    if summary_script.is_file() and not summary_script.is_symlink() and launcher.is_file() and os.access(launcher, os.X_OK):
        try:
            completed = subprocess.run([str(launcher), str(summary_script), "--app-root", str(app_root),
                "--model-root", str(model_root)], input=json.dumps(items, ensure_ascii=False),
                # Up to six serial summaries can each make two 90-second
                # requests. Leave room for both attempts and startup.
                capture_output=True, text=True, timeout=1200, check=False,
                env=_proxy_free_environment())
            lines = [line for line in completed.stdout.splitlines() if line.strip()]
            if not lines:
                summary_status = "summary_invalid_json"
                summary_result = {}
            else:
                try:
                    summary_result = json.loads(lines[-1])
                except (TypeError, ValueError):
                    summary_result = {}
                    summary_status = "summary_invalid_json"
            if not isinstance(summary_result, dict):
                summary_result = {}
                summary_status = "summary_invalid_json"
            summary_model = summary_result.get("model") if isinstance(summary_result.get("model"), str) else None
            if completed.returncode != 0:
                reason = summary_result.get("reason") or summary_result.get("error")
                suffix = "_" + re.sub(r"[^a-zA-Z0-9_-]", "_", str(reason))[:50] if reason else ""
                summary_status = f"summary_exit_{completed.returncode}{suffix}"
                enriched = []
            else:
                reason = summary_result.get("reason")
                if reason:
                    summary_status = "summary_" + re.sub(r"[^a-zA-Z0-9_-]", "_", str(reason))[:80]
                else:
                    summary_status = "summary_" + str(summary_result.get("status") or "unknown")
                enriched = summary_result.get("items", [])
            if isinstance(enriched, list) and len(enriched) == len(items):
                for index, row in enumerate(enriched):
                    summary = row.get("summary") if isinstance(row, dict) else None
                    clean_summary = summary.strip() if isinstance(summary, str) else ""
                    if 20 <= len(clean_summary) <= 700:
                        results[index]["summary"] = clean_summary
                        summary_count += 1
        except subprocess.TimeoutExpired:
            summary_status = "summary_timeout"
        except OSError:
            summary_status = "summary_launcher_error"
        except subprocess.SubprocessError:
            summary_status = "summary_process_error"

    status = "complete" if laya_count == len(items) and summary_count == len(items) else (
        "partial" if laya_count or summary_count else "fallback")
    return {"status": status, "laya_classified": laya_count,
            "local_summaries": summary_count, "laya_status": laya_status, "laya_error": laya_error,
            "summary_status": summary_status, "model": summary_model, "items": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", required=True, type=Path)
    parser.add_argument("--model-root", required=True, type=Path)
    args = parser.parse_args(argv)
    raw = sys.stdin.buffer.read(50_001)
    if len(raw) > 50_000:
        print(json.dumps({"status": "fallback", "error": "input_too_large", "items": []}))
        return 2
    try:
        items = json.loads(raw.decode("utf-8"))
        with contextlib.redirect_stdout(sys.stderr):
            result = enrich(items, args.app_root, args.model_root)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "fallback", "error": type(exc).__name__, "items": []}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
