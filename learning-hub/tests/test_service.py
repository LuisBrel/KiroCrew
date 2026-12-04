import hashlib
import hmac
import importlib.util
import sys
import unittest
import threading
import os
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from pathlib import Path
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
from server import verify_signature, dispatch, Handler
from service import call, course_id, ConfigurationError, load_hub
spec=importlib.util.spec_from_file_location("course_mcp",ROOT/"mcp/course.py")
mcp=importlib.util.module_from_spec(spec);spec.loader.exec_module(mcp)

class SecurityTests(unittest.TestCase):
    def test_proxy_signature_binds_body_target_and_freshness(self):
        body=b'{"result":"pass"}';secret="test-only";target="/api/courses/math-analysis/search?q=a%2Bb"
        signed=f"1000:POST:{target}:{hashlib.sha256(body).hexdigest()}"
        header="1000:"+hmac.new(secret.encode(),signed.encode(),hashlib.sha256).hexdigest()
        self.assertTrue(verify_signature(header,"POST",target,body,secret,now=1000))
        for method,url,data,key,now in [("GET",target,body,secret,1000),("POST",target+"x",body,secret,1000),("POST",target,b"{}",secret,1000),("POST",target,body,"",1000),("POST",target,body,secret,1061)]:
            self.assertFalse(verify_signature(header,method,url,data,key,now))

    def test_tutor_cannot_confirm_register_or_switch_course(self):
        hub=Mock()
        for tool,args in [("confirm_attempt",{}),("register_source",{}),("resume_learning",{"course_id":"german"}),("read_course_source",{"source_id":"x","path":"/etc/passwd"})]:
            with self.assertRaises(ValueError):mcp.invoke(hub,"math-analysis",tool,args)
        self.assertEqual(hub.mock_calls,[])
        mcp.invoke(hub,"math-analysis","resume_learning",{})
        hub.resume.assert_called_once_with("math-analysis")

    def test_invalid_course_and_route_do_not_dispatch(self):
        hub=Mock()
        for target in ["/api/courses/../resume","/api/courses/%2e%2e/resume","/api/courses/math-analysis/register-source"]:
            with self.assertRaises((KeyError,ValueError)):dispatch(hub,"POST",target,{})
        self.assertEqual(hub.mock_calls,[])

    def test_degree_overview_absence_is_a_labelled_configuration_refusal(self):
        """A catalog without a degree must not look like a missing route.

        Observed: /api/degree indexed hub.catalog()["degree"] unguarded, so the
        KeyError mapped to the generic 404 "Course record or route not found",
        which told the reader nothing about what to fix.
        """
        hub=Mock(); hub.catalog.return_value={"courses":[]}
        with self.assertRaises(ConfigurationError) as raised: dispatch(hub,"GET","/api/degree",{})
        self.assertIn("degree overview",str(raised.exception))
        hub.catalog.return_value={"degree":{"semesters":[{"name":"S1","modules":[{"code":"A"}]},"not a dict"]}}
        out=dispatch(hub,"GET","/api/degree",{})
        self.assertEqual(out["semesters"],[{"name":"S1","modules":[{"code":"A"}],"courses":[{"code":"A"}]}])

    def test_malformed_protocol_records_degrade_instead_of_misleading(self):
        """Owner-editable protocol data must not raise a misleading 404/503.

        Observed: course_view indexed protocol structures directly, so a source
        entry without "path", a session that is not a list, or a topic without
        "id" surfaced as "Course record or route not found" (404) or a generic
        503 instead of a skipped row or a labelled refusal.
        """
        import service
        hub=Mock()
        hub.resume.return_value={"progress":{"sessions":{"not":"a list"},"topics":{"P0.1":"not a dict"},
                                            "exact_next_action":"Next action",
                                            "active_topic_id":["not","a","string"]},
            "curriculum":{"sources":{"bad":"not a dict","good":{"path":123}}},
            "reviews":{"items":["not a dict"]},"misconceptions":{"items":None},
            "projects":{"items":[{"id":"no-spec"},{"id":"lesson","spec":{"kind":"lesson"}}]}}
        hub.catalog.return_value={"courses":[{"id":"math-analysis",
            "topics":[{"id":"P0.1"},"not a dict"],"source_roles":[{"title":"no id"},{"id":"r1","title":"Role"}]}]}
        with patch.object(service,"_ledger_course_metrics",return_value={"topics":{}}), \
             patch.object(service.study_timer,"read_timer",return_value=None), \
             patch.object(service.study_timer,"legacy_classification",return_value={}):
            view=service.course_view(hub,"math-analysis")
        self.assertEqual(view["sessions"],[])
        self.assertEqual([s["id"] for s in view["sources"]],["good","r1"])
        self.assertEqual(view["artifacts"],[{"kind":"lesson","id":"lesson","content_review":"unreviewed"}])
        self.assertEqual(view["progress"]["reported_mastery"],[])
        self.assertIn("P0.1",view["topics"])
        # A non-string active topic must degrade to "unknown", not crash the view.
        self.assertIsNone(view["progress"]["confidence"])
        self.assertIsNone(view["progress"]["current_topic"])

    def test_courses_list_route_dispatches_with_the_study_contract_it_reads(self):
        """The catalogue LIST route must not 404.

        Observed: ``course_view`` shadowed its course-level ``study`` roll-up
        with a per-topic dict, so ``/api/courses`` read
        ``view['study']['this_week_minutes']`` from a topic and raised KeyError
        -- which the handler reports as 404 "Course record or route not found",
        breaking the whole app load. Every course row must carry the six study
        keys the list route indexes.
        """
        import service
        hub=Mock()
        hub.resume.return_value={"progress":{},"curriculum":{},"reviews":{"items":[]},
                                 "misconceptions":{"items":[]},"projects":{"items":[]}}
        hub.catalog.return_value={"courses":[{"id":"math-analysis","title":"Mathematics: Analysis",
                                              "topics":[{"id":"P0.1","title":"Fractions"}]}]}
        with patch.object(service,"_ledger_course_metrics",return_value={"topics":{}}), \
             patch.object(service.study_timer,"read_timer",return_value=None), \
             patch.object(service.study_timer,"legacy_classification",return_value={}):
            out=dispatch(hub,"GET","/api/courses",{})
        rows=out["courses"]
        self.assertEqual([r["id"] for r in rows],["math-analysis"])
        for key in ("all_time_minutes","this_week_minutes","last_studied_at",
                    "completed_focus_sessions","unverified_open_sessions","reviews_overdue"):
            self.assertIn(key,rows[0]["study"])

    def test_non_list_container_items_still_render(self):
        """A block's ``items`` can be a truthy non-list in an edited record.

        ``block.get('items') or []`` kept the int and iterating it raised
        TypeError, which the route reported as a misleading client-side 400.
        """
        import service
        hub=Mock()
        hub.resume.return_value={"progress":{}, "curriculum":{},
            "reviews":{"items":12345},"misconceptions":{"items":12345},"projects":{"items":12345}}
        hub.catalog.return_value={"courses":[{"id":"math-analysis","topics":[],"source_roles":[]}]}
        with patch.object(service,"_ledger_course_metrics",return_value={"topics":{}}), \
             patch.object(service.study_timer,"read_timer",return_value=None), \
             patch.object(service.study_timer,"legacy_classification",return_value={}):
            view=service.course_view(hub,"math-analysis")
        self.assertEqual(view["artifacts"],[])
        self.assertEqual(view["progress"]["review_topics"],[])
        self.assertEqual(view["progress"]["struggles"],[])

    def test_session_with_a_non_iterable_checkpoints_still_renders(self):
        """A session row's ``checkpoints`` can be a non-list in an edited record.

        ``for c in (session.get('checkpoints') or [])`` iterated the raw value, so
        an int raised "TypeError: 'int' object is not iterable" and the course view
        came back as a misleading client-side 400.
        """
        import service
        hub=Mock()
        hub.resume.return_value={"progress":{"sessions":[{"id":"s1","started_at":"2026-09-01T00:00:00Z",
                                                            "checkpoints":12345}],"topics":{},
                                              "attempts":12345},
            "curriculum":{},"reviews":{"items":[]},"misconceptions":{"items":[]},"projects":{"items":[]}}
        hub.catalog.return_value={"courses":[{"id":"math-analysis","topics":[],"source_roles":[]}]}
        with patch.object(service,"_ledger_course_metrics",return_value={"topics":{}}), \
             patch.object(service.study_timer,"read_timer",return_value=None), \
             patch.object(service.study_timer,"legacy_classification",return_value={}):
            view=service.course_view(hub,"math-analysis")
        self.assertIsNone(view["checkpoint"]["exact_next_action"])

    def test_source_reads_are_bound_to_course_and_identifier(self):
        hub=Mock()
        dispatch(hub,"GET","/api/courses/math-analysis/sources/book?page=2&offset=5",{})
        hub.read_source.assert_called_once_with("math-analysis","book",page=2,offset=5,limit=4000)
        with self.assertRaises(ValueError):dispatch(hub,"GET","/api/courses/math-analysis/sources/book?path=/etc/passwd",{})

    def test_confirmation_has_no_override(self):
        hub=Mock()
        with self.assertRaises(ValueError):dispatch(hub,"POST","/api/courses/math-analysis/attempts/a/confirm",{"result":"pass"})
        hub.confirm_attempt.assert_not_called()
        dispatch(hub,"POST","/api/courses/math-analysis/attempts/a/confirm",{})
        hub.confirm_attempt.assert_called_once_with("math-analysis",attempt_id="a")

    def test_actual_http_server_rejects_unsigned_and_accepts_signed(self):
        fake=Mock();fake.catalog.return_value={"courses":[]}
        secret="test-proxy-secret"
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":secret}),patch("server.load_hub",return_value=(fake,{})):
                url=f"http://127.0.0.1:{server.server_port}/api/courses"
                with self.assertRaises(HTTPError) as denied:urlopen(url,timeout=3)
                self.assertEqual(denied.exception.code,401)
                import time
                stamp=str(int(time.time()))
                signed=f"{stamp}:GET:/api/courses:{hashlib.sha256(b'').hexdigest()}"
                signature=stamp+":"+hmac.new(secret.encode(),signed.encode(),hashlib.sha256).hexdigest()
                request=Request(url,headers={"X-KiroCrew-Proxy":signature})
                with urlopen(request,timeout=3) as response:self.assertEqual(response.status,200)
                fake.catalog.assert_called_once()
        finally:
            server.shutdown();server.server_close();worker.join(timeout=3)

    def test_actual_http_server_labels_a_malformed_body_instead_of_leaking_json(self):
        """A signed request whose body is not JSON leaked json.loads' own message.

        The body is parsed before dispatch, so a body such as "{not json" reached
        the caller as the 400 text "Expecting property name enclosed in double
        quotes...". It is now a labelled refusal with no parser text.
        """
        secret="test-proxy-secret"
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            with patch.dict(os.environ,{"KIROCREW_PROXY_SECRET":secret}),patch("server.load_hub",return_value=(Mock(),{})):
                import time
                body=b"{not json"
                stamp=str(int(time.time()))
                signed=f"{stamp}:POST:/api/study/prefs:{hashlib.sha256(body).hexdigest()}"
                signature=stamp+":"+hmac.new(secret.encode(),signed.encode(),hashlib.sha256).hexdigest()
                request=Request(f"http://127.0.0.1:{server.server_port}/api/study/prefs",data=body,
                                headers={"X-KiroCrew-Proxy":signature,"Content-Type":"application/json"})
                with self.assertRaises(HTTPError) as caught:urlopen(request,timeout=3)
                self.assertEqual(caught.exception.code,400)
                text=caught.exception.read().decode()
                self.assertIn("not valid JSON",text)
                self.assertNotIn("Expecting",text)
        finally:
            server.shutdown();server.server_close();worker.join(timeout=3)

    def test_tool_list_has_only_course_operations(self):
        self.assertEqual({x["name"] for x in mcp.TOOLS},set(mcp.OPERATIONS))
        self.assertNotIn("confirm_attempt",mcp.OPERATIONS.values())
        with self.assertRaises(ValueError):mcp.invoke(Mock(),"math-analysis","record_attempt",{"session_id":"s","topic_id":"P0.5","learner_output":"x","result":"pass","support_used":False})

    def test_course_view_handles_uninitialized_course_gracefully(self):
        from service import course_view
        fake = Mock()
        fake.catalog.return_value = {"courses": [{"id": "oop-functional-python", "title": "OOP & Functional Python", "topics": []}]}
        fake.resume.side_effect = ValueError("Course is not initialized")
        view = course_view(fake, "oop-functional-python")
        self.assertEqual(view["course"]["id"], "oop-functional-python")
        self.assertEqual(view["sessions"], [])

if __name__=="__main__":unittest.main()


def test_tutor_study_section_overview_is_bounded(monkeypatch):
    import json
    import service

    section = {"course_id": "math-analysis", "section_id": "s-1-1",
               "section": {"title": "Sequences", "content_lines": ["Grounded definition " * 8] * 150},
               "method_cards": [{"title": "A method"}]}
    monkeypatch.setattr(service, "course_study_section", lambda course, section_id: section)
    assert mcp.invoke(None, "math-analysis", "get_study_section", {"section_id": "s-1-1"}) == section
    overview = mcp.invoke(None, "math-analysis", "get_study_section", {"section_id": "s-1-1", "view": "overview"})
    assert overview["section"]["title"] == "Sequences"
    assert overview["section"]["content_lines"] == section["section"]["content_lines"][:len(overview["section"]["content_lines"])]
    assert len(json.dumps(overview)) < 5300
    assert overview["full_view_available"]


def test_delete_tutor_session_archives_and_hides_from_course_view(tmp_path):
    import sys
    from pathlib import Path
    scripts_dir = str(Path(__file__).resolve().parents[1] / "learning-protocol" / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from learning_hub import LearningHub
    from server import dispatch
    from service import course_view

    hub = LearningHub(tmp_path)
    hub.initialize("math-analysis", "learner-1")
    topic_id = hub.courses["math-analysis"]["topics"][0]["id"]
    started = hub.start_session("math-analysis", topic_id, "Test conversation")
    sid = started["session"]["id"]

    assert [s["id"] for s in course_view(hub, "math-analysis")["sessions"]] == [sid]

    result = dispatch(hub, "POST", f"/courses/math-analysis/sessions/{sid}/delete", {})
    assert result["status"] == "archived"
    assert result["session"]["archived_at"]
    assert course_view(hub, "math-analysis")["sessions"] == []

    again = dispatch(hub, "POST", f"/courses/math-analysis/sessions/{sid}/delete", {})
    assert again["status"] == "already-archived"
