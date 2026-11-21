"""Backend regression tests for degree-passed status, persistent section ticks, and unit_id filtering."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import degree_progress  # noqa: E402
import practice  # noqa: E402
import server  # noqa: E402
import service  # noqa: E402
import study_done  # noqa: E402
import study_timer  # noqa: E402


class FakeHub:
    def __init__(self):
        self._units = [
            {
                "id": "unit-1",
                "title": "Image Filtering",
                "sections": [
                    {"id": "sec-1-1", "title": "Convolution"},
                    {"id": "sec-1-2", "title": "Gaussian Blur"},
                ],
            },
            {
                "id": "unit-2",
                "title": "Feature Extraction",
                "sections": [
                    {"id": "sec-2-1", "title": "Sobel Edges"},
                ],
            },
        ]

    def catalog(self):
        return {
            "courses": [
                {
                    "id": "computer-vision",
                    "title": "Computer Vision",
                    "status": "not-started",
                    "topics": [
                        {"id": "sec-1-1", "title": "Convolution"},
                        {"id": "sec-1-2", "title": "Gaussian Blur"},
                        {"id": "sec-2-1", "title": "Sobel Edges"},
                    ],
                }
            ]
        }

    def published_outline(self, course):
        return service._outline(course, self._units, "guide")

    def course_outline(self, course):
        return service._outline(course, self._units, "course")

    def resume(self, course):
        return {"progress": {"active_topic_id": "sec-1-1", "sessions": [], "topics": {}}, "reviews": {"items": []}}


def test_backend_degree_passed_and_done_sections_roundtrip(tmp_path, monkeypatch):
    app_data = tmp_path / "app_data"
    deg_dir = app_data / "degree"
    deg_dir.mkdir(parents=True)
    deg = {
        "modules": [
            {
                "code": "DLBAIICV",
                "title": "Computer Vision",
                "status": "passed",
                "grade": "3,7",
                "score": 60,
                "completed_at": "2026-11-16",
                "learning_hub_course_id": "computer-vision",
            },
            {
                "code": "DLBAIPCV",
                "title": "Project: Computer Vision",
                "status": "pending",
                "learning_hub_course_id": "computer-vision",
            },
        ]
    }
    (deg_dir / "progress.json").write_text(json.dumps(deg), encoding="utf-8")

    monkeypatch.setattr(study_timer, "_app_data", lambda: app_data)
    monkeypatch.setattr(degree_progress, "_app_data", lambda: app_data)
    hub = FakeHub()

    payload = server.dispatch(hub, "GET", "/courses", None)
    cv_entry = next(c for c in payload["courses"] if c["id"] == "computer-vision")
    assert cv_entry["degree_status"] == "passed"
    assert cv_entry["status"] == "completed"
    assert cv_entry["degree_grade"] == "3,7"
    assert str(cv_entry["degree_score"]) == "60"

    initial_outline = server.dispatch(hub, "GET", "/courses/computer-vision/outline", None)
    all_sec_ids = [s["id"] for u in initial_outline["units"] for s in u["sections"]]
    assert len(all_sec_ids) >= 3
    s1, s2, s3 = all_sec_ids[0], all_sec_ids[1], all_sec_ids[2]

    # Mark two sections done and verify persistence + outline reflection + unmark
    post_data = server.dispatch(
        hub,
        "POST",
        "/courses/computer-vision/done-sections",
        {"section_ids": [s1, s2], "done": True},
    )
    assert sorted(post_data["done_sections"]) == sorted([s1, s2])
    assert study_done.read_course("computer-vision") == {s1, s2}

    get_data = server.dispatch(hub, "GET", "/courses/computer-vision/done-sections", None)
    assert sorted(get_data["done_sections"]) == sorted([s1, s2])

    out_data = server.dispatch(hub, "GET", "/courses/computer-vision/outline", None)
    sec_done = {s["id"]: bool(s.get("done")) for u in out_data["units"] for s in u["sections"]}
    assert sec_done[s1] is True and sec_done[s2] is True and sec_done[s3] is False

    # Unmark one section and confirm update persists
    unmark_data = server.dispatch(
        hub,
        "POST",
        "/courses/computer-vision/done-sections",
        {"section_ids": [s2], "done": False},
    )
    assert unmark_data["done_sections"] == [s1]
    assert study_done.read_course("computer-vision") == {s1}


def test_query_exam_prep_questions_unit_id_normalization(tmp_path, monkeypatch):
    tutor_dir = tmp_path / "app_data" / "tutor"
    exam_dir = tutor_dir / "exam_prep"
    exam_dir.mkdir(parents=True)
    monkeypatch.setattr(practice, "tutor_root", lambda: tutor_dir)

    practice.upsert_syntea_course_bank(
        "math-analysis",
        items=[
            {"question_id": "q1", "unit_id": "Unit 1", "guide_section_number": "1.1", "stem": "U1 Q", "question_type": "mcq", "source_modes": ["mock_exam"]},
            {"question_id": "q2", "unit_id": "Unit 2", "guide_section_number": "2.1", "stem": "U2 Q", "question_type": "mcq", "source_modes": ["mock_exam"]},
        ],
        exam_prep_meta={"total_runs": {"mock_exam": 2}},
    )
    res_u2 = practice.query_exam_prep_questions("math-analysis", unit_id="unit-2")
    assert len(res_u2) == 1
    assert res_u2[0]["question_id"] == "q2"


def test_render_bridge_renders_statistics_latex_formulas_and_preserves_currency():
    import render_bridge  # noqa: E402

    pmf = render_bridge.render_text(r"Joint PMF $P\left(X=0,Y=1\right)=0.2$ and $\sum a_n$.")
    assert "<math" in pmf["html"]

    curr = render_bridge.render_text("Expected winning of $50 per play with variance $25.")
    assert "<math" not in curr["html"] and "$50" in curr["html"] and "$25" in curr["html"]
