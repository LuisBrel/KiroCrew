"""v2.1 defect regressions. These test the kit, not Apple-native execution."""
from __future__ import annotations
import copy,json,os,shutil,socket,sys,tempfile,threading,unittest
from datetime import date,datetime,timezone,timedelta
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import yaml
import bootstrap_repo,check_checksums,check_sources,kitlib,mac_validate,native_contract,review_source,run_checks,inspect_repo,upgrade_report,generate_catalog
from test_tools import ReleaseEvidenceTests,LoopTests,put,ROOT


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

class NativeContractRegressions(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()/'kit'
        shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('.git','.build','.local','.venv','__pycache__'))
    def tearDown(self):self.tmp.cleanup()
    def change(self,edit):
        path=self.root/'starter/project.yml';data=yaml.safe_load(path.read_text());edit(data);path.write_text(yaml.safe_dump(data,sort_keys=False));return native_contract.validate(self.root)
    def test_fixed_contract_passes(self):self.assertEqual(native_contract.validate(self.root),[])
    def test_missing_unit_target_detected(self):self.assertTrue(self.change(lambda d:d['targets'].pop('FieldBriefTests')))
    def test_missing_ui_target_detected(self):self.assertTrue(self.change(lambda d:d['targets'].pop('FieldBriefUITests')))
    def test_missing_test_action_detected(self):self.assertTrue(self.change(lambda d:d['schemes']['FieldBrief'].pop('test')))
    def test_disabled_test_bundle_detected(self):self.assertTrue(self.change(lambda d:d['schemes']['FieldBrief']['test']['targets'][0].update(skipped=True)))
    def test_test_selection_cannot_hide_tests(self):self.assertTrue(self.change(lambda d:d['schemes']['FieldBrief']['test']['targets'][0].update(selectedTests=['only_one'])))
    def test_test_build_none_detected(self):self.assertTrue(self.change(lambda d:d['schemes']['FieldBrief']['build']['targets'].update(FieldBriefTests='none')))
    def test_missing_core_native_sources_detected(self):self.assertTrue(self.change(lambda d:d['targets']['FieldBriefTests']['sources'].pop()))
    def test_missing_ui_source_detected(self):
        (self.root/'starter/Tests/FieldBriefUITests/SmokeTests.swift').unlink();self.assertTrue(native_contract.validate(self.root))
    def test_missing_ci_detected(self):
        (self.root/'.github/workflows/native-ios.yml').unlink();self.assertTrue(native_contract.validate(self.root))
    def test_unpinned_ci_action_detected(self):
        p=self.root/'.github/workflows/native-ios.yml';p.write_text(p.read_text().replace('actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1','actions/checkout@main'));self.assertTrue(native_contract.validate(self.root))
    def test_ci_write_permission_detected(self):
        p=self.root/'.github/workflows/native-ios.yml';p.write_text(p.read_text().replace('contents: read','contents: write'));self.assertTrue(native_contract.validate(self.root))

class EvidenceRegressions(unittest.TestCase):
    def test_zero_python_tests_are_not_success(self):self.assertFalse(run_checks.log_test_summary('tools','Ran 0 tests in 0.0s\nOK\n')['tests_verified'])
    def test_nonzero_python_suite_is_required(self):self.assertTrue(run_checks.log_test_summary('tools','Ran 2 tests in 0.0s\nOK\n')['tests_verified'])
    def test_zero_swift_tests_are_not_success(self):self.assertFalse(run_checks.log_test_summary('core','Executed 0 tests, with 0 failures')['tests_verified'])
    def test_failed_swift_suite_is_not_success(self):self.assertFalse(run_checks.log_test_summary('core','Executed 12 tests, with 1 failure')['tests_verified'])
    def test_xctest_success_survives_separate_empty_testing_framework(self):self.assertTrue(run_checks.log_test_summary('core','Executed 37 tests, with 0 failures\nTest run with 0 tests passed')['tests_verified'])
    def test_native_summary_rejects_unknown_schema(self):self.assertFalse(run_checks.native_summary_valid({'result':'Passed'}))
    def test_native_summary_rejects_zero_skipped_and_failed(self):
        for edits in ({'passedTests':0},{'skippedTests':1},{'failedTests':1},{'passedTests':True}):
            self.assertFalse(run_checks.native_summary_valid({'passedTests':2,'skippedTests':0,'failedTests':0,'result':'Passed',**edits}))
    def test_native_summary_accepts_nonempty_pass(self):self.assertTrue(run_checks.native_summary_valid({'passedTests':45,'skippedTests':0,'failedTests':0,'result':'Passed'}))
    def test_attached_repo_cannot_silently_test_unrelated_kit_core(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):run_checks.plan('core',Path(d))
    def test_explicit_package_must_stay_in_repo(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):run_checks.plan('core',Path(d),package='../outside')
    def test_changed_evidence_build_and_zip_are_fingerprinted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            for rel in ('evidence/a.txt','build/custom.swift','Fixtures/input.zip'):
                before=kitlib.tree_digest(root);put(root/rel,'new source');self.assertNotEqual(before,kitlib.tree_digest(root))
    @NEEDS_SYMLINK
    def test_symlink_directory_change_is_fingerprinted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=root/'alias';p.symlink_to('/missing-a',target_is_directory=True);first=kitlib.tree_digest(root);p.unlink();p.symlink_to('/missing-b',target_is_directory=True);self.assertNotEqual(first,kitlib.tree_digest(root))
    @unittest.skipIf(os.name == 'nt', 'Windows has no POSIX executable bit, so chmod +x cannot change the fingerprint')
    def test_executable_bit_change_is_fingerprinted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=put(root/'script.sh','echo harmless');p.chmod(0o644);first=kitlib.tree_digest(root);p.chmod(0o755);self.assertNotEqual(first,kitlib.tree_digest(root))
    def test_stale_tmp_does_not_block_atomic_write(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'state.json.tmp','old failed write');kitlib.write_json(root/'state.json',{'ok':True});self.assertEqual(kitlib.load(root/'state.json'),{'ok':True})
    def test_serialization_failure_leaves_old_file_and_no_new_temps(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'s.json','{"old":true}')
            with self.assertRaises(TypeError):kitlib.write_json(root/'s.json',{'bad':object()})
            self.assertEqual(kitlib.load(root/'s.json'),{'old':True});self.assertEqual(len(list(root.iterdir())),1)

class ConditionalReleaseRegressions(ReleaseEvidenceTests):
    # Reuses full synthetic fixture. Inherited tests are intentionally not recollected below.
    def test_enabled_account_feature_cannot_stay_not_applicable(self):
        p=self.kit/'config/feature-flags.json';d=kitlib.load(p);d['inactive_until_owner_approved']['accounts']=True;put(p,d);self.data['features']['accounts']=True
        self.assertTrue(any('enabled feature' in x for x in self.check()))
    def test_release_features_must_match_declared_code_scope(self):self.data['features']['accounts']=True;self.assertTrue(self.check())
    def test_unknown_feature_cannot_be_silently_added(self):self.data['features']['unreviewed_service']=True;self.assertTrue(self.check())
    def test_review_record_must_match_named_gate_reviewer(self):self.data['gates'][0]['reviewed_by']='Different Person';self.assertTrue(self.check())

class ChecksumRegressions(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();p=put(self.root/'a.txt','a');put(self.root/'SHA256SUMS.txt',kitlib.sha(p)+'  a.txt\n')
    def tearDown(self):self.tmp.cleanup()
    def test_clean_manifest_passes(self):self.assertEqual(check_checksums.verify(self.root),[])
    def test_extra_file_detected(self):put(self.root/'surprise.swift','x');self.assertTrue(check_checksums.verify(self.root))
    def test_omitted_manifest_row_detected(self):put(self.root/'SHA256SUMS.txt','');self.assertTrue(check_checksums.verify(self.root))
    def test_duplicate_manifest_row_detected(self):p=self.root/'SHA256SUMS.txt';p.write_text(p.read_text()*2);self.assertTrue(check_checksums.verify(self.root))
    @NEEDS_SYMLINK
    def test_symlink_manifest_entry_detected(self):
        (self.root/'a.txt').unlink();(self.root/'a.txt').symlink_to('other');put(self.root/'other','a');self.assertTrue(check_checksums.verify(self.root))
    def test_local_evidence_does_not_invalidate_delivery(self):put(self.root/'.local/run.log','new');self.assertEqual(check_checksums.verify(self.root),[])

class MacSelectionRegressions(unittest.TestCase):
    def data(self):return {'devices':{'com.apple.CoreSimulator.SimRuntime.iOS-26-2':[{'name':'iPhone 17','udid':'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa','isAvailable':True}]}}
    def test_exact_selection(self):self.assertEqual(mac_validate.select_simulator(self.data(),'iPhone 17','com.apple.CoreSimulator.SimRuntime.iOS-26-2'),'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    def test_unavailable_simulator_refused(self):
        d=self.data();next(iter(d['devices'].values()))[0]['isAvailable']=False
        with self.assertRaises(ValueError):mac_validate.select_simulator(d)
    def test_ambiguous_simulator_refused(self):
        d=self.data();next(iter(d['devices'].values())).append({'name':'iPhone 17 Pro','udid':'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb','isAvailable':True})
        with self.assertRaises(ValueError):mac_validate.select_simulator(d)
    def test_doctor_refuses_nonmac(self):
        with patch('mac_validate.platform.system',return_value='Linux'),self.assertRaises(ValueError):mac_validate.preflight()
    def test_preview_executes_nothing(self):
        with patch('mac_validate.capture',side_effect=AssertionError('must not execute')):self.assertEqual(mac_validate.main(['test']),0)

class LiveLocalSourceCycle(unittest.TestCase):
    """Real local HTTP transport with test-only allowlist replacement; no external HTTPS claim."""
    def test_fetch_review_baseline_match_and_change_cycle(self):
        text={'body':'Reviewed policy statement. '*40}
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body=text['body'].encode();self.send_response(200);self.send_header('Content-Type','text/plain');self.end_headers();self.wfile.write(body)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{server.server_port}/policy';source={'id':'TEST','url':url}
        try:
            with patch('check_sources.allowed',side_effect=lambda u:u):
                initial=check_sources.observe(source);self.assertEqual(initial['status'],'unbaselined')
                proposal=review_source.proposal({'sources':[source]},initial,'TEST','Synthetic reviewer','Synthetic fixture reviewed for change-detection behavior, not real policy.')
                source['baseline_sha256']=proposal['baseline_sha256']
                self.assertEqual(check_sources.observe(source)['status'],'same_hash')
                text['body']='Changed synthetic policy. '*40
                self.assertEqual(check_sources.observe(source)['status'],'changed')
                self.assertNotIn('last_semantic_review',source)
        finally:server.shutdown();server.server_close();thread.join(timeout=2)


class AdoptionAndReviewRegressions(unittest.TestCase):
    def test_default_inspection_does_not_invoke_status(self):
        calls=[]
        def fake(command,**kwargs):
            calls.append(command)
            return type('Result',(),{'stdout':'','returncode':1})()
        with tempfile.TemporaryDirectory() as d,patch('inspect_repo.subprocess.run',side_effect=fake):
            result=inspect_repo.inspect(Path(d))
        self.assertIsNone(result['working_tree_status'])
        self.assertFalse(any('status' in command for command in calls))
    def test_trusted_inspection_explicitly_disables_fsmonitor(self):
        calls=[]
        def fake(command,**kwargs):
            calls.append(command);return type('Result',(),{'stdout':'','returncode':1})()
        with tempfile.TemporaryDirectory() as d,patch('inspect_repo.subprocess.run',side_effect=fake):inspect_repo.inspect(Path(d),True)
        self.assertTrue(any('status' in c for c in calls))
        self.assertTrue(all('core.fsmonitor=false' in c for c in calls))
    @NEEDS_SYMLINK
    def test_arbitrary_symlink_write_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/'actual').mkdir();(root/'alias').symlink_to(root/'actual')
            with self.assertRaises(ValueError):kitlib.write_json(root/'alias/state.json',{'x':1})
    @unittest.skipIf(os.name == 'nt', 'darwin /var -> /private/var alias check needs POSIX paths; Windows Path is WindowsPath')
    def test_system_alias_is_only_allowed_on_darwin_with_exact_target(self):
        with patch('kitlib.sys.platform','darwin'),patch.object(Path,'resolve',return_value=Path('/private/var')):
            self.assertTrue(kitlib.trusted_system_alias(Path('/var')))
            self.assertFalse(kitlib.trusted_system_alias(Path('/other')))
        with patch('kitlib.sys.platform','linux'),patch.object(Path,'resolve',return_value=Path('/private/var')):
            self.assertFalse(kitlib.trusted_system_alias(Path('/var')))
    def test_review_refuses_failed_observation(self):
        with self.assertRaises(ValueError):review_source.proposal({'sources':[{'id':'A','url':'https://developer.apple.com/a'}]},{'source_id':'A','url':'https://developer.apple.com/a','normalizer_version':2,'status':'fetch_error'},'A','Reviewer','A sufficiently detailed review statement for the fixture.')
    def test_review_refuses_parallel_registry_write(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();put(root/'.local/source-review.lock','other process')
            with self.assertRaises(ValueError):review_source.apply_review(root,'observation.json','A','Reviewer','A sufficiently detailed review statement for the fixture.')
            self.assertTrue((root/'.local/source-review.lock').exists())
    def test_review_apply_preserves_explicit_record(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();source={'id':'A','url':'https://developer.apple.com/a'}
            put(root/'research/sources.json',{'sources':[source]})
            put(root/'observation.json',{'source_id':'A','url':source['url'],'normalizer_version':2,'status':'unbaselined','sha256':'a'*64,'retrieved_at':kitlib.now()})
            review_source.apply_review(root,'observation.json','A','Synthetic reviewer','Synthetic fixture fully read for baseline and review record behavior.')
            changed=kitlib.load(root/'research/sources.json')['sources'][0]
            self.assertEqual(changed['baseline_sha256'],'a'*64)
            self.assertTrue((root/changed['baseline_review_record']).is_file())
            self.assertFalse((root/'.local/source-review.lock').exists())
    def test_upgrade_keeps_customized_old_file_as_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();old=root/'old';new=root/'new'
            original=put(old/'AGENTS.md','original');before=kitlib.sha(original)
            replacement=put(new/'AGENTS.md','new');after=kitlib.sha(replacement)
            put(new/'migration/v2.0.0-SHA256SUMS.txt',before+'  AGENTS.md\n');put(new/'SHA256SUMS.txt',after+'  AGENTS.md\n')
            self.assertEqual(upgrade_report.report(old,new)['files'][0]['action'],'replace_unmodified_v2_file')
            original.write_text('owner customization')
            result=upgrade_report.report(old,new)
            self.assertEqual(len(result['conflicts']),1);self.assertEqual(original.read_text(),'owner customization')
    def test_generated_skill_path_cannot_escape_kit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();outside=put(root/'outside.md','private fixture')
            put(root/'kit/.agents/registry.json',{'skills':[{'name':'bad','path':'../outside.md','workflow':'x','description':'x','activation':'x'}]})
            put(root/'kit/compliance/release-gates.json',{'gates':[]});put(root/'kit/research/sources.json',{'sources':[]})
            with self.assertRaises(ValueError):generate_catalog.views(root/'kit')
            self.assertEqual(outside.read_text(),'private fixture')

class KitScanRegressions(unittest.TestCase):
    """R14 scan findings in the kit scripts."""
    def test_unittest_skips_are_refused_with_the_reason(self):
        r=run_checks.log_test_summary('tools','Ran 3 tests in 0.1s\n\nOK (skipped=1)\n')
        self.assertFalse(r['tests_verified']);self.assertIn('skipped=1',r['reason'])
        self.assertTrue(run_checks.log_test_summary('tools','Ran 3 tests in 0.1s\n\nOK\n')['tests_verified'])
    def test_tax_must_be_a_fraction(self):
        from decimal import Decimal as D
        from unit_economics import model
        with self.assertRaises(ValueError):model(D('39.99'),10,D(20),D('.15'),D(0),D(0),D(0),D(0),D(0))
    def test_malformed_generated_block_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()/'kit'
            put(root/'.agents/registry.json',{'skills':[{'name':'one','path':'skills/one/SKILL.md','workflow':'w','description':'x','activation':'x','gate_ids':[],'source_ids':[]}]})
            put(root/'skills/one/SKILL.md','---\nname: one\n---\n'+generate_catalog.BEGIN+'\nold block, END marker lost\n')
            put(root/'compliance/release-gates.json',{'gates':[]});put(root/'research/sources.json',{'sources':[]})
            put(root/'compliance/user-requirements.json',{'groups':[]})
            with self.assertRaisesRegex(ValueError,'Malformed generated block'):generate_catalog.views(root)
    def test_scalar_on_workflow_dispatch_is_manual(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()/'kit'
            shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('.git','.build','.local','.venv','__pycache__'))
            ci=root/'.github/workflows/native-ios.yml';data=yaml.load(ci.read_text(encoding='utf-8'),Loader=yaml.BaseLoader)
            data['on']='workflow_dispatch';ci.write_bytes(yaml.safe_dump(data,sort_keys=False).encode('utf-8'))
            self.assertNotIn('Native CI must remain manual/opt-in',native_contract.validate(root))
    def test_design_tokens_are_written_as_lf_bytes(self):
        import generate_design_tokens
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()/'kit';shutil.copytree(ROOT/'design',root/'design')
            generate_design_tokens.generate(root)
            out=(root/generate_design_tokens.OUTPUT).read_bytes()
            self.assertNotIn(b'\r\n',out);self.assertTrue(generate_design_tokens.generate(root,check=True))

class FailClosedApplyRegressions(unittest.TestCase):
    """R14: --apply on an integrated or sealed kit copy refuses before writing anything."""
    SUMMARY='Synthetic fixture fully read for baseline and review record behavior.'
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name).resolve()
    def tearDown(self):self.tmp.cleanup()
    def kit(self,root):
        source={'id':'A','url':'https://developer.apple.com/a'}
        put(root/'research/sources.json',{'sources':[source]})
        put(root/'observation.json',{'source_id':'A','url':source['url'],'normalizer_version':2,'status':'unbaselined','sha256':'a'*64,'retrieved_at':kitlib.now()})
        return (root/'research/sources.json').read_bytes()
    def assert_refused_untouched(self,root,before):
        with self.assertRaises(ValueError):review_source.apply_review(root,'observation.json','A','Synthetic reviewer',self.SUMMARY)
        self.assertEqual((root/'research/sources.json').read_bytes(),before)
        self.assertFalse((root/'research/source-reviews').exists());self.assertFalse((root/'.local/source-review.lock').exists())
    def test_sealed_packaged_copy_refuses(self):
        root=self.base/'library';before=self.kit(root)
        put(root/'PROTOCOL_ADAPTER.md','adapter');put(root/'agent-system/registries/source-catalog.json',{'sources':[]})
        self.assert_refused_untouched(root,before)
    def test_adapter_without_reachable_parent_writer_refuses(self):
        root=self.base/'kit/app-kit';before=self.kit(root);put(root/'PROTOCOL_ADAPTER.md','adapter')
        put(self.base/'kit/agent-system/registries/source-catalog.json',{'sources':[]})
        self.assert_refused_untouched(root,before)
    def test_integrated_module_resolves_parent_catalog(self):
        root=self.base/'kit/app-kit';put(root/'PROTOCOL_ADAPTER.md','adapter')
        put(self.base/'kit/agent-system/registries/source-catalog.json',{'sources':[]})
        put(self.base/'kit/packages/apple-agents-core/src/apple_agents_core/source_catalog.py','')
        self.assertEqual(review_source.integration_root(root),(self.base/'kit').resolve())
    def test_standalone_kit_still_applies_to_its_registry(self):
        self.assertIsNone(review_source.integration_root(self.base/'standalone'))
    def test_bootstrap_refuses_integrated_module_preview_and_apply(self):
        source=self.base/'source';put(source/'.agents/registry.json',{'skills':[]});put(source/'PROTOCOL_ADAPTER.md','adapter')
        target=self.base/'new'
        with self.assertRaises(ValueError):bootstrap_repo.plan('new',target,source)
        with self.assertRaises(ValueError):bootstrap_repo.apply_plan({'mode':'new','target':str(target),'copy_from':str(source),'kit_root':str(target)})
        self.assertFalse(target.exists())

# Do not run imported base test classes or repeat inherited tests: 67 baseline tests run in test_tools.
def load_tests(loader,standard_tests,pattern):
    suite=unittest.TestSuite()
    for name,value in globals().items():
        if isinstance(value,type) and issubclass(value,unittest.TestCase) and value.__module__==__name__:
            for method in sorted(k for k in value.__dict__ if k.startswith('test_')):suite.addTest(value(method))
    return suite
