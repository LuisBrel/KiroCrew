import importlib
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from host_caps import requires_kiro_crew

# These tests drive the real KiroCrew host package; run them with tests/run_host_tests.py.
needs_kiro_crew = requires_kiro_crew()

package = types.ModuleType("learning_publication_backend")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "backend")]
sys.modules[package.__name__] = package
m = importlib.import_module(package.__name__ + ".publication_routes")

class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = m.Publications(self.tmp.name)
        self.payload = {"title": "Fraction division", "concepts": [
            {"id": "division", "name": "Fraction division", "definition": "Division asks how many groups fit.", "references": ["Owner-reviewed fraction lesson"]},
            {"id": "reciprocal", "name": "Reciprocal", "definition": "For nonzero x, its reciprocal is 1/x.", "references": ["Owner-reviewed fraction lesson"]}],
            "relations": [{"source": "division", "target": "reciprocal", "type": "uses", "explanation": "Divide by a nonzero fraction by multiplying by its reciprocal."}]}
    def proposal(self):
        return self.store.propose("math-analysis", "owner", self.payload)
    def test_preview_durable_and_no_private_state(self):
        result = self.proposal()
        again = m.Publications(self.tmp.name).get("math-analysis", "owner", result["snapshot_hash"])
        self.assertEqual(result, again)
        self.assertNotIn("progress", json.dumps(result))
        self.assertIsNone(result["receipt"])
    def test_a_damaged_stored_proposal_or_receipt_is_named_not_leaked(self):
        """The publications store is owner-editable; a damaged column must be named.

        A proposal column holding invalid JSON surfaced json's own message from the
        route, a proposal missing its title raised an unlabelled KeyError out of the
        list view, and a damaged receipt column raised json's JSONDecodeError. Each
        is now a labelled ValueError with no raw parser text.
        """
        import sqlite3
        result = self.proposal()
        digest = result["snapshot_hash"]
        path = self.tmp.name + "/publications.sqlite3"
        def store(sql, args=()):
            c = sqlite3.connect(path); c.execute(sql, args); c.commit(); c.close()
        store("UPDATE publications SET proposal=? WHERE hash=?", ("{not json", digest))
        for call in (lambda: self.store.get("math-analysis", "owner", digest),
                     lambda: self.store.list("math-analysis", "owner")):
            with self.assertRaises(ValueError) as caught: call()
            self.assertIn("damaged", str(caught.exception))
            self.assertNotIn("Expecting", str(caught.exception))
        store("UPDATE publications SET proposal=? WHERE hash=?", (json.dumps({"concepts": []}), digest))
        with self.assertRaises(ValueError) as caught: self.store.list("math-analysis", "owner")
        self.assertNotIn("title", str(caught.exception))
        store("UPDATE publications SET proposal=? WHERE hash=?", (m.canonical(m.clean_proposal("math-analysis", self.payload)), digest))
        store("UPDATE publications SET receipt=? WHERE hash=?", ("{broken", digest))
        with self.assertRaises(ValueError) as caught: self.store.get("math-analysis", "owner", digest)
        self.assertIn("receipt", str(caught.exception))
    def test_rejects_progress_and_foreign_owner(self):
        with self.assertRaises(ValueError): self.store.propose("math-analysis", "owner", {**self.payload, "progress": {}})
        result = self.proposal()
        with self.assertRaises(ValueError): self.store.get("math-analysis", "another-owner", result["snapshot_hash"])
        with self.assertRaises(ValueError): self.store.get("german", "owner", result["snapshot_hash"])
    def test_exact_explicit_approval_required(self):
        digest = self.proposal()["snapshot_hash"]
        importer = Mock()
        for approval in ({}, {"approved": False, "snapshot_hash": digest}, {"approved": 1, "snapshot_hash": digest}, {"approved": True, "snapshot_hash": "changed"}):
            with self.assertRaises(ValueError): self.store.approve("math-analysis", "owner", digest, approval, importer)
        importer.assert_not_called()
    def test_receipt_retries_do_not_republish(self):
        digest = self.proposal()["snapshot_hash"]
        importer = Mock(return_value={"items_imported": 2})
        args = ("math-analysis", "owner", digest, {"approved": True, "snapshot_hash": digest}, importer)
        first = self.store.approve(*args)
        self.assertEqual(first, self.store.approve(*args))
        self.assertEqual(first["status"], "published")
        importer.assert_called_once()
    def test_failed_publish_has_no_success_receipt(self):
        digest = self.proposal()["snapshot_hash"]
        with self.assertRaises(RuntimeError):
            self.store.approve("math-analysis", "owner", digest, {"approved": True, "snapshot_hash": digest}, Mock(side_effect=RuntimeError("failed")))
        self.assertEqual(self.store.get("math-analysis", "owner", digest)["status"], "awaiting-approval")
    @needs_kiro_crew
    def test_actual_host_import_schema_graph_and_idempotence(self):
        from kiro_crew.knowledge.store import KnowledgeStore
        from kiro_crew.dashboard.handlers.knowledge import _validate_knowledge_bundle
        result = self.proposal(); bundle = m.bundle_for(result["proposal"], result["snapshot_hash"])
        self.assertIsNone(_validate_knowledge_bundle(bundle))
        knowledge = KnowledgeStore(str(Path(self.tmp.name) / "test-knowledge.db"))
        self.addCleanup(knowledge.close)
        # Compare only the counts this contract owns: KiroCrew 0.8.0.6 also reports
        # items_withheld, ownership_rows_imported and withheld, and later hosts may add more.
        counts = lambda result: {k: result.get(k) for k in ("items_imported", "entities_created", "relations_rebuilt")}
        first = knowledge.import_bundle(bundle)
        self.assertEqual(counts(first), {"items_imported": 2, "entities_created": 2, "relations_rebuilt": 1})
        self.assertEqual(counts(knowledge.import_bundle(bundle)), {"items_imported": 0, "entities_created": 0, "relations_rebuilt": 0})
    def test_changed_content_has_new_hash(self):
        first = self.proposal()["snapshot_hash"]
        self.payload["concepts"][0]["definition"] += " A second explanation."
        self.assertNotEqual(first, self.proposal()["snapshot_hash"])
    def test_foreign_relation_refused(self):
        self.payload["relations"][0]["target"] = "german-record"
        with self.assertRaises(ValueError): self.proposal()

class PublicationRouteTests(unittest.IsolatedAsyncioTestCase):
    @needs_kiro_crew
    async def test_unknown_course_is_a_labelled_refusal_not_a_500(self):
        """An unknown course id in the path must not escape as HTTP 500.

        listing() guarded only sqlite3.Error, so course_id()'s ValueError for an
        unknown course escaped aiohttp's error mapping as a generic 500. The
        sibling review GET already returns a labelled 404 for the same cause.
        """
        from aiohttp import web
        from aiohttp.test_utils import TestClient, TestServer
        from kiro_crew.apps.context import AppContext
        with tempfile.TemporaryDirectory() as directory:
            ctx = AppContext(name="learning-hub", data_dir=Path(directory))
            app = web.Application()
            async def listing_handler(request):
                request["user"] = "owner"
                return await m.listing(request, ctx)
            app.router.add_get("/{course_id}/proposals", listing_handler)
            async with TestClient(TestServer(app)) as client:
                with patch("kiro_crew.apps.manager.is_app_enabled", return_value=True):
                    response = await client.get("/no-such-course/proposals")
                self.assertEqual(response.status, 404, await response.text())
                body = await response.json()
            self.assertEqual(body["error"], "Unknown course")

    @needs_kiro_crew
    async def test_unavailable_store_is_a_labelled_503_not_a_500(self):
        """A locked/corrupt store must not escape as HTTP 500.

        sqlite3.Error is not an OSError (so the existing handlers missed it) and
        listing() had no guard at all, so an unavailable store surfaced as a
        generic 500 instead of a labelled 503 that says nothing was changed.
        """
        import sqlite3
        from aiohttp import web
        from aiohttp.test_utils import TestClient, TestServer
        from kiro_crew.apps.context import AppContext
        with tempfile.TemporaryDirectory() as directory:
            ctx = AppContext(name="learning-hub", data_dir=Path(directory))
            app = web.Application()
            async def listing_handler(request):
                request["user"] = "owner"
                return await m.listing(request, ctx)
            app.router.add_get("/{course_id}/proposals", listing_handler)
            async with TestClient(TestServer(app)) as client:
                with patch("kiro_crew.apps.manager.is_app_enabled", return_value=True), \
                     patch.object(m.Publications, "list", side_effect=sqlite3.OperationalError("database is locked")):
                    response = await client.get("/math-analysis/proposals")
                self.assertEqual(response.status, 503, await response.text())
                body = await response.json()
            self.assertEqual(body["code"], "publications_store_unavailable")
            self.assertIn("nothing was changed", body["error"])
            self.assertEqual(body["detail"], "OperationalError")

    @needs_kiro_crew
    async def test_owner_preview_then_exact_approval_through_real_host_import(self):
        from aiohttp import web
        from aiohttp.test_utils import TestClient, TestServer
        from kiro_crew.apps.context import AppContext
        from kiro_crew.knowledge import store as knowledge_store
        from kiro_crew.knowledge.store import KnowledgeStore
        # approve() imports on an asyncio.to_thread worker, which opens its own per-thread
        # connection, and close() closes only the calling thread's. Windows cannot delete an
        # open knowledge.db, so the host's own test seam closes every thread's handle first.
        with patch.object(knowledge_store, "_ALLOW_CROSS_THREAD_CLOSE_FOR_TESTS", True), \
                tempfile.TemporaryDirectory() as directory:
            ctx = AppContext(name="learning-hub", data_dir=Path(directory))
            knowledge = KnowledgeStore(str(Path(directory) / "knowledge.db"))
            app = web.Application()
            app["state"] = types.SimpleNamespace(knowledge_store=knowledge)
            async def proposal_handler(request):
                request["user"] = "owner"
                return await m.propose(request, ctx)
            async def approval_handler(request):
                request["user"] = "owner"
                return await m.approve(request, ctx)
            app.router.add_post("/{course_id}/proposals", proposal_handler)
            app.router.add_post("/{course_id}/{snapshot_hash}/approve", approval_handler)
            async with TestClient(TestServer(app)) as client:
                with patch("kiro_crew.apps.manager.is_app_enabled", return_value=True):
                    payload = {"title": "Reciprocal", "concepts": [{"id": "reciprocal", "name": "Reciprocal", "definition": "For nonzero x, the reciprocal is 1/x.", "references": ["Approved course explanation"]}], "relations": []}
                    response = await client.post("/math-analysis/proposals", json=payload)
                    self.assertEqual(response.status, 200, await response.text())
                    preview = await response.json()
                    digest = preview["snapshot_hash"]
                    self.assertEqual(preview["status"], "awaiting-approval")
                    response = await client.post(f"/math-analysis/{digest}/approve", json={"approved": True, "snapshot_hash": digest})
                    self.assertEqual(response.status, 200, await response.text())
                    published = await response.json()
                    self.assertEqual(published["status"], "published")
                    self.assertEqual(published["receipt"]["host_result"]["items_imported"], 1)
            knowledge._close_all_for_tests()

if __name__ == "__main__": unittest.main()
