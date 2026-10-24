"""Offline helpers for the Pepe Energy read-only site pack."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import urlsplit

READ_ROUTES = {
    "/api/v1.2/places/<account>/invoices/by_period",
    "/api/v1.2/places/<account>/invoices/summary",
    "/api/v1.2/places/<account>/payment-agreements/terms",
    "/api/v1.2/contracts/electricity/<contract>",
    "/api/v1.2/contracts/electricity/<contract>/consumption/current",
    "/api/v1.2/contracts/electricity/<contract>/consumption/months",
    "/api/v1.2/contracts/electricity/<contract>/consumption/heatmap",
    "/api/v1.2/contracts/electricity/<contract>/consumption/options",
    "/api/v1.2/contracts/electricity/<contract>/consumption/equipment",
}


class PepeSiteError(ValueError):
    """A page, route or download cannot be used safely."""


def classify_state(
    text: str,
    *,
    password_fields: int = 0,
    url: str = "",
) -> str:
    folded = " ".join(str(text or "").casefold().split())
    path = urlsplit(url).path if url else ""
    if password_fields > 0 or "contraseña" in folded or "iniciar sesión" in folded:
        return "login"
    if "captcha" in folded or "verifica que eres" in folded:
        return "captcha"
    if "código de verificación" in folded or "doble factor" in folded:
        return "two-factor"
    if "sin facturas" in folded or "no tienes facturas" in folded:
        return "empty"
    if all(token in folded for token in ("inicio", "consumo", "facturas")):
        return "ready"
    if path.startswith("/v/e_") or path.startswith("/404"):
        return "changed-dom-or-unavailable"
    return "unknown"


def select_api_routes(entries: list[str]) -> list[str]:
    routes = set()
    for value in entries:
        try:
            path = urlsplit(value).path
        except (TypeError, ValueError):
            continue
        path = re.sub(r"^/api/v1\.2/places/e_[^/]+", "/api/v1.2/places/<account>", path)
        path = re.sub(
            r"^/api/v1\.2/contracts/electricity/[^/]+",
            "/api/v1.2/contracts/electricity/<contract>",
            path,
        )
        if path in READ_ROUTES:
            routes.add(path)
    return sorted(routes)


def validate_download(path: str | Path, *, maximum_bytes: int = 20 * 1024 * 1024) -> dict:
    source = Path(path).expanduser()
    if not source.is_file():
        raise PepeSiteError("download is missing")
    size = source.stat().st_size
    if size <= 0 or size > maximum_bytes:
        raise PepeSiteError("download is empty or exceeds the local size limit")
    raw = source.read_bytes()
    if source.suffix.casefold() == ".pdf" and raw.startswith(b"%PDF-"):
        kind = "pdf"
    elif source.suffix.casefold() == ".csv" and b"\x00" not in raw[:4096]:
        kind = "csv"
    else:
        raise PepeSiteError("download type or signature is unsupported")
    return {
        "ok": True,
        "kind": kind,
        "bytes": size,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
