"""gapi: Keychain-only credentials and the documented write gates (round 13 bug sweep).

The Google client, keyring and Google auth libraries are stubbed: no network, no
Keychain, no third-party package is needed, and nothing is sent anywhere.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shlex
import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "google-workspace"
SCRIPTS = SKILL / "scripts"


def load_gapi():
    previous = socket.getdefaulttimeout()  # gapi sets a process-wide default at import
    try:
        spec = importlib.util.spec_from_file_location("personal_crew_gapi_r13", SCRIPTS / "gapi.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        socket.setdefaulttimeout(previous)
    return module


GAPI = load_gapi()


def run_cli(*argv: str):
    """Run one gapi command with the Google client stubbed; return (stdout, api mock, run mock, exit)."""
    args = GAPI.build_parser().parse_args(list(argv))
    key = args.cmd if args.cmd in ("status", "raw") else args.cmd + "." + args.sub
    service = mock.MagicMock(name="service")
    api = mock.Mock(name="api", return_value=service)
    run = mock.Mock(name="run", return_value={})
    out, err, code = io.StringIO(), io.StringIO(), None
    with mock.patch.object(GAPI, "api", api), mock.patch.object(GAPI, "run", run), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            GAPI.HANDLERS[key](args)
        except SystemExit as exc:
            code = exc.code
    return out.getvalue(), api, run, code, service


class KeychainOnlyTests(unittest.TestCase):
    def fake_keyring(self, stored):
        """keyring whose DEFAULT backend must never be asked, plus a fake macOS backend."""
        default = types.ModuleType("keyring")
        default.get_password = mock.Mock(side_effect=AssertionError("default keyring backend was used"))
        backends = types.ModuleType("keyring.backends")
        mac = types.ModuleType("keyring.backends.macOS")
        calls = []

        class Keyring:
            def get_password(self, service, account):
                calls.append((service, account))
                return stored

        mac.Keyring = Keyring
        backends.macOS = mac
        default.backends = backends
        google = types.ModuleType("google")
        oauth2 = types.ModuleType("google.oauth2")
        gcreds = types.ModuleType("google.oauth2.credentials")
        gcreds.Credentials = mock.Mock(name="Credentials")
        auth = types.ModuleType("google.auth")
        transport = types.ModuleType("google.auth.transport")
        requests = types.ModuleType("google.auth.transport.requests")
        requests.Request = mock.Mock(name="Request")
        modules = {"keyring": default, "keyring.backends": backends, "keyring.backends.macOS": mac,
                   "google": google, "google.oauth2": oauth2, "google.oauth2.credentials": gcreds,
                   "google.auth": auth, "google.auth.transport": transport,
                   "google.auth.transport.requests": requests}
        return modules, calls, default

    def test_off_macos_it_stops_before_touching_any_store(self) -> None:
        err = io.StringIO()
        with mock.patch.object(GAPI.sys, "platform", "linux"), \
                mock.patch.dict(sys.modules, {"keyring": None}), \
                contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            GAPI.keychain()
        self.assertEqual(caught.exception.code, 1)
        self.assertIn("macOS Keychain only", err.getvalue())

    def test_credentials_come_from_the_macos_backend_not_keyrings_default(self) -> None:
        modules, calls, default = self.fake_keyring(stored=None)
        err = io.StringIO()
        with mock.patch.object(GAPI.sys, "platform", "darwin"), mock.patch.dict(sys.modules, modules), \
                mock.patch.object(GAPI, "_CREDS", None), contextlib.redirect_stderr(err), \
                self.assertRaises(SystemExit):
            GAPI.creds()
        self.assertEqual(calls, [(GAPI.SERVICE, GAPI.AUTHORIZED_ACCOUNT)])
        default.get_password.assert_not_called()
        self.assertIn("no authorized credentials in Keychain", err.getvalue())

    def test_no_script_uses_keyrings_configured_default(self) -> None:
        sources = {"gapi.py": (SCRIPTS / "gapi.py").read_text(encoding="utf-8")}
        for name in ("google-auth-setup.sh", "google-connect.sh"):
            sources[name] = (SCRIPTS / name).read_text(encoding="utf-8")
        for name, text in sources.items():
            with self.subTest(script=name):
                self.assertNotRegex(text, r"(?m)^\s*import keyring\s*$")
                self.assertIn("from keyring.backends import macOS", text)
                self.assertNotIn("keyring.get_keyring", text)
        self.assertNotRegex(sources["gapi.py"], r"\bkeyring\.(get|set)_password\(")

    def test_shell_helpers_stop_off_macos_before_installing_anything(self) -> None:
        for name in ("google-auth-setup.sh", "google-connect.sh"):
            text = (SCRIPTS / name).read_text(encoding="utf-8")
            guard = text.index('if [ "$(uname -s)" != "Darwin" ]; then')
            with self.subTest(script=name):
                self.assertLess(guard, text.index("pip install"))

    def test_launcher_runs_the_gapi_beside_the_connect_script(self) -> None:
        text = (SCRIPTS / "google-connect.sh").read_text(encoding="utf-8")
        self.assertIn('GAPI="$HERE/gapi.py"', text)
        self.assertIn('exec "$PY" "$GAPI" "\\$@"', text)
        self.assertNotIn('"$AUTH_HOME/gapi.py"', text)


class WriteGateTests(unittest.TestCase):
    """Every command SKILL.md lists under "Write-path gates" previews and builds no client."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.clip = Path(tmp.name) / "clip.mp4"
        self.clip.write_bytes(b"x")

    def cases(self):
        return {
            "gmail send": ["gmail", "send", "--to", "a@example.com", "--subject", "s", "--body", "b"],
            "gmail draft-send": ["gmail", "draft-send", "D1"],
            "gmail vacation": ["gmail", "vacation", "--on", "--subject", "s", "--message", "m"],
            "sheets update": ["sheets", "update", "S1", "A1", '[["x"]]'],
            "cal delete": ["cal", "delete", "E1"],
            "drive trash": ["drive", "trash", "F1"],
            "drive unshare": ["drive", "unshare", "F1", "P1"],
            "drive share --anyone": ["drive", "share", "F1", "--anyone"],
            "drive share --user": ["drive", "share", "F1", "--user", "a@example.com"],
            "cal create --attendees": ["cal", "create", "--summary", "s", "--start", "2026-10-02",
                                       "--end", "2026-10-03", "--attendees", "a@example.com"],
            "cal update": ["cal", "update", "E1", "--summary", "s"],
            "yt rate": ["yt", "rate", "V1", "like"],
            "yt upload": ["yt", "upload", str(self.clip)],
        }

    def test_gated_commands_preview_without_confirm(self) -> None:
        for name, argv in self.cases().items():
            with self.subTest(command=name):
                out, api, run, code, _service = run_cli(*argv)
                self.assertIsNone(code, out)
                self.assertEqual(json.loads(out)["mode"], "preview")
                api.assert_not_called()
                run.assert_not_called()

    def test_raw_mutating_method_previews_without_confirm(self) -> None:
        out, _api, run, code, service = run_cli(
            "raw", "gmail", "v1", "users.messages.trash", "--params", '{"userId":"me","id":"1"}')
        self.assertIsNone(code)
        self.assertEqual(json.loads(out)["mode"], "preview")
        run.assert_not_called()

    def test_the_gate_list_in_skill_md_is_the_one_tested_here(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        gated = text.split("## Write-path gates", 1)[1].split("The following CLI commands write immediately", 1)[0]
        for name in self.cases():
            with self.subTest(command=name):
                self.assertIn("`%s`" % name, gated)

    def test_invitation_gates_cover_every_path_that_reaches_another_person(self) -> None:
        # R13-Q-D1: attendees always preview, whatever --notify says; an update
        # previews unless it neither notifies nor changes attendees.
        gated = {
            "create, attendees, notify none": ["cal", "create", "--summary", "s", "--start", "2026-10-02",
                                               "--end", "2026-10-03", "--attendees", "a@x.com", "--notify", "none"],
            "update, attendees, notify none": ["cal", "update", "E1", "--attendees", "a@x.com", "--notify", "none"],
            "update, externalOnly": ["cal", "update", "E1", "--location", "L", "--notify", "externalOnly"],
        }
        for name, argv in gated.items():
            with self.subTest(case=name):
                out, api, run, code, _service = run_cli(*argv)
                self.assertIsNone(code, out)
                self.assertEqual(json.loads(out)["mode"], "preview")
                api.assert_not_called()
                run.assert_not_called()

    def test_writes_that_reach_nobody_else_still_run_at_once(self) -> None:
        immediate = {
            "create, no attendees": ["cal", "create", "--summary", "s", "--start", "2026-10-02", "--end", "2026-10-03"],
            "update, notify none": ["cal", "update", "E1", "--summary", "s", "--notify", "none"],
        }
        for name, argv in immediate.items():
            with self.subTest(case=name):
                out, api, run, code, _service = run_cli(*argv)
                self.assertIsNone(code, out)
                self.assertNotEqual(json.loads(out).get("mode"), "preview")
                run.assert_called_once()

    def test_confirmed_invitations_send_the_requested_updates(self) -> None:
        _out, _api, run, code, service = run_cli(
            "cal", "create", "--summary", "s", "--start", "2026-10-02", "--end", "2026-10-03",
            "--attendees", "a@x.com, b@y.com", "--confirm")
        self.assertIsNone(code)
        insert = service.events.return_value.insert
        self.assertEqual(insert.call_args.kwargs["sendUpdates"], "all")
        self.assertEqual(insert.call_args.kwargs["body"]["attendees"], [{"email": "a@x.com"}, {"email": "b@y.com"}])
        run.assert_called_once()
        _out, _api, run, code, service = run_cli("cal", "update", "E1", "--summary", "s", "--confirm")
        self.assertIsNone(code)
        self.assertEqual(service.events.return_value.patch.call_args.kwargs["sendUpdates"], "all")
        run.assert_called_once()

    def test_yt_upload_previews_even_without_the_google_client_library(self) -> None:
        with mock.patch.dict(sys.modules, {"googleapiclient": None, "googleapiclient.http": None}):
            out, api, run, code, _service = run_cli("yt", "upload", str(self.clip))
        self.assertIsNone(code)
        self.assertEqual(json.loads(out)["mode"], "preview")


class SkillCommandsParseTests(unittest.TestCase):
    """Every `gapi ...` line in SKILL.md's code blocks must parse with gapi's own parser."""

    def commands(self):
        # Round 14 split SKILL.md into a router plus references/; read them all.
        docs = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
        text = "\n".join(p.read_text(encoding="utf-8") for p in docs)
        for block in re.findall(r"```bash\n(.*?)```", text, re.S):
            for line in block.splitlines():
                line = line.strip()
                if not line.startswith("gapi "):
                    continue
                line = line.split(" #", 1)[0].split(" | ", 1)[0]
                yield line

    def test_every_documented_command_parses(self) -> None:
        bad, seen = [], 0
        for line in self.commands():
            tail = re.sub(r"\[([^\[\]]*)\]", r"\1", line[len("gapi "):])
            argv = []
            for tok in shlex.split(tail):
                if tok == "N":  # a numeric placeholder (--index N, --max-results N)
                    tok = "1"
                argv.append(tok.split("|", 1)[0] if re.fullmatch(r"[\w-]+(\|[\w-]+)+", tok) else tok)
            seen += 1
            err = io.StringIO()
            try:
                with contextlib.redirect_stderr(err):
                    GAPI.build_parser().parse_args(argv)
            except SystemExit as exc:
                if exc.code:
                    bad.append("gapi %s -> %s" % (" ".join(argv), err.getvalue().strip().splitlines()[-1]))
        self.assertGreater(seen, 60)
        self.assertEqual(bad, [], "\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
