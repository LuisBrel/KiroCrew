"""G1 server half (a4 content-gen-tutor 3.2): GUI attempts reach the protocol with a real result and stage.

The retired GUI sent ``correct``/``incorrect``/``unassessed``, which the adapter refused
with an unlabelled error, and no stage, which the adapter would have stored as
``independent-execution``. The attempts route now names the value to send instead and
requires a stage; ``pass``/``fail``/``not-scored`` are stored with the stage they carry.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import server  # noqa: E402
import service  # noqa: E402
import study_timer  # noqa: E402

COURSE = "math-analysis"
TOPIC = "section-1.1"
ROUTE = f"/api/courses/{COURSE}/attempts"
STATE_MODULES = ("state_store", "tutor_handoff", "family_courses", "learning_hub_protocol_adapter")


def body(**changes):
    base = {"session_id": "s-1", "topic_id": TOPIC, "learner_output": "3/4 : 2/5 = 15/8",
            "result": "pass", "stage": "recall", "support_used": []}
    base.update(changes)
    return {k: v for k, v in base.items() if v is not None}


@pytest.fixture
def hub(tmp_path, monkeypatch):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    config = tmp_path / "hub-config.json"
    config.write_text(json.dumps({"protocol_root": str(ROOT / "learning-protocol"),
                                  "state_root": str(tmp_path / "state")}), encoding="utf-8")
    before = set(sys.modules)
    real, _ = service.load_hub(config)
    real.initialize(COURSE, "learner-1")
    yield real
    for name in set(sys.modules) - before:
        if name in STATE_MODULES:
            sys.modules.pop(name, None)


@pytest.mark.parametrize("sent,named", [("correct", "pass"), ("incorrect", "fail"), ("unassessed", "not-scored")])
def test_retired_gui_results_are_refused_with_the_value_to_send(sent, named):
    hub = Mock()
    with pytest.raises(ValueError) as raised:
        server.dispatch(hub, "POST", ROUTE, body(result=sent))
    assert repr(sent) in str(raised.value) and repr(named) in str(raised.value)
    assert hub.mock_calls == []


@pytest.mark.parametrize("changes", [{"result": "maybe"}, {"result": None}, {"result": 1},
                                     {"stage": None}, {"stage": "mastered"}, {"stage": ""}])
def test_unknown_results_and_missing_or_unknown_stages_never_reach_the_protocol(changes):
    hub = Mock()
    with pytest.raises(ValueError):
        server.dispatch(hub, "POST", ROUTE, body(**changes))
    assert hub.mock_calls == []


def test_valid_attempts_keep_the_route_binding_and_reach_the_adapter_with_their_stage():
    hub = Mock()
    with pytest.raises(ValueError):  # a bound field is still refused for a valid result
        server.dispatch(hub, "POST", ROUTE, body(course_id="german"))
    assert hub.mock_calls == []
    server.dispatch(hub, "POST", ROUTE, body(result="partial", stage="explanation"))
    hub.record_attempt.assert_called_once()
    assert hub.record_attempt.call_args.kwargs["stage"] == "explanation"


@pytest.mark.parametrize("result,stage", [("pass", "recall"), ("fail", "guided-execution"),
                                          ("not-scored", "recognition")])
def test_mapped_results_are_stored_with_their_real_stage(hub, result, stage):
    session = server.dispatch(hub, "POST", f"/api/courses/{COURSE}/resume", {"mode": "practice", "topic_id": TOPIC})
    stored = server.dispatch(hub, "POST", ROUTE, body(session_id=session["session_id"], result=result, stage=stage))
    assert stored["status"] == "stored-as-proposal"
    attempt = stored["attempt"]
    assert (attempt["result"], attempt["stage"], attempt["confirmed"]) == (result, stage, False)
    saved = hub.resume(COURSE)["progress"]["attempts"]
    assert [(a["id"], a["result"], a["stage"]) for a in saved] == [(attempt["id"], result, stage)]


def test_a_guided_pass_is_not_recorded_as_independent_evidence(hub):
    session = server.dispatch(hub, "POST", f"/api/courses/{COURSE}/resume", {"mode": "practice", "topic_id": TOPIC})
    stored = server.dispatch(hub, "POST", ROUTE, body(session_id=session["session_id"], stage="guided-execution"))
    server.dispatch(hub, "POST", f"{ROUTE}/{stored['attempt']['id']}/confirm", {})
    evidence = hub.resume(COURSE)["progress"]["evidence"]
    assert len(evidence) == 1 and evidence[0]["independent"] is False and evidence[0]["mastery_certified"] is False
