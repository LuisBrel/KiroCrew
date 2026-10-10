"""The YouTube channel file contract (round 13), shared with the dashboard page.

``<app>/data/briefing/youtube-channels.json`` is validated by
``engine/brief/youtube_channels.py`` and by ``references/youtube-channels.schema.json``.
The dashboard side validates against the same schema file and the same fixture
(``tests/fixtures/youtube-channels.json``). Offline: no file outside a temp dir
is written and no network is touched.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

from engine.brief import youtube_channels as yc  # noqa: E402

SCHEMA = json.loads((SKILL / "references" / "youtube-channels.schema.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((SKILL / "tests" / "fixtures" / "youtube-channels.json").read_text(encoding="utf-8"))
REGISTRY = SKILL / "config" / "source-registry.yaml"
NOW = datetime(2026, 10, 1, 23, 30, tzinfo=timezone.utc)
HAVE_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None


def _entry(**over):
    base = {"handle": "@example_channel", "channel_id": None, "url": "https://www.youtube.com/@example_channel",
            "name": "Example", "enabled": True, "added_at": "2026-10-01T23:30:00+02:00", "source": "luis"}
    base.update(over)
    return base


class SchemaAndValidatorAgreeTest(unittest.TestCase):
    def test_fixture_is_valid_for_the_python_validator(self) -> None:
        self.assertEqual(yc.validate(FIXTURE), [])

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_fixture_is_valid_for_the_json_schema(self) -> None:
        import jsonschema

        jsonschema.validate(FIXTURE, SCHEMA)

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_both_refuse_the_same_malformed_entries(self) -> None:
        import jsonschema

        bad_entries = {
            "bad handle": _entry(handle="no-at-sign"),
            "handle too short": _entry(handle="@ab"),
            "bad channel id": _entry(handle=None, channel_id="UCshort"),
            "neither handle nor id": _entry(handle=None, channel_id=None),
            "unknown key": {**_entry(), "extra": 1},
            "bad source": _entry(source="someone"),
            "enabled not a bool": _entry(enabled="yes"),
            "not a youtube url": _entry(url="https://example.com/@x"),
            "missing name": {k: v for k, v in _entry().items() if k != "name"},
        }
        for label, entry in bad_entries.items():
            with self.subTest(label):
                doc = {"schema": 1, "channels": [entry]}
                self.assertTrue(yc.validate(doc), label)
                with self.assertRaises(jsonschema.ValidationError):
                    jsonschema.validate(doc, SCHEMA)

    def test_duplicates_and_size_are_refused(self) -> None:
        # JSON Schema cannot say "unique by handle"; the schema names the rule in
        # x-unique-fields and the validator enforces it.
        self.assertEqual(SCHEMA["x-unique-fields"], ["handle", "channel_id"])
        dup_handle = {"schema": 1, "channels": [_entry(), _entry(handle="@EXAMPLE_channel")]}
        self.assertTrue(any("duplicates handle" in p for p in yc.validate(dup_handle)))
        cid = "UC" + "a" * 22
        dup_id = {"schema": 1, "channels": [_entry(handle=None, channel_id=cid), _entry(handle="@other1", channel_id=cid)]}
        self.assertTrue(any("duplicates channel_id" in p for p in yc.validate(dup_id)))
        many = {"schema": 1, "channels": [_entry(handle=f"@chan{i:03d}") for i in range(101)]}
        self.assertTrue(any("at most 100" in p for p in yc.validate(many)))
        self.assertEqual(SCHEMA["properties"]["channels"]["maxItems"], yc.MAX_CHANNELS)

    def test_patterns_match_the_schema(self) -> None:
        channel = SCHEMA["$defs"]["channel"]["properties"]
        self.assertEqual(channel["handle"]["pattern"], yc.HANDLE_RE.pattern)
        self.assertEqual(channel["channel_id"]["pattern"], yc.CHANNEL_ID_RE.pattern)
        self.assertEqual(channel["source"]["enum"], list(yc.SOURCES))


class SeedAndLoadTest(unittest.TestCase):
    def test_seed_from_registry(self) -> None:
        doc = yc.seed_from_registry(REGISTRY, now=NOW)
        self.assertEqual(yc.validate(doc), [])
        on = {e["handle"] for e in doc["channels"] if e["enabled"]}
        off = {e["handle"] for e in doc["channels"] if not e["enabled"]}
        self.assertEqual(on, {"@intheworldofai", "@aiexplained-official", "@TwoMinutePapers"})
        self.assertEqual(off, {"@YannicKilcher", "@DwarkeshPatel"})
        world = next(e for e in doc["channels"] if e["handle"] == "@intheworldofai")
        self.assertEqual(world["channel_id"], "UC2WmuBuFq6gL08QYG-JjXKw")
        self.assertTrue(all(e["source"] == "default" for e in doc["channels"]))

    def test_first_load_seeds_the_file_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data" / "briefing" / "youtube-channels.json"
            doc, warnings = yc.load_channels(path, REGISTRY, now=NOW)
            self.assertTrue(path.is_file())
            self.assertIn("youtube_channels_seeded_from_registry", warnings)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), doc)
            self.assertNotIn(b"\r\n", path.read_bytes())
            self.assertEqual([p.name for p in path.parent.iterdir()], [path.name], "no temp file left behind")

    def test_after_seeding_the_file_is_the_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "youtube-channels.json"
            doc, _ = yc.load_channels(path, REGISTRY, now=NOW)
            doc["channels"] = [e for e in doc["channels"] if e["handle"] != "@TwoMinutePapers"]
            yc.write_atomic(path, doc)
            again, warnings = yc.load_channels(path, REGISTRY, now=NOW)
            self.assertEqual(warnings, [])
            self.assertNotIn("@TwoMinutePapers", {e["handle"] for e in again["channels"]})
            self.assertNotIn("@TwoMinutePapers", yc.enabled_targets(again))

    def test_malformed_file_falls_back_and_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "youtube-channels.json"
            for broken in ("{not json", json.dumps({"schema": 2, "channels": []}),
                           json.dumps({"schema": 1, "channels": [_entry(handle="bad")]})):
                with self.subTest(broken[:20]):
                    path.write_text(broken, encoding="utf-8")
                    doc, warnings = yc.load_channels(path, REGISTRY, now=NOW)
                    self.assertTrue(any(w.startswith("youtube_channels_file_invalid") for w in warnings))
                    self.assertIn("@intheworldofai", {e["handle"] for e in doc["channels"]})
                    self.assertEqual(path.read_text(encoding="utf-8"), broken, "the user's file was rewritten")

    def test_read_channels_never_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "youtube-channels.json"
            doc, _ = yc.read_channels(path, REGISTRY)
            self.assertFalse(path.exists())
            self.assertTrue(yc.enabled_targets(doc))

    def test_enabled_targets_prefer_the_cached_id(self) -> None:
        targets = yc.enabled_targets(FIXTURE)
        self.assertEqual(targets, ["UC2WmuBuFq6gL08QYG-JjXKw", "@aiexplained-official", "UCAbCdEfGhIjKlMnOpQrStUv"])

    def test_write_atomic_refuses_an_invalid_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "youtube-channels.json"
            with self.assertRaises(ValueError):
                yc.write_atomic(path, {"schema": 1, "channels": [_entry(), _entry()]})
            self.assertFalse(path.exists())


class ResolvedIdWriteBackTest(unittest.TestCase):
    def test_resolved_id_is_cached_for_its_handle_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "youtube-channels.json"
            yc.write_atomic(path, copy.deepcopy(FIXTURE))
            cid = "UC" + "Z" * 22
            self.assertTrue(yc.record_resolved(path, "@AIEXPLAINED-official", cid))
            doc = json.loads(path.read_text(encoding="utf-8"))
            entry = next(e for e in doc["channels"] if e["handle"] == "@aiexplained-official")
            self.assertEqual(entry["channel_id"], cid)
            self.assertFalse(yc.record_resolved(path, "@aiexplained-official", cid), "second write is a no-op")
            self.assertFalse(yc.record_resolved(path, "@YannicKilcher", cid), "an id already used is refused")
            self.assertFalse(yc.record_resolved(path, "@nobody_here", "UC" + "Y" * 22))

    def test_write_back_keeps_edits_made_meanwhile_and_skips_bad_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "youtube-channels.json"
            doc = copy.deepcopy(FIXTURE)
            yc.write_atomic(path, doc)
            doc["channels"][2]["enabled"] = True  # Luis switched Yannic on mid-run
            yc.write_atomic(path, doc)
            self.assertTrue(yc.record_resolved(path, "@aiexplained-official", "UC" + "Q" * 22))
            after = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(after["channels"][2]["enabled"])
            self.assertFalse(yc.record_resolved(None, "@aiexplained-official", "UC" + "Q" * 22))
            self.assertFalse(yc.record_resolved(path, "@aiexplained-official", "not-an-id"))
            path.write_text("{broken", encoding="utf-8")
            self.assertFalse(yc.record_resolved(path, "@aiexplained-official", "UC" + "R" * 22))
            self.assertEqual(path.read_text(encoding="utf-8"), "{broken")


if __name__ == "__main__":
    unittest.main()
