"""R31 P10: the asset write routes and the publish routes (draft, drafts, confirm, upload).

Every write route is signed, one-shot and gated (501 after auth on a host without the POSIX
features, so on this PC), and reaches its engine helper through the session runner. The
upload route is OFF unless the app's data/config.json says exactly
``"youtube_upload_enabled": true``; when on, every post needs a fresh one-shot
confirmation tied to the exact draft sha256. Every helper and process is faked: nothing
starts, nothing is posted.
"""
from __future__ import annotations

import json
import re

import pytest

from test_studio_storyboard_routes import (  # noqa: F401  the fixtures and helpers of the R29 route tests
    _call,
    _environment,
    _forbid_helpers,
    _record_helper,
    backend,
)
from studio_support import APP  # noqa: E402
from test_studio_app import UNAVAILABLE, fetch, forbid_work, serve, studio, without_posix  # noqa: F401

DRAFT_ID = "a" * 32
SHA = "b" * 64
ASSET = {"schema_version": 1, "id": "harbour", "kind": "location", "name": "Harbour", "agents_may_reuse": False,
         "files": [{"path": "workspace/assets/harbour.png", "sha256": "c" * 64, "bytes": 10, "media_type": "image"}]}
DRAFT = {"run_id": "run-0001", "platform": "youtube", "title": 0, "thumbnail": 1,
         "video": {"path": "workspace/runs/run-0001/final.mp4", "sha256": "d" * 64}, "thumbnail_file": None,
         "captions": [], "facts": {}, "editorial": {}, "template": "r3-documentary-history", "voice": None,
         "rights": {"models": [], "music": [], "assets": [], "stock": []}, "completion": None}
OFF = {"error": "publish_off",
       "detail": "YouTube upload is off. Turning it on is Luis's decision: set \"youtube_upload_enabled\": true in "
                 "the app's data/config.json; each post then needs its own confirmation of the exact draft sha256."}
NEW_WRITES = (("/studio/assets/create", {"asset": ASSET}), ("/studio/assets/reuse", {"asset": "harbour",
                                                                                     "agents_may_reuse": True}),
              ("/studio/publish/draft", DRAFT), ("/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA}),
              ("/studio/publish/upload", {"draft_id": DRAFT_ID, "draft_sha256": SHA, "confirmation": "e" * 32}))


@pytest.fixture
def setting(backend, monkeypatch, tmp_path):
    """Point the backend's data folder at tmp_path; return a writer for its config.json."""
    monkeypatch.setattr(backend, "DATA_DIR", tmp_path)
    backend._CONFIRMATIONS.clear()

    def write(value):
        (tmp_path / "config.json").write_text(json.dumps(value), encoding="utf-8")

    return write


@pytest.mark.parametrize("route,payload", NEW_WRITES)
def test_unsigned_new_writes_are_401_and_reach_no_helper(backend, monkeypatch, route, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", "/api" + route, payload, signed=False) == (401, {"error": "invalid proxy signature"})
    assert calls == []


def test_unsigned_drafts_read_is_401(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", "/api/studio/publish/drafts", signed=False) == (
        401, {"error": "invalid proxy signature"})
    assert calls == []


# --------------------------------------------------------------------------- assets


def test_asset_create_and_reuse_reach_their_helpers_through_the_runner(backend, monkeypatch):
    calls = _record_helper(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/assets/create", {"asset": ASSET}) == (200, {"ok": "asset-create"})
    reuse = {"asset": "harbour", "agents_may_reuse": True}
    assert _call(backend, "POST", "/api/studio/assets/reuse", reuse) == (200, {"ok": "asset-reuse"})
    assert calls == [("asset-create", {"asset": ASSET}, True), ("asset-reuse", reuse, True)]


@pytest.mark.parametrize("route,payload", [
    ("/studio/assets/create", {}),
    ("/studio/assets/create", {"asset": ASSET, "extra": 1}),
    ("/studio/assets/create", {"asset": [ASSET]}),
    ("/studio/assets/reuse", {"asset": "harbour"}),
    ("/studio/assets/reuse", {"asset": "harbour", "agents_may_reuse": "yes"}),
    ("/studio/assets/reuse", {"asset": "../harbour", "agents_may_reuse": True}),
])
def test_bad_asset_writes_are_400_before_any_helper(backend, monkeypatch, route, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", "/api" + route, payload)
    assert status == 400 and body["error"] == "invalid_request"
    assert calls == []


def test_the_engines_character_refusal_reaches_the_caller_with_its_exact_message(backend, monkeypatch):
    detail = ("asset-create refuses character assets: a character asset is created as a configs/assets file with "
              "its consent record by Luis (recording consent is his act, plan M82)")

    def helper(action, payload, *, via_runner=False):
        raise backend._structured_helper_error({"error": "consent_is_luis_act", "status": 403, "detail": detail})

    monkeypatch.setattr(backend, "invoke_helper", helper)
    assert _call(backend, "POST", "/api/studio/assets/create", {"asset": {**ASSET, "kind": "character"}}) == (
        409, {"error": "consent_is_luis_act", "detail": detail})


# --------------------------------------------------------------------------- drafts


def test_the_draft_build_reaches_its_helper_through_the_runner(backend, monkeypatch):
    calls = _record_helper(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/publish/draft", DRAFT) == (200, {"ok": "publish-draft"})
    assert calls == [("publish-draft", DRAFT, True)]


@pytest.mark.parametrize("payload", [{k: v for k, v in DRAFT.items() if k != "completion"}, {**DRAFT, "post": True}])
def test_a_draft_build_needs_exactly_its_fields(backend, monkeypatch, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/publish/draft", payload) == (400, {
        "error": "invalid_request",
        "detail": "publish draft takes exactly run_id, platform, title, thumbnail, video, thumbnail_file, captions, "
                  "facts, editorial, template, voice, rights and completion"})
    assert calls == []


def test_the_drafts_read_lists_or_reads_one_and_says_whether_upload_is_on(backend, monkeypatch, setting):
    calls = _record_helper(backend, monkeypatch, {"drafts": []})
    assert _call(backend, "GET", "/api/studio/publish/drafts") == (200, {"drafts": [], "upload_enabled": False})
    setting({"youtube_upload_enabled": True})
    assert _call(backend, "GET", f"/api/studio/publish/drafts?draft_id={DRAFT_ID}") == (
        200, {"drafts": [], "upload_enabled": True})
    assert calls == [("publish-draft-list", {}, False), ("publish-draft-list", {"draft_id": DRAFT_ID}, False)]


@pytest.mark.parametrize("query", ["?draft_id=xyz", "?draft_id=", "?run=1", f"?draft_id={DRAFT_ID}&draft_id={DRAFT_ID}"])
def test_a_bad_drafts_query_is_400(backend, monkeypatch, query):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", "/api/studio/publish/drafts" + query) == (400, {
        "error": "invalid_request", "detail": "publish drafts takes no query or one draft_id (32 lowercase hex)"})
    assert calls == []


# --------------------------------------------------------------------------- upload: off by default


@pytest.mark.parametrize("value", [None, {}, {"youtube_upload_enabled": "true"}, {"youtube_upload_enabled": 1},
                                   {"youtube_upload_enabled": False}, "not json"])
def test_confirm_and_upload_answer_the_exact_refusal_while_upload_is_off(backend, monkeypatch, setting, value):
    if value == "not json":
        (backend.DATA_DIR / "config.json").write_text("{", encoding="utf-8")
    elif value is not None:
        setting(value)
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA}) == (
        403, OFF)
    assert _call(backend, "POST", "/api/studio/publish/upload",
                 {"draft_id": DRAFT_ID, "draft_sha256": SHA, "confirmation": "e" * 32}) == (403, OFF)
    assert calls == [] and backend._CONFIRMATIONS == {}


# --------------------------------------------------------------------------- upload: on


def _on(backend, monkeypatch, setting, sha=SHA):
    setting({"youtube_upload_enabled": True})
    calls = []

    def helper(action, payload, *, via_runner=False):
        calls.append((action, payload, via_runner))
        if action == "publish-draft-list":
            return {"draft_id": payload["draft_id"], "sha256": sha, "draft": {}, "posted": None}
        return {"draft_id": payload["draft_id"], "video_id": "zzprobe0001"}

    monkeypatch.setattr(backend, "invoke_helper", helper)
    return calls


def test_confirm_mints_one_token_for_the_exact_draft_sha(backend, monkeypatch, setting):
    calls = _on(backend, monkeypatch, setting)
    status, body = _call(backend, "POST", "/api/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA})
    assert status == 200 and re.fullmatch(r"[0-9a-f]{32}", body["confirmation"])
    assert {k: v for k, v in body.items() if k != "confirmation"} == {
        "draft_id": DRAFT_ID, "draft_sha256": SHA, "expires_in_s": 300,
        "message": "Confirmed this exact draft for one post. Post it within 5 minutes, or confirm again."}
    assert calls == [("publish-draft-list", {"draft_id": DRAFT_ID}, False)]


def test_confirm_refuses_a_sha_the_draft_no_longer_has(backend, monkeypatch, setting):
    _on(backend, monkeypatch, setting, sha="f" * 64)
    assert _call(backend, "POST", "/api/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA}) == (
        409, {"error": "draft_changed",
              "detail": "the draft's bytes no longer hash to the sha256 shown; read the draft again and confirm it"})
    assert backend._CONFIRMATIONS == {}


def test_each_post_needs_its_own_fresh_confirmation(backend, monkeypatch, setting):
    calls = _on(backend, monkeypatch, setting)
    token = _call(backend, "POST", "/api/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA})[1][
        "confirmation"]
    upload = {"draft_id": DRAFT_ID, "draft_sha256": SHA, "confirmation": token}
    assert _call(backend, "POST", "/api/studio/publish/upload", upload) == (
        200, {"draft_id": DRAFT_ID, "video_id": "zzprobe0001"})
    # A second post with the same token (a fresh body, so the signature is new and not a replay):
    again = json.dumps(upload, indent=1).encode("utf-8")
    assert _call(backend, "POST", "/api/studio/publish/upload", raw=again) == (409, {
        "error": "confirmation_required",
        "detail": "each post needs a fresh confirmation of this exact draft and sha256"})
    assert [c[0] for c in calls] == ["publish-draft-list", "publish-upload"]
    assert calls[1] == ("publish-upload", {"draft_id": DRAFT_ID, "draft_sha256": SHA}, True)


def test_a_token_for_another_sha_is_spent_and_refused(backend, monkeypatch, setting):
    calls = _on(backend, monkeypatch, setting)
    token = _call(backend, "POST", "/api/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA})[1][
        "confirmation"]
    wrong = {"draft_id": DRAFT_ID, "draft_sha256": "0" * 64, "confirmation": token}
    assert _call(backend, "POST", "/api/studio/publish/upload", wrong)[0] == 409
    right = {"draft_id": DRAFT_ID, "draft_sha256": SHA, "confirmation": token}
    assert _call(backend, "POST", "/api/studio/publish/upload", right)[1]["error"] == "confirmation_required"
    assert [c[0] for c in calls] == ["publish-draft-list"]


def test_an_expired_confirmation_is_refused(backend, monkeypatch, setting):
    calls = _on(backend, monkeypatch, setting)
    token = _call(backend, "POST", "/api/studio/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA})[1][
        "confirmation"]
    clock = backend.time.time() + 301
    monkeypatch.setattr(backend.time, "time", lambda: clock)
    assert _call(backend, "POST", "/api/studio/publish/upload",
                 {"draft_id": DRAFT_ID, "draft_sha256": SHA, "confirmation": token})[1]["error"] == \
        "confirmation_required"
    assert [c[0] for c in calls] == ["publish-draft-list"]


@pytest.mark.parametrize("payload", [{"draft_id": DRAFT_ID, "draft_sha256": SHA},
                                     {"draft_id": "x", "draft_sha256": SHA, "confirmation": "e" * 32},
                                     {"draft_id": DRAFT_ID, "draft_sha256": SHA, "confirmation": "E" * 32}])
def test_bad_upload_requests_are_400_while_on(backend, monkeypatch, setting, payload):
    _on(backend, monkeypatch, setting)
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", "/api/studio/publish/upload", payload)
    assert (status, body["error"]) == (400, "invalid_request")
    assert calls == []


def test_the_upload_helper_gets_the_publish_time_bound(backend):
    assert backend._helper_timeout("publish-upload", {}) == 1800
    assert backend._helper_timeout("publish-draft", {}) == 60


# --------------------------------------------------------------------------- gate, posture, manifest


def test_every_new_write_is_gated_and_answers_501_after_auth_without_posix(studio):
    without_posix(studio.monkeypatch)

    async def scenario(client, _history):
        out = []
        for route, payload in NEW_WRITES:
            out.append((await fetch(client, "POST", "/api" + route, payload, signed=False),
                        await fetch(client, "POST", "/api" + route, payload)))
        return out

    for unsigned, signed in serve(studio, scenario, setup=forbid_work):
        assert unsigned == (401, {"error": "invalid proxy signature"})
        assert signed == (501, UNAVAILABLE)
    gated = studio.server.studio_bridge.GATED
    assert {("POST", route) for route, _ in NEW_WRITES} <= gated
    assert ("GET", "/studio/publish/drafts") not in gated


def test_the_drafts_read_works_without_posix(studio):
    without_posix(studio.monkeypatch)

    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: {"drafts": [], "count": 0}

    async def scenario(client, _history):
        return await fetch(client, "GET", "/api/studio/publish/drafts")

    assert serve(studio, scenario, setup=setup) == (200, {"drafts": [], "count": 0, "upload_enabled": False})


POSTURE = {
    "POST /apps/pipeline-studio/api/studio/assets/create":
        "| `POST /apps/pipeline-studio/api/studio/assets/create` | signed, one-shot, gated | Writes one new "
        "`configs/assets/<id>.json` through the session runner (the engine's `asset-create`, validated by "
        "`asset_registry`); character and voice assets are refused: they are created as files with consent by Luis. |",
    "POST /apps/pipeline-studio/api/studio/assets/reuse":
        "| `POST /apps/pipeline-studio/api/studio/assets/reuse` | signed, one-shot, gated | Sets one asset's "
        "`agents_may_reuse` flag through the session runner (`asset-reuse`); a character or voice asset needs valid "
        "consent. |",
    "POST /apps/pipeline-studio/api/studio/publish/draft":
        "| `POST /apps/pipeline-studio/api/studio/publish/draft` | signed, one-shot, gated | Writes one publish draft "
        "file and the run's rights ledger through the session runner (`publish-draft`); posts nothing. |",
    "POST /apps/pipeline-studio/api/studio/publish/confirm":
        "| `POST /apps/pipeline-studio/api/studio/publish/confirm` | signed, one-shot, gated, off by default | Mints "
        "one confirmation for the exact draft sha256 the page showed, valid for one post within 5 minutes; refused "
        "while YouTube upload is off. |",
    "POST /apps/pipeline-studio/api/studio/publish/upload":
        "| `POST /apps/pipeline-studio/api/studio/publish/upload` | signed, one-shot, gated, off by default | Posts "
        "one confirmed draft to YouTube through the engine's `publish-upload` (`pipeline/publishing/youtube.py`); "
        "off unless `youtube_upload_enabled` is exactly true in the app's `data/config.json`, and each post spends "
        "its own confirmation. |",
    "GET /apps/pipeline-studio/api/studio/publish/drafts":
        "| `GET /apps/pipeline-studio/api/studio/publish/drafts` | signed; read only, no query or one `draft_id`: the "
        "publish drafts (`publish-draft-list`), one with the sha256 of its exact bytes, and whether upload is on |",
}


@pytest.mark.parametrize("route", sorted(POSTURE))
def test_the_security_posture_names_each_new_route(route):
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    assert POSTURE[route] in doc.splitlines()


def test_the_manifest_states_the_third_reason_for_network():
    manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
    assert manifest["permissions"]["network"] is True
    assert [line for line in manifest["configuration"] if "YouTube" in line] == [
        "Publishing (R31): the upload route is the third reason for network: true, the first YouTube egress "
        "(the YouTube Data API through the engine's pipeline/publishing/youtube.py). It is off unless "
        "\"youtube_upload_enabled\": true is in the app's data/config.json, it is a run control (501 where they are "
        "missing), and each post needs its own confirmation of the exact draft sha256."]
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    row = next(line for line in doc.splitlines() if line.startswith("| `network` |"))
    assert row.endswith("Third reason (R31): the publish upload route reaches the YouTube Data API, off by default. "
                        "A declaration, not a domain sandbox. |")
