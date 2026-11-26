"""Packet 4 route contracts with isolated stores and no live service calls."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import stat
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import apple_outreach
import guidelines_store
import library
import metrics_store
import non_exam_engine
import practice
import server
import study_done
import study_timer
import tutor_engine
import tutor_routes

PORTFOLIO = "DLBDSOOFPP"
ORAL = "DLBDSNNDL"
MATH = "math-analysis"
SOURCE = "https://mycampus-classic.iu.org/mod/resource/view.php?id=1"
PDF = b"%PDF-1.4\nIU guidelines test fixture\n%%EOF"


@pytest.fixture(autouse=True)
def local_stores(tmp_path, monkeypatch):
    data = tmp_path / "app-data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: data)
    progress = data / "degree" / "progress.json"
    progress.parent.mkdir(parents=True)
    progress.write_text(json.dumps({"modules": [
        {"code": code, "title": code, "learning_hub_course_id": "oop-functional-python" if code == PORTFOLIO else "",
         "status": "pending"} for code in non_exam_engine.NON_EXAM_MODULES
    ]}), encoding="utf-8")
    monkeypatch.setattr(non_exam_engine, "_PROGRESS", progress)
    monkeypatch.setattr(guidelines_store, "GUIDELINES_ROOT", data / "guidelines")
    guideline = guidelines_store.import_guideline_file("portfolio", "portfolio.pdf", PDF, SOURCE)
    manifest = guidelines_store.load_manifest()
    manifest["documents"]["portfolio"].update(verified_against_iu=True,
        fetched_at=(datetime.now(timezone.utc) - timedelta(days=31)).isoformat())
    normalized = guidelines_store.GUIDELINES_ROOT / guideline["normalized_path"]
    normalized.write_text(json.dumps({**guideline, "rules": {"phase_order_required": True}}), encoding="utf-8")
    (guidelines_store.GUIDELINES_ROOT / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    monkeypatch.setattr(library, "uploads_root", lambda: uploads)
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    package = {"units": [{"number": "1", "title": "Sequences", "sections": [
        {"number": "1.1", "title": "Convergence", "practice_problems": []}
    ]}]}
    read_guide = practice.guide
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: read_guide(course, package=package))
    return uploads


def route(method, path, body=None, query="", **kwargs):
    parts = path.strip("/").split("/")
    assert tutor_routes.handles(parts)
    assert not server.needs_hub(parts)
    if not kwargs:
        target = f"/api/{path.strip('/')}" + (f"?{query}" if query else "")
        return server.dispatch(None, method, target, body)
    return tutor_routes.dispatch_tutor(None, method, parts, body, query, **kwargs)


def test_guideline_status_detail_refresh_and_import(local_stores):
    assert route("GET", "guidelines/status")["portfolio"] == "stale_warn"
    detail = route("GET", "guidelines/portfolio")
    assert detail["rules"] == {"phase_order_required": True}
    assert detail["staleness"] == "stale_warn"
    fallback = route("POST", "guidelines/refresh", {"slug": "portfolio"})
    assert fallback == {"status": "browser_required", "source_url": SOURCE}
    assert route("GET", "guidelines/status")["portfolio"] == "stale_warn"

    def fetch(url):
        assert url == SOURCE
        return {"status": 200, "resolved_url": SOURCE, "content_bytes": PDF}

    refreshed = route("POST", "guidelines/refresh", {"slug": "portfolio"}, guideline_fetcher=fetch)
    assert refreshed["staleness"] == "fresh"
    assert refreshed["sha256"] == hashlib.sha256(PDF).hexdigest()
    assert refreshed["rules"] == detail["rules"]

    pdf = local_stores / ("a" * 32 + "_new.pdf")
    pdf.write_bytes(PDF + b" revision")
    imported = route("POST", "guidelines/import", {"slug": "portfolio", "upload_path": str(pdf),
                                                 "source_url": "https://iu.de/local.pdf"})
    assert imported["staleness"] == "unverified_seed"
    assert imported["rules"] is None
    assert imported["official_source_url"] == SOURCE
    assert route("GET", "guidelines/portfolio") == imported

    outside = local_stores.parent / "outside.pdf"
    outside.write_bytes(PDF)
    with pytest.raises(ValueError, match="KiroCrew's uploader"):
        route("POST", "guidelines/import", {"slug": "portfolio", "upload_path": str(outside), "source_url": SOURCE})
    with pytest.raises(KeyError):
        route("GET", "guidelines/unknown")
    with pytest.raises(ValueError, match="Unsupported field"):
        route("POST", "guidelines/refresh", {"slug": "portfolio", "url": "https://example.test"})


@pytest.mark.parametrize("slug", ["../portfolio", "Portfolio", "-hidden", "a" * 65, "a\n"])
def test_guideline_routes_reject_invalid_slugs(slug, monkeypatch):
    monkeypatch.setattr(guidelines_store, "get_guideline", lambda *_: pytest.fail("Unexpected guideline read"))
    monkeypatch.setattr(library, "read_uploaded_pdf", lambda *_: pytest.fail("Unexpected upload read"))
    with pytest.raises(ValueError, match="guideline slug"):
        tutor_routes.dispatch_tutor(None, "GET", ["guidelines", slug], None, "")
    with pytest.raises(ValueError, match="guideline slug"):
        route("POST", "guidelines/refresh", {"slug": slug})
    with pytest.raises(ValueError, match="guideline slug"):
        route("POST", "guidelines/import", {"slug": slug, "upload_path": "copy.pdf", "source_url": SOURCE})


@pytest.mark.parametrize(("field", "value"), [
    ("slug", []), ("upload_path", 42), ("source_url", None),
    ("source_url", "http://iu.org/copy.pdf"),
    ("source_url", "https://iu.org.example.test/copy.pdf"),
    ("source_url", "https://sub.iu.org/copy.pdf"),
    ("source_url", "https://example.test@iu.org/copy.pdf"),
    ("source_url", "https://iu.org:invalid/copy.pdf"),
    ("source_url", "//iu.org/copy.pdf"),
])
def test_guideline_import_validates_metadata_before_reading(field, value, monkeypatch):
    monkeypatch.setattr(library, "read_uploaded_pdf", lambda *_: pytest.fail("Unexpected upload read"))
    body = {"slug": "portfolio", "upload_path": "copy.pdf", "source_url": SOURCE, field: value}
    with pytest.raises(ValueError, match=field):
        route("POST", "guidelines/import", body)


@pytest.mark.parametrize("host", ["mycampus-classic.iu.org", "mycampus.iu.org", "syntea.com", "iu.org", "iu.de"])
def test_guideline_import_accepts_allowlisted_hosts_and_boundary_slug(host, local_stores):
    pdf = local_stores / "copy.pdf"
    pdf.write_bytes(PDF)
    slug = "a--" + "b" * 60 + "-"
    result = route("POST", "guidelines/import",
                   {"slug": slug, "upload_path": str(pdf), "source_url": f"https://{host}/copy.pdf"})
    assert result["slug"] == slug
    assert route("GET", f"guidelines/{slug}") == result


@pytest.mark.parametrize(("mode", "size"), [
    (stat.S_IFIFO, len(PDF)), (stat.S_IFREG, 8 * 1024 * 1024 + 1), (stat.S_IFREG, len(PDF) + 1),
])
def test_pdf_checks_the_opened_file(mode, size, local_stores, monkeypatch):
    pdf = local_stores / "copy.pdf"
    pdf.write_bytes(PDF)
    monkeypatch.setattr(library.os, "fstat", lambda _: SimpleNamespace(st_mode=mode, st_size=size))
    with pytest.raises(ValueError, match="regular PDF|changed during import"):
        library.read_uploaded_pdf(str(pdf))


def test_pdf_open_failure_is_a_validation_error(local_stores, monkeypatch):
    pdf = local_stores / "gone.pdf"
    monkeypatch.setattr(library, "_verify_upload", lambda _: (pdf, pdf.name, len(PDF)))
    with pytest.raises(ValueError, match="uploaded PDF is unavailable"):
        library.read_uploaded_pdf(str(pdf))


def test_non_exam_workspace_edits_tracker_linter_rubric_and_rehearsal():
    assert {row["code"] for row in route("GET", "non-exam/modules")["modules"]} == set(non_exam_engine.NON_EXAM_MODULES)
    project = f"non-exam/{PORTFOLIO}"
    workspace = route("GET", project)
    assert workspace["guideline"]["staleness"] == "stale_warn"
    assert workspace["guideline"]["rules"]["phase_order_required"]
    assert route("PATCH", project, {"working_title": "Prototype"})["working_title"] == "Prototype"
    assert route("POST", project, {"status": "drafting"})["working_title"] == "Prototype"
    assert route("GET", project)["status"] == "drafting"
    with pytest.raises(ValueError, match="Only project fields"):
        route("PATCH", project, {"module_code": ORAL})
    with pytest.raises(ValueError, match="in order"):
        route("POST", f"{project}/milestones/phase_2/toggle", {})
    step = next(row for row in workspace["milestones"] if row["step_id"])
    updated = route("POST", f"{project}/milestones/{step['milestone_id']}/toggle", {"step_id": step["step_id"]})
    assert any(row["step_id"] == step["step_id"] and row["completed"] for row in updated["milestones"])
    updated = route("POST", f"{project}/milestones/phase_1/toggle", {})
    assert updated["stats"]["completed_milestones"] == 1
    updated = route("POST", f"{project}/checklist/affidavit_ready/toggle", {"evidence_note": "Prepared"})
    item = next(row for row in updated["checklist_items"] if row["item_id"] == "affidavit_ready")
    assert item["completed"] == 1 and item["evidence_note"] == "Prepared"

    lint = route("POST", f"{project}/check-draft", {"draft_text": "Finalization\nDevelopment\nConception phase"})
    assert lint["passed"] is False
    assert "portfolio_phase_order" in {finding["code"] for finding in lint["findings"]}
    for evaluator in ("self", "tutor"):
        review = route("POST", f"{project}/rubric", {"evaluator": evaluator,
            "criterion_scores": dict.fromkeys(workspace["rubric_weights"], 75), "feedback_md": "Review methods."})
        assert review["evaluator"] == evaluator and review["weighted_score"] == 75 and review["passed"]
    assert route("GET", project)["stats"]["rubric_evaluations"] == 2

    with pytest.raises(KeyError):
        route("POST", f"{project}/oral-rehearsals", {"duration_seconds": 860})
    rehearsal = route("POST", f"non-exam/{ORAL}/oral-rehearsals", {"duration_seconds": 860,
                                                                  "notes": "Shorten the introduction"})
    assert (rehearsal["duration_seconds"], rehearsal["target_seconds"]) == (860, 900)
    assert route("GET", f"non-exam/{ORAL}")["stats"]["oral_rehearsal_sessions"] == 1
    with pytest.raises(KeyError, match="Unknown non-exam module"):
        route("GET", "non-exam/unsupported")


@pytest.mark.parametrize(("suffix", "body", "error"), [
    ("", {"anything": 1}, "Only project fields"),
    ("", {"working_title": []}, "working_title"),
    ("", {"status": False}, "status"),
    ("/milestones/phase_1/toggle", {"step_id": 1}, "step_id"),
    ("/checklist/affidavit_ready/toggle", {"evidence_note": {}}, "evidence_note"),
    ("/rubric", {"evaluator": "tutor", "criterion_scores": {}, "feedback_md": None}, "feedback_md"),
    ("/check-draft", {"draft_text": ["text"]}, "draft text"),
    ("/check-draft", {"draft_text": "x" * 250_001}, "250,000 characters"),
])
def test_non_exam_rejects_invalid_fields_before_workspace_preparation(suffix, body, error, monkeypatch):
    monkeypatch.setattr(non_exam_engine, "prepare_workspace", lambda *_: pytest.fail("Unexpected workspace write"))
    with pytest.raises(ValueError, match=error):
        route("POST", f"non-exam/{PORTFOLIO}{suffix}", body)


@pytest.mark.parametrize(("field", "value"), [
    ("duration_seconds", -1), ("duration_seconds", 0), ("duration_seconds", 7201),
    ("duration_seconds", 1.0), ("duration_seconds", True),
    ("target_seconds", 899), ("target_seconds", 900.0), ("target_seconds", "900"),
    ("notes", {}), ("started_at", 12), ("prompts", "Question?"), ("prompts", ["Question?", 42]),
])
def test_oral_rehearsal_rejects_invalid_values(field, value, monkeypatch):
    monkeypatch.setattr(non_exam_engine, "prepare_workspace", lambda *_: pytest.fail("Unexpected workspace write"))
    with pytest.raises(ValueError, match=field):
        route("POST", f"non-exam/{ORAL}/oral-rehearsals", {"duration_seconds": 60, field: value})


def test_first_project_write_prepares_milestone_steps():
    workspace = route("PATCH", f"non-exam/{PORTFOLIO}", {"working_title": "First project"})
    assert any(row["step_id"] for row in workspace["milestones"])


@pytest.mark.parametrize("duration", [1, 7200])
def test_oral_rehearsal_accepts_duration_boundaries(duration):
    rehearsal = route("POST", f"non-exam/{ORAL}/oral-rehearsals",
                      {"duration_seconds": duration, "target_seconds": 900, "prompts": ["Question?"]})
    assert rehearsal["duration_seconds"] == duration
    assert rehearsal["prompts"] == ["Question?"]


def _signed_json_request(monkeypatch, method, target, body):
    secret = "test-only"
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", secret)
    stamp = int(time.time())
    signed = f"{stamp}:{method}:{target}:{hashlib.sha256(body).hexdigest()}".encode()
    signature = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    replies = []
    handler = SimpleNamespace(command=method, path=target, rfile=io.BytesIO(body),
                              headers={"Content-Length": str(len(body)), "X-KiroCrew-Proxy": f"{stamp}:{signature}"},
                              respond=lambda status, value: replies.append((status, value)),
                              reply=lambda value: replies.append((200, value)))
    getattr(server.Handler, f"do_{method}")(handler)
    return replies[0]


@pytest.mark.parametrize("method", ["POST", "PATCH"])
@pytest.mark.parametrize("body", [b'{"working_title": "Signed edit"}', b"{", b"[]"])
def test_http_project_write_parses_signed_json(method, body, monkeypatch):
    status, value = _signed_json_request(monkeypatch, method, f"/api/non-exam/{PORTFOLIO}", body)
    if body.startswith(b'{"'):
        assert status == 200 and value["working_title"] == "Signed edit"
    else:
        assert status == 400 and "JSON" in value["error"]


def test_max_length_multibyte_draft_reaches_checker(monkeypatch):
    draft = "📚" * tutor_routes.MAX_DRAFT_CHARS
    monkeypatch.setattr(non_exam_engine, "run_structure_citation_check",
                        lambda code, text: {"module": code, "characters": len(text)})
    body = json.dumps({"draft_text": draft}, ensure_ascii=False).encode("utf-8")
    assert len(body) > server.MAX_BODY
    assert _signed_json_request(monkeypatch, "POST", f"/api/non-exam/{PORTFOLIO}/check-draft", body) == (
        200, {"module": PORTFOLIO, "characters": tutor_routes.MAX_DRAFT_CHARS})


def test_protocol_is_loaded_only_for_the_routes_that_need_it():
    for path in ("practice/mixed", "practice/exam", "practice/exam/id", "practice/plan/math-analysis"):
        assert server.needs_hub(path.split("/")), path
    for path in ("tutor/coaching-settings", "outreach/settings", "courses/python/checks/attempt",
                 "courses/python/worksheet/run", "bug-reports", "bug-reports/id"):
        assert not server.needs_hub(path.split("/")), path


def test_degree_summary_prioritizes_remaining_modules_in_a_shared_workspace():
    course = "oop-functional-python"
    title = "Object Oriented and Functional Programming with Python"
    modules = [{"code": code, "title": name, "status": status, "learning_hub_course_id": course}
               for code, name, status in [("A", "Python Programming", "passed"),
                                          ("B", "Functional Programming", "pending"),
                                          ("C", "Programming Elective", "enrolled"),
                                          ("D", title, "enrolled")]]
    assert server._course_degree_summary(course, title, modules[:2])["degree_status"] == "pending"
    assert server._course_degree_summary(course, title, modules)["degree_module_title"] == title


def test_catchup_plans_generate_list_bootstrap_and_rebalance():
    assert route("GET", "study-plans") == {"plans": []}
    target = (date.today() + timedelta(days=20)).isoformat()
    plan = route("POST", "study-plans", {"course_id": MATH, "module_code": "DLBDSMFC",
                                        "target_exam_date": target, "weekly_hours_budget": 9})
    assert plan["plan"]["weeks"][0]["syntea_pz_quotas"][0]["target_pct"] == 80
    assert route("GET", "study-plans", query=f"course_id={MATH}")["plans"] == [plan]
    study_done.set_sections(MATH, ["s-1-1"], True)
    refreshed = route("POST", f"study-plans/{plan['id']}/rebalance", {})
    assert refreshed["id"] == plan["id"]
    assert sum(week["unit_quota"] for week in refreshed["plan"]["weeks"]) == 0
    assert refreshed["plan"]["weekly_hours_budget"] == 9

    dates = {"dlbdsmfc_date": target, "dlbdsspds_date": target}
    bootstrapped = route("POST", "study-plans/bootstrap-bottlenecks", dates)["plans"]
    assert {row["plan"]["module_code"] for row in bootstrapped} == {"DLBDSMFC", "DLBDSSPDS-01"}
    assert route("POST", "study-plans/bootstrap-bottlenecks", dates)["plans"] == bootstrapped
    assert {row["id"] for row in route("GET", "study-plans")["plans"]} == {plan["id"], *(row["id"] for row in bootstrapped)}
    with pytest.raises(KeyError):
        route("POST", "study-plans/missing/rebalance", {})


def test_study_plans_validate_course_before_generation(monkeypatch):
    monkeypatch.setattr(tutor_routes.catchup_scheduler, "build_catchup_plan",
                        lambda **_: pytest.fail("Unexpected plan generation"))
    with pytest.raises(ValueError, match="Unknown course"):
        route("GET", "study-plans", query="course_id=unknown")
    for course_id in ("unknown", [], None):
        with pytest.raises(ValueError, match="Unknown course"):
            route("POST", "study-plans", {"course_id": course_id, "module_code": "DLBDSMFC",
                                         "target_exam_date": "2027-01-01"})


@pytest.mark.parametrize("limit", [True, 1.0, "1", None])
def test_list_all_study_plans_requires_integer_limit(limit):
    with pytest.raises(ValueError, match="study-plan limit"):
        metrics_store.list_all_study_plans(limit=limit)


def test_booking_gate_exposes_all_four_criteria():
    gate = route("GET", f"courses/{MATH}/booking-gate")
    assert gate["course_id"] == MATH
    assert gate["ready_to_book"] is False
    assert set(gate["criteria"]) == {"sections_completed", "syntea_pz_avg", "timed_mock_exam", "open_ended_rubric_pass"}
    assert gate["criteria"]["sections_completed"] == {"completed": 0, "total": 1, "passed": False}
    assert gate["criteria"]["syntea_pz_avg"]["percent"] is None
    study_done.set_sections(MATH, ["s-1-1"], True)
    assert route("GET", f"courses/{MATH}/booking-gate")["criteria"]["sections_completed"]["passed"]
    with pytest.raises(ValueError, match="Unknown course"):
        route("GET", "courses/unknown/booking-gate")


def test_booking_gate_handles_missing_guide_and_partial_mock_records(monkeypatch):
    readiness = tutor_routes.pz_readiness
    monkeypatch.setattr(practice, "guide", lambda *_: None)
    monkeypatch.setattr(practice, "list_sets", lambda *_: {"sets": []})
    monkeypatch.setattr(study_done, "read_course", lambda *_: None)
    monkeypatch.setattr(practice, "_read_sets", lambda *_: {"sets": {"mock-set": {"items": [{"card_id": "written"}]}}})
    mock = {"exam_id": "mock", "status": "submitted", "late": False, "submitted_at": "2026-11-20",
            "time_limit_minutes": 30, "set_id": "mock-set", "responses": {"written": None}}
    latest = {**mock, "exam_id": "untimed", "submitted_at": "2026-11-21", "time_limit_minutes": None}
    monkeypatch.setattr(readiness.exam, "_read", lambda *_: {"exams": {"mock": mock, "untimed": latest}})
    gate = route("GET", f"courses/{MATH}/booking-gate")
    assert gate["criteria"]["sections_completed"] == {"completed": 0, "total": 0, "passed": False}
    assert gate["criteria"]["timed_mock_exam"] == {"exam_id": "mock", "passed": True}
    assert gate["criteria"]["open_ended_rubric_pass"] == {"exam_id": "mock", "passed": False}
    mock.pop("set_id")
    assert readiness._mock_evidence(MATH) == ("mock", False)


@pytest.mark.parametrize(("status", "age"), [("stale_warn", 31), ("stale_expired", 43), ("unverified_seed", None)])
def test_tutor_context_supplies_course_scoped_rules_and_freshness(status, age):
    manifest = guidelines_store.load_manifest()
    entry = manifest["documents"]["portfolio"]
    entry["verified_against_iu"] = age is not None
    if age:
        entry["fetched_at"] = (datetime.now(timezone.utc) - timedelta(days=age)).isoformat()
    (guidelines_store.GUIDELINES_ROOT / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    context = tutor_engine.iu_guideline_context("oop-functional-python", "How do I submit my portfolio?")
    assert context["warnings"]["portfolio"]["staleness"] == status
    assert context["warnings"]["academic-formatting"]["staleness"] == "unverified_seed"
    assert context["non_exam_assessments"][0]["rules"] == {"phase_order_required": True}
    assert tutor_engine.iu_guideline_context("oop-functional-python", "Explain closures") is None
    other_course = tutor_engine.iu_guideline_context(MATH, "How do I submit my portfolio?")
    assert other_course["non_exam_assessments"] == []
    assert "portfolio" not in other_course["warnings"]


def test_tutor_context_marks_missing_assessment_guidelines_unverified(monkeypatch):
    monkeypatch.setattr(guidelines_store, "check_staleness", lambda: {})
    context = tutor_engine.iu_guideline_context("oop-functional-python", "Portfolio requirements")
    assert context["warnings"]["portfolio"]["staleness"] == "unverified_seed"
    assert context["non_exam_assessments"][0]["staleness"] == "unverified_seed"


@pytest.mark.parametrize("channel", ["stderr", "output-file", "exception"])
def test_shortcuts_automation_denial_has_setup_hint(tmp_path, monkeypatch, channel):
    monkeypatch.setattr(apple_outreach.sys, "platform", "darwin")
    monkeypatch.setattr(apple_outreach.shutil, "which", lambda _: "/usr/bin/shortcuts")
    monkeypatch.setattr(apple_outreach, "_bridge_script_path", lambda: tmp_path / "test.applescript")
    if apple_outreach.fcntl is None:
        pytest.skip("Shortcuts bridge needs file locking")
    message = "Not authorized to send Apple events. (-1743)"

    def runner(args, **kwargs):
        if channel == "exception":
            raise subprocess.CalledProcessError(1, args, stderr=message)
        if channel == "output-file":
            Path(args[-1]).write_text(message, encoding="utf-8")
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="")
        return subprocess.CompletedProcess(args, 1, stdout="", stderr=message)

    def blocked(_token):
        return apple_outreach._run_shortcuts_bridge("test", runner=runner)

    monkeypatch.setattr(apple_outreach, "commit_reminders", blocked)
    result = tutor_routes.dispatch_tutor(None, "POST", ["outreach", "reminders", "commit"], {"preview_token": "test"}, "")
    assert result["status"] == "blocked"
    assert "Automation" in result["error"]
    assert "docs/OUTREACH_SETUP.md" in result["fix_hint"]


def test_successful_shortcuts_exit_ignores_permission_diagnostics(tmp_path, monkeypatch):
    monkeypatch.setattr(apple_outreach.sys, "platform", "darwin")
    monkeypatch.setattr(apple_outreach.shutil, "which", lambda _: "/usr/bin/shortcuts")
    monkeypatch.setattr(apple_outreach, "_bridge_script_path", lambda: tmp_path / "test.applescript")
    if apple_outreach.fcntl is None:
        pytest.skip("Shortcuts bridge needs file locking")

    def runner(args, **kwargs):
        Path(args[-1]).write_text("TEXT_OK", encoding="utf-8")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="Apple events error -1743")

    assert apple_outreach._run_shortcuts_bridge("test", runner=runner) == "TEXT_OK"


def test_imessage_notifier_error_never_records_delivery_or_retries(monkeypatch):
    monkeypatch.setattr(apple_outreach, "check_support", lambda **_: {"supported": True})
    monkeypatch.setattr(apple_outreach, "load_settings", lambda: {"imessage_enabled": True})
    monkeypatch.setattr(apple_outreach, "_read_kirocrew_single_handle", lambda **_: "learner@example.test")
    monkeypatch.setattr(apple_outreach, "_consume_preview_token", lambda *_: {"message": "Study check-in"})
    monkeypatch.setattr(metrics_store, "check_outreach_allowed", lambda *_, **__: (True, ""))
    receipts = []
    monkeypatch.setattr(metrics_store, "log_outreach", lambda *_, **receipt: receipts.append(receipt))
    monkeypatch.setattr(apple_outreach, "_run_shortcuts_bridge", lambda *_, **__: pytest.fail("Unexpected retry"))
    with pytest.raises(apple_outreach.OutreachBlocked, match="host notifier failed"):
        apple_outreach.send_imessage(preview_token="test",
                                    notifier=lambda *_, **__: {"error": "Delivery failed", "delivered_to": "imessage"})
    assert all(receipt["status"] != "sent" for receipt in receipts)
