"""R15 G4: the tutor model choice in backend/gateway_routes.py.

The browser switches ONE conversation's model through the host's own
POST /api/chat/slots/{slot}/model (dashboard session; this backend never calls it and holds
no credential), then POST /api/apps/learning-hub/tutor/<course>/model records the pick for
that slot only. These tests drive the app side with fakes: kiro_crew is not installed here.
"""
import importlib
import inspect
import io
import json
import logging
import sys
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

package = types.ModuleType("learning_gateway_backend")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "backend")]
sys.modules.setdefault(package.__name__, package)
m = importlib.import_module("learning_gateway_backend.gateway_routes")

COURSE = "math-analysis"
SLOT = "learning-math-analysis-session-1"
OTHER = "learning-math-analysis-session-2"
AGENT = "learning-hub--math-analysis"
PIN = "member-pin-model"
SECRET = "SENTINEL-CRED-7f3a9c"   # stands in for any host credential a request might carry


class ChoiceStore(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "tutor" / "model-choice.json"
        self.patch = patch.object(m, "_choice_path", return_value=self.path)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_pick_is_per_conversation_and_clearable(self):
        self.assertIsNone(m.read_model_choice(SLOT))
        m.write_model_choice(COURSE, SLOT, "fast-model")
        self.assertEqual(m.read_model_choice(SLOT), "fast-model")
        self.assertIsNone(m.read_model_choice(OTHER), "another conversation must not change")
        m.write_model_choice(COURSE, SLOT, None)
        self.assertIsNone(m.read_model_choice(SLOT))
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"version": 2, "slots": {}})

    def test_with_model_choice_keeps_the_member_pin_as_default(self):
        verified = {"agent": AGENT, "memory_store": "", "model": PIN}
        self.assertEqual(m.with_model_choice(verified, SLOT), {**verified, "default_model": PIN})
        m.write_model_choice(COURSE, SLOT, "fast-model")
        out = m.with_model_choice(verified, SLOT)
        self.assertEqual((out["model"], out["default_model"]), ("fast-model", PIN))
        self.assertEqual(m.with_model_choice(verified, OTHER)["model"], PIN)
        self.assertEqual(verified["model"], PIN, "the caller's dict is not changed")
        self.assertEqual(m.with_model_choice({}, SLOT), {}, "no model, nothing to apply")

    def test_bad_ids_and_foreign_slots_are_refused(self):
        for bad in ("auto", "AUTO", "auto:jev", "", " x", "a" * 129, "<script>", "x;y", 7):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.write_model_choice(COURSE, SLOT, bad)

        for slot in ("learning-german-session-1", "other", None, "learning-math-analysis-" + "x" * 200):
            with self.subTest(slot=slot), self.assertRaises(m.IsolationError):
                m.write_model_choice(COURSE, slot, "fast-model")
        self.assertFalse(self.path.exists())

    def test_a_damaged_file_reads_as_no_pick(self):
        self.path.parent.mkdir(parents=True)
        for text in ("{", "[]", json.dumps({"slots": {SLOT: "auto"}}), json.dumps({"slots": {SLOT: ["x"]}}), "x" * (m.MAX_CHOICE_BYTES + 1)):
            with self.subTest(text=text[:20]):
                self.path.write_text(text, encoding="utf-8")
                self.assertIsNone(m.read_model_choice(SLOT))


def request(body, headers=None):
    return types.SimpleNamespace(json=AsyncMock(return_value=body), headers=headers or {}, cookies={}, can_read_body=True)


class ModelRoute(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "tutor" / "model-choice.json"
        self.slot = types.SimpleNamespace(key=SLOT, running=False, model="fast-model")
        self.hub = types.SimpleNamespace(resume=lambda course: {"progress": {"sessions": [
            {"id": "session-1", "slot_key": SLOT, "agent": AGENT}, {"id": "session-2", "slot_key": OTHER, "agent": AGENT}]}})
        self.verified = {"agent": AGENT, "memory_store": "", "model": PIN}
        self.patches = [patch.object(m, "_choice_path", return_value=self.path),
                        patch.object(m, "_admit", AsyncMock(return_value=(COURSE, self.verified))),
                        patch.object(m, "load_hub", return_value=(self.hub, {})),
                        patch.object(m, "_slot", AsyncMock(side_effect=self.fake_slot))]
        for p in self.patches:
            p.start()

    async def fake_slot(self, req, course, verified, key, *, create):
        self.slot_calls = getattr(self, "slot_calls", []) + [(key, dict(verified), create)]
        return object(), self.slot

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    async def test_records_only_what_the_host_already_applied_to_that_slot(self):
        response = await m.model(request({"slot_key": SLOT, "model": "fast-model"}))
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.text), {
            "status": "ready", "model": "fast-model", "default_model": PIN, "host_model": "fast-model",
            "effort_supported": False, "effort_levels": [], "reasoning_effort": "", "default_reasoning_effort": "",
        })
        self.assertEqual(m.read_model_choice(SLOT), "fast-model")
        self.assertIsNone(m.read_model_choice(OTHER))
        key, verified, create = self.slot_calls[0]
        self.assertEqual((key, create), (SLOT, False))
        self.assertNotIn("model", verified, "the slot is checked without the old pin, then must run the new model")

    async def test_refused_when_the_session_does_not_run_that_model_yet(self):
        self.slot.model = PIN
        response = await m.model(request({"slot_key": SLOT, "model": "fast-model"}))
        self.assertEqual(response.status, 409)
        self.assertFalse(self.path.exists())

    async def test_refused_while_the_tutor_is_answering(self):
        self.slot.running = True
        self.assertEqual((await m.model(request({"slot_key": SLOT, "model": "fast-model"}))).status, 409)
        self.assertFalse(self.path.exists())

    def test_a_provider_qualified_pin_is_accepted(self):
        """Not a bad id: the host serves routed models and a learner may pin one.

        "<provider>::<model>" are the routes that do not spend the owner's Kiro allowance, and the
        host accepts them (backend/gateway_routes.py ROUTED_MODEL_ID). This suite only became runnable
        in this checkout once aiohttp was installed, which is how a stale expectation survived here.
        """
        for routed in ("deepseek::deepseek-v4-pro", "lmstudio::qwen3.8-flash-next"):
            with self.subTest(routed=routed):
                m.write_model_choice(COURSE, SLOT, routed)
                self.assertEqual(m.read_model_choice(SLOT), routed)
        m.write_model_choice(COURSE, SLOT, None)

    async def test_default_or_null_clears_the_pick(self):
        m.write_model_choice(COURSE, SLOT, "fast-model")
        self.slot.model = PIN
        for value in (None, "", PIN):
            with self.subTest(value=value):
                m.write_model_choice(COURSE, SLOT, "fast-model")
                response = await m.model(request({"slot_key": SLOT, "model": value}))
                self.assertEqual(response.status, 200)
                self.assertIsNone(m.read_model_choice(SLOT))

    async def test_bad_bodies_ids_and_foreign_sessions_are_refused(self):
        bodies = [{"slot_key": SLOT}, {"model": "fast-model"}, {"slot_key": SLOT, "model": "x", "agent": "default"}, [],
                  {"slot_key": SLOT, "model": "auto"}, {"slot_key": SLOT, "model": "auto:jev"},
                  {"slot_key": "learning-math-analysis-session-9", "model": "fast-model"}, {"slot_key": 5, "model": "fast-model"}]
        for body in bodies:
            with self.subTest(body=body):
                self.slot.model = body.get("model") if isinstance(body, dict) else None
                self.assertEqual((await m.model(request(body))).status, 409)
        self.assertFalse(self.path.exists())
        # "p::m" is a routed pin, not a bad body: the route accepts what write_model_choice accepts.
        self.slot.model = "p::m"
        self.assertEqual((await m.model(request({"slot_key": SLOT, "model": "p::m"}))).status, 200)
        self.assertEqual(m.read_model_choice(SLOT), "p::m")
        m.write_model_choice(COURSE, SLOT, None)

    async def test_no_credential_reaches_the_logs_or_the_store(self):
        """A request carrying host credentials: nothing from them is logged or written."""
        headers = {"Authorization": f"Bearer {SECRET}", "Cookie": f"mc_token_8080={SECRET}", "X-KiroCrew-Proxy": SECRET}
        records = []
        handler = logging.Handler(logging.DEBUG)
        handler.emit = lambda r: records.append(r.getMessage() + " " + str(r.args))
        root = logging.getLogger()
        old = root.level
        root.addHandler(handler)
        root.setLevel(logging.DEBUG)
        out, err = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                ok = await m.model(request({"slot_key": SLOT, "model": "fast-model"}, headers))
                self.slot.model = PIN
                bad = await m.model(request({"slot_key": SLOT, "model": "fast-model"}, headers))
        finally:
            root.removeHandler(handler)
            root.setLevel(old)
        self.assertEqual((ok.status, bad.status), (200, 409))
        written = "".join(p.read_text(encoding="utf-8") for p in Path(self.tmp.name).rglob("*") if p.is_file())
        for where, text in (("logs", "\n".join(records)), ("stdout", out.getvalue()), ("stderr", err.getvalue()),
                            ("store", written), ("replies", ok.text + bad.text)):
            self.assertNotIn(SECRET, text, where)


class ResumeReportsTheModel(unittest.IsolatedAsyncioTestCase):
    async def test_resume_names_the_conversation_model_and_the_default(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "model-choice.json"
            hub = types.SimpleNamespace(resume=lambda c: {"progress": {"sessions": [{"id": "session-1"}]}},
                                        bind_session=lambda *a: None)
            slot = types.SimpleNamespace(key=SLOT, model="fast-model", agent_kind="template")
            seen = {}

            async def fake_slot(req, course, verified, key, *, create):
                seen.update(verified=dict(verified), key=key)
                return object(), slot
            with patch.object(m, "_choice_path", return_value=path), \
                 patch.object(m, "_admit", AsyncMock(return_value=(COURSE, {"agent": AGENT, "memory_store": "", "model": PIN}))), \
                 patch.object(m, "load_hub", return_value=(hub, {})), patch.object(m, "_slot", AsyncMock(side_effect=fake_slot)):
                m.write_model_choice(COURSE, SLOT, "fast-model")
                response = await m.resume(types.SimpleNamespace(
                    can_read_body=False, app={"state": types.SimpleNamespace(get_slot=lambda key: slot)}))
        body = json.loads(response.text)
        self.assertEqual(response.status, 200)
        self.assertEqual((body["model"], body["default_model"], body["slot_key"]), ("fast-model", PIN, SLOT))
        self.assertEqual(seen["verified"]["model"], "fast-model", "resume repairs the slot to this conversation's pick")


class Registration(unittest.TestCase):
    def test_the_model_route_is_registered_beside_resume_and_send(self):
        src = inspect.getsource(m.register_routes)
        self.assertIn('AppRoute("POST", "/tutor/{course_id}/model", model)', src)
        self.assertIn('AppRoute("POST", "/tutor/{course_id}/effort", effort)', src)
        self.assertTrue(inspect.iscoroutinefunction(m.model))
        self.assertTrue(inspect.iscoroutinefunction(m.effort))

    def test_the_backend_never_calls_or_proxies_the_host_model_endpoints(self):
        backend = Path(m.__file__).resolve().parent
        for path in backend.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for needle in ("/api/models", "urlopen(", "aiohttp.ClientSession", "requests.post", "http.client"):
                with self.subTest(file=path.name, needle=needle):
                    if path.name == "local_tutor.py" and needle == "aiohttp.ClientSession":
                        # The separate oMLX transport is tested against its fixed
                        # loopback URLs with proxying and redirects disabled.
                        continue
                    if needle == "/api/models":
                        self.assertNotIn(needle, text.replace("GET /api/models", ""), "the backend must not call the host model list")
                    else:
                        self.assertNotIn(needle, text)


class EffortRouteAndStore(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "tutor" / "effort-choice.json"
        self.slot = types.SimpleNamespace(key=SLOT, running=False, model=PIN, reasoning_effort="", agent_kind="template")
        self.hub = types.SimpleNamespace(
            resume=lambda course: {"progress": {"sessions": [{"id": "session-1", "slot_key": SLOT, "agent": AGENT}]}},
            bind_session=lambda *a: None,
        )
        self.verified = {"agent": AGENT, "memory_store": "", "model": PIN, "reasoning_effort": "high"}
        chat_persistence = types.ModuleType("kiro_crew.dashboard.chat_persistence")
        chat_persistence.save_slot_off_loop = AsyncMock()
        dashboard_mod = types.ModuleType("kiro_crew.dashboard")
        dashboard_mod.chat_persistence = chat_persistence
        effort_mod = types.ModuleType("kiro_crew.effort")
        effort_mod.model_supports_effort = lambda mid: mid == PIN
        kiro_mod = types.ModuleType("kiro_crew")
        kiro_mod.dashboard = dashboard_mod
        kiro_mod.effort = effort_mod
        self.patches = [
            patch.dict(sys.modules, {
                "kiro_crew": kiro_mod,
                "kiro_crew.dashboard": dashboard_mod,
                "kiro_crew.dashboard.chat_persistence": chat_persistence,
                "kiro_crew.effort": effort_mod,
            }),
            patch.object(m, "_effort_choice_path", return_value=self.path),
            patch.object(m, "_admit", AsyncMock(return_value=(COURSE, self.verified))),
            patch.object(m, "load_hub", return_value=(self.hub, {})),
            patch.object(m, "_slot", AsyncMock(return_value=(object(), self.slot))),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    async def test_antigravity_rejects_an_unavailable_effort_before_saving_it(self):
        antigravity_model = "antigravity-cli::gemini-4-hydrogen"
        with patch.object(m, "read_model_choice", return_value=antigravity_model), \
                patch.object(m._antigravity, "require_model"), \
                patch.object(m, "write_effort_choice") as write:
            response = await m.effort(request({"slot_key": SLOT, "reasoning_effort": "max"}))
        self.assertEqual(response.status, 400)
        self.assertEqual(self.slot.reasoning_effort, "")
        write.assert_not_called()

    async def test_effort_is_saved_per_slot_and_reported_on_resume(self):
        self.assertIsNone(m.read_effort_choice(SLOT))
        resp = await m.effort(request({"slot_key": SLOT, "reasoning_effort": "xhigh"}))
        self.assertEqual(resp.status, 200)
        body = json.loads(resp.text)
        self.assertEqual(body["reasoning_effort"], "xhigh")
        self.assertEqual(body["default_reasoning_effort"], "high")
        self.assertEqual(m.read_effort_choice(SLOT), "xhigh")
        self.assertIsNone(m.read_effort_choice(OTHER))

        self.slot.reasoning_effort = ""
        resumed = await m.resume(types.SimpleNamespace(
                    can_read_body=False, app={"state": types.SimpleNamespace(get_slot=lambda key: self.slot)}))
        rbody = json.loads(resumed.text)
        self.assertEqual(rbody["reasoning_effort"], "xhigh")
        self.assertEqual(self.slot.reasoning_effort, "xhigh")

        clear_resp = await m.effort(request({"slot_key": SLOT, "reasoning_effort": None}))
        self.assertEqual(clear_resp.status, 200)
        self.assertIsNone(m.read_effort_choice(SLOT))


if __name__ == "__main__":
    unittest.main()
