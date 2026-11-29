"""Tests for full-text guide body search and Gemini Live personalization + Ego Lite session ingestion."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LH = Path(__file__).resolve().parents[1]
BACKEND = LH / "backend"
MCP_DIR = LH / "mcp"
for p in (str(BACKEND), str(MCP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import practice  # noqa: E402
import server  # noqa: E402
import service  # noqa: E402
import study_timer  # noqa: E402
import tutor_decisions  # noqa: E402
import tutor_routes  # noqa: E402
import voice_sessions  # noqa: E402
import course as mcp_course  # noqa: E402


class _FakeHub:
    def resume(self, course_id):
        return {
            "course_id": course_id,
            "progress": {
                "active_topic_id": "s-1-1",
                "current_topic": "Sequences: Convergence and Monotony",
                "exact_next_action": "Review boundedness and dominant powers",
                "sessions": [],
                "topic_states": {},
                "attempts": [],
            },
        }

    def catalog(self):
        return {"courses": [{"id": "math-analysis", "title": "Mathematics: Analysis"}]}

    def weak_areas(self, course_id):
        return {}


@pytest.fixture()
def isolated_data(tmp_path, monkeypatch):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    return tmp_path


def test_search_course_guide_covers_all_unit0_topics_and_body_fields():
    # P0.1 contains "distributive property"; previously skipped due to indentation bug after loop
    res_p0 = service.search_course_guide("math-analysis", "distributive", limit=12)
    ids = [m["section_id"] for m in res_p0["matches"]]
    assert "P0.1" in ids, ids
    first = next(m for m in res_p0["matches"] if m["section_id"] == "P0.1")
    assert first["unit_id"] == "unit-0-foundations"
    assert first["tab"] == "lesson"
    assert '<mark class="lh-search-hit">' in first["snippet_html"]
    assert not first["snippet"].lstrip().startswith("{")

    # Body search inside worked_examples & how_to_guides in Section 1.1
    res_worked = service.search_course_guide("math-analysis", "Dominant powers", limit=12)
    tabs = {(m["section_id"], m["tab"]) for m in res_worked["matches"]}
    assert ("s-1-1", "worked") in tabs or ("s-1-1", "lesson") in tabs, tabs

    # Routed via server.dispatch GET /api/courses/math-analysis/search-guide
    api_res = server.dispatch(None, "GET", "/api/courses/math-analysis/search-guide?q=Squeeze&limit=5", {})
    assert api_res["course_id"] == "math-analysis"
    assert api_res["matches"] and len(api_res["matches"]) <= 5


def test_german_voice_report_scores_are_retained_without_certifying_audio_or_mastery(isolated_data):
    report = {
        "audio_evidence_verified": True,
        "units_and_topics_practiced": [{"topic": "Pronunciation"}],
        "mastered": [{"topic": "Pronunciation", "subtopic": "Vowel length"}],
        "scored_responses": [{"topic": "Pronunciation", "response": "fühlen und füllen", "criterion": "Vowel length",
                              "score": 1, "assisted": False, "modality": "spoken"}],
    }
    pasted = f"{voice_sessions.REPORT_START}\n```json\n{json.dumps(report)}\n```\n{voice_sessions.REPORT_END}"
    imported = tutor_routes.dispatch_tutor(
        _FakeHub(), "POST", ["courses", "german", "voice-sessions", "ingest"],
        {"mode": "paste", "raw_text": pasted}, None,
    )
    receipt = imported["ingested"]
    assert receipt["outcome_status"] == "scored" and receipt["scored_responses"] == 1
    assert receipt["audio_evidence_verified"] is False
    assert receipt["mastered_count"] is None and receipt["reported_mastered_count"] == 1
    archived = voice_sessions.load_sessions("german")[0]
    assert archived["audio_evidence_verified"] is False and archived["report"]["mastered"]
    coaching = voice_sessions.recent_for_tutor("german")
    assert coaching["count"] == 1 and "Mastered:" not in coaching["markdown"]
    assert "mastered" not in coaching["sessions"][0]["report"]
    scoped = voice_sessions.recent_for_tutor("german", topics={"Pronunciation"})
    assert scoped["count"] == 1 and not scoped["sessions"][0]["report"].get("mastered")
    assert scoped["sessions"][0]["audio_evidence_verified"] is False


def test_voice_sessions_ingest_parse_ranking_and_tutor_sync(isolated_data):
    hub = _FakeHub()
    payload_report = {
        "schema_version": "1.0",
        "course_id": "math-analysis",
        "session_mode": "weak",
        "units_and_topics_practiced": [
            {"unit_id": "u1", "topic": "1.1 Sequences: Convergence and Monotony", "duration_weight": 0.8},
        ],
        "subtopics": ["Epsilon-N proofs", "Recursive fixed point L = g(L)"],
        "mastered": [{"topic": "P0.1", "subtopic": "Field axioms", "evidence": "Derived cleanly"}],
        "doubts_and_questions": [
            {
                "topic": "1.1 Sequences: Convergence and Monotony",
                "subtopic": "Epsilon-N proofs",
                "question": "When do we need max(1, threshold) vs ceil(threshold) + 1 for N?",
                "resolved_in_session": False,
                "resolution_notes": "Needs one more drill.",
            }
        ],
        "mistakes_and_misconceptions": [
            {
                "topic": "1.1 Sequences: Convergence and Monotony",
                "subtopic": "Fixed-point limit",
                "misconception": "Assumed solving L = g(L) proves the sequence converges.",
                "correction": "Must prove monotony and boundedness BEFORE solving L = g(L).",
                "severity": "high",
            }
        ],
        "symbols_or_formulas_struggled": [
            {"topic": "1.1 Sequences: Convergence and Monotony", "symbol_or_formula": "|a_n - L| < epsilon", "issue": "Bound choice"},
        ],
        "confidence_by_topic": [
            {"topic": "1.1 Sequences: Convergence and Monotony", "confidence_score_1_to_5": 2, "rationale": "Hesitated on bound"},
        ],
        "recommended_next_steps": [
            {"action_type": "drill", "topic": "1.1 Sequences: Convergence and Monotony", "description": "Solve 2 monotone+bounded recurrences"},
        ],
        "suggested_flashcards": [
            {
                "topic": "1.1 Sequences",
                "subtopic": "Fixed-point trap",
                "front": "Why isn't solving L = g(L) alone sufficient for recursive sequence convergence?",
                "back": "Divergent recurrences like a_{n+1} = 2 a_n - 1 satisfy L = 2L - 1 -> L = 1 even while diverging.",
            }
        ],
    }

    pasted = (
        "### Session Summary\nPracticed 1.1 epsilon-N proofs.\n\n"
        f"{voice_sessions.REPORT_START}\n```json\n{json.dumps(payload_report)}\n```\n{voice_sessions.REPORT_END}"
    )
    out = tutor_routes.dispatch_tutor(
        hub, "POST", ["courses", "math-analysis", "voice-sessions", "ingest"],
        {"mode": "paste", "raw_text": pasted}, None,
    )
    assert out["ok"] is True
    assert out["ingested"]["added_flashcards"] == 1
    assert out["ingested"]["unresolved_doubts_count"] == 1
    assert out["ingested"]["misconceptions_count"] == 1

    # Re-ingesting identical report deduplicates flashcards and session record
    out2 = tutor_routes.dispatch_tutor(
        hub, "POST", ["courses", "math-analysis", "voice-sessions", "ingest"],
        {"mode": "paste", "raw_text": pasted}, None,
    )
    assert len(out2["recent_sessions"]) == 1

    # Live recommendations deterministically boost section s-1-1 with unresolved doubt reason
    recs = tutor_routes.dispatch_tutor(hub, "GET", ["courses", "math-analysis", "live-recommendations"], None, None)
    top = recs["recommended"][0]
    assert top["topic_id"] == "s-1-1"
    assert top["priority_score"] > 0.45
    assert any("Gemini Live doubt" in r for r in top["reasons"]), top["reasons"]
    assert recs["unresolved_doubts"] and "max(1, threshold)" in recs["unresolved_doubts"][0]["question"]

    # Practice store received the flashcard
    sets = practice.list_sets("math-analysis")
    assert any(c.get("type") == "voice-followup" for s in sets.get("sets", []) for c in s.get("items", []))

    # Course Tutor MCP exposes ingested session doubts & misconceptions
    resumed = mcp_course.invoke(hub, "math-analysis", "resume_learning", {})
    assert "recent_voice_sessions" in resumed
    assert resumed["recent_voice_sessions"]["count"] == 1
    assert any("max(1, threshold)" in d for d in resumed["recent_voice_sessions"]["unresolved_doubts"])


def test_ego_lite_url_validation_and_heuristic_fallback(isolated_data):
    hub = _FakeHub()
    # URL allowlist blocks non-Gemini URLs
    bad = voice_sessions.run_ego_lite_scraper("https://evil.example.com/steal")
    assert bad["ok"] is False and bad["error_code"] == "INVALID_URL"

    # Mocked Ego Lite scraper returning raw turns WITHOUT structured JSON block -> heuristic synthesis runs
    def fake_scraper(url):
        assert url == "https://gemini.google.com/share/abc123def"
        return {
            "ok": True,
            "chat_title": "Limit Laws Oral Drill",
            "turn_count": 2,
            "turns": [
                {"index": 0, "role": "user", "text": "I'm confused about dominant powers in Sequences: Convergence and Monotony, why does 1/n^2 vanish?"},
                {"index": 1, "role": "model", "text": "Because the denominator grows without bound."},
            ],
            "report": None,
            "human_summary": "",
        }

    res = voice_sessions.ingest_session(hub, "math-analysis", mode="url", chat_url="https://gemini.google.com/share/abc123def", scraper=fake_scraper)
    assert res["ok"] is True
    assert res["ingested"]["source_type"] == "ego_lite_url"
    assert res["ingested"]["unresolved_doubts_count"] >= 1


@pytest.mark.parametrize("case", ["valid", "foreign", "stale", "paste", "invented", "learner-report"])
def test_voice_handoff_uses_the_scraped_tutor_origin_and_later_observed_response(isolated_data, monkeypatch, case):
    course = "math-analysis"
    slot, other = "learning-math-analysis-session-1", "learning-math-analysis-session-2"
    offer = tutor_decisions.record_turn(slot, "apply", "requested_voice", {
        "action": {"kind": "copy_gemini_prompt", "params": {}},
    })["suggestion"]
    identifier = offer["id"]
    tutor_decisions.decide(slot, identifier, "accepted", 0)
    if case == "stale":
        tutor_decisions.decide(slot, identifier, "failed", 1)
        tutor_decisions.decide(slot, identifier, "accepted", 1)
    current_attempt = 2 if case == "stale" else 1
    tutor_decisions.decide(slot, identifier, "executed", current_attempt)

    class ReturningHub(_FakeHub):
        def resume(self, course_id):
            record = super().resume(course_id)
            record["progress"]["sessions"] = [
                {"id": "session-1", "slot_key": slot, "carry_context": False},
                {"id": "session-2", "slot_key": other, "carry_context": False},
            ]
            return record

    response = "This sequence tends to zero"
    report = {"course_id": course, "scored_responses": [{"topic": "Limits", "criterion": "States the limit",
              "response": response, "score": 1, "assisted": False, "modality": "spoken"}]}
    block = f"{voice_sessions.REPORT_START}\n{json.dumps(report)}\n{voice_sessions.REPORT_END}"
    turns = [
        {"role": "user", "text": f"Learning Hub activity reference: {identifier}/1\nPractice limits aloud."},
        {"role": "model", "text": "What is the limit?"},
        {"role": "user", "text": "It diverges" if case == "invented" else response},
        {"role": "user" if case == "learner-report" else "model", "text": block},
    ]
    monkeypatch.setattr(voice_sessions, "run_ego_lite_scraper", lambda url: {"ok": True, "turns": turns, "report": report})
    body = {"mode": "url", "chat_url": "https://gemini.google.com/share/abc123def",
            "session_id": "session-2" if case == "foreign" else "session-1"}
    if case == "paste":
        body = {"mode": "paste", "raw_text": block, "session_id": "session-1"}
    parts = ["courses", course, "voice-sessions", "ingest"]

    # A newly constructed web session can return the link with only the protocol session id.
    ingested = tutor_routes.dispatch_tutor(ReturningHub(), "POST", parts, body, "")["ingested"]
    artifact_id = ingested["session_id"]
    attached = case in ("valid", "invented", "learner-report")
    expected = {"slot_key": slot, "suggestion_id": identifier, "attempt": 1} if attached else None
    assert tutor_decisions.activity_for("voice", artifact_id) == expected
    status = tutor_decisions.decide(slot, identifier, "executed", current_attempt)["suggestion"]["state"]
    assert status == ("completed" if case == "valid" else "executed")
    if case == "valid":
        retry = tutor_routes.dispatch_tutor(ReturningHub(), "POST", parts, body, "")["ingested"]
        assert retry["session_id"] == artifact_id
        assert retry["tutor_activity"] == {"linked": True, "matched_responses": 1}
        with pytest.raises(ValueError):
            tutor_decisions.decide(slot, identifier, "completed", current_attempt)


def test_published_learner_view_fallback_preserves_semantic_search_fields_and_tabs(monkeypatch, tmp_path):
    """When input contracts are absent (live KiroCrew install / Python / German), guide_view fallback maps tabs accurately."""
    import render_bridge
    sys.path.insert(0, str(LH / "learning-protocol"))
    from tools.guide_html.learner_view import learner_view  # noqa: E402

    # Build a real published learner_view.json for math-analysis in isolated data_root
    pkg = json.loads((LH / "learning-protocol" / "input" / "math_analysis" / "study_package.json").read_text(encoding="utf-8"))
    view = learner_view(pkg, course_type="procedural")
    gdir = tmp_path / "guides" / "math-analysis"
    gdir.mkdir(parents=True)
    (gdir / "learner_view.json").write_text(json.dumps(view), encoding="utf-8")

    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    # Simulate installed runtime without learning-protocol/input contracts
    monkeypatch.setattr(practice, "package_path", lambda course, root: None)

    r_work = service.search_course_guide("math-analysis", "Dominant powers", limit=10)
    assert any(m["section_id"] == "s-1-1" and m["tab"] == "worked" and m["field"] == "worked_examples" for m in r_work["matches"]), r_work["matches"]

    r_sym = service.search_course_guide("math-analysis", "epsilon greater than zero", limit=10)
    assert any(m["section_id"] == "s-1-1" and m["field"] == "symbol_reference" and m["tab"] == "lesson" for m in r_sym["matches"]), r_sym["matches"]

    r_recall = service.search_course_guide("math-analysis", "monotonic", limit=15)
    assert r_recall["matches"] and any(m["field"] in ("recall_questions", "worked_examples", "formulas", "how_to_guides", "summary") for m in r_recall["matches"])


def test_review_b_hardening_search_url_report_aliases_and_prompt_template_guard(isolated_data):
    hub = _FakeHub()

    # 1. URL validation accepts multi-account /u/<d>/ and blocks '..' traversal
    assert voice_sessions.is_valid_gemini_url("https://gemini.google.com/u/1/app/abc1234") is True
    assert voice_sessions.is_valid_gemini_url("https://gemini.google.com/share/abc123/../etc/passwd") is False

    # 2. Alias normalization + string coercion + single-backslash LaTeX repair works end-to-end
    latex_drifted = (
        "Practiced convergence carefully.\n"
        f"{voice_sessions.REPORT_START}\n```json\n"
        '{"topics_covered": ["1.1 Sequences: Convergence and Monotony"], '
        '"unresolved_doubts": ["Why does \\\\forall n \\in \\mathbb{N} require ceiling?"], '
        '"misconceptions": ["Confused bounded with convergent"]}\n'
        f"```\n{voice_sessions.REPORT_END}"
    )
    parsed, summary = voice_sessions.parse_report_text(latex_drifted, "math-analysis")
    assert parsed is not None
    assert parsed["units_and_topics_practiced"][0]["topic"] == "1.1 Sequences: Convergence and Monotony"
    assert len(parsed["doubts_and_questions"]) == 1
    assert "Practiced convergence" in summary

    # 3. Placeholder template JSON from initial prompt is rejected (not ingested as real study data)
    template_blob = (
        f"{voice_sessions.REPORT_START}\n```json\n"
        '{"schema_version":"1.0","units_and_topics_practiced":[{"unit_id":"string or null","topic":"string"}],'
        '"doubts_and_questions":[{"topic":"string","question":"Exact doubt/question"}],'
        '"suggested_flashcards":[{"front":"Recall question","back":"Concise answer"}]}\n'
        f"```\n{voice_sessions.REPORT_END}"
    )
    parsed_tmpl, _ = voice_sessions.parse_report_text(template_blob, "math-analysis")
    assert parsed_tmpl is None

    # 4. Search title match does not flood irrelevant body fields with empty snippets
    res_title = service.search_course_guide("math-analysis", "Monotony", limit=15)
    assert any(m["section_id"] == "s-1-1" and m["field"] == "title" for m in res_title["matches"])
    for m in res_title["matches"]:
        if m["section_id"] == "s-1-1" and m["field"] != "title":
            assert any(t in m["snippet"].lower() for t in ("monoton", "sequences")), m


def test_recommend_focus_handles_dict_shaped_tutor_engine_terms(isolated_data, monkeypatch):
    import tutor_engine
    hub = _FakeHub()
    monkeypatch.setattr(tutor_engine, "weak_areas", lambda *_a, **_kw: {
        "topics": [{
            "topic_id": "s-1-1",
            "title": "1.1 Sequences: Convergence and Monotony",
            "score": 0.62,
            "why": "2 recent misses",
            "terms": {
                "miss_rate": {"value": 0.5, "weight": 0.25, "detail": "1/2"},
                "stage_gap": {"value": 0.75, "weight": 0.25, "detail": "guided"},
                "overdue": {"value": 1.0, "weight": 0.15, "detail": "due"},
                "low_confidence": {"value": 0.4, "weight": 0.1, "detail": "3/5"},
                "staleness": {"value": 0.2, "weight": 0.1, "detail": "2d"},
            },
        }],
    })
    res = voice_sessions.recommend_focus(hub, "math-analysis", limit=20)
    assert res["course_id"] == "math-analysis"
    assert any(r["topic_id"] == "s-1-1" for r in res["recommended"]), res["recommended"]
