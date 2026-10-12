import hashlib,json,os,sys,tempfile,threading,time,hmac,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).parents[1]/"backend"))
from media import list_media,video_bytes
from server import Handler
from host_caps import directory_junction,symlink_to

class MediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.config={"protocol_root":str(self.root)}
        self.media=self.root/"output/media-explainers";self.video=self.media/"fraction-division-v1/explanation.mp4"
        self.video.parent.mkdir(parents=True);self.video.write_bytes(b"fixture-video")
        self.item=dict(id="fraction-division-v1",course_id="math-analysis",title="Groups",status="candidate",video="fraction-division-v1/explanation.mp4",sha256=hashlib.sha256(self.video.read_bytes()).hexdigest(),captions="fraction-division-v1/audio/narration.srt")
        self.save()
    def save(self): (self.media/"catalog.json").write_text(json.dumps({"version":1,"items":[self.item]}))
    def test_a_damaged_catalogue_is_named_not_a_json_traceback(self):
        """A damaged catalogue must be named, not echoed or left to crash.

        json.loads' raw message ("Expecting property name enclosed in double
        quotes...") reached the caller as the 400 text, and a catalogue that is
        valid JSON but not an object reached data.get() and escaped as an
        AttributeError -- reported as the generic "Learning record unavailable".
        """
        (self.media/"catalog.json").write_text("{not json")
        with self.assertRaises(ValueError) as caught: list_media(self.config,"math-analysis")
        self.assertIn("Invalid media catalogue JSON",str(caught.exception))
        self.assertNotIn("Expecting property name",str(caught.exception))
        (self.media/"catalog.json").write_text("[]")
        with self.assertRaises(ValueError) as caught: list_media(self.config,"math-analysis")
        self.assertIn("Invalid media catalogue",str(caught.exception))
        self.save()
        self.assertEqual(len(list_media(self.config,"math-analysis")["items"]),1)

    def test_course_bound_and_no_paths_in_list(self):
        self.assertEqual(list_media(self.config,"german"),{"items":[]})
        self.assertNotIn("video",list_media(self.config,"math-analysis")["items"][0])
        with self.assertRaises(KeyError):video_bytes(self.config,"german",self.item["id"])
    def test_video_file_streams_and_verifies(self):
        from media import video_file
        handle, size = video_file(self.config,"math-analysis",self.item["id"])
        with handle:
            self.assertEqual(size,len(b"fixture-video"))
            self.assertEqual(handle.read(),b"fixture-video")   # rewound to the start
        self.video.write_bytes(b"changed")
        with self.assertRaises(ValueError): video_file(self.config,"math-analysis",self.item["id"])

    def test_head_answers_headers_and_no_body(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        target="/api/courses/math-analysis/media/fraction-division-v1/video"
        url=f"http://127.0.0.1:{server.server_port}"+target
        stamp=str(int(time.time()));message=f"{stamp}:HEAD:{target}:{hashlib.sha256(b'').hexdigest()}"
        signature=stamp+":"+hmac.new(b"fixture",message.encode(),hashlib.sha256).hexdigest()
        with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),patch("server.load_hub",return_value=(object(),self.config)):
            request=Request(url,method="HEAD",headers={"X-KiroCrew-Proxy":signature})
            with urlopen(request) as response:
                self.assertEqual(response.status,200)
                self.assertEqual(response.headers["Content-Length"],"13")
                self.assertEqual(response.read(),b"")           # a HEAD carries no body

    def test_hash_changed_rejected(self):
        self.video.write_bytes(b"changed")
        with self.assertRaises(ValueError):video_bytes(self.config,"math-analysis",self.item["id"])
    def test_traversal_and_symlink_rejected(self):
        with self.assertRaises(ValueError):video_bytes(self.config,"math-analysis","../secret")
        self.item["video"]="../secret.mp4";self.save()
        with self.assertRaises(ValueError):video_bytes(self.config,"math-analysis",self.item["id"])
        self.item["video"]="fraction-division-v1/explanation.mp4";self.save()
        self.video.unlink();symlink_to(self.video,self.media/"catalog.json")
        with self.assertRaises(ValueError):video_bytes(self.config,"math-analysis",self.item["id"])
    def test_symlinked_media_root_rejected(self):
        real=self.root/"real-media";self.media.rename(real);symlink_to(self.media,real,target_is_directory=True)
        with self.assertRaises(ValueError):list_media(self.config,"math-analysis")
    def test_signed_http_only_and_full_mp4_response(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        target="/api/courses/math-analysis/media/fraction-division-v1/video"
        url=f"http://127.0.0.1:{server.server_port}"+target
        with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),patch("server.load_hub",return_value=(object(),self.config)):
            with self.assertRaises(HTTPError) as caught:urlopen(url)
            self.assertEqual(caught.exception.code,401)
            stamp=str(int(time.time()));message=f"{stamp}:GET:{target}:{hashlib.sha256(b'').hexdigest()}"
            signature=stamp+":"+hmac.new(b"fixture",message.encode(),hashlib.sha256).hexdigest()
            # A registered video is media a player may seek, so the range is honoured:
            # this route used to answer 200 with the whole body and Accept-Ranges: none.
            with urlopen(Request(url,headers={"X-KiroCrew-Proxy":signature,"Range":"bytes=0-2"})) as response:
                self.assertEqual(response.status,206);self.assertEqual(response.headers["Content-Type"],"video/mp4")
                self.assertEqual(response.headers["Content-Range"],"bytes 0-2/13");self.assertEqual(response.read(),b"fix")
            with urlopen(Request(url,headers={"X-KiroCrew-Proxy":signature})) as response:
                self.assertEqual(response.status,200);self.assertEqual(response.read(),b"fixture-video")

    def test_delete_unregisters_and_moves_media_to_recoverable_trash(self):
        from media import delete_media
        receipt=delete_media(self.config,"math-analysis",self.item["id"])
        self.assertTrue(receipt["removed"]);self.assertTrue(receipt["recoverable"])
        self.assertEqual(list_media(self.config,"math-analysis")["items"],[])
        # The folder was MOVED into a recoverable trash directory, not erased.
        self.assertFalse((self.media/"fraction-division-v1").exists())
        trashed=Path(receipt["trashed_to"])
        self.assertTrue(trashed.is_dir())
        self.assertEqual((trashed/"explanation.mp4").read_bytes(),b"fixture-video")
        self.assertTrue(Path(receipt["backup"]).is_file())
        # A second delete is honestly "not registered", never a silent success.
        with self.assertRaises(KeyError): delete_media(self.config,"math-analysis",self.item["id"])

    def test_delete_refuses_a_symlinked_media_folder(self):
        import shutil as _shutil
        from media import delete_media
        outside=self.root/"outside";outside.mkdir();(outside/"explanation.mp4").write_bytes(b"fixture-video")
        _shutil.rmtree(self.media/"fraction-division-v1")
        symlink_to(self.media/"fraction-division-v1",outside,target_is_directory=True)
        with self.assertRaises(ValueError): delete_media(self.config,"math-analysis",self.item["id"])

    def test_section_hint_is_forwarded_and_validated(self):
        self.item["topic_id"]="section-1.1";self.save()
        self.assertEqual(list_media(self.config,"math-analysis")["items"][0]["section"],"section-1.1")
        self.item["topic_id"]="bad section!";self.save()
        with self.assertRaises(ValueError): list_media(self.config,"math-analysis")

    def test_a_junction_media_root_is_refused(self):
        """A junction is not is_symlink(), so the media-root link check let one through."""
        from media import read_file
        alias=self.root/"output/media-alias";directory_junction(alias,self.media)
        with self.assertRaisesRegex(ValueError,"symlinks are not allowed"): read_file(alias,"catalog.json",1024)

    def test_a_junction_below_the_media_root_is_refused(self):
        """The per-component check must see a junction too, even one that stays inside the root."""
        from media import read_file
        directory_junction(self.media/"alias",self.video.parent)
        with self.assertRaisesRegex(ValueError,"symlinks are not allowed"): read_file(self.media,"alias/explanation.mp4",1024)
        self.assertEqual(read_file(self.media,"fraction-division-v1/explanation.mp4",1024),b"fixture-video")

    def test_delete_refuses_a_junctioned_media_folder(self):
        import shutil as _shutil
        from media import delete_media
        outside=self.root/"outside";outside.mkdir();(outside/"explanation.mp4").write_bytes(b"fixture-video")
        _shutil.rmtree(self.media/"fraction-division-v1")
        directory_junction(self.media/"fraction-division-v1",outside)
        with self.assertRaisesRegex(ValueError,"symlinks are not allowed"): delete_media(self.config,"math-analysis",self.item["id"])
        self.assertEqual((outside/"explanation.mp4").read_bytes(),b"fixture-video")

    def test_a_reparse_point_catalogue_is_refused_by_the_no_follow_open(self):
        """Defence in depth: with the component check passed (as by a swap right after it),
        the no-follow open still refuses a reparse point (ELOOP) before anything is read."""
        import errno
        inner=self.media/"inner";inner.mkdir()
        (self.media/"catalog.json").unlink();directory_junction(self.media/"catalog.json",inner)
        with patch("media._is_link",return_value=False), self.assertRaises((ValueError,OSError)) as caught: list_media(self.config,"math-analysis")
        if os.name=="nt": self.assertEqual(getattr(caught.exception,"errno",None),errno.ELOOP)

if __name__=="__main__":unittest.main()
