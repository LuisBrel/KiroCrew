from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import json
import subprocess
from types import SimpleNamespace
from unittest import mock

from backend.core import PanelError
from backend.radar import Radar
from backend.youtube_transactions import YouTubeTransactions
from backend import youtube_ego
from backend.panel import Panel


@pytest.fixture
def ledger():
    with TemporaryDirectory() as tmp:
        yield YouTubeTransactions(Radar(Path(tmp)))


def subscription():
    return {"action": "subscribe", "account": "@example", "target": "UC" + "A" * 22, "target_label": "Example Channel",
            "current": "Subscribe", "proposed": "Subscribed"}


def move_intent():
    source = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk", "12345678901"]}
    destination = {"title": "Destination", "privacy": "private", "video_ids": ["lmnopqrstuv"]}
    before = {"source_id": "PL1234", "source_label": "Source", "source": source,
              "destination": destination, "video_id": "abcdefghijk"}
    after = {**before, "source": {**source, "video_ids": ["12345678901"]},
             "destination": {**destination, "video_ids": ["lmnopqrstuv", "abcdefghijk"]}}
    return {"action": "playlist_move", "account": "@example", "target": "PL5678",
            "target_label": "Destination", "current": before, "proposed": after}


def test_move_validation_binds_both_exact_playlist_transitions(ledger):
    intent = move_intent()
    assert ledger.prepare(intent)["intent"] == intent
    for invalid in (
        {**intent, "proposed": {**intent["proposed"], "source": intent["current"]["source"]}},
        {**intent, "proposed": {**intent["proposed"], "destination": intent["current"]["destination"]}},
        {**intent, "current": {**intent["current"], "source_id": intent["target"]}},
    ):
        with pytest.raises(PanelError):
            ledger.prepare(invalid)


def test_move_checks_destination_and_checkpoints_before_source_removal(ledger):
    intent = move_intent()
    before, after = intent["current"], intent["proposed"]
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": before["destination"]}
    copied = {**dst, "state": after["destination"]}
    events = []
    def read(url, kind, **kw):
        events.append(("read", url))
        return reads.pop(0)
    def worker(argv, **kw):
        child = json.loads(kw["input"])
        events.append(("write", child["action"]))
        if child["action"] == "playlist_remove":
            assert ledger.radar._read()["youtube"]["execution_transactions"][-1]["phase"] == "copied"
        return SimpleNamespace(returncode=0, stdout=json.dumps({"ok": True, "dispatch_attempted": True,
            "observed": {"account": child["account"], "target": child["target"], "state": child["proposed"]}}))
    reads = [src, dst, src, copied, copied, copied]
    row = ledger.prepare(intent)
    with mock.patch.object(youtube_ego, "_route", side_effect=lambda action, args, root: (args["playlist_id"], "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=read), \
            mock.patch("backend.panel.subprocess.run", side_effect=worker):
        result = Panel(ledger.radar.root).radar_youtube_native_apply(row["id"], row["digest"])
    assert result["status"] == "verified" and not reads
    assert events == [("read", "PL1234"), ("read", "PL5678"), ("write", "playlist_add"),
                      ("read", "PL1234"), ("read", "PL5678"), ("read", "PL5678"),
                      ("write", "playlist_remove"), ("read", "PL5678")]


def test_move_pre_dispatch_failure_after_copy_can_resume_without_copying_again(ledger):
    intent = move_intent()
    before, after = intent["current"], intent["proposed"]
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": before["destination"]}
    copied = {**dst, "state": after["destination"]}
    row = ledger.prepare(intent)
    reads = [src, dst, src, copied, copied]
    writes = []
    def worker(argv, **kw):
        child = json.loads(kw["input"]); writes.append(child["action"])
        if child["action"] == "playlist_remove":
            return SimpleNamespace(returncode=2, stdout=json.dumps({"ok": False, "dispatch_attempted": False}))
        return SimpleNamespace(returncode=0, stdout=json.dumps({"ok": True, "observed": {
            "account": child["account"], "target": child["target"], "state": child["proposed"]}}))
    with mock.patch.object(youtube_ego, "_route", side_effect=lambda action, args, root: (args["playlist_id"], "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=lambda *a, **kw: reads.pop(0)), \
            mock.patch("backend.panel.subprocess.run", side_effect=worker):
        assert Panel(ledger.radar.root).radar_youtube_native_apply(row["id"], row["digest"])["status"] == "partial"
        assert writes == ["playlist_add", "playlist_remove"]
        with pytest.raises(PanelError) as replay:
            Panel(ledger.radar.root).radar_youtube_native_apply(row["id"], row["digest"])
        assert replay.value.code == "youtube_intent_used"
        with pytest.raises(PanelError):
            other = ledger.prepare(subscription()); ledger.claim(other["id"], other["digest"])
        reads.extend([src, copied, copied, copied]); writes.clear()
        def resume_worker(argv, **kw):
            child = json.loads(kw["input"]); writes.append(child["action"])
            return SimpleNamespace(returncode=0, stdout=json.dumps({"ok": True, "observed": {
                "account": child["account"], "target": child["target"], "state": child["proposed"]}}))
        with mock.patch("backend.panel.subprocess.run", side_effect=resume_worker):
            assert Panel(ledger.radar.root).radar_youtube_native_continue(row["id"], row["digest"])["status"] == "verified"
        assert writes == ["playlist_remove"]


def test_move_never_removes_source_if_destination_changes_after_copy(ledger):
    intent = move_intent(); before, after = intent["current"], intent["proposed"]
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": before["destination"]}
    copied = {**dst, "state": after["destination"]}
    reads = [src, dst, src, copied, dst]
    writes = []
    def worker(argv, **kw):
        child = json.loads(kw["input"]); writes.append(child["action"])
        return SimpleNamespace(returncode=0, stdout=json.dumps({"ok": True, "observed": {
            "account": child["account"], "target": child["target"], "state": child["proposed"]}}))
    row = ledger.prepare(intent)
    with mock.patch.object(youtube_ego, "_route", side_effect=lambda action, args, root: (args["playlist_id"], "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=lambda *a, **kw: reads.pop(0)), \
            mock.patch("backend.panel.subprocess.run", side_effect=worker):
        result = Panel(ledger.radar.root).radar_youtube_native_apply(row["id"], row["digest"])
    assert result["status"] == "uncertain" and result["reason"] == "destination_changed"
    assert writes == ["playlist_add"]


@pytest.mark.parametrize("changed", ["source", "destination"])
def test_resume_refuses_a_changed_playlist_without_dispatching(ledger, changed):
    intent = move_intent(); before, after = intent["current"], intent["proposed"]
    row = ledger.prepare(intent)
    claim = ledger.claim(row["id"], row["digest"])
    ledger.checkpoint_move_copy(row["id"], claim["claim"], {"account": "@example", "target": "PL5678",
        "state": {**before, "destination": after["destination"]}})
    ledger.finish(row["id"], claim["claim"], pre_dispatch_failure=True)
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": after["destination"]}
    if changed == "source":
        src = {**src, "account": "@other"}
    else:
        dst = {**dst, "state": before["destination"]}
    with mock.patch.object(youtube_ego, "_route", side_effect=lambda action, args, root: (args["playlist_id"], "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[src, dst]), \
            mock.patch("backend.panel.subprocess.run") as worker:
        result = Panel(ledger.radar.root).radar_youtube_native_continue(row["id"], row["digest"])
    assert result["status"] == "uncertain" and result["reason"] == "precondition_changed"
    worker.assert_not_called()


def test_move_preview_requires_same_account_and_exact_source():
    intent = move_intent(); before = intent["current"]
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": before["destination"]}
    args = {"source_playlist_id": "PL1234", "destination_playlist_id": "PL5678", "video_id": "abcdefghijk"}
    with mock.patch.object(youtube_ego, "_route", return_value=("url", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[src, dst]):
        assert youtube_ego.native_intent("playlist_move", args) == intent
    with mock.patch.object(youtube_ego, "_route", return_value=("url", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[src, {**dst, "account": "@other"}]):
        with pytest.raises(PanelError):
            youtube_ego.native_intent("playlist_move", args)


def test_interrupted_move_requires_lease_and_settling_before_read_only_recovery(ledger):
    from backend.youtube_leases import move_lease
    intent = move_intent(); before, after = intent["current"], intent["proposed"]
    row = ledger.prepare(intent)
    space = "Personal Crew · YouTube native " + "b" * 16
    with move_lease(ledger.radar, row["id"]):
        ledger.claim(row["id"], row["digest"], operation_space=space, durable_lease=True)
        with pytest.raises(PanelError) as busy:
            Panel(ledger.radar.root).radar_youtube_native_reconcile(row["id"])
        assert busy.value.code == "youtube_execution_busy"
    panel = Panel(ledger.radar.root)
    with pytest.raises(PanelError) as wait:
        panel.radar_youtube_native_reconcile(row["id"])
    assert wait.value.code == "youtube_reconcile_wait"
    def age(doc):
        doc["youtube"]["execution_transactions"][0]["quiescent_since"] = (datetime.now(timezone.utc) - timedelta(seconds=151)).isoformat()
    ledger.radar._mutate(age)
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": after["destination"]}
    with mock.patch.object(youtube_ego, "_route", return_value=("https://www.youtube.com/playlist?list=PL1234", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[src, dst]) as reads, \
            mock.patch("backend.panel.subprocess.run") as mutation:
        result = panel.radar_youtube_native_reconcile(row["id"])
    assert result["status"] == "partial"
    assert all(call.kwargs["guard_space"] == space for call in reads.call_args_list)
    mutation.assert_not_called()
    saved = ledger.radar._read()["youtube"]["execution_transactions"][0]
    assert saved["phase"] == "copied" and saved["last_reconciliation"]["status"] == "partial"
    assert saved["last_reconciliation"]["quiescent_since"]


def test_move_lease_remains_locked_when_a_child_outlives_parent_holder(ledger):
    import sys
    from backend.youtube_leases import move_lease
    row = ledger.prepare(move_intent())
    with move_lease(ledger.radar, row["id"]) as fd:
        child = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.buffer.read(1)"],
                                 stdin=subprocess.PIPE, pass_fds=(fd,))
    try:
        with pytest.raises(PanelError) as busy:
            with move_lease(ledger.radar, row["id"]):
                pass
        assert busy.value.code == "youtube_execution_busy"
    finally:
        child.communicate(input=b"x", timeout=5)
    with move_lease(ledger.radar, row["id"]):
        pass


def test_keep_both_copies_checks_both_lists_and_never_dispatches(ledger):
    intent = move_intent(); before, after = intent["current"], intent["proposed"]
    row = ledger.prepare(intent)
    space = "Personal Crew · YouTube native " + "c" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.checkpoint_move_copy(row["id"], claim["claim"], {"account": "@example", "target": "PL5678",
        "state": {**before, "destination": after["destination"]}})
    ledger.finish(row["id"], claim["claim"], pre_dispatch_failure=True)
    src = {"account": "@example", "label": "Source", "state": before["source"]}
    dst = {"account": "@example", "label": "Destination", "state": after["destination"]}
    panel = Panel(ledger.radar.root)
    with mock.patch.object(youtube_ego, "_route", return_value=("url", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[src, {**dst, "account": "@other"}, src, dst]) as reads, \
            mock.patch("backend.panel.subprocess.run") as mutation:
        with pytest.raises(PanelError) as error:
            panel.radar_youtube_native_keep_copy(row["id"], row["digest"])
        assert error.value.code == "youtube_reconcile_ambiguous"
        assert ledger.radar._read()["youtube"]["execution_transactions"][0]["status"] == "partial"
        assert panel.radar_youtube_native_keep_copy(row["id"], row["digest"])["status"] == "copied_only"
        assert all(call.kwargs["guard_space"] == space for call in reads.call_args_list)
        mutation.assert_not_called()
    other = ledger.prepare(subscription())
    assert ledger.claim(other["id"], other["digest"])["intent"] == subscription()


def test_playlist_remove_requires_one_unique_video_and_preserves_order(ledger):
    before = {"title": "Private list", "privacy": "private", "video_ids": ["abcdefghijk", "lmnopqrstuv", "12345678901"]}
    intent = {"action": "playlist_remove", "account": "@example", "target": "PL1234", "target_label": "Private list",
              "current": before, "proposed": {**before, "video_ids": ["abcdefghijk", "12345678901"]}}
    row = ledger.prepare(intent)
    claim = ledger.claim(row["id"], row["digest"], allowed_actions={"playlist_remove"})
    assert ledger.finish(row["id"], claim["claim"], observed={"account": "@example", "target": "PL1234", "state": intent["proposed"]})["status"] == "verified"
    for bad in (["12345678901", "abcdefghijk"], ["abcdefghijk"], ["abcdefghijk", "abcdefghijk"]):
        with pytest.raises(PanelError):
            ledger.prepare({**intent, "proposed": {**before, "video_ids": bad}})
    with pytest.raises(PanelError):
        ledger.prepare({**intent, "current": {**before, "video_ids": ["abcdefghijk", "abcdefghijk"]}})


def test_last_playlist_item_can_be_removed_but_not_reordered(ledger):
    before = {"title": "Private list", "privacy": "private", "video_ids": ["abcdefghijk"]}
    intent = {"action": "playlist_remove", "account": "@example", "target": "PL1234", "target_label": "Private list",
              "current": before, "proposed": {**before, "video_ids": []}}
    row = ledger.prepare(intent)
    claim = ledger.claim(row["id"], row["digest"], allowed_actions={"playlist_remove"})
    assert ledger.finish(row["id"], claim["claim"], observed={"account": "@example", "target": "PL1234", "state": intent["proposed"]})["status"] == "verified"
    with pytest.raises(PanelError):
        ledger.prepare({**intent, "action": "playlist_move_top"})


def test_playlist_add_binds_one_new_video_to_exact_private_order(ledger):
    before = {"title": "Private list", "privacy": "private", "video_ids": ["abcdefghijk"]}
    intent = {"action": "playlist_add", "account": "@example", "target": "PL1234", "target_label": "Private list",
              "current": before, "proposed": {**before, "video_ids": ["abcdefghijk", "lmnopqrstuv"]}}
    row = ledger.prepare(intent)
    claim = ledger.claim(row["id"], row["digest"], allowed_actions={"playlist_add"})
    assert ledger.finish(row["id"], claim["claim"], observed={"account": "@example", "target": "PL1234", "state": intent["proposed"]})["status"] == "verified"
    for ids in (["lmnopqrstuv", "abcdefghijk"], ["abcdefghijk", "abcdefghijk"], ["abcdefghijk", "lmnopqrstuv", "12345678901"]):
        with pytest.raises(PanelError):
            ledger.prepare({**intent, "proposed": {**before, "video_ids": ids}})
    empty = {**before, "video_ids": []}
    assert ledger.prepare({**intent, "current": empty, "proposed": {**empty, "video_ids": ["lmnopqrstuv"]}})["status"] == "prepared"


def test_playlist_add_preview_refuses_existing_video():
    state = {"title": "Private list", "privacy": "private", "video_ids": ["abcdefghijk"]}
    with mock.patch.object(youtube_ego, "native_observation", return_value={"account": "@example", "label": "Private list", "state": state}):
        intent = youtube_ego.native_intent("playlist_add", {"playlist_id": "PL1234", "video_id": "lmnopqrstuv"})
        assert intent["proposed"]["video_ids"] == ["abcdefghijk", "lmnopqrstuv"]
        with pytest.raises(PanelError):
            youtube_ego.native_intent("playlist_add", {"playlist_id": "PL1234", "video_id": "abcdefghijk"})


def test_playlist_copy_preview_binds_both_accounts_and_exact_source(ledger):
    src = {"account": "@example", "label": "Source", "state": {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}}
    dst = {"account": "@example", "label": "Destination", "state": {"title": "Destination", "privacy": "private", "video_ids": ["lmnopqrstuv"]}}
    args = {"source_playlist_id": "PL1234", "destination_playlist_id": "PL5678", "video_id": "abcdefghijk"}
    with mock.patch.object(youtube_ego, "native_observation", side_effect=[src, dst]):
        intent = youtube_ego.native_intent("playlist_copy", args)
    assert intent["current"]["source"] == src["state"]
    assert intent["proposed"]["destination"]["video_ids"] == ["lmnopqrstuv", "abcdefghijk"]
    assert ledger.prepare(intent)["status"] == "prepared"
    with mock.patch.object(youtube_ego, "native_observation", side_effect=[src, {**dst, "account": "@other"}]):
        with pytest.raises(PanelError):
            youtube_ego.native_intent("playlist_copy", args)
    with pytest.raises(PanelError):
        ledger.prepare({**intent, "proposed": {**intent["proposed"], "source": {**src["state"], "video_ids": []}}})


def test_playlist_remove_preview_uses_browser_inventory_and_rejects_missing_video():
    observed = {"account": "@example", "label": "Private list", "state": {"title": "Private list", "privacy": "private", "video_ids": ["abcdefghijk", "lmnopqrstuv"]}}
    with mock.patch.object(youtube_ego, "native_observation", return_value=observed):
        intent = youtube_ego.native_intent("playlist_remove", {"playlist_id": "PL1234", "video_id": "lmnopqrstuv"})
        assert intent["proposed"]["video_ids"] == ["abcdefghijk"]
        with pytest.raises(PanelError):
            youtube_ego.native_intent("playlist_remove", {"playlist_id": "PL1234", "video_id": "12345678901"})


def test_playlist_reorder_preview_binds_one_exact_video_and_direction(ledger):
    before = {"title": "Private list", "privacy": "private", "video_ids": ["abcdefghijk", "lmnopqrstuv", "12345678901"]}
    observed = {"account": "@example", "label": "Private list", "state": before}
    with mock.patch.object(youtube_ego, "native_observation", return_value=observed):
        top = youtube_ego.native_intent("playlist_reorder", {"playlist_id": "PL1234", "video_id": "lmnopqrstuv", "position": "top"})
        bottom = youtube_ego.native_intent("playlist_reorder", {"playlist_id": "PL1234", "video_id": "lmnopqrstuv", "position": "bottom"})
        assert top["action"] == "playlist_move_top" and top["proposed"]["video_ids"] == ["lmnopqrstuv", "abcdefghijk", "12345678901"]
        assert bottom["action"] == "playlist_move_bottom" and bottom["proposed"]["video_ids"] == ["abcdefghijk", "12345678901", "lmnopqrstuv"]
        with pytest.raises(PanelError):
            youtube_ego.native_intent("playlist_reorder", {"playlist_id": "PL1234", "video_id": "abcdefghijk", "position": "top"})
        with pytest.raises(PanelError):
            youtube_ego.native_intent("playlist_reorder", {"playlist_id": "PL1234", "video_id": "abcdefghijk", "position": 1})
    ledger.prepare(top)
    with pytest.raises(PanelError):
        ledger.prepare({**top, "proposed": {**before, "video_ids": ["12345678901", "lmnopqrstuv", "abcdefghijk"]}})


def test_one_use_confirmation_and_exact_readback(ledger):
    prepared = ledger.prepare(subscription())
    claim = ledger.claim(prepared["id"], prepared["digest"])
    with pytest.raises(PanelError):
        ledger.claim(prepared["id"], prepared["digest"])
    result = ledger.finish(prepared["id"], claim["claim"], observed={"account": "@example",
        "target": "UC" + "A" * 22, "state": "Subscribed"})
    assert result["status"] == "verified"
    with pytest.raises(PanelError):
        ledger.finish(prepared["id"], claim["claim"], observed={})


def test_changed_or_missing_readback_is_uncertain_and_cannot_be_replayed(ledger):
    prepared = ledger.prepare(subscription())
    claim = ledger.claim(prepared["id"], prepared["digest"])
    result = ledger.finish(prepared["id"], claim["claim"], observed={"account": "@wrong",
        "target": "UC" + "A" * 22, "state": "Subscribed"})
    assert result["status"] == "uncertain"
    with pytest.raises(PanelError):
        ledger.claim(prepared["id"], prepared["digest"])


def test_expiry_and_changed_confirmation_stop_before_claim(ledger):
    now = datetime.now(timezone.utc)
    prepared = ledger.prepare(subscription(), now=now)
    for digest, moment in (("0" * 64, now), (prepared["digest"], now + timedelta(minutes=5))):
        with pytest.raises(PanelError) as error:
            ledger.claim(prepared["id"], digest, now=moment)
        assert error.value.code == "youtube_intent_stale"
    assert ledger.claim(prepared["id"], prepared["digest"], now=now)["intent"] == subscription()


def test_concurrent_claims_allow_only_one_worker(ledger):
    prepared = ledger.prepare(subscription())
    def attempt(_):
        try:
            return ledger.claim(prepared["id"], prepared["digest"])["claim"]
        except PanelError:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(bool(x) for x in pool.map(attempt, range(8))) == 1


def test_lost_worker_remains_executing_not_retried(ledger):
    prepared = ledger.prepare(subscription())
    ledger.claim(prepared["id"], prepared["digest"])
    with pytest.raises(PanelError):
        ledger.claim(prepared["id"], prepared["digest"])
    assert ledger.radar._read()["youtube"]["execution_transactions"][0]["status"] == "executing"


def test_distinct_actions_do_not_interleave_in_same_browser_profile(ledger):
    first, second = ledger.prepare(subscription()), ledger.prepare(subscription())
    claim = ledger.claim(first["id"], first["digest"])
    with pytest.raises(PanelError) as error:
        ledger.claim(second["id"], second["digest"])
    assert error.value.code == "youtube_execution_busy"
    ledger.finish(first["id"], claim["claim"], observed={"account": "@example",
        "target": "UC" + "A" * 22, "state": "Subscribed"})
    assert ledger.claim(second["id"], second["digest"])["id"] == second["id"]


def test_uncertain_outcome_blocks_other_writes(ledger):
    first, second = ledger.prepare(subscription()), ledger.prepare(subscription())
    claim = ledger.claim(first["id"], first["digest"])
    assert ledger.finish(first["id"], claim["claim"], observed=None)["status"] == "uncertain"
    with pytest.raises(PanelError) as error:
        ledger.claim(second["id"], second["digest"])
    assert error.value.code == "youtube_execution_busy"


def test_reconciliation_waits_and_releases_only_on_exact_readback(ledger):
    row = ledger.prepare(subscription())
    space = "Personal Crew · YouTube native " + "a" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.finish(row["id"], claim["claim"], observed=None)
    with pytest.raises(PanelError) as error:
        ledger.reconciliation_candidate(row["id"])
    assert error.value.code == "youtube_reconcile_wait"
    future = datetime.now(timezone.utc) + timedelta(seconds=151)
    candidate = ledger.reconciliation_candidate(row["id"], now=future)
    with pytest.raises(PanelError):
        ledger.resolve_reconciliation(candidate, {"account": "@wrong", "target": "UC" + "A" * 22, "state": "Subscribed"})
    result = ledger.resolve_reconciliation(candidate, {"account": "@example", "target": "UC" + "A" * 22, "state": "Subscribe"})
    assert result["status"] == "not_applied"
    with pytest.raises(PanelError):
        ledger.resolve_reconciliation(candidate, {"account": "@example", "target": "UC" + "A" * 22, "state": "Subscribed"})


def test_reconciliation_refuses_old_unknown_space_and_running_worker(ledger):
    row = ledger.prepare(subscription())
    claim = ledger.claim(row["id"], row["digest"])
    with pytest.raises(PanelError):
        ledger.reconciliation_candidate(row["id"], now=datetime.now(timezone.utc) + timedelta(hours=1))
    ledger.finish(row["id"], claim["claim"], observed=None)
    with pytest.raises(PanelError) as error:
        ledger.reconciliation_candidate(row["id"], now=datetime.now(timezone.utc) + timedelta(hours=1))
    assert error.value.code == "youtube_reconcile_unavailable"


def test_unresolved_review_list_does_not_expose_claim_or_digest(ledger):
    row = ledger.prepare(subscription())
    space = "Personal Crew · YouTube native " + "a" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.finish(row["id"], claim["claim"], observed=None)
    channels = SimpleNamespace(path=ledger.radar.root / "channels.json", _read=lambda **_: ({"channels": []}, False))
    visible = ledger.radar.youtube(channels)["native_transactions"]
    assert len(visible) == 1 and visible[0]["status"] == "uncertain"
    assert visible[0]["target_label"] == "Example Channel" and visible[0]["recoverable"] is True
    assert "claim_hash" not in visible[0] and "digest" not in visible[0] and "operation_space" not in visible[0]


def test_playlist_rename_requires_private_exact_state_and_rejects_unknown_actions(ledger):
    intent = {"action": "playlist_rename", "account": "@example", "target": "PL1234", "target_label": "Old",
              "current": {"title": "Old", "privacy": "private"},
              "proposed": {"title": "New", "privacy": "private"}}
    row = ledger.prepare(intent)
    claim = ledger.claim(row["id"], row["digest"])
    assert ledger.finish(row["id"], claim["claim"], observed={"account": "@example",
        "target": "PL1234", "state": intent["proposed"]})["status"] == "verified"
    for invalid in ({**intent, "action": "playlist_delete"},
                    {**intent, "proposed": {"title": "New", "privacy": "public"}},
                    {**intent, "target": "PL1234&other"}):
        with pytest.raises(PanelError):
            ledger.prepare(invalid)


def test_native_preview_binds_browser_account_target_and_state():
    root = Path(__file__).resolve().parents[1]
    target = "UC" + "A" * 22
    url = "https://www.youtube.com/channel/" + target + "/videos"
    receipt = {"ok": True, "verified": True, "url": url,
               "observation": {"account": "@owner", "label": "Example", "state": "Subscribe"}}
    with mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(receipt))):
        intent = youtube_ego.native_intent("subscribe", {"channel": target}, root=root)
    assert intent == {"action": "subscribe", "account": "@owner", "target": target,
                      "target_label": "Example", "current": "Subscribe", "proposed": "Subscribed"}
    receipt["url"] = "https://www.youtube.com/@different/videos"
    with mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(receipt))):
        with pytest.raises(PanelError):
            youtube_ego.native_intent("subscribe", {"channel": target}, root=root)


def test_native_preview_rejects_unverified_and_unsupported_changes():
    root = Path(__file__).resolve().parents[1]
    for action, args in (("playlist_delete", {"playlist_id": "PL123"}),
                         ("playlist_update", {"playlist_id": "PL123", "title": "New", "privacy": "public"})):
        with pytest.raises(PanelError):
            youtube_ego.native_intent(action, args, root=root)


def test_panel_applies_once_and_preserves_uncertain_results(ledger):
    row = ledger.prepare(subscription())
    panel = Panel(ledger.radar.root)
    receipt = {"ok": True, "dispatch_attempted": True, "observed": {"account": "@example",
               "target": "UC" + "A" * 22, "state": "Subscribed"}}
    with mock.patch.object(youtube_ego, "_channel_url", return_value="https://www.youtube.com/channel/" + "UC" + "A" * 22 + "/videos"), \
            mock.patch("backend.panel.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(receipt))):
        assert panel.radar_youtube_native_apply(row["id"], row["digest"])["status"] == "verified"
        with pytest.raises(PanelError):
            panel.radar_youtube_native_apply(row["id"], row["digest"])
    row = ledger.prepare(subscription())
    with mock.patch.object(youtube_ego, "_channel_url", return_value="https://www.youtube.com/@example/videos"), \
            mock.patch("backend.panel.subprocess.run", side_effect=subprocess.TimeoutExpired("fixture", 1)):
        # A timeout after dispatch cannot be safely retried.
        assert panel.radar_youtube_native_apply(row["id"], row["digest"])["status"] == "uncertain"
    assert ledger.radar._read()["youtube"]["execution_transactions"][-1]["status"] == "uncertain"


def test_copy_rechecks_source_before_and_after_destination_write(ledger):
    source_state = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}
    destination = {"title": "Destination", "privacy": "private", "video_ids": ["lmnopqrstuv"]}
    before = {"source_id": "PL1234", "source_label": "Source", "source": source_state,
              "destination": destination, "video_id": "abcdefghijk"}
    after = {**before, "destination": {**destination, "video_ids": ["lmnopqrstuv", "abcdefghijk"]}}
    intent = {"action": "playlist_copy", "account": "@example", "target": "PL5678", "target_label": "Destination", "current": before, "proposed": after}
    observed_source = {"account": "@example", "label": "Source", "state": source_state}
    child = {"ok": True, "dispatch_attempted": True, "observed": {"account": "@example", "target": "PL5678", "state": after["destination"]}}
    panel = Panel(ledger.radar.root)
    row = ledger.prepare(intent)
    with mock.patch.object(youtube_ego, "_route", return_value=("https://www.youtube.com/playlist?list=PL1234", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[observed_source, observed_source]), \
            mock.patch("backend.panel.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(child))) as worker:
        assert panel.radar_youtube_native_apply(row["id"], row["digest"])["status"] == "verified"
        assert json.loads(worker.call_args.kwargs["input"])["action"] == "playlist_add"
    row = ledger.prepare(intent)
    with mock.patch.object(youtube_ego, "_route", return_value=("https://www.youtube.com/playlist?list=PL1234", "")), \
            mock.patch.object(youtube_ego, "native_observation", return_value={**observed_source, "account": "@other"}), \
            mock.patch("backend.panel.subprocess.run") as worker:
        assert panel.radar_youtube_native_apply(row["id"], row["digest"])["status"] == "aborted"
        worker.assert_not_called()
    row = ledger.prepare(intent)
    with mock.patch.object(youtube_ego, "_route", return_value=("https://www.youtube.com/playlist?list=PL1234", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[observed_source, {**observed_source, "account": "@other"}]), \
            mock.patch("backend.panel.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(child))):
        assert panel.radar_youtube_native_apply(row["id"], row["digest"])["status"] == "uncertain"


@pytest.mark.parametrize("outcome", ["unchanged", "copied", "source_changed", "wrong_account"])
def test_copy_reconciliation_requires_exact_both_playlist_readbacks(ledger, outcome):
    source = {"title": "Source", "privacy": "private", "video_ids": ["abcdefghijk"]}
    destination = {"title": "Destination", "privacy": "private", "video_ids": ["lmnopqrstuv"]}
    before = {"source_id": "PL1234", "source_label": "Source", "source": source,
              "destination": destination, "video_id": "abcdefghijk"}
    after = {**before, "destination": {**destination, "video_ids": ["lmnopqrstuv", "abcdefghijk"]}}
    intent = {"action": "playlist_copy", "account": "@example", "target": "PL5678",
              "target_label": "Destination", "current": before, "proposed": after}
    row = ledger.prepare(intent)
    space = "Personal Crew · YouTube native " + "a" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.finish(row["id"], claim["claim"])
    def age(doc):
        doc["youtube"]["execution_transactions"][0]["finished_at"] = (datetime.now(timezone.utc) - timedelta(minutes=3)).isoformat()
    ledger.radar._mutate(age)
    src = {"account": "@example", "label": "Source", "state": source}
    dst = {"account": "@example", "label": "Destination", "state": destination}
    if outcome == "copied":
        dst["state"] = after["destination"]
    elif outcome == "source_changed":
        src["state"] = {**source, "video_ids": []}
    elif outcome == "wrong_account":
        dst["account"] = "@other"
    panel = Panel(ledger.radar.root)
    with mock.patch.object(youtube_ego, "_route", return_value=("https://www.youtube.com/playlist?list=PL1234", "")), \
            mock.patch.object(youtube_ego, "native_observation", side_effect=[src, dst]) as reads, \
            mock.patch("backend.panel.subprocess.run") as mutation:
        if outcome in {"source_changed", "wrong_account"}:
            with pytest.raises(PanelError) as error:
                panel.radar_youtube_native_reconcile(row["id"])
            assert error.value.code == "youtube_reconcile_ambiguous"
            assert ledger.radar._read()["youtube"]["execution_transactions"][0]["status"] == "uncertain"
        else:
            result = panel.radar_youtube_native_reconcile(row["id"])
            assert result["status"] == ("verified" if outcome == "copied" else "not_applied")
        assert reads.call_count == 2
        assert all(call.kwargs["guard_space"] == space for call in reads.call_args_list)
        mutation.assert_not_called()


def test_route_construction_failure_releases_pre_dispatch_claim(ledger):
    row = ledger.prepare(subscription())
    panel = Panel(ledger.radar.root)
    with mock.patch.object(youtube_ego, "_channel_url", side_effect=PanelError("youtube_unavailable", "missing", 503)):
        with pytest.raises(PanelError):
            panel.radar_youtube_native_apply(row["id"], row["digest"])
    assert ledger.radar._read()["youtube"]["execution_transactions"][-1]["status"] == "aborted"
    next_row = ledger.prepare(subscription())
    assert ledger.claim(next_row["id"], next_row["digest"])["intent"] == subscription()


def test_panel_reconciliation_reads_current_state_and_never_repeats_write(ledger):
    row = ledger.prepare(subscription())
    space = "Personal Crew · YouTube native " + "a" * 16
    claim = ledger.claim(row["id"], row["digest"], operation_space=space)
    ledger.finish(row["id"], claim["claim"], observed=None)
    def age(doc):
        doc["youtube"]["execution_transactions"][0]["finished_at"] = (datetime.now(timezone.utc) - timedelta(minutes=3)).isoformat()
    ledger.radar._mutate(age)
    panel = Panel(ledger.radar.root)
    with mock.patch.object(youtube_ego, "_channel_url", return_value="https://www.youtube.com/@example/videos"), \
            mock.patch.object(youtube_ego, "native_observation", return_value={"account": "@example", "label": "Example Channel", "state": "Subscribed"}) as read, \
            mock.patch("backend.panel.subprocess.run") as mutation:
        result = panel.radar_youtube_native_reconcile(row["id"])
    assert result["status"] == "verified"
    assert read.call_args.kwargs["guard_space"] == space
    mutation.assert_not_called()
