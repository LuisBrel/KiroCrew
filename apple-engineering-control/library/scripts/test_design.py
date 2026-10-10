"""v2.2 regressions; all review fixtures are artificial, never actual UI evidence."""
from __future__ import annotations
import copy,json,os,shutil,subprocess,sys,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
import docc_normalizer,frontend_contract,generate_design_tokens,check_sources,review_source,route_task,upgrade_report,visual_review,kitlib
from _visual_test_support import fixture,png_bytes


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

def put(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,indent=2) if not isinstance(data,str) else data);return p

class TokenPrecisionTests(unittest.TestCase):
    # KIT-16: the generated Swift constant must equal tokens.json; '{:g}' kept only 6 significant digits.
    def test_token_values_are_emitted_exactly(self):
        d=kitlib.load(ROOT/'design/tokens.json');d['layout']['readableWidth']=1234567;d['spacing']['md']=0.1234567
        out=generate_design_tokens.render(d)
        self.assertIn('    static let readableWidth: CGFloat = 1234567\n',out)
        self.assertIn('    static let md: CGFloat = 0.1234567\n',out)
    def test_shipped_integer_tokens_render_unchanged(self):
        out=generate_design_tokens.render(kitlib.load(ROOT/'design/tokens.json'))
        self.assertEqual(out,(ROOT/generate_design_tokens.OUTPUT).read_text(encoding='utf-8'))
        self.assertIn('    static let readableWidth: CGFloat = 720\n',out)

class DesignContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'kit'
        shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('.local','.git','.build','__pycache__','.venv','node_modules'))
    def tearDown(self):self.tmp.cleanup()
    def test_complete_frontend_contract(self):self.assertEqual(frontend_contract.validate(self.root),[])
    def test_generated_tokens_match(self):self.assertTrue(generate_design_tokens.generate(self.root,check=True))
    def test_token_change_requires_regeneration(self):
        p=self.root/'design/tokens.json';d=kitlib.load(p);d['spacing']['md']=20;put(p,d)
        self.assertTrue(frontend_contract.validate(self.root));generate_design_tokens.generate(self.root);self.assertEqual(frontend_contract.validate(self.root),[])
    def test_boolean_token_rejected(self):
        d=kitlib.load(self.root/'design/tokens.json');d['spacing']['md']=True
        with self.assertRaises(ValueError):generate_design_tokens.render(d)
    def test_invalid_semantic_font_rejected(self):
        d=kitlib.load(self.root/'design/tokens.json');d['typography']['body']='customInjectedCode'
        with self.assertRaises(ValueError):generate_design_tokens.render(d)
    def test_semantic_color_change_generates_real_code(self):
        d=kitlib.load(self.root/'design/tokens.json');d['color_roles']['surface']='tertiarySystemGroupedBackground'
        self.assertIn('Color(uiColor: .tertiarySystemGroupedBackground)',generate_design_tokens.render(d))
    def test_color_code_injection_rejected(self):
        d=kitlib.load(self.root/'design/tokens.json');d['color_roles']['canvas']='x); malicious()'
        with self.assertRaises(ValueError):generate_design_tokens.render(d)
    def test_zero_token_rejected(self):
        d=kitlib.load(self.root/'design/tokens.json');d['spacing']['md']=0
        with self.assertRaises(ValueError):generate_design_tokens.render(d)
    def test_missing_scenario_detected(self):
        p=self.root/'design/review-matrix.json';d=kitlib.load(p);d['required_scenarios'].pop();put(p,d);self.assertTrue(frontend_contract.validate(self.root))
    def test_missing_screen_detected(self):
        p=self.root/'design/screen-contracts.json';d=kitlib.load(p);d['screens'].pop();put(p,d);self.assertTrue(frontend_contract.validate(self.root))
    def test_missing_fallback_detected(self):
        p=self.root/'starter/AppleApp/DesignSystem/FBGlassActions.swift';p.write_text(p.read_text().replace('.buttonStyle(.bordered)','.buttonStyle(.plain)'));self.assertTrue(frontend_contract.validate(self.root))
    def test_missing_availability_detected(self):
        p=self.root/'starter/AppleApp/DesignSystem/FBGlassActions.swift';p.write_text(p.read_text().replace('if #available(iOS 26.0, *)','if true'));self.assertTrue(frontend_contract.validate(self.root))
    def test_gallery_cannot_be_shipped_unconditionally(self):
        p=self.root/'starter/AppleApp/Debug/DesignGallery.swift';p.write_text(p.read_text().replace('#if DEBUG','',1));self.assertTrue(frontend_contract.validate(self.root))
    def test_missing_native_audit_detected(self):
        p=self.root/'starter/Tests/FieldBriefUITests/DesignQualityTests.swift';p.write_text(p.read_text().replace('performAccessibilityAudit()','someOtherMethod()'));self.assertTrue(frontend_contract.validate(self.root))
    def test_glass_content_regression_detected(self):
        p=self.root/'starter/AppleApp/DesignSystem/FBComponents.swift';p.write_text(p.read_text()+'\nlet accidental = view.glassEffect()\n');self.assertTrue(frontend_contract.validate(self.root))
    def test_screen_global_sizing_detected(self):
        put(self.root/'starter/AppleApp/Bad.swift','let width = UIScreen.main.bounds.width');self.assertTrue(frontend_contract.validate(self.root))
    def test_routing_frontend_always_selects_quality(self):
        names={s['name'] for s in route_task.route('Polish premium frontend and liquid glass screens',root=self.root)['skills']}
        self.assertTrue({'design-system','visual-quality','accessibility-localization','agent-orchestration'}<=names)
    def test_path_routed_frontend_includes_companions(self):
        result=route_task.route('swiftui-frontend',root=self.root)
        names={s['name'] for s in result['skills']}
        self.assertTrue({'design-system','visual-quality','accessibility-localization'}<=names)
    def test_product_smoke_method_cannot_disappear(self):
        import native_contract
        p=self.root/'starter/Tests/FieldBriefUITests/SmokeTests.swift'
        p.write_text(p.read_text().replace('testCreateAndOpenJob','removedCreateAndOpenJob'))
        self.assertTrue(native_contract.validate(self.root))
    def test_always_consider_orchestrator_is_honored(self):
        names={s['name'] for s in route_task.route('StoreKit purchase SDK privacy',root=self.root)['skills']};self.assertIn('agent-orchestration',names)

class DocCNormalizationTests(unittest.TestCase):
    def payload(self):return {'identifier':{'url':'doc://com.apple.documentation/Example'},'metadata':{'title':'Example','platforms':[{'name':'iOS','introducedAt':'26.0'}]},'kind':'article','abstract':[{'text':'This is a synthetic technical article used only to exercise documentation normalization and content change detection.','type':'text'}],'primaryContentSections':[{'content':[{'inlineContent':[{'text':'Use a native control and test actual platform behavior. These fixture statements are not Apple guidance.','type':'text'}]}]}],'legalNotices':{'copyright':'2025'},'references':{}}
    def response(self,payload,content_type='application/json'):
        from unittest.mock import MagicMock
        response=MagicMock();response.url='https://developer.apple.com/tutorials/data/example.json';response.status=200;response.headers={'Content-Type':content_type};response.read.return_value=(json.dumps(payload) if isinstance(payload,dict) else payload).encode()
        opener=MagicMock();opener.open.return_value.__enter__.return_value=response;return opener
    def source(self):return {'id':'D','url':'https://developer.apple.com/example','fetch_url':'https://developer.apple.com/tutorials/data/example.json','content_profile':'apple_docc_v1'}
    def test_legal_noise_ignored(self):
        a=self.payload();b=copy.deepcopy(a);b['legalNotices']['copyright']='2026';self.assertEqual(docc_normalizer.normalize(a),docc_normalizer.normalize(b))
    def test_availability_changes_hash(self):
        a=self.payload();b=copy.deepcopy(a);b['metadata']['platforms'][0]['introducedAt']='27.0';self.assertNotEqual(docc_normalizer.normalize(a),docc_normalizer.normalize(b))
    def test_body_changes_hash(self):
        a=self.payload();b=copy.deepcopy(a);b['abstract'][0]['text']+=' Meaning changed.';self.assertNotEqual(docc_normalizer.normalize(a),docc_normalizer.normalize(b))
    def test_declaration_changes_hash(self):
        a=self.payload();b=copy.deepcopy(a);b['primaryContentSections'].append({'kind':'declarations','declarations':[{'tokens':[{'text':'func newAPI()'}]}]});self.assertNotEqual(docc_normalizer.normalize(a),docc_normalizer.normalize(b))
    def test_missing_identity_rejected(self):
        a=self.payload();a['identifier']['url']='doc://other/Example'
        with self.assertRaises(ValueError):docc_normalizer.normalize(a)
    def test_thin_shell_rejected(self):
        a=self.payload();a['abstract']=[];a['primaryContentSections']=[]
        with self.assertRaises(ValueError):docc_normalizer.normalize(a)
    def test_docc_observation_does_not_mark_reviewed(self):
        s=self.source()
        with patch('check_sources.build_opener',return_value=self.response(self.payload())):o=check_sources.observe(s)
        self.assertEqual(o['status'],'unbaselined');self.assertFalse(o['semantic_review_updated']);self.assertNotIn('last_semantic_review',s)
    def test_different_profile_baseline_not_compared(self):
        s=self.source()
        with patch('check_sources.build_opener',return_value=self.response(self.payload())):o=check_sources.observe(s)
        s['baseline_sha256']=o['sha256'] # Legacy default profile; must not look current.
        with patch('check_sources.build_opener',return_value=self.response(self.payload())):again=check_sources.observe(s)
        self.assertEqual(again['status'],'unbaselined');self.assertFalse(again['baseline_profile_matches'])
    def test_meaningful_code_spaces_are_preserved(self):
        a=self.payload();b=copy.deepcopy(a)
        a['primaryContentSections'].append({'code':'let text = "two  spaces"'})
        b['primaryContentSections'].append({'code':'let text = "two spaces"'})
        with patch('check_sources.build_opener',return_value=self.response(a)):one=check_sources.observe(self.source())
        with patch('check_sources.build_opener',return_value=self.response(b)):two=check_sources.observe(self.source())
        self.assertNotEqual(one['sha256'],two['sha256'])
    def test_docc_wrong_content_type_is_failure(self):
        with patch('check_sources.build_opener',return_value=self.response('not JSON '*100,'text/html')):o=check_sources.observe(self.source())
        self.assertEqual(o['status'],'fetch_error')
    def test_review_rejects_profile_mismatch(self):
        s=self.source();obs={'source_id':'D','url':s['url'],'fetch_url':s['fetch_url'],'content_profile':'default_v2','normalizer_version':2,'status':'unbaselined','sha256':'a'*64,'retrieved_at':kitlib.now()}
        with self.assertRaises(ValueError):review_source.proposal({'sources':[s]},obs,'D','Synthetic Reviewer','A detailed fixture review that must reject the wrong profile.')
    def test_review_records_matching_profile(self):
        s=self.source()
        with patch('check_sources.build_opener',return_value=self.response(self.payload())):obs=check_sources.observe(s)
        p=review_source.proposal({'sources':[s]},obs,'D','Synthetic Reviewer','A detailed artificial source review for this normalization test.')
        self.assertEqual(p['baseline_content_profile'],'apple_docc_v1')

class VisualReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();self.repo=self.root/'repo';self.repo.mkdir();self.policy=self.root/'policy';put(self.repo/'App.swift','// synthetic source')
        self.record=fixture(self.repo,self.policy)
    def tearDown(self):self.tmp.cleanup()
    def check(self):return visual_review.validate(self.record,self.repo,'a'*40,'TEST-1',root=self.policy)
    def test_complete_synthetic_task_format(self):self.assertEqual(self.check(),[])
    def test_template_refused(self):self.record=kitlib.load(ROOT/'templates/visual-review.example.json');self.assertTrue(self.check())
    def test_source_mutation_rejected(self):put(self.repo/'App.swift','// changed');self.assertTrue(self.check())
    def test_wrong_repository_rejected(self):self.record['candidate']['repo_root']='/elsewhere';self.assertTrue(self.check())
    def test_wrong_commit_rejected(self):self.record['candidate']['commit']='b'*40;self.assertTrue(self.check())
    def test_wrong_build_rejected(self):self.record['candidate']['build']='OTHER';self.assertTrue(self.check())
    def test_missing_reviewer_rejected(self):self.record['reviewer']='';self.assertTrue(self.check())
    def test_mockup_provenance_rejected(self):self.record['provenance']='generated_image';self.assertTrue(self.check())
    def test_preview_settings_rejected(self):self.record['captures'][0]['settings_origin']='preview_injection';self.assertTrue(self.check())
    def test_missing_scenario_rejected(self):self.record['captures'].pop();self.assertTrue(self.check())
    def test_missing_state_rejected(self):self.record['states']['jobs'].append('loaded');self.assertTrue(self.check())
    def test_duplicate_capture_rejected(self):self.record['captures'].append(copy.deepcopy(self.record['captures'][0]));self.assertTrue(self.check())
    def test_missing_criteria_rejected(self):self.record['criteria'].pop();self.assertTrue(self.check())
    def test_unfixed_major_issue_rejected(self):self.record['issues']=[{'severity':'major','status':'accepted','description':'Synthetic major problem not actually corrected.'}];self.assertTrue(self.check())
    def test_fixed_issue_needs_evidence_note(self):self.record['issues']=[{'severity':'critical','status':'fixed','description':'Synthetic critical problem with no proof of repair.'}];self.assertTrue(self.check())
    def test_changed_capture_rejected(self):
        a=self.record['captures'][0]['artifacts'][0];(self.repo/a['path']).write_bytes(b'not a capture');self.assertTrue(self.check())
    def test_non_png_even_with_matching_hash_rejected(self):
        a=self.record['captures'][0]['artifacts'][0];p=self.repo/a['path'];p.write_bytes(b'not a PNG '*100);a['sha256']=kitlib.sha(p);self.assertTrue(self.check())
    def test_path_escape_rejected(self):self.record['captures'][0]['artifacts'][0]['path']='../private.png';self.assertTrue(self.check())
    @NEEDS_SYMLINK
    def test_symlink_artifact_rejected(self):
        a=self.record['captures'][0]['artifacts'][0];p=self.repo/a['path'];p.unlink();outside=self.root/'outside.png';outside.write_bytes(png_bytes());p.symlink_to(outside);self.assertTrue(self.check())
    def test_reused_path_rejected(self):self.record['captures'][1]['artifacts'][0]=copy.deepcopy(self.record['captures'][0]['artifacts'][0]);self.assertTrue(self.check())
    def test_stale_capture_rejected(self):self.record['captures'][0]['captured_at']=(datetime.now(timezone.utc)-timedelta(days=8)).isoformat();self.assertTrue(self.check())
    def test_future_review_rejected(self):self.record['reviewed_at']=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat();self.assertTrue(self.check())
    def test_missing_interaction_evidence_rejected(self):
        row=next(c for c in self.record['captures'] if c['scenario_id']=='voiceover');row['artifacts']=row['artifacts'][:1];self.assertTrue(self.check())
    def test_task_record_cannot_pass_release(self):self.assertTrue(visual_review.validate(self.record,self.repo,'a'*40,'TEST-1','release',self.policy))
    def test_pending_product_cannot_pass_release(self):
        self.record=fixture(self.repo,self.policy,scope='release')
        p=self.policy/'design/screen-contracts.json';d=kitlib.load(p);d['screens'][0]['implemented']='not_implemented';put(p,d)
        self.assertTrue(visual_review.validate(self.record,self.repo,'a'*40,'TEST-1','release',self.policy))
    def test_complete_synthetic_release_format(self):
        self.record=fixture(self.repo,self.policy,scope='release');self.assertEqual(visual_review.validate(self.record,self.repo,'a'*40,'TEST-1','release',self.policy),[])
    def test_malformed_record_is_error_not_crash(self):self.record['candidate']=[];self.assertTrue(self.check())
    def test_criteria_duplicate_rejected(self):self.record['criteria'][-1]=copy.deepcopy(self.record['criteria'][0]);self.assertTrue(self.check())

class VisualRecordPathTests(unittest.TestCase):
    """R14: --record is read from --repo; the kit's own files are not a record source."""
    def run_cli(self,repo,record):
        return subprocess.run([sys.executable,str(ROOT/'scripts/visual_review.py'),'--repo',str(repo),'--record',record,'--commit','a'*40,'--build','TEST-1'],capture_output=True,text=True,timeout=60)
    def test_record_is_read_from_the_repo(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d).resolve();put(repo/'.local/evidence/review.json',{})
            out=json.loads(self.run_cli(repo,'.local/evidence/review.json').stdout)
        self.assertEqual(out['issues'],['Unknown visual review schema'])
    def test_kit_file_is_not_a_record_source(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d).resolve()
            proc=self.run_cli(repo,'design/review-matrix.json')
        self.assertEqual(proc.returncode,1);self.assertEqual(json.loads(proc.stdout)['issues'],['Path missing: design/review-matrix.json'])
    def test_record_escaping_the_repo_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d).resolve()/'repo';repo.mkdir();put(repo.parent/'outside.json',{})
            with self.assertRaises(ValueError):visual_review.load_record(repo,'../outside.json')

class UpgradeV21Tests(unittest.TestCase):
    def test_version_selected_and_custom_file_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/'old';new=root/'new'
            p=put(old/'AGENTS.md','original');before=kitlib.sha(p);put(old/'PACKAGE.json',{'version':'2.1.0'})
            q=put(new/'AGENTS.md','new');after=kitlib.sha(q)
            put(new/'migration/v2.1.0-SHA256SUMS.txt',before+'  AGENTS.md\n');put(new/'SHA256SUMS.txt',after+'  AGENTS.md\n')
            r=upgrade_report.report(old,new);self.assertEqual(r['baseline_version'],'2.1.0');self.assertEqual(r['conflicts'],[])
            p.write_text('custom');self.assertEqual(len(upgrade_report.report(old,new)['conflicts']),1);self.assertEqual(p.read_text(),'custom')
    def test_unknown_baseline_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/'old';new=root/'new';put(old/'PACKAGE.json',{'version':'9.0.0'});new.mkdir()
            with self.assertRaises(ValueError):upgrade_report.report(old,new)
    def test_missing_shipped_baseline_is_named_plainly(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/'old';new=root/'new';put(old/'PACKAGE.json',{'version':'2.1.0'});put(new/'SHA256SUMS.txt','')
            with self.assertRaises(upgrade_report.BaselineMissing) as caught:upgrade_report.report(old,new)
            self.assertIn('No v2.1.0 baseline is shipped',str(caught.exception))
    def test_cli_exits_3_and_says_no_baseline_ships(self):
        if any((ROOT/f'migration/v{v}-SHA256SUMS.txt').is_file() for v in ('2.0.0','2.1.0')):self.skipTest('baselines are shipped')
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/'old';put(old/'PACKAGE.json',{'version':'2.0.0'})
            proc=subprocess.run([sys.executable,str(ROOT/'scripts/upgrade_report.py'),'--old-kit',str(old)],capture_output=True,text=True,timeout=60)
        self.assertEqual(proc.returncode,3);self.assertIn('No v2.0.0 baseline is shipped',proc.stderr)
    @NEEDS_SYMLINK
    def test_symlinked_package_metadata_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/'old';old.mkdir();outside=put(root/'outside.json',{'version':'2.1.0'});(old/'PACKAGE.json').symlink_to(outside);new=root/'new';new.mkdir()
            with self.assertRaises(ValueError):upgrade_report.report(old,new)

if __name__=='__main__':unittest.main(verbosity=2)
