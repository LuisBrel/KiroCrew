"""Local PDF/image extraction and deterministic Spanish utility draft parsing."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import core

MAX_PAGES = 60
MAX_BYTES = core.MAX_INPUT_BYTES
MAX_OCR_BYTES = 32 * 1024 * 1024
NATIVE_TEXT_THRESHOLD = 40
SPANISH_MONTHS = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}


class ExtractionError(core.FinanceError):
    """A private document could not be extracted into a reviewable draft."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _kinds(path: Path) -> tuple[str, str | None]:
    suffix = path.suffix.casefold()
    if suffix == ".pdf":
        return "pdf", "%PDF-"
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        return "image", None
    raise ExtractionError("document type is unsupported")


def _validate_source(path: Path) -> tuple[str, str | None]:
    if path.is_symlink():
        raise ExtractionError("input symlinks are refused")
    if not path.is_file():
        raise ExtractionError("input document is missing")
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ExtractionError("input document is empty or exceeds 20 MB")
    kind, magic = _kinds(path)
    head = path.read_bytes()[:32]
    if kind == "pdf" and not head.startswith(b"%PDF-"):
        raise ExtractionError("input is not a valid PDF")
    if kind == "image":
        recognised = (
            head.startswith(b"\x89PNG\r\n\x1a\n")
            or head.startswith(b"\xff\xd8\xff")
            or head.startswith((b"II*\x00", b"MM\x00*"))
        )
        if not recognised:
            raise ExtractionError("input is not a supported image")
    return kind, magic


def _native_pdf_pages(path: Path, page_limit: int) -> dict[str, Any]:
    try:
        from pypdf import PdfReader
    except ImportError:
        # The installed KiroCrew runtime does not ship pypdf. PDFKit/Vision is
        # the local fallback and returns native PDF text before invoking OCR.
        raise _NativeUnavailable() from None
    try:
        reader = PdfReader(str(path), strict=False)
    except Exception:
        raise ExtractionError("local PDF parser refused the document") from None
    if getattr(reader, "is_encrypted", False):
        raise ExtractionError("encrypted PDFs cannot be read locally")
    total = len(reader.pages)
    pages = []
    for index, page in enumerate(reader.pages[:page_limit]):
        try:
            text = str(page.extract_text() or "").strip()
        except Exception:
            text = ""
        pages.append(
            {
                "page": index + 1,
                "method": (
                    "native_text"
                    if len(re.sub(r"\s+", "", text)) >= NATIVE_TEXT_THRESHOLD
                    else "native_insufficient"
                ),
                "text": text,
                "confidence": 1.0 if text else 0.0,
                "rotation": int(getattr(page, "rotation", 0) or 0),
            }
        )
    return {"ok": bool(pages), "pages": pages, "totalPages": total}


class _NativeUnavailable(Exception):
    """The optional pypdf parser is absent; try the fixed local helper."""


def _vision_extract(path: Path, kind: str, page_limit: int) -> dict[str, Any]:
    swift = shutil.which("swift")
    helper = Path(__file__).resolve().parents[1] / "native" / "document_ocr.swift"
    if not swift or not helper.is_file():
        raise ExtractionError("local macOS Vision OCR is unavailable")
    try:
        completed = subprocess.run(
            [swift, str(helper), str(path), kind, str(page_limit)],
            capture_output=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise ExtractionError("local OCR process failed") from None
    if completed.returncode != 0:
        raise ExtractionError("local OCR could not read this document")
    raw = completed.stdout
    if not raw or len(raw) > MAX_OCR_BYTES:
        raise ExtractionError("local OCR output is empty or exceeds the limit")
    try:
        value = json.loads(raw)
    except (UnicodeError, ValueError):
        raise ExtractionError("local OCR returned invalid data") from None
    if not isinstance(value, dict) or not isinstance(value.get("pages"), list):
        raise ExtractionError("local OCR returned an invalid structure")
    return value


def extract_pages(path: Path, *, page_limit: int = MAX_PAGES) -> dict[str, Any]:
    if type(page_limit) is not int or not 1 <= page_limit <= MAX_PAGES:
        raise ExtractionError("page limit must be between 1 and 60")
    kind, _magic = _validate_source(path)
    direct = None
    if kind == "pdf":
        try:
            direct = _native_pdf_pages(path, page_limit)
        except _NativeUnavailable:
            direct = None
    needs_ocr = direct is None or any(
        page.get("method") != "native_text" for page in direct["pages"]
    )
    if needs_ocr:
        try:
            return _vision_extract(path, kind, page_limit)
        except ExtractionError:
            if direct is None:
                raise
            if all(page.get("method") == "native_text" for page in direct["pages"]):
                return direct
            # Preserve native pages and fail only the unavailable OCR pages.
            for page in direct["pages"]:
                if page["method"] != "native_text":
                    page["method"] = "failed"
                    page["text"] = ""
                    page["confidence"] = 0.0
            direct["coverageReason"] = "vision_unavailable"
            return direct
    assert direct is not None
    return direct


def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("\u00a0", " ")
    text = text.replace("€", " € ").replace("·", ".")
    return "\n".join(" ".join(line.split()) for line in text.splitlines())


def _number(text: str) -> float | None:
    match = re.search(r"-?\d[\d.\s]*(?:,\d+)?", text)
    if not match:
        return None
    try:
        return core._number(match.group(0), "extracted number")
    except core.FinanceError:
        return None


def _iso_date(day: int, month: int, year: int) -> str | None:
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _month_number(value: str) -> int | None:
    key = unicodedata.normalize("NFKD", value.casefold())
    key = "".join(character for character in key if not unicodedata.combining(character))
    return SPANISH_MONTHS.get(key)


def _period(text: str, issue_date: str) -> tuple[str | None, str | None]:
    match = re.search(
        r"\bDel\s+(\d{1,2})\s+de\s+([a-záéíóúüñ]+)\s+al\s+"
        r"(\d{1,2})\s+de\s+([a-záéíóúüñ]+)\s+de\s+(\d{4})\b",
        text,
        re.I,
    )
    if match:
        d1, m1, d2, m2, year = match.groups()
        month1, month2 = _month_number(m1), _month_number(m2)
        if month1 and month2:
            start = _iso_date(int(d1), month1, int(year))
            end = _iso_date(int(d2), month2, int(year))
            if start and end:
                return start, end
    match = re.search(
        r"Factura de la luz de\s+([a-záéíóúüñ]+)\s+(\d{4})",
        text,
        re.I,
    )
    if match:
        month = _month_number(match.group(1))
        if month:
            year = int(match.group(2))
            start = date(year, month, 1)
            next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
            return start.isoformat(), (next_month - timedelta(days=1)).isoformat()
    if issue_date:
        parsed = date.fromisoformat(issue_date)
        return parsed.replace(day=1).isoformat(), issue_date
    return None, None


def _date_from_label(text: str, label: str) -> str | None:
    pattern = re.search(
        re.escape(label)
        + r"[\s\S]{0,100}?(?:(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})|"
        r"(\d{1,2})\s+de\s+([a-záéíóúüñ]+)\s+de\s+(\d{2}|\d{4}))",
        text,
        re.I,
    )
    if not pattern:
        return None
    numeric_day, numeric_month, numeric_year, word_day, word_month, word_year = pattern.groups()
    if numeric_day:
        day, month, year = int(numeric_day), int(numeric_month), int(numeric_year)
    else:
        parsed_month = _month_number(word_month or "")
        if not parsed_month:
            return None
        day, month, year = int(word_day), parsed_month, int(word_year)
    if year < 100:
        year += 2000
    return _iso_date(day, month, year)


def _total(text: str) -> float | None:
    patterns = (
        r"Total a pagar\s+Resumen de la factura\s+(-?\d[\d.,]*)",
        r"\bTotal\s+(-?\d[\d.,]*)\s*€",
        r"\bTotal a pagar\s*:?\s*(-?\d[\d.,]*)\s*€",
    )
    values = []
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.I):
            try:
                values.append(core._number(match.group(1), "invoice total"))
            except core.FinanceError:
                continue
    return values[-1] if values else None


def _lines(text: str) -> list[dict[str, Any]]:
    marker = text.casefold().rfind("resumen de la factura")
    if marker >= 0:
        text = text[marker:]
    specifications = (
        ("Power", ("potencia",)),
        ("Energy", ("energía",)),
        ("Pepeenergy fee", ("cuota pepeenergy",)),
        ("Other costs", ("otros costes",)),
        ("Electricity tax", ("impuesto eléctrico",)),
        ("VAT", ("iva",)),
        ("Discount", ("descuento",)),
    )
    rows = []
    found = set()
    for raw_line in text.splitlines():
        line = " ".join(raw_line.split())
        folded = line.casefold()
        for label, prefixes in specifications:
            if label in found or not any(folded.startswith(prefix) for prefix in prefixes):
                continue
            amounts = re.findall(r"-?\d[\d.]*,\d+", line)
            if not amounts:
                continue
            try:
                amount = core._number(
                    amounts[-1] if label == "VAT" else amounts[0],
                    "invoice line",
                )
            except core.FinanceError:
                continue
            if label == "Discount":
                amount = -abs(amount)
            found.add(label)
            rows.append({"label": label, "amount": amount})
            break
    return rows


def _usage_by_period(text: str) -> list[dict[str, Any]]:
    rows = []
    patterns = (
        ("P1 Punta", r"P\s*1\s*\(Punta\)\s*:\s*(\d[\d.,]*)\s*kWh"),
        ("P2 Llano", r"P\s*2\s*\(Llano\)\s*:\s*(\d[\d.,]*)\s*kWh"),
        ("P3 Valle", r"P\s*3\s*\(Valle\)\s*:\s*(\d[\d.,]*)\s*kWh"),
    )
    for label, pattern in patterns:
        match = re.search(pattern, text, re.I)
        if not match:
            continue
        try:
            rows.append(
                {
                    "label": label,
                    "kwh": core._number(
                        match.group(1),
                        "tariff-period consumption",
                        nonnegative=True,
                    ),
                }
            )
        except core.FinanceError:
            continue
    return rows


def _meter_values(text: str) -> dict[str, float]:
    values = {}
    for label, kind in (("anterior", "previous"), ("actual", "current")):
        match = re.search(
            rf"Lectura\s+{label}\s*:?\s*(\d[\d.,]*)\s*kWh",
            text,
            re.I,
        )
        if match:
            try:
                values[kind] = core._number(
                    match.group(1),
                    "meter reading",
                    nonnegative=True,
                )
            except core.FinanceError:
                continue
    return values


def _first_number_after(text: str, pattern: str) -> float | None:
    match = re.search(pattern + r"[^\d]{0,30}(\d[\d.,]*)", text, re.I)
    if not match:
        return None
    try:
        return core._number(match.group(1), "extracted metric")
    except core.FinanceError:
        return None


def parse_document(
    pages: list[dict[str, Any]],
    *,
    source_sha256: str,
    provider_id: str = "",
) -> dict[str, Any]:
    combined = _normalise("\n\n".join(str(row.get("text") or "") for row in pages))
    issue_date = _date_from_label(combined, "Fecha emisión")
    due_date = _date_from_label(combined, "Fecha de cargo")
    if due_date is None:
        due_match = re.search(
            r"Fecha de cargo[\s\S]{0,100}?(\d{1,2})\s+de\s+([a-záéíóúüñ]+)"
            r"(?:\s+de\s+(\d{4}))?",
            combined,
            re.I,
        )
        if due_match:
            day = int(due_match.group(1))
            month = _month_number(due_match.group(2))
            year = (
                int(due_match.group(3))
                if due_match.group(3)
                else date.fromisoformat(issue_date).year
                if issue_date
                else None
            )
            if month and year:
                due_date = _iso_date(day, month, year)
    period_start, period_end = _period(combined, issue_date or "")
    total = _total(combined)
    lines = _lines(_normalise(str(pages[0].get("text") or "")))
    usage_periods = _usage_by_period(combined)
    meter_values = _meter_values(combined)
    p1 = _first_number_after(
        combined,
        r"Potencia contratada en P\s*1\s*\(Punta\)",
    )
    p2 = _first_number_after(
        combined,
        r"Potencia contratada en P\s*2\s*\(Valle\)",
    )
    tariff_match = re.search(r"\bTarifa:\s*([^\n]{1,120})", combined, re.I)
    access_tariff_match = re.search(
        r"\bTarifa de acceso:\s*([^\n]{1,120})",
        combined,
        re.I,
    )
    meter_match = re.search(
        r"\b(?:Número de contador|N[.º°]\s*de contador|Contador)\s*:?\s*([A-Z0-9-]{4,30})",
        combined,
        re.I,
    )
    estimated = bool(re.search(r"\b(?:estimad[ao]|lectura estimada)\b", combined, re.I))
    method_counts = Counter(str(row.get("method") or "failed") for row in pages)
    confidences = [
        float(row.get("confidence") or 0)
        for row in pages
        if isinstance(row.get("confidence"), (int, float))
    ]
    confidence = round(sum(confidences) / len(confidences), 4) if confidences else 0.0
    anomalies = []
    if total is None:
        anomalies.append({"kind": "invoice_total_missing"})
    if not period_start or not period_end:
        anomalies.append({"kind": "billing_period_missing"})
    if due_date is None:
        anomalies.append({"kind": "due_date_missing"})
    if lines and total is not None:
        line_total = round(sum(float(row["amount"]) for row in lines), 2)
        if abs(line_total - float(total)) > 0.05:
            anomalies.append(
                {
                    "kind": "line_total_mismatch",
                    "line_total": line_total,
                    "bill_total": total,
                }
            )
    if estimated:
        anomalies.append({"kind": "estimated_reading"})
    failed_pages = [row["page"] for row in pages if row.get("method") == "failed"]
    if failed_pages:
        anomalies.append(
            {"kind": "pages_unreadable", "pages": failed_pages[:20]}
        )
    if confidence and confidence < 0.65:
        anomalies.append({"kind": "low_extraction_confidence"})

    bill_id = "ocr-bill-" + hashlib.sha256(
        f"{source_sha256}|{period_start}|{period_end}".encode("utf-8")
    ).hexdigest()[:20]
    provider = (
        provider_id.casefold()
        if core.ID_RE.fullmatch(provider_id or "")
        else "unknown"
    )
    bundle: dict[str, Any] = {
        "schema": core.SCHEMA,
        "currency": "EUR",
        "providers": [
            {
                "id": provider,
                "name": (
                    "Pepe Energy"
                    if provider == "pepe"
                    else "Provider (not identified)"
                ),
                "kind": "electricity",
            }
        ],
        "bills": [],
        "service_terms": [],
        "usage": [],
        "meter_readings": [],
        "provider_messages": [],
    }
    if total is not None and period_start and period_end:
        bundle["bills"].append(
            {
                "id": bill_id,
                "provider_id": provider,
                "period_start": period_start,
                "period_end": period_end,
                "issue_date": issue_date or "",
                "due_date": due_date or "",
                "amount": total,
                "currency": "EUR",
                "usage_kwh": round(sum(row["kwh"] for row in usage_periods), 3)
                if usage_periods
                else None,
                "status": "issued",
                "estimated": estimated,
                "line_items": lines,
                "adjustments": [],
                "source": "local PDF/image extraction",
            }
        )
    if period_start and (
        tariff_match
        or access_tariff_match
        or p1 is not None
        or p2 is not None
        or meter_match
    ):
        commercial_product = (
            tariff_match.group(1).strip()[:160] if tariff_match else ""
        )
        access_tariff = (
            access_tariff_match.group(1).strip()[:160]
            if access_tariff_match
            else ""
        )
        bundle["service_terms"].append(
            {
                "id": "ocr-term-" + source_sha256[:20],
                "provider_id": provider,
                "effective_from": period_start,
                "tariff": commercial_product or access_tariff,
                "access_tariff": access_tariff,
                "commercial_product": commercial_product,
                "contracted_power_kw": None,
                "contracted_power_p1_kw": p1,
                "contracted_power_p2_kw": p2,
                "meter_serial": meter_match.group(1) if meter_match else "",
                "billing_frequency": "monthly",
                "source": "local PDF/image extraction",
            }
        )
    if period_start and period_end and usage_periods:
        for index, row in enumerate(usage_periods):
            bundle["usage"].append(
                {
                    "id": "ocr-usage-" + hashlib.sha256(
                        f"{bill_id}|{index}".encode("utf-8")
                    ).hexdigest()[:16],
                    "provider_id": provider,
                    "start": period_start,
                    "end": period_end,
                    "kwh": row["kwh"],
                    "cost": None,
                    "currency": "EUR",
                    "resolution": "month",
                    "price_period": str(row["label"]).split()[0].casefold(),
                    "source": "local PDF/image extraction",
                }
            )
    if period_start and period_end and meter_values:
        for kind, boundary in (
            ("previous", period_start),
            ("current", period_end),
        ):
            value = meter_values.get(kind)
            if value is None:
                continue
            bundle["meter_readings"].append(
                {
                    "id": "ocr-meter-"
                    + hashlib.sha256(
                        f"{source_sha256}|{kind}|{boundary}".encode("utf-8")
                    ).hexdigest()[:18],
                    "provider_id": provider,
                    "cups": "",
                    "meter_serial": meter_match.group(1) if meter_match else "",
                    "at": boundary + "T00:00:00+00:00"
                    if "T" not in boundary
                    else boundary,
                    "reading_kwh": value,
                    "kind": "estimated" if estimated else "actual",
                    "source": (
                        "local PDF/image extraction; read date inferred from "
                        "billing-period boundary because the document did not print it"
                    ),
                }
            )
    response_match = re.search(
        r"(?:Respuesta|Resoluci[oó]n)(?:\s+(?:de|del)\s+[^:\n]+)?:\s*([^\n]{1,500})",
        combined,
        re.I,
    )
    claim_match = re.search(
        r"(?:N[uú]mero|N[.º°])\s+de\s+reclamaci[oó]n\s*:?\s*([A-Z0-9-]{4,80})",
        combined,
        re.I,
    )
    if response_match or claim_match:
        message_date = issue_date or period_end or date.today().isoformat()
        reference = (
            "claim-"
            + hashlib.sha256(claim_match.group(1).encode("utf-8")).hexdigest()[:12]
            if claim_match
            else ""
        )
        bundle["provider_messages"].append(
            {
                "id": "ocr-message-" + source_sha256[:18],
                "provider_id": provider,
                "date": message_date,
                "kind": "response",
                "reference": reference,
                "summary": "Provider response fields extracted from a local document.",
                "response": response_match.group(1).strip()
                if response_match
                else "A provider claim reference was extracted.",
                "source": "local PDF/image extraction",
            }
        )
    field_confidence = {
        "total": 0.95 if total is not None else 0.0,
        "period": 0.9 if period_start and period_end else 0.0,
        "due_date": 0.9 if due_date else 0.0,
        "line_items": 0.82 if lines else 0.0,
        "tariff": 0.8 if tariff_match else 0.0,
        "access_tariff": 0.85 if access_tariff_match else 0.0,
        "power": 0.82 if p1 is not None or p2 is not None else 0.0,
        "meter": 0.72 if meter_match else 0.0,
    }
    return {
        "candidate_bundle": bundle,
        "confidence": confidence,
        "field_confidence": field_confidence,
        "method_counts": dict(sorted(method_counts.items())),
        "anomalies": anomalies,
        "unresolved": [
            {
                "id": "meter-readings",
                "label": "Previous/current meter readings were not extracted.",
            }
        ]
        if set(meter_values) != {"previous", "current"}
        else [],
    }


def scan_document(
    root: str | Path | None,
    source: str | Path,
    *,
    confirm_sensitive: bool = False,
    provider_id: str = "",
    page_limit: int = MAX_PAGES,
) -> dict[str, Any]:
    """Extract locally and write a private draft without changing the ledger."""
    if not confirm_sensitive:
        raise ExtractionError(
            "bills and images may contain private identifiers; rerun with --confirm-sensitive after reviewing the exact file"
        )
    path = Path(source).expanduser()
    kind, _magic = _validate_source(path)
    digest = _sha(path)
    data = core.data_root(root)
    sources = data / "sources"
    target_dir = data / "ocr" / digest
    core._private_dir(sources)
    core._private_dir(data / "ocr")
    core._private_dir(target_dir)
    suffix = path.suffix.casefold()
    stored = sources / f"{digest}{suffix}"
    if not stored.exists():
        shutil.copyfile(path, stored)
        stored.chmod(0o600)
    result = extract_pages(path, page_limit=page_limit)
    pages = [row for row in result.get("pages") or [] if isinstance(row, dict)]
    if not pages:
        raise ExtractionError("local extraction produced no pages")
    page_dir = target_dir / "pages"
    core._private_dir(page_dir)
    provenance_pages = []
    for row in pages:
        page_number = int(row.get("page") or len(provenance_pages) + 1)
        text = str(row.get("text") or "")
        text_path = page_dir / f"page-{page_number:03d}.txt"
        core._atomic_text(text_path, text.rstrip() + "\n")
        provenance_pages.append(
            {
                "page": page_number,
                "method": str(row.get("method") or "failed"),
                "confidence": float(row.get("confidence") or 0),
                "rotation": int(row.get("rotation") or 0),
                "read_at": _now(),
                "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "text_file": f"pages/{text_path.name}",
            }
        )
    parsed = parse_document(
        pages,
        source_sha256=digest,
        provider_id=provider_id,
    )
    draft_id = "ocr-" + digest[:20]
    draft = {
        "schema": 1,
        "draft_id": draft_id,
        "created_at": _now(),
        "source": {
            "sha256": digest,
            "media_type": kind,
            "bytes": path.stat().st_size,
            "stored_as": f"sources/{stored.name}",
            "original_name": path.name[:240],
            "sensitive_contents_confirmed": True,
        },
        "extraction": {
            "total_pages": int(result.get("totalPages") or len(pages)),
            "read_pages": len(pages),
            "methods": parsed["method_counts"],
            "confidence": parsed["confidence"],
            "coverage_complete": (
                int(result.get("totalPages") or len(pages)) == len(pages)
                and not any(row["method"] == "failed" for row in provenance_pages)
            ),
            "pages": provenance_pages,
        },
        "field_confidence": parsed["field_confidence"],
        "anomalies": parsed["anomalies"],
        "unresolved": parsed["unresolved"],
        "candidate_bundle": parsed["candidate_bundle"],
        "review": {
            "status": "pending",
            "ledger_changed": False,
            "note": "Review this private draft before explicit promotion.",
        },
    }
    draft_path = target_dir / "draft.json"
    core._atomic_json(draft_path, draft)
    method_counts = parsed["method_counts"]
    return {
        "ok": True,
        "draft_id": draft_id,
        "draft": f"$DATA/finance/ocr/{digest}/draft.json",
        "draft_sha256": hashlib.sha256(draft_path.read_bytes()).hexdigest(),
        "pages_read": len(pages),
        "total_pages": int(result.get("totalPages") or len(pages)),
        "methods": method_counts,
        "confidence": parsed["confidence"],
        "anomalies": [row["kind"] for row in parsed["anomalies"]],
        "ledger_changed": False,
    }


def promote_draft(
    root: str | Path | None,
    draft_id: str,
    *,
    confirm_import: bool = False,
) -> dict[str, Any]:
    if not confirm_import:
        raise ExtractionError(
            "review the private OCR draft, then pass --confirm-import"
        )
    clean = core._id(draft_id, "draft_id")
    matches = list((core.data_root(root) / "ocr").glob("*/draft.json"))
    selected = []
    for path in matches:
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(row, dict) and row.get("draft_id") == clean:
            selected.append((path, row))
    if len(selected) != 1:
        raise ExtractionError("OCR draft not found or ambiguous")
    path, draft = selected[0]
    bundle = draft.get("candidate_bundle")
    if not isinstance(bundle, dict):
        raise ExtractionError("OCR draft has no candidate bundle")
    with core.ledger_lock(root):
        ledger = (
            core.load_ledger(root)
            if core.ledger_path(root).exists()
            else core._empty_ledger()
        )
        normalised = core._validate_fragment(
            bundle,
            ledger["currency"],
            core.data_root(root),
        )
        counts = {}
        for kind in core.ROW_FIELDS:
            merged, added, replaced = core._merge_rows(
                list(ledger.get(kind) or []), normalised[kind]
            )
            ledger[kind] = merged
            counts[kind] = {
                "read": len(normalised[kind]),
                "added": added,
                "replaced": replaced,
            }
        core._validate_references(ledger)
        ledger["updated_at"] = core.iso(core.utc_now())
        ledger.setdefault("imports", []).append(
            {
                "sha256": str((draft.get("source") or {}).get("sha256") or ""),
                "file": "OCR draft",
                "imported_at": ledger["updated_at"],
                "counts": counts,
                "source_kept": True,
                "ocr_draft_id": clean,
            }
        )
        ledger["imports"] = ledger["imports"][-500:]
        core._atomic_json(core.ledger_path(root), ledger)
    draft["review"] = {
        "status": "promoted",
        "ledger_changed": True,
        "promoted_at": _now(),
    }
    core._atomic_json(path, draft)
    return {
        "ok": True,
        "draft_id": clean,
        "counts": counts,
        "ledger_changed": True,
    }
