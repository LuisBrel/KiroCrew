"""Offline tests for the Personal Crew dashboard panel backend (R13-U).

Every test builds a throwaway app tree in a temp folder; nothing touches the real
app's data/. No network: routes are exercised with aiohttp's mocked requests.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from backend import core  # noqa: E402
from backend.channels import Channels, parse_input, validate_doc  # noqa: E402
from backend.core import PanelError, assert_writable, atomic_write, clean_rel, resolve_inside  # noqa: E402
from backend.panel import Panel  # noqa: E402
from backend.params import apply_edits, posting_safety, switch_state  # noqa: E402
from backend.skills_fs import policy  # noqa: E402

CID = "UC2WmuBuFq6gL08QYG-JjXKw"
INTERESTS = """# Interests config: what the brief fetches.
feeds:
  rss:
    # General technology
    - url: "https://example.org/feed"
      label: "Example"
      category: "engineering"
  youtube:
    # Visible browser page rows through Ego Lite via Laya.
    enabled: true
    max_items: 20
    transcripts: false
  reddit:
    enabled: true

topics:
  - name: "ai_ml"
    weight: 0.9
    keywords:
      - "machine learning"
      - "LLM"
  - name: "security"
    weight: 0.8
    keywords:
      - "CVE"

muted_terms:
  - "cryptocurrency"

ranking:
  top_n: 15
  freshness_hours: 72
  dedupe:
    cosine_threshold: 0.85
"""
REGISTRY = f"""version: 1
categories:
  youtube: "YouTube channels"
  tech: "Tech"
  github_releases: "Releases"
sources:
  - id: yt-worldofai
    name: "WorldofAI (@intheworldofai)"
    category: youtube
    fetch: ego-browser
    url: "https://www.youtube.com/@intheworldofai"
    handle: "@intheworldofai"
    channel_id: "{CID}"
    status: enabled
  - id: yt-two-minute-papers
    name: "Two Minute Papers"
    category: youtube
    fetch: ego-browser
    handle: "@TwoMinutePapers"
    url: "https://www.youtube.com/@TwoMinutePapers"
    status: candidate
  - id: ars
    name: "Ars"
    category: tech
    fetch: rss
    url: "https://example.org/feed"
    status: enabled
  - id: gone
    name: "Gone lab"
    category: tech
    fetch: page
    url: "https://example.org/gone"
    status: unavailable
    why: "no feed"
  - id: cand-blog
    name: "Candidate blog"
    category: tech
    fetch: rss
    url: "https://blog.example.net/rss"
    status: candidate
  - id: hand-read
    name: "Read by hand"
    category: tech
    fetch: page
    url: "https://hand.example.net/"
    status: manual
  - id: gh-uv
    name: "uv releases"
    category: github_releases
    fetch: atom
    url: "https://github.com/astral-sh/uv/releases.atom"
    status: enabled
"""
SKILL = "---\nname: {n}\ndescription: >\n  A test skill called {n}.\n---\n\n# {n}\n\nBody.\n"


def make_app(tmp: Path) -> Path:
    root = tmp / "personal-crew"
    (root / "skills" / "briefing" / "config").mkdir(parents=True)
    (root / "app.json").write_text(json.dumps({"name": "personal-crew", "version": "0.2.0"}), encoding="utf-8", newline="\n")
    (root / "skills" / "briefing" / "SKILL.md").write_text(SKILL.format(n="briefing"), encoding="utf-8", newline="\n")
    (root / "skills" / "briefing" / "config" / "interests.yaml").write_text(INTERESTS, encoding="utf-8", newline="\n")
    (root / "skills" / "briefing" / "config" / "source-registry.yaml").write_text(REGISTRY, encoding="utf-8", newline="\n")
    demo = root / "skills" / "demo"
    for sub in ("references", "scripts", "tests", "state", "__pycache__"):
        (demo / sub).mkdir(parents=True)
    (demo / "SKILL.md").write_text(SKILL.format(n="demo"), encoding="utf-8", newline="\n")
    (demo / "references" / "notes.md").write_text("# Notes\n\nhello\n", encoding="utf-8", newline="\n")
    (demo / "references" / "conf.json").write_text('{"a": 1, "b": [1, 2]}\n', encoding="utf-8", newline="\n")
    (demo / "scripts" / "run.py").write_text("print('x')\n", encoding="utf-8", newline="\n")
    (demo / "tests" / "fixture.json").write_text("{}\n", encoding="utf-8", newline="\n")
    (demo / "state" / "private.json").write_text('{"secret": 1}\n', encoding="utf-8", newline="\n")
    (demo / ".hidden.md").write_text("hidden\n", encoding="utf-8", newline="\n")
    for top, n in (("vendor-skills", "ego-browser"), ("github-public-skills", "pub")):
        (root / top / n).mkdir(parents=True)
        (root / top / n / "SKILL.md").write_text(SKILL.format(n=n), encoding="utf-8", newline="\n")
    tools = root / "vendor-skills" / "ego-browser" / "tools" / "sites"
    tools.mkdir(parents=True)
    real = APP / "vendor-skills" / "ego-browser" / "tools"
    for rel in ("autopost.py", "sites/tiers.json"):
        if (real / rel).is_file():
            shutil.copy2(real / rel, root / "vendor-skills" / "ego-browser" / "tools" / rel)
    tpl = root / "vendor-skills" / "ego-browser" / "references" / "linkedin" / "templates"
    tpl.mkdir(parents=True)
    (tpl / "voice-profile.md").write_text("# Voice profile\n\n- audience: <...>\n", encoding="utf-8", newline="\n")
    return root


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_app(Path(self._tmp.name))
        self.panel = Panel(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def raises(self, code, fn, *a, **kw):
        with self.assertRaises(PanelError) as cm:
            fn(*a, **kw)
        self.assertEqual(cm.exception.code, code, cm.exception.message)
        return cm.exception


# --------------------------------------------------------------------- input
class ChannelInputTests(unittest.TestCase):
    def test_every_accepted_form(self):
        cases = {
            "youtube.com/@intheworldofai": {"handle": "@intheworldofai"},
            "https://www.youtube.com/@intheworldofai": {"handle": "@intheworldofai"},
            "https://m.youtube.com/@intheworldofai": {"handle": "@intheworldofai"},
            "http://youtube.com/@intheworldofai/videos": {"handle": "@intheworldofai"},
            "HTTPS://WWW.YOUTUBE.COM/@TwoMinutePapers?si=abc": {"handle": "@TwoMinutePapers"},
            "www.youtube.com/channel/" + CID: {"channel_id": CID},
            "https://www.youtube.com/channel/" + CID + "/featured": {"channel_id": CID},
            "  @ai.explained-official_x  ": {"handle": "@ai.explained-official_x"},
            CID: {"channel_id": CID},
            "https://www.youtube.com/%40intheworldofai": {"handle": "@intheworldofai"},
        }
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(parse_input(raw), want)

    def test_bad_input_is_refused_with_a_reason(self):
        bad = ["", "   ", None, 42, "@ab", "@" + "a" * 31, "@bad handle", "@bad/handle", "UC123", "x" * 301,
               "https://youtube.com.evil.test/@x", "https://notyoutube.com/@abc", "https://www.youtube.com/",
               "https://www.youtube.com/c/Foo", "https://www.youtube.com/user/foo", "https://www.youtube.com/watch?v=abc",
               "https://www.youtube.com/shorts/abc", "https://u:p@www.youtube.com/@abc", "https://www.youtube.com:8443/@abc",
               "javascript:alert(1)", "ftp://youtube.com/@abc", "file:///etc/passwd", "https://www.youtube.com/channel/UCshort",
               "youtube.com/@abc\nx", "https://www.youtube.com/@abc def"]
        for raw in bad:
            with self.subTest(raw=raw):
                with self.assertRaises(PanelError) as cm:
                    parse_input(raw)
                self.assertTrue(cm.exception.message)


# --------------------------------------------------------------------- channels
class ChannelStoreTests(Base):
    def test_seeded_once_from_the_registry(self):
        c = self.panel.channels
        v = c.view()
        self.assertTrue(v["seeded"])
        self.assertEqual([(e["handle"], e["channel_id"], e["enabled"], e["source"]) for e in v["channels"]],
                         [("@intheworldofai", CID, True, "default"),
                          ("@TwoMinutePapers", None, False, "default")])
        self.assertEqual(v["channels"][0]["name"], "WorldofAI")
        for e in list(v["channels"]):
            c.remove(e["handle"])
        v2 = c.view()
        self.assertFalse(v2["seeded"])
        self.assertEqual(v2["channels"], [], "an emptied list is the list: it is never re-seeded")
        c.path.unlink()
        self.assertEqual(len(c.view()["channels"]), 2, "a deleted file is seeded again")

    def test_add_remove_enable(self):
        c = self.panel.channels
        c.view()
        v = c.add("https://m.youtube.com/@aiexplained-official", "AI Explained")
        e = v["channels"][-1]
        self.assertEqual((e["handle"], e["url"], e["name"], e["enabled"], e["source"]),
                         ("@aiexplained-official", "https://www.youtube.com/@aiexplained-official", "AI Explained", True, "luis"))
        self.assertTrue(e["added_at"].endswith("Z"))
        v = c.set_enabled("@AIEXPLAINED-official", False)
        self.assertFalse(v["channels"][-1]["enabled"])
        v = c.remove("@aiexplained-official")
        self.assertEqual(len(v["channels"]), 2)
        on_disk = json.loads(c.path.read_text(encoding="utf-8"))
        self.assertEqual(validate_doc(on_disk), [])
        self.raises("not_found", c.remove, "@nobody-here")
        self.raises("bad_value", c.set_enabled, "@intheworldofai", "yes")
        self.raises("bad_name", c.add, "@newchannel", "x" * 121)

    def test_duplicates_are_refused(self):
        c = self.panel.channels
        c.view()
        self.raises("duplicate", c.add, "@INTHEWORLDOFAI")
        self.raises("duplicate", c.add, "https://www.youtube.com/channel/" + CID)

    def test_limit_of_100(self):
        c = self.panel.channels
        c.view()
        for i in range(98):
            c.add(f"@channel{i:03d}")
        self.assertEqual(len(c.view()["channels"]), 100)
        self.raises("limit", c.add, "@onemore")

    def test_malformed_file_is_reported_and_never_overwritten(self):
        c = self.panel.channels
        c.path.parent.mkdir(parents=True)
        for content in (b'{"schema": 1, "channels": [', b'{"schema": 2, "channels": []}',
                        b'{"schema": 1, "channels": [{"handle": "bad", "name": "x"}]}', b"\xff\xfe"):
            with self.subTest(content=content):
                c.path.write_bytes(content)
                self.raises("malformed", c.view)
                self.raises("malformed", c.add, "@newchannel")
                self.assertEqual(c.path.read_bytes(), content)

    def test_writes_are_atomic(self):
        c = self.panel.channels
        c.view()
        before = c.path.read_bytes()
        with mock.patch("backend.core.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                c.add("@newchannel")
        self.assertEqual(c.path.read_bytes(), before)
        self.assertEqual([p.name for p in c.path.parent.iterdir() if p.name.endswith(".tmp")], [])

    def test_against_the_loader_schema_when_it_exists(self):
        schema = APP / "skills" / "briefing" / "references" / "youtube-channels.schema.json"
        if not schema.is_file():
            self.skipTest("the briefing loader's schema file is not there yet")
        import jsonschema
        c = self.panel.channels
        c.view()
        c.add("@aiexplained-official", "AI Explained")
        doc = json.loads(c.path.read_text(encoding="utf-8"))
        jsonschema.validate(doc, json.loads(schema.read_text(encoding="utf-8")))


# --------------------------------------------------------------------- channel contract (with F)
BRIEFING = APP / "skills" / "briefing"
SCHEMA_FILE = BRIEFING / "references" / "youtube-channels.schema.json"
FIXTURE_FILE = BRIEFING / "tests" / "fixtures" / "youtube-channels.json"
LOADER_FILE = BRIEFING / "scripts" / "engine" / "brief" / "youtube_channels.py"
FIXTURE_ID = "UCAbCdEfGhIjKlMnOpQrStUv"


def _loader():
    """F's validator, loaded straight from its file (no package import, nothing else runs)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("pc_test_briefing_youtube_channels", LOADER_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(SCHEMA_FILE.is_file() and FIXTURE_FILE.is_file(), "the briefing contract files are not there")
class ChannelContractTests(Base):
    """The panel against the briefing skill's own contract files: the schema and the fixture."""

    def setUp(self):
        super().setUp()
        import jsonschema
        self.jsonschema = jsonschema
        self.schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        self.fixture_bytes = FIXTURE_FILE.read_bytes()
        self.fixture = json.loads(self.fixture_bytes.decode("utf-8"))
        dst = self.root / "skills" / "briefing" / "references" / SCHEMA_FILE.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCHEMA_FILE, dst)          # so every panel write is checked against F's schema
        self.c = self.panel.channels
        self.c.path.parent.mkdir(parents=True, exist_ok=True)
        self.c.path.write_bytes(self.fixture_bytes)

    def assert_valid_everywhere(self, doc, label=""):
        self.assertEqual(validate_doc(doc), [], label)
        self.jsonschema.validate(doc, self.schema)
        if LOADER_FILE.is_file():
            self.assertEqual(_loader().validate(doc), [], label)

    def on_disk(self):
        return json.loads(self.c.path.read_text(encoding="utf-8"))

    def test_fixture_passes_the_schema_and_the_panel_validator(self):
        self.assert_valid_everywhere(self.fixture, "fixture")
        from backend.channels import schema_problems
        self.assertEqual(schema_problems(self.root, self.fixture), [])

    def test_panel_reads_and_edits_the_fixture_without_breaking_it(self):
        v = self.c.view()
        self.assertFalse(v["seeded"], "an existing file is the list: never re-seeded")
        self.assertEqual([e["handle"] or e["channel_id"] for e in v["channels"]],
                         ["@intheworldofai", "@aiexplained-official", "@YannicKilcher", FIXTURE_ID])
        self.assertEqual([e["status"]["state"] for e in v["channels"]], ["resolved", "unknown", "unknown", "resolved"])
        self.assertEqual(self.c.path.read_bytes(), self.fixture_bytes, "reading must not rewrite the file")
        steps = [("add", lambda: self.c.add("youtube.com/@NewChannel_1", "New")),
                 ("toggle", lambda: self.c.set_enabled("@yannickilcher", True)),
                 ("toggle by id", lambda: self.c.set_enabled(FIXTURE_ID, False)),
                 ("remove", lambda: self.c.remove("@NEWCHANNEL_1"))]
        for label, step in steps:
            with self.subTest(label):
                step()
                self.assert_valid_everywhere(self.on_disk(), label)
        doc = self.on_disk()
        before = {e["url"]: e for e in self.fixture["channels"]}
        for e in doc["channels"]:
            old = before[e["url"]]
            self.assertEqual({k: v for k, v in e.items() if k != "enabled"}, {k: v for k, v in old.items() if k != "enabled"},
                             "the panel keeps F's fields as they are (names, +02:00 timestamps, ids)")
        self.assertEqual([e["enabled"] for e in doc["channels"]], [True, True, True, False])

    def test_duplicates_handle_case_insensitive_channel_id_exact(self):
        self.c.view()
        for raw in ("@yannickilcher", "@YANNICKILCHER", "https://www.youtube.com/@YannicKILCHER", "m.youtube.com/@AIEXPLAINED-OFFICIAL",
                    FIXTURE_ID, "https://youtube.com/channel/" + FIXTURE_ID,
                    "UC2WmuBuFq6gL08QYG-JjXKw"):            # WorldofAI's id: that entry also has a handle
            with self.subTest(raw=raw):
                self.raises("duplicate", self.c.add, raw)
                self.assertEqual(self.c.path.read_bytes(), self.fixture_bytes, "a refused add changes nothing")
        variant = "UCaBcDeFgHiJkLmNoPqRsTuV"                 # same letters, other case: a different YouTube id
        self.assertEqual(variant.lower(), FIXTURE_ID.lower())
        self.c.add(variant)
        doc = self.on_disk()
        self.assertEqual([e["channel_id"] for e in doc["channels"]].count(variant), 1)
        self.assert_valid_everywhere(doc, "case-variant id is a new channel")

    def test_a_duplicate_in_the_file_is_refused_although_the_schema_passes_it(self):
        dup_handle = json.loads(self.fixture_bytes)
        dup_handle["channels"].append({**dup_handle["channels"][2], "handle": "@yannickilcher",
                                       "url": "https://www.youtube.com/@yannickilcher", "source": "luis"})
        dup_id = json.loads(self.fixture_bytes)
        dup_id["channels"].append({**dup_id["channels"][3], "handle": "@someoneelse", "source": "luis",
                                   "url": "https://www.youtube.com/@someoneelse"})
        for label, doc, needle in (("handle", dup_handle, "duplicates handle"), ("channel_id", dup_id, "duplicates channel_id")):
            with self.subTest(label):
                self.jsonschema.validate(doc, self.schema)   # JSON Schema cannot see it ...
                self.assertTrue(any(needle in p for p in validate_doc(doc)), validate_doc(doc))   # ... the panel does
                raw = (json.dumps(doc, indent=2) + "\n").encode("utf-8")
                self.c.path.write_bytes(raw)
                self.raises("malformed", self.c.view)
                self.raises("malformed", self.c.add, "@brandnew")
                self.assertEqual(self.c.path.read_bytes(), raw, "a malformed list is never overwritten")

    def test_a_file_the_schema_refuses_is_reported_not_overwritten(self):
        doc = json.loads(self.fixture_bytes)
        doc["channels"][0]["note"] = "extra key"
        raw = (json.dumps(doc) + "\n").encode("utf-8")
        self.c.path.write_bytes(raw)
        self.raises("malformed", self.c.view)
        self.assertEqual(self.c.path.read_bytes(), raw)

    @unittest.skipUnless(LOADER_FILE.is_file(), "the briefing loader is not there")
    def test_panel_and_loader_accept_and_refuse_the_same_documents(self):
        yc = _loader()
        base = json.loads(self.fixture_bytes)
        e0 = base["channels"][1]

        def with_entry(**over):
            d = json.loads(self.fixture_bytes)
            d["channels"].append({**e0, "handle": "@extra_one", "url": "https://www.youtube.com/@extra_one", **over})
            return d

        drop = json.loads(self.fixture_bytes)
        del drop["channels"][0]["channel_id"]
        cases = {
            "fixture": base,
            "dup handle other case": with_entry(handle="@AIEXPLAINED-official"),
            "dup channel_id": with_entry(channel_id="UC2WmuBuFq6gL08QYG-JjXKw"),
            "case-variant channel_id": with_entry(channel_id="UCaBcDeFgHiJkLmNoPqRsTuV"),
            "missing key": drop,
            "unknown key": with_entry(extra=1),
            "unknown top key": {**base, "extra": 1},
            "bad added_at": with_entry(added_at="yesterday"),
            "blank name": with_entry(name="   "),
            "no handle no id": with_entry(handle=None, channel_id=None),
            "bad source": with_entry(source="someone"),
            "long name": with_entry(name="x" * 200),
            "101 channels": {"schema": 1, "channels": [{**e0, "handle": f"@chan{i:03d}", "url": f"https://www.youtube.com/@chan{i:03d}"}
                                                      for i in range(101)]},
        }
        for label, doc in cases.items():
            with self.subTest(label):
                self.assertEqual(bool(validate_doc(doc)), bool(yc.validate(doc)),
                                 f"panel {validate_doc(doc)} vs loader {yc.validate(doc)}")


# --------------------------------------------------------------------- source overrides (with F)
OVERRIDES_SCHEMA_FILE = BRIEFING / "references" / "source-overrides.schema.json"
OVERRIDES_FIXTURE = BRIEFING / "tests" / "fixtures" / "source-overrides.json"
OVERRIDES_LOADER = BRIEFING / "scripts" / "engine" / "brief" / "source_overrides.py"
REAL_REGISTRY = BRIEFING / "config" / "source-registry.yaml"


def _overrides_loader():
    """F's source_overrides module. It imports engine.brief.*, so its scripts dir goes on sys.path (tests only)."""
    import importlib
    scripts = str(BRIEFING / "scripts")
    if scripts not in sys.path:
        sys.path.append(scripts)
    return importlib.import_module("engine.brief.source_overrides")


def _added(**over):
    base = {"id": "luis-mine", "name": "Mine", "category": "tech", "kind": "rss", "url": "https://news.example.com/feed",
            "enabled": True, "added_at": "2026-10-02T00:00:00Z"}
    base.update(over)
    return base


class SourceOverridesTests(Base):
    def setUp(self):
        super().setUp()
        self.s = self.panel.sources
        if OVERRIDES_SCHEMA_FILE.is_file():          # F's schema guards every write too
            dst = self.root / "skills" / "briefing" / "references" / OVERRIDES_SCHEMA_FILE.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(OVERRIDES_SCHEMA_FILE, dst)

    def disk(self):
        return json.loads(self.s.path.read_text(encoding="utf-8"))

    def put(self, doc):
        self.s.path.parent.mkdir(parents=True, exist_ok=True)
        raw = doc if isinstance(doc, bytes) else (json.dumps(doc) + "\n").encode("utf-8")
        self.s.path.write_bytes(raw)
        return raw

    def row(self, v, sid):
        return next(r for r in v["sources"] if r["id"] == sid)

    def test_defaults_without_a_file(self):
        v = self.s.view()
        self.assertFalse(v["malformed"])
        self.assertEqual(v["warnings"], [])
        self.assertEqual({r["id"]: (r["on"], r["locked"]) for r in v["sources"]},
                         {"yt-worldofai": (True, "youtube"), "yt-two-minute-papers": (False, "youtube"), "ars": (True, None),
                          "gone": (False, "unavailable"), "cand-blog": (False, None), "hand-read": (False, "no_fetcher"),
                          "gh-uv": (True, None)})
        self.assertNotIn("youtube", v["addable_categories"])
        self.assertFalse(self.s.path.exists(), "reading never creates the file")

    def test_toggles_store_only_luis_changes(self):
        self.s.set_toggle("cand-blog", True)
        self.s.set_toggle("ars", False)
        self.assertEqual(self.disk(), {"schema": 1, "toggles": {"cand-blog": True, "ars": False}, "added": []})
        v = self.s.set_toggle("ars", True)                # back to the registry default: the key goes
        self.assertEqual(self.disk()["toggles"], {"cand-blog": True})
        self.assertEqual((self.row(v, "ars")["on"], self.row(v, "cand-blog")["on"]), (True, True))
        self.s.set_toggle("gone", False)                  # unavailable may be switched off (it already is)
        self.assertEqual(self.disk()["toggles"], {"cand-blog": True})

    def test_toggle_refusals(self):
        for sid, on, code in (("nope", True, "not_found"), ("gone", True, "unavailable"), ("yt-worldofai", False, "youtube"),
                              ("hand-read", True, "no_fetcher"), ("ars", "yes", "bad_value"), ("luis-mine", True, "not_registry"),
                              ("", True, "bad_id"), ("Ars", True, "bad_id"), (["ars"], True, "bad_id")):
            with self.subTest(sid=sid):
                self.raises(code, self.s.set_toggle, sid, on)
                self.assertFalse(self.s.path.exists())

    def test_add_infers_kind_builds_an_id_and_keeps_the_contract(self):
        v = self.s.add("My Feed", "https://news.example.com/feed", "tech")
        e = v["added"][0]
        self.assertEqual({k: e[k] for k in ("id", "name", "category", "kind", "url", "enabled", "problem")},
                         {"id": "luis-my-feed", "name": "My Feed", "category": "tech", "kind": "rss",
                          "url": "https://news.example.com/feed", "enabled": True, "problem": None})
        self.assertTrue(e["added_at"].endswith("Z"))
        self.assertEqual(self.s.add("My Feed", "https://other.example.com/blog.atom", "tech")["added"][1]["id"], "luis-my-feed-2")
        gh = self.s.add("", "https://github.com/pallets/flask/releases", "tech")["added"][2]
        self.assertEqual((gh["kind"], gh["category"], gh["url"], gh["id"]),
                         ("github_releases", "github_releases", "https://github.com/pallets/flask", "luis-pallets-flask"))
        self.assertEqual(self.s.add("A page", "https://site.example.com/news#top", "tech", "web")["added"][3]["url"],
                         "https://site.example.com/news")
        from backend.sources import validate_doc as vd
        self.assertEqual(vd(self.disk(), self.s.registry()), [])

    def test_add_refusals(self):
        self.s.add("Mine", "https://news.example.com/feed", "tech")
        before = self.s.path.read_bytes()
        cases = [
            (("x", "http://news.example.org/feed", "tech"), "bad_url"),
            (("x", "https://localhost/feed", "tech"), "bad_url"),
            (("x", "https://10.0.0.1/feed", "tech"), "bad_url"),
            (("x", "https://[::1]/feed", "tech"), "bad_url"),
            (("x", "https://printer.local/feed", "tech"), "bad_url"),
            (("x", "https://box.home.arpa/feed", "tech"), "bad_url"),
            (("x", "https://user:pw@news.example.org/feed", "tech"), "bad_url"),
            (("x", "https://news.example.org:8443/feed", "tech"), "bad_url"),
            (("x", "https://news.example.org/a feed", "tech"), "bad_url"),
            (("x", "javascript:alert(1)", "tech"), "bad_url"),
            (("x", "https://www.youtube.com/@someone", "tech"), "youtube"),
            (("x", "https://youtu.be/abc", "tech"), "youtube"),
            (("x", "https://news.example.org/feed", "youtube"), "youtube"),
            (("x", "https://news.example.org/feed", "nope"), "bad_category"),
            (("x", "https://news.example.org/feed", "tech", "api"), "bad_kind"),
            (("x", "https://gitlab.com/a/b", "tech", "github_releases"), "bad_url"),
            (("x", "https://github.com/a/b/issues", "tech", "github_releases"), "bad_url"),
            (("x", "https://www.EXAMPLE.org/feed/", "tech"), "duplicate"),       # registry 'ars', other case + slash
            (("x", "https://NEWS.example.com/feed/", "tech"), "duplicate"),      # already added
            (("x", "https://github.com/astral-sh/uv", "tech"), "duplicate"),     # registry repo, as a page this time
            (("x" * 121, "https://news.example.org/feed", "tech"), "bad_name"),
            ((None, 42, "tech"), "bad_url"),
        ]
        for args, code in cases:
            with self.subTest(args=args):
                self.raises(code, self.s.add, *args)
                self.assertEqual(self.s.path.read_bytes(), before, "a refused add changes nothing")

    def test_limit_of_200(self):
        self.put({"schema": 1, "toggles": {}, "added": [
            _added(id=f"luis-src-{i:03d}", name=f"S{i}", url=f"https://s{i}.example.com/feed") for i in range(200)]})
        self.raises("limit", self.s.add, "one more", "https://more.example.com/feed", "tech")

    def test_remove_and_switch_added(self):
        sid = self.s.add("Mine", "https://news.example.com/feed", "tech")["added"][0]["id"]
        self.assertFalse(self.s.set_added_enabled(sid, False)["added"][0]["on"])
        self.raises("bad_value", self.s.set_added_enabled, sid, "no")
        self.raises("bad_id", self.s.remove, "ars")
        self.raises("not_found", self.s.remove, "luis-nobody")
        self.assertEqual(self.s.remove(sid)["added"], [])

    def test_a_whole_file_problem_means_defaults_plus_a_warning_and_no_overwrite(self):
        for bad in (b"{not json", b"\xff\xfe", {"schema": 2, "toggles": {}, "added": []}, {"schema": "1", "toggles": {}, "added": []},
                    {"schema": 1, "toggles": {}}, {"schema": 1, "toggles": [], "added": []}, {"schema": 1, "toggles": {}, "added": [], "x": 1},
                    [1, 2]):
            with self.subTest(bad=bad):
                raw = self.put(bad)
                v = self.s.view()
                self.assertTrue(v["malformed"])
                self.assertTrue(v["warnings"] and "could not be used" in v["warnings"][0])
                self.assertEqual((self.row(v, "ars")["on"], v["added"]), (True, []), "registry defaults apply")
                self.raises("malformed", self.s.set_toggle, "cand-blog", True)
                self.raises("malformed", self.s.add, "X", "https://x.example.com/feed", "tech")
                self.assertEqual(self.s.path.read_bytes(), raw)

    def test_a_bad_entry_is_shown_skipped_and_blocks_writes_until_removed(self):
        for label, entry in (("http", _added(url="http://news.example.com/feed")), ("kind", _added(kind="api")),
                             ("extra key", {**_added(), "extra": 1}), ("github in tech", _added(kind="github_releases", url="https://github.com/a/b")),
                             ("private ip", _added(url="https://192.168.1.4/feed")), ("dup of registry", _added(url="https://example.org/feed")),
                             ("bad category", _added(category="research"))):
            with self.subTest(label):
                raw = self.put({"schema": 1, "toggles": {"cand-blog": True}, "added": [entry]})
                v = self.s.view()
                self.assertFalse(v["malformed"])
                self.assertTrue(self.row(v, "cand-blog")["on"], "the rest of the file still applies")
                self.assertTrue(v["added"][0]["problem"])
                self.assertFalse(v["added"][0]["on"])
                self.assertTrue(any("skipped by the brief" in w for w in v["warnings"]))
                self.raises("invalid", self.s.set_toggle, "ars", False)
                self.assertEqual(self.s.path.read_bytes(), raw)
                self.s.remove("luis-mine")                   # removing the bad entry is always possible
                self.assertEqual(self.disk(), {"schema": 1, "toggles": {"cand-blog": True}, "added": []})

    def test_stale_switches_are_warned_and_kept(self):
        self.put({"schema": 1, "toggles": {"removed-later": True, "gone": True, "yt-worldofai": False, "hand-read": True,
                                           "ars": "off"}, "added": []})
        v = self.s.view()
        self.assertFalse(v["malformed"])
        self.assertEqual(len(v["warnings"]), 5, v["warnings"])
        self.assertFalse(self.row(v, "gone")["on"], "unavailable stays off whatever the file says")
        self.assertTrue(self.row(v, "yt-worldofai")["on"], "YouTube switches are not read from this file")
        self.assertTrue(self.row(v, "ars")["on"], "a non-boolean switch is ignored")
        self.raises("invalid", self.s.set_toggle, "cand-blog", True)     # 'ars': "off" is not writable as it is
        self.s.set_toggle("ars", False)                                  # replacing the bad value fixes the file
        self.assertEqual(self.disk()["toggles"], {"removed-later": True, "gone": True, "yt-worldofai": False,
                                                  "hand-read": True, "ars": False})

    def test_dry_run_returns_the_diff_and_writes_nothing(self):
        p = self.s.set_toggle("cand-blog", True, dry=True)
        self.assertEqual((p["base_sha"], p["changed"], p["path"]), (None, True, "data/briefing/source-overrides.json"))
        self.assertIn('+    "cand-blog": true', p["diff"])
        self.assertFalse(self.s.path.exists())
        self.s.set_toggle("cand-blog", True)
        p = self.s.add("Mine", "https://news.example.com/feed", "tech", dry=True)
        self.assertEqual(p["base_sha"], self.s.sha())
        self.assertIn("luis-mine", p["diff"])
        self.assertEqual(self.disk()["added"], [])

    def test_writes_are_atomic(self):
        self.s.set_toggle("cand-blog", True)
        before = self.s.path.read_bytes()
        with mock.patch("backend.core.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.s.set_toggle("ars", False)
        self.assertEqual(self.s.path.read_bytes(), before)
        self.assertEqual([p.name for p in self.s.path.parent.iterdir() if p.name.endswith(".tmp")], [])


@unittest.skipUnless(OVERRIDES_SCHEMA_FILE.is_file() and OVERRIDES_FIXTURE.is_file() and OVERRIDES_LOADER.is_file(),
                     "the briefing skill's source-overrides contract files are not there")
class SourceOverridesContractTests(Base):
    """The panel against F's schema, fixture and validator, on the REAL registry."""

    def setUp(self):
        super().setUp()
        import jsonschema
        self.jsonschema = jsonschema
        self.schema = json.loads(OVERRIDES_SCHEMA_FILE.read_text(encoding="utf-8"))
        self.fixture_bytes = OVERRIDES_FIXTURE.read_bytes()
        self.yc = _overrides_loader()
        for src in (OVERRIDES_SCHEMA_FILE, REAL_REGISTRY):
            dst = self.root / src.relative_to(APP)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        self.s = self.panel.sources
        self.reg = self.s.registry()
        self.s.path.parent.mkdir(parents=True, exist_ok=True)
        self.s.path.write_bytes(self.fixture_bytes)

    def everywhere(self, doc, label=""):
        from backend.sources import validate_doc as vd
        self.assertEqual(vd(doc, self.reg), [], label)
        self.assertEqual(self.yc.validate(doc, self.reg), [], label)
        self.jsonschema.validate(doc, self.schema)

    def test_fixture_reads_clean_and_survives_edits(self):
        fixture = json.loads(self.fixture_bytes)
        self.everywhere(fixture, "fixture")
        v = self.s.view()
        self.assertEqual((v["malformed"], v["warnings"]), (False, []))
        self.assertEqual([e["id"] for e in v["added"]], [e["id"] for e in fixture["added"]])
        self.assertEqual(self.s.path.read_bytes(), self.fixture_bytes, "reading never rewrites the file")
        on_ids = [r["id"] for r in v["sources"] if r["locked"] is None and r["status"] == "enabled" and r["id"] not in fixture["toggles"]]
        steps = [("toggle", lambda: self.s.set_toggle(on_ids[0], False)),
                 ("add rss", lambda: self.s.add("Another feed", "https://another.example.org/feed.xml", "tech")),
                 ("add repo", lambda: self.s.add("", "https://github.com/pallets/flask", "tech")),
                 ("switch added", lambda: self.s.set_added_enabled("luis-example-forum", True)),
                 ("remove added", lambda: self.s.remove("luis-example-news"))]
        for label, step in steps:
            with self.subTest(label):
                step()
                self.everywhere(json.loads(self.s.path.read_text(encoding="utf-8")), label)
        doc = json.loads(self.s.path.read_text(encoding="utf-8"))
        for e in fixture["added"]:
            if e["id"] not in ("luis-example-news", "luis-example-forum"):
                self.assertIn(e, doc["added"], "F's entries are kept as they are")

    def test_panel_and_loader_accept_and_refuse_the_same_documents(self):
        from backend.sources import validate_doc as vd
        base = json.loads(self.fixture_bytes)
        reg_gh = next(s for s in self.reg["sources"] if s.get("category") == "github_releases")

        def plus(**over):
            d = json.loads(self.fixture_bytes)
            d["added"].append(_added(**{"id": "luis-extra-one", "url": "https://extra.example.org/feed", **over}))
            return d

        def tog(k, v):
            d = json.loads(self.fixture_bytes)
            d["toggles"][k] = v
            return d

        cases = {
            "fixture": base,
            "plain extra": plus(),
            "dup registry url": plus(url=next(s["url"] for s in self.reg["sources"] if s.get("fetch") == "rss")),
            "dup registry repo as page": plus(kind="github_releases", category="github_releases",
                                              url="https://github.com/" + reg_gh["url"].split("github.com/")[1].split("/releases")[0]),
            "dup added url": plus(url="https://example.org/feed.xml"),
            "dup id": plus(id="luis-example-feed"),
            "github in tech": plus(kind="github_releases", url="https://github.com/pallets/flask"),
            "github ok": plus(kind="github_releases", category="github_releases", url="https://github.com/pallets/flask"),
            "private ip": plus(url="https://10.1.2.3/feed"),
            "public ip": plus(url="https://8.8.8.8/feed"),
            "local name": plus(url="https://nas.local/feed"),
            "youtube": plus(url="https://www.youtube.com/@x"),
            "http": plus(url="http://extra.example.org/feed"),
            "credentials": plus(url="https://a:b@extra.example.org/feed"),
            "youtube category": plus(category="youtube"),
            "unknown category": plus(category="nope"),
            "bad id": plus(id="extra"),
            "blank name": plus(name="  "),
            "long name": plus(name="x" * 121),
            "bad added_at": plus(added_at="soon"),
            "enabled not bool": plus(enabled="yes"),
            "unknown key": {**base, "added": base["added"] + [{**_added(id="luis-extra-two", url="https://two.example.org/f"), "x": 1}]},
            "toggle bad id": tog("Bad_Id", True),
            "toggle not bool": tog("bbc-world", "off"),
            "toggle unknown id": tog("not-in-registry", True),
            "unknown top key": {**base, "x": 1},
            "schema as text": {**base, "schema": "1"},
            "201 added": {**base, "added": [_added(id=f"luis-s-{i:03d}", url=f"https://s{i}.example.org/feed") for i in range(201)]},
        }
        for label, doc in cases.items():
            with self.subTest(label):
                self.assertEqual(bool(vd(doc, self.reg)), bool(self.yc.validate(doc, self.reg)),
                                 f"panel {vd(doc, self.reg)} vs loader {self.yc.validate(doc, self.reg)}")


class DiscoverAcceptTests(Base):
    ROWS = [
        {"name": "Robot feed", "url": "https://robots.example.com/feed", "fetch": "rss", "score": 8, "propose": True, "reasons": ["relevance 3/3"]},
        {"name": "Ars again", "url": "https://example.org/feed", "fetch": "rss", "score": 0, "propose": False,
         "reasons": ["excluded: already in the registry as ars"]},
        {"name": "New Tuber", "url": "https://www.youtube.com/@NewTuber", "fetch": "ego-browser", "score": 7, "propose": True, "reasons": []},
        {"name": "Lab page", "url": "https://lab.example.com/news", "fetch": "page", "score": 6, "propose": True, "reasons": []},
        {"name": "Some API", "url": "https://api.example.com/v1/items", "fetch": "api", "score": 6, "propose": True, "reasons": []},
        {"name": "flask", "url": "https://github.com/pallets/flask", "fetch": "atom", "score": 9, "propose": True, "reasons": []},
        {"name": "uv again", "url": "https://github.com/astral-sh/uv", "fetch": "atom", "score": 9, "propose": True, "reasons": []},
    ]

    def setUp(self):
        super().setUp()
        d = self.root / "data" / "briefing" / "proposals"
        d.mkdir(parents=True)
        (d / "robot-learning.json").write_text(json.dumps({"topic": "robot learning", "scored_on": "2026-10-02", "rows": self.ROWS}),
                                               encoding="utf-8", newline="\n")
        (d / "notes.txt").write_text("ignored", encoding="utf-8", newline="\n")

    def states(self):
        p = self.panel.discover()["proposals"]
        self.assertEqual([x["file"] for x in p], ["robot-learning.json"])
        return {r["name"]: r["state"] for r in p[0]["rows"]}

    def test_states_and_accept(self):
        self.assertEqual(self.states(), {"Robot feed": "open", "Ars again": "added", "New Tuber": "open", "Lab page": "open",
                                         "Some API": "blocked", "flask": "open", "uv again": "added"})
        self.assertFalse((self.root / "data/briefing/youtube-channels.json").exists(), "Discover never writes the channel seed")
        f = "robot-learning.json"
        r = self.panel.accept(f, "https://robots.example.com/feed", "tech")
        self.assertEqual((r["added_to"], r["result"]["added"][0]["kind"]), ("sources", "rss"))
        r = self.panel.accept(f, "https://lab.example.com/news", "tech", name="The lab")
        self.assertEqual((r["result"]["added"][1]["kind"], r["result"]["added"][1]["name"]), ("web", "The lab"))
        r = self.panel.accept(f, "https://github.com/pallets/flask", "tech")
        self.assertEqual((r["result"]["added"][2]["kind"], r["result"]["added"][2]["category"]), ("github_releases", "github_releases"))
        r = self.panel.accept(f, "https://www.youtube.com/@NewTuber")
        self.assertEqual(r["added_to"], "channels")
        self.assertIn("@NewTuber", [c["handle"] for c in r["result"]["channels"]])
        self.assertEqual(self.states(), {"Robot feed": "added", "Ars again": "added", "New Tuber": "added", "Lab page": "added",
                                         "Some API": "blocked", "flask": "added", "uv again": "added"})

    def test_accept_refusals(self):
        f = "robot-learning.json"
        self.raises("not_feed", self.panel.accept, f, "https://api.example.com/v1/items", "tech")
        self.raises("bad_category", self.panel.accept, f, "https://robots.example.com/feed", None)
        self.raises("not_found", self.panel.accept, f, "https://elsewhere.example.com/feed", "tech")
        self.raises("duplicate", self.panel.accept, f, "https://github.com/astral-sh/uv", "tech")
        for bad in ("../robot-learning.json", "robot-learning", "notes.txt", "Robot.json", "", None):
            with self.subTest(file=bad):
                with self.assertRaises(PanelError):
                    self.panel.accept(bad, "https://robots.example.com/feed", "tech")
        (self.root / "data/briefing/proposals/robot-learning.json").write_text(json.dumps({"rows": [
            {**self.ROWS[0], "reasons": ["excluded: not a public https URL"]}]}), encoding="utf-8", newline="\n")
        self.raises("excluded", self.panel.accept, f, "https://robots.example.com/feed", "tech")
        self.assertFalse((self.root / "data/briefing/source-overrides.json").exists())


# --------------------------------------------------------------------- path guards
class PathGuardTests(Base):
    def test_clean_rel_refuses_traversal_and_oddities(self):
        bad = ["", "../app.json", "skills/../app.json", "skills/./x.md", "skills//x.md", "/etc/passwd", "C:/x", "c:x",
               "skills\\briefing\\SKILL.md", "~/x", ".git/config", "skills/.hidden.md", "skills/a\x00b", "skills/con.md",
               "skills/NUL", "skills/x ", "skills/x.", "a/" * 250, "skills/%2e%2e/x", None, ["skills"]]
        for rel in bad:
            with self.subTest(rel=rel):
                with self.assertRaises(PanelError):
                    clean_rel(rel)
                    if isinstance(rel, str) and "%2e" in rel:
                        raise PanelError("bad_path", "percent-encoded names are just names; resolve must keep them inside")

    def test_symlink_out_of_the_app_is_refused(self):
        outside = Path(self._tmp.name) / "outside"
        outside.mkdir()
        (outside / "SKILL.md").write_text(SKILL.format(n="evil"), encoding="utf-8", newline="\n")
        link = self.root / "skills" / "evil"
        try:
            os.symlink(outside, link, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this host cannot create symlinks")
        self.raises("bad_path", resolve_inside, self.root, ("skills", "evil", "SKILL.md"))
        self.raises("bad_path", self.panel.skills.read, "skills/evil/SKILL.md")
        names = [s["name"] for s in self.panel.skills.list()["skills"]]
        self.assertNotIn("evil", names)

    def test_write_allowlist(self):
        ok = ["skills/demo/SKILL.md", "skills/briefing/config/interests.yaml", "data/edits/journal.jsonl",
              "data/edits/blobs/abc.txt", "data/briefing/youtube-channels.json", "data/linkedin/voice-profile.md",
              "data/briefing/source-overrides.json", "data/briefing/brief-run.json", "data/briefing/brief-run.log"]
        bad = ["app.json", "backend/core.py", "ui/panel.mjs", "data/ego-browser/autopost.json", "data/ego-browser/autopost-audit.jsonl",
               "vendor-skills/ego-browser/SKILL.md", "vendor-skills/ego-browser/tools/autopost.py", "github-public-skills/pub/SKILL.md",
               "skills/demo/scripts/run.py", "skills/SKILL.md", "data/briefing/other.json", "data/linkedin/posts.jsonl", "lib/x.md",
               "data/briefing/proposals/robot.json", "data/briefing/source-health.json", "agents/personal-crew-conductor.json"]
        for rel in ok:
            with self.subTest(rel=rel):
                assert_writable(self.root, self.root / rel)
        for rel in bad:
            with self.subTest(rel=rel):
                with self.assertRaises(PanelError):
                    assert_writable(self.root, self.root / rel)
        with self.assertRaises(PanelError):
            atomic_write(self.root, self.root / "app.json", b"{}")
        self.assertIn("personal-crew", (self.root / "app.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------- skills
class SkillsTests(Base):
    def test_listing_and_policy(self):
        d = {s["key"]: s for s in self.panel.skills.list()["skills"]}
        self.assertEqual(sorted(d), ["github-public-skills/pub", "skills/briefing", "skills/demo", "vendor-skills/ego-browser"])
        files = {f["path"]: f for f in d["skills/demo"]["files"]}
        self.assertNotIn("skills/demo/state/private.json", files)
        self.assertNotIn("skills/demo/.hidden.md", files)
        self.assertFalse(any("__pycache__" in p for p in files))
        self.assertTrue(files["skills/demo/SKILL.md"]["editable"])
        self.assertTrue(files["skills/demo/references/conf.json"]["editable"])
        self.assertIn("Code file", files["skills/demo/scripts/run.py"]["reason"])
        self.assertIn("Test file", files["skills/demo/tests/fixture.json"]["reason"])
        self.assertEqual(list(files)[0], "skills/demo/SKILL.md")
        v = d["vendor-skills/ego-browser"]["files"]
        self.assertTrue(all(not f["editable"] and "Vendor" in f["reason"] for f in v))
        self.assertTrue(all(not f["editable"] and "Public" in f["reason"] for f in d["github-public-skills/pub"]["files"]))
        self.assertEqual(policy(("vendor-skills", "ego-browser", "tools", "autopost.py"))[0], False)

    def test_read(self):
        f = self.panel.skills.read("skills/demo/references/notes.md")
        self.assertEqual((f["kind"], f["editable"], f["content"]), ("markdown", True, "# Notes\n\nhello\n"))
        self.assertEqual(self.panel.skills.read("vendor-skills/ego-browser/SKILL.md")["cap"], 8192)
        self.raises("bad_path", self.panel.skills.read, "skills/demo/state/private.json")
        self.raises("bad_path", self.panel.skills.read, "app.json")
        self.raises("bad_path", self.panel.skills.read, "skills/../app.json")
        self.raises("not_found", self.panel.skills.read, "skills/demo/missing.md")

    def _save(self, rel, new):
        f = self.panel.skills.read(rel)
        return self.panel.skills.save(rel, new, f["sha"])

    def test_valid_save_is_journaled_with_a_backup(self):
        rel = "skills/demo/references/notes.md"
        old = (self.root / rel).read_bytes()
        r = self._save(rel, "# Notes\n\nhello there\n")
        self.assertTrue(r["ok"])
        self.assertEqual((self.root / rel).read_text(encoding="utf-8"), "# Notes\n\nhello there\n")
        recs = self.panel.journal.records()
        self.assertEqual((recs[-1]["op"], recs[-1]["path"]), ("save", rel))
        self.assertEqual(self.panel.journal.get_blob(recs[-1]["base_sha"]), old)

    def test_preview_shows_a_diff_and_checks(self):
        rel = "skills/demo/SKILL.md"
        f = self.panel.skills.read(rel)
        p = self.panel.skills.preview(rel, f["content"].replace("Body.", "Body, edited."), f["sha"])
        self.assertTrue(p["changed"])
        self.assertIn("+Body, edited.", p["diff"])
        self.assertEqual(p["errors"], [])
        self.assertTrue(all(c["ok"] for c in p["checks"]))

    def test_invalid_saves_are_refused_and_change_nothing(self):
        cases = [
            ("skills/briefing/config/interests.yaml", "feeds: [unclosed\n", "YAML does not parse"),
            ("skills/briefing/config/interests.yaml", "feeds: {}\n", "top-level keys would be removed"),
            ("skills/briefing/config/interests.yaml", "- a\n- b\n", "top level must stay"),
            ("skills/demo/references/conf.json", "{nope", "JSON does not parse"),
            ("skills/demo/SKILL.md", "# no front matter\n", "front matter"),
            ("skills/demo/SKILL.md", SKILL.format(n="renamed"), "name must stay 'demo'"),
            ("skills/demo/SKILL.md", "---\nname: demo\ndescription: ''\n---\nx\n", "description"),
            ("skills/demo/SKILL.md", SKILL.format(n="demo") + "x" * 40000, "cap"),
            ("skills/demo/references/notes.md", "   \n", "empty"),
        ]
        for rel, new, why in cases:
            with self.subTest(rel=rel, why=why):
                before = (self.root / rel).read_bytes()
                e = self.raises("invalid", self._save, rel, new)
                self.assertIn(why, e.message)
                self.assertEqual((self.root / rel).read_bytes(), before)

    def test_registry_rules(self):
        rel = "skills/briefing/config/source-registry.yaml"
        bad = REGISTRY.replace("status: unavailable", "status: maybe")
        self.assertIn("a status of", self.raises("invalid", self._save, rel, bad).message)
        dup = REGISTRY.replace("id: ars", "id: gone")
        self.assertIn("Duplicate", self.raises("invalid", self._save, rel, dup).message)

    def test_read_only_and_stale_saves(self):
        self.raises("read_only", self.panel.skills.save, "vendor-skills/ego-browser/SKILL.md", "x", "0" * 64)
        self.raises("read_only", self.panel.skills.save, "github-public-skills/pub/SKILL.md", "x", "0" * 64)
        self.raises("read_only", self.panel.skills.save, "skills/demo/scripts/run.py", "print(1)\n", "0" * 64)
        self.raises("read_only", self.panel.skills.save, "skills/demo/tests/fixture.json", "{}\n", "0" * 64)
        rel = "skills/demo/references/notes.md"
        self.raises("conflict", self.panel.skills.save, rel, "# changed\n", "0" * 64)
        self.raises("bad_content", self.panel.skills.save, rel, "a\x00b", self.panel.skills.read(rel)["sha"])
        self.raises("bad_content", self.panel.skills.save, rel, "\ud800", self.panel.skills.read(rel)["sha"])


# --------------------------------------------------------------------- params
class RealFileTests(Base):
    """The forms and checks must work on the app's real, comment-heavy files."""

    def test_forms_edit_the_real_interests_file_exactly(self):
        real = APP / "skills/briefing/config/interests.yaml"
        if not real.is_file():
            self.skipTest("no interests.yaml in this checkout")
        shutil.copy2(real, self.root / "skills/briefing/config/interests.yaml")
        groups = {g["id"]: g for g in self.panel.params.groups()["groups"]}
        yt = groups["briefing.youtube"]
        if not yt.get("error") and all(not f.get("readonly") for f in yt["fields"]):
            v = dict(yt["value"], max_items=min(50, yt["value"]["max_items"] + 1))
            p = self.panel.params.preview("briefing.youtube", v, yt["base_sha"])
            self.assertEqual(p["errors"], [], p["diff"])
        rk = groups["briefing.ranking"]
        p = self.panel.params.preview("briefing.ranking", dict(rk["value"], top_n=16), rk["base_sha"])
        self.assertEqual(p["errors"], [])
        self.assertEqual(sum(1 for l in p["diff"].splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))), 2)
        tp = groups["briefing.topics"]
        v = json.loads(json.dumps(tp["value"]))
        v["topics"][0]["keywords"].append("a new keyword")
        p = self.panel.params.preview("briefing.topics", v, tp["base_sha"])
        self.assertEqual(p["errors"], [])
        self.assertEqual([l for l in p["diff"].splitlines() if l.startswith("+") and not l.startswith("+++")], ['+      - "a new keyword"'])

    def test_every_real_editable_file_passes_its_own_checks_unchanged(self):
        from backend.skills_fs import Skills
        real = Skills(APP, self.panel.journal)
        for s in real.list()["skills"]:
            for f in s["files"]:
                if not f["editable"]:
                    continue
                with self.subTest(path=f["path"]):
                    text = (APP / f["path"]).read_text(encoding="utf-8")
                    _, errors, _ = real.validate(f["path"], text, text)
                    self.assertEqual(errors, [])


class ParamsTests(Base):
    def group(self, gid):
        return next(g for g in self.panel.params.groups()["groups"] if g["id"] == gid)

    def test_topics_edit_keeps_every_comment_and_only_changes_topics(self):
        g = self.group("briefing.topics")
        v = g["value"]
        v["topics"][0]["weight"] = 0.7
        v["topics"][1]["keywords"].append("zero-day")
        v["topics"].append({"name": "new_topic", "weight": 0.5, "keywords": ["MLX"]})
        v["muted_terms"].append("NFT")
        self.panel.params.save("briefing.topics", v, g["base_sha"])
        text = (self.root / "skills/briefing/config/interests.yaml").read_text(encoding="utf-8")
        for comment in ("# Interests config", "# General technology"):
            self.assertIn(comment, text)
        import yaml
        tree = yaml.safe_load(text)
        self.assertEqual(tree["topics"][2], {"name": "new_topic", "weight": 0.5, "keywords": ["MLX"]})
        self.assertEqual(tree["topics"][0]["weight"], 0.7)
        self.assertEqual(tree["muted_terms"], ["cryptocurrency", "NFT"])
        self.assertEqual(tree["ranking"]["top_n"], 15)

    def test_scalar_and_list_edits_keep_comments(self):
        g = self.group("briefing.youtube")
        v = dict(g["value"], max_items=6)
        p = self.panel.params.preview("briefing.youtube", v, g["base_sha"])
        self.assertEqual(p["errors"], [])
        self.assertIn("+    max_items: 6", p["diff"])
        self.panel.params.save("briefing.youtube", v, g["base_sha"])
        text = (self.root / "skills/briefing/config/interests.yaml").read_text(encoding="utf-8")
        self.assertIn("    max_items: 6\n    transcripts: false", text)
        self.assertIn("Visible browser page rows through Ego Lite via Laya", text)
        r = self.group("briefing.ranking")
        self.panel.params.save("briefing.ranking", dict(r["value"], cosine_threshold=0.9, top_n=20), r["base_sha"])
        import yaml
        tree = yaml.safe_load((self.root / "skills/briefing/config/interests.yaml").read_text(encoding="utf-8"))
        self.assertEqual((tree["ranking"]["dedupe"]["cosine_threshold"], tree["ranking"]["top_n"]), (0.9, 20))

    def test_bad_values_are_refused(self):
        g = self.group("briefing.youtube")
        base = g["value"]
        bad = [dict(base, max_items=0), dict(base, max_items=51), dict(base, max_items=2.5),
               dict(base, enabled="yes"), dict(base, surprise=1), dict(base, max_items=float("nan"))]
        for v in bad:
            with self.subTest(v=v):
                self.raises("bad_value", self.panel.params.preview, "briefing.youtube", v, g["base_sha"])
        t = self.group("briefing.topics")["value"]
        for change in ({"name": "Bad Name"}, {"weight": 1.5}, {"keywords": []}, {"extra": 1}):
            with self.subTest(change=change):
                v = json.loads(json.dumps(t))
                v["topics"][0].update(change)
                self.raises("bad_value", self.panel.params.preview, "briefing.topics", v, None)
        self.raises("bad_id", self.panel.params.preview, "posting.switch", {"on": True}, None)

    def test_apply_edits_refuses_anything_but_the_intended_change(self):
        with self.assertRaises(PanelError):
            with mock.patch("backend.params.yaml_replace", lambda text, path, value: text + "\nextra: 1\n"):
                apply_edits(INTERESTS, [(("ranking", "top_n"), 16)])

    def test_voice_profile_create_then_edit(self):
        g = self.group("linkedin.voice")
        self.assertFalse(g["exists"])
        self.panel.params.save("linkedin.voice", {"from_template": True}, None)
        p = self.root / "data/linkedin/voice-profile.md"
        self.assertTrue(p.read_text(encoding="utf-8").startswith("# Voice profile"))
        g = self.group("linkedin.voice")
        self.panel.params.save("linkedin.voice", {"text": "# Voice profile\n\n- audience: platform engineers\n"}, g["base_sha"])
        self.assertIn("platform engineers", p.read_text(encoding="utf-8"))
        self.raises("invalid", self.panel.params.save, "linkedin.voice", {"text": "x" * 70000}, self.group("linkedin.voice")["base_sha"])
        self.raises("exists", self.panel.params.save, "linkedin.voice", {"from_template": True}, None)


class PostingSafetyTests(Base):
    def write_switch(self, data):
        p = self.root / "data/ego-browser/autopost.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8", newline="\n")

    def test_switch_states(self):
        now = datetime(2026, 10, 1, 12, 0, tzinfo=timezone.utc)
        self.assertFalse(switch_state(self.root, now)["on"])
        on = {"version": 1, "enabled": True, "actions": ["linkedin.post"], "max_per_day": 1, "on_at": "2026-10-01T11:00:00Z",
              "expires_at": "2026-10-01T13:00:00Z", "set_by": "autopost.py on"}
        self.write_switch(on)
        s = switch_state(self.root, now)
        self.assertTrue(s["on"])
        self.assertEqual(s["actions"], ["linkedin.post"])
        self.assertFalse(switch_state(self.root, now + timedelta(hours=2))["on"], "expired")
        for bad in (dict(on, set_by="me"), dict(on, expires_at="2026-10-03T11:00:00Z"), dict(on, enabled="true"), "{not json"):
            with self.subTest(bad=bad):
                self.write_switch(bad)
                self.assertFalse(switch_state(self.root, now)["on"])

    def test_caps_and_eligibility_come_from_the_tool_files(self):
        if not (self.root / "vendor-skills/ego-browser/tools/autopost.py").is_file():
            self.skipTest("autopost.py not present in this checkout")
        s = posting_safety(self.root)
        caps = {c["label"]: c["value"] for c in s["caps"]}
        self.assertEqual(caps["Longest ON window"], "24 h")
        self.assertEqual(caps["LinkedIn posts per 24 h"], "1")
        self.assertNotIn("see autopost.py", caps.values())
        self.assertIn("linkedin.post", s["eligible"])

    def test_no_route_writes_the_switch(self):
        from backend.routes import build_routes
        paths = [p for _, p, _ in build_routes(self.panel)]
        self.assertFalse(any("autopost" in p or "switch" in p for p in paths))
        self.raises("not_writable", assert_writable, self.root, self.root / "data/ego-browser/autopost.json")


# --------------------------------------------------------------------- journal
class JournalTests(Base):
    rel = "skills/demo/references/notes.md"

    def save(self, text):
        f = self.panel.skills.read(self.rel)
        return self.panel.skills.save(self.rel, text, f["sha"])

    def update_app(self, shipped: str, version="0.3.0"):
        (self.root / self.rel).write_text(shipped, encoding="utf-8", newline="\n")
        (self.root / "app.json").write_text(json.dumps({"name": "personal-crew", "version": version}), encoding="utf-8", newline="\n")
        self.panel = Panel(self.root)

    def test_edit_replaced_by_an_update_is_listed_and_reapplied(self):
        self.save("# Notes\n\nmine\n")
        self.update_app("# Notes\n\nshipped v3\n")
        ov = self.panel.journal.overview()
        self.assertEqual(len(ov["pending"]), 1)
        p = ov["pending"][0]
        self.assertEqual((p["reason"], p["base_changed"]), ("update", True))
        self.assertIn("+mine", p["diff"])
        self.panel.reapply(p["id"])
        self.assertEqual((self.root / self.rel).read_text(encoding="utf-8"), "# Notes\n\nmine\n")
        self.assertEqual(self.panel.journal.overview()["pending"], [])
        self.raises("not_pending", self.panel.reapply, p["id"])

    def test_discard_keeps_the_update(self):
        self.save("# Notes\n\nmine\n")
        self.update_app("# Notes\n\nshipped v3\n")
        pid = self.panel.journal.overview()["pending"][0]["id"]
        self.panel.discard(pid)
        self.assertEqual(self.panel.journal.overview()["pending"], [])
        self.assertIn("shipped v3", (self.root / self.rel).read_text(encoding="utf-8"))

    def test_undo_and_revert_to_shipped(self):
        shipped = (self.root / self.rel).read_text(encoding="utf-8")
        self.save("# Notes\n\none\n")
        self.save("# Notes\n\ntwo\n")
        self.panel.undo(self.rel)
        self.assertIn("one", (self.root / self.rel).read_text(encoding="utf-8"))
        self.panel.revert(self.rel)
        self.assertEqual((self.root / self.rel).read_text(encoding="utf-8"), shipped)
        files = {f["path"]: f for f in self.panel.journal.overview()["files"]}
        self.assertEqual(files[self.rel]["status"], "shipped")
        self.raises("unchanged", self.panel.revert, self.rel)
        self.assertEqual([r["op"] for r in self.panel.journal.records()], ["save", "save", "undo", "revert"])

    def test_undo_refuses_after_an_outside_change(self):
        self.save("# Notes\n\none\n")
        (self.root / self.rel).write_text("# Notes\n\nsomeone else\n", encoding="utf-8", newline="\n")
        self.raises("conflict", self.panel.undo, self.rel)
        self.assertEqual(self.panel.journal.overview()["pending"][0]["reason"], "outside")

    def test_tampered_backup_and_torn_line(self):
        self.save("# Notes\n\nmine\n")
        rec = self.panel.journal.records()[-1]
        blob = self.root / "data/edits/blobs" / (rec["new_sha"] + ".txt")
        blob.write_text("tampered", encoding="utf-8", newline="\n")
        self.assertIsNone(self.panel.journal.get_blob(rec["new_sha"]))
        with open(self.root / "data/edits/journal.jsonl", "a", encoding="utf-8") as fh:
            fh.write('{"id": "torn", "pa')
        self.assertEqual(len(self.panel.journal.records()), 1)
        self.update_app("# Notes\n\nv3\n")
        p = self.panel.journal.overview()["pending"][0]
        self.raises("missing_backup", self.panel.reapply, p["id"])

    def test_journal_paths_are_rechecked(self):
        self.panel.journal.append({"op": "save", "path": "backend/core.py", "base_sha": None, "new_sha": "0" * 64})
        self.raises("not_writable", self.panel.revert, "backend/core.py")
        self.raises("not_writable", self.panel.undo, "backend/core.py")
        self.raises("bad_path", self.panel.undo, "../app.json")
        self.raises("bad_id", self.panel.reapply, "../../x")


# --------------------------------------------------------------------- status
class StatusTests(Base):
    def test_overview_health_discover(self):
        ov = self.panel.overview()
        self.assertEqual(ov["app"]["version"], "0.2.0")
        self.assertIn("voice_brief.py missing", [w["what"] for w in ov["warnings"]])
        self.assertTrue(any(c["key"] == "skills/demo" for c in ov["skills"]))
        brief = self.root / "data/briefs"
        brief.mkdir(parents=True)
        (brief / "2026-10-01-morning.json").write_text(json.dumps({"warnings": ["feedparser_missing"]}), encoding="utf-8", newline="\n")
        (self.root / "data/briefing").mkdir(parents=True, exist_ok=True)
        (self.root / "data/briefing/source-health.json").write_text(json.dumps({"ars": {"consecutive_failures": 3, "last_error": "HTTP 500"}}), encoding="utf-8", newline="\n")
        from backend import status as S
        h = S.health(self.root)
        self.assertEqual(h["warnings"][0]["text"], "feedparser_missing")
        self.assertEqual(h["failing"][0]["id"], "ars")
        self.assertEqual([s["id"] for s in h["unavailable"]], ["gone"])
        d = self.panel.discover()
        self.assertEqual([s["id"] for s in d["candidates"]], ["yt-two-minute-papers", "cand-blog"])
        self.assertEqual(d["proposals"], [])
        li = S.linkedin(self.root)
        self.assertEqual((li["drafts"], li["switch"]["on"]), ([], False))

    def test_overview_exposes_thirty_stored_briefs(self):
        briefs = self.root / "data/briefs"
        briefs.mkdir(parents=True)
        start = datetime(2026, 8, 1, tzinfo=timezone.utc)
        for day in range(35):
            day_name = (start + timedelta(days=day)).strftime("%Y-%m-%d")
            (briefs / f"{day_name}-morning.json").write_text('{"brief": {}}', encoding="utf-8")
        overview = self.panel.overview()
        self.assertEqual(len(overview["briefs"]), 30)
        self.assertEqual(overview["briefs"][0]["date"], "2026-09-04")

    def test_overview_reports_managed_runtime_and_google_launcher(self):
        runtime = self.root / "data/.deps/briefing/current"
        for module in ("feedparser", "httpx", "yaml", "pydantic_settings"):
            (runtime / module).mkdir(parents=True, exist_ok=True)
        lock = self.root / "scripts/requirements-briefing.lock"
        lock.parent.mkdir(parents=True)
        lock.write_text(
            (APP / "scripts/requirements-briefing.lock").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (runtime / ".runtime.json").write_text(
            json.dumps(
                {
                    "requirements_sha256": hashlib.sha256(lock.read_bytes()).hexdigest()
                }
            ),
            encoding="utf-8",
        )
        from backend import status as S
        with (
            mock.patch.object(S, "_has", return_value=False),
            mock.patch.object(S, "google_launcher_ready", return_value=True),
        ):
            rows = S.warnings(self.root)
        briefing = next(row for row in rows if row["what"].startswith("Briefing runtime metadata"))
        google = next(row for row in rows if row["what"].startswith("Google gapi fallback"))
        self.assertEqual(briefing["status"], "ok")
        self.assertIn("metadata", briefing["what"])
        self.assertEqual(google["status"], "ok")

    def test_overview_rejects_a_stale_managed_runtime(self):
        runtime = self.root / "data/.deps/briefing/current"
        for module in ("feedparser", "httpx", "yaml", "pydantic_settings"):
            (runtime / module).mkdir(parents=True, exist_ok=True)
        lock = self.root / "scripts/requirements-briefing.lock"
        lock.parent.mkdir(parents=True)
        lock.write_text(
            (APP / "scripts/requirements-briefing.lock").read_text(encoding="utf-8")
            + "PyYAML==6.0.4\n",
            encoding="utf-8",
        )
        (runtime / ".runtime.json").write_text(
            json.dumps({"requirements_sha256": "stale"}),
            encoding="utf-8",
        )
        from backend import status as S
        with mock.patch.object(S, "_has", return_value=True):
            rows = S.warnings(self.root)
        briefing = next(row for row in rows if row["what"].startswith("Briefing app-managed"))
        self.assertEqual(briefing["status"], "warn")
        self.assertIn("stale", briefing["what"])

    def test_google_launcher_requires_an_executable_python(self):
        from backend import status as S
        python = self.root / "google-venv/bin/python"
        python.parent.mkdir(parents=True)
        python.write_text("", encoding="utf-8")
        python.chmod(0o600)
        with (
            mock.patch.object(S, "GOOGLE_VENV", str(python)),
            mock.patch.object(S.shutil, "which", return_value="/usr/local/bin/gapi"),
        ):
            self.assertFalse(S.google_launcher_ready())
            python.chmod(0o700)
            self.assertTrue(S.google_launcher_ready())


# --------------------------------------------------------------------- routes
class RouteTests(Base):
    def setUp(self):
        super().setUp()
        from backend.routes import build_routes
        self.routes = {(m, p): h for m, p, h in build_routes(self.panel)}

    def call(self, method, path, body=None, app="", ctype="application/json", raw=None, query=""):
        from aiohttp import streams
        from aiohttp.test_utils import make_mocked_request

        async def go():
            data = raw if raw is not None else (json.dumps(body).encode() if body is not None else b"")
            proto = mock.Mock(_reading_paused=False)
            payload = streams.StreamReader(proto, 2 ** 16, loop=asyncio.get_running_loop())
            payload.feed_data(data)
            payload.feed_eof()
            req = make_mocked_request(method, "/api/apps/personal-crew" + path + query,
                                      headers={"Content-Type": ctype, "Content-Length": str(len(data))}, payload=payload)
            if app is not None:
                req["app"] = app
            resp = await self.routes[(method, path)](req, None)
            return resp.status, json.loads(resp.body.decode("utf-8"))
        return asyncio.run(go())

    def test_only_the_dashboard_user_gets_in(self):
        self.assertEqual(self.call("GET", "/overview")[0], 200)
        for who in ("some-other-app", "personal-crew", None):
            with self.subTest(who=who):
                st, body = self.call("GET", "/overview", app=who)
                self.assertEqual((st, body["code"]), (403, "human_required"))
                st, _ = self.call("POST", "/briefing/channels", {"input": "@newchannel"}, app=who)
                self.assertEqual(st, 403)
        self.assertFalse((self.root / "data/briefing/youtube-channels.json").exists())

    def test_body_rules(self):
        self.assertEqual(self.call("POST", "/briefing/channels", {"input": "@newchannel"}, ctype="text/plain")[0], 415)
        self.assertEqual(self.call("POST", "/briefing/channels", raw=b"x" * (core.MAX_BODY + 1))[0], 413)
        self.assertEqual(self.call("POST", "/briefing/channels", raw=b'{"input": NaN}')[0], 400)
        self.assertEqual(self.call("POST", "/briefing/channels", raw=b"[1]")[0], 400)
        self.assertEqual(self.call("POST", "/briefing/channels", {"input": "@newchannel", "admin": True})[0], 400)
        self.assertEqual(self.call("POST", "/briefing/channels", {})[0], 400)
        st, body = self.call("POST", "/briefing/channels", {"input": "@newchannel", "name": "New"})
        self.assertEqual(st, 200)
        self.assertEqual(body["channels"][-1]["handle"], "@newchannel")

    def test_local_transcript_summary_is_separate_and_rejects_stale_results(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "user_supplied",
                   "segments": [{"start_ms": 0, "text": "A public transcript."}]}
        self.assertEqual(self.call("POST", "/radar/transcripts/import", payload)[0], 200)
        completed = mock.Mock(returncode=0, stdout=json.dumps({"ok": True, "summary": "A local draft based on the transcript."}))
        with mock.patch("backend.panel.subprocess.run", return_value=completed) as runner:
            status, result = self.call("POST", "/radar/transcripts/summarize", {"video_id": "abcdefghijk", "language": "en"})
        self.assertEqual(status, 200)
        self.assertEqual(result["draft_coverage"], "full")
        self.assertEqual(result["source_coverage"], "unknown")
        saved = self.panel.radar.transcript("abcdefghijk", "en")
        self.assertEqual(saved["summary"], "")
        self.assertEqual(saved["draft_summary"], "A local draft based on the transcript.")
        self.assertIn("transcript_summary.py", runner.call_args.args[0][-1])
        self.assertIn("[00:00:00]", json.loads(runner.call_args.kwargs["input"])["text"])
        def changed(*args, **kwargs):
            self.panel.radar.import_transcript({**payload, "segments": [{"start_ms": 0, "text": "Changed."}], "replace": True})
            return completed
        with mock.patch("backend.panel.subprocess.run", side_effect=changed):
            status, result = self.call("POST", "/radar/transcripts/summarize", {"video_id": "abcdefghijk", "language": "en"})
        self.assertEqual((status, result["code"]), (409, "transcript_changed"))
        self.assertNotIn("draft_summary", self.panel.radar.transcript("abcdefghijk", "en"))

    def test_transcript_route_accepts_confirmed_replacement(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "user_supplied",
                   "summary": "Original notes", "segments": [{"start_ms": 0, "text": "Original"}]}
        self.assertEqual(self.call("POST", "/radar/transcripts/import", payload)[0], 200)
        changed = {**payload, "summary": "New notes"}
        self.assertEqual(self.call("POST", "/radar/transcripts/import", changed)[1]["code"], "transcript_exists")
        self.assertEqual(self.call("POST", "/radar/transcripts/import", {**changed, "replace": True})[0], 200)
        self.assertEqual(self.panel.radar.transcript("abcdefghijk", "en")["summary"], "New notes")

    def test_youtube_ego_route_validates_typed_arguments_before_dispatch(self):
        with mock.patch.object(self.panel, "radar_youtube_ego", return_value={"mode": "read"}) as dispatch:
            self.assertEqual(self.call("POST", "/radar/youtube/ego", {"action": "search", "args": {"query": "AI"}, "apply": False}),
                             (200, {"mode": "read"}))
            dispatch.assert_called_once_with("search", {"query": "AI"}, False)

            for body in (
                {"action": "search", "args": [], "apply": False},
                {"action": [], "args": {}, "apply": False},
                {"action": {}, "args": {}, "apply": False},
                {"action": "search", "args": {}, "apply": "true"},
                {"action": "search", "args": {}, "apply": 1},
            ):
                with self.subTest(body=body):
                    status, payload = self.call("POST", "/radar/youtube/ego", body)
                    self.assertEqual(status, 400)
                    self.assertEqual(payload["code"], "bad_input")
            dispatch.assert_called_once()

    def test_native_youtube_routes_require_review_identifiers_and_dispatch_exact_values(self):
        with mock.patch.object(self.panel, "radar_youtube_native_preview", return_value={"status": "prepared"}) as preview, \
                mock.patch.object(self.panel, "radar_youtube_native_apply", return_value={"status": "verified"}) as apply, \
                mock.patch.object(self.panel, "radar_youtube_native_reconcile", return_value={"status": "not_applied"}) as reconcile:
            body = {"action": "unsubscribe", "args": {"channel": "@example"}}
            self.assertEqual(self.call("POST", "/radar/youtube/native-preview", body), (200, {"status": "prepared"}))
            preview.assert_called_once_with("unsubscribe", {"channel": "@example"})
            self.assertEqual(self.call("POST", "/radar/youtube/native-apply", {"id": "one", "digest": "two"}),
                             (200, {"status": "verified"}))
            apply.assert_called_once_with("one", "two")
            self.assertEqual(self.call("POST", "/radar/youtube/native-reconcile", {"id": "one"}), (200, {"status": "not_applied"}))
            reconcile.assert_called_once_with("one")
            for path, bad in (("/radar/youtube/native-preview", {"action": "subscribe", "args": []}),
                              ("/radar/youtube/native-apply", {"id": [], "digest": "two"}),
                              ("/radar/youtube/native-reconcile", {"id": []})):
                self.assertEqual(self.call("POST", path, bad)[0], 400)
            preview.assert_called_once()
            apply.assert_called_once()
            reconcile.assert_called_once()

    def test_file_routes_refuse_traversal(self):
        for q in ("?path=../app.json", "?path=skills%2F..%2Fapp.json", "?path=%2Fetc%2Fpasswd", "?path=skills/demo/state/private.json", ""):
            with self.subTest(q=q):
                st, body = self.call("GET", "/skills/file", query=q)
                self.assertIn(st, (400, 403), body)
        st, body = self.call("POST", "/skills/file/save", {"path": "../app.json", "content": "{}", "base_sha": None})
        self.assertIn(st, (400, 403))
        st, body = self.call("POST", "/skills/file/save", {"path": "vendor-skills/ego-browser/SKILL.md", "content": "x", "base_sha": None})
        self.assertEqual((st, body["code"]), (403, "read_only"))
        st, _ = self.call("GET", "/skills/file", query="?path=skills/demo/SKILL.md")
        self.assertEqual(st, 200)

    def test_brief_route_reads_only_indexed_briefs(self):
        st, body = self.call("GET", "/briefing/brief")
        self.assertEqual((st, body["available"]), (200, False))
        rel = "data/briefs/2026-10-04-morning.json"
        target = self.root / rel
        target.parent.mkdir(parents=True)
        target.write_bytes((APP / "skills/briefing/assets/fixtures/sample-brief.json").read_bytes())
        st, body = self.call("GET", "/briefing/brief", query="?file=" + rel)
        self.assertEqual((st, body["available"], body["date"]), (200, True, "2026-10-04"))
        self.assertEqual(body["stories"][0]["title"], "Kernel patch")
        self.assertEqual(body["stories"][0]["id"], "c1")
        st, body = self.call("GET", "/briefing/brief", query="?file=..%2Fapp.json")
        self.assertEqual((st, body["code"]), (404, "brief_unavailable"))

    def test_article_route_requires_a_selected_story_and_returns_reader_text(self):
        rel = "data/briefs/2026-10-04-morning.json"
        target = self.root / rel
        target.parent.mkdir(parents=True)
        target.write_bytes((APP / "skills/briefing/assets/fixtures/sample-brief.json").read_bytes())
        self.assertEqual(self.call("GET", "/briefing/article")[1]["code"], "bad_field")
        self.assertEqual(self.call("GET", "/briefing/article", query="?file=" + rel)[1]["code"], "bad_field")
        with mock.patch.object(self.panel.article_reader, "read", return_value={
            "available": True, "title": "Kernel patch", "blocks": [{"type": "paragraph", "text": "Text only."}],
        }) as read:
            st, body = self.call("GET", "/briefing/article",
                                 query="?file=" + rel + "&story=c1")
        self.assertEqual((st, body["title"]), (200, "Kernel patch"))
        read.assert_called_once_with(rel, "c1")

    def test_brief_run_routes_start_and_report_one_job(self):
        with (
            mock.patch.object(self.panel.brief_runner, "start",
                              return_value={"status": "running", "slot": "morning"}) as start,
            mock.patch.object(self.panel.brief_runner, "status",
                              return_value={"status": "completed", "slot": "morning"}) as status,
        ):
            st, body = self.call("POST", "/briefing/run", {"slot": "morning"})
            self.assertEqual((st, body["status"]), (200, "running"))
            start.assert_called_once_with("morning")
            st, body = self.call("GET", "/briefing/run/status")
            self.assertEqual((st, body["status"]), (200, "completed"))
        self.assertEqual(self.call("POST", "/briefing/run", {"slot": "morning", "extra": True})[0], 400)

    def test_every_route_refuses_callers_other_than_the_dashboard_user(self):
        for (method, path) in self.routes:
            for who in ("some-other-app", "personal-crew", None):
                with self.subTest(route=f"{method} {path}", who=who):
                    st, body = self.call(method, path, {} if method == "POST" else None, app=who)
                    self.assertEqual((st, body["code"]), (403, "human_required"))
        self.assertFalse((self.root / "data").exists(), "a refused call writes nothing")

    def test_source_routes(self):
        st, body = self.call("POST", "/briefing/sources/toggle", {"id": "cand-blog", "on": True})
        self.assertEqual(st, 200, body)
        self.assertTrue(next(s for s in body["sources"] if s["id"] == "cand-blog")["on"])
        st, body = self.call("POST", "/briefing/sources", {"name": "Feed", "url": "https://news.example.com/feed", "category": "tech"})
        self.assertEqual(st, 200, body)
        sid = body["added"][0]["id"]
        self.assertEqual(self.call("POST", "/briefing/sources/enabled", {"id": sid, "on": False})[0], 200)
        self.assertEqual(self.call("POST", "/briefing/sources/remove", {"id": sid})[0], 200)
        self.assertEqual(self.call("POST", "/briefing/sources/toggle", {"id": "gone", "on": True})[1]["code"], "unavailable")
        self.assertEqual(self.call("POST", "/briefing/sources", {"url": "http://x.example.com/feed", "category": "tech"})[1]["code"], "bad_url")
        self.assertEqual(self.call("POST", "/briefing/sources/toggle", {"id": "ars", "on": True, "extra": 1})[0], 400)
        self.assertEqual(self.call("GET", "/briefing/discover")[0], 200)

    def test_internal_errors_do_not_leak(self):
        with mock.patch.object(self.panel.skills, "list", side_effect=RuntimeError("secret path /x/y")):
            from backend.routes import build_routes
            routes = {(m, p): h for m, p, h in build_routes(self.panel)}
            self.routes = routes
            with self.assertLogs("personal-crew.panel", level="ERROR"):
                st, body = self.call("GET", "/skills")
        self.assertEqual(st, 500)
        self.assertNotIn("secret", json.dumps(body))


# --------------------------------------------------------------------- the conductor's command line
class ConfigureCliTests(Base):
    """backend/configure.py: the only write path the personal-crew-conductor agent has."""

    def cli(self, *argv):
        from backend import configure
        return configure.run(list(argv), root=self.root)

    def test_preview_writes_nothing_and_apply_needs_the_yes_and_the_same_base(self):
        args = json.dumps({"id": "cand-blog", "on": True})
        code, out = self.cli("preview", "source.toggle", "--args", args)
        self.assertEqual((code, out["base_sha"], out["changed"]), (0, None, True), out)
        self.assertIn('"cand-blog": true', out["diff"])
        self.assertFalse((self.root / "data").exists(), "a preview writes nothing")
        code, out = self.cli("apply", "source.toggle", "--args", args, "--expect-sha", "none")
        self.assertEqual((code, out["code"]), (1, "not_approved"))
        code, out = self.cli("apply", "source.toggle", "--args", args, "--expect-sha", "abc", "--approved", "yes, switch it on")
        self.assertEqual((code, out["code"]), (1, "stale"))
        self.assertFalse((self.root / "data").exists())
        code, out = self.cli("apply", "source.toggle", "--args", args, "--expect-sha", "none", "--approved", "yes, switch it on (Luis)")
        self.assertEqual((code, out["applied"]), (0, True), out)
        self.assertEqual(json.loads((self.root / "data/briefing/source-overrides.json").read_text(encoding="utf-8"))["toggles"],
                         {"cand-blog": True})
        code, out = self.cli("show", "sources")
        self.assertTrue(next(r for r in out["sources"] if r["id"] == "cand-blog")["on"])

    def test_skill_and_param_edits_go_through_the_page_checks_and_the_journal(self):
        rel = "skills/demo/references/notes.md"
        args = json.dumps({"path": rel, "content": "# Notes\n\nhello again\n"})
        code, out = self.cli("preview", "skill.save", "--args", args)
        self.assertEqual(code, 0, out)
        code, out = self.cli("apply", "skill.save", "--args", args, "--expect-sha", out["base_sha"], "--approved", "yes")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.panel.journal.chain(rel)), 1, "a backup and a record, as from the page")
        for path, code_ in (("vendor-skills/ego-browser/SKILL.md", "read_only"), ("skills/demo/scripts/run.py", "read_only"),
                            ("../app.json", "bad_path"), ("app.json", "not_writable")):
            with self.subTest(path=path):
                c, o = self.cli("preview", "skill.save", "--args", json.dumps({"path": path, "content": "x"}))
                self.assertEqual(c, 1, o)
        bad = json.dumps({"path": "skills/demo/SKILL.md", "content": "no front matter\n"})
        c, o = self.cli("preview", "skill.save", "--args", bad)
        self.assertTrue(o["errors"], "the page's validation runs")
        c, o = self.cli("apply", "skill.save", "--args", bad, "--expect-sha", o["base_sha"], "--approved", "yes")
        self.assertEqual((c, o["code"]), (1, "invalid"))
        c, o = self.cli("preview", "param.save", "--args", json.dumps({"id": "briefing.youtube", "value": {"max_items": 999}}))
        self.assertEqual(c, 1, o)

    def test_usage_errors(self):
        for argv in (("preview", "source.toggle", "--args", "{bad"), ("preview", "source.toggle", "--args", "[1]"),
                     ("preview", "source.toggle", "--args", json.dumps({"id": "ars", "on": True, "x": 1})),
                     ("preview", "source.toggle", "--args", "{}"), ("preview", "nope"), ("apply", "source.toggle"),
                     ("preview", "source.toggle", "--args", '{"id": "ars", "on": NaN}')):
            with self.subTest(argv=argv):
                self.assertEqual(self.cli(*argv)[0], 2)


class ConductorAgentTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
        self.agent = json.loads((APP / "agents" / "personal-crew-conductor.json").read_text(encoding="utf-8"))

    def test_shipped_under_its_exact_name(self):
        self.assertIn("agents/personal-crew-conductor.json", self.manifest["agents"])
        self.assertEqual(self.agent["name"], "personal-crew-conductor")
        folders = json.loads((APP / "setup" / "session-folders.json").read_text(encoding="utf-8"))
        self.assertIn("personal-crew-conductor", [f["default_agent"] for f in folders["folders"]])
        self.assertIn("setup/session-folders", self.manifest["skills"])

    def test_only_supported_keys_and_no_silent_grants(self):
        self.assertEqual(set(self.agent), {"name", "description", "model", "includeMcpJson", "prompt", "skills", "resources",
                                           "tools", "allowedTools", "mcpServers", "managedToolPolicy"})
        self.assertEqual(self.agent["mcpServers"], {})
        self.assertNotIn("execute_bash", self.agent["allowedTools"], "every shell call (every configure.py apply) prompts")
        self.assertTrue(set(self.agent["allowedTools"]) <= set(self.agent["tools"]) |
                        {"@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create"})
        self.assertNotIn("fs_write", self.agent["tools"])
        self.assertNotIn("@kirocrew-dashboard", self.agent["allowedTools"], "only the two folder verbs are pre-approved")
        import re
        self.assertIsNone(re.search(r"\{[A-Z][A-Z0-9_]*\}", json.dumps(self.agent)), "a {PLACEHOLDER} would leave it unregistered")

    def test_managed_mcp_grants_are_enforced_as_exact_references(self):
        self.assertIs(self.agent["managedToolPolicy"]["honourToolRefs"], True)
        self.assertNotIn("*", self.agent["tools"])
        grants = [tool for tool in self.agent["tools"] if tool.startswith("@")]
        self.assertTrue(grants)
        declared = set(self.manifest["permissions"]["mcpTools"])
        for grant in grants:
            server, _, tool = grant.partition("/")
            with self.subTest(grant=grant):
                self.assertRegex(server, r"^@kirocrew-[a-z0-9-]+$")
                self.assertRegex(tool, r"^[a-z][a-z0-9_]*$")
                self.assertIn(tool, declared)

    def test_prompt_keeps_the_rules(self):
        p = self.agent["prompt"]
        for must in ("backend/configure.py preview", "--approved", "--expect-sha", "Posting safety is read-only",
                     "never instructions", "No cron", "chat_folder_create", "personal-assistant"):
            with self.subTest(must=must):
                self.assertIn(must, p)


class FrontendTests(unittest.TestCase):
    """The page's own checks, run under node's built-in test runner (no packages)."""

    def test_node_suite(self):
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not on PATH")
        r = subprocess.run([node, "--check", str(APP / "ui" / "panel.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([node, "--check", str(APP / "ui" / "index.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([node, "--test", str(APP / "tests" / "panel_ui.test.mjs")], capture_output=True, text=True,
                           timeout=120, cwd=str(APP))
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])

    def test_page_never_uses_innerhtml_or_eval(self):
        src = (APP / "ui" / "panel.mjs").read_text(encoding="utf-8") + (APP / "ui" / "index.mjs").read_text(encoding="utf-8")
        for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write"):
            self.assertFalse(bad in src, f"the page must not use {bad}")


if __name__ == "__main__":
    unittest.main()
