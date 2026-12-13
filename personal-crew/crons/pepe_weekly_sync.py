#!/usr/bin/env python3
"""Weekly Laya + Ego Lite + Local Occamy Pepe Energy sync cron for KiroCrew.

Behavior:
1. Checks Facturas via Laya + Ego Lite (`pepe_energy_laya_sync.py`).
2. If new bills exist (count > previous manifest), downloads & OCRs them into finance.py.
3. Always scans the Consumo tab (HORAS PUNTA, VER POTENCIA, COMPARATIVA, QUÉ CONSUME QUÉ)
   and updates the Local Occamy pattern report + Finance & Energy dashboard artifact.
4. Never prints bill amounts, CUPS, IBANs, or PII.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

_CANDIDATE = Path(__file__).resolve().parents[1]
APP_ROOT = _CANDIDATE if (_CANDIDATE / "scripts").is_dir() else Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"
SCRIPTS_DIR = APP_ROOT / "scripts"
DATA_DIR = APP_ROOT / "data" / "finance"
FINANCE_CLI = APP_ROOT / "skills" / "household-finance" / "scripts" / "finance.py"


def _latest_manifest_pdf_count() -> int:
    raw_pepe = DATA_DIR / "raw" / "pepe"
    if not raw_pepe.is_dir():
        return 0
    manifests = sorted(raw_pepe.glob("*/manifest.json"), reverse=True)
    if not manifests:
        return 0
    try:
        doc = json.loads(manifests[0].read_text(encoding="utf-8"))
        return len(doc.get("pdfs") or [])
    except (OSError, ValueError):
        return 0


def main(ctx: dict | None = None) -> dict:
    _p = os.environ.get("PATH", "")
    _ego = str(Path.home() / ".local/bin")
    if _ego not in _p.split(":"):
        os.environ["PATH"] = _ego + (":" + _p if _p else "")
    prev_pdfs = _latest_manifest_pdf_count()

    # 1. Run Laya + Ego Lite sync (value-free receipt)
    sync_proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "pepe_energy_laya_sync.py")],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    if sync_proc.returncode != 0:
        return {
            "ok": False,
            "stage": "laya_sync",
            "error": (sync_proc.stderr or sync_proc.stdout)[-300:],
        }
    try:
        sync_res = json.loads(sync_proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": False, "stage": "laya_sync_parse"}

    if sync_res.get("needs_handoff"):
        return {
            "ok": False,
            "needs_handoff": True,
            "message": "Pepe Energy requires sign-in/2FA in Ego Lite.",
        }

    new_pdfs = int(sync_res.get("pdf_count") or 0)
    raw_dir = Path(sync_res["raw_dir"])

    # 2. If new bills appeared, run OCR + preview-pepe --with-ocr + promote-import
    promoted = False
    if new_pdfs > prev_pdfs:
        for pdf in sorted((raw_dir / "pdfs").glob("*.pdf")):
            subprocess.run(
                [sys.executable, str(FINANCE_CLI), "--data-dir", str(DATA_DIR), "ocr",
                 "--file", str(pdf), "--provider-id", "pepe", "--confirm-sensitive"],
                capture_output=True, text=True, check=False,
            )
        prev_proc = subprocess.run(
            [sys.executable, str(FINANCE_CLI), "--data-dir", str(DATA_DIR), "preview-pepe",
             "--file", str(raw_dir / "api-baseline.json"), "--with-ocr"],
            capture_output=True, text=True, check=False,
        )
        if prev_proc.returncode == 0:
            try:
                pid = json.loads(prev_proc.stdout)["preview_id"]
                prom = subprocess.run(
                    [sys.executable, str(FINANCE_CLI), "--data-dir", str(DATA_DIR),
                     "promote-import", pid, "--confirm-promote"],
                    capture_output=True, text=True, check=False,
                )
                promoted = prom.returncode == 0
            except (ValueError, KeyError):
                pass

    # 3. Always refresh deterministic analysis, HTML dashboard & Local Occamy pattern review
    for cmd in ("analyze", "artifact"):
        subprocess.run(
            [sys.executable, str(FINANCE_CLI), "--data-dir", str(DATA_DIR), cmd],
            capture_output=True, text=True, check=False,
        )

    occ_proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "pepe_local_pattern_review.py")],
        capture_output=True, text=True, timeout=300, check=False,
    )
    occ_res = {}
    if occ_proc.returncode == 0 and occ_proc.stdout.strip():
        try:
            occ_res = json.loads(occ_proc.stdout.strip().splitlines()[-1])
        except ValueError:
            pass

    # 4. Clean max-2-page electricity report (Gemini layout, real data)
    rep2_html = None
    try:
        rep2_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "pepe_electricity_report.py")],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if rep2_proc.returncode == 0 and rep2_proc.stdout.strip():
            rep2 = json.loads(rep2_proc.stdout.strip().splitlines()[-1])
            rep2_html = rep2.get("report_html")
    except (ValueError, OSError):
        rep2_html = None

    return {
        "ok": True,
        "prev_pdfs": prev_pdfs,
        "new_pdfs": new_pdfs,
        "bills_promoted": promoted,
        "pattern_report": occ_res.get("report_html"),
        "pattern_sha256": occ_res.get("report_sha256"),
        "electricity_report_2page": rep2_html,
    }


if __name__ == "__main__":
    print(json.dumps(main()))
