"""Owner review + render-progress routes.

The review path is the app's ONE write into the course catalogue, so the cases
here are the ones that keep it honest: a decision binds to the bytes that were
reviewed, an unchanged catalogue is never rewritten without a backup, and a
half-finished render reads as failed rather than as rendering forever.
"""
import hashlib,json,os,sys,tempfile,threading,time,hmac,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).parents[1]/"backend"))
from media import list_jobs,list_media,review_media,video_bytes
from server import Handler


class ReviewAndJobsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.config={"protocol_root":str(self.root)}
        self.media=self.root/"output/media-explainers"
        self.video=self.media/"video-abc123/explanation.mp4"
        self.captions=self.media/"video-abc123/audio/narration.srt"
        self.video.parent.mkdir(parents=True);self.captions.parent.mkdir(parents=True)
        self.video.write_bytes(b"fixture-video-bytes")
        self.captions.write_text("1\n00:00:00,000 --> 00:00:01,000\nhello\n")
        self.sha=hashlib.sha256(self.video.read_bytes()).hexdigest()
        self.item={"id":"video-abc123","course_id":"math-analysis","title":"Groups",
                   "status":"candidate","video":"video-abc123/explanation.mp4","sha256":self.sha,
                   "captions":"video-abc123/audio/narration.srt",
                   "captions_sha256":hashlib.sha256(self.captions.read_bytes()).hexdigest()}
        self.save()
    def save(self):(self.media/"catalog.json").write_text(json.dumps({"version":1,"items":[self.item]},indent=2)+"\n")
    def catalog(self):return json.loads((self.media/"catalog.json").read_text())

    # ---- the decision itself -------------------------------------------------
    def test_promote_records_receipt_and_keeps_a_backup(self):
        out=review_media(self.config,"math-analysis","video-abc123","reviewed",note="checked against the unit")
        row=self.catalog()["items"][0]
        self.assertEqual(row["status"],"reviewed")
        self.assertEqual(row["review"]["decision"],"reviewed")
        self.assertEqual(row["review"]["by"],"owner")
        self.assertEqual(row["review"]["video_sha256"],self.sha)
        self.assertEqual(row["review"]["note"],"checked against the unit")
        self.assertTrue(Path(out["backup"]).is_file(),"a review must leave a recoverable catalogue")
        self.assertEqual(list_media(self.config,"math-analysis")["items"][0]["review"]["decision"],"reviewed")

    def test_repeating_the_same_decision_is_a_no_op(self):
        review_media(self.config,"math-analysis","video-abc123","reviewed")
        again=review_media(self.config,"math-analysis","video-abc123","reviewed")
        self.assertTrue(again.get("unchanged"))

    def test_demote_returns_to_candidate(self):
        review_media(self.config,"math-analysis","video-abc123","reviewed")
        review_media(self.config,"math-analysis","video-abc123","candidate")
        self.assertEqual(self.catalog()["items"][0]["status"],"candidate")

    def test_changed_bytes_refuse_review_and_leave_the_catalogue_alone(self):
        before=(self.media/"catalog.json").read_text()
        self.video.write_bytes(b"different bytes entirely")
        with self.assertRaises(ValueError):
            review_media(self.config,"math-analysis","video-abc123","reviewed")
        self.assertEqual((self.media/"catalog.json").read_text(),before)

    def test_unknown_decisions_ids_and_notes_are_refused(self):
        with self.assertRaises(ValueError):review_media(self.config,"math-analysis","video-abc123","approved")
        with self.assertRaises(ValueError):review_media(self.config,"math-analysis","video-abc123","reviewed",note="x"*501)
        with self.assertRaises(KeyError):review_media(self.config,"math-analysis","video-nope","reviewed")
        with self.assertRaises(KeyError):review_media(self.config,"german","video-abc123","reviewed")
        with self.assertRaises(ValueError):review_media(self.config,"math-analysis","../escape","reviewed")

    # ---- render progress -----------------------------------------------------
    def job(self,identifier,payload):
        folder=self.media/"_jobs"/identifier;folder.mkdir(parents=True,exist_ok=True)
        (folder/"status.json").write_text(json.dumps(payload))
    def test_jobs_report_state_only_and_apply_the_worker_deadline(self):
        self.assertEqual(list_jobs(self.config,"math-analysis"),{"items":[]})
        self.job("video-live0001",{"course_id":"math-analysis","job_id":"video-live0001","status":"running","deadline":time.time()+600,"message":"/Users/someone/private/path"})
        self.job("video-dead0001",{"course_id":"math-analysis","job_id":"video-dead0001","status":"running","deadline":time.time()-600,"message":"/Users/someone/private/path"})
        self.job("video-other001",{"course_id":"german","job_id":"video-other001","status":"running","deadline":time.time()+600})
        rows={row["id"]:row for row in list_jobs(self.config,"math-analysis")["items"]}
        self.assertEqual(set(rows),{"video-live0001","video-dead0001"})
        self.assertEqual(rows["video-live0001"]["status"],"running")
        self.assertEqual(rows["video-dead0001"]["status"],"failed","a job past its deadline is failed, not rendering forever")
        for row in rows.values():
            self.assertEqual(set(row),{"id","status","created_at","video_sha256"},"job rows must not carry local paths")

    # ---- the HTTP routes -----------------------------------------------------
    def test_review_and_jobs_routes_over_the_signed_proxy(self):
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
        with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),patch("server.load_hub",return_value=(object(),self.config)):
            path="/api/courses/math-analysis/media/video-abc123/review"
            with self.assertRaises(HTTPError) as caught:
                urlopen(Request(base+path,data=b"{}",method="POST",headers={"Content-Type":"application/json"}))
            self.assertEqual(caught.exception.code,401,"an unsigned review must be refused")
            with call("POST",path,json.dumps({"decision":"reviewed"}).encode()) as response:
                self.assertEqual(response.status,200)
                self.assertEqual(json.loads(response.read())["status"],"reviewed")
            with self.assertRaises(HTTPError) as caught:
                call("POST",path,json.dumps({"decision":"reviewed","override":True}).encode())
            self.assertEqual(caught.exception.code,400,"an unknown review field must be refused")
            with call("GET","/api/courses/math-analysis/media/jobs") as response:
                self.assertEqual(response.status,200)
                self.assertIn("items",json.loads(response.read()))


if __name__=="__main__":unittest.main()
