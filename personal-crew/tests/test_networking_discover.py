from __future__ import annotations

import importlib.util
import json
import sys
from types import ModuleType, SimpleNamespace
from unittest import mock
import unittest
from pathlib import Path
from urllib.parse import urlsplit

APP = Path(__file__).resolve().parents[1]
SCRIPT = APP / "skills/personal-crew/scripts/networking_discover.py"
SPEC = importlib.util.spec_from_file_location("networking_discover_fixture", SCRIPT)
DISCOVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DISCOVER)
ENRICH_SPEC = importlib.util.spec_from_file_location("networking_enrich_fixture", APP / "skills/personal-crew/scripts/networking_enrich.py")
ENRICH = importlib.util.module_from_spec(ENRICH_SPEC)
ENRICH_SPEC.loader.exec_module(ENRICH)
SUMMARY_SPEC = importlib.util.spec_from_file_location("networking_summarize_fixture", APP / "skills/personal-crew/scripts/networking_summarize.py")
SUMMARY = importlib.util.module_from_spec(SUMMARY_SPEC)
SUMMARY_SPEC.loader.exec_module(SUMMARY)

ATOM = b'''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
 <entry><id>http://arxiv.org/abs/2611.00001v1</id><title>Local Inference on Apple Silicon</title>
  <summary>We evaluate MLX local inference and model evaluation methods.</summary>
  <author><name>Ada Public</name></author><link rel="alternate" href="http://arxiv.org/abs/2611.00001v1"/></entry>
</feed>'''


class NetworkingDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.config = {"schema_version": 1,
            "focus_terms": ["local inference", "Apple Silicon", "MLX", "agent workflows"],
            "sources": [
                {"provider": "arxiv", "query": "all:MLX", "category": "research_collaborator", "enabled": True},
                {"provider": "github", "query": "agent workflow", "category": "applied_ai_peer", "enabled": True}]}

    def test_public_source_results_are_bounded_grounded_and_deduplicated(self):
        urls, waits = [], []
        profiles = {
            "ada-public": {"login": "ada-public", "type": "User", "name": "Ada Public",
                           "html_url": "https://github.com/ada-public",
                           "bio": "Builds agent evaluation tools.", "company": "Example Lab",
                           "blog": "https://www.linkedin.com/in/ada-public/"},
            "grace": {"login": "grace", "type": "User", "name": "Grace Example",
                      "html_url": "https://github.com/grace", "bio": "Works on vision systems.",
                      "company": "Example Research", "blog": ""},
        }
        github = {"items": [
            {"full_name": "ada-public/agent-eval", "description": "Agent workflows and MLX model evaluation",
             "html_url": "https://github.com/ada-public/agent-eval", "owner": {"login": "ada-public", "name": "Ada Public", "type": "User"}},
            {"full_name": "ml-org/models", "description": "local inference MLX", "html_url": "https://github.com/ml-org/models",
             "owner": {"login": "ml-org", "type": "Organization"}},
            {"full_name": "grace/vision", "description": "Computer vision on Apple Silicon", "html_url": "https://github.com/grace/vision",
             "owner": {"login": "grace", "name": "Grace Example", "type": "User"}},
        ]}
        def fetch(url):
            urls.append(url)
            if url.startswith("https://export.arxiv.org/"):
                return ATOM
            if url.startswith("https://api.github.com/search/repositories?"):
                return json.dumps(github).encode()
            if url.startswith("https://api.github.com/users/"):
                login = url.rsplit("/", 1)[-1]
                return json.dumps(profiles[login]).encode()
            raise AssertionError(f"unexpected source request: {url}")
        result = DISCOVER.collect(self.config, fetcher=fetch, sleeper=waits.append)
        self.assertLessEqual(len(result["candidates"]), 6)
        source_keys = {(c["name"].casefold(), c["source_url"].casefold()) for c in result["candidates"]}
        self.assertEqual(len(source_keys), len(result["candidates"]))
        ada_cards = [c for c in result["candidates"] if c["name"] == "Ada Public"]
        self.assertEqual(len(ada_cards), 2)  # Same display name, separate source evidence.
        self.assertEqual(len({c["source_url"] for c in ada_cards}), 2)
        github_ada = next(c for c in ada_cards if "github.com/ada-public/agent-eval" in c["source_url"])
        self.assertEqual(github_ada["public_identity_url"], "https://github.com/ada-public")
        self.assertEqual(github_ada["profile_url"], "https://www.linkedin.com/in/ada-public")
        self.assertIn("Builds agent evaluation tools", github_ada["mini_bio"])
        self.assertIn("Example Lab", github_ada["mini_bio"])
        self.assertEqual([c["name"] for c in result["candidates"]].count("Grace Example"), 1)
        self.assertEqual(len(waits), 0)
        self.assertTrue(all(urlsplit(url).scheme == "https" for url in urls))
        self.assertTrue(all("linkedin" not in urlsplit(url).hostname for url in urls))
        for candidate in result["candidates"]:
            self.assertTrue(candidate["source_url"].startswith("https://"))
            self.assertTrue(candidate["fit"].startswith("Matched "))
            self.assertIn("source_url", candidate)

    def test_known_identity_is_excluded_before_the_shortlist_limit(self):
        config = {**self.config, "sources": [self.config["sources"][0]]}
        cards = [
            {"name": "Known", "category": "research_collaborator", "source_url": "https://arxiv.org/abs/2611.00001v1"},
            {"name": "New", "category": "research_collaborator", "source_url": "https://arxiv.org/abs/2611.00002v1"},
        ]
        with mock.patch.object(DISCOVER, "_arxiv_with_fetch", return_value=cards):
            result = DISCOVER.collect(config, limit=1, fetcher=lambda _url: b'',
                                      exclude_candidate=lambda row: row["name"] == "Known")
        self.assertEqual([row["name"] for row in result["candidates"]], ["New"])

    def test_partial_github_search_and_failed_profile_are_reported(self):
        config = {**self.config, "sources": [self.config["sources"][1]]}
        repos = {"incomplete_results": True, "items": [
            {"full_name": "good/agent", "description": "MLX agent workflows", "html_url": "https://github.com/good/agent", "owner": {"login": "good", "type": "User"}},
            {"full_name": "bad/agent", "description": "MLX agent workflows", "html_url": "https://github.com/bad/agent", "owner": {"login": "bad", "type": "User"}}]}
        def fetch(url):
            if "/search/" in url:
                return json.dumps(repos).encode()
            if url.endswith("/good"):
                return json.dumps({"login": "good", "type": "User", "name": "Good Person", "html_url": "https://github.com/good"}).encode()
            raise OSError("rate limited")
        result = DISCOVER.collect(config, fetcher=fetch)
        self.assertEqual(len(result["candidates"]), 1)
        self.assertEqual(result["failed_sources"], 1)
        self.assertEqual(result["runs"][0]["status"], "partial")
        self.assertTrue(result["runs"][0]["incomplete_search"])
        self.assertTrue(result["runs"][0]["profile_lookup_failed"])

    def test_profile_budget_is_shared_fairly_and_reported_as_bounded(self):
        from urllib.parse import parse_qs
        config = {**self.config, "sources": [
            {"provider": "github", "query": f"q{i}", "category": "applied_ai_peer", "enabled": True}
            for i in range(3)]}
        lookups = []
        def fetch(url):
            if "/search/" in url:
                query = parse_qs(urlsplit(url).query)["q"][0].split()[0]
                return json.dumps({"items": [{"full_name": f"{query}u{i}/repo", "description": "MLX agent workflows",
                    "html_url": f"https://github.com/{query}u{i}/repo", "owner": {"login": f"{query}u{i}", "type": "User"}}
                    for i in range(5)]}).encode()
            login = url.rsplit("/", 1)[-1]
            lookups.append(login)
            return json.dumps({"login": login, "type": "User", "name": login, "html_url": f"https://github.com/{login}"}).encode()
        result = DISCOVER.collect(config, fetcher=fetch)
        self.assertEqual(len(lookups), 12)
        self.assertEqual([sum(login.startswith(f"q{i}") for login in lookups) for i in range(3)], [4, 4, 4])
        self.assertEqual([run["status"] for run in result["runs"]], ["bounded"] * 3)
        self.assertEqual(result["failed_sources"], 0)
        self.assertTrue(all(run["profile_budget_exhausted"] for run in result["runs"]))

    def test_malformed_github_response_is_a_source_failure(self):
        config = {**self.config, "sources": [self.config["sources"][1]]}
        result = DISCOVER.collect(config, fetcher=lambda _url: b'{}')
        self.assertEqual(result["failed_sources"], 1)
        self.assertEqual(result["runs"][0]["status"], "failed")

    def test_local_enrichment_rejects_whitespace_only_summary(self):
        import tempfile

        categories = ModuleType("laya_categories")
        categories.LABELS = {"research": "research paper"}
        categories.load_local_classifier = lambda _root: object()
        categories.classify_text = lambda _agent, _text: "research paper"
        completed = SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"status": "complete", "model": "fixture-model",
                               "items": [{"summary": " " * 30}]}),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_root, model_root = root / "app", root / "models"
            summary_script = app_root / "skills/personal-crew/scripts/networking_summarize.py"
            launcher = model_root / "scripts/personal_python.sh"
            summary_script.parent.mkdir(parents=True)
            summary_script.write_text("# fixture\n", encoding="utf-8")
            launcher.parent.mkdir(parents=True)
            launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            launcher.chmod(0o755)
            with mock.patch.dict(sys.modules, {"laya_categories": categories}), \
                    mock.patch.object(ENRICH.subprocess, "run", return_value=completed) as run_summary:
                result = ENRICH.enrich([{"title": "Local inference evaluation", "excerpt": "MLX evaluation methods."}],
                                       app_root, model_root)
        # The summary subprocess handles up to six serial calls, each with a
        # 90-second model timeout and one retry. A shorter batch deadline can
        # discard their output while calls remain within their own budgets.
        self.assertGreater(run_summary.call_args.kwargs["timeout"], 6 * 2 * 90)
        self.assertEqual(result["laya_classified"], 1)
        self.assertEqual(result["local_summaries"], 0)
        self.assertEqual(result["items"][0]["summary"], None)
        self.assertEqual(result["status"], "partial")

    def test_laya_and_local_summary_enrichment_are_bounded_and_source_linked(self):
        def fetch(url):
            if url.startswith("https://export.arxiv.org/"):
                return ATOM
            return b'{"items": []}'
        calls = []
        def enrich(items):
            calls.extend(items)
            return {"status": "complete", "laya_classified": 1, "local_summaries": 1,
                    "items": [{"topic": "research paper", "summary": "A public paper evaluates local inference and MLX model methods."}]}
        result = DISCOVER.collect(self.config, fetcher=fetch, sleeper=lambda _: None, enricher=enrich)
        candidate = result["candidates"][0]
        self.assertEqual(candidate["topic"], "research paper")
        self.assertTrue(candidate["mini_bio"].startswith("Public arXiv author. Paper:"))
        self.assertEqual(candidate["local_summary_draft"], "A public paper evaluates local inference and MLX model methods.")
        self.assertIn("local draft (local model)", candidate["source_note"])
        self.assertNotIn("_source_excerpt", candidate)
        self.assertEqual(calls[0]["name"], "Ada Public")
        self.assertEqual(calls[0]["source_kind"], "paper")
        self.assertTrue(candidate["starter"].startswith("I found your paper"))
        self.assertNotIn("_source_kind", candidate)
        self.assertEqual(result["enrichment"]["status"], "complete")

    def test_source_bio_and_local_draft_remain_separate_after_import(self):
        import tempfile
        from backend.radar import Radar
        def fetch(url):
            return ATOM if url.startswith("https://export.arxiv.org/") else b'{"items": []}'
        def enrich(items):
            return {"items": [{"topic": "research paper", "summary": "A model generated interpretation needing verification."} for _ in items]}
        result = DISCOVER.collect(self.config, fetcher=fetch, sleeper=lambda _: None, enricher=enrich)
        with tempfile.TemporaryDirectory() as tmp:
            radar = Radar(Path(tmp))
            radar.import_people(result["candidates"])
            row = radar.people()["candidates"][0]
        self.assertIn("Public arXiv author. Paper:", row["mini_bio"])
        self.assertNotIn("model generated interpretation", row["mini_bio"])
        self.assertEqual(row["local_summary_draft"], "A model generated interpretation needing verification.")

    def test_older_model_generated_bios_are_marked_as_drafts(self):
        import tempfile
        from backend.radar import Radar
        row = {"name": "Example Researcher", "category": "research_collaborator",
               "mini_bio": "Local summary of public source metadata for an author: an older draft.",
               "fit": "Matches a stated research goal.", "starter": "Ask about the paper.",
               "source_url": "https://arxiv.org/abs/2611.00001",
               "source_note": "arXiv public API · local summary (model); verify at source"}
        with tempfile.TemporaryDirectory() as tmp:
            radar = Radar(Path(tmp))
            radar.import_people([row])
            self.assertTrue(radar.people()["candidates"][0]["bio_is_legacy_draft"])

    def test_local_model_endpoint_must_be_loopback(self):
        for url in ("http://127.0.0.1:1234/v1", "http://[::1]:8000/v1", "http://localhost:1234/v1"):
            self.assertTrue(ENRICH._local_endpoint(url), url)
        for url in ("https://example.org/v1", "http://192.168.1.4:1234/v1", "http://localhost.evil/v1",
                    "http://user:secret@127.0.0.1/v1", "file:///tmp/model"):
            self.assertFalse(ENRICH._local_endpoint(url), url)

    def test_unconfigured_summary_selects_only_the_loopback_occamy_default(self):
        from types import SimpleNamespace
        settings = SimpleNamespace(orch_base_url="http://127.0.0.1:1234/v1", orch_model="")
        url, model = SUMMARY._configure_local_summary(settings, {})
        self.assertEqual(url, "http://127.0.0.1:8199/v1")
        self.assertEqual(model, "occamy-1.0-oq6e-mtp")
        self.assertEqual(settings.orch_model, model)

    def test_summary_preserves_explicit_model_and_rejects_remote_default_override(self):
        from types import SimpleNamespace
        explicit = SimpleNamespace(orch_base_url="http://127.0.0.1:1234/v1", orch_model="existing-model")
        self.assertEqual(SUMMARY._configure_local_summary(explicit, {}),
                         ("http://127.0.0.1:1234/v1", "existing-model"))
        remote = SimpleNamespace(orch_base_url="https://models.example.org/v1", orch_model="")
        self.assertEqual(SUMMARY._configure_local_summary(remote, {}),
                         ("https://models.example.org/v1", ""))

    def test_summary_rejects_non_loopback_override(self):
        from types import SimpleNamespace
        settings = SimpleNamespace(orch_base_url="http://127.0.0.1:1234/v1", orch_model="")
        url, model = SUMMARY._configure_local_summary(settings, {
            "PERSONAL_CREW_LOCAL_SUMMARY_URL": "https://models.example.org/v1",
            "PERSONAL_CREW_LOCAL_SUMMARY_MODEL": "remote-model",
        })
        self.assertEqual((url, model), ("http://127.0.0.1:1234/v1", ""))

    def test_page_summary_uses_proxy_free_loopback_client_and_returns_only_summary(self):
        settings = SimpleNamespace(orch_base_url="http://127.0.0.1:8199/v1",
                                   orch_model=SUMMARY.DEFAULT_LOCAL_SUMMARY_MODEL, model_api_key="local-key")
        calls = []
        client_options = []
        class Response:
            status_code = 200
            def __init__(self, body): self._body = body
            def json(self): return self._body
        class Client:
            def __init__(self, **kwargs):
                client_options.append(kwargs)
            def __enter__(self): return self
            def __exit__(self, *_args): pass
            def get(self, url):
                calls.append(("get", url))
                return Response({"data": [{"id": settings.orch_model}]})
            def post(self, url, *, json):
                calls.append(("post", url, json))
                return Response({"choices": [{"finish_reason": "stop", "message": {"content":
                    "The page describes a research project and its main result."}}]})

        core_pkg, core_config = ModuleType("core"), ModuleType("core.config")
        core_pkg.__path__ = []
        core_config.get_settings = lambda: settings
        engine_pkg, brief_pkg, curate = ModuleType("engine"), ModuleType("engine.brief"), ModuleType("engine.brief.curate")
        engine_pkg.__path__ = []
        brief_pkg.__path__ = []
        curate._pick_model = lambda configured, offered: configured if configured in offered else None
        curate._strip_thinking = lambda value: value
        httpx = ModuleType("httpx")
        httpx.Client = Client
        modules = {"core": core_pkg, "core.config": core_config, "engine": engine_pkg,
                   "engine.brief": brief_pkg, "engine.brief.curate": curate, "httpx": httpx}
        with mock.patch.dict(sys.modules, modules):
            result = SUMMARY.summarize_page("Summarize the public research page", "Research",
                "UNIQUE_RAW_PAGE_SENTINEL: a research project tests two models.", APP, APP)
        self.assertEqual(result, "The page describes a research project and its main result.")
        self.assertNotIn("UNIQUE_RAW_PAGE_SENTINEL", result)
        self.assertEqual(client_options[0]["trust_env"], False)
        self.assertEqual(calls[0][:2], ("get", "http://127.0.0.1:8199/v1/models"))
        self.assertEqual(calls[1][0:2], ("post", "http://127.0.0.1:8199/v1/chat/completions"))
        self.assertIn("UNIQUE_RAW_PAGE_SENTINEL", calls[1][2]["messages"][1]["content"])
        self.assertEqual(calls[1][2]["max_tokens"], 4096)
        self.assertNotIn("thinking_budget", calls[1][2])
        self.assertNotIn("chat_template_kwargs", calls[1][2])
        with mock.patch.dict(sys.modules, modules):
            SUMMARY.summarize_page("Extract source sentences", "Research", "Public text", APP, APP,
                                   bound_occamy_reasoning=True)
            bounded = calls[-1][2]
            self.assertEqual(bounded["thinking_budget"], 512)
            self.assertEqual(bounded["chat_template_kwargs"], {"enable_thinking": False})
            settings.orch_model = "another-local-model"
            SUMMARY.summarize_page("Extract source sentences", "Research", "Public text", APP, APP,
                                   bound_occamy_reasoning=True)
            self.assertNotIn("thinking_budget", calls[-1][2])
            self.assertNotIn("chat_template_kwargs", calls[-1][2])

        def incomplete(self, url, *, json):
            return Response({"choices": [{"finish_reason": "length", "message": {"content": "This summary ends in the middle of"}}]})
        with mock.patch.object(Client, "post", incomplete), mock.patch.dict(sys.modules, modules):
            self.assertIsNone(SUMMARY.summarize_page("Read page", "Research", "Public text", APP, APP))

    def test_same_name_is_not_used_as_a_person_identity_and_query_count_is_capped(self):
        config = {**self.config, "sources": self.config["sources"] * 4}
        calls = []
        waits = []
        result = DISCOVER.collect(config, limit=2,
            fetcher=lambda url: calls.append(url) or (ATOM if "arxiv.org" in url else b'{"items":[]}'), sleeper=waits.append)
        self.assertLessEqual(len(calls), DISCOVER.MAX_QUERIES)
        self.assertLessEqual(len(result["candidates"]), 2)
        self.assertIn("Ada Public", [row["name"] for row in result["candidates"]])
        self.assertTrue(all(wait == 3.0 for wait in waits))

    def test_distinct_source_urls_with_same_person_name_are_not_collapsed_by_name(self):
        # Both public papers carry the same author name but are separate evidence.
        second = ATOM.replace(b"2611.00001v1", b"2611.00002v1").replace(
            b"Local Inference on Apple Silicon", b"Agent Workflows on Apple Silicon")
        payload = ATOM.replace(b"</feed>", second[second.index(b" <entry>"):second.index(b"</feed>")] + b"</feed>")
        config = {**self.config, "sources": [self.config["sources"][0]]}
        result = DISCOVER.collect(config, fetcher=lambda _url: payload, sleeper=lambda _: None)
        self.assertEqual([row["name"] for row in result["candidates"]].count("Ada Public"), 2)

    def test_candidate_id_matches_radar_history_suppression(self):
        from backend.radar import Radar

        source = "https://arxiv.org/abs/2611.00001v1"
        existing_id = Radar.candidate_id("Ada Public", source)
        config = {**self.config, "sources": [self.config["sources"][0]]}
        newer_version = ATOM.replace(b"2611.00001v1", b"2611.00001v2")
        result = DISCOVER.collect(config, existing_ids={existing_id},
            fetcher=lambda _url: newer_version, sleeper=lambda _: None)
        self.assertEqual(result["candidates"], [])

    def test_github_profile_link_is_accepted_only_for_the_exact_public_account(self):
        repo = {"items": [{"full_name": "ada-public/agent-eval", "description": "Agent workflows and MLX",
            "html_url": "https://github.com/ada-public/agent-eval", "fork": False, "archived": False,
            "owner": {"login": "ada-public", "type": "User"}}]}
        profile = {"login": "ada-public", "type": "User", "name": "Ada Public",
            "html_url": "https://github.com/ada-public", "bio": "Builds applied AI systems",
            "blog": "https://www.linkedin.com/in/ada-public/"}
        calls = []
        def fetch(url):
            calls.append(url)
            return json.dumps(repo if "/search/" in url else profile).encode()
        rows = DISCOVER._github_with_fetch(self.config["sources"][1], self.config["focus_terms"], fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["public_identity_url"], "https://github.com/ada-public")
        self.assertEqual(rows[0]["profile_url"], "https://www.linkedin.com/in/ada-public")
        self.assertFalse(any("linkedin.com" in url for url in calls))

    def test_source_allowlist_rejects_linkedin_and_redirects_outside_public_hosts(self):
        for url in ("https://linkedin.com/api", "http://api.github.com/search/repositories", "https://localhost/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                DISCOVER._fetch(url)
        redirect = DISCOVER._AllowlistedRedirect()
        request = DISCOVER.urllib.request.Request("https://api.github.com/search/repositories")
        with self.assertRaisesRegex(ValueError, "redirected outside"):
            redirect.redirect_request(request, None, 302, "Found", {}, "https://linkedin.com/people")
        self.assertIsNotNone(redirect.redirect_request(request, None, 302, "Found", {}, "https://api.github.com/repos"))

    def test_config_and_source_fields_are_strict(self):
        with self.assertRaises(ValueError):
            DISCOVER.collect({"schema_version": 1, "focus_terms": [], "sources": []})
        with self.assertRaises(ValueError):
            DISCOVER.collect({**self.config, "sources": [{"provider": "linkedin", "query": "people",
                "category": "career_contact", "enabled": True}]})


if __name__ == "__main__":
    unittest.main()
