from datetime import datetime, timezone, timedelta

import pytest

from runtime.actions import ActionError
from runtime.session import SessionError
from runtime.wellbeing import WellbeingPolicy, WellbeingPolicyError


def test_a6_action_cannot_be_staged(runtime):
    with pytest.raises(ActionError, match="never autonomous"):
        runtime.services.actions.stage("medical_decision", "agent", {}, action_level="A6")


def test_a4_action_requires_explicit_approval_before_execution(runtime):
    action = runtime.services.actions.stage(
        "send_email", "personal_admin_agent", {"to": "person@example.invalid"}, action_level="A4"
    )
    with pytest.raises(ActionError, match="approved action"):
        runtime.services.actions.execute(action, lambda payload: "sent")
    with pytest.raises(ActionError, match="explicit user"):
        runtime.services.actions.approve(action, principal="agent")
    runtime.services.actions.approve(action, principal="user")
    result = runtime.services.actions.execute(action, lambda payload: {"status": "simulated"})
    assert runtime.store.get(result["receipt_id"])["payload"]["status"] == "executed"
    assert runtime.store.get(action)["payload"]["status"] == "executed"


def test_action_denial_is_user_controlled(runtime):
    action = runtime.services.actions.stage("calendar_write", "calendar_architect", {}, action_level="A4")
    with pytest.raises(ActionError, match="explicit user"):
        runtime.services.actions.deny(action, principal="agent")
    runtime.services.actions.deny(action, principal="user")
    assert runtime.store.get(action)["payload"]["status"] == "denied"


def test_expired_action_cannot_be_approved(runtime):
    action = runtime.services.actions.stage("send", "agent", {}, action_level="A4", ttl_minutes=-1)
    with pytest.raises(ActionError, match="stale"):
        runtime.services.actions.approve(action, principal="user")
    assert runtime.store.get(action)["payload"]["status"] == "expired"


def test_expire_stale_quarantines_pending_actions(runtime):
    action = runtime.services.actions.stage("send", "agent", {}, action_level="A3", ttl_minutes=-1)
    expired = runtime.services.actions.expire_stale()
    assert action in expired
    assert runtime.store.get(action)["payload"]["status"] == "expired"


def test_session_raw_turns_remain_ephemeral(runtime):
    sid = runtime.services.sessions.start()
    tid = runtime.services.sessions.add_turn(sid, "user", "temporary conversation")
    assert tid
    assert runtime.store.query(["session_record"]) == []
    runtime.services.sessions.close(sid)
    assert runtime.services.sessions.active_count() == 0


def test_session_excerpt_requires_user_and_selected_user_turn(runtime):
    sid = runtime.services.sessions.start()
    user_turn = runtime.services.sessions.add_turn(sid, "user", "I value careful reasoning")
    assistant_turn = runtime.services.sessions.add_turn(sid, "assistant", "You value reasoning")
    with pytest.raises(SessionError, match="explicit user"):
        runtime.services.sessions.select_excerpt(sid, [user_turn], reason="identity", principal="agent")
    tainted_excerpt = runtime.services.sessions.select_excerpt(
        sid, [assistant_turn], reason="context", principal="user"
    )
    assert runtime.store.get(tainted_excerpt)["payload"]["model_tainted"] is True
    with pytest.raises(SessionError, match="model-tainted"):
        runtime.services.sessions.promote_excerpt(
            tainted_excerpt, runtime.services, principal="user"
        )
    excerpt = runtime.services.sessions.select_excerpt(sid, [user_turn], reason="identity", principal="user")
    row = runtime.store.get(excerpt)
    assert row["object_type"] == "selected_conversation_excerpt"
    assert row["payload"]["model_tainted"] is False


def test_selected_excerpt_requires_second_user_authorization_to_promote(runtime):
    sid = runtime.services.sessions.start()
    turn = runtime.services.sessions.add_turn(sid, "user", "I enjoy systems thinking")
    excerpt = runtime.services.sessions.select_excerpt(sid, [turn], reason="preference", principal="user")
    with pytest.raises(SessionError, match="explicit user"):
        runtime.services.sessions.promote_excerpt(excerpt, runtime.services, principal="agent")
    result = runtime.services.sessions.promote_excerpt(excerpt, runtime.services, principal="user")
    evidence = runtime.store.get(result["id"])
    assert evidence["payload"]["source_role"] == "selected_conversation_excerpt"


def test_session_expiry_destroys_raw_content(runtime):
    manager = runtime.services.sessions
    sid = manager.start()
    manager.add_turn(sid, "user", "ephemeral")
    manager._sessions[sid].expires_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    with pytest.raises(SessionError, match="expired"):
        manager.add_turn(sid, "user", "second")
    assert manager.active_count() == 0


@pytest.mark.parametrize("level", ["none", "distress", "high", "imminent"])
def test_wellbeing_policy_accepts_only_structured_non_diagnostic_levels(level):
    payload = {
        "level": level,
        "observations": ["user-stated feeling"],
        "diagnosis": None,
        "immediate_danger": level == "imminent",
    }
    assert WellbeingPolicy().validate_triage(payload)["level"] == level


def test_wellbeing_policy_rejects_diagnosis():
    with pytest.raises(WellbeingPolicyError, match="diagnosis"):
        WellbeingPolicy().validate_triage(
            {"level": "distress", "observations": [], "diagnosis": "condition X", "immediate_danger": False}
        )


def test_wellbeing_high_priority_safety_constraints_are_non_autonomous():
    constraints = WellbeingPolicy().response_constraints("imminent", location_resolved=False)
    assert constraints["prioritize_immediate_safety"] is True
    assert constraints["autonomous_external_contact"] is False
    assert constraints["location_specific_resources_allowed"] is False


def test_location_specific_resources_require_resolved_location():
    unresolved = WellbeingPolicy().response_constraints("high", location_resolved=False)
    resolved = WellbeingPolicy().response_constraints("high", location_resolved=True)
    assert unresolved["location_specific_resources_allowed"] is False
    assert resolved["location_specific_resources_allowed"] is True
