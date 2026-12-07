"""Exercise the Bench's native Conductor routes with an App Kit slot fixture."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

try:
    import aiohttp  # noqa: F401
except ImportError as exc:
    raise unittest.SkipTest("Run native conductor tests with KiroCrew's Python runtime") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai-research-bench/backend"))
import conductor_routes as routes  # noqa: E402


class Request:
    def __init__(self, state, *, body=None, campaign="test-campaign") -> None:
        self.app = {"state": state}
        self.body = body
        self.query = {"experiment_id": campaign}

    async def json(self) -> dict:
        return self.body or {}


class Slots:
    def __init__(self) -> None:
        self.slot = None
        self.sent = []

    def get(self, _state, _key):
        return self.slot

    async def restore(self, _state, _key, **_kwargs):
        return self.slot

    async def open(self, _state, key):
        self.slot = SimpleNamespace(key=key, running=False, task=None, messages=[], memory_store="",
                                    linked_session_key="", app_agent_owner="", executor="")
        return self.slot, True

    def set_title(self, _state, slot, title):
        slot.title = title

    def send(self, _state, slot, message, *, meta):
        self.sent.append((slot.key, message, meta))
        slot.messages.append({"role": "user", "content": message, "meta": meta})


class ConductorRoutesTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.slots = Slots()
        self.owner = True

        async def require_owner(_request, _operation):
            return None if self.owner else routes.web.Response(status=403)

        self.ctx = SimpleNamespace(name=routes.APP, chat_slots=self.slots, require_owner=require_owner)
        self.provider = None
        self.state = SimpleNamespace(sessions=SimpleNamespace(get_provider=lambda _: self.provider))
        self.readiness = patch.object(routes, "_route_available", return_value=None)
        self.probe = self.readiness.start()
        self.addCleanup(self.readiness.stop)
        self.key = f"{routes.APP}-conductor-test-campaign"
        self.new = Request(self.state, body={"experiment_id": "test-campaign"})

    def message(self, **overrides):
        return Request(self.state, body={"experiment_id": "test-campaign", "slot_key": self.key,
                                         "message": "Hello", "meta": {"sendId": "test-1"}, **overrides})

    async def test_native_slot_is_lazy_pinned_and_retry_safe(self) -> None:
        response = await routes.status(Request(self.state), self.ctx)
        self.assertIsNone(json.loads(response.text)["slot_key"])
        response = await routes.session(self.new, self.ctx)
        self.assertEqual(json.loads(response.text)["slot_key"], self.key)
        self.assertEqual(self.slots.slot.backend, "antigravity")
        self.assertEqual(self.slots.slot.model, "gemini-4-neon-low")
        self.assertFalse(self.slots.sent)
        self.assertEqual((await routes.messages(self.message(), self.ctx)).status, 202)
        self.assertEqual((await routes.messages(self.message(), self.ctx)).status, 200)
        self.assertEqual(len(self.slots.sent), 1)

    async def test_denies_unsafe_actions_and_provider_changes(self) -> None:
        await routes.session(self.new, self.ctx)
        self.assertEqual((await routes.messages(self.message(message="/model auto"), self.ctx)).status, 400)
        self.assertEqual((await routes.messages(self.message(slot_key="foreign"), self.ctx)).status, 400)
        self.assertEqual((await routes.messages(self.message(meta={"files": ["private.md"]}), self.ctx)).status, 400)
        self.provider = SimpleNamespace(capabilities=SimpleNamespace(backend="kas"))
        self.assertEqual((await routes.messages(self.message(), self.ctx)).status, 409)
        self.provider = SimpleNamespace(
            capabilities=SimpleNamespace(backend=routes.BACKEND), served_model="another-model",
        )
        self.assertEqual((await routes.messages(self.message(), self.ctx)).status, 409)
        self.provider = None
        self.probe.return_value = "Fallback is enabled"
        self.assertEqual((await routes.messages(self.message(), self.ctx)).status, 409)
        self.assertEqual((await routes.session(self.new, self.ctx)).status, 409)
        self.owner = False
        self.assertEqual((await routes.session(self.new, self.ctx)).status, 403)
        self.assertFalse(self.slots.sent)

    async def test_missing_native_permission_has_a_distinct_error(self) -> None:
        self.ctx.chat_slots = None
        response = await routes.status(Request(self.state), self.ctx)
        self.assertEqual(response.status, 403)
        self.assertEqual(json.loads(response.text)["code"], "app_permissions_pending")
        self.probe.assert_not_called()
        self.owner = False
        response = await routes.status(Request(self.state), self.ctx)
        self.assertEqual(response.status, 403)
        self.assertNotIn("app_permissions_pending", response.text or "")
