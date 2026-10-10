"""Bounded, provenance-preserving PDF text/table extraction.

The entry point starts a separate resource-bounded worker. No dependency installation,
OCR, model call, network connection or filesystem write is implicit. Image/OCR
requests return unavailable instead of fabricated extraction frameworks.
"""
from __future__ import annotations
from typing import Any, Callable, Iterator
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.bounded_process import Limits, apply_limits, run_worker

MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_PAGES = 50
MAX_CHARS = 200_000
MAX_OUTPUT = 4 * 1024 * 1024


def _path(path: Path, root: Path) -> Path:
    try:
        root = root.resolve(strict=True)
        resolved = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("input_missing_or_unresolvable") from exc
    if root not in resolved.parents or not resolved.is_file():
        raise ValueError("input_outside_root")
    if path.is_symlink() or resolved.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("input_symlink_or_size")
    return resolved


def extract(path: Path, approved_root: Path, *, mode: str = "text", first_page: int = 1, page_count: int = 20) -> dict[str, Any]:
    path = _path(path, approved_root)
    if mode not in {"text", "tables", "image", "ocr"}:
        raise ValueError("extraction_mode")
    if type(first_page) is not int or first_page < 1 or type(page_count) is not int or not 1 <= page_count <= MAX_PAGES:
        raise ValueError("page_bounds")
    if mode in {"image", "ocr"}:
        return {"schema": "agents.extraction.v1", "mode": mode, "status": "unavailable", "pages": [],
                "coverage_complete": False, "reason": "No accepted image/OCR provider supplied; never substitute captions for image understanding."}
    request = {"path": str(path), "root": str(approved_root.resolve()), "mode": mode,
               "first_page": first_page, "page_count": page_count}
    result = run_worker(Path(__file__), request, Limits(wall_seconds=25, cpu_seconds=15,
                        request_bytes=8192, output_bytes=MAX_OUTPUT))
    result.setdefault("coverage_complete", False)
    return result


def _extract(request: dict[str, Any]) -> dict[str, Any]:
    path = _path(Path(request["path"]), Path(request["root"]))
    # Read one immutable buffer; hash the same bytes the parser sees.
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES or not raw.startswith(b"%PDF-"):
        raise ValueError("not_a_bounded_pdf")
    mode = request["mode"]
    document: Any
    if mode == "text":
        from pypdf import PdfReader
        document = PdfReader(io.BytesIO(raw), strict=True)
        if document.is_encrypted:
            return {"status": "unavailable", "reason": "encrypted_pdf", "coverage_complete": False}
    elif mode == "tables":
        import pdfplumber
        document = pdfplumber.open(io.BytesIO(raw))
    else:
        raise ValueError("worker_mode")
    total = len(document.pages)
    start = request["first_page"] - 1
    end = min(total, start + request["page_count"])
    if start >= total:
        raise ValueError("page_out_of_range")
    pages: list[dict[str, Any]] = []
    used, complete = 0, True
    try:
        for index in range(start, end):
            page = document.pages[index]
            try:
                value = page.extract_text() or "" if mode == "text" else page.extract_tables()
                size = len(json.dumps(value, ensure_ascii=False))
                if used + size > MAX_CHARS:
                    pages.append({"page": index + 1, "status": "not_extracted", "reason": "character_budget"})
                    complete = False
                    break
                used += size
                status = "extracted" if value else "needs_visual_review"
                complete = complete and bool(value)
                pages.append({"page": index + 1, "status": status, mode: value,
                              "content_sha256": hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()})
            except Exception as exc:
                complete = False
                pages.append({"page": index + 1, "status": "failed", "reason": type(exc).__name__})
    finally:
        close = getattr(document, "close", None)
        if callable(close):
            close()
    full = start == 0 and end == total and len(pages) == total and complete
    return {"schema": "agents.extraction.v1", "mode": mode, "source_sha256": hashlib.sha256(raw).hexdigest(),
            "source_bytes": len(raw), "total_pages": total, "pages": pages,
            "requested_pages": [start + 1, end], "status": "extracted" if complete else "partial",
            "coverage_complete": full, "semantic_verification": False,
            "limitations": ["Text/table parser output does not establish image, equation or semantic completeness."]}


def worker() -> None:
    try:
        apply_limits(Limits(wall_seconds=25, cpu_seconds=15, request_bytes=8192,
                            output_bytes=MAX_OUTPUT))
        data = sys.stdin.buffer.read(8193)
        if len(data) > 8192:
            raise ValueError("request_size")
        result = _extract(json.loads(data))
    except ImportError:
        result = {"status": "unavailable", "reason": "dependency_unavailable", "coverage_complete": False}
    except Exception as exc:
        result = {"status": "failed", "reason": type(exc).__name__, "coverage_complete": False}
    encoded = json.dumps(result, ensure_ascii=False).encode()
    if len(encoded) > MAX_OUTPUT:
        encoded = b'{"status":"stopped","reason":"result_size","coverage_complete":false}'
    sys.stdout.buffer.write(encoded)


if __name__ == "__main__" and sys.argv[1:] == ["--worker"]:
    worker()
