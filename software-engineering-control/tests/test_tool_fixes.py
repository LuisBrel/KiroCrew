"""Regression tests for the defects fixed in round 13 (R13-E).

Each test names the defect it pins. Offline: no socket is opened and nothing outside a temporary folder is written.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
PY = sys.executable


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(*args, cwd=APP):
    return subprocess.run([PY, *map(str, args)], cwd=str(cwd), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)


class RouterDeclaredNames(unittest.TestCase):
    def test_markdown_spec_name_is_seen(self):
        # B1: yaml was unbound outside load_registry, so every .md spec was skipped.
        router = load_module("route_work_t", APP / "tools/route_work.py")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "x.md").write_text("---\nname: foo-agent\n---\nbody\n", encoding="utf-8")
            Path(tmp, "y.json").write_text(json.dumps({"name": "bar-agent"}), encoding="utf-8")
            self.assertEqual(router.declared_agent_names(Path(tmp)), {"foo-agent", "bar-agent"})

    def test_stdout_stays_json_with_a_missing_host_dir(self):
        # B20: the NOTE line went to stdout and broke json.load(stdout).
        with tempfile.TemporaryDirectory() as tmp:
            r = run("tools/route_work.py", "--domain", "api-design", "--verify-host",
                    "--host-agents", Path(tmp, "missing"))
        json.loads(r.stdout)
        self.assertIn("NOTE", r.stderr)


class ValidatorReportsInsteadOfCrashing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="vk-")
        cls.root = Path(cls.tmp) / "software-engineering-control"
        shutil.copytree(APP / "library", cls.root / "library")
        shutil.copy2(APP / "app.json", cls.root / "app.json")
        (cls.root / "agents").mkdir()
        shutil.copy2(APP / "agents/software-engineering-lead-swe.json", cls.root / "agents")
        cls.reg = cls.root / "library/agent-system/registries"
        cls.originals = {n: (cls.reg / n).read_text(encoding="utf-8") for n in ("personas.yaml", "teams.yaml")}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        for name, text in self.originals.items():
            (self.reg / name).write_text(text, encoding="utf-8")

    def _run(self):
        return run(APP / "tools/validate_kit.py", "--root", self.root)

    def test_persona_without_file_key(self):
        # B11: KeyError traceback instead of a reported error.
        import yaml
        doc = yaml.safe_load(self.originals["personas.yaml"])
        del doc["personas"][0]["file"]
        (self.reg / "personas.yaml").write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
        r = self._run()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("missing key 'file'", r.stdout)
        self.assertNotIn("Traceback", r.stderr)

    def test_missing_control_agent_is_reported(self):
        # B12: FileNotFoundError traceback.
        import yaml
        doc = yaml.safe_load(self.originals["teams.yaml"])
        doc["control"]["control_agent"] = "library/agent-system/nope.json"
        (self.reg / "teams.yaml").write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
        r = self._run()
        self.assertIn("control agent missing", r.stdout)
        self.assertNotIn("Traceback", r.stderr)

    def test_conductor_equal_to_reviewer_is_refused(self):
        # B13: only the literal 'final-verification-agent' was refused.
        import yaml
        doc = yaml.safe_load(self.originals["teams.yaml"])
        doc["conductor"]["independent_reviewer"] = doc["conductor"]["role"]
        (self.reg / "teams.yaml").write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
        self.assertIn("conductor must not also be the independent reviewer", self._run().stdout)


class DriftDigest(unittest.TestCase):
    def test_crlf_checkout_hashes_like_lf(self):
        # B16: a Windows autocrlf checkout made every recorded digest "changed".
        drift = load_module("drift_t", APP / "tools/check_agent_system_drift.py")
        with tempfile.TemporaryDirectory() as tmp:
            lf, crlf = Path(tmp, "lf.md"), Path(tmp, "crlf.md")
            lf.write_bytes(b"# x\nline\n")
            crlf.write_bytes(b"# x\r\nline\r\n")
            self.assertEqual(drift.digest(lf), drift.digest(crlf))


class SourceIndex(unittest.TestCase):
    def setUp(self):
        self.mod = load_module("bsi_t", APP / "tools/build_source_index.py")
        self.tmp = tempfile.mkdtemp(prefix="bsi-")
        self.mod.ROOT = Path(self.tmp)
        self.mod.CATALOG = Path(self.tmp, "catalog.json")
        self.mod.OUTPUT = Path(self.tmp, "out/index.yaml")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _main(self, *args):
        with mock.patch.object(sys, "argv", ["build_source_index.py", *args]):
            return self.mod.main()

    def test_corrupt_catalogue_exits_2(self):
        # B9: a traceback/exit 1 (the drift code) instead of the documented 2.
        self.mod.CATALOG.write_text("{", encoding="utf-8")
        self.assertEqual(self._main(), 2)

    def test_written_index_is_lf_and_check_is_byte_exact(self):
        # B8: write_text produced CRLF on Windows and --check could not see it.
        shutil.copy2(APP / "library/agent-system/registries/source-catalog.json", self.mod.CATALOG)
        self.assertEqual(self._main(), 0)
        data = self.mod.OUTPUT.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertEqual(self._main("--check"), 0)
        self.mod.OUTPUT.write_bytes(data.replace(b"\n", b"\r\n"))
        self.assertEqual(self._main("--check"), 1)


class SkillHygiene(unittest.TestCase):
    def test_leftovers_in_every_root_are_cleared_and_not_descended(self):
        # B14: clean-leftovers only looked at the crew root that report counts alongside 3 others.
        # B15: a leftover nested in a leftover was listed, then failed to move.
        mod = load_module("hyg_t", APP / "skills/repo-hygiene/scripts/skill-hygiene.py")
        with tempfile.TemporaryDirectory() as tmp:
            roots = {"crew": Path(tmp, "crew"), "kiro": Path(tmp, "kiro")}
            (roots["crew"] / ".a.superseded" / ".b.superseded").mkdir(parents=True)
            (roots["kiro"] / ".c.user-backup").mkdir(parents=True)
            home = Path(tmp, "home")
            home.mkdir()
            with mock.patch.object(mod, "ROOTS", {k: str(v) for k, v in roots.items()}), \
                    mock.patch.dict(os.environ, {"USERPROFILE": str(home), "HOME": str(home)}):
                self.assertEqual(mod.leftovers(str(roots["crew"])), [str(roots["crew"] / ".a.superseded")])
                self.assertEqual(mod.clean_leftovers(apply=True), 0)
                self.assertEqual(mod.leftovers(str(roots["crew"])), [])
                self.assertEqual(mod.leftovers(str(roots["kiro"])), [])
            moved = list(home.rglob(".c.user-backup"))
            self.assertEqual(len(moved), 1, "the kiro-root leftover was moved into the backup")


class SkillValidators(unittest.TestCase):
    def test_coverage_label_is_a_whole_word(self):
        # B10: "ci" matched inside "decision", so an unrecorded CI gap passed.
        mod = load_module("rr_t", APP / "skills/repo-audit/scripts/validate_repo_report.py")
        report = json.loads((APP / "skills/repo-audit/assets/fixtures/valid-report.json").read_text(encoding="utf-8"))
        report = copy.deepcopy(report)
        report.setdefault("coverage", {})["ci"] = "unavailable"
        report["limitations"] = ["Decision deferred."]
        messages = {f[4] for f in mod.validate(report) if f[1] == "COV002"}
        self.assertIn("ci unavailable but absent from limitations", messages)

    def test_validators_accept_a_utf8_bom(self):
        # B18: PowerShell 5.1 -Encoding UTF8 writes a BOM; the validators exited 2.
        cases = [("skills/repo-audit", "validate_repo_report.py", "valid-report.json"),
                 ("skills/documentation", "validate_docs.py", "valid-evidence.json"),
                 ("skills/security-review", "validate_security_findings.py", "valid-findings.json")]
        with tempfile.TemporaryDirectory() as tmp:
            for skill, script, fixture in cases:
                with self.subTest(script=script):
                    src = (APP / skill / "assets/fixtures" / fixture).read_bytes()
                    target = Path(tmp, fixture)
                    target.write_bytes(b"\xef\xbb\xbf" + src)
                    plain = run(APP / skill / "scripts" / script, APP / skill / "assets/fixtures" / fixture)
                    bom = run(APP / skill / "scripts" / script, target)
                    self.assertEqual(bom.returncode, plain.returncode, bom.stdout + bom.stderr)


class R14ScanRegressions(unittest.TestCase):
    """R14-X2: defects found by the round-14 scan. Each test failed on the old code."""

    @classmethod
    def setUpClass(cls):
        cls.guard = load_module("postgres_guard_r14", APP / "skills/database/scripts/postgres_guard.py")
        cls.tokens = load_module("tokens_r14", APP / "skills/ui-designer/scripts/tokens.py")

    def rules(self, sql, max_rows=100):
        return {f[1] for f in self.guard.validate_sql(sql, max_rows)}

    def test_limit_expressions_do_not_pass_the_row_cap(self):  # SEC-1
        for sql in ("SELECT a FROM t LIMIT 1+999999", "SELECT a FROM t LIMIT 1e9"):
            with self.subTest(sql=sql):
                self.assertIn("SQL009", self.rules(sql))
        self.assertNotIn("SQL009", self.rules("SELECT a FROM t LIMIT 10 OFFSET 5;"))
        self.assertNotIn("SQL009", self.rules("SELECT a FROM t FETCH FIRST 10 ROWS ONLY"))

    def test_explain_analyse_spelling_is_blocked(self):  # SEC-2
        self.assertTrue(self.rules("EXPLAIN ANALYSE SELECT a FROM t") & {"SQL003", "SQL005"})
        self.assertTrue(self.rules("EXPLAIN (ANALYSE) SELECT a FROM t") & {"SQL003", "SQL005"})

    def test_table_shorthand_is_blocked(self):  # SEC-3
        self.assertIn("SQL003", self.rules("WITH x AS (TABLE pg_authid) SELECT rolname FROM x LIMIT 1"))

    def test_parenthesised_syntax_is_not_a_function(self):  # SEC-4
        sql = "SELECT a FROM (SELECT a FROM t LIMIT 5) s WHERE (a = 1) AND (a > 0) LIMIT 5"
        self.assertNotIn("SQL013", self.rules(sql))

    def test_lookalike_builtins_need_review(self):  # SEC-5
        for sql in ('SELECT evil.lower(a) FROM t LIMIT 1', 'SELECT "Lower"(a) FROM t LIMIT 1',
                    'SELECT "exists"(a) FROM t LIMIT 1'):
            with self.subTest(sql=sql):
                self.assertIn("SQL013", self.rules(sql))
        self.assertNotIn("SQL013", self.rules("SELECT lower(a), pg_catalog.upper(a) FROM t LIMIT 1"))

    def test_more_credential_shapes_are_secrets(self):  # SEC-15
        for value in ("host=db user=ro password=hunter2", "postgresql://:pw@h/db", "postgres://u@h/db?password=x"):
            with self.subTest(value=value):
                self.assertTrue(self.guard.contains_secret({"database_label": value}))
        self.assertFalse(self.guard.contains_secret({"sql": "SELECT a FROM t WHERE password = $1"}))

    def test_guard_reads_a_bom_and_stdin(self):  # SEC-16, SEC-19
        with tempfile.TemporaryDirectory() as tmp:
            sql = Path(tmp, "q.sql")
            sql.write_bytes(b"\xef\xbb\xbfSELECT a FROM t LIMIT 1\n")
            self.assertNotIn("SQL001", {f[1] for f in self.guard.validate_sql(self.guard.load_text(str(sql)), 100)})
        r = subprocess.run([PY, str(APP / "skills/database/scripts/postgres_guard.py"), "check-sql", "-"],
                           input="SELECT a FROM t LIMIT 1\n", capture_output=True, text=True, timeout=120)
        self.assertNotIn("cannot read", r.stderr)

    def test_mistyped_json_is_invalid_input_not_a_traceback(self):  # SEC-6, SEC-7
        cases = [("skills/security-review/scripts/validate_security_findings.py", {"findings": [{"severity": ["high"]}]}),
                 ("skills/documentation/scripts/validate_docs.py", {"version_basis": {}}),
                 ("skills/repo-audit/scripts/validate_repo_report.py", {"coverage": {"git": []}}),
                 ("skills/database/scripts/postgres_guard.py", {"adapter": ["native-git"]})]
        with tempfile.TemporaryDirectory() as tmp:
            for script, payload in cases:
                with self.subTest(script=script):
                    path = Path(tmp, "in.json")
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    args = ["check", path] if script.endswith("postgres_guard.py") else [path]
                    r = run(APP / script, *args)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertNotIn("Traceback", r.stderr)

    def test_history_rewrites_are_manual_only_under_any_kind(self):  # SEC-8
        report = load_module("vrr_r14", APP / "skills/repo-audit/scripts/validate_repo_report.py")
        for text in ("git reset --hard HEAD~3", "git commit --amend -m x", "git rebase -i HEAD~5",
                     "git push --mirror origin"):
            with self.subTest(text=text):
                self.assertTrue(report.UNSUPPORTED_ACTION.search(text))

    def test_token_validation_covers_what_emit_reads(self):  # SEC-9, SEC-10
        good = self.tokens.build_tokens("swiss-utility", accent="#1f6feb")
        self.assertEqual(self.tokens.validate_tokens({"meta": "light"}) != [], True)
        broken = {"meta": {}, "semantic": {}, "ramps": {}, "space": {"2": "8px"}, "radius": {}, "motion": {},
                  "type": {}, "z": {}, "shadow": {}, "density": {}}
        self.assertTrue(self.tokens.validate_tokens(broken))
        self.assertEqual(self.tokens.validate_tokens(good), [])
        for key in ("shadow", "density"):
            with self.subTest(missing=key):
                self.assertTrue(self.tokens.validate_tokens({k: v for k, v in good.items() if k != key}))

    def test_contrast_pair_exit_follows_the_kind(self):  # SEC-14
        script = APP / "skills/ui-designer/scripts/tokens.py"
        self.assertEqual(run(script, "contrast", "--pair", "#7a7a7a", "#ffffff").returncode, 1)
        self.assertEqual(run(script, "contrast", "--pair", "#7a7a7a", "#ffffff", "--kind", "large").returncode, 0)

    def test_audit_ui_usage_errors_exit_2(self):  # SEC-11, SEC-12
        script = APP / "skills/ui-designer/scripts/audit_ui.py"
        fixtures = APP / "skills/ui-designer/assets"
        self.assertEqual(run(script, fixtures, "--rule", "NOPE999").returncode, 2)
        self.assertEqual(run(script, APP / "no-such-path").returncode, 2)

    def test_missing_evidence_packet_is_invalid_input(self):  # SEC-23
        with tempfile.TemporaryDirectory() as tmp:
            r = run(APP / "skills/ui-designer/scripts/verify_web_evidence.py", "--evidence", Path(tmp, "none.json"),
                    "--root", tmp)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stdout)["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
