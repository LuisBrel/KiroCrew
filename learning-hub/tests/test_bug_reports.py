"""Bug reporter storage and signed API coverage with an isolated app data root."""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import struct
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import bug_reports
import server
import study_timer
from content.base import solid_png

REPORT = {"description": "The tutor pane stayed blank.", "route": "tutor",
          "course_id": "math-analysis", "tutor_mode": "coach",
          "logs": [{"level": "error", "message": "Render failed"}]}


@pytest.fixture
def reports_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    monkeypatch.setattr(server, "load_hub", lambda: pytest.fail("Unexpected Learning Protocol load"))
    return tmp_path / "bug-reports"


def png_data_url(png):
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def signed_request(monkeypatch, method, path, payload=None, *, signed=True):
    secret = b"test-only"
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", secret.decode())
    target = f"/api/{path}"
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else b""
    stamp = int(time.time())
    message = f"{stamp}:{method}:{target}:{hashlib.sha256(body).hexdigest()}".encode()
    headers = {"Content-Length": str(len(body))}
    if signed:
        headers["X-KiroCrew-Proxy"] = f"{stamp}:{hmac.new(secret, message, hashlib.sha256).hexdigest()}"
    replies = []
    handler = SimpleNamespace(command=method, path=target, headers=headers, rfile=io.BytesIO(body),
                              respond=lambda status, value: replies.append((status, value)),
                              reply=lambda value: replies.append((200, value)))
    server.Handler.handle_request(handler)
    response, = replies
    return response


def test_signed_routes_store_list_and_update_report(reports_dir, monkeypatch):
    assert signed_request(monkeypatch, "GET", "bug-reports") == (200, {"reports": []})
    assert signed_request(monkeypatch, "POST", "bug-reports", REPORT, signed=False)[0] == 401
    assert not reports_dir.exists()

    png = solid_png(1, 1)
    status, report = signed_request(monkeypatch, "POST", "bug-reports", {**REPORT, "screenshot_data_url": png_data_url(png)})
    assert status == 200 and report["status"] == "open"
    assert all(report[key] == value for key, value in REPORT.items())
    rid = report["id"]
    assert json.loads((reports_dir / f"{rid}.json").read_text(encoding="utf-8")) == report
    assert (reports_dir / report["screenshot"]).read_bytes() == png
    assert json.loads((reports_dir / "index.json").read_text(encoding="utf-8")) == {"reports": [rid]}

    url = f"bug-reports/{rid}"
    assert signed_request(monkeypatch, "PATCH", url, {"status": "invalid"})[0] == 400
    assert signed_request(monkeypatch, "PATCH", url, {"status": "resolved", "description": "replace"})[0] == 400
    assert signed_request(monkeypatch, "PATCH", "bug-reports/" + "0" * 32, {"status": "resolved"})[0] == 404
    status, updated = signed_request(monkeypatch, "PATCH", url, {"status": "resolved"})
    assert status == 200 and updated["status"] == "resolved" and updated["id"] == rid
    assert signed_request(monkeypatch, "GET", "bug-reports") == (200, {"reports": [updated]})
    assert (reports_dir / report["screenshot"]).read_bytes() == png


@pytest.mark.parametrize("changes", [
    {"description": " "}, {"route": 1}, {"route": "a\nb"}, {"course_id": "wrong"},
    {"tutor_mode": "unknown"}, {"logs": {}}, {"logs": [float("nan")]}, {"logs": "x" * 32768},
    {"screenshot_data_url": "data:image/jpeg;base64,AAAA"}, {"screenshot_data_url": "data:image/png;base64,!!!!"},
    {"screenshot_data_url": png_data_url(b"\x89PNG\r\n\x1a\n")},
    {"screenshot_data_url": png_data_url(solid_png(1, 1)[:-1])}, {"id": "client-supplied"},
])
def test_invalid_report_leaves_no_files(reports_dir, changes):
    with pytest.raises(ValueError):
        bug_reports.save_bug_report({**REPORT, **changes})
    assert not reports_dir.exists()


def test_maximum_png_fits_in_signed_request(reports_dir, monkeypatch):
    png = solid_png(1, 1)
    # Pad with a valid ancillary text chunk so the decoded size hits the exact limit.
    data = b"tEXtNote\x00".ljust(bug_reports.MAX_SCREENSHOT_BYTES - len(png) - 8, b"x")
    chunk = struct.pack(">I", len(data) - 4) + data + struct.pack(">I", zlib.crc32(data))
    png = png[:-12] + chunk + png[-12:]
    assert len(png) == bug_reports.MAX_SCREENSHOT_BYTES
    status, report = signed_request(monkeypatch, "POST", "bug-reports", {**REPORT, "screenshot_data_url": png_data_url(png)})
    assert status == 200
    assert (reports_dir / report["screenshot"]).read_bytes() == png
    too_large = {**REPORT, "screenshot_data_url": png_data_url(png + b"x")}
    assert signed_request(monkeypatch, "POST", "bug-reports", too_large)[0] == 400
    assert signed_request(monkeypatch, "POST", "bug-reports", {"padding": "x" * server.MAX_LARGE_BODY})[0] == 413
    assert signed_request(monkeypatch, "PATCH", f"bug-reports/{report['id']}", {"padding": "x" * server.MAX_BODY})[0] == 413


def test_index_failure_keeps_existing_reports_and_cleans_unpublished_files(reports_dir, monkeypatch):
    saved = bug_reports.save_bug_report({"description": "First report", "route": "home", "logs": "Error"})
    replace = bug_reports.os.replace

    def fail_index_update(source, destination):
        if destination.name == "index.json":
            raise OSError("Simulated index write failure")
        return replace(source, destination)

    monkeypatch.setattr(bug_reports.os, "replace", fail_index_update)
    with pytest.raises(OSError, match="index write failure"):
        bug_reports.save_bug_report({**REPORT, "screenshot_data_url": png_data_url(solid_png(1, 1))})
    assert bug_reports.list_bug_reports() == [saved]
    assert {p.name for p in reports_dir.iterdir()} == {"index.json", f"{saved['id']}.json"}


def test_overlapping_submissions_preserve_all_index_entries(reports_dir):
    with ThreadPoolExecutor(max_workers=4) as executor:
        reports = list(executor.map(bug_reports.save_bug_report, [REPORT] * 12))
    assert len({report["id"] for report in reports}) == 12
    assert {report["id"] for report in bug_reports.list_bug_reports()} == {report["id"] for report in reports}
