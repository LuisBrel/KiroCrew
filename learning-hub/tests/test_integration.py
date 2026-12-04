"""Real adapter integration against the bundled Learning Protocol.

Defaults to this app's own ``learning-protocol/``; LEARNING_PROTOCOL_TEST_ROOT
overrides it. The protocol's state store locks through its portable_fs helper
(fcntl.flock on POSIX, LockFileEx on Windows), so this runs on both.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
APP=Path(__file__).resolve().parents[1]
PROTOCOL=os.environ.get("LEARNING_PROTOCOL_TEST_ROOT") or (
    str(APP/"learning-protocol") if (APP/"learning-protocol/scripts/learning_hub.py").is_file() else "")
sys.path.insert(0,str(APP));sys.path.insert(0,str(APP/"backend"))
from service import load_hub,course_view
from server import dispatch
from configure import configure

@unittest.skipUnless(PROTOCOL,"requires the bundled Learning Protocol")
class AdapterIntegration(unittest.TestCase):
    def setUp(self):
        self.root=Path(PROTOCOL)
        (self.root/"output").mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=self.root/"output")
        self.addCleanup(self.tmp.cleanup)
        self.config=Path(self.tmp.name)/"app-config.json"
        configure(self.root,Path(self.tmp.name)/"learner","test-learner",self.config)
        self.hub,_=load_hub(self.config)

    def test_lone_surrogate_is_a_labelled_refusal_over_http(self):
        """A lone surrogate must not leak the codec's message to the caller.

        The real store encodes its state as UTF-8, so a payload carrying "\\ud800"
        raised UnicodeEncodeError and the signed proxy answered 400 with the raw
        "'utf-8' codec can't encode character ... surrogates not allowed" text.
        """
        import hashlib,hmac,json as j,threading,time
        from http.server import ThreadingHTTPServer
        from urllib.request import Request,urlopen
        from urllib.error import HTTPError
        from unittest.mock import patch
        from server import Handler
        start=dispatch(self.hub,"POST","/api/courses/math-analysis/resume",{})
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        base=f"http://127.0.0.1:{server.server_port}"
        def call(path,payload):
            body=j.dumps(payload).encode()
            stamp=str(int(time.time()))
            message=f"{stamp}:POST:{path}:{hashlib.sha256(body).hexdigest()}"
            signature=stamp+":"+hmac.new(b"fixture",message.encode(),hashlib.sha256).hexdigest()
            return urlopen(Request(base+path,data=body,method="POST",
                                   headers={"X-KiroCrew-Proxy":signature,"Content-Type":"application/json"}))
        path="/api/courses/math-analysis/checkpoint"
        with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":"fixture"}),\
             patch("server.load_hub",return_value=(self.hub,{})):
            with self.assertRaises(HTTPError) as caught:
                call(path,{"session_id":start["session_id"],"exact_next_action":"A\ud800B"})
            self.assertEqual(caught.exception.code,400)
            error=j.loads(caught.exception.read())["error"]
            self.assertNotIn("codec",error,"the raw codec message must not leak")
            self.assertIn("surrogate",error.lower())
            with call(path,{"session_id":start["session_id"],"exact_next_action":"Clean next action."}) as ok:
                self.assertIn("checkpoint",j.loads(ok.read()))

    def test_resume_attempt_confirmation_survives_reload_without_cross_course(self):
        self.hub.import_starting_point("math-analysis","P0.5.division","Practise fraction division independently.",{"P0.1":"Learner reported initial mastery; retention not checked"})
        start=dispatch(self.hub,"POST","/api/courses/math-analysis/resume",{"mode":"practice"})
        value=dispatch(self.hub,"POST","/api/courses/math-analysis/attempts",{"session_id":start["session_id"],"topic_id":"P0.5.division","learner_output":"3/4 divided by 2/5 = 15/8","result":"pass","stage":"independent-execution","support_used":[],"feedback":"Independent arithmetic check","confidence":4})
        aid=value["attempt"]["id"]
        dispatch(self.hub,"POST",f"/api/courses/math-analysis/attempts/{aid}/confirm",{})
        dispatch(self.hub,"POST","/api/courses/math-analysis/checkpoint",{"session_id":start["session_id"],"exact_next_action":"Explain the reciprocal without a hint","notes":"One independent example completed"})
        reloaded,_=load_hub(self.config)
        view=course_view(reloaded,"math-analysis")
        self.assertEqual(view["progress"]["next_action"],"Explain the reciprocal without a hint")
        self.assertTrue(view["progress"]["attempts"][0]["confirmed"])
        self.assertFalse(view["progress"]["evidence"][0]["mastery_certified"])
        self.assertEqual(course_view(reloaded,"german")["progress"]["attempts"],[])
        self.assertEqual(len(dispatch(reloaded,"GET","/api/courses",{})["courses"]),14)  # 12 source courses (incl. sql-databases, german-c1, spanish, research-methods) + 2 admitted curriculum families

    def test_selected_topic_does_not_resume_another_topic(self):
        first=dispatch(self.hub,"POST","/api/courses/math-analysis/resume",{})
        second=dispatch(self.hub,"POST","/api/courses/math-analysis/resume",{"topic_id":"P0.5.division"})
        self.assertNotEqual(first["session_id"],second["session_id"])
        self.assertEqual(course_view(self.hub,"math-analysis")["progress"]["active_topic_id"],"P0.5.division")
        with self.assertRaises(ValueError):dispatch(self.hub,"POST","/api/courses/german/resume",{"session_id":second["session_id"]})

    def test_expected_sources_are_missing_not_available(self):
        view=course_view(self.hub,"math-analysis")
        book=next(x for x in view["sources"] if x["id"]=="coursebook-2025")
        self.assertEqual(book["status"],"missing")
        self.assertGreater(len(view["artifacts"]),0)

    def test_configuration_rebind_refused(self):
        with self.assertRaises(ValueError):configure(self.root,Path(self.tmp.name)/"other","other",self.config)


def test_configure_cli_names_its_refusal_instead_of_a_traceback(tmp_path):
    """The owner-only setup tool must name the refusal, not dump a traceback.

    Observed: a missing protocol adapter (and the state-root, learner-id and
    existing-config refusals) escaped as raw ``ValueError`` tracebacks, so an
    operator saw a stack dump instead of the reason.
    """
    run=subprocess.run([sys.executable,str(APP/'configure.py'),
                        '--protocol-root',str(tmp_path),'--state-root',str(tmp_path/'output'/'x'),
                        '--learner-id','luis','--config',str(tmp_path/'cfg.json')],
                       cwd=str(APP),capture_output=True,text=True,timeout=60)
    assert run.returncode==1
    assert 'Learning Protocol course adapter is missing' in run.stderr
    assert 'Traceback' not in run.stderr
    assert not (tmp_path/'cfg.json').exists()


def test_configure_cli_names_a_broken_protocol_instead_of_a_traceback(tmp_path):
    """A corrupt/nil protocol store raises ``StateStoreError`` (a RuntimeError).

    The first traceback fix caught only ValueError/OSError/KeyError, so an
    unreadable protocol state -- exactly the case an operator needs explained --
    still dumped a stack trace.
    """
    from course_catalog import COURSES as catalog
    root = tmp_path / 'protocol'
    (root / 'scripts').mkdir(parents=True)
    (root / 'output').mkdir()
    (root / 'scripts' / 'learning_hub.py').write_text(
        "COURSES = %r\n"
        "class LearningHub:\n"
        "    courses = COURSES\n"
        "    def __init__(self, state): pass\n"
        "    def resume(self, course): return {'progress': {}}\n"
        "    def initialize(self, course, learner_id):\n"
        "        raise RuntimeError('CURRENT.json is unreadable; repair the protocol state')\n"
        "    def seed_starter_artifacts(self, course):\n"
        "        raise AssertionError('must not seed after a failed initialize')\n"
        % (tuple(catalog),), encoding='utf-8')
    run = subprocess.run([sys.executable, str(APP / 'configure.py'),
                          '--protocol-root', str(root), '--state-root', str(root / 'output' / 'learner'),
                          '--learner-id', 'luis', '--config', str(tmp_path / 'cfg.json')],
                         cwd=str(APP), capture_output=True, text=True, timeout=60)
    assert run.returncode == 1
    assert 'CURRENT.json is unreadable' in run.stderr
    assert 'Traceback' not in run.stderr
    assert not (tmp_path / 'cfg.json').exists()


if __name__=="__main__":unittest.main()
