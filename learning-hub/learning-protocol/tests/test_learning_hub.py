"""Course isolation, confirmation and durable continuation integration tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from learning_hub import LearningHub
from tests.host_caps import symlink_to


class LearningHubTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # Resolve the temp root: on macOS /var is a symlink to /private/var, and the
        # hub correctly requires canonical non-symlink source paths, so an unresolved
        # root made every source test fail with "Source must be an existing non-symlink
        # absolute file" while the guard was doing its job.
        self.root = Path(self.temp.name).resolve()
        self.hub = LearningHub(self.root / "state")
        self.hub.initialize("math-analysis", "test-learner")
        self.hub.initialize("computer-vision", "test-learner")
        self.session = self.hub.start_session("math-analysis", "P0.5.division", "Fractions")["session"]["id"]

    def attempt(self, **kwargs):
        args = dict(course_id="math-analysis", session_id=self.session, topic_id="P0.5.division",
                    learner_output="3/4 divided by 2/5 equals 15/8", result="pass", support_used=[])
        args.update(kwargs)
        return self.hub.record_attempt(**args)["attempt"]

    def test_confirmed_typed_german_attempt_carries_no_audio_verification(self):
        self.hub.initialize("german", "test-learner")
        session = self.hub.start_session("german", "DE0.1", "German sounds")["session"]["id"]
        attempt = self.hub.record_attempt("german", session, "DE0.1", "fühlen and füllen", "pass", [])["attempt"]
        self.assertEqual(attempt["submission_modality"], "text")
        self.assertFalse(attempt["audio_evidence_verified"])
        self.hub.confirm_attempt("german", attempt["id"])
        progress = self.hub.resume("german")["progress"]
        evidence = progress["evidence"][-1]
        self.assertEqual(evidence["submission_modality"], "text")
        self.assertFalse(evidence["audio_evidence_verified"])
        self.assertFalse(evidence["mastery_certified"])
        self.assertEqual(progress["topics"]["DE0.1"]["status"], "practising")

    def test_review_and_focus_resolution_requires_confirmed_independent_retry(self):
        initial = self.attempt(result="fail", feedback="Flipped the first fraction")
        self.hub.confirm_attempt("math-analysis", initial["id"])
        record = self.hub.resume("math-analysis")["reviews"]["items"][0]
        retry = self.attempt(support_used=["hint"])
        self.hub.confirm_attempt("math-analysis", retry["id"])
        with self.assertRaises(ValueError): self.hub.resolve_review("math-analysis", record["id"], retry["id"])
        retry = self.attempt()
        with self.assertRaises(ValueError): self.hub.resolve_review("math-analysis", record["id"], retry["id"])
        self.hub.confirm_attempt("math-analysis", retry["id"])
        self.assertEqual(self.hub.resolve_review("math-analysis", record["id"], retry["id"])["status"], "completed")
        focus = self.hub.resume("math-analysis")["misconceptions"]["items"][0]
        self.assertEqual(self.hub.resolve_review("math-analysis", focus["id"], retry["id"], kind="focus")["status"], "resolved")
        self.assertNotEqual(self.hub.resume("math-analysis")["progress"]["topics"]["P0.5.division"]["status"], "mastered")

    def test_close_and_select_topic_preserve_evidence(self):
        self.hub.close_session("math-analysis", self.session, "Review division")
        self.assertIn("ended_at", self.hub.resume("math-analysis")["progress"]["sessions"][0])
        self.hub.select_topic("math-analysis", "P0.6", "Check decimal prerequisites")
        self.assertEqual(self.hub.resume("math-analysis")["progress"]["active_topic_id"], "P0.6")
        with self.assertRaises(ValueError): self.hub.dispatch("select_topic", {})
        with self.assertRaises(ValueError): self.hub.dispatch("resolve_review", {})

    def test_all_course_starters_validate_and_seed_idempotently(self):
        source = Path(__file__).resolve().parents[1] / "knowledge/learning-hub/starter-artifacts.json"
        starters = json.loads(source.read_text(encoding="utf-8"))["artifacts"]
        for course, definition in self.hub.courses.items():
            self.hub.initialize(course, "test-learner")
            expected = [a["title"] for a in starters if a["course_id"] == course]
            expected.extend(a["title"] for a in definition.get("starter_artifacts", []))
            first = self.hub.seed_starter_artifacts(course)["artifacts"]
            self.assertCountEqual([a["title"] for a in first], expected, course)
            second = self.hub.seed_starter_artifacts(course)["artifacts"]
            self.assertEqual([a["id"] for a in first], [a["id"] for a in second])
            self.assertEqual(len(self.hub.list_artifacts(course)["artifacts"]), len(first))
            self.assertTrue(all(a["content_review"] == "unreviewed" for a in second))
        with self.assertRaises(ValueError): self.hub.dispatch("seed_starter_artifacts", {})
        roles = self.hub.courses["math-analysis"]["source_roles"]
        self.assertEqual(sum(r["required"] for r in roles), 5)
        self.assertTrue(all(r["availability"] == "not-registered" for r in roles))

    def test_catalog_additions_preserve_history_and_confirm_new_topic(self):
        prior = self.attempt(confidence=3)
        self.hub.confirm_attempt("math-analysis", prior["id"])
        before = self.hub.resume("math-analysis")
        self.hub.courses["math-analysis"]["topics"].append({"id": "new-section", "title": "New section"})
        report = self.hub.initialize("math-analysis", "test-learner")
        self.assertEqual(report["added_topics"], ["new-section"])
        after = self.hub.resume("math-analysis")
        for key in ["active_topic_id", "exact_next_action", "attempts", "evidence", "sessions"]:
            self.assertEqual(before["progress"][key], after["progress"][key])
        self.assertEqual(after["progress"]["topics"]["new-section"], {"status": "not-started", "confidence": None, "evidence_ids": []})
        self.assertIn("new-section", after["roadmap"]["sequence"])
        self.assertEqual(self.hub.initialize("math-analysis", "test-learner")["status"], "already-initialized")
        self.assertEqual(after["revision"], self.hub.resume("math-analysis")["revision"])
        attempt = self.attempt(topic_id="new-section", confidence=2)
        self.hub.confirm_attempt("math-analysis", attempt["id"])
        self.assertEqual(self.hub.resume("math-analysis")["progress"]["topics"]["new-section"]["status"], "practising")

    def test_confirmation_handles_added_topic_before_owner_catalog_sync(self):
        self.hub.courses["math-analysis"]["topics"].append({"id": "late-section", "title": "Late section"})
        attempt = self.attempt(topic_id="late-section", support_used=["hint"])
        self.hub.confirm_attempt("math-analysis", attempt["id"])
        result = self.hub.resume("math-analysis")
        self.assertFalse(result["progress"]["evidence"][-1]["independent"])
        self.assertFalse(result["progress"]["evidence"][-1]["mastery_certified"])
        self.assertEqual(result["progress"]["topics"]["late-section"]["status"], "practising")

    def test_catalog_complete_foundations_and_degree(self):
        data = self.hub.catalog()
        self.assertCountEqual([c["id"] for c in data["courses"]], [
            "math-analysis", "computer-vision", "statistics", "artificial-intelligence",
            "german", "german-c1", "spanish", "python", "oop-functional-python",
            "sql-databases", "cloud-computing", "interdisciplinary-knowledge", "communication-business",
        ])
        math = next(c for c in data["courses"] if c["id"] == "math-analysis")
        ids = {t["id"] for t in math["topics"]}
        self.assertTrue({f"P0.{i}" for i in range(1, 16)} <= ids)
        self.assertTrue({f"unit-{i}" for i in range(1, 6)} <= ids)
        self.assertEqual(len(data["degree"]["semesters"]), 6)

    def test_restart_resumes_checkpoint_and_native_binding(self):
        self.hub.checkpoint("math-analysis", self.session, "Try fraction division without hints", "One introduction only")
        self.hub.bind_session("math-analysis", self.session, "slot-123", "math-tutor")
        reloaded = LearningHub(self.root / "state").resume("math-analysis")
        self.assertEqual(reloaded["progress"]["exact_next_action"], "Try fraction division without hints")
        self.assertEqual(reloaded["progress"]["sessions"][0]["slot_key"], "slot-123")
        self.assertEqual(self.hub.resume("computer-vision")["progress"]["sessions"], [])

    def test_rebinding_same_session_preserves_current_snapshot_and_transaction_log(self):
        course = "math-analysis"
        binding = self.hub.bind_session(course, self.session, "slot-123", "math-tutor")
        canonical = self.root / "state" / course / ".learning-state"
        pointer = canonical / "CURRENT.json"
        before = pointer.read_bytes()
        transactions = {file.name: file.read_bytes() for file in (canonical / "transactions").glob("*.json")}

        reopened = LearningHub(self.root / "state").bind_session(course, self.session, "slot-123", "math-tutor")

        self.assertEqual(reopened, binding)
        self.assertEqual(pointer.read_bytes(), before)
        self.assertEqual({file.name: file.read_bytes() for file in (canonical / "transactions").glob("*.json")}, transactions)

    def test_proposal_has_no_evidence_until_confirmation(self):
        attempt = self.attempt(confidence=4)
        self.assertEqual(self.hub.resume("math-analysis")["progress"]["evidence"], [])
        self.hub.confirm_attempt("math-analysis", attempt["id"])
        p = self.hub.resume("math-analysis")["progress"]
        self.assertEqual(len(p["evidence"]), 1)
        self.assertTrue(p["evidence"][0]["independent"])
        self.assertEqual(p["topics"]["P0.5.division"]["status"], "practising")
        self.hub.confirm_attempt("math-analysis", attempt["id"])
        self.assertEqual(len(self.hub.resume("math-analysis")["progress"]["evidence"]), 1)

    def test_assisted_pass_does_not_become_independent_or_mastery(self):
        a = self.attempt(support_used=["reciprocal hint"], stage="transfer")
        self.hub.confirm_attempt("math-analysis", a["id"])
        p = self.hub.resume("math-analysis")["progress"]
        self.assertFalse(p["evidence"][0]["independent"])
        self.assertFalse(p["evidence"][0]["mastery_certified"])
        self.assertEqual(len(self.hub.resume("math-analysis")["reviews"]["items"]), 1)

    def test_focus_requires_confirmed_observation(self):
        a = self.attempt(result="partial", feedback="Flipped the first fraction")
        self.assertEqual(self.hub.resume("math-analysis")["misconceptions"]["items"], [])
        self.hub.confirm_attempt("math-analysis", a["id"])
        data = self.hub.resume("math-analysis")
        self.assertEqual(data["reviews"]["items"][0]["priority"], "high")
        self.assertEqual(data["misconceptions"]["items"][0]["description"], "Flipped the first fraction")

    def test_course_session_topic_attempt_boundaries(self):
        with self.assertRaises(ValueError): self.hub.resume("../math-analysis")
        with self.assertRaises(ValueError): self.hub.start_session("computer-vision", "P0.5", "bad")
        with self.assertRaises(ValueError): self.hub.checkpoint("computer-vision", self.session, "bad")
        a = self.attempt()
        with self.assertRaises(ValueError): self.hub.confirm_attempt("computer-vision", a["id"])

    def test_tutor_cannot_confirm_initialize_register_or_bind(self):
        for operation in ("confirm_attempt", "initialize", "register_source", "bind_session", "import_starting_point"):
            with self.assertRaises(ValueError): self.hub.dispatch(operation, {})

    def test_source_search_read_and_hash_isolation(self):
        src = self.root / "math.md"; src.write_text("Reciprocal means multiplicative inverse.\n")
        self.hub.register_source("math-analysis", "math-notes", src, scope="authored-unverified")
        self.assertEqual(self.hub.read_source("math-analysis", "math-notes", limit=10)["text"], "Reciprocal")
        self.assertEqual(self.hub.search_sources("computer-vision", "reciprocal")["matches"], [])
        with self.assertRaises(ValueError): self.hub.read_source("computer-vision", "math-notes")
        src.write_text("Replaced source")
        with self.assertRaises(ValueError): self.hub.read_source("math-analysis", "math-notes")

    def test_symlink_source_escape_rejected(self):
        src = self.root / "math.md"; src.write_text("Original")
        target = self.root / "cv.md"; target.write_text("Other course")
        self.hub.register_source("math-analysis", "math-notes", src)
        src.unlink(); symlink_to(src, target)
        with self.assertRaises(ValueError): self.hub.read_source("math-analysis", "math-notes")
        with self.assertRaises(ValueError): self.hub.register_source("math-analysis", "alias", src)

    def test_symlink_course_state_rejected(self):
        symlink_to(self.root / "state/german", self.root / "state/math-analysis", target_is_directory=True)
        with self.assertRaises(ValueError): self.hub.initialize("german", "test-learner")
        symlink_to(self.root / "state/math-analysis/escape", self.root / "state/computer-vision", target_is_directory=True)
        with self.assertRaises(ValueError): self.hub.resume("math-analysis")

    def test_learner_identity_cannot_change(self):
        with self.assertRaises(ValueError): self.hub.initialize("math-analysis", "someone-else")

    def test_reported_start_is_not_mastery_or_percentage(self):
        self.hub.import_starting_point("math-analysis", "P0.5.division", "Practise dividing fractions", {"P0.1": "Initial mastery reported"})
        p = self.hub.resume("math-analysis")["progress"]
        self.assertEqual(p["topics"]["P0.1"]["status"], "not-started")
        self.assertFalse(p["topics"]["P0.1"]["reported_history"]["validated"])
        self.assertNotIn("percentage", p)

    def visual_story(self):
        return {"topic_id":"P0.5.division", "summary":"Count equal groups.", "language":"en", "steps":[
            {"title":"Start with one whole", "narration":"Compare both fractions against the same whole.", "alt":"A bar represents one whole.",
             "nodes":[{"id":"whole", "shape":"rect", "x":20, "y":40, "width":600, "height":80, "color":"#167060", "label":"One whole"}]}]}

    def test_visual_story_persists_without_mastery_and_is_course_bound(self):
        spec = self.visual_story()
        saved = self.hub.save_artifact("math-analysis", "visual-story", "Groups", spec)["artifact"]
        self.assertFalse(saved["mastery_evidence"])
        self.assertEqual(saved["content_review"], "unreviewed")
        reloaded = LearningHub(self.root / "state")
        self.assertEqual(reloaded.get_artifact("math-analysis", saved["id"])["artifact"]["spec"]["steps"], spec["steps"])
        with self.assertRaises(ValueError): reloaded.get_artifact("computer-vision", saved["id"])
        with self.assertRaises(ValueError): self.hub.save_artifact("computer-vision", "visual-story", "Wrong topic", spec)

    def test_visual_story_rejects_executable_nonfinite_and_overflow_data(self):
        cases = [{"x":float("nan")}, {"y":float("inf")}, {"x":True}, {"x":-1}, {"width":900},
                 {"color":"url(https://example.invalid)"}, {"shape":"image"}, {"onload":"alert(1)"},
                 {"shape":"circle"}, {"label":"<script>"}, {"id":"../foreign"}]
        for mutation in cases:
            spec = self.visual_story();spec["steps"][0]["nodes"][0].update(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.hub.save_artifact("math-analysis", "visual-story", "Bad", spec)
        spec = self.visual_story();spec["steps"][0]["nodes"] *= 2
        with self.assertRaises(ValueError): self.hub.save_artifact("math-analysis", "visual-story", "Duplicate", spec)
        spec = self.visual_story();spec["steps"][0]["event"] = "onclick"
        with self.assertRaises(ValueError): self.hub.save_artifact("math-analysis", "visual-story", "Extra", spec)

    def test_reusable_artifacts_are_course_scoped_data_only(self):
        a = self.hub.save_artifact("math-analysis", "fraction-division", "Divide", {"topic_id":"P0.5.division", "values":[3,4,2,5]})["artifact"]
        self.assertEqual(self.hub.get_artifact("math-analysis", a["id"])["artifact"]["spec"]["kind"], "fraction-division")
        with self.assertRaises(ValueError): self.hub.get_artifact("computer-vision", a["id"])
        with self.assertRaises(ValueError): self.hub.save_artifact("math-analysis", "retrieval", "Bad", {"html":"<script>alert(1)</script>"})
        with self.assertRaises(ValueError): self.hub.save_artifact("math-analysis", "fraction-division", "Bad", {"topic_id":"P0.5.division", "values":[3,0,2,5]})


    def test_review_without_an_originating_attempt_is_a_labelled_refusal(self):
        """An accepted external proposal can add a review with no attempt_id.

        Observed: the resolution guard called next() on a generator that could never
        match None and let StopIteration escape, which the app reports as an
        unavailable course record (503) instead of naming the missing link.
        """
        def add_external(data):
            data["reviews"]["items"].append({"id": "review-external", "topic_id": "P0.5.division",
                "due_at": "2030-01-01T00:00:00+00:00", "status": "pending", "priority": "normal",
                "reason": "Imported by an accepted external proposal"})
            return {"status": "added"}
        self.hub._change("math-analysis", add_external)
        retry = self.attempt()
        self.hub.confirm_attempt("math-analysis", retry["id"])
        with self.assertRaises(ValueError) as raised:
            self.hub.resolve_review("math-analysis", "review-external", retry["id"])
        self.assertIn("originating attempt", str(raised.exception))

    def test_a_course_with_no_authored_topics_refuses_by_name(self):
        """topics[0] used to raise IndexError, which the app reports as a generic 503."""
        self.hub.courses["empty-course"] = {"id": "empty-course", "topics": []}
        with self.assertRaises(ValueError) as raised:
            self.hub.initialize("empty-course", "test-learner")
        self.assertIn("no authored topics", str(raised.exception))

    def test_resume_names_sources_without_disclosing_host_paths(self):
        """read_course_source reads by identifier; the tutor payload must not carry the owner's layout."""
        source = self.root / "course-notes.txt"
        source.write_text("A bounded note for the isolation test.")
        self.hub.register_source("math-analysis", "math-notes", source, scope="authored-unverified")
        resume = self.hub.resume("math-analysis")
        entry = resume["curriculum"]["sources"]["math-notes"]
        self.assertEqual(entry["name"], "course-notes.txt")
        self.assertEqual(entry["path"], "course-notes.txt")
        self.assertNotIn(str(self.root), json.dumps(resume))
        # The stored domain keeps the real path, so a read still works by identifier.
        self.assertEqual(self.hub.read_source("math-analysis", "math-notes")["source_id"], "math-notes")

    def test_import_starting_point_creates_a_catalog_added_topic_with_provenance(self):
        """A topic added to the catalog after initialize used to KeyError -> 404."""
        self.hub.courses["math-analysis"]["topics"].append({"id": "P9.9", "title": "Newly authored topic"})
        out = self.hub.import_starting_point("math-analysis", "P9.9", "Begin with the newly authored topic",
                                             {"P0.5.division": "Learner-reported prior practice"})
        self.assertEqual(out, {"status": "reported-starting-point-saved", "mastery_certified": False, "revision": out["revision"]})
        progress = self.hub.resume("math-analysis")["progress"]
        self.assertEqual(progress["active_topic_id"], "P9.9")
        topic = progress["topics"]["P9.9"]
        self.assertEqual(topic["status"], "learning")
        self.assertEqual(topic["status_provenance"], "learner-reported")
        self.assertIs(topic["validated"], False)
        self.assertEqual(progress["topics"]["P0.5.division"]["reported_history"]["provenance"], "learner-reported")

    def test_a_later_attempt_without_confidence_preserves_the_recorded_value(self):
        """confirm_attempt overwrote confidence with the attempt's own value, so a
        later attempt recorded without one wiped the learner's last recorded value.
        """
        first = self.attempt(confidence=4)
        self.hub.confirm_attempt("math-analysis", first["id"])
        self.assertEqual(self.hub.resume("math-analysis")["progress"]["topics"]["P0.5.division"]["confidence"], 4)
        second = self.attempt()
        self.hub.confirm_attempt("math-analysis", second["id"])
        self.assertEqual(self.hub.resume("math-analysis")["progress"]["topics"]["P0.5.division"]["confidence"], 4)


if __name__ == "__main__":
    unittest.main()
