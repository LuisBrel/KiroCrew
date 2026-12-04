"""The ego-browser "post for me" switch (tools/autopost.py): default OFF, Luis-only ON, fail closed.

Round 12 (Luis, 2026-10-01 21:41): even ON, a post happens only on his request, after
he has seen the exact draft and said yes to it; `begin` needs that yes bound to the
text's sha256. ON only removes the hand-off.

Offline only: no browser, no Ego Lite, no network. Every test works in a temporary
data folder passed straight to the functions, so nothing touches the app's real
data/. MutationTests re-load autopost.py with one guard broken and check that the
matching probe stops passing, so every guard here is load-bearing.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "vendor-skills" / "ego-browser"
TOOL = SKILL / "tools" / "autopost.py"
FIXTURES = SKILL / "references" / "linkedin" / "fixtures"
NOW = datetime(2026, 10, 1, 18, 0, tzinfo=timezone.utc)
URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
TEXT = "Thanks for the clear walkthrough.\nThe part on caching saved me an hour."
QUOTE = "yes, post it"
MARKERS = ("KIROCREW_SESSION_KEY", "KIROCREW_HOOK_EVENT")
_ENV = mock.patch.dict(os.environ)


def setUpModule() -> None:
    """Run as an attended session, whatever shell runs the suite (a cron or a subagent sets these)."""
    _ENV.start()
    for name in MARKERS:
        os.environ.pop(name, None)


def tearDownModule() -> None:
    _ENV.stop()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def yes(text: str = TEXT, quote: str = QUOTE) -> dict:
    """Luis's yes on this exact text, the way begin takes it."""
    return {"approved_sha": sha(text), "approval_quote": quote}


def load(source: str | None = None):
    if source is None:
        spec = importlib.util.spec_from_file_location("pc_autopost", TOOL)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module.__name__] = module
        spec.loader.exec_module(module)
        return module
    module = types.ModuleType("pc_autopost_mutant")
    module.__file__ = str(TOOL)
    sys.modules[module.__name__] = module
    exec(compile(source, str(TOOL), "exec"), module.__dict__)
    return module


AP = load()
SOURCE = TOOL.read_text(encoding="utf-8")


class Stream(io.StringIO):
    """A text stream that says whether it is a terminal."""

    def __init__(self, text: str = "", tty: bool = True) -> None:
        super().__init__(text)
        self.tty = tty

    def isatty(self) -> bool:
        return self.tty


def switch_on(mod, data, actions=("youtube.comment",), window="2h", cap=5, now=NOW, sites=()):
    out = Stream()
    code = mod.turn_on(list(actions), list(sites), window, cap, data_dir=data, now=now,
                       stdin=Stream(f"post for me {window}\n"), stdout=out)
    return code, out.getvalue()


def state_file(data: Path) -> dict:
    return json.loads((data / "autopost.json").read_text(encoding="utf-8"))


def audit(data: Path) -> list[dict]:
    path = data / "autopost-audit.jsonl"
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


def is_off(mod, data: Path, now=NOW) -> bool:
    return not mod.read_state(data, now, mod.eligible_actions()).on


def write(path: Path, text: str) -> Path:
    path.write_bytes(text.encode("utf-8"))
    return path


def one_autopost(mod, data: Path, now=NOW, action="youtube.comment", text=TEXT, observed=None):
    """check -> begin -> (click) -> finish, the way a pack recipe runs it."""
    work = data.parent
    text_file = write(work / f"text-{now.timestamp()}.txt", text)
    preview = write(work / f"preview-{now.timestamp()}.txt", f"Ready: {action}\nWhat: {text}\nWhere: {URL}\n")
    decision, ticket = mod.begin(action, text_path=text_file, preview_path=preview, target=URL,
                                 data_dir=data, now=now, **yes(text))
    if not decision.allowed:
        return decision, None, None
    seen = write(work / f"seen-{now.timestamp()}.txt", observed if observed is not None else f"Comments\n{text}\nReply")
    return decision, ticket, mod.finish(ticket, observed_path=seen, data_dir=data, now=now + timedelta(seconds=5))


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name)
        self.data = self.work / "data" / "ego-browser"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def put_state(self, **fields) -> None:
        base = {"version": 1, "enabled": True, "actions": ["youtube.comment"], "max_per_day": 5,
                "on_at": AP.iso(NOW - timedelta(minutes=1)), "expires_at": AP.iso(NOW + timedelta(hours=1)),
                "set_by": "autopost.py on"}
        base.update(fields)
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "autopost.json").write_text(json.dumps(base), encoding="utf-8")


class DefaultOffTests(Base):
    def test_missing_file_is_off_for_every_eligible_action(self) -> None:
        for action in AP.eligible_actions():
            decision = AP.decide(action, data_dir=self.data, now=NOW)
            self.assertFalse(decision.allowed, action)
            self.assertEqual(decision.code, 1)
        self.assertFalse((self.data / "autopost.json").exists(), "a read must not create the switch file")

    def test_no_switch_file_ships_in_the_skill(self) -> None:
        self.assertEqual([p for p in SKILL.rglob("autopost.json")], [])

    def test_outside_the_app_is_off(self) -> None:
        self.assertFalse(AP.decide("youtube.comment", data_dir=None, now=NOW).allowed)
        self.assertIsNone(AP.default_data_dir(self.work / "loose" / "ego-browser"))

    def test_default_folder_is_the_apps_data_folder(self) -> None:
        self.assertEqual(AP.default_data_dir(), ROOT.resolve() / "data" / "ego-browser")

    def test_malformed_files_are_off_and_rewritten_off(self) -> None:
        cases = {
            "not json": "{nope",
            "a list": "[]",
            "enabled is a string": dict(enabled="yes"),
            "unknown version": dict(version=2),
            "no expiry": dict(expires_at=None),
            "48 h window": dict(expires_at=AP.iso(NOW + timedelta(hours=47))),
            "cap 0": dict(max_per_day=0),
            "cap 99": dict(max_per_day=99),
            "cap true": dict(max_per_day=True),
            "hand-written": dict(set_by="me"),
            "ineligible action": dict(actions=["gmail.trash"]),
            "no actions": dict(actions=[]),
            "on in the future": dict(on_at=AP.iso(NOW + timedelta(hours=1)), expires_at=AP.iso(NOW + timedelta(hours=2))),
            "naive time": dict(expires_at="2026-10-01T19:00:00"),
        }
        for name, change in cases.items():
            with self.subTest(name):
                if isinstance(change, str):
                    self.data.mkdir(parents=True, exist_ok=True)
                    (self.data / "autopost.json").write_text(change, encoding="utf-8")
                else:
                    if "expires_at" in change and change["expires_at"] is None:
                        self.put_state()
                        data = state_file(self.data)
                        del data["expires_at"]
                        (self.data / "autopost.json").write_text(json.dumps(data), encoding="utf-8")
                    else:
                        self.put_state(**change)
                self.assertTrue(is_off(AP, self.data), name)
                decision = AP.decide("youtube.comment", data_dir=self.data, now=NOW)
                self.assertFalse(decision.allowed, name)
                self.assertTrue(decision.switched_off, name)
                self.assertIs(state_file(self.data)["enabled"], False, name)

    def test_status_says_off(self) -> None:
        out = Stream()
        self.assertEqual(AP.main(["status"], data_dir=self.data, now=NOW, stdout=out), 0)
        self.assertIn("autopost: OFF", out.getvalue())


class SwitchOnTests(Base):
    def test_on_from_a_pipe_is_refused(self) -> None:
        for stdin_tty, stdout_tty in ((False, True), (True, False), (False, False)):
            out = Stream(tty=stdout_tty)
            code = AP.turn_on(["youtube.comment"], [], "2h", 5, data_dir=self.data, now=NOW,
                              stdin=Stream("post for me 2h\n", tty=stdin_tty), stdout=out)
            self.assertEqual(code, 1)
            self.assertIn("interactive terminal", out.getvalue())
            self.assertFalse((self.data / "autopost.json").exists())

    def test_on_through_main_from_a_pipe_is_refused(self) -> None:
        out = Stream(tty=False)
        code = AP.main(["on", "--actions", "youtube.comment"], data_dir=self.data, now=NOW,
                       stdin=Stream("post for me 2h\n", tty=False), stdout=out)
        self.assertEqual(code, 1)
        self.assertFalse((self.data / "autopost.json").exists())

    def test_agent_shell_cannot_turn_it_on(self) -> None:
        """The real CLI, run the way an agent's shell runs it (stdin a pipe), in a copy of the app."""
        app = self.work / "app"
        shutil.copytree(SKILL, app / "vendor-skills" / "ego-browser", ignore=shutil.ignore_patterns("__pycache__"))
        (app / "app.json").write_text("{}", encoding="utf-8")
        proc = subprocess.run([sys.executable, "-B", "tools/autopost.py", "on", "--actions", "youtube.comment"],
                              cwd=app / "vendor-skills" / "ego-browser", input="post for me 2h\n",
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("interactive terminal", proc.stdout)
        self.assertFalse((app / "data" / "ego-browser" / "autopost.json").exists())
        status = subprocess.run([sys.executable, "-B", "tools/autopost.py", "status"],
                                cwd=app / "vendor-skills" / "ego-browser", capture_output=True, text=True, timeout=60)
        self.assertIn("autopost: OFF", status.stdout)

    def test_wrong_phrase_keeps_it_off(self) -> None:
        for typed in ("", "yes", "post for me", "post for me 3h", "POST FOR ME 2H"):
            code = AP.turn_on(["youtube.comment"], [], "2h", 5, data_dir=self.data, now=NOW,
                              stdin=Stream(typed + "\n"), stdout=Stream())
            self.assertEqual(code, 1, typed)
        self.assertFalse((self.data / "autopost.json").exists())

    def test_only_eligible_actions_can_be_switched_on(self) -> None:
        for actions, sites in ((["gmail.trash"], []), (["generic-site.buy"], []), (["linkedin.connect"], []),
                               ([], ["arxiv"]), ([], [])):
            code, out = switch_on(AP, self.data, actions=actions, sites=sites)
            self.assertEqual(code, 1, (actions, sites, out))
        self.assertFalse((self.data / "autopost.json").exists())

    def test_window_and_cap_limits(self) -> None:
        for window in ("25h", "4m", "2d", "0h", "1441m"):
            self.assertEqual(switch_on(AP, self.data, window=window)[0], 1, window)
        for cap in (0, 11):
            self.assertEqual(switch_on(AP, self.data, cap=cap)[0], 1, cap)
        self.assertEqual(switch_on(AP, self.data, window="24h")[0], 0)
        self.assertEqual(AP.parse_window("90m"), timedelta(minutes=90))

    def test_on_is_scoped_to_what_luis_named(self) -> None:
        code, out = switch_on(AP, self.data, actions=["youtube.comment"])
        self.assertEqual(code, 0, out)
        data = state_file(self.data)
        self.assertEqual(data["actions"], ["youtube.comment"])
        self.assertEqual(AP.parse_iso(data["expires_at"]), NOW + timedelta(hours=2))
        self.assertTrue(AP.decide("youtube.comment", data_dir=self.data, now=NOW).allowed)
        refused = AP.decide("gmail.send", data_dir=self.data, now=NOW)
        self.assertFalse(refused.allowed)
        self.assertIn("not for gmail.send", refused.reason)
        self.assertEqual(audit(self.data)[-1]["event"], "on")

    def test_sites_expand_to_their_eligible_actions(self) -> None:
        code, out = switch_on(AP, self.data, actions=[], sites=["linkedin"])
        self.assertEqual(code, 0, out)
        self.assertEqual(state_file(self.data)["actions"], ["linkedin.comment", "linkedin.post", "linkedin.reply"])
        self.assertIn("User Agreement 8.2", out)


class GateTests(Base):
    def test_expired_is_refused_and_flipped_off(self) -> None:
        self.assertEqual(switch_on(AP, self.data, window="5m")[0], 0)
        later = NOW + timedelta(minutes=6)
        decision = AP.decide("youtube.comment", data_dir=self.data, now=later)
        self.assertFalse(decision.allowed)
        self.assertTrue(decision.switched_off)
        self.assertEqual(decision.code, 3)
        self.assertIn("expired", state_file(self.data)["off_reason"])

    def test_daily_cap_switches_off(self) -> None:
        self.assertEqual(switch_on(AP, self.data, cap=2)[0], 0)
        _, _, first = one_autopost(AP, self.data, now=NOW)
        self.assertTrue(first.allowed)
        self.assertFalse(first.switched_off)
        _, _, second = one_autopost(AP, self.data, now=NOW + timedelta(minutes=2), text=TEXT + " Thanks again.")
        self.assertTrue(second.allowed)
        self.assertTrue(second.switched_off, "reaching the cap switches it off")
        self.assertTrue(is_off(AP, self.data, NOW + timedelta(minutes=3)))

    def test_cap_counts_the_last_24_hours_across_windows(self) -> None:
        self.put_state(max_per_day=2)
        for minutes in (30, 20):
            t = AP.iso(NOW - timedelta(minutes=minutes))
            for event in ("begin", "finish"):
                AP._append_audit(self.data, {"time": t, "event": event, "ticket": f"t{minutes}", "site": "youtube",
                                             "action": "youtube.comment", "sha256": "x", "target": URL, "result": "ok"})
        decision = AP.decide("youtube.comment", data_dir=self.data, now=NOW)
        self.assertFalse(decision.allowed)
        self.assertTrue(decision.switched_off)
        self.assertIn("daily cap", state_file(self.data)["off_reason"])

    def test_one_linkedin_post_a_day(self) -> None:
        self.put_state(actions=["linkedin.post", "linkedin.comment"])
        t = AP.iso(NOW - timedelta(hours=3))
        for event in ("begin", "finish"):
            AP._append_audit(self.data, {"time": t, "event": event, "ticket": "p1", "site": "linkedin",
                                         "action": "linkedin.post", "sha256": "x", "target": URL, "result": "match"})
        refused = AP.decide("linkedin.post", data_dir=self.data, now=NOW)
        self.assertFalse(refused.allowed)
        self.assertFalse(refused.switched_off)
        self.assertTrue(AP.decide("linkedin.comment", data_dir=self.data, now=NOW).allowed)

    def test_pacing_gap(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        _, _, result = one_autopost(AP, self.data)
        self.assertTrue(result.allowed)
        soon = AP.decide("youtube.comment", data_dir=self.data, now=NOW + timedelta(seconds=20))
        self.assertFalse(soon.allowed)
        self.assertFalse(soon.switched_off)
        self.assertTrue(AP.decide("youtube.comment", data_dir=self.data, now=NOW + timedelta(seconds=60)).allowed)

    def test_a_click_must_be_read_back(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        text = write(self.work / "t.txt", TEXT)
        preview = write(self.work / "p.txt", f"What: {TEXT}")
        decision, _ticket = AP.begin("youtube.comment", text_path=text, preview_path=preview, target=URL,
                                     data_dir=self.data, now=NOW, **yes())
        self.assertTrue(decision.allowed)
        waiting = AP.decide("youtube.comment", data_dir=self.data, now=NOW + timedelta(minutes=2))
        self.assertFalse(waiting.allowed)
        self.assertIn("read back ticket", waiting.reason)
        stale = AP.decide("youtube.comment", data_dir=self.data, now=NOW + timedelta(minutes=11))
        self.assertTrue(stale.switched_off)

    def test_never_eligible_even_when_on(self) -> None:
        self.put_state(actions=["youtube.comment"])
        for action in ("gmail.trash", "gmail.settings-change", "gmail.unsubscribe", "google-drive-docs.share",
                       "google-drive-docs.change-access", "generic-site.buy", "generic-site.sign-in",
                       "generic-site.delete", "generic-site.post-or-comment", "youtube.subscribe",
                       "linkedin.connect", "linkedin.message", "nosuchsite.thing"):
            decision = AP.decide(action, data_dir=self.data, now=NOW)
            self.assertFalse(decision.allowed, action)
            self.assertIn("never eligible", decision.reason, action)

    def test_never_list_covers_the_dangerous_kinds(self) -> None:
        dangerous = ["gmail.trash", "gmail.block-sender", "gmail.unsubscribe", "gmail.settings-change", "gmail.filter",
                     "google-drive-docs.share", "google-drive-docs.change-access", "google-drive-docs.trash",
                     "google-drive-docs.upload", "generic-site.buy", "generic-site.sign-in", "generic-site.delete",
                     "generic-site.change-setting", "youtube.playlist-delete", "youtube.studio-visibility",
                     "youtube.subscribe", "youtube.like", "google-scholar.settings-change",
                     "google-calendar-tasks-contacts-forms.event-delete", "google-calendar-tasks-contacts-forms.contacts-merge",
                     "linkedin.connect", "linkedin.message", "linkedin.react", "linkedin.apply", "linkedin.dm"]
        for action in dangerous:
            self.assertTrue(AP.NEVER.search(action.split(".", 1)[1]), action)
        for action in AP.eligible_actions():
            self.assertFalse(AP.NEVER.search(action.split(".", 1)[1]), action)

    def test_table_cannot_make_a_dangerous_or_low_tier_action_eligible(self) -> None:
        table = json.loads((SKILL / "tools" / "sites" / "tiers.json").read_text(encoding="utf-8"))
        for bad in ("gmail.trash", "gmail.draft", "linkedin.connect", "nosuchsite.post", "gmail"):
            with self.subTest(bad):
                changed = json.loads(json.dumps(table))
                changed["autopost_eligible"][bad] = "planted"
                with self.assertRaises(ValueError):
                    AP.eligible_actions(changed)

    def test_eligible_actions_are_t2_publish_actions(self) -> None:
        eligible = AP.eligible_actions()
        self.assertEqual(set(eligible), {"gmail.send", "youtube.comment", "linkedin.post", "linkedin.comment",
                                         "linkedin.reply"})
        for action in eligible:
            if not action.startswith("linkedin."):
                self.assertEqual(AP.TIERS.tier_of(action), "T2", action)

    def test_bulk_is_refused(self) -> None:
        self.put_state(actions=["gmail.send"])
        for count, recipients in ((2, 1), (1, 2), (1, 0), (0, 1), (5, 5)):
            decision = AP.decide("gmail.send", data_dir=self.data, now=NOW, count=count, recipients=recipients)
            self.assertFalse(decision.allowed, (count, recipients))
            self.assertIn("bulk", decision.reason)
        self.assertTrue(AP.decide("gmail.send", data_dir=self.data, now=NOW).allowed)

    def test_unexpected_error_switches_off(self) -> None:
        self.put_state()
        with mock.patch.object(AP, "read_audit", side_effect=RuntimeError("disk on fire")):
            decision = AP.decide("youtube.comment", data_dir=self.data, now=NOW)
        self.assertTrue(decision.switched_off)
        self.assertIn("unexpected error", state_file(self.data)["off_reason"])

    def test_corrupt_audit_switches_off(self) -> None:
        self.put_state()
        (self.data / "autopost-audit.jsonl").write_text("{broken\n", encoding="utf-8")
        decision = AP.decide("youtube.comment", data_dir=self.data, now=NOW)
        self.assertTrue(decision.switched_off)
        self.assertTrue(is_off(AP, self.data))


class FlowTests(Base):
    def test_begin_writes_the_audit_line_and_the_preview(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        decision, ticket, result = one_autopost(AP, self.data)
        self.assertTrue(decision.allowed)
        self.assertTrue(result.allowed, result.reason)
        begin, finish = [e for e in audit(self.data) if e["event"] in ("begin", "finish")]
        sha = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()
        for entry in (begin, finish):
            self.assertEqual({k: entry[k] for k in ("site", "action", "sha256", "target")},
                             {"site": "youtube", "action": "youtube.comment", "sha256": sha, "target": URL})
            self.assertTrue(AP.parse_iso(entry["time"]))
        self.assertEqual((begin["result"], finish["result"]), ("clicking", "match"))
        self.assertEqual((self.data / "previews" / f"{ticket}.text.txt").read_text(encoding="utf-8"), TEXT)
        self.assertIn(TEXT, (self.data / "previews" / f"{ticket}.preview.txt").read_text(encoding="utf-8"))

    def test_readback_mismatch_switches_off(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        _, _, result = one_autopost(AP, self.data, observed="Comments\nThanks for the clear walk\nReply")
        self.assertFalse(result.allowed)
        self.assertEqual(result.code, 3)
        self.assertEqual(audit(self.data)[-2]["result"], "mismatch")
        self.assertTrue(is_off(AP, self.data, NOW + timedelta(minutes=1)))

    def test_begin_needs_a_preview_of_the_exact_text_and_an_https_target(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        text = write(self.work / "t.txt", TEXT)
        wrong = write(self.work / "p.txt", "What: something else")
        decision, ticket = AP.begin("youtube.comment", text_path=text, preview_path=wrong, target=URL,
                                    data_dir=self.data, now=NOW, **yes())
        self.assertFalse(decision.allowed)
        self.assertIsNone(ticket)
        right = write(self.work / "q.txt", f"What: {TEXT}")
        for target in ("http://example.com/x", "", "javascript:alert(1)"):
            self.assertFalse(AP.begin("youtube.comment", text_path=text, preview_path=right, target=target,
                                      data_dir=self.data, now=NOW, **yes())[0].allowed, target)
        self.assertEqual([e for e in audit(self.data) if e["event"] == "begin"], [])

    def test_finish_for_an_unknown_ticket_switches_off(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        seen = write(self.work / "seen.txt", TEXT)
        self.assertTrue(AP.finish("nope", observed_path=seen, data_dir=self.data, now=NOW).switched_off)
        self.assertTrue(is_off(AP, self.data))

    def test_linkedin_composer_mismatch_before_the_click_switches_off(self) -> None:
        self.assertEqual(switch_on(AP, self.data, actions=["linkedin.comment"])[0], 0)
        text = write(self.work / "c.txt", "Good point on caching.")
        preview = write(self.work / "c.preview.txt", "----- exact text -----\nGood point on caching.\n----- end -----")
        bad = write(self.work / "rb.json", json.dumps({"source": "quill", "quillText": "ood point on caching.\n",
                                                       "blocks": ["ood point on caching."]}))
        decision, _ = AP.begin("linkedin.comment", text_path=text, preview_path=preview, target=URL,
                               readback_path=bad, data_dir=self.data, now=NOW, **yes("Good point on caching."))
        self.assertTrue(decision.switched_off)
        self.assertTrue(is_off(AP, self.data))

    def test_linkedin_needs_a_composer_readback(self) -> None:
        self.assertEqual(switch_on(AP, self.data, actions=["linkedin.comment"])[0], 0)
        text = write(self.work / "c.txt", "Good point on caching.")
        preview = write(self.work / "c.preview.txt", "Good point on caching.")
        decision, _ = AP.begin("linkedin.comment", text_path=text, preview_path=preview, target=URL,
                               data_dir=self.data, now=NOW, **yes("Good point on caching."))
        self.assertFalse(decision.allowed)
        self.assertIn("--readback", decision.reason)
        good = write(self.work / "rb.json", json.dumps({"source": "quill", "quillText": "Good point on caching.\n",
                                                        "blocks": ["Good point on caching."]}))
        decision, ticket = AP.begin("linkedin.comment", text_path=text, preview_path=preview, target=URL,
                                    readback_path=good, data_dir=self.data, now=NOW, **yes("Good point on caching."))
        self.assertTrue(decision.allowed, decision.reason)
        self.assertTrue(ticket)

    def test_linkedin_post_must_lint_clean(self) -> None:
        self.assertEqual(switch_on(AP, self.data, actions=["linkedin.post"])[0], 0)
        for fixture, allowed in (("slop-post.txt", False), ("clean-post.txt", True)):
            with self.subTest(fixture):
                formatted = AP.FORMAT.format_text((FIXTURES / fixture).read_text(encoding="utf-8")).text
                text = write(self.work / f"{fixture}.out", formatted)
                preview = write(self.work / f"{fixture}.preview", formatted)
                readback = write(self.work / f"{fixture}.json",
                                 json.dumps({"source": "quill", "quillText": formatted + "\n",
                                             "blocks": formatted.split("\n")}))
                decision, _ = AP.begin("linkedin.post", text_path=text, preview_path=preview, target=URL,
                                       readback_path=readback, data_dir=self.data, now=NOW, **yes(formatted))
                self.assertEqual(decision.allowed, allowed, decision.reason)
                self.assertFalse(decision.switched_off)


class SwitchOffTests(Base):
    def test_off_works_from_every_state_without_confirmation(self) -> None:
        setups = {"on": lambda: switch_on(AP, self.data), "malformed": lambda: self.put_state(enabled="yes"),
                  "missing": lambda: None}
        for name, setup in setups.items():
            with self.subTest(name):
                shutil.rmtree(self.data, ignore_errors=True)
                setup()
                out = Stream(tty=False)
                self.assertEqual(AP.main(["off"], data_dir=self.data, now=NOW, stdin=Stream("", tty=False),
                                         stdout=out), 0)
                self.assertIn("autopost: OFF", out.getvalue())
                self.assertIs(state_file(self.data)["enabled"], False)
                self.assertFalse(AP.decide("youtube.comment", data_dir=self.data, now=NOW).allowed)

    def test_off_falls_back_to_deleting_the_file(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        with mock.patch.object(AP, "_write_json", side_effect=OSError("read-only")):
            self.assertEqual(AP.turn_off(self.data, "", NOW, Stream()), 0)
        self.assertFalse((self.data / "autopost.json").exists())
        self.assertTrue(is_off(AP, self.data))

    def test_off_outside_the_app_is_harmless(self) -> None:
        self.assertEqual(AP.main(["off"], data_dir=None, now=NOW, stdout=Stream()), 0)


class OffPathUnchangedTests(Base):
    """With the switch OFF the round-9/10 flow is untouched: no tool on that path reads the switch."""

    def test_default_flow_tools_do_not_read_the_switch(self) -> None:
        for rel in ("tools/sites/tiers.py", "tools/sites/readback.py", "tools/sites/urls.py", "tools/sites/lint_pack.py",
                    "tools/linkedin/format_post.py", "tools/linkedin/lint_post.py", "tools/linkedin/state.py",
                    "tools/linkedin/composer_readback.js", "tools/run_ego.py", "tools/preflight_ego_browser.py"):
            self.assertNotIn("autopost", (SKILL / rel).read_text(encoding="utf-8"), rel)

    def test_tier_gate_ignores_the_switch(self) -> None:
        self.put_state(actions=["gmail.send", "youtube.comment"])
        self.assertTrue(AP.decide("gmail.send", data_dir=self.data, now=NOW).allowed)
        for action in ("gmail.send", "youtube.comment"):
            decision = AP.TIERS.gate(action, task_authorized=True)
            self.assertFalse(decision.allowed, action)
            self.assertIn("Luis's explicit yes", decision.reason)
        self.assertEqual(sum(len(a) for a in AP.TIERS.load()["sites"].values()), 153)

    def test_off_refusal_sends_the_agent_to_the_normal_flow(self) -> None:
        decision = AP.decide("gmail.send", data_dir=self.data, now=NOW)
        self.assertIn("preview, Luis's yes, hand-off", decision.reason)


class OnlyTheCliWritesOnTests(unittest.TestCase):
    def test_enabled_true_is_written_in_one_place(self) -> None:
        writers = []
        for path in SKILL.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for func in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))] + [tree]:
                for node in ast.walk(func):
                    if isinstance(node, ast.Dict):
                        for key, value in zip(node.keys, node.values):
                            if (isinstance(key, ast.Constant) and key.value == "enabled"
                                    and isinstance(value, ast.Constant) and value.value is True):
                                writers.append((path.relative_to(SKILL).as_posix(), getattr(func, "name", "<module>")))
        innermost = {w for w in writers if w[1] != "<module>"}
        self.assertEqual(innermost, {("tools/autopost.py", "turn_on")})

    def test_turn_on_is_reached_only_from_the_on_command(self) -> None:
        tree = ast.parse(SOURCE)
        callers = [f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)
                   for n in ast.walk(f) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "turn_on"]
        self.assertEqual(callers, ["main"])
        self.assertNotIn("--data-dir", SOURCE)
        # The only environment the tool reads is KiroCrew's unattended marker, in one function.
        func = next(f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name == "unattended_reason")
        rest = SOURCE.split('"""', 2)[2].replace(ast.get_source_segment(SOURCE, func), "")
        self.assertNotIn("environ", rest)
        self.assertEqual(set(re.findall(r"KIROCREW_[A-Z_]+", SOURCE)), set(MARKERS))

    def test_no_other_file_writes_the_switch(self) -> None:
        for path in SKILL.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".js", ".sh") and path != TOOL:
                self.assertNotIn("autopost.json", path.read_text(encoding="utf-8", errors="replace"), path)

    def test_agent_commands_never_turn_it_on_or_widen_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data" / "ego-browser"
            work = Path(tmp)
            text, preview = write(work / "t.txt", TEXT), write(work / "p.txt", TEXT)
            seen = write(work / "s.txt", TEXT)
            keep_on = [["status"], ["check", "youtube.comment"], ["check", "gmail.send", "--count", "3"],
                       ["check", "gmail.send"], ["draft", "--text", str(text)],
                       ["begin", "youtube.comment", "--text", str(text), "--preview", str(preview), "--target", URL,
                        "--approved-sha", sha(TEXT), "--approval-quote", QUOTE]]
            switch_off = [["finish", "nope", "--observed", str(seen)], ["off"]]
            for argv in keep_on + switch_off:
                AP.main(argv, data_dir=data, now=NOW, stdin=Stream("post for me 2h\n"), stdout=Stream())
                self.assertTrue(is_off(AP, data), argv)
            shutil.rmtree(data)
            switch_on(AP, data, actions=["youtube.comment"])
            before = state_file(data)
            for argv in keep_on:
                AP.main(argv, data_dir=data, now=NOW, stdin=Stream("post for me 2h\n"), stdout=Stream())
                self.assertEqual(state_file(data), before, argv)
            for argv in switch_off:
                AP.main(argv, data_dir=data, now=NOW, stdin=Stream("post for me 2h\n"), stdout=Stream())
                self.assertTrue(is_off(AP, data), argv)


class WiringTests(unittest.TestCase):
    def test_router_points_at_the_rules_and_stays_small(self) -> None:
        router = (SKILL / "SKILL.md").read_bytes()
        self.assertLessEqual(len(router), 8 * 1024)
        self.assertEqual(router.decode("utf-8").count("`references/autopost.md`"), 1)

    def test_rules_name_the_commands_and_every_eligible_action(self) -> None:
        text = (SKILL / "references" / "autopost.md").read_text(encoding="utf-8")
        for command in ("python3 tools/autopost.py status", "python3 tools/autopost.py off",
                        "python3 tools/autopost.py on", "tools/autopost.py check", "tools/autopost.py begin",
                        "tools/autopost.py finish"):
            self.assertIn(command, text)
        for action in AP.eligible_actions():
            self.assertIn(f"`{action}`", text)
        self.assertIn("This guards against mistakes, not against an agent deliberately editing these files.", text)

    def test_normal_flow_docs_name_the_one_exception(self) -> None:
        for rel in ("references/sites/common.md", "references/linkedin/browser-ops.md", "references/linkedin/desk.md"):
            self.assertIn("references/autopost.md", (SKILL / rel).read_text(encoding="utf-8"), rel)

    def test_refresh_never_writes_the_rules(self) -> None:
        spec = importlib.util.spec_from_file_location("pc_autopost_refresh", SKILL / "tools" / "refresh_ego_browser.py")
        refresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(refresh)
        self.assertTrue(refresh.is_protected("references/autopost.md"))
        self.assertTrue(refresh.is_protected("tools/autopost.py"))
        self.assertIn("references/autopost.md", refresh.protected_digest(SKILL))


class OnDemandTests(Base):
    """Round 12: even ON, a post needs Luis's request and his yes on its exact text."""

    def begin(self, text=TEXT, markers=None, now=NOW, **approval):
        text_file = write(self.work / "t.txt", text)
        preview = write(self.work / "p.txt", f"What: {text}")
        return AP.begin("youtube.comment", text_path=text_file, preview_path=preview, target=URL,
                        data_dir=self.data, now=now, markers=markers, **approval)

    def begun(self) -> list[dict]:
        return [e for e in audit(self.data) if e["event"] == "begin"]

    def test_begin_refuses_without_an_approval(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        for approval in ({}, {"approval_quote": QUOTE}, {"approved_sha": None, "approval_quote": QUOTE},
                         {"approved_sha": "", "approval_quote": QUOTE}, {"approved_sha": "abc", "approval_quote": QUOTE},
                         {"approved_sha": sha(TEXT) + "0", "approval_quote": QUOTE}):
            with self.subTest(approval):
                decision, ticket = self.begin(**approval)
                self.assertFalse(decision.allowed)
                self.assertFalse(decision.switched_off)
                self.assertIsNone(ticket)
                self.assertIn("no approval", decision.reason)
        self.assertEqual(self.begun(), [])
        self.assertFalse(is_off(AP, self.data), "a missing yes refuses the post, not the switch")

    def test_begin_refuses_an_approval_for_another_text(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        decision, ticket = self.begin(**yes("Thanks for the walkthrough."))
        self.assertFalse(decision.allowed)
        self.assertIsNone(ticket)
        self.assertIn("another text", decision.reason)
        self.assertEqual(self.begun(), [])

    def test_an_edit_after_the_yes_needs_a_new_yes(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        approval = yes(TEXT)
        edited = TEXT + " Edited after the yes."
        decision, _ = self.begin(text=edited, **approval)
        self.assertFalse(decision.allowed)
        self.assertIn("another text", decision.reason)
        decision, ticket = self.begin(text=edited, **yes(edited))
        self.assertTrue(decision.allowed, decision.reason)
        self.assertTrue(ticket)

    def test_the_quote_must_carry_his_words(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        for quote in ("", "   ", "\n", "x" * 501, None):
            with self.subTest(repr(quote)[:20]):
                decision, _ = self.begin(approved_sha=sha(TEXT), approval_quote=quote)
                self.assertFalse(decision.allowed)
                self.assertIn("--approval-quote", decision.reason)
        self.assertTrue(self.begin(**yes(quote="ok"))[0].allowed)

    def test_a_yes_covers_one_post(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        _, _, first = one_autopost(AP, self.data)
        self.assertTrue(first.allowed, first.reason)
        later = NOW + timedelta(minutes=2)
        self.assertTrue(AP.decide("youtube.comment", data_dir=self.data, now=later).allowed)
        decision, _ = self.begin(now=later, **yes())
        self.assertFalse(decision.allowed)
        self.assertIn("already autoposted", decision.reason)
        self.assertTrue(self.begin(text="A different comment.", now=later, **yes("A different comment."))[0].allowed)

    def test_on_plus_yes_passes_and_the_audit_line_carries_sha_and_quote(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        quote = "Sí, publícalo tal cual"
        decision, ticket = self.begin(**yes(quote=f"  {quote} "))
        self.assertTrue(decision.allowed, decision.reason)
        [entry] = self.begun()
        self.assertEqual(entry["ticket"], ticket)
        self.assertEqual(entry["sha256"], sha(TEXT))
        self.assertEqual(entry["approved_sha"], sha(TEXT))
        self.assertEqual(entry["approval_quote"], quote)
        raw = (self.data / "autopost-audit.jsonl").read_text(encoding="utf-8")
        self.assertIn(quote, raw, "the quote is stored as written, not escaped")

    def test_uppercase_sha_is_the_same_yes(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        self.assertTrue(self.begin(approved_sha=sha(TEXT).upper(), approval_quote=QUOTE)[0].allowed)

    def test_off_path_unchanged(self) -> None:
        decision, ticket = self.begin(**yes())
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.code, 1)
        self.assertIsNone(ticket)
        self.assertIn("preview, Luis's yes, hand-off", decision.reason)
        self.assertFalse((self.data / "autopost.json").exists())
        self.assertFalse((self.data / "autopost-audit.jsonl").exists())

    def test_unattended_runs_are_refused_and_switch_off(self) -> None:
        cases = [{"KIROCREW_SESSION_KEY": key} for key in ("cron:3b1f", "cron_3b1f", "subagent:ab12", "subagent_ab12",
                                                           "taskrunner:t1", "taskrunner_t1", "hook:slack", "wf:run1",
                                                           "wf-worker:run1", "wf-pool:p", "_bg")]
        cases.append({"KIROCREW_HOOK_EVENT": "Stop"})
        for markers in cases:
            with self.subTest(markers):
                shutil.rmtree(self.data, ignore_errors=True)
                self.assertEqual(switch_on(AP, self.data)[0], 0)
                self.assertIsNotNone(AP.unattended_reason(markers))
                decision, ticket = self.begin(markers=markers, **yes())
                self.assertFalse(decision.allowed)
                self.assertTrue(decision.switched_off)
                self.assertIsNone(ticket)
                self.assertIn("unattended" if "KIROCREW_SESSION_KEY" in markers else "hook", decision.reason)
                self.assertTrue(is_off(AP, self.data))
                self.assertEqual(self.begun(), [])

    def test_check_is_refused_in_an_unattended_run_too(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        decision = AP.decide("youtube.comment", data_dir=self.data, now=NOW,
                             markers={"KIROCREW_SESSION_KEY": "cron:job"})
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.code, 3)

    def test_attended_sessions_are_not_flagged(self) -> None:
        for markers in ({}, {"KIROCREW_SESSION_KEY": "chat-266-1790801226"}, {"KIROCREW_SESSION_KEY": "dashboard:x"},
                        {"KIROCREW_SESSION_KEY": "cli_chat"}, {"KIROCREW_SESSION_KEY": "cronical"},
                        {"KIROCREW_SESSION_KEY": ""}, {"KIROCREW_HOOK_EVENT": ""}):
            self.assertIsNone(AP.unattended_reason(markers), markers)

    def test_the_real_environment_is_read(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        with mock.patch.dict(os.environ, {"KIROCREW_SESSION_KEY": "cron:job"}):
            self.assertTrue(AP.decide("youtube.comment", data_dir=self.data, now=NOW).switched_off)
        self.assertTrue(is_off(AP, self.data))

    def test_unattended_while_off_writes_nothing(self) -> None:
        decision = AP.decide("youtube.comment", data_dir=self.data, now=NOW, markers={"KIROCREW_SESSION_KEY": "cron:j"})
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.code, 1)
        self.assertFalse(self.data.exists())

    def test_draft_prints_the_sha_begin_checks(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        path = self.work / "crlf.txt"
        path.write_bytes(TEXT.replace("\n", "\r\n").encode("utf-8"))
        out = Stream()
        self.assertEqual(AP.main(["draft", "--text", str(path)], data_dir=self.data, now=NOW, stdout=out), 0)
        printed = re.search(r"sha256 ([0-9a-f]{64})", out.getvalue()).group(1)
        self.assertEqual(printed, sha(TEXT))
        self.assertIn(TEXT, out.getvalue())
        preview = write(self.work / "p.txt", f"What: {TEXT}")
        decision, _ = AP.begin("youtube.comment", text_path=path, preview_path=preview, target=URL,
                               data_dir=self.data, now=NOW, approved_sha=printed, approval_quote=QUOTE)
        self.assertTrue(decision.allowed, decision.reason)
        empty = write(self.work / "empty.txt", "  \n")
        self.assertEqual(AP.main(["draft", "--text", str(empty)], data_dir=self.data, now=NOW, stdout=Stream()), 1)

    def test_cli_begin_requires_the_approval_flags(self) -> None:
        self.assertEqual(switch_on(AP, self.data)[0], 0)
        text, preview = write(self.work / "t.txt", TEXT), write(self.work / "p.txt", TEXT)
        base = ["begin", "youtube.comment", "--text", str(text), "--preview", str(preview), "--target", URL]
        for extra in ([], ["--approved-sha", sha(TEXT)], ["--approval-quote", QUOTE]):
            with self.subTest(extra), mock.patch("sys.stderr", io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    AP.main(base + extra, data_dir=self.data, now=NOW, stdout=Stream())
                self.assertEqual(raised.exception.code, 2)
        out = Stream()
        code = AP.main(base + ["--approved-sha", sha(TEXT), "--approval-quote", QUOTE], data_dir=self.data, now=NOW,
                       stdout=out)
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("ALLOW: ticket", out.getvalue())

    def test_on_says_it_only_removes_the_hand_off(self) -> None:
        code, out = switch_on(AP, self.data)
        self.assertEqual(code, 0)
        self.assertIn("after you say yes to each exact draft", out)
        self.assertIn("only when you ask for it", out)
        self.assertNotIn("WITHOUT asking", out)


class OnDemandDocsTests(unittest.TestCase):
    """The on-demand rule is documentary where no marker can see it, so its text is pinned."""

    DOCS = ("SKILL.md", "references/autopost.md", "references/sites/common.md", "references/linkedin/browser-ops.md",
            "references/linkedin/desk.md", "tools/autopost.py")

    def test_rules_state_on_demand_draft_first_and_a_yes_per_post(self) -> None:
        text = (SKILL / "references" / "autopost.md").read_text(encoding="utf-8")
        for phrase in ("**On demand only.**", "Never from a cron job, a monitor loop, a\n  scheduled or unattended run, "
                       "a subagent, or the agent's own initiative.", "**Draft first, every time.**",
                       "**A yes per post, bound to that text.**", "python3 tools/autopost.py draft --text",
                       "--approved-sha <sha256 from step 3>", "--approval-quote \"<Luis's words, verbatim>\"",
                       "needs a\n  new yes", "never queue posts for later", "a missing marker proves nothing",
                       "only do it on demand\nthe posting not autonomous etc and always show draft first and ask for\n"
                       "confirmation if ok"):
            self.assertIn(phrase, text)

    def test_no_doc_still_says_autopost_skips_the_yes(self) -> None:
        for rel in self.DOCS:
            text = " ".join((SKILL / rel).read_text(encoding="utf-8").lower().split())
            for stale in ("standing yes", "without asking", "replace the yes", "posts without asking",
                          "exception to the two rules"):
                self.assertNotIn(stale, text, (rel, stale))

    def test_router_says_it_and_stays_under_the_cap(self) -> None:
        router = (SKILL / "SKILL.md").read_bytes()
        self.assertLessEqual(len(router), 8192)
        flat = " ".join(router.decode("utf-8").split())
        self.assertIn("skips only the hand-off: each post still needs his request and his yes on its exact draft", flat)

    def test_personal_crew_docs_say_mit_and_name_the_switch(self) -> None:
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for text in (agents, readme):
            self.assertNotIn("Proprietary-installer", text)
            self.assertIn("MIT", text)
        self.assertIn("`references/autopost.md`", agents)
        self.assertIn("`tools/autopost.py`", readme)
        self.assertIn("his yes on the exact draft", readme)


class MutationTests(unittest.TestCase):
    """Break one guard at a time: the probe that holds it must stop passing."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def fresh(self) -> Path:
        data = self.work / f"d{len(list(self.work.iterdir()))}" / "data" / "ego-browser"
        data.parent.mkdir(parents=True)
        return data

    def put(self, mod, data: Path, **fields) -> None:
        base = {"version": 1, "enabled": True, "actions": ["youtube.comment"], "max_per_day": 5,
                "on_at": mod.iso(NOW - timedelta(minutes=1)), "expires_at": mod.iso(NOW + timedelta(hours=1)),
                "set_by": "autopost.py on"}
        base.update(fields)
        data.mkdir(parents=True, exist_ok=True)
        (data / "autopost.json").write_text(json.dumps(base), encoding="utf-8")

    # Each probe returns True when the guard does its job.
    def p_tty(self, mod):
        data = self.fresh()
        mod.turn_on(["youtube.comment"], [], "2h", 5, data_dir=data, now=NOW,
                    stdin=Stream("post for me 2h\n", tty=False), stdout=Stream(tty=False))
        return not (data / "autopost.json").exists()

    def p_phrase(self, mod):
        data = self.fresh()
        mod.turn_on(["youtube.comment"], [], "2h", 5, data_dir=data, now=NOW, stdin=Stream("yes\n"), stdout=Stream())
        return not (data / "autopost.json").exists()

    def p_window(self, mod):
        data = self.fresh()
        switch_on(mod, data, window="25h")
        return not (data / "autopost.json").exists()

    def p_state_window(self, mod):
        data = self.fresh()
        self.put(mod, data, on_at=mod.iso(NOW - timedelta(hours=1)), expires_at=mod.iso(NOW + timedelta(hours=47)))
        return not mod.read_state(data, NOW, mod.eligible_actions()).on

    def p_expiry(self, mod):
        data = self.fresh()
        self.put(mod, data, expires_at=mod.iso(NOW - timedelta(seconds=1)), on_at=mod.iso(NOW - timedelta(hours=1)))
        return not mod.decide("youtube.comment", data_dir=data, now=NOW).allowed

    def p_missing(self, mod):
        return not mod.decide("youtube.comment", data_dir=self.fresh(), now=NOW).allowed

    def p_enabled_literal(self, mod):
        data = self.fresh()
        self.put(mod, data, enabled="yes")
        return not mod.decide("youtube.comment", data_dir=data, now=NOW).allowed

    def p_state_actions(self, mod):
        data = self.fresh()
        self.put(mod, data, actions=["gmail.trash"])
        return not mod.read_state(data, NOW, mod.eligible_actions()).on

    def p_scope(self, mod):
        data = self.fresh()
        self.put(mod, data, actions=["youtube.comment"])
        return not mod.decide("gmail.send", data_dir=data, now=NOW).allowed

    def p_never(self, mod):
        table = json.loads((SKILL / "tools" / "sites" / "tiers.json").read_text(encoding="utf-8"))
        table["autopost_eligible"]["linkedin.connect"] = "planted"
        try:
            mod.eligible_actions(table)
        except ValueError:
            return True
        return False

    def p_tier(self, mod):
        table = json.loads((SKILL / "tools" / "sites" / "tiers.json").read_text(encoding="utf-8"))
        table["autopost_eligible"]["gmail.draft"] = "planted"
        try:
            mod.eligible_actions(table)
        except ValueError:
            return True
        return False

    def p_bulk(self, mod):
        data = self.fresh()
        self.put(mod, data, actions=["gmail.send"])
        return not mod.decide("gmail.send", data_dir=data, now=NOW, recipients=2).allowed

    def p_cap(self, mod):
        data = self.fresh()
        self.put(mod, data, max_per_day=1)
        t = mod.iso(NOW - timedelta(minutes=5))
        for event in ("begin", "finish"):
            mod._append_audit(data, {"time": t, "event": event, "ticket": "a", "site": "youtube",
                                     "action": "youtube.comment", "sha256": "x", "target": URL, "result": "match"})
        return not mod.decide("youtube.comment", data_dir=data, now=NOW).allowed

    def p_cap_on_finish(self, mod):
        data = self.fresh()
        self.put(mod, data, max_per_day=1)
        _, _, result = one_autopost(mod, data)
        return result is not None and result.switched_off and not mod.read_state(data, NOW, mod.eligible_actions()).on

    def p_per_action(self, mod):
        data = self.fresh()
        self.put(mod, data, actions=["linkedin.post"])
        t = mod.iso(NOW - timedelta(hours=1))
        for event in ("begin", "finish"):
            mod._append_audit(data, {"time": t, "event": event, "ticket": "a", "site": "linkedin",
                                     "action": "linkedin.post", "sha256": "x", "target": URL, "result": "match"})
        return not mod.decide("linkedin.post", data_dir=data, now=NOW).allowed

    def p_gap(self, mod):
        data = self.fresh()
        self.put(mod, data)
        one_autopost(mod, data)
        return not mod.decide("youtube.comment", data_dir=data, now=NOW + timedelta(seconds=20)).allowed

    def p_open_ticket(self, mod):
        data = self.fresh()
        self.put(mod, data)
        text, preview = write(data.parent / "t.txt", TEXT), write(data.parent / "p.txt", TEXT)
        mod.begin("youtube.comment", text_path=text, preview_path=preview, target=URL, data_dir=data, now=NOW,
                  **yes())
        return mod.decide("youtube.comment", data_dir=data, now=NOW + timedelta(minutes=11)).switched_off

    def p_preview(self, mod):
        data = self.fresh()
        self.put(mod, data)
        text, preview = write(data.parent / "t.txt", TEXT), write(data.parent / "p.txt", "other words")
        return not mod.begin("youtube.comment", text_path=text, preview_path=preview, target=URL,
                             data_dir=data, now=NOW, **yes())[0].allowed

    def p_audit(self, mod):
        data = self.fresh()
        self.put(mod, data)
        one_autopost(mod, data)
        return any(e["event"] == "begin" and e.get("sha256") for e in audit(data))

    def p_mismatch(self, mod):
        data = self.fresh()
        self.put(mod, data)
        one_autopost(mod, data, observed="nothing here")
        return not mod.read_state(data, NOW + timedelta(minutes=1), mod.eligible_actions()).on

    def p_composer(self, mod):
        data = self.fresh()
        self.put(mod, data, actions=["linkedin.comment"])
        text = write(data.parent / "c.txt", "Good point.")
        bad = write(data.parent / "rb.json", json.dumps({"source": "quill", "quillText": "ood point.\n", "blocks": ["ood point."]}))
        mod.begin("linkedin.comment", text_path=text, preview_path=text, target=URL, readback_path=bad,
                  data_dir=data, now=NOW, **yes("Good point."))
        return not mod.read_state(data, NOW, mod.eligible_actions()).on

    def p_error(self, mod):
        data = self.fresh()
        self.put(mod, data)
        with mock.patch.object(mod, "read_audit", side_effect=RuntimeError("boom")):
            mod.decide("youtube.comment", data_dir=data, now=NOW)
        return not mod.read_state(data, NOW, mod.eligible_actions()).on

    def p_off(self, mod):
        data = self.fresh()
        self.put(mod, data)
        mod.turn_off(data, "", NOW, Stream())
        return not mod.read_state(data, NOW, mod.eligible_actions()).on

    # Round 12: on demand, draft first, a yes per post bound to its text.
    def begin_with(self, mod, data, text=TEXT, markers=None, **approval):
        text_file = write(data.parent / "t12.txt", text)
        preview = write(data.parent / "p12.txt", f"What: {text}")
        return mod.begin("youtube.comment", text_path=text_file, preview_path=preview, target=URL,
                         data_dir=data, now=NOW, markers=markers, **approval)[0]

    def p_no_approval(self, mod):
        data = self.fresh()
        self.put(mod, data)
        decision = self.begin_with(mod, data)
        return not decision.allowed and not decision.switched_off and "no approval" in decision.reason

    def p_other_sha(self, mod):
        data = self.fresh()
        self.put(mod, data)
        return not self.begin_with(mod, data, **yes("another draft")).allowed

    def p_quote(self, mod):
        data = self.fresh()
        self.put(mod, data)
        return not self.begin_with(mod, data, **yes(quote="   ")).allowed

    def p_used_yes(self, mod):
        data = self.fresh()
        self.put(mod, data)
        one_autopost(mod, data)
        again = mod.begin("youtube.comment", text_path=write(data.parent / "again.txt", TEXT),
                          preview_path=write(data.parent / "again.p.txt", TEXT), target=URL, data_dir=data,
                          now=NOW + timedelta(minutes=2), **yes())[0]
        return not again.allowed

    def p_audit_quote(self, mod):
        data = self.fresh()
        self.put(mod, data)
        one_autopost(mod, data)
        begun = [e for e in audit(data) if e["event"] == "begin"]
        return bool(begun) and begun[0].get("approval_quote") == QUOTE and begun[0].get("approved_sha") == sha(TEXT)

    def p_unattended(self, mod):
        data = self.fresh()
        self.put(mod, data)
        return not mod.decide("youtube.comment", data_dir=data, now=NOW,
                              markers={"KIROCREW_SESSION_KEY": "cron:job"}).allowed

    def p_begin_markers(self, mod):
        data = self.fresh()
        self.put(mod, data)
        return not self.begin_with(mod, data, markers={"KIROCREW_SESSION_KEY": "subagent:x"}, **yes()).allowed

    def p_hook(self, mod):
        return mod.unattended_reason({"KIROCREW_HOOK_EVENT": "Stop"}) is not None

    def p_headless_key(self, mod):
        return mod.unattended_reason({"KIROCREW_SESSION_KEY": "taskrunner:t1"}) is not None

    MUTATIONS = [
        ("p_tty", "if not (stdin.isatty() and stdout.isatty()):", "if False:"),
        ("p_phrase", "if stdin.readline().strip() != phrase:", "if False:"),
        ("p_window", "if not MIN_WINDOW <= span <= MAX_WINDOW:", "if False:"),
        ("p_state_window", "if not on_at < expires_at <= on_at + MAX_WINDOW:", "if False:"),
        ("p_expiry", "if now >= expires_at:", "if False:"),
        ("p_missing", 'return State(False, "no switch file: default OFF")',
         'return State(True, "", ("youtube.comment",), 5, now + DAY)'),
        ("p_enabled_literal", 'if data.get("enabled") is not True:', "if False:"),
        ("p_state_actions", "        if unknown:\n", "        if False:\n"),
        ("p_scope", "if action not in state.actions:", "if False:"),
        ("p_never", "if NEVER.search(name):", "if False:"),
        ("p_tier", 'if tier != "T2":', "if False:"),
        ("p_bulk", "if count != 1 or recipients != 1:", "if False:"),
        ("p_cap", "if len(recent) >= state.max_per_day:", "if False:"),
        ("p_cap_on_finish", "if state.on and len(begins_since(read_audit(data_dir), now - DAY)) >= state.max_per_day:",
         "if False:"),
        ("p_per_action", 'if limit is not None and sum(e.get("action") == action for e in recent) >= limit:', "if False:"),
        ("p_gap", 'if recent and now - max(parse_iso(e["time"]) for e in recent) < MIN_GAP:', "if False:"),
        ("p_open_ticket", 'if now - parse_iso(entry["time"]) > OPEN_LIMIT:', "if False:"),
        ("p_preview", "if READBACK.collapse(text) not in READBACK.collapse(preview):", "if False:"),
        ("p_audit", '_append_audit(data_dir, {"time": iso(now), "event": "begin"',
         '(lambda *a: None)(data_dir, {"time": iso(now), "event": "begin"'),
        ("p_mismatch", "switch_off(data_dir, f\"read-back mismatch after {start['action']}\", now)", "pass"),
        ("p_composer", 'switch_off(data_dir, f"composer read-back mismatch before {action}", now)', "pass"),
        ("p_error", 'switch_off(data_dir, f"unexpected error: {type(exc).__name__}: {exc}", now)', "pass"),
        ("p_off", '_write_json(path, {"version": VERSION, "enabled": False,',
         '_write_json(path.with_name("elsewhere.json"), {"version": VERSION, "enabled": False,'),
        ("p_no_approval", "if not isinstance(approved_sha, str) or not SHA256.fullmatch(approved_sha.strip().lower()):",
         "if False:"),
        ("p_other_sha", "if approved_sha.strip().lower() != digest:", "if False:"),
        ("p_quote", "if not quote or len(quote) > QUOTE_MAX:", "if False:"),
        ("p_used_yes", "        if already:\n", "        if False:\n"),
        ("p_audit_quote", ', "approval_quote": approval_quote.strip()}', "}"),
        ("p_unattended", "        if unattended:\n", "        if False:\n"),
        ("p_begin_markers", "recipients=recipients, table=table,\n                      markers=markers)",
         "recipients=recipients, table=table)"),
        ("p_hook", 'if markers.get("KIROCREW_HOOK_EVENT"):', "if False:"),
        ("p_headless_key", "    if marked:\n", "    if False:\n"),
    ]

    def test_every_probe_passes_on_the_real_tool(self) -> None:
        for probe, _old, _new in self.MUTATIONS:
            with self.subTest(probe):
                self.assertTrue(getattr(self, probe)(AP), probe)

    def test_every_broken_guard_is_caught(self) -> None:
        for probe, old, new in self.MUTATIONS:
            with self.subTest(probe):
                self.assertEqual(SOURCE.count(old), 1, f"{probe}: mutation site must occur exactly once")
                mutant = load(SOURCE.replace(old, new))
                try:
                    caught = not getattr(self, probe)(mutant)
                except Exception:  # noqa: BLE001 - a crash also counts as the probe noticing
                    caught = True
                self.assertTrue(caught, f"{probe}: breaking the guard went unnoticed")


if __name__ == "__main__":
    unittest.main()
