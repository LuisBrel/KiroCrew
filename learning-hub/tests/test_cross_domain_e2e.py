"""Read-only end-to-end contract checks across five Learning Hub course domains."""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_cross_domain", ROOT / "scripts" / "verify_cross_domain.py")
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


def test_practice_explainer_widgets_and_tutor_styles_cover_requested_domains():
    report = VERIFY.verify()
    assert report["courses"] == [
        "german",
        "german-c1",
        "spanish",
        "python",
        "sql-databases",
        "math-analysis",
        "statistics",
        "oop-functional-python",
        "computer-vision",
        "artificial-intelligence",
        "cloud-computing",
        "communication-business",
        "interdisciplinary-knowledge",
    ]
    assert all(row["api"] for row in report["practice"].values())
    assert all(row["shared_step_extractor"] for row in report["explaining"].values())
    assert all(report["widgets"].values())
    assert report["tutor_pedagogy"]["states"] == [
        "auto", "default", "debate", "coach", "apply", "guided",
        "case_study", "portfolio", "project_report", "research_essay", "oral_defense",
    ]
    assert report["tutor_pedagogy"]["mode_style_contract"]
    assert report["tutor_pedagogy"]["turn1_routing"]
    assert all(report["tutor_pedagogy"]["turn2_bindings"].values())
    assert all(report["tutor_pedagogy"]["course_agents"].values())
    assert all(row["state"] == "ready" for row in report["practice"].values())
    assert report["practice"]["german"]["units"] == 32  # Foundations plus 31 curriculum units.
    assert all(row["course_spec"] for row in report["explaining"].values())
    assert report["gaps"] == []
    assert report["ok"] is True


def test_all_ui_modules_pass_static_node_check():
    result = VERIFY._node_checks()
    assert result["checked"] >= 1
    assert result["missing"] == []
    assert result["failures"] == []


def test_coaching_frame_keeps_current_card_and_foundation_evidence():
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    import json
    import tutor_modes
    frame = tutor_modes.coaching_frame(
        "auto", "ask", {"due_flashcards": 4, "weak_topics": [{"title": "V2 Word Order"}],
            "available_tools": {"foundation_anchor": {"section_pattern": "DE0.*"}}},
        course_id="german", user_message="Let's continue", turn_count=1,
    )
    data = json.loads(frame.splitlines()[-2])
    assert data["due_flashcards"] == 4
    assert data["weak_topics"][0]["title"] == "V2 Word Order"
    assert data["available_tools"]["foundation_anchor"]["section_pattern"] == "DE0.*"
    assert "only for a demonstrated prerequisite gap" in frame


def test_degree_summary_keeps_cv_passed_and_custom_tracks_in_curriculum():
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    import server
    mods = [
        {"code": "DLBAIICV", "title": "Introduction to Computer Vision", "status": "passed", "grade": "3,7", "score": "60 / 100", "learning_hub_course_id": "computer-vision"},
        {"code": "DLBAIPCV", "title": "Project: Computer Vision", "status": "pending", "learning_hub_course_id": "computer-vision"},
        {"code": "DLBDSIPWP", "title": "Introduction to Programming with Python", "status": "passed", "grade": "2,3", "score": "78.8 / 100", "learning_hub_course_id": "python"},
        {"code": "DLBCSCW", "title": "Collaborative Work", "status": "passed", "grade": "3,0", "score": "70 / 100", "learning_hub_course_id": "communication-business"},
        {"code": "DLBCSIDM", "title": "Intercultural and Ethical Decision-Making", "status": "passed", "learning_hub_course_id": "interdisciplinary-knowledge"},
    ]
    cv = server._course_degree_summary("computer-vision", "Computer Vision", mods)
    assert cv["degree_status"] == "passed"
    assert cv["degree_grade"] == "3,7"
    for cid, title in (
        ("python", "Python from Zero to Production AI"),
        ("communication-business", "Communication & Business Practice"),
        ("interdisciplinary-knowledge", "Broad Interdisciplinary Knowledge"),
    ):
        res = server._course_degree_summary(cid, title, mods)
        assert res["degree_status"] == "in-curriculum", cid
        assert res["degree_grade"] == ""


def test_unit0_study_and_practice_cover_core_courses():
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    import practice, render_bridge
    for cid, expected_min in (
        ("math-analysis", 24),
        ("statistics", 6),
        ("python", 5),
        ("sql-databases", 5),
        ("german", 6),
        ("computer-vision", 3),
        ("cloud-computing", 3),
        ("oop-functional-python", 3),
    ):
        rich = render_bridge._load_unit0_rich(course=cid)
        assert len(rich) >= expected_min, cid
        for tid in rich:
            sec = render_bridge.study_section(cid, tid)
            assert sec["state"] == "ready", (cid, tid, sec)
            html = sec.get("html") or ""
            assert html and "md-math-error" not in html and "$$" not in html, (cid, tid)
        prac = practice._foundation_practice(cid)
        assert prac and len(prac["sections"]) >= expected_min, cid


def test_search_course_guide_returns_unit0_matches_for_all_courses():
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    import service, tutor_modes
    for cid, q, prefix in (
        ("math-analysis", "fractions", "P0."),
        ("statistics", "summation", "S0."),
        ("python", "aliasing", "PY0."),
        ("sql-databases", "NULL", "SQL0."),
        ("german", "Satzklammer", "DE0."),
        ("computer-vision", "convolution", "CV0."),
        ("cloud-computing", "HTTP", "CC0."),
        ("oop-functional-python", "composition", "OOP0."),
    ):
        matches = service.search_course_guide(cid, q).get("matches") or []
        assert matches and any(str(m.get("section_id") or "").startswith(prefix) for m in matches), (cid, matches)
        assert tutor_modes.ACTION_SCOPE.fullmatch(f"section:{prefix}1"), (cid, prefix)
    assert "projects" in tutor_modes.ACTION_TABS
    assert "open_project_studio" in tutor_modes.ACTION_KINDS_SET
    assert "show_weak_areas" in tutor_modes.ACTION_KINDS_SET


def test_foundation_scope_vocabulary_across_frontend_and_backend():
    import json
    import subprocess
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    import tutor_modes
    import practice
    scopes = ["section:PY0.1", "section:DE0.1", "section:P0.5.division",
              "section:SQL0.1", "unit:unit-0-foundations"]
    assert all(tutor_modes.ACTION_SCOPE.fullmatch(s) and practice.SCOPE_RE.fullmatch(s) for s in scopes)
    script = """
import {isScope} from './ui/app/quiz.mjs';
import {normalizeParts} from './ui/app/views/tutor-create.mjs';
const scopes = JSON.parse(process.argv[1]);
if (!scopes.every(isScope)) process.exit(1);
const result = normalizeParts({units: [{id: 'unit-0-foundations', sections: scopes.filter(s => s.startsWith('section:')).map(s => ({id: s.slice(8)}))}]});
if (result.length !== 1 || result[0].sections.length !== 4) process.exit(2);
"""
    subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(scopes)], cwd=ROOT, check=True)


def test_stale_starter_outline_uses_same_contract_as_reader(tmp_path, monkeypatch):
    import json
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    import service, study_timer
    course = "communication-business"
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    path = tmp_path / "guides" / course / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": [
        {"id": "unit-0-foundations", "sections": [{"id": "P0.1", "blocks": [{"kind": "practice"}]}]},
        {"id": "u1", "sections": [{"id": "s-99-1", "blocks": []}]}]}), encoding="utf-8")
    outline = service.course_outline(course)
    assert outline["source"] == "contract"
    assert all(section["id"] != "s-99-1" for unit in outline["units"] for section in unit["sections"])


def test_malformed_later_unit_uses_contract_for_study_and_practice(tmp_path, monkeypatch):
    import json
    import practice, service, study_timer, render_bridge
    course = "math-analysis"
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    monkeypatch.setattr(render_bridge, "_app_data", lambda: tmp_path)
    path = tmp_path / "guides" / course / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": [
        {"id": "u1", "sections": [{"id": "s-fake-section"}]},
        {"id": "u2", "sections": 42}]}), encoding="utf-8")
    assert service.published_outline(course)["state"] == "not-available"
    outline = service.course_outline(course)
    view, source = render_bridge.guide_view(course)
    assert source == outline["source"] == "contract"
    assert "s-fake-section" not in {s["id"] for u in outline["units"] for s in u["sections"]}
    assert render_bridge._order(view)
    assert practice.published_guide(course) is None
    assert practice.guide(course)["source"] == "study_package.json"
