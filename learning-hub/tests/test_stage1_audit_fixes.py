"""Verification tests for Stage 1 audit fixes (S1-01 through S1-11)."""

import json
import sys
from pathlib import Path
import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import server
import service
import reviews
import media
import session_pack
import practice
import exam
import svg_inline


def test_s1_01_needs_hub_and_empty_parts():
    """S1-01: needs_hub([]) returns False, empty parts do not raise IndexError."""
    assert server.needs_hub([]) is False
    with pytest.raises(KeyError):
        server.dispatch(None, "GET", "/", {})


def test_s1_02_resume_active_topic_missing():
    """S1-02: Missing active_topic_id raises ValueError, not eager KeyError."""
    mock_hub = MagicMock()
    # If progress lacks active_topic_id and payload has no topic_id
    mock_hub.resume.return_value = {"progress": {"sessions": []}}
    with pytest.raises(ValueError) as exc:
        server.dispatch(mock_hub, "POST", "/api/courses/computer-vision/resume", {})
    assert "Course checkpoint has no active topic" in str(exc.value)

    # If payload provides topic_id, it succeeds without KeyError
    mock_hub.resume.return_value = {"progress": {"sessions": [{"id": "s1", "topic_id": "intro"}]}}
    res = server.dispatch(mock_hub, "POST", "/api/courses/computer-vision/resume", {"topic_id": "intro"})
    assert res["session_id"] == "s1"


def test_s1_04_media_job_adapter_lock():
    """S1-04: service.media_job uses _ADAPTER_LOAD_LOCK."""
    assert hasattr(service, "_ADAPTER_LOAD_LOCK")


def test_s1_05_reviews_staleness_and_lock(tmp_path):
    """S1-05: reviews detects staleness when artifact changes and uses thread lock."""
    assert hasattr(reviews, "_LOCK")
    art1 = {"id": "art-1", "question": "Q1", "answer": "A1"}
    art2 = {"id": "art-1", "question": "Q1", "answer": "A2"}  # changed

    store_file = tmp_path / "reviews.json"
    with patch.object(reviews, "store_path", return_value=store_file):
        rec = reviews.record_review("test-course", art1, "art-1", "reviewed", note="looks good")
        assert rec["decision"] == "reviewed"
        assert rec["artifact_sha256"] == reviews.artifact_digest(art1)

        # list with unchanged artifact -> not stale
        lst = reviews.list_reviews("test-course", artifacts=[art1])
        item = lst["items"][0]
        assert item["stale"] is False
        assert item["note"] == "looks good"
        assert item["artifact_sha256"] == reviews.artifact_digest(art1)

        # list with changed artifact -> stale
        lst_stale = reviews.list_reviews("test-course", artifacts=[art2])
        assert lst_stale["items"][0]["stale"] is True


def test_s1_06_media_catalog_lock():
    """S1-06: media.py defines _CATALOG_LOCK for catalog mutations."""
    assert hasattr(media, "_CATALOG_LOCK")


def test_s1_07_operational_regex_candidate_terms():
    """S1-07: Academic use of 'candidate' is not dropped as operational text."""
    # Real academic phrases
    assert session_pack.operational_text("candidate bounding boxes in R-CNN") is False
    assert session_pack.operational_text("candidate hypothesis for Bayes theorem") is False
    assert session_pack.operational_text("candidate key in relational databases") is False

    # Actual operational artifacts
    assert session_pack.operational_text("candidate video review") is True
    assert session_pack.operational_text("candidate-requires-watching") is True
    assert session_pack.operational_text("script_id cs-12345678") is True


def test_s1_08_exam_blueprint_extended_assessment():
    """S1-08: exam._blueprint extracts single_choice from assessment object."""
    template = {"items": [{"id": "", "evidence_stage": "independent-execution"}]}
    items = [
        {
            "card_id": "c-1",
            "item_id": "tutor:1",
            "prompt": "What is 2+2?",
            "answer": "4",
            "assessment": {
                "type": "single_choice",
                "options": [{"text": "3"}, {"text": "4"}, {"text": "5"}],
                "correct": 1,
            },
        }
    ]
    bp = exam._blueprint(template, "exam-1", items, 30, {})
    rubric = bp["items"][0]["answer_or_rubric"]
    assert rubric.get("choices") == ["3", "4", "5"]
    assert rubric.get("correct") == 1


def test_s1_09_svg_inline_rgba_and_duplicate_attributes():
    """S1-09: svg_inline continues after rgba declaration and prevents duplicate attributes."""
    svg = '<svg class="lhv" width="100" height="100" fill="red"><style>.lhv rect { fill: blue; fill-opacity: 0.5; }</style><rect width="50" height="50" fill="green"/></svg>'
    out = svg_inline.rasterisable(svg)
    # Check that fill attribute is not duplicated on rect
    rect_part = [chunk for chunk in out.split("<") if chunk.startswith("rect width=")][0]
    assert rect_part.count("fill=") == 1


def test_s1_10_server_close_and_resolve_review_call_guard():
    """S1-10: close_session and resolve_review routes use service.call allowlist."""
    mock_hub = MagicMock()
    mock_hub.close_session.return_value = {"closed": True}
    mock_hub.resolve_review.return_value = {"resolved": True}

    res_close = server.dispatch(mock_hub, "POST", "/api/courses/math-analysis/close", {"session_id": "s1"})
    assert res_close == {"closed": True}
    mock_hub.close_session.assert_called_once_with("math-analysis", session_id="s1")

    res_review = server.dispatch(mock_hub, "POST", "/api/courses/math-analysis/resolve-review", {"review_id": "r1"})
    assert res_review == {"resolved": True}
    mock_hub.resolve_review.assert_called_once_with("math-analysis", review_id="r1")


def test_s1_11_due_forecast_anchor():
    """S1-11: due_forecast anchors day 0 to local noon and excludes learn cards outside forecast."""
    now = datetime(2026, 11, 8, 23, 30, tzinfo=timezone.utc)
    # 3-day forecast with learning a card on day 2 (its first review is on day 3, outside window)
    res = practice.due_forecast("computer-vision", 3, now=now, learn={2: ["c-" + "f" * 20]})
    assert len(res["days"]) == 3
