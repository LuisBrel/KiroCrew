"""Local-only Household Finance & Pepe Energy panel adapter for Personal Crew."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from .core import PanelError


class FinancePanel:
    def __init__(self, root: Path):
        self.root = root
        self.data_dir = root / "data" / "finance"
        self.artifacts_dir = self.data_dir / "artifacts"
        self.raw_pepe_dir = self.data_dir / "raw" / "pepe"
        self.cli_path = root / "skills" / "household-finance" / "scripts" / "finance.py"

    def _artifact_files(self) -> list[dict]:
        if not self.artifacts_dir.is_dir():
            return []
        items = []
        candidates = [
            p for p in self.artifacts_dir.rglob("*")
            if p.is_file() and p.suffix in {".html", ".json"}
        ]
        for p in sorted(candidates, key=lambda x: x.stat().st_mtime, reverse=True):
            raw = p.read_bytes()
            rel = p.relative_to(self.artifacts_dir).as_posix()
            items.append({
                "id": rel,
                "kind": p.suffix.lstrip("."),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest()[:16],
                "mtime": int(p.stat().st_mtime),
            })
        return items

    def _scan_receipts(self) -> list[dict]:
        if not self.raw_pepe_dir.is_dir():
            return []
        receipts = []
        for manifest_path in sorted(self.raw_pepe_dir.glob("*/manifest.json"), reverse=True)[:10]:
            try:
                doc = json.loads(manifest_path.read_text(encoding="utf-8"))
                rec = doc.get("receipt") or {}
                receipts.append({
                    "scanned_at": doc.get("scanned_at") or manifest_path.parent.name,
                    "laya_site_pack": (doc.get("laya_route") or {}).get("site_pack", "pepe-energy"),
                    "ok": bool(rec.get("ok")),
                    "pdf_count": len(doc.get("pdfs") or []),
                    "months_visible": rec.get("months_visible", 0),
                    "api_routes": len(rec.get("api_baseline_routes") or []),
                    "consumo_blocks": rec.get("consumo_blocks") or {},
                })
            except (OSError, ValueError):
                continue
        return receipts

    def overview(self) -> dict:
        artifacts = self._artifact_files()
        scans = self._scan_receipts()
        has_html = any(a["kind"] == "html" for a in artifacts)
        return {
            "ok": True,
            "local_only": True,
            "has_dashboard": has_html,
            "artifacts": artifacts,
            "scans": scans,
        }

    def read_artifact(self, artifact_id: str | None = None) -> dict:
        target_name = (artifact_id or "dashboard/personal-finance-overview.html").strip()
        if "\\" in target_name or target_name.startswith(".") or ".." in target_name.split("/"):
            raise PanelError("bad_field", "Artifact id must be a safe relative path.", 400)
        target = (self.artifacts_dir / target_name).resolve()
        if not str(target).startswith(str(self.artifacts_dir.resolve())) or not target.is_file():
            # Fallback: check direct filename under dashboard/
            alt = (self.artifacts_dir / "dashboard" / Path(target_name).name).resolve()
            if str(alt).startswith(str(self.artifacts_dir.resolve())) and alt.is_file():
                target = alt
            else:
                raise PanelError("not_found", "Versioned finance artifact not found.", 404)
        content = target.read_text(encoding="utf-8")
        return {
            "id": target.name,
            "kind": target.suffix.lstrip("."),
            "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest()[:16],
            "content": content,
        }

    def refresh_artifact(self) -> dict:
        if not self.cli_path.is_file():
            raise PanelError("unavailable", "household-finance CLI not found.", 404)
        results = {}
        for cmd in ("analyze", "artifact"):
            proc = subprocess.run(
                [sys.executable, str(self.cli_path), "--data-dir", str(self.data_dir), cmd],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            if proc.returncode != 0:
                raise PanelError("refresh_failed", f"finance.py {cmd} failed: {(proc.stderr or proc.stdout)[-200:]}", 500)
            try:
                results[cmd] = json.loads(proc.stdout)
            except ValueError:
                results[cmd] = {"raw": "ok"}
        # Best-effort KiroCrew artifact bridge publish (optional when gateway refuses)
        pub = subprocess.run(
            [sys.executable, str(self.cli_path), "--data-dir", str(self.data_dir), "publish-artifact"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        results["publish-artifact"] = {"ok": pub.returncode == 0}
        return {"ok": True, "results": results, "overview": self.overview()}
