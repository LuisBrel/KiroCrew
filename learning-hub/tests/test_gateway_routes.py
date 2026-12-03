import asyncio
import importlib
import json
import sys
import tempfile
import types
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from host_caps import requires_kiro_crew

# These tests drive the real KiroCrew host package; run them with tests/run_host_tests.py.
needs_kiro_crew = requires_kiro_crew()

package = types.ModuleType("learning_gateway_backend")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "backend")]
sys.modules[package.__name__] = package
m = importlib.import_module(package.__name__ + ".gateway_routes")

class SlotTests(unittest.TestCase):
    def setUp(self):
        # The tutor now runs on the app's own TEMPLATE agent on the SHARED store
        # ("" = default), never a member row or private store, so the host does not
        # refuse it as a Bot. ``verified["memory_store"]`` is "" accordingly.
        self.verified = {"memory_store": "", "agent": "learning-hub--math-analysis"}
        self.slot = types.SimpleNamespace(_app="learning-hub", agent=self.verified["agent"], agent_kind="template", linked_session_key="", executor="", project=str(Path("/course")), memory_store="")
    def test_own_slot_accepted(self):
        m.check_slot(self.slot, "math-analysis", self.verified, Path("/course"))
    def test_cross_course_and_linked_or_unowned_denied(self):
        for key, value in (("_app", "other"), ("agent", "learning-hub--german"), ("agent_kind", "member"), ("agent_kind", ""), ("linked_session_key", "foreign"), ("executor", "remote"), ("memory_store", "math-private"), ("project", "/other")):
            with self.subTest(key=key, value=value):
                slot = types.SimpleNamespace(**vars(self.slot)); setattr(slot, key, value)
                with self.assertRaises(m.IsolationError): m.check_slot(slot, "math-analysis", self.verified, Path("/course"))

class RouteTests(unittest.IsolatedAsyncioTestCase):
    async def test_picker_discloses_supervisor_models_without_granting_slot_selection(self):
        local = {"model_name": "localmlx/inkling-2-mini-oq4e-mtp"}
        old = "qwen::flint-oq6e"
        config = {"local_tutor_models": True}
        verified = {"model": "claude-sonnet-5"}
        request = types.SimpleNamespace(json=AsyncMock(return_value={"slot_key": "slot", "model": old}))
        with (patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", verified))),
              patch.object(m, "load_hub", return_value=(None, config)),
              patch.object(m._local_tutor, "choices", AsyncMock(return_value=[local])),
              patch.object(m._local_tutor, "unavailable_choices", AsyncMock(return_value=["Flint 40B Q6"])),
              patch.object(m, "_slot", AsyncMock()) as slot,
              patch.object(m, "write_model_choice") as write):
            catalog = json.loads((await m.models(request)).body)
            self.assertEqual(catalog["local_models"], [local])
            self.assertEqual(catalog["unavailable_local_models"], ["Flint 40B Q6"])
            self.assertIn(old, catalog["supervisor_only_model_ids"])
            response = await m.model(request)
            self.assertEqual(response.status, 409)
            self.assertIn("unavailable", json.loads(response.body)["error"])
            slot.assert_not_called()
            write.assert_not_called()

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
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "_slot", AsyncMock()) as slot:
            response = await m.resume(request)
        self.assertEqual(response.status, 409)
        self.assertIn("no active topic", response.text)
        slot.assert_not_awaited()

    @needs_kiro_crew
    async def test_resume_runs_as_template_on_shared_store_without_private_binding(self):
        # The resume path no longer requires the removed host private-session binding
        # contract and never binds member memory. It admits, resumes the canonical
        # record, and files through _slot, which stamps the template kind.
        hub = types.SimpleNamespace(
            resume=lambda course: {"progress": {"sessions": [{"id": "s1", "slot_key": "learning-math-analysis-s1", "agent": "learning-hub--math-analysis"}]}},
            bind_session=lambda *a, **k: None,
        )
        request = types.SimpleNamespace(can_read_body=False, app={"state": types.SimpleNamespace(get_slot=lambda key: slot)})
        slot = types.SimpleNamespace(key="learning-math-analysis-s1", running=False, agent_kind="template", reasoning_effort="", model="claude-sonnet-5")
        verified = {"agent": "learning-hub--math-analysis", "memory_store": "", "model": "claude-sonnet-5"}
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", dict(verified)))), \
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "with_model_choice", lambda v, k, config=None: v), \
             patch.object(m, "read_effort_choice", lambda k: None), \
             patch.object(m, "_slot", AsyncMock(return_value=(object(), slot))):
            response = await m.resume(request)
        self.assertEqual(response.status, 200)
        payload = json.loads(response.body)
        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["slot_key"], slot.key)

class NativeBindingTests(unittest.IsolatedAsyncioTestCase):
    @needs_kiro_crew
    async def test_new_slot_runs_as_template_on_shared_store(self):
        # Regression for the "app's session cannot run as a Bot" refusal: a new course
        # slot must be stamped agent_kind="template" on the SHARED store, with no
        # private-store binding, and never bind member memory.
        verified = {"agent": "learning-hub--math-analysis", "memory_store": "", "model": "occamy",
                    "backend": "claude", "backend_pin": "claude"}
        slot = types.SimpleNamespace(key="learning-math-analysis-session-123", _app="learning-hub", agent=verified["agent"], agent_kind="", linked_session_key="", executor="", messages=[], running=False, memory_store="", model="")
        state = types.SimpleNamespace(get_slot=lambda key: None, get_or_create_slot=lambda **kw: slot, conversation_log=object())
        request = types.SimpleNamespace(app={"state": state})
        async def save(*args, **kwargs):
            return True
        with patch("kiro_crew.dashboard.chat_persistence.rehydrate_slot_from_history_async", AsyncMock(return_value=None)), \
             patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", save), \
             patch.object(m, "_course_folder", AsyncMock(return_value="folder-id")), \
             patch.object(Path, "mkdir"), \
             patch.object(m, "load_hub", return_value=(None, {"state_root": str(Path.cwd())})):
            _, result = await m._slot(request, "math-analysis", verified, slot.key, create=True)
        self.assertIs(result, slot)
        self.assertEqual(slot.agent_kind, "template")
        self.assertEqual(slot.memory_store, "")
        self.assertEqual(slot.folder_id, "folder-id")
        from kiro_crew.dashboard.chat_turn.model_fallback import _slot_backend_allocation_kwargs
        self.assertEqual(_slot_backend_allocation_kwargs(slot), {"backend_override": "claude"})
        for gateway, member, confirmed, expected in (
            ("antigravity", "claude", "claude", "claude"),
            ("codex", "claude", "claude", "claude"),
            ("antigravity", "claude", "", None),
            ("antigravity", "antigravity", "claude", None),
        ):
            with self.subTest(gateway=gateway, member=member, confirmed=confirmed):
                settings = types.SimpleNamespace(acp_backend=gateway, member_acp_backend=member)
                with patch("kiro_crew.agent_sdk.backends.resolve_selected_backend", return_value=confirmed):
                    if expected is None:
                        with self.assertRaises(m.IsolationError):
                            m._isolation._course_backend("math-analysis", settings)
                    else:
                        self.assertEqual(m._isolation._course_backend("math-analysis", settings), expected)

    @needs_kiro_crew
    async def test_new_course_tutor_saves_unfiled_when_legacy_parent_is_user_owned(self):
        from kiro_crew.dashboard.chat_folders import FolderOwnershipError
        agent = "learning-hub--oop-functional-python"
        key = "learning-oop-functional-python-session-example"
        slot = types.SimpleNamespace(key=key, _app=m.APP, agent=agent, linked_session_key="", running=False)
        state = types.SimpleNamespace(get_slot=lambda key: None, get_or_create_slot=Mock(return_value=slot),
                                      conversation_log=object())
        async def read_folders(fn):
            return fn([{"name": "Learning Hub", "id": "root"},
                       {"name": "Courses", "id": "courses", "parent_id": "root"}])
        state.read_folders = read_folders
        request = types.SimpleNamespace(app={"state": state})
        refusal = AsyncMock(side_effect=FolderOwnershipError)
        save = AsyncMock(return_value=True)
        with tempfile.TemporaryDirectory() as home, \
             patch("kiro_crew.dashboard.chat_persistence.rehydrate_slot_from_history_async", AsyncMock(return_value=None)), \
             patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", save), \
             patch("kiro_crew.dashboard.chat_folders.create_folder_record", refusal), \
             patch.object(m, "load_hub", return_value=(None, {"state_root": home})):
            _, result = await m._slot(request, "oop-functional-python",
                                      {"agent": agent, "memory_store": "", "model": ""}, key, create=True)
        self.assertIs(result, slot)
        self.assertEqual(slot.folder_id, "")
        self.assertEqual(slot.agent_kind, "template")
        refusal.assert_awaited_once_with(state, name=m.COURSE_TITLES["oop-functional-python"],
                                         parent_id="courses", default_agent=agent, request_app=m.APP)
        save.assert_awaited_once_with(state, slot, force=True, best_effort=False)

    @needs_kiro_crew
    async def test_existing_slot_folder_repair_verifies_ownership_idleness_and_save(self):
        course = "math-analysis"
        verified = {"agent": "learning-hub--math-analysis", "memory_store": "", "model": "model-1"}
        with tempfile.TemporaryDirectory() as home:
            project = str(Path(home).resolve() / "tutor-workspaces" / course)
            for case in ("orphaned", "valid", "foreign", "starts-running", "save-fails", "backend-resume",
                         "backend-busy", "backend-save-fails", "backend-send"):
                with self.subTest(case=case):
                    backend_case = case.startswith("backend-")
                    admitted = {**verified, "backend": "claude", "backend_pin": "claude"} if backend_case else verified
                    slot = types.SimpleNamespace(_app="other" if case == "foreign" else m.APP,
                                                 agent=verified["agent"], agent_kind="template", project=project,
                                                 memory_store="", model="model-1", running=case == "backend-busy",
                                                 backend="", folder_id="old", messages=["earlier lesson"])

                    async def read_folders(read):
                        return read([{"id": "old"}] if backend_case or case == "valid" else [])

                    async def repair(*args):
                        slot.running = case == "starts-running"
                        return "new"

                    request = types.SimpleNamespace(app={"state": types.SimpleNamespace(
                        get_slot=lambda key: slot, read_folders=read_folders)})
                    save = AsyncMock(return_value=case not in ("save-fails", "backend-save-fails"))
                    with patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", save), \
                         patch.object(m, "_course_folder", AsyncMock(side_effect=repair)) as folder, \
                         patch.object(m, "load_hub", return_value=(None, {"state_root": home})):
                        if case in ("foreign", "save-fails", "backend-busy", "backend-save-fails", "backend-send"):
                            with self.assertRaises(m.IsolationError):
                                await m._slot(request, course, admitted, "slot-key", create=case != "backend-send")
                        else:
                            await m._slot(request, course, admitted, "slot-key", create=True)

                    self.assertEqual(slot.folder_id, "new" if case == "orphaned" else "old")
                    self.assertEqual(slot.backend, "claude" if case == "backend-resume" else "")
                    self.assertEqual(slot.messages, ["earlier lesson"])
                    self.assertEqual(save.await_count, int(case in ("orphaned", "save-fails", "backend-resume", "backend-save-fails")))
                    self.assertEqual(folder.await_count, int(not backend_case and case not in ("valid", "foreign")))

    @needs_kiro_crew
    async def test_host_does_not_refuse_template_shared_bindings_as_bot(self):
        # (a) The host's OWN selects_bot_identity() must return False for the bindings
        # a template-stamped, shared-store course slot resolves to. Imported from the
        # installed host so this pins the real rule, not a copy of it.
        from kiro_crew.dashboard.slot_ownership import selects_bot_identity
        from kiro_crew.session_agent_selection import resolve_session_agent_bindings
        from kiro_crew.config.loader import KiroCrewConfig, resolve_agent_bindings
        cfg = KiroCrewConfig.load()
        # A fresh (record-less) session resolved in the "template" namespace, exactly
        # as the first turn on a newly-created course slot resolves it.
        bindings = resolve_session_agent_bindings(
            resolve_agent_bindings, cfg,
            "dashboard:learning-math-analysis-session-regression",
            "learning-hub--math-analysis", agent_kind="template",
        )
        self.assertEqual(bindings.selection_kind, "template")
        self.assertEqual(bindings.execution_context, None)
        self.assertFalse(selects_bot_identity(bindings))
        # The isolated host runner has no installed members. Model the old
        # private-store binding with the real host's resolved binding type.
        member_bindings = replace(
            bindings, selection_kind="member", memory_store_name="member-learning-hub-test",
        )
        self.assertTrue(selects_bot_identity(member_bindings))

class WorkspaceMigrationTests(unittest.IsolatedAsyncioTestCase):
    async def run_migration(self, *, project=None, app="learning-hub", running=False, become_running=False, agent_kind="template", memory_store=""):
        course = "math-analysis"
        legacy = str(m.APP_ROOT / "data/tutor-workspaces" / course)
        verified = {"agent": "learning-hub--math-analysis", "memory_store": "", "model": "claude-sonnet-5"}
        slot = types.SimpleNamespace(key="learning-math-analysis-session-123", _app=app, agent=verified["agent"], agent_kind=agent_kind, linked_session_key="", executor="", messages=[], running=running, project=project or legacy, memory_store=memory_store, model=verified["model"])
        self.last_slot = slot
        slot.folder_id = "folder-id"
        async def read_folders(read):
            return read([{"id": slot.folder_id}])
        state = types.SimpleNamespace(get_slot=lambda key: slot, read_folders=read_folders)
        request = types.SimpleNamespace(app={"state": state})
        self.saved = AsyncMock(return_value=True)
        def mkdir(*args, **kwargs):
            if become_running: slot.running = True
        with patch("kiro_crew.dashboard.chat_persistence.save_slot_off_loop", self.saved), patch.object(Path, "mkdir", side_effect=mkdir), patch.object(m, "load_hub", return_value=(None, {"state_root": str(Path.cwd())})):
            return await m._slot(request, course, verified, slot.key, create=True)
    @needs_kiro_crew
    async def test_idle_owned_legacy_migrates_workspace_on_template_shared(self):
        _, slot = await self.run_migration()
        self.assertEqual(slot.project, str(Path.cwd() / "tutor-workspaces/math-analysis"))
        self.assertEqual(slot.memory_store, "")
        self.assertEqual(slot.agent_kind, "template")
        self.saved.assert_awaited_once()
    @needs_kiro_crew
    async def test_foreign_or_member_or_running_slot_are_not_migrated(self):
        # A legacy member-bound slot (agent_kind member / private store) is refused by
        # check_slot and never silently adopted; its data migration is a separate item.
        for args in ({"project": "/foreign"}, {"app": "other-app"}, {"running": True}, {"become_running": True}, {"agent_kind": "member"}, {"memory_store": "math-private"}):
            with self.subTest(args=args):
                with self.assertRaises(m.IsolationError): await self.run_migration(**args)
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
            # Pin the ordered registry so a swapped or missing handler is caught.
            base = "/api/apps/learning-hub"
            self.assertEqual(routes, [f"POST {base}/tutor/{{course_id}}/resume",
                                      f"GET {base}/tutor/{{course_id}}/models",
                                      f"POST {base}/tutor/{{course_id}}/create-deck",
                                      f"POST {base}/tutor/{{course_id}}/send",
                                      f"POST {base}/tutor/{{course_id}}/model",
                                      f"GET {base}/tutor/{{course_id}}/image/{{digest}}",
                                      f"POST {base}/tutor/{{course_id}}/effort",
                                      f"POST {base}/tutor/{{course_id}}/mode",
                                      f"POST {base}/tutor/{{course_id}}/suggestion",
                                      f"GET {base}/worksheet/frame",
                                      f"GET {base}/worksheet/assets/{{name}}",
                                      f"GET {base}/guide/{{course_id}}",
                                      f"POST {base}/publication/{{course_id}}/proposals",
                                      f"GET {base}/publication/{{course_id}}/proposals",
                                      f"GET {base}/publication/{{course_id}}/proposals/{{snapshot_hash}}",
                                      f"POST {base}/publication/{{course_id}}/proposals/{{snapshot_hash}}/approve"])
            request = make_mocked_request("POST", "/api/apps/learning-hub/tutor/math-analysis/resume", app=app, match_info={"app_name": "learning-hub", "path": "tutor/math-analysis/resume"})
            # No middleware-authenticated user: exact actual registry invocation
            # must reach our two-argument handler and refuse BEFORE host mutation.
            with self.assertRaises(web.HTTPUnauthorized):
                await registry.dispatch(request)

GUIDE_BYTES = b"<!doctype html>\n<html lang=\"en\"><head><title>Fixture guide</title></head><body><p>Guide</p></body></html>\n"


class ModelPinTests(unittest.TestCase):
    """The model pin a learner may choose for one conversation.

    A routed id (``provider::model``) is allowed: the host accepts the routed backends and those
    are the routes that do not spend the owner's Kiro allowance. "auto" and markup are not.
    """

    def test_account_and_routed_ids_are_selectable(self):
        for ok in ("deepseek-3.2", "model-fast", "deepseek::deepseek-flash",
                   "openrouter::deepseek/deepseek-v4-flash", "qwen::qwen3.8-flash-next",
                   "lmstudio::nvidia-nemotron-3.5-lightning-30b-a3b", "codex::gpt-5.6-luna"):
            with self.subTest(ok=ok):
                self.assertTrue(m._selectable_model(ok))

    def test_auto_and_malformed_ids_are_not_selectable(self):
        for bad in ("auto", "AUTO", "auto:jev", "", " ", "provider::", "::model", "<b>x</b>", None, 5, "a" * 200):
            with self.subTest(bad=repr(bad)):
                self.assertFalse(m._selectable_model(bad))


class GuideRouteTests(unittest.IsolatedAsyncioTestCase):
    """The read-only study-guide route: serves the built file and edits nothing.

    A missing, oversized or linked guide is reported as unavailable — never faked, never
    followed, and the file on disk is byte-identical afterwards.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.protocol = self.root / "learning-protocol"
        catalog = self.protocol / "knowledge" / "learning-hub"
        catalog.mkdir(parents=True)
        (catalog / "catalog.json").write_text(json.dumps({"courses": [
            {"id": "math-analysis", "source_folder": "input/math_analysis"},
            {"id": "statistics", "source_folder": "input/statistics"},
        ]}), encoding="utf-8")
        out = self.protocol / "output" / "math_analysis"
        out.mkdir(parents=True)
        self.guide_path = out / "Study_Guide.html"
        self.guide_path.write_bytes(GUIDE_BYTES)
        self.render_bridge = importlib.import_module(package.__name__ + ".render_bridge")

    def request(self, course):
        from aiohttp.test_utils import make_mocked_request
        return make_mocked_request("GET", f"/api/apps/learning-hub/guide/{course}",
                                   match_info={"course_id": course})

    async def call(self, course):
        with patch.object(self.render_bridge, "_app_data", lambda: self.data), \
                patch.object(self.render_bridge, "protocol_root", lambda *a, **k: self.protocol):
            return await m.guide(self.request(course))

    async def test_serves_the_built_guide_byte_for_byte_and_leaves_it_alone(self):
        response = await self.call("math-analysis")
        self.assertEqual(response.status, 200)
        payload = json.loads(response.body)
        self.assertEqual(payload["html"], GUIDE_BYTES.decode("utf-8"))
        self.assertEqual(payload["bytes"], len(GUIDE_BYTES))
        self.assertEqual(payload["guide"], "build")
        self.assertEqual(payload["filename"], "Study_Guide-math-analysis.html")
        self.assertEqual(self.guide_path.read_bytes(), GUIDE_BYTES)

    async def test_published_copy_is_preferred(self):
        published = self.data / "guides" / "math-analysis"
        published.mkdir(parents=True)
        (published / "Study_Guide.html").write_text("<!doctype html><p>published</p>", encoding="utf-8")
        payload = json.loads((await self.call("math-analysis")).body)
        self.assertEqual(payload["guide"], "published")
        self.assertIn("published", payload["html"])

    async def test_unknown_course_is_refused(self):
        self.assertEqual((await self.call("not-a-course")).status, 404)

    async def test_missing_guide_is_reported_never_faked(self):
        self.guide_path.unlink()
        response = await self.call("math-analysis")
        self.assertEqual(response.status, 404)
        self.assertEqual(json.loads(response.body)["status"], "unavailable")
        self.assertIn("No study guide is built", json.loads(response.body)["error"])

    async def test_statistics_uses_its_own_output_directory(self):
        out = self.protocol / "output" / "statistics"
        out.mkdir(parents=True)
        (out / "Study_Guide.html").write_bytes(b"<!doctype html><p>stats</p>")
        payload = json.loads((await self.call("statistics")).body)
        self.assertIn("stats", payload["html"])

    async def test_oversized_guide_is_refused(self):
        with patch.object(m, "MAX_GUIDE_BYTES", 16):
            response = await self.call("math-analysis")
        self.assertEqual(response.status, 404)
        self.assertIn("larger than", json.loads(response.body)["error"])

    async def test_linked_guide_is_refused(self):
        real = self.guide_path.with_name("real-guide.html")
        real.write_bytes(GUIDE_BYTES)
        self.guide_path.unlink()
        self.guide_path.symlink_to(real)
        response = await self.call("math-analysis")
        self.assertEqual(response.status, 404)
        self.assertIn("link", json.loads(response.body)["error"])

    def test_course_id_maps_to_its_output_directory(self):
        self.assertEqual(m._guide_slug("math-analysis", self.protocol), "math_analysis")
        self.assertEqual(m._guide_slug("statistics", self.protocol), "statistics")
        self.assertEqual(m._guide_slug("german", self.protocol), "german_a1_b2_researched")
        self.assertEqual(m._guide_slug("python", self.protocol), "python_zero_to_ml_ai")
        self.assertEqual(m._guide_slug("interdisciplinary-knowledge", self.protocol), "interdisciplinary-knowledge")

    def test_guide_paths_never_leave_their_roots(self):
        for base, path in m._guide_candidates("math-analysis", self.data, self.protocol):
            self.assertTrue(str(path).startswith(str(base)))


class CourseFolderReuseTests(unittest.IsolatedAsyncioTestCase):
    """Problem 2: the gateway folder hook reuses an existing same-name tree regardless
    of owner_app, preferring the oldest, and never mints a parallel app-owned root."""

    def _state(self, rows):
        async def read_folders(fn):
            return fn(rows)
        return types.SimpleNamespace(read_folders=read_folders)

    async def _run(self, rows):
        created = []
        async def fake_create(state, *, name, parent_id="", default_agent="", request_app=""):
            row = {"id": f"new-{len(created)}", "name": name, "parent_id": parent_id,
                   "owner_app": request_app, "default_agent": default_agent}
            created.append(row)
            rows.append(dict(row))
            return row
        titles = {"math-analysis": "Mathematics: Analysis"}
        mod = types.ModuleType("kiro_crew.dashboard.chat_folders")
        mod.create_folder_record = fake_create
        with patch.dict(sys.modules, {"kiro_crew.dashboard.chat_folders": mod}), \
             patch.object(m, "COURSE_TITLES", titles):
            request = types.SimpleNamespace()
            folder_id = await m._course_folder(request, self._state(rows), "math-analysis", "learning-hub--math-analysis")
        return folder_id, created

    async def test_reuses_existing_unowned_tree_and_creates_no_second_root(self):
        # The complete tree created by the install-time planner carries no owner_app.
        rows = [
            {"id": "root-b62d", "name": "Learning Hub", "parent_id": "", "owner_app": None, "created_at": 100.0},
            {"id": "courses-b62d", "name": "Courses", "parent_id": "root-b62d", "owner_app": None, "created_at": 101.0},
            {"id": "math-b62d", "name": "Mathematics: Analysis", "parent_id": "courses-b62d", "owner_app": None, "created_at": 102.0},
            {"id": "tutor-b62d", "name": "Tutor chats", "parent_id": "math-b62d", "owner_app": None, "created_at": 103.0},
        ]
        folder_id, created = await self._run(rows)
        self.assertEqual(folder_id, "tutor-b62d")
        self.assertEqual(created, [])  # nothing created: the whole tree was reused
        self.assertEqual(sum(1 for r in rows if r["name"] == "Learning Hub" and not r["parent_id"]), 1)

    async def test_prefers_oldest_when_two_same_name_roots_exist(self):
        rows = [
            {"id": "root-new", "name": "Learning Hub", "parent_id": "", "owner_app": "learning-hub", "created_at": 200.0},
            {"id": "root-old", "name": "Learning Hub", "parent_id": "", "owner_app": None, "created_at": 100.0},
            {"id": "courses-old", "name": "Courses", "parent_id": "root-old", "owner_app": None, "created_at": 101.0},
            {"id": "math-old", "name": "Mathematics: Analysis", "parent_id": "courses-old", "owner_app": None, "created_at": 102.0},
            {"id": "tutor-old", "name": "Tutor chats", "parent_id": "math-old", "owner_app": None, "created_at": 103.0},
        ]
        folder_id, created = await self._run(rows)
        # The oldest "Learning Hub" (root-old) is chosen, so its complete subtree is reused.
        self.assertEqual(folder_id, "tutor-old")
        self.assertEqual(created, [])

    async def test_creates_only_what_is_missing_under_a_reused_root(self):
        # The root exists (unowned) but the course folders are absent: only the missing
        # children are created, filed under the reused unowned parents.
        rows = [
            {"id": "root-b62d", "name": "Learning Hub", "parent_id": "", "owner_app": None, "created_at": 100.0},
            {"id": "courses-b62d", "name": "Courses", "parent_id": "root-b62d", "owner_app": None, "created_at": 101.0},
        ]
        folder_id, created = await self._run(rows)
        self.assertEqual([c["name"] for c in created], ["Mathematics: Analysis", "Tutor chats"])
        self.assertEqual(created[0]["parent_id"], "courses-b62d")  # filed under the reused unowned parent
        self.assertTrue(folder_id.startswith("new-"))


class LegacySlotMigrationTests(unittest.IsolatedAsyncioTestCase):
    """Review defect: resume() must not adopt a pre-fix member-bound slot (the host
    refuses every turn on it); it starts a fresh template session instead."""

    AGENT = "learning-hub--math-analysis"
    SLOT = "learning-math-analysis-session-1"
    PIN = "claude-sonnet-5"

    def _legacy_slot(self, key):
        # A pre-fix slot: agent_kind "" and a private member store.
        return types.SimpleNamespace(key=key, _app="learning-hub", agent=self.AGENT, agent_kind="",
                                     linked_session_key="", executor="", running=False,
                                     memory_store="member-learning-hub-math-analysis-d033", model=self.PIN,
                                     project="/p", reasoning_effort="")

    def _template_slot(self, key):
        return types.SimpleNamespace(key=key, _app="learning-hub", agent=self.AGENT, agent_kind="template",
                                     linked_session_key="", executor="", running=False,
                                     memory_store="", model=self.PIN, project="/p", reasoning_effort="")

    def test_slot_is_legacy_recognises_kind_and_store(self):
        self.assertTrue(m._slot_is_legacy(self._legacy_slot(self.SLOT)))
        # kind empty but shared store -> still legacy (fresh slots are template+shared)
        s = self._template_slot(self.SLOT); s.agent_kind = ""
        self.assertTrue(m._slot_is_legacy(s))
        # template but a non-empty store -> legacy
        s2 = self._template_slot(self.SLOT); s2.memory_store = "x"
        self.assertTrue(m._slot_is_legacy(s2))
        self.assertFalse(m._slot_is_legacy(self._template_slot(self.SLOT)))  # (c) template recognised
        self.assertFalse(m._slot_is_legacy(None))

    async def test_resume_on_legacy_starts_new_session_and_leaves_old_untouched(self):
        # sessions[-1] is a legacy session. resume must start a NEW session, create a
        # template slot for it, report migrated_from, and never adopt the legacy slot.
        AGENT = self.AGENT; PIN = self.PIN
        legacy_key = "learning-math-analysis-session-OLD"
        new_key = "learning-math-analysis-session-NEW"
        legacy = self._legacy_slot(legacy_key)
        record = {"progress": {"active_topic_id": "t1", "sessions": [
            {"id": "session-OLD", "slot_key": legacy_key, "agent": AGENT}]}}
        started = {"session": {"id": "session-NEW", "slot_key": new_key, "agent": AGENT}}
        hub = types.SimpleNamespace(resume=lambda c: record,
                                    start_session=lambda c, t, label: started,
                                    bind_session=lambda *a, **k: None)
        new_slot = self._template_slot(new_key)
        slot_calls = []
        async def fake_slot(req, course, verified, key, *, create):
            slot_calls.append((key, create))
            return object(), new_slot
        async def existing(state, key):
            return legacy if key == legacy_key else None
        state = types.SimpleNamespace(get_slot=lambda k: None)
        request = types.SimpleNamespace(app={"state": state}, can_read_body=False)
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {"agent": AGENT, "memory_store": "", "model": PIN}))), \
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "with_model_choice", lambda v, k, config=None: v), \
             patch.object(m, "read_effort_choice", lambda k: None), \
             patch.object(m, "_existing_slot", AsyncMock(side_effect=existing)), \
             patch.object(m, "_slot", AsyncMock(side_effect=fake_slot)):
            response = await m.resume(request)
        self.assertEqual(response.status, 200)
        payload = json.loads(response.body)
        self.assertEqual(payload["session_id"], "session-NEW")
        self.assertEqual(payload["slot_key"], new_key)
        self.assertEqual(payload["migrated_from"], "session-OLD")
        # _slot was called ONLY for the new key, never to adopt the legacy one.
        self.assertEqual(slot_calls, [(new_key, True)])
        # The legacy slot object was never mutated.
        self.assertEqual(legacy.agent_kind, "")
        self.assertEqual(legacy.memory_store, "member-learning-hub-math-analysis-d033")

    async def test_explicit_legacy_history_opens_read_only_without_creating_a_session(self):
        key = "learning-math-analysis-session-OLD"
        record = {"progress": {"sessions": [{"id": "session-OLD", "slot_key": key, "agent": self.AGENT}]}}
        hub = types.SimpleNamespace(resume=lambda course: record, start_session=Mock(), bind_session=Mock())
        request = types.SimpleNamespace(app={"state": object()}, can_read_body=True,
                                        json=AsyncMock(return_value={"session_id": "session-OLD", "history_only": True}))
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {"agent": self.AGENT}))), \
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "_existing_slot", AsyncMock(return_value=self._legacy_slot(key))), \
             patch.object(m, "_slot", AsyncMock()) as open_slot:
            response = await m.resume(request)
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.body), {"slot_key": key, "session_id": "session-OLD", "status": "history"})
        hub.start_session.assert_not_called()
        hub.bind_session.assert_not_called()
        open_slot.assert_not_called()

    async def test_legacy_history_with_unverified_native_owner_exposes_no_slot(self):
        key = "learning-math-analysis-session-OLD"
        record = {"progress": {"sessions": [{"id": "session-OLD", "slot_key": key, "agent": self.AGENT}]}}
        existing = self._legacy_slot(key)
        existing._app = ""
        hub = types.SimpleNamespace(resume=lambda course: record)
        request = types.SimpleNamespace(app={"state": object()}, can_read_body=True,
                                        json=AsyncMock(return_value={"session_id": "session-OLD", "history_only": True}))
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {"agent": self.AGENT}))), \
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "_existing_slot", AsyncMock(return_value=existing)), \
             patch.object(m, "_slot", AsyncMock()) as open_slot:
            response = await m.resume(request)
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.body), {"session_id": "session-OLD", "status": "history_unavailable"})
        open_slot.assert_not_called()

    async def test_resume_on_template_slot_adopts_it_without_a_new_session(self):
        AGENT = self.AGENT; PIN = self.PIN
        key = "learning-math-analysis-session-T"
        template = self._template_slot(key)
        record = {"progress": {"active_topic_id": "t1", "sessions": [
            {"id": "session-T", "slot_key": key, "agent": AGENT}]}}
        start_calls = []
        hub = types.SimpleNamespace(resume=lambda c: record,
                                    start_session=lambda c, t, label: start_calls.append(1) or {"session": {}},
                                    bind_session=lambda *a, **k: None)
        async def fake_slot(req, course, verified, k, *, create):
            return object(), template
        async def existing(state, k):
            return template
        state = types.SimpleNamespace(get_slot=lambda k: template)
        request = types.SimpleNamespace(app={"state": state}, can_read_body=False)
        with patch.object(m, "_admit", AsyncMock(return_value=("math-analysis", {"agent": AGENT, "memory_store": "", "model": PIN}))), \
             patch.object(m, "load_hub", return_value=(hub, {})), \
             patch.object(m, "with_model_choice", lambda v, k, config=None: v), \
             patch.object(m, "read_effort_choice", lambda k: None), \
             patch.object(m, "_existing_slot", AsyncMock(side_effect=existing)), \
             patch.object(m, "_slot", AsyncMock(side_effect=fake_slot)):
            response = await m.resume(request)
        payload = json.loads(response.body)
        self.assertEqual(response.status, 200)
        self.assertEqual(payload["session_id"], "session-T")
        self.assertNotIn("migrated_from", payload)
        self.assertEqual(start_calls, [], "a template slot must be adopted, not replaced")

    @needs_kiro_crew
    async def test_send_on_legacy_slot_is_refused_with_resume_hint(self):
        # (d) send() reaches _slot(create=False); a legacy slot is refused fail-closed
        # with a clear resume-first message, never adopted.
        legacy_key = "learning-math-analysis-session-OLD"
        legacy = self._legacy_slot(legacy_key)
        state = types.SimpleNamespace(get_slot=lambda k: legacy, conversation_log=object())
        request = types.SimpleNamespace(app={"state": state})
        verified = {"agent": self.AGENT, "memory_store": "", "model": self.PIN}
        with patch("kiro_crew.dashboard.chat_persistence.rehydrate_slot_from_history_async", AsyncMock(return_value=None)), \
             patch.object(m, "load_hub", return_value=(None, {"state_root": str(Path.cwd())})):
            with self.assertRaises(m.IsolationError) as cm:
                await m._slot(request, "math-analysis", verified, legacy_key, create=False)
        self.assertIn("resume", str(cm.exception).lower())


if __name__ == "__main__": unittest.main()
