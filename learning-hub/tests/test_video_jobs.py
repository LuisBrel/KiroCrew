import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).parents[1]/"backend"))
from service import media_job,ConfigurationError
from test_service import mcp

class VideoJobTests(unittest.TestCase):
 def test_fixed_worker_dispatch_and_course_binding(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/"scripts").mkdir()
   (root/"scripts/learning_media_jobs.py").write_text('def create_job(config, course_id, artifact_id): return {"job_id":"job-test","course_id":course_id,"status":"running","artifact_id":artifact_id}\ndef job_status(config, course_id, job_id): return {"job_id":job_id,"course_id":course_id,"status":"completed"}\n')
   config={"protocol_root":str(root)}
   result=media_job(config,"german","create","artifact-123")
   self.assertEqual(result["course_id"],"german")
   self.assertEqual(media_job(config,"german","status","job-test")["status"],"completed")
   for cid,identifier in [("foreign","job-test"),("german","../secret")]:
    with self.assertRaises(ValueError): media_job(config,cid,"status",identifier)
 def test_missing_worker_is_honest(self):
  with tempfile.TemporaryDirectory() as root:
   with self.assertRaises(ConfigurationError):media_job({"protocol_root":root},"python","create","artifact-123")
 def test_http_job_routes_require_signature_and_reject_overrides(self):
  import hashlib,hmac,threading,time,os
  from http.server import ThreadingHTTPServer
  from urllib.request import Request,urlopen
  from urllib.error import HTTPError
  from server import Handler
  server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
  threading.Thread(target=server.serve_forever,daemon=True).start()
  self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
  prefix=f"http://127.0.0.1:{server.server_port}"
  def request(target,payload=None,signed=True):
   method="GET" if payload is None else "POST";body=b"" if payload is None else json.dumps(payload).encode()
   headers={"Content-Type":"application/json"}
   if signed:
    stamp=str(int(time.time()));message=f"{stamp}:{method}:{target}:{hashlib.sha256(body).hexdigest()}"
    headers["X-KiroCrew-Proxy"]=stamp+":"+hmac.new(b"fixture",message.encode(),hashlib.sha256).hexdigest()
   return urlopen(Request(prefix+target,data=body if payload is not None else None,headers=headers,method=method))
  config={"protocol_root":"owner-selected"};result={"job_id":"job-one","course_id":"python","status":"running"}
  with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),patch("server.load_hub",return_value=(object(),config)),patch("server.media_job",return_value=result) as worker:
   target="/api/courses/python/video-jobs"
   with self.assertRaises(HTTPError) as denied:request(target,{"artifact_id":"artifact-one"},signed=False)
   self.assertEqual(denied.exception.code,401);worker.assert_not_called()
   with request(target,{"artifact_id":"artifact-one"}) as response:self.assertEqual(json.loads(response.read()),result)
   worker.assert_called_once_with(config,"python","create","artifact-one")
   with self.assertRaises(HTTPError) as invalid:request(target,{"artifact_id":"artifact-one","course_id":"german"})
   self.assertEqual(invalid.exception.code,400)
   with request(target+"/job-one") as response:self.assertEqual(response.status,200)
   self.assertEqual(worker.call_args.args,(config,"python","status","job-one"))
 def test_video_catalog_tool_has_no_course_or_path_arguments(self):
  with patch.object(mcp,"list_media",return_value={"items":[]}) as catalog:
   self.assertEqual(mcp.invoke(Mock(),"german","list_course_videos",{},config={"owner":"configured"}),{"items":[]})
   catalog.assert_called_once_with({"owner":"configured"},"german")
   for payload in ({"course_id":"python"},{"path":"/etc/passwd"},{"limit":20}):
    with self.assertRaises(ValueError):mcp.invoke(Mock(),"german","list_course_videos",payload,config={})
   self.assertEqual(catalog.call_count,1)
 def test_mcp_has_no_course_voice_or_path_override(self):
  with patch.object(mcp,"media_job",return_value={"status":"running"}) as dispatch:
   mcp.invoke(Mock(),"python","request_video",{"artifact_id":"artifact-123"},config={"owner":"configured"})
   dispatch.assert_called_once_with({"owner":"configured"},"python","create","artifact-123")
   for payload in ({"artifact_id":"artifact-123","course_id":"german"},{"artifact_id":"artifact-123","voice":"cloud"},{"artifact_id":"artifact-123","path":"/etc/passwd"}):
    with self.assertRaises(ValueError):mcp.invoke(Mock(),"python","request_video",payload,config={})

if __name__=="__main__":unittest.main()
