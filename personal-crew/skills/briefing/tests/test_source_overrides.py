"""Luis's source switches and added sources (R13 F addendum).

The contract ``<app>/data/briefing/source-overrides.json`` is shared with the
dashboard panel, which validates against ``references/source-overrides.schema.json``
and ``tests/fixtures/source-overrides.json``, the same files these tests use.

No network: fetchers are stubs and every file goes to a temp dir.
"""

from __future__ import annotations

import asyncio
import copy
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

import yaml

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from app_paths import use_agent_core  # noqa: E402

try:
    use_agent_core()
except RuntimeError as exc:  # the live run needs the app's lib/
    raise unittest.SkipTest(str(exc))

from engine.brief import source_health  # noqa: E402
from engine.brief import source_overrides as so  # noqa: E402
from engine.brief.fetchers import collectors  # noqa: E402
from engine.brief.fetchers.base import FetchedItem  # noqa: E402
from engine.brief.leads import is_lead  # noqa: E402

REGISTRY_PATH = SKILL / "config" / "source-registry.yaml"
INTERESTS_PATH = SKILL / "config" / "interests.yaml"
REGISTRY = yaml.safe_load(REGISTRY_PATH.read_text(encoding="utf-8"))
INTERESTS = yaml.safe_load(INTERESTS_PATH.read_text(encoding="utf-8"))
SCHEMA = json.loads((SKILL / "references" / "source-overrides.schema.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((SKILL / "tests" / "fixtures" / "source-overrides.json").read_text(encoding="utf-8"))
HAVE_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None
STAMP = "2026-10-02T00:40:00+02:00"


def _entry(n: int = 1, **over) -> dict:
    entry = {"id": f"luis-test-{n:03d}", "name": f"Test {n}", "category": "tech", "kind": "rss",
             "url": f"https://example{n}.org/feed.xml", "enabled": True, "added_at": STAMP}
    entry.update(over)
    return entry


def _doc(toggles: dict | None = None, added: list | None = None) -> dict:
    return {"schema": 1, "toggles": toggles or {}, "added": added or []}


def _merge(doc: dict | None, raw: dict | None = None):
    return so.apply_overrides(INTERESTS if raw is None else raw, REGISTRY, doc)


def _rss_urls(raw: dict) -> list[str]:
    return [f["url"] for f in raw["feeds"]["rss"]]


def _url(sid: str) -> str:
    return next(s["url"] for s in REGISTRY["sources"] if s["id"] == sid)


# ------------------------------------------------------------------ the contract
class ContractTest(unittest.TestCase):
    def test_fixture_is_valid_for_the_python_validator(self) -> None:
        self.assertEqual(so.validate(FIXTURE, REGISTRY), [])

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_fixture_is_valid_for_the_json_schema(self) -> None:
        import jsonschema

        jsonschema.validate(FIXTURE, SCHEMA)

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_both_refuse_the_same_malformed_entries(self) -> None:
        import jsonschema

        bad = {
            "http url": _entry(url="http://example1.org/feed.xml"),
            "id without the luis- prefix": _entry(id="test-feed"),
            "id too short": _entry(id="luis-ab"),
            "id with capitals": _entry(id="luis-Feed"),
            "unknown kind": _entry(kind="page"),
            "youtube category": _entry(category="youtube"),
            "unknown category": _entry(category="gossip"),
            "unknown key": _entry(extra=1),
            "enabled not boolean": _entry(enabled="yes"),
            "empty name": _entry(name=""),
            "missing url": {k: v for k, v in _entry().items() if k != "url"},
        }
        for label, entry in bad.items():
            with self.subTest(label):
                self.assertIsNotNone(so.entry_problem(entry, set(REGISTRY["categories"])))
                with self.assertRaises(jsonschema.ValidationError):
                    jsonschema.validate(_doc(added=[entry]), SCHEMA)
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(_doc(toggles={"bbc-world": "off"}), SCHEMA)
        self.assertTrue(so.validate(_doc(toggles={"bbc-world": "off"}), REGISTRY))

    def test_schema_matches_the_code_and_the_registry(self) -> None:
        added = SCHEMA["$defs"]["added"]["properties"]
        self.assertEqual(set(added["category"]["enum"]), set(REGISTRY["categories"]) - {"youtube"})
        self.assertEqual(added["id"]["pattern"], so.ADDED_ID_RE.pattern)
        self.assertEqual(tuple(added["kind"]["enum"]), so.KINDS)
        self.assertEqual(added["name"]["maxLength"], so.NAME_MAX)
        self.assertEqual(SCHEMA["properties"]["added"]["maxItems"], so.MAX_ADDED)
        self.assertEqual(SCHEMA["properties"]["toggles"]["propertyNames"]["pattern"], so.TOGGLE_ID_RE.pattern)
        self.assertEqual(SCHEMA["x-unique-fields"], ["id", "url"])
        self.assertEqual(set(so.ITEM_CATEGORY), set(REGISTRY["categories"]) - {"youtube"})

    def test_registry_ids_are_toggleable_and_never_use_the_luis_prefix(self) -> None:
        for source in REGISTRY["sources"]:
            with self.subTest(source["id"]):
                self.assertRegex(source["id"], so.TOGGLE_ID_RE)
                self.assertFalse(source["id"].startswith("luis-"), "luis- ids belong to the user's file")


# ------------------------------------------------------------------ reading the file
class LoadTest(unittest.TestCase):
    def test_no_path_means_registry_defaults_without_a_warning(self) -> None:
        self.assertEqual(so.load(None), (None, []))
        raw, registry, warnings = _merge(None)
        self.assertEqual((raw, registry, warnings), (INTERESTS, REGISTRY, []))

    def test_missing_file_means_registry_defaults_plus_a_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source-overrides.json"
            self.assertEqual(so.load(path), (None, ["source_overrides_missing:using_registry_defaults"]))
            self.assertFalse(path.exists(), "the brief never creates the user's file")

    def test_malformed_files_fall_back_and_are_left_alone(self) -> None:
        broken = {
            "not json": b"{not json",
            "not utf-8": b"\xff\xfe{}",
            "a list": b"[]",
            "schema 2": json.dumps({"schema": 2, "toggles": {}, "added": []}).encode(),
            "schema true": json.dumps({"schema": True, "toggles": {}, "added": []}).encode(),
            "toggles a list": json.dumps({"schema": 1, "toggles": [], "added": []}).encode(),
            "added an object": json.dumps({"schema": 1, "toggles": {}, "added": {}}).encode(),
            "missing added": json.dumps({"schema": 1, "toggles": {}}).encode(),
            "unknown key": json.dumps({"schema": 1, "toggles": {}, "added": [], "x": 1}).encode(),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source-overrides.json"
            for label, body in broken.items():
                with self.subTest(label):
                    path.write_bytes(body)
                    doc, warnings = so.load(path)
                    self.assertIsNone(doc)
                    self.assertEqual(len(warnings), 1)
                    self.assertTrue(warnings[0].startswith("source_overrides_invalid:"), warnings)
                    self.assertTrue(warnings[0].endswith(":using_registry_defaults"))
                    self.assertEqual(path.read_bytes(), body, "the user's file is never rewritten")

    def test_a_live_run_with_a_broken_file_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "source-overrides.json"
            bad.write_text("{oops", encoding="utf-8")
            out, _calls = _live_run(Path(tmp), bad)
        self.assertIn("source_overrides_invalid:JSONDecodeError:using_registry_defaults", out.warnings)


# ------------------------------------------------------------------ toggles
class TogglesTest(unittest.TestCase):
    def test_off_removes_the_feed_and_the_inputs_stay_untouched(self) -> None:
        before = copy.deepcopy(INTERESTS), copy.deepcopy(REGISTRY)
        raw, _reg, warnings = _merge(_doc({"bbc-world": False}))
        self.assertNotIn(_url("bbc-world"), _rss_urls(raw))
        self.assertIn(_url("bbc-world"), _rss_urls(INTERESTS))
        self.assertEqual((INTERESTS, REGISTRY), before)
        self.assertEqual(warnings, [])

    def test_on_adds_a_candidate_feed(self) -> None:
        raw, _reg, _w = _merge(_doc({"deepmind-blog": True}))
        feed = next(f for f in raw["feeds"]["rss"] if f["url"] == _url("deepmind-blog"))
        self.assertEqual(feed["category"], "ai")

    def test_unknown_ids_and_non_booleans_are_ignored_with_a_warning(self) -> None:
        raw, _reg, warnings = _merge(_doc({"no-such-source": True, "luis-mine": False, "bbc-world": "off"}))
        self.assertIn("source_override_unknown_id:no-such-source", warnings)
        self.assertIn("source_override_unknown_id:luis-mine", warnings, "added sources switch with their own enabled")
        self.assertIn("source_override_not_boolean:bbc-world", warnings)
        self.assertEqual(raw, INTERESTS)

    def test_an_unavailable_source_cannot_be_turned_on(self) -> None:
        raw, reg, warnings = _merge(_doc({"deepseek-news": True}))
        self.assertEqual(warnings, ["source_override_refused:deepseek-news:unavailable"])
        self.assertEqual((raw, reg), (INTERESTS, REGISTRY))
        self.assertEqual(_merge(_doc({"deepseek-news": False}))[2], [], "off on an unavailable source is a no-op")

    def test_youtube_ids_are_ignored_because_channels_have_their_own_file(self) -> None:
        raw, _reg, warnings = _merge(_doc({"yt-yannic-kilcher": True, "yt-ai-explained": False}))
        self.assertEqual(sorted(warnings), ["source_override_ignored:yt-ai-explained:youtube_uses_channel_file",
                                            "source_override_ignored:yt-yannic-kilcher:youtube_uses_channel_file"])
        self.assertEqual(raw["feeds"]["youtube"], INTERESTS["feeds"]["youtube"])

    def test_a_manual_source_has_no_fetcher(self) -> None:
        self.assertEqual(_merge(_doc({"openreview": True}))[2], ["source_override_not_fetchable:openreview:manual"])

    def test_blocks_repos_and_subreddits_switch(self) -> None:
        raw, _reg, warnings = _merge(_doc({"hackernews": False, "arxiv": False, "github-trending": False,
                                           "hf-models": False, "gh-ray": False, "reddit-machinelearning": False}))
        feeds = raw["feeds"]
        self.assertEqual([feeds[b]["enabled"] for b in ("hackernews", "arxiv", "github_trending", "huggingface")],
                         [False] * 4)
        self.assertNotIn("ray-project/ray", feeds["github_releases"]["repos"])
        self.assertIn("vllm-project/vllm", feeds["github_releases"]["repos"])
        self.assertEqual(feeds["reddit"]["subreddits"], ["LocalLLaMA"])
        self.assertEqual(warnings, [])

    def test_turning_one_repo_on_in_a_disabled_block_warns_instead_of_enabling_the_rest(self) -> None:
        raw = {"feeds": {"github_releases": {"enabled": False, "repos": ["a/b"]}}}
        merged, _reg, warnings = _merge(_doc({"gh-vllm": True}), raw)
        self.assertFalse(merged["feeds"]["github_releases"]["enabled"])
        self.assertEqual(warnings, ["source_override_block_off:gh-vllm:feeds.github_releases"])

    def test_a_collector_toggle_changes_only_the_merged_registry(self) -> None:
        disk = REGISTRY_PATH.read_bytes()
        _raw, reg, warnings = _merge(_doc({"anthropic-news": True}))
        self.assertEqual(warnings, [])
        self.assertEqual([s["id"] for s in collectors.enabled_collector_sources(reg)], ["anthropic-news"])
        self.assertEqual(collectors.enabled_collector_sources(REGISTRY), [])
        self.assertEqual(REGISTRY_PATH.read_bytes(), disk)
        # still not fetched: its shape was never captured live (runbook R13-F.4)
        from engine.brief import live

        out = live.LiveBriefInputs()
        with mock.patch.object(collectors, "fetch_live", side_effect=AssertionError("network")):
            asyncio.run(live._collect_registry_sources(reg, out))
        self.assertEqual(out.warnings, ["collector_without_live_fixture:anthropic-news:not_fetched"])


# ------------------------------------------------------------------ added sources
class AddedTest(unittest.TestCase):
    def test_the_fixture_merges_every_kind(self) -> None:
        raw, reg, warnings = _merge(FIXTURE)
        self.assertEqual(warnings, [])
        added_rss = {f["id"]: f for f in raw["feeds"]["rss"] if f.get("id")}
        self.assertEqual(set(added_rss), {"luis-example-feed", "luis-example-atom"}, "disabled entries are not read")
        self.assertEqual(added_rss["luis-example-feed"]["category"], "engineering")
        self.assertEqual(added_rss["luis-example-atom"]["category"], "ai")
        self.assertIn("example-org/example-repo", raw["feeds"]["github_releases"]["repos"])
        web = next(s for s in reg["sources"] if s["id"] == "luis-example-news")
        self.assertEqual((web["collector"], web["status"], web["user_added"]), ("lab_news", "enabled", True))
        self.assertRegex("/news/a-new-model", web["link_pattern"])
        self.assertNotRegex("/about", web["link_pattern"])
        self.assertNotRegex("/news", web["link_pattern"])
        self.assertIn("luis-example-news", [s["id"] for s in collectors.enabled_collector_sources(reg)])

    def test_only_public_https_urls(self) -> None:
        cases = {
            "http://example.org/feed": "not_https",
            "ftp://example.org/feed": "not_https",
            "https://localhost/feed": "private_host",
            "https://printer.local/feed": "private_host",
            "https://wiki.corp.internal/feed": "private_host",
            "https://127.0.0.1/feed": "private_address",
            "https://10.0.0.5/feed": "private_address",
            "https://192.168.1.1/feed": "private_address",
            "https://user:pw@example.org/feed": "credentials_in_url",
            "https://intranet/feed": "no_public_host",
            "https://www.youtube.com/@someone": "youtube_uses_channel_file",
            "": "url_missing_or_too_long",
        }
        for url, reason in cases.items():
            with self.subTest(url):
                self.assertEqual(so.url_problem(url), reason)
        self.assertIsNone(so.url_problem("https://example.org/feed.xml"))
        _raw, _reg, warnings = _merge(_doc(added=[_entry(url="http://example1.org/feed.xml")]))
        self.assertEqual(warnings, ["source_added_ignored:luis-test-001:not_https"])

    def test_the_id_rule(self) -> None:
        _raw, _reg, warnings = _merge(_doc(added=[_entry(id="feed-1"), _entry(2, id="luis-x"), {"name": "no id"}]))
        self.assertEqual(warnings, ["source_added_ignored:feed-1:bad_id", "source_added_ignored:luis-x:bad_id",
                                    "source_added_ignored:added[2]:missing_id_category_kind_url_enabled_added_at"])

    def test_at_most_200(self) -> None:
        many = [_entry(n) for n in range(1, so.MAX_ADDED + 6)]
        raw, _reg, warnings = _merge(_doc(added=many))
        self.assertEqual(len([f for f in raw["feeds"]["rss"] if f.get("id")]), so.MAX_ADDED)
        self.assertEqual(warnings, [f"source_added_over_limit:5_ignored:max_{so.MAX_ADDED}"])
        self.assertTrue(so.validate(_doc(added=many), REGISTRY), "the panel may not write 205")

    def test_no_duplicate_of_a_registry_or_an_added_url(self) -> None:
        ars = _url("ars-technica").replace("https://", "https://www.") + "/"
        added = [
            _entry(1, url=ars),                                           # registry feed, other spelling
            _entry(2, kind="github_releases", category="github_releases",
                   url="https://github.com/vllm-project/vllm"),            # registry repo, as a page
            _entry(3, url="https://example3.org/feed.xml"),
            _entry(4, url="https://EXAMPLE3.org/feed.xml/"),              # same as entry 3
            _entry(3, url="https://example5.org/feed.xml"),               # same id as entry 3
        ]
        raw, _reg, warnings = _merge(_doc(added=added))
        self.assertEqual(warnings, ["source_added_ignored:luis-test-001:duplicate_of:ars-technica",
                                    "source_added_ignored:luis-test-002:duplicate_of:gh-vllm",
                                    "source_added_ignored:luis-test-004:duplicate_of:luis-test-003",
                                    "source_added_ignored:luis-test-003:duplicate_id"])
        self.assertEqual([f["id"] for f in raw["feeds"]["rss"] if f.get("id")], ["luis-test-003"],
                         "a bad entry never drops the rest")

    def test_a_disabled_entry_still_holds_its_url(self) -> None:
        added = [_entry(1, enabled=False), _entry(2, url="https://example1.org/feed.xml")]
        self.assertEqual(_merge(_doc(added=added))[2], ["source_added_ignored:luis-test-002:duplicate_of:luis-test-001"])

    def test_github_releases_rules(self) -> None:
        added = [_entry(1, kind="github_releases", category="github_releases", url="https://github.com/only-owner"),
                 _entry(2, kind="github_releases", category="tech", url="https://github.com/a-org/a-repo")]
        self.assertEqual(_merge(_doc(added=added))[2],
                         ["source_added_ignored:luis-test-001:not_a_github_repo_url",
                          "source_added_ignored:luis-test-002:github_releases_needs_its_category"])

    def test_community_sources_are_leads(self) -> None:
        raw, _reg, _w = _merge(_doc(added=[_entry(category="community")]))
        feed = next(f for f in raw["feeds"]["rss"] if f.get("id"))
        self.assertIs(feed["lead"], True)
        item = FetchedItem(source_type="rss", source_ref="https://example1.org/p/1", title="A forum thread",
                           text="t", links=[], raw={})
        so.tag_feed_items([item], feed)
        self.assertTrue(is_lead(item))
        self.assertEqual(item.raw["registry_id"], "luis-test-001")


# ------------------------------------------------------------------ the live run: same fetchers, same health rule
def _live_run(root: Path, overrides: Path | None, *, fail: tuple[str, ...] = ()):
    from engine.brief import live

    cfg = root / "config"
    cfg.mkdir(exist_ok=True)
    (cfg / "interests.yaml").write_text(json.dumps({"feeds": {
        "rss": [], "hackernews": {"enabled": False}, "arxiv": {"enabled": False},
        "github_trending": {"enabled": False}, "github_releases": {"enabled": True, "repos": []}}}), encoding="utf-8")
    (cfg / "source-registry.yaml").write_bytes(REGISTRY_PATH.read_bytes())
    calls: dict[str, list] = {"rss": [], "releases": [], "collector": []}

    async def fake_rss(url, label="rss", max_items=30, category=None, user_agent=None):
        calls["rss"].append(url)
        if url in fail:
            raise RuntimeError("down")
        return [FetchedItem(source_type="rss", source_ref=url + "/p/1", title=f"{label} item", text="t",
                            links=[], raw={"category": category})]

    async def fake_releases(repos, max_items_per_repo=3):
        calls["releases"].append(list(repos))
        return [], []

    async def fake_collector(source, client):
        calls["collector"].append(source["id"])
        return collectors._tag([FetchedItem(source_type="web", source_ref=source["url"] + "/a-post",
                                            title="A post", text="A post", links=[], raw={"category": "ai"})], source)

    async def no_weather(*_a, **_k):
        raise OSError("offline")

    settings = mock.Mock(default_lat=41.39, default_lon=2.17, tz="Europe/Madrid")
    with mock.patch.object(live, "fetch_rss_live", fake_rss), \
            mock.patch.object(live, "fetch_github_releases_live", fake_releases), \
            mock.patch.object(collectors, "fetch_live", fake_collector), \
            mock.patch.object(live, "fetch_weather_live", no_weather):
        out = asyncio.run(live.collect_live_brief_inputs(
            settings=settings, interests_path=cfg / "interests.yaml", source_overrides_path=overrides))
    return out, calls


class SameFetchersAndHealthTest(unittest.TestCase):
    def test_added_sources_go_through_the_same_fetchers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source-overrides.json"
            path.write_text(json.dumps(FIXTURE), encoding="utf-8")
            out, calls = _live_run(Path(tmp), path, fail=("https://example.com/atom.xml",))
        self.assertEqual(sorted(calls["rss"]), sorted(["https://example.org/feed.xml", "https://example.com/atom.xml",
                                                       _url("deepmind-blog")]))
        self.assertEqual(calls["releases"], [["example-org/example-repo"]])
        self.assertEqual(calls["collector"], ["luis-example-news"], "a web source Luis added needs no capture")
        outcomes = out.source_outcomes
        self.assertEqual(outcomes["rss:luis-example-feed"], "ok")
        self.assertEqual(outcomes["rss:luis-example-atom"], "error:RuntimeError")
        self.assertEqual(outcomes["github_releases:example-org/example-repo"], "ok")
        self.assertEqual(outcomes["collector:luis-example-news"], "ok")
        web = next(i for i in out.items if i.source_ref == "https://example.net/news/a-post")
        self.assertEqual((web.raw["registry_id"], web.raw["user_added"], web.raw["category"]),
                         ("luis-example-news", True, "ai"))
        feed_item = next(i for i in out.items if i.source_ref == "https://example.org/feed.xml/p/1")
        self.assertEqual((feed_item.raw["registry_id"], feed_item.raw["lead"]), ("luis-example-feed", False))

    def test_three_failed_runs_flag_an_added_source_and_a_switched_off_one_is_not_counted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            health = Path(tmp) / "source-health.json"
            for _ in range(2):
                self.assertEqual(source_health.update_health(health, {"rss:luis-example-atom": "error:RuntimeError",
                                                                      "rss:BBC World · Geopolitics": "error:X"}), [])
            # BBC is switched off now: not attempted, so not counted as a third failure
            warnings = source_health.update_health(health, {"rss:luis-example-atom": "error:RuntimeError"})
        self.assertEqual(warnings, ["source_unavailable:rss:luis-example-atom:3_runs_failed"])


# ------------------------------------------------------------------ registry drift, Discover and the panel path
class DriftAndDiscoverTest(unittest.TestCase):
    def test_merging_never_writes_the_config_files(self) -> None:
        def digest() -> str:
            return hashlib.sha256(REGISTRY_PATH.read_bytes() + INTERESTS_PATH.read_bytes()).hexdigest()

        before = digest()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source-overrides.json"
            path.write_text(json.dumps(FIXTURE), encoding="utf-8")
            raw, _reg, _w = so.effective_config(INTERESTS_PATH, REGISTRY_PATH, path)
        self.assertIn("https://example.org/feed.xml", _rss_urls(raw))
        self.assertEqual(digest(), before, "the drift test only ever sees config/, never a user source")

    def test_discover_add_still_needs_luis_yes(self) -> None:
        import discover_sources as ds

        with tempfile.TemporaryDirectory() as tmp:
            registry = Path(tmp) / "source-registry.yaml"
            registry.write_bytes(REGISTRY_PATH.read_bytes())
            found = Path(tmp) / "found.json"
            found.write_text(json.dumps([{"name": "Example", "url": "https://example.org/feed.xml"}]), encoding="utf-8")
            with redirect_stderr(StringIO()), redirect_stdout(StringIO()):
                code = ds.main(["--registry", str(registry), "add", "--candidates", str(found),
                                "--url", "https://example.org/feed.xml", "--category", "tech"])
            self.assertEqual(code, 1)
            self.assertEqual(registry.read_bytes(), REGISTRY_PATH.read_bytes())

    def test_accepting_a_proposal_on_the_panel_writes_added(self) -> None:
        now = datetime(2026, 10, 2, 0, 40, tzinfo=timezone.utc)
        row = {"name": "Example Feed", "url": "https://example.org/", "feed_url": "https://example.org/feed.xml",
               "fetch": "rss", "score": 8, "propose": True}
        entry, reason = so.entry_from_proposal(row, category="tech", taken=set(), now=now)
        self.assertEqual(reason, "")
        self.assertEqual(entry, {"id": "luis-example-feed", "name": "Example Feed", "category": "tech", "kind": "rss",
                                 "url": "https://example.org/feed.xml", "enabled": True,
                                 "added_at": "2026-10-02T00:40:00+00:00"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data" / "briefing" / "source-overrides.json"
            self.assertEqual(so.add_source(path, entry, REGISTRY), (True, ""))
            written = path.read_bytes()
            self.assertNotIn(b"\r\n", written)
            self.assertEqual(so.validate(json.loads(written), REGISTRY), [])
            again, _ = so.entry_from_proposal(row, category="tech", taken={"luis-example-feed"}, now=now)
            self.assertEqual(again["id"], "luis-example-feed-2")
            self.assertEqual(so.add_source(path, again, REGISTRY), (False, "duplicate_of:luis-example-feed"))
            self.assertEqual(path.read_bytes(), written)
            path.write_text("{broken", encoding="utf-8")
            ok, why = so.add_source(path, _entry(), REGISTRY)
            self.assertFalse(ok)
            self.assertTrue(why.startswith("source_overrides_invalid:"))
            self.assertEqual(path.read_text(encoding="utf-8"), "{broken", "a malformed user file is never overwritten")

    def test_proposal_kinds(self) -> None:
        def kind(**row):
            entry, reason = so.entry_from_proposal({"name": "Some Source", **row}, category="github_releases"
                                                   if "github.com" in row.get("url", "") else "tech", taken=set())
            return (entry["kind"], entry["url"]) if entry else reason

        self.assertEqual(kind(url="https://example.org/feed", fetch="atom"), ("atom", "https://example.org/feed"))
        self.assertEqual(kind(url="https://github.com/a-org/a-repo", fetch="atom"),
                         ("github_releases", "https://github.com/a-org/a-repo"))
        self.assertEqual(kind(url="https://example.org/blog", fetch="page"), ("web", "https://example.org/blog"))
        self.assertEqual(kind(url="https://example.org/api/v1", fetch="api"), "no_fetcher_for:api")
        self.assertEqual(kind(url="https://example.org/x", fetch="ego-browser"), "no_fetcher_for:ego-browser")
        self.assertEqual(kind(url="https://www.youtube.com/@x", fetch="atom"), "youtube_uses_channel_file")


class PanelViewTest(unittest.TestCase):
    def test_describe_sources_says_what_can_be_switched(self) -> None:
        doc = copy.deepcopy(FIXTURE)
        doc["toggles"]["anthropic-news"] = True
        rows = {r["id"]: r for r in so.describe_sources(REGISTRY, doc)}
        self.assertEqual(len([r for r in rows.values() if r["origin"] == "registry"]), len(REGISTRY["sources"]))
        self.assertFalse(rows["deepseek-news"]["can_toggle"])
        self.assertFalse(rows["yt-ai-explained"]["can_toggle"])
        self.assertFalse(rows["openreview"]["can_toggle"])
        self.assertEqual((rows["bbc-world"]["default"], rows["bbc-world"]["override"], rows["bbc-world"]["on"]),
                         (True, False, False))
        self.assertTrue(rows["deepmind-blog"]["on"])
        self.assertIn("live capture", rows["anthropic-news"]["note"])
        self.assertEqual((rows["luis-example-forum"]["origin"], rows["luis-example-forum"]["on"]), ("luis", False))
        self.assertTrue(rows["luis-example-news"]["on"])


class RendererFallbackTest(unittest.TestCase):
    def test_the_local_panel_fallback_respects_the_switches(self) -> None:
        import render_brief_artifact as renderer

        vilaweb = _url("vilaweb")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source-overrides.json"
            path.write_text(json.dumps(_doc({"vilaweb": False}, [_entry(category="local")])), encoding="utf-8")
            with mock.patch.object(renderer, "SOURCE_OVERRIDES_PATH", path):
                local = dict((url, label) for label, url in renderer._category_feeds()["local"])
        self.assertNotIn(vilaweb, local)
        self.assertIn("https://example1.org/feed.xml", local)


if __name__ == "__main__":
    unittest.main()
