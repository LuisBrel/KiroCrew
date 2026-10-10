import asyncio
import importlib
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from host_caps import requires_kiro_crew

# These tests drive the real KiroCrew host package; run them with tests/run_host_tests.py.
needs_kiro_crew = requires_kiro_crew()

package = types.ModuleType("learning_gateway_backend")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "backend")]
sys.modules[package.__name__] = package
m = importlib.import_module(package.__name__ + ".gateway_routes")

class SlotTests(unittest.TestCase):
    def setUp(self):
        self.verified = {"memory_store": "math-private", "agent": "learning-hub--math-analysis"}
        self.slot = types.SimpleNamespace(_app="learning-hub", agent=self.verified["agent"], linked_session_key="", executor="", project=str(Path("/course")), memory_store="math-private")
    def test_own_slot_accepted(self):
        m.check_slot(self.slot, "math-analysis", self.verified, Path("/course"))
    def test_cross_course_and_linked_or_unowned_denied(self):
        for key, value in (("_app", "other"), ("agent", "learning-hub--german"), ("linked_session_key", "foreign"), ("executor", "remote"), ("memory_store", "default"), ("project", "/other")):
            with self.subTest(key=key):
                slot = types.SimpleNamespace(**vars(self.slot)); setattr(slot, key, value)
                with self.assertRaises(m.IsolationError): m.check_slot(slot, "math-analysis", self.verified, Path("/course"))

class RouteTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_message_never_reaches_native_slot(self):
        request = types.SimpleNamespace(json=AsyncMock(return_value={"message": "hello", "slot_key": "learning-german"}))
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {}))), patch.object(m, "_slot", AsyncMock()) as slot:
            response = await m.send(request)
            self.assertEqual(response.status, 409)
            slot.assert_not_called()
    async def test_arbitrary_agent_field_rejected(self):
        request = types.SimpleNamespace(json=AsyncMock(return_value={"message": "hello", "slot_key": "learning-math-analysis", "agent": "default"}))
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {}))), patch.object(m, "_slot", AsyncMock()) as slot:
            response = await m.send(request)
            self.assertEqual(response.status, 409)
            slot.assert_not_called()
    async def test_failed_preflight_cannot_resume(self):
        with patch.object(m, "_admit", AsyncMock(side_effect=m.IsolationError("unsafe"))), patch.object(m, "_slot", AsyncMock()) as slot:
            response = await m.resume(object())
            self.assertEqual(response.status, 409)
            slot.assert_not_called()

    async def test_resume_of_a_checkpoint_without_an_active_topic_is_a_clean_refusal(self):
        # A hand-edited or legacy checkpoint can lack progress.active_topic_id.
        # That used to raise KeyError, which no handler maps, so the route
        # answered an unhelpful 500 instead of the app's own 409 refusal.
        hub = types.SimpleNamespace(resume=lambda course: {"progress": {"sessions": []}})
        request = types.SimpleNamespace(can_read_body=False)
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {}))), \
             patch.object(m, "_require_private_binding_contract", lambda: None), \
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "_slot", AsyncMock()) as slot:
            response = await m.resume(request)
        self.assertEqual(response.status, 409)
        self.assertIn("no active topic", response.text)
        slot.assert_not_awaited()

    @needs_kiro_crew
    async def test_incompatible_host_binding_refuses_before_learner_or_slot_write(self):
        # A host whose real binder cannot accept (session_key, memory_store) must
        # be refused at preflight, before any learner or native-session mutation.
        def incompatible_binding(session_key, memory_store, extra):
            self.fail("incompatible helper must never be called")
        request = types.SimpleNamespace(can_read_body=False)
        with patch("kiro_crew.member_memory_auth.bind_private_session_store", new=incompatible_binding), \
             patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {}))), \
             patch.object(m, "load_hub", side_effect=AssertionError("learner state touched")) as hub, \
             patch.object(m, "_slot", AsyncMock(side_effect=AssertionError("native slot touched"))) as slot, \
             patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", side_effect=AssertionError("slot saved")) as save:
            response = await m.resume(request)
        self.assertEqual(response.status, 409)
        self.assertIn("private-session binding contract", response.text)
        hub.assert_not_called()
        slot.assert_not_awaited()
        save.assert_not_called()

class NativeBindingTests(unittest.IsolatedAsyncioTestCase):
    @needs_kiro_crew
    async def test_new_slot_binds_private_memory_before_transcript_save(self):
        events = []
        verified = {"agent": "learning-hub--math-analysis", "memory_store": "math-private", "model": "claude-sonnet-5"}
        slot = types.SimpleNamespace(key="learning-math-analysis-session-123", _app="learning-hub", agent=verified["agent"], linked_session_key="", executor="", messages=[], running=False)
        state = types.SimpleNamespace(get_slot=lambda key: None, get_or_create_slot=lambda **kw: slot, conversation_log=object())
        request = types.SimpleNamespace(app={"state": state})
        async def save(*args, **kwargs):
            self.assertEqual(events, ["bound"])
            return True
        with patch("kiro_crew.dashboard.chat_persistence.rehydrate_slot_from_history_async", AsyncMock(return_value=None)), patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", save), patch("kiro_crew.member_memory_auth.bind_private_session_store", side_effect=lambda *args, **kw: events.append("bound")), patch("kiro_crew.member_memory_auth.read_private_session_store", return_value="math-private"), patch("kiro_crew.dashboard.chat_utils.effective_session_key", return_value="dashboard:" + slot.key), patch.object(m, "_course_folder", AsyncMock(return_value="folder-id")), patch.object(Path, "mkdir"), patch.object(m, "load_hub", return_value=(None, {"state_root": str(Path.cwd())})):
            _, result = await m._slot(request, "math-analysis", verified, slot.key, create=True)
        self.assertIs(result, slot)
        self.assertEqual(slot.folder_id, "folder-id")

class WorkspaceMigrationTests(unittest.IsolatedAsyncioTestCase):
    async def run_migration(self, *, project=None, app="learning-hub", running=False, protected="math-private", become_running=False):
        course = "math-analysis"
        legacy = str(m.APP_ROOT / "data/tutor-workspaces" / course)
        verified = {"agent": "learning-hub--math-analysis", "memory_store": "math-private", "model": "claude-sonnet-5"}
        slot = types.SimpleNamespace(key="learning-math-analysis-session-123", _app=app, agent=verified["agent"], linked_session_key="", executor="", messages=[], running=running, project=project or legacy, memory_store="math-private", model=verified["model"])
        self.last_slot = slot
        state = types.SimpleNamespace(get_slot=lambda key: slot)
        request = types.SimpleNamespace(app={"state": state})
        self.saved = AsyncMock(return_value=True)
        def mkdir(*args, **kwargs):
            if become_running: slot.running = True
        with patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", self.saved), patch("kiro_crew.member_memory_auth.read_private_session_store", return_value=protected), patch("kiro_crew.dashboard.chat_utils.effective_session_key", return_value="dashboard:" + slot.key), patch("kiro_crew.member_memory_auth.bind_private_session_store") as bind, patch.object(Path, "mkdir", side_effect=mkdir), patch.object(m, "load_hub", return_value=(None, {"state_root": str(Path.cwd())})):
            try:
                return await m._slot(request, course, verified, slot.key, create=True)
            finally:
                bind.assert_not_called()
    @needs_kiro_crew
    async def test_idle_owned_legacy_migrates_without_rebinding_memory(self):
        _, slot = await self.run_migration()
        self.assertEqual(slot.project, str(Path.cwd() / "tutor-workspaces/math-analysis"))
        self.assertEqual(slot.memory_store, "math-private")
        self.saved.assert_awaited_once()
    @needs_kiro_crew
    async def test_foreign_project_or_owner_and_running_slot_are_not_migrated(self):
        for args in ({"project": "/foreign"}, {"app": "other-app"}, {"running": True}, {"become_running": True}):
            with self.subTest(args=args):
                with self.assertRaises(m.IsolationError): await self.run_migration(**args)
                self.saved.assert_not_awaited()
    @needs_kiro_crew
    async def test_missing_protected_binding_rejected_before_project_change(self):
        with self.assertRaises(m.IsolationError): await self.run_migration(protected=None)
        self.assertEqual(self.last_slot.project, str(m.APP_ROOT / "data/tutor-workspaces/math-analysis"))
        self.saved.assert_not_awaited()

class HostContractTests(unittest.IsolatedAsyncioTestCase):
    @needs_kiro_crew
    async def test_actual_registry_load_and_dispatch(self):
        from aiohttp import web
        from aiohttp.test_utils import make_mocked_request
        from kiro_crew.apps.context import AppContext
        from kiro_crew.apps.route_registry import RouteRegistry
        app = web.Application()
        registry = RouteRegistry(app)
        root = Path(__file__).resolve().parents[1]
        ctx = AppContext(name="learning-hub", data_dir=root / "data")
        audit = types.SimpleNamespace(log_api_access=lambda **kw: None)
        # Test host module loading and dispatch; bypass only install-time trust
        # admission and audit disk writes, never the application's isolation gate.
        with patch("kiro_crew.apps.module_loader.app_execution_denied", return_value=None), patch("kiro_crew.apps.module_loader.sel", return_value=audit), patch("kiro_crew.apps.route_registry.sel", return_value=audit):
            routes = await registry.register_app_routes("learning-hub", root, "backend.gateway_routes:register_routes", ctx)
            # Pin the exact table, not a count: 3 tutor routes plus publication's 4
            # (propose, list, review, approve). A count let a swapped or dropped route pass.
            base = "/api/apps/learning-hub"
            self.assertEqual(routes, [f"POST {base}/tutor/{{course_id}}/resume", f"POST {base}/tutor/{{course_id}}/send",
                                      f"POST {base}/tutor/{{course_id}}/model",
                                      f"POST {base}/publication/{{course_id}}/proposals",
                                      f"GET {base}/publication/{{course_id}}/proposals",
                                      f"GET {base}/publication/{{course_id}}/proposals/{{snapshot_hash}}",
                                      f"POST {base}/publication/{{course_id}}/proposals/{{snapshot_hash}}/approve"])
            request = make_mocked_request("POST", "/api/apps/learning-hub/tutor/math-analysis/resume", app=app, match_info={"app_name": "learning-hub", "path": "tutor/math-analysis/resume"})
            # No middleware-authenticated user: exact actual registry invocation
            # must reach our two-argument handler and refuse BEFORE host mutation.
            with self.assertRaises(web.HTTPUnauthorized):
                await registry.dispatch(request)

if __name__ == "__main__": unittest.main()
