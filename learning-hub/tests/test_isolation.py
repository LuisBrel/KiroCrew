import copy
import importlib.util
import sys
from pathlib import Path
import unittest
path = Path(__file__).resolve().parents[1] / "backend/isolation.py"
# isolation.py falls back to a plain `from course_catalog import ...` when it is not
# loaded as a package, so backend/ must be importable even when this file runs alone.
if str(path.parent) not in sys.path:
    sys.path.insert(0, str(path.parent))
spec = importlib.util.spec_from_file_location("isolation", path)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.course = "math-analysis"
        self.alias, self.server = m.course_identity(self.course)
        self.spec = {"name": "learning-hub--" + self.course, "tools": ["@" + self.server], "allowedTools": ["@" + self.server],
                     "mcpServers": {self.server: {"command": "python3", "args": [str(path.parents[1] / "mcp/course.py"), "--course", self.course]}}}
        self.member = {"kiro_agent": self.alias, "memory_store": "math-private", "model": "claude-sonnet-5"}
        self.stores = {"math-private": {"owner_member": self.alias, "memory_version": 2}}
    def verify(self, **overrides):
        args = dict(course=self.course, spec=self.spec, ambient={}, member=self.member, stores=self.stores, backend="kas", sandbox_supported=True)
        args.update(overrides)
        return m.verify(**args)
    def test_scoped_kas_accepted(self):
        # The tutor now runs on the app's own TEMPLATE agent on the SHARED store, so
        # verify() returns memory_store "" (the default/shared store), never the
        # member row's private store. The member row is left untouched as history.
        self.assertEqual(self.verify()["memory_store"], "")
    def test_native_kiro_empty_backend_supported(self):
        self.assertEqual(self.verify(backend="")["backend"], "")
    def test_new_global_server_denied_until_neutralized(self):
        ambient = {"global-graph": {"command": "python3"}}
        with self.assertRaises(m.IsolationError): self.verify(ambient=ambient)
        candidate = m.neutralized_spec(self.spec, ambient)
        self.verify(spec=candidate, ambient=ambient)
        self.assertNotIn("global-graph", self.spec["mcpServers"])
    def test_registered_member_row_still_required(self):
        # The private V2 store / owner-member checks were relaxed (host 0.13.x refuses
        # an app session bound to a member row or non-shared store, so the tutor runs
        # on the shared store via a template agent instead). The member row must still
        # EXIST and name this course's alias as its kiro_agent -- the identity that the
        # app's own agent template is registered. A mismatch is still refused.
        for member in ({"kiro_agent": "learning-hub--german", "model": "claude-sonnet-5"},
                       {"model": "claude-sonnet-5"}):
            with self.subTest(member=member):
                with self.assertRaises(m.IsolationError): self.verify(member=member)
        # A member with no private store (or a different store) is now ACCEPTED, because
        # the tutor no longer runs on it: the row is identity, not the run-time store.
        self.assertEqual(self.verify(stores={})["memory_store"], "")
    def test_shell_exposure_rejected_even_without_autoapproval(self):
        self.spec["tools"].append("execute_bash")
        with self.assertRaises(m.IsolationError): self.verify()
    def test_cross_course_server_rejected(self):
        self.spec["mcpServers"][self.server]["args"][-1] = "german"
        with self.assertRaises(m.IsolationError): self.verify()
    def test_backend_fail_closed(self):
        # 'claude' moved OUT of this list on purpose: the estate runs its member
        # sessions on the Claude harness, the product's own member guard admits
        # kiro/claude/kas, and the app was patched to match. Any other backend still
        # fails closed. The OS-sandbox gate (sandbox_supported) no longer refuses: it
        # only ever protected a private member store, which a template-on-shared tutor
        # does not use -- proven by the accepted sandbox_supported=False case below.
        for args in ({"backend": "codex"}, {"backend": "lmstudio"}):
            with self.assertRaises(m.IsolationError): self.verify(**args)
        self.assertEqual(self.verify(sandbox_supported=False)["memory_store"], "")
    def test_member_safe_backends_are_accepted(self):
        for backend in ("", "kiro", "kas", "claude"):
            with self.subTest(backend=backend):
                self.assertEqual(self.verify(backend=backend)["backend"], backend)
    def test_course_template_without_legacy_member_can_use_concrete_host_model(self):
        for course in ("german-c1", "spanish"):
            alias, server = m.course_identity(course)
            spec = {"name": alias, "tools": ["@" + server], "allowedTools": ["@" + server],
                    "model": "auto", "mcpServers": {server: {"command": "python3",
                    "args": [str(Path(m.__file__).resolve().parents[1] / "mcp/course.py"), "--course", course]}}}
            def admit(host_model):
                return m.verify(course, spec, {}, None, {}, "kas", True, host_model=host_model)
            with self.subTest(course=course):
                self.assertEqual(admit("claude-opus-5.5")["model"], "claude-opus-5.5")
                with self.assertRaises(m.IsolationError):
                    admit("auto")
                spec["model"] = "course-model"
                self.assertEqual(admit("host-model")["model"], "course-model")
                spec["allowedTools"].append("@unrelated:query")
                with self.assertRaises(m.IsolationError):
                    admit("host-model")

    def test_inherited_and_blank_model_routes_rejected(self):
        for model in ("", "auto", "  ", " auto ", None):
            with self.subTest(model=model):
                member = {**self.member, "model": model}
                with self.assertRaises(m.IsolationError): self.verify(member=member)
    def test_explicit_qualified_model_pin_is_accepted(self):
        # A qualified id selects its own provider, so it can route outside the member's
        # ACP backend; the owner authorized it so a course member can be pinned to a
        # provider whose quota is available. The pin is returned verbatim.
        for model in ("deepseek::deepseek-flash", "codex::gpt-5"):
            with self.subTest(model=model):
                member = {**self.member, "model": model}
                self.assertEqual(self.verify(member=member)["model"], model)
    def test_explicit_native_model_pin_returned(self):
        self.assertEqual(self.verify()["model"], "claude-sonnet-5")
    def test_unqualified_native_mode_name_rejected(self):
        self.spec["name"] = "math-analysis"
        with self.assertRaises(m.IsolationError): self.verify()
    def test_unknown_course_rejected(self):
        with self.assertRaises(m.IsolationError): m.course_identity("../german")

if __name__ == "__main__": unittest.main()
