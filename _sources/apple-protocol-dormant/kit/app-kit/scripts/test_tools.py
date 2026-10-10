"""Portable utility tests. Synthetic fixtures are not real release attestations or native test evidence."""
from __future__ import annotations
import copy,json,os,platform,subprocess,sys,tempfile,unittest
from datetime import date,timedelta
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch
import bootstrap_repo,check_sources,install_client_skills,inspect_repo,kitlib,release_preflight,route_task,run_checks,task_loop
from unit_economics import model
import mcp_pin


def _can_symlink() -> bool:
    """True when this host lets an unprivileged process create a symlink."""
    with tempfile.TemporaryDirectory() as probe_dir:
        try:
            os.symlink(probe_dir, os.path.join(probe_dir, "probe"), target_is_directory=True)
        except (OSError, NotImplementedError):
            return False
    return True


NEEDS_SYMLINK = unittest.skipUnless(
    _can_symlink(),
    "needs symlink creation privilege (Windows raises WinError 1314 without Developer Mode or admin)")
ROOT=kitlib.KIT_ROOT
TODAY=date.today()

def put(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data) if isinstance(data,(dict,list)) else data)
    return path

class EconomicsTests(unittest.TestCase):
    def test_gross_spend_and_fee_scenarios(self):
        x=model(D('39.99'),100,D('.20'),D('.15'),D(0),D(0),D(0),D(0),D(0))
        self.assertEqual(x['customer_spend'],'3999.00');self.assertEqual(x['contribution_per_buyer'],'28.33')
        y=model(D('39.99'),100,D('.20'),D('.30'),D(0),D(0),D(0),D(0),D(0))
        self.assertEqual(y['contribution_per_buyer'],'23.33')
    def test_costs_can_exceed_revenue(self):
        self.assertEqual(model(D(10),100,D(0),D(0),D(0),D(0),D(0),D(20),D(0))['after_modeled_fixed_costs'],'-1000.00')
    def test_invalid_numbers_rejected(self):
        for price,fee in [(D('NaN'),D('.15')),(D('-1'),D('.15')),(D('1'),D('1.1'))]:
            with self.subTest(price=price,fee=fee),self.assertRaises(ValueError):model(price,1,D(0),fee,D(0),D(0),D(0),D(0),D(0))

class PathAndSourceTests(unittest.TestCase):
    def test_valid_relative_file(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=put(root/'a/b.txt','ok');self.assertEqual(kitlib.within(root,'a/b.txt'),p.resolve())
    def test_traversal_and_absolute_paths_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            for rel in ['../outside','/tmp/out','a/../../out','']:
                with self.subTest(rel=rel),self.assertRaises(ValueError):kitlib.within(Path(d),rel)
    @NEEDS_SYMLINK
    def test_symlink_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'real.txt','ok');(root/'alias.txt').symlink_to('real.txt')
            with self.assertRaises(ValueError):kitlib.within(root,'alias.txt')
    def test_tree_hash_changes_for_code_not_local_logs(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'code.swift','a');h=kitlib.tree_digest(root);put(root/'.local/log','note')
            self.assertEqual(h,kitlib.tree_digest(root));put(root/'code.swift','b');self.assertNotEqual(h,kitlib.tree_digest(root))
    def test_unreviewed_source_is_not_fresh(self):
        s={'A':{'verification':'index_only','last_semantic_review':TODAY.isoformat(),'review_interval_days':7}}
        self.assertTrue(kitlib.source_problems(s,['A'],TODAY))
    def test_future_and_stale_source_rejected(self):
        for delta in [-1,8]:
            s={'A':{'verification':'page_read','last_semantic_review':(TODAY-timedelta(days=delta)).isoformat(),'review_interval_days':7}}
            self.assertTrue(kitlib.source_problems(s,['A'],TODAY))
    def test_release_window_stricter_than_routine_window(self):
        s={'A':{'verification':'page_read','last_semantic_review':(TODAY-timedelta(days=3)).isoformat(),'review_interval_days':7}}
        self.assertEqual(kitlib.source_problems(s,['A'],TODAY),[]);self.assertTrue(kitlib.source_problems(s,['A'],TODAY,release=True))
    def test_source_url_allowlist_rejects_local_and_credentials(self):
        for url in ['http://developer.apple.com','https://127.0.0.1','https://evil.example','https://user:pass@developer.apple.com/a','https://developer.apple.com:4433/a']:
            with self.subTest(url=url),self.assertRaises(ValueError):check_sources.allowed(url)
        self.assertEqual(check_sources.allowed('https://developer.apple.com/a'),'https://developer.apple.com/a')
    def test_observation_error_never_updates_review(self):
        s={'id':'A','url':'https://127.0.0.1'};r=check_sources.observe(s)
        self.assertEqual(r['status'],'fetch_error');self.assertFalse(r['semantic_review_updated']);self.assertEqual(s,{'id':'A','url':'https://127.0.0.1'})
    def test_html_text_omits_scripts(self):
        p=check_sources.Text();p.feed('<p>requirement</p><script>secret()</script><nav>links</nav><p>rule</p>')
        self.assertEqual(' '.join(p.data),'requirement rule')
    def test_task_routing_adds_payment_safety(self):
        names={s['name'] for s in route_task.route('StoreKit purchase restore payment')['skills']}
        self.assertIn('storekit-commerce',names)
    def test_unknown_task_has_safe_fallback(self):
        self.assertEqual(route_task.route('zyxqv')['primary'],'agent-orchestration')

class SourceObservationTests(unittest.TestCase):
    def response(self,body):
        from unittest.mock import MagicMock
        r=MagicMock();r.url='https://developer.apple.com/example';r.status=200
        r.headers={'Content-Type':'text/plain'};r.read.return_value=body.encode();r.__enter__.return_value=r
        opener=MagicMock();opener.open.return_value=r;return opener
    def test_first_fetch_is_unbaselined_not_semantically_approved(self):
        s={'id':'A','url':'https://developer.apple.com/example'}
        with patch('check_sources.build_opener',return_value=self.response('policy text '*60)):
            out=check_sources.observe(s)
        self.assertEqual(out['status'],'unbaselined');self.assertFalse(out['semantic_review_updated']);self.assertNotIn('last_semantic_review',s)
    def test_matching_and_changed_hashes_are_distinguished(self):
        text='rule text '*60
        with patch('check_sources.build_opener',return_value=self.response(text)):
            first=check_sources.observe({'id':'A','url':'https://developer.apple.com/example'})
        with patch('check_sources.build_opener',return_value=self.response(text)):
            same=check_sources.observe({'id':'A','url':'https://developer.apple.com/example','baseline_sha256':first['sha256']})
        self.assertEqual(same['status'],'same_hash')
        with patch('check_sources.build_opener',return_value=self.response('changed text '*60)):
            changed=check_sources.observe({'id':'A','url':'https://developer.apple.com/example','baseline_sha256':first['sha256']})
        self.assertEqual(changed['status'],'changed');self.assertFalse(changed['semantic_review_updated'])
    def test_thin_response_remains_unresolved(self):
        with patch('check_sources.build_opener',return_value=self.response('JS shell')):
            out=check_sources.observe({'id':'A','url':'https://developer.apple.com/example'})
        self.assertEqual(out['status'],'unreadable_or_thin')
    def test_redirect_to_untrusted_host_is_rejected(self):
        with self.assertRaises(ValueError):check_sources.SafeRedirect().redirect_request(None,None,302,'',{},'https://127.0.0.1/internal')

class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();self.source=self.root/'source'
        put(self.source/'.agents/registry.json',{'skills':[{'name':'sample','path':'.agents/skills/sample/SKILL.md'}]})
        put(self.source/'.agents/skills/sample/SKILL.md','skill');put(self.source/'AGENTS.md','canonical')
    def tearDown(self):self.tmp.cleanup()
    def test_new_preview_has_no_writes(self):
        target=self.root/'new';bootstrap_repo.plan('new',target,self.source);self.assertFalse(target.exists())
    def test_new_apply_copies_without_git(self):
        target=self.root/'new';bootstrap_repo.apply_plan(bootstrap_repo.plan('new',target,self.source))
        self.assertEqual((target/'AGENTS.md').read_text(),'canonical');self.assertFalse((target/'.git').exists())
    def test_new_nonempty_refused(self):
        target=self.root/'new';put(target/'keep','original')
        with self.assertRaises(ValueError):bootstrap_repo.plan('new',target,self.source)
        self.assertEqual((target/'keep').read_text(),'original')
    def test_source_or_child_target_refused(self):
        for target in [self.source,self.source/'child']:
            with self.assertRaises(ValueError):bootstrap_repo.plan('new',target,self.source)
    @NEEDS_SYMLINK
    def test_attach_preserves_agent_and_app(self):
        target=self.root/'existing';put(target/'AGENTS.md','owner rules');put(target/'App.swift','original')
        p=bootstrap_repo.plan('attach',target,self.source);self.assertTrue(p['existing_agents_requires_merge']);bootstrap_repo.apply_plan(p)
        self.assertEqual((target/'AGENTS.md').read_text(),'owner rules');self.assertEqual((target/'App.swift').read_text(),'original')
        self.assertTrue((target/'APPLE_KIT_BOOTSTRAP.md').exists());self.assertEqual((target/'.agents/skills/sample/SKILL.md').read_text(),'skill')
    def test_attach_conflict_leaves_no_partial_kit(self):
        target=self.root/'existing';put(target/'.agents/skills/sample/SKILL.md','other')
        with self.assertRaises(ValueError):bootstrap_repo.plan('attach',target,self.source)
        self.assertFalse((target/'.apple-kit').exists())
    def test_apply_revalidates_preview(self):
        target=self.root/'new';p=bootstrap_repo.plan('new',target,self.source);put(target/'new-work','keep')
        with self.assertRaises(ValueError):bootstrap_repo.apply_plan(p)
    @NEEDS_SYMLINK
    def test_symlink_target_refused(self):
        (self.root/'link').symlink_to(self.source,target_is_directory=True)
        with self.assertRaises(ValueError):bootstrap_repo.plan('attach',self.root/'link',self.source)
    @NEEDS_SYMLINK
    def test_repeated_attach_refused(self):
        target=self.root/'existing';target.mkdir();bootstrap_repo.apply_plan(bootstrap_repo.plan('attach',target,self.source))
        with self.assertRaises(ValueError):bootstrap_repo.plan('attach',target,self.source)
    @NEEDS_SYMLINK
    def test_claude_links_preview_apply_and_idempotence(self):
        out=install_client_skills.install('claude',self.source,kit=self.source)
        self.assertEqual(len(out['links']),1);self.assertFalse((self.source/'.claude').exists())
        install_client_skills.install('claude',self.source,apply=True,kit=self.source)
        self.assertEqual(install_client_skills.install('claude',self.source,apply=True,kit=self.source)['links'],[])
    def test_inspect_does_not_run_build(self):
        target=self.root/'inspect';put(target/'Package.swift','this would not compile');put(target/'AGENTS.md','rules')
        out=inspect_repo.inspect(target);self.assertEqual(out['project_candidates'],['Package.swift']);self.assertFalse(out['code_trust_reviewed'])
    def test_remote_credentials_redacted(self):
        target=self.root/'git';target.mkdir();subprocess.run(['git','init','-q',str(target)],check=True)
        subprocess.run(['git','-C',str(target),'remote','add','origin','https://user:FAKE_PASSWORD@example.com/o/r.git?token=SECRET'],check=True)
        value=inspect_repo.inspect(target)['origin_redacted'];self.assertEqual(value,'https://example.com/o/r.git')

class RunnerTests(unittest.TestCase):
    def test_native_refuses_nonmac(self):
        with patch('run_checks.platform.system',return_value='Linux'),self.assertRaises(ValueError):run_checks.plan('simulator-build',ROOT)
    def test_native_plan_uses_no_validation_bypass(self):
        with tempfile.TemporaryDirectory() as d,patch('run_checks.platform.system',return_value='Darwin'):
            root=Path(d).resolve();(root/'App.xcodeproj').mkdir()
            command,cwd=run_checks.plan('simulator-test',root,'App.xcodeproj','App','00000000-0000-0000-0000-000000000001')
            self.assertIn('-resultBundlePath',command);self.assertNotIn('-skipMacroValidation',command);self.assertEqual(cwd,root)
    def test_native_plan_rejects_invalid_destination(self):
        with tempfile.TemporaryDirectory() as d,patch('run_checks.platform.system',return_value='Darwin'):
            root=Path(d).resolve();(root/'App.xcodeproj').mkdir()
            with self.assertRaises(ValueError):run_checks.plan('simulator-test',root,'App.xcodeproj','App','guessed')
    def test_execute_records_failure_and_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            self.assertEqual(run_checks.execute([sys.executable,'-c','raise SystemExit(3)'],root,root/'fail.log',5)['exit_code'],3)
            r=run_checks.execute([sys.executable,'-c','import time;time.sleep(3)'],root,root/'timeout.log',.05)
            self.assertTrue(r['timed_out']);self.assertEqual(r['exit_code'],124)
    def test_receipt_binds_log_and_tree(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'a','data')
            with patch('run_checks.plan',return_value=([sys.executable,'-c','print("synthetic runner test")'],root)):
                path,r=run_checks.run('kit',root,timeout=5)
            self.assertEqual(r['status'],'passed');self.assertTrue(path.exists());self.assertEqual(r['log_sha256'],kitlib.sha(root/r['log_path']))
    def test_runner_blocks_source_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'a','data')
            with patch('run_checks.plan',return_value=([sys.executable,'-c','from pathlib import Path;Path("a").write_text("changed")'],root)):
                path,r=run_checks.run('kit',root,timeout=5)
            self.assertEqual(r['status'],'blocked_source_tree_changed')

class McpPinTests(unittest.TestCase):
    """R14: the XcodeBuildMCP wrapper starts only when version, binary hash and profile are pinned."""
    PROFILE='schemaVersion: 1\nsentryDisabled: true\nenabledWorkflows:\n  - simulator\n'
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();base=Path(self.tmp.name).resolve()
        self.kit=base/'kit';self.repo=base/'repo';self.repo.mkdir()
        self.raw(self.kit/mcp_pin.PROFILE,self.PROFILE);self.binary=put(base/'bin/xcodebuildmcp','#!/bin/sh\necho 2.7.0\n')
        self.lock={'xcodebuildmcp':{'version':'2.7.0','installed_binary_sha256':mcp_pin.file_sha(self.binary),
                                     'project_config_sha256':mcp_pin.profile_sha(self.kit/mcp_pin.PROFILE)}}
    def tearDown(self):self.tmp.cleanup()
    @staticmethod
    def raw(path,text):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(text.encode())  # no newline translation
    def problems(self,version='xcodebuildmcp 2.7.0'):return mcp_pin.evaluate(self.lock,self.kit,self.repo,self.binary,version)[0]
    def pin_repo(self,text=None):self.raw(self.repo/mcp_pin.PROFILE,self.PROFILE if text is None else text)
    def test_all_pins_hold(self):self.pin_repo();self.assertEqual(self.problems(),[])
    def test_crlf_checkout_of_the_profile_still_matches(self):self.pin_repo(self.PROFILE.replace('\n','\r\n'));self.assertEqual(self.problems(),[])
    def test_unrecorded_binary_hash_fails_closed_and_names_the_value(self):
        self.pin_repo();self.lock['xcodebuildmcp']['installed_binary_sha256']=None
        found=self.problems();self.assertEqual(len(found),1);self.assertIn(mcp_pin.file_sha(self.binary),found[0])
    def test_other_binary_refused(self):
        self.pin_repo();self.binary.write_text('#!/bin/sh\necho 2.7.0 # swapped\n');self.assertTrue(self.problems())
    def test_wrong_or_silent_version_refused(self):
        self.pin_repo();self.assertTrue(self.problems('xcodebuildmcp 2.7.1'));self.assertTrue(self.problems(None))
    def test_repo_without_profile_refused(self):self.assertTrue(any('upstream defaults' in p for p in self.problems()))
    def test_repo_with_other_profile_refused(self):
        self.pin_repo(self.PROFILE.replace('- simulator','- simulator\n  - device'));self.assertTrue(self.problems())
    def test_kit_profile_drift_from_lock_refused(self):
        self.pin_repo();self.raw(self.kit/mcp_pin.PROFILE,'schemaVersion: 1\nsentryDisabled: false\n');self.assertTrue(self.problems())
    def test_shipped_lock_pins_the_shipped_profile(self):
        lock=kitlib.load(ROOT/'config/toolchain-lock.json')['xcodebuildmcp']
        self.assertEqual(lock['project_config_sha256'],mcp_pin.profile_sha(ROOT/mcp_pin.PROFILE))
        self.assertIn('installed_binary_sha256',lock)
    def test_version_probe_is_bounded(self):
        self.assertIn('Python',mcp_pin.read_version(Path(sys.executable)))
        with patch('mcp_pin.subprocess.run',side_effect=subprocess.TimeoutExpired('x',1)):self.assertIsNone(mcp_pin.read_version(self.binary))

class LoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();put(self.root/'App.swift','start');self.counter=0
    def tearDown(self):self.tmp.cleanup()
    def begin(self,budget=3):return task_loop.init(self.root,'TASK','Implement small change',['App.swift'],['core'],max_attempts=budget)
    def receipt(self,passed=True,code=None,text='synthetic test fixture'):
        self.counter+=1;log=put(self.root/f'.local/evidence/{self.counter}.log',text)
        h=kitlib.tree_digest(self.root);r={'receipt_id':str(self.counter),'repo_root':str(self.root),'profile':'core','tree_sha256_before':h,'tree_sha256_after':h,'tree_unchanged':True,'started_at':kitlib.now(),'log_path':str(log.relative_to(self.root)),'log_sha256':kitlib.sha(log),'exit_code':0 if passed else code or 1,'status':'passed' if passed else 'failed'}
        path=put(self.root/f'.local/evidence/{self.counter}.json',r);return str(path.relative_to(self.root))
    def test_success_means_review_not_release(self):
        self.begin();put(self.root/'App.swift','change');r=task_loop.record(self.root,'TASK',[self.receipt()],'changed and checked')
        self.assertEqual(r['state'],'ready_for_review');self.assertEqual(r['approval'],'independent_review_required')
    def test_scope_escape_blocks(self):
        self.begin();put(self.root/'Other.swift','unapproved');r=task_loop.record(self.root,'TASK',[self.receipt()],'oops')
        self.assertEqual(r['state'],'blocked_scope')
    def test_stale_receipt_refused(self):
        self.begin();r=self.receipt();put(self.root/'App.swift','later')
        with self.assertRaises(ValueError):task_loop.record(self.root,'TASK',[r],'stale')
    def test_modified_log_refused(self):
        self.begin();r=self.receipt();put(self.root/'.local/evidence/1.log','tampered')
        with self.assertRaises(ValueError):task_loop.record(self.root,'TASK',[r],'tampered')
    def test_repeated_failure_stops(self):
        self.begin();r=task_loop.record(self.root,'TASK',[self.receipt(False)],'attempt one');self.assertEqual(r['state'],'active')
        r=task_loop.record(self.root,'TASK',[self.receipt(False)],'attempt two');self.assertEqual(r['state'],'blocked_repeated_failure')
    def test_same_failure_in_fresh_logs_stops(self):
        # Real runs never write identical logs: the clock, the run id and the durations move.
        self.begin()
        log='{t} run {i}\n/srv/build/App/App.swift:{n}: error: cannot find \'total\' in scope\n** TEST FAILED ** in {s}s\n'
        r=task_loop.record(self.root,'TASK',[self.receipt(False,65,log.format(t='2026-10-02T05:01:02Z',i='a1b2c3d4e5f6a7b8',n=12,s='3.1'))],'attempt one')
        self.assertEqual(r['state'],'active')
        r=task_loop.record(self.root,'TASK',[self.receipt(False,65,log.format(t='2026-10-02T05:09:44Z',i='9f8e7d6c5b4a3f2e',n=14,s='2.7'))],'attempt two')
        self.assertEqual(r['state'],'blocked_repeated_failure')
    def test_different_failures_with_same_exit_code_continue(self):
        self.begin()
        task_loop.record(self.root,'TASK',[self.receipt(False,1,'App.swift:3: error: missing return\n')],'first')
        r=task_loop.record(self.root,'TASK',[self.receipt(False,1,'Store.swift:9: error: type mismatch\n')],'second')
        self.assertEqual(r['state'],'active')
    def test_budget_stops_distinct_failures(self):
        self.begin(2);task_loop.record(self.root,'TASK',[self.receipt(False,1)],'first')
        r=task_loop.record(self.root,'TASK',[self.receipt(False,2)],'second');self.assertEqual(r['state'],'blocked_attempt_budget')
    def test_cannot_silently_reset_task(self):
        self.begin()
        with self.assertRaises(ValueError):self.begin()
    def test_empty_receipts_refused(self):
        self.begin()
        with self.assertRaises(ValueError):task_loop.record(self.root,'TASK',[],'missing')
    def test_receipt_predating_task_refused(self):
        rel=self.receipt();self.begin()
        with self.assertRaises(ValueError):task_loop.record(self.root,'TASK',[rel],'old')
    def test_receipt_reuse_refused(self):
        self.begin();rel=self.receipt(False);task_loop.record(self.root,'TASK',[rel],'first')
        with self.assertRaises(ValueError):task_loop.record(self.root,'TASK',[rel],'reused')

class ReleaseEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        self.data=copy.deepcopy(kitlib.load(ROOT/'compliance/release-gates.json'));self.data.update(build_id='TEST-1',commit='a'*40,release_authorized_by_owner=True)
        # Synthetic, isolated sources: never mutate the real registry or claim actual policy review.
        self.kit=self.root/'testkit';put(self.kit/'compliance/release-gates.json',kitlib.load(ROOT/'compliance/release-gates.json'))
        put(self.kit/'config/feature-flags.json',kitlib.load(ROOT/'config/feature-flags.json'))
        sources=copy.deepcopy(kitlib.load(ROOT/'research/sources.json'))
        for s in sources['sources']:s.update(verification='page_read',last_semantic_review=TODAY.isoformat())
        put(self.kit/'research/sources.json',sources)
        artifact=put(self.root/'.local/candidate.bin','NOT A REAL APP');attachment=put(self.root/'.local/proof.txt','SYNTHETIC FIXTURE ONLY');note=put(self.root/'.local/sources.md','SYNTHETIC SOURCE REVIEW')
        self.data['artifact']={'path':str(artifact.relative_to(self.root)),'sha256':kitlib.sha(artifact)}
        self.data['owner_authorization']={'reviewer':'Synthetic Owner','build_id':'TEST-1','commit':'a'*40,'scope':'synthetic fixture validation only','artifact_sha256':kitlib.sha(artifact)}
        ids=set()
        for g in self.data['gates']:
            g.update(owner='Synthetic Owner',reviewed_by='Synthetic Reviewer')
            if not g['applies_to_v1']:g.update(status='not_applicable',notes='Feature is absent in this synthetic test fixture');continue
            ids.update(g['source_ids']);g['status']='passed'
            r={'kind':g['evidence_kind'],'decision':'passed','reviewer':'Synthetic Reviewer','reviewed_on':TODAY.isoformat(),'build_id':'TEST-1','commit':'a'*40,'gate_ids':[g['id']],'summary':'synthetic fixture only','attachments':[{'path':str(attachment.relative_to(self.root)),'sha256':kitlib.sha(attachment)}]}
            p=put(self.root/'.local/records'/(g['id']+'.json'),r);g['evidence']=[{'path':str(p.relative_to(self.root)),'sha256':kitlib.sha(p)}]
        self.data['source_review']={'reviewer':'Synthetic Reviewer','reviewed_on':TODAY.isoformat(),'build_id':'TEST-1','commit':'a'*40,'source_ids':sorted(ids),'path':str(note.relative_to(self.root)),'sha256':kitlib.sha(note)}
        # v2.2 adds mandatory visual evidence. This remains an isolated FORMAT fixture.
        from _visual_test_support import fixture
        visual=fixture(self.root,self.kit,scope='release')
        vp=put(self.root/'.local/visual-review.json',visual)
        gate=next(g for g in self.data['gates'] if g['id']=='G063')
        rp=self.root/gate['evidence'][0]['path'];record=kitlib.load(rp)
        record['visual_record']={'path':str(vp.relative_to(self.root)),'sha256':kitlib.sha(vp)}
        put(rp,record);gate['evidence'][0]['sha256']=kitlib.sha(rp)
    def tearDown(self):self.tmp.cleanup()
    def check(self):
        with patch('release_preflight.KIT_ROOT',self.kit):return release_preflight.problems(self.data,self.root,TODAY)
    def test_complete_synthetic_evidence_passes_format_checks(self):self.assertEqual(self.check(),[])
    def test_clean_checkout_needs_trust_repo(self):
        # KIT-3: without --trust-repo no git status runs (repository filters may execute code) and the check cannot pass.
        with patch('release_preflight.KIT_ROOT',self.kit),patch('release_preflight.git_revision',return_value='a'*40),\
             patch('release_preflight.subprocess.run',side_effect=AssertionError('git status must not run')):
            bad=release_preflight.problems(self.data,self.root,TODAY,check_revision=True)
        self.assertEqual(bad,['Clean checkout not verified: rerun with --trust-repo after reviewing the repository config and filters'])
    def test_trust_repo_runs_one_hardened_status(self):
        calls=[]
        def fake(cmd,**kw):calls.append((cmd,kw.get('env') or {}));return subprocess.CompletedProcess(cmd,0,'','')
        with patch('release_preflight.KIT_ROOT',self.kit),patch('release_preflight.git_revision',return_value='a'*40),\
             patch('release_preflight.subprocess.run',side_effect=fake):
            bad=release_preflight.problems(self.data,self.root,TODAY,check_revision=True,trust_repo=True)
        self.assertEqual(bad,[])
        self.assertEqual(len(calls),1)
        self.assertEqual(calls[0][0],['git','-c','core.fsmonitor=false','-c','core.hooksPath=/dev/null','-C',str(self.root.resolve()),'status','--porcelain'])
        self.assertEqual((calls[0][1].get('GIT_OPTIONAL_LOCKS'),calls[0][1].get('GIT_TERMINAL_PROMPT')),('0','0'))
    def test_trust_repo_dirty_checkout_blocks(self):
        dirty=lambda cmd,**kw:subprocess.CompletedProcess(cmd,0,' M x.swift\n','')
        with patch('release_preflight.KIT_ROOT',self.kit),patch('release_preflight.git_revision',return_value='a'*40),\
             patch('release_preflight.subprocess.run',side_effect=dirty):
            bad=release_preflight.problems(self.data,self.root,TODAY,check_revision=True,trust_repo=True)
        self.assertEqual(bad,['Target is not a verified clean Git checkout'])
    def test_unconfigured_real_registry_blocks(self):self.assertTrue(release_preflight.problems(kitlib.load(ROOT/'compliance/release-gates.json'),ROOT,TODAY))
    def test_missing_gate_cannot_pass(self):self.data['gates'].pop();self.assertTrue(self.check())
    def test_duplicate_gate_cannot_pass(self):self.data['gates'][-1]=copy.deepcopy(self.data['gates'][0]);self.assertTrue(self.check())
    def test_baseline_cannot_be_declared_na(self):self.data['gates'][0].update(applies_to_v1=False,status='not_applicable',notes='skip');self.assertTrue(self.check())
    def test_canonical_sources_cannot_be_removed(self):self.data['gates'][0]['source_ids']=[];self.assertTrue(self.check())
    def test_owner_authorization_required(self):self.data['release_authorized_by_owner']=False;self.assertTrue(self.check())
    def test_owner_artifact_must_match(self):self.data['owner_authorization']['artifact_sha256']='bad';self.assertTrue(self.check())
    def test_template_evidence_rejected(self):
        g=self.data['gates'][0];p=put(self.root/'.local/template.json',{'decision':'pending'});g['evidence']=[{'path':str(p.relative_to(self.root)),'sha256':kitlib.sha(p)}];self.assertTrue(self.check())
    def test_changed_attachment_rejected(self):put(self.root/'.local/proof.txt','changed');self.assertTrue(self.check())
    def test_wrong_build_review_rejected(self):
        g=self.data['gates'][0];p=self.root/g['evidence'][0]['path'];d=kitlib.load(p);d['build_id']='OLD';put(p,d);g['evidence'][0]['sha256']=kitlib.sha(p);self.assertTrue(self.check())
    def test_source_review_stale_rejected(self):self.data['source_review']['reviewed_on']=(TODAY-timedelta(days=3)).isoformat();self.assertTrue(self.check())
    def test_source_partial_read_rejected(self):
        p=self.kit/'research/sources.json';d=kitlib.load(p)
        for s in d['sources']:
            if s['id']=='A01':s['verification']='index_only'
        put(p,d);self.assertTrue(self.check())
    def test_evidence_traversal_refused(self):self.data['gates'][0]['evidence'][0]['path']='../outside.json';self.assertTrue(self.check())
    def test_visual_record_required_at_release(self):
        g=next(g for g in self.data['gates'] if g['id']=='G063');p=self.root/g['evidence'][0]['path'];d=kitlib.load(p);d.pop('visual_record');put(p,d);g['evidence'][0]['sha256']=kitlib.sha(p);self.assertTrue(self.check())
    def test_visual_attachment_hash_enforced(self):
        put(self.root/'.local/visual-review.json',{'not':'the reviewed manifest'});self.assertTrue(self.check())
    def test_visual_release_cannot_cover_unimplemented_screen(self):
        p=self.kit/'design/screen-contracts.json';d=kitlib.load(p);d['screens'][0]['implemented']='not_implemented';put(p,d);self.assertTrue(self.check())
    def test_na_needs_rationale(self):
        next(g for g in self.data['gates'] if not g['applies_to_v1'])['notes']='';self.assertTrue(self.check())

class StructureTests(unittest.TestCase):
    def setUp(self):
        import shutil
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()/'kit'
        shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('.git','.local','.build','__pycache__','.venv','node_modules'))
    def tearDown(self):self.tmp.cleanup()
    def check(self):
        import check_kit
        return check_kit.validate(self.root)[0]
    def test_streaming_evidence_does_not_break_config_validation(self):
        put(self.root/'evidence/being-written.json','');self.assertEqual(self.check(),[])
    def test_missing_skill_is_detected(self):
        (self.root/'skills/apple-storekit-commerce/SKILL.md').unlink();self.assertTrue(self.check())
    def test_missing_gate_is_detected(self):
        p=self.root/'compliance/release-gates.json';d=kitlib.load(p);d['gates'].pop();put(p,d);self.assertTrue(self.check())
    def test_unreviewed_mcp_profile_is_detected(self):
        p=self.root/'.xcodebuildmcp/config.yaml';p.write_text('schemaVersion: 1\nsentryDisabled: false\nenabledWorkflows: [simulator]\n');self.assertTrue(self.check())
    def test_wrong_skill_metadata_detected(self):
        p=self.root/'skills/apple-qa-testing/SKILL.md';p.write_text(p.read_text().replace('name: qa-testing','name: invalid name',1));self.assertTrue(self.check())

if __name__=='__main__':unittest.main(verbosity=2)
