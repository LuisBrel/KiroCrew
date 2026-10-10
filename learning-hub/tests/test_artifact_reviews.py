"""Artifact reviews: the app-owned overlay that records an owner decision.

Same discipline as the media review path, and the same reasons: a decision binds
to the artifact's CONTENT digest, every write keeps a recoverable backup, and a
review of something that does not exist in the course is refused rather than
recorded.
"""
import hashlib,json,os,sys,tempfile,threading,time,hmac,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).parents[1]/"backend"))
from reviews import artifact_digest,list_reviews,record_review,store_path
from server import Handler

ARTIFACT={"id":"recall-1","kind":"retrieval","title":"Recall","topic_id":"t","question":"Why?","answer":"Model answer","explanation":"Because…"}


class ArtifactReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        # The store lives beside the backend by design; point it at a temp dir so
        # the test never touches the installed app's real reviews file.
        self.store=Path(self.tmp.name)/"reviews.json"
        self.patcher=patch("reviews.store_path",return_value=self.store);self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.course="computer-vision"

    def test_a_malformed_store_is_labelled_and_a_write_refuses(self):
        """The store is app-owned but user-editable, so a damaged file must be named.

        _read's bare json.loads leaked "Expecting property name...", and a course
        container that is not an object crashed both the listing and the write
        (AttributeError, reported as the generic "record unavailable" 503).
        """
        self.store.write_text("{not json")
        with self.assertRaises(ValueError) as caught: list_reviews(self.course)
        self.assertIn("malformed JSON", str(caught.exception))
        self.assertNotIn("Expecting property name", str(caught.exception))
        damaged = json.dumps({"version": 1, "courses": {self.course: ["not", "a", "dict"]}})
        self.store.write_text(damaged)
        self.assertEqual(list_reviews(self.course), {"items": []})
        with self.assertRaises(ValueError): record_review(self.course, ARTIFACT, "recall-1", "reviewed")
        self.assertEqual(json.loads(self.store.read_text())["courses"][self.course], ["not", "a", "dict"],
                         "a refused write must not replace the owner's container")

    def test_promote_then_demote_with_a_backup_and_a_receipt(self):
        out=record_review(self.course,ARTIFACT,"recall-1","reviewed",note="checked against the unit")
        self.assertEqual(out["decision"],"reviewed")
        self.assertEqual(out["by"],"owner")
        self.assertEqual(out["artifact_sha256"],artifact_digest(ARTIFACT))
        self.assertEqual(out["note"],"checked against the unit")
        rows={r["artifact_id"]:r for r in list_reviews(self.course)["items"]}
        self.assertEqual(rows["recall-1"]["decision"],"reviewed")
        backed=list(self.store.parent.glob("reviews.json.bak-*"))
        self.assertEqual(len(backed),0,"the FIRST write has nothing to back up")
        record_review(self.course,ARTIFACT,"recall-1","candidate")
        self.assertTrue(list(self.store.parent.glob("reviews.json.bak-*")),"the second write must leave a recoverable backup")
        self.assertEqual({r["artifact_id"]:r["decision"] for r in list_reviews(self.course)["items"]}["recall-1"],"candidate")

    def test_repeating_a_decision_is_a_no_op(self):
        record_review(self.course,ARTIFACT,"recall-1","reviewed")
        again=record_review(self.course,ARTIFACT,"recall-1","reviewed")
        self.assertTrue(again.get("unchanged"))

    def test_a_changed_artifact_is_not_still_reviewed(self):
        record_review(self.course,ARTIFACT,"recall-1","reviewed")
        changed={**ARTIFACT,"explanation":"A different explanation"}
        again=record_review(self.course,changed,"recall-1","reviewed")
        self.assertFalse(again.get("unchanged"),"a different digest is a DIFFERENT review")
        self.assertEqual(again["artifact_sha256"],artifact_digest(changed))

    def test_unknown_artifacts_decisions_and_notes_are_refused(self):
        with self.assertRaises(KeyError):record_review(self.course,None,"recall-1","reviewed")
        with self.assertRaises(ValueError):record_review(self.course,ARTIFACT,"recall-1","approved")
        with self.assertRaises(ValueError):record_review(self.course,ARTIFACT,"recall-1","reviewed",note="x"*501)
        with self.assertRaises(ValueError):record_review(self.course,ARTIFACT,"","reviewed")
        self.assertEqual(list_reviews(self.course),{"items":[]},"nothing may be recorded by a refused call")

    def test_reviews_are_scoped_to_their_course(self):
        record_review(self.course,ARTIFACT,"recall-1","reviewed")
        self.assertEqual(list_reviews("german"),{"items":[]})

    def test_unknown_payload_field_is_a_labelled_refusal_not_a_traceback(self):
        """An unknown field reaches the engine as a TypeError naming its method.

        The handler mapped (ValueError, TypeError) to 400 str(exc), so a payload
        typo leaked "LearningHub.checkpoint() got an unexpected keyword argument".
        Keep the 400 but refuse with a labelled message; a valid call still works.
        """
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        base=f"http://127.0.0.1:{server.server_port}"
        def call(method,path,body=b""):
            stamp=str(int(time.time()))
            message=f"{stamp}:{method}:{path}:{hashlib.sha256(body).hexdigest()}"
            signature=stamp+":"+hmac.new(b"fixture",message.encode(),hashlib.sha256).hexdigest()
            return urlopen(Request(base+path,data=body or None,method=method,
                                   headers={"X-KiroCrew-Proxy":signature,"Content-Type":"application/json"}))
        class Hub:
            # service.call references every allowlisted operation eagerly, so the
            # stub needs them all; only checkpoint carries the real signature.
            def resume(self,*a,**k): return {}
            def start_session(self,*a,**k): return {}
            def record_attempt(self,*a,**k): return {}
            def confirm_attempt(self,*a,**k): return {}
            def search_sources(self,*a,**k): return {}
            def checkpoint(self,course_id,session_id,exact_next_action,notes=""):
                return {"ok":True}
        with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),\
             patch("server.load_hub",return_value=(Hub(),{})):
            with self.assertRaises(HTTPError) as caught:
                call("POST","/api/courses/computer-vision/checkpoint",json.dumps({"bogus":1}).encode())
            self.assertEqual(caught.exception.code,400)
            body=json.loads(caught.exception.read())
            error=body["error"]
            self.assertNotIn("LearningHub",error,"an internal method name must not leak")
            self.assertIn("field",error.lower())
            self.assertEqual(body.get("detail"),"TypeError","the class stays diagnosable")
            with call("POST","/api/courses/computer-vision/checkpoint",
                      json.dumps({"session_id":"s","exact_next_action":"next"}).encode()) as ok:
                self.assertEqual(json.loads(ok.read()),{"ok":True})

    def test_routes_over_the_signed_proxy(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        base=f"http://127.0.0.1:{server.server_port}"
        def call(method,path,body=b""):
            stamp=str(int(time.time()))
            message=f"{stamp}:{method}:{path}:{hashlib.sha256(body).hexdigest()}"
            signature=stamp+":"+hmac.new(b"fixture",message.encode(),hashlib.sha256).hexdigest()
            return urlopen(Request(base+path,data=body or None,method=method,
                                   headers={"X-KiroCrew-Proxy":signature,"Content-Type":"application/json"}))
        view={"artifacts":[ARTIFACT]}
        with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),\
             patch("server.load_hub",return_value=(object(),{})),\
             patch("server.course_view",return_value=view):
            listing=call("GET","/api/courses/computer-vision/artifact-reviews")
            self.assertEqual(json.loads(listing.read()),{"items":[]})
            path="/api/courses/computer-vision/artifacts/recall-1/review"
            with self.assertRaises(HTTPError) as caught:
                call("POST",path,json.dumps({"decision":"reviewed","override":True}).encode())
            self.assertEqual(caught.exception.code,400,"an unknown review field must be refused")
            with call("POST",path,json.dumps({"decision":"reviewed"}).encode()) as response:
                self.assertEqual(json.loads(response.read())["decision"],"reviewed")
            with self.assertRaises(HTTPError) as caught:
                call("POST","/api/courses/computer-vision/artifacts/not-here/review",json.dumps({"decision":"reviewed"}).encode())
            self.assertEqual(caught.exception.code,404,"an artifact outside the course record must be refused")


if __name__=="__main__":unittest.main()
