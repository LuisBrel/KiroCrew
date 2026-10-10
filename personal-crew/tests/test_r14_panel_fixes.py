"""Round 14 panel fixes (scan of 2026-10-02). Offline; every app root is a temp copy."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
APP = HERE.parent

_spec = importlib.util.spec_from_file_location("pc_panel_backend_tests", HERE / "test_panel_backend.py")
PB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PB)  # puts APP on sys.path and gives make_app

from backend import core, routes  # noqa: E402
from backend.configure import run as configure_run  # noqa: E402
from backend.core import PanelError  # noqa: E402
from backend.panel import Panel  # noqa: E402
from backend.skills_fs import policy  # noqa: E402
from backend import status as S  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = PB.make_app(Path(self._tmp.name))
        self.panel = Panel(self.root)


class BodyTests(unittest.TestCase):
    def test_a_body_in_several_chunks_is_read_whole(self):
        from aiohttp import streams

        body = json.dumps({"input": "@newchannel", "name": "x" * 70_000}).encode()

        async def go():
            proto = mock.Mock(_reading_paused=False)
            reader = streams.StreamReader(proto, 2 ** 16, loop=asyncio.get_running_loop())
            req = mock.Mock(headers={"Content-Type": "application/json"}, content_length=len(body), content=reader)

            async def feed():
                for i in range(0, len(body), 8192):
                    reader.feed_data(body[i:i + 8192])
                    await asyncio.sleep(0)
                reader.feed_eof()

            task = asyncio.ensure_future(feed())
            out = await routes.read_json(req, {"input", "name"})
            await task
            return out

        self.assertEqual(len(asyncio.run(go())["name"]), 70_000)


class ParamsTests(Base):
    def test_the_last_muted_term_can_be_removed(self):
        g = next(g for g in self.panel.params.groups()["groups"] if g["id"] == "briefing.topics")
        v = dict(g["value"], muted_terms=[])
        self.panel.params.save("briefing.topics", v, g["base_sha"])
        import yaml
        tree = yaml.safe_load((self.root / "skills/briefing/config/interests.yaml").read_text(encoding="utf-8"))
        self.assertEqual(tree["muted_terms"], [])


class UndoTests(Base):
    rel = "skills/demo/references/notes.md"

    def save(self, text):
        f = self.panel.skills.read(self.rel)
        return self.panel.skills.save(self.rel, text, f["sha"])

    def text(self):
        return (self.root / self.rel).read_text(encoding="utf-8")

    def test_each_undo_goes_one_save_further_back(self):
        shipped = self.text()
        self.save("# Notes\n\nB\n")
        self.save("# Notes\n\nC\n")
        self.panel.undo(self.rel)
        self.assertIn("B", self.text())
        self.panel.undo(self.rel)
        self.assertEqual(self.text(), shipped)
        files = {f["path"]: f for f in self.panel.journal.overview()["files"]}
        self.assertFalse(files[self.rel]["can_undo"])
        with self.assertRaises(PanelError) as cm:
            self.panel.undo(self.rel)
        self.assertEqual(cm.exception.code, "nothing_to_undo")

    def test_a_save_after_an_undo_is_undone_first(self):
        self.save("# Notes\n\nB\n")
        self.panel.undo(self.rel)
        self.save("# Notes\n\nD\n")
        self.panel.undo(self.rel)
        self.assertNotIn("D", self.text())


class ConfigureTests(Base):
    def test_skill_save_validates_the_path_before_reading_it(self):
        outside = Path(self._tmp.name) / "outside.txt"
        outside.write_text("secret", encoding="utf-8")
        for path in (str(outside), "../outside.txt", "skills/demo"):
            with self.subTest(path=path):
                code, out = configure_run(["preview", "skill.save", "--args",
                                           json.dumps({"path": path, "content": "x"})], root=self.root)
                self.assertEqual(code, 1, out)
                self.assertEqual(out["code"], "bad_path")
                self.assertNotIn(str(outside), json.dumps(out))

    def test_current_sha_never_reads_outside_the_app(self):
        with self.assertRaises(PanelError):
            self.panel.journal.current_sha("../outside.txt")

    def test_the_stale_check_runs_under_the_file_lock(self):
        rel = "skills/demo/references/notes.md"
        _code, prev = configure_run(["preview", "skill.save", "--args", json.dumps({"path": rel, "content": "# x\n"})],
                                    root=self.root)
        seen = []
        real = core.lock_for

        def spy(path):
            seen.append(core.os.path.normcase(str(path)))
            return real(path)

        with mock.patch("backend.configure.lock_for", side_effect=spy):
            code, out = configure_run(["apply", "skill.save", "--args", json.dumps({"path": rel, "content": "# x\n"}),
                                       "--expect-sha", prev["base_sha"], "--approved", "yes do it"], root=self.root)
        self.assertEqual(code, 0, out)
        self.assertIn(core.os.path.normcase(str(self.root / rel)), seen)

    def test_the_lock_is_reentrant(self):
        lock = core.lock_for(self.root / "data" / "x.json")
        with lock:
            with lock:
                pass


class StatusTests(Base):
    def test_posted_24h_counts_linkedin_posts_only(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        rows = [{"event": "finish", "action": a, "time": now, "result": "match"}
                for a in ("linkedin.post", "linkedin.comment", "linkedin.reply")]
        target = self.root / S.AUDIT
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        out = S.linkedin(self.root)
        self.assertEqual(len(out["audit"]), 3)
        self.assertEqual(out["posted_24h"], 1)


class LateScanTests(Base):
    """scan-panel.md rows 3, 4, 5 and 8."""

    def test_a_journal_record_pointing_outside_the_app_is_ignored(self):
        outside = Path(self._tmp.name) / "outside.txt"
        outside.write_text("secret text", encoding="utf-8")
        self.panel.journal.append({"op": "save", "path": "../outside.txt", "old_sha": None, "new_sha": "0" * 64})
        self.assertFalse(any(r["path"] == "../outside.txt" for r in self.panel.journal.records()))
        self.assertNotIn("secret text", json.dumps(self.panel.journal.overview()))

    def test_one_bad_audit_line_does_not_break_the_linkedin_page(self):
        target = self.root / S.AUDIT
        target.parent.mkdir(parents=True, exist_ok=True)
        rows = [{"event": "finish", "time": "2026-10-02T07:00:00", "site": "linkedin", "name": "post"},
                {"event": "finish", "time": "2026-10-02T07:00:00Z", "site": 7, "name": "post"}]
        target.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        out = S.linkedin(self.root)
        self.assertEqual(len(out["audit"]), 2)
        self.assertEqual(out["posted_24h"], 0)

    def test_an_empty_interests_file_is_reported_not_a_500(self):
        (self.root / "skills/briefing/config/interests.yaml").write_text("", encoding="utf-8")
        groups = {g["id"]: g for g in self.panel.params.groups()["groups"]}
        self.assertIn("error", groups["briefing.topics"])
        with self.assertRaises(PanelError) as cm:
            self.panel.params.preview("briefing.topics", {"topics": [], "muted_terms": []}, None)
        self.assertEqual(cm.exception.code, "invalid")

    def test_a_missing_args_file_is_a_json_error(self):
        code, out = configure_run(["preview", "skill.save", "--args-file", str(Path(self._tmp.name) / "nope.json")],
                                  root=self.root)
        self.assertEqual(code, 2, out)
        self.assertEqual(out["code"], "bad_args")


class SkillsListTests(Base):
    def test_the_shared_setup_skill_is_listed_read_only(self):
        d = self.root / "setup" / "session-folders"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(PB.SKILL.format(n="session-folders"), encoding="utf-8", newline="\n")
        keys = {s["key"]: s for s in self.panel.skills.list()["skills"]}
        self.assertIn("setup/session-folders", keys)
        self.assertFalse(keys["setup/session-folders"]["editable"])
        self.assertFalse(policy(("setup", "session-folders", "SKILL.md"))[0])
        self.assertIn("'shared'", (APP / "ui" / "panel.mjs").read_text(encoding="utf-8"))

    def test_an_env_example_file_is_text(self):
        (self.root / "skills" / "demo" / "references" / "sample.env.example").write_text("A=1\n", encoding="utf-8")
        f = self.panel.skills.read("skills/demo/references/sample.env.example")
        self.assertNotEqual(f["kind"], "binary")


if __name__ == "__main__":
    unittest.main()
