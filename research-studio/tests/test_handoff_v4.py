"""The release handoff must describe the files/contracts actually being shipped."""
from pathlib import Path
import ast
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def read_json(relative):
    return json.loads((ROOT/relative).read_text())


def test_handoff_identity_paths_and_schema_match_release():
    handoff, manifest = read_json('HANDOFF.json'), read_json('app.json')
    from backend import __version__
    assert handoff['release'] == manifest['version'] == __version__ == '0.5.1'
    assert handoff['database_schema'] == 2
    for key in ['documentation_index','file_map','current_feature_matrix','acceptance_template']:
        assert (ROOT/handoff[key]).is_file()
    for relative in handoff['read_first'] + handoff['ui_build']['files']:
        assert (ROOT/relative).is_file()
    assert handoff['ui_build']['required'] is False
    assert handoff['safety']['install_is_authorized_by_this_file'] is False
    assert handoff['safety']['host_permissions_are_sandbox'] is False


def test_handoff_role_names_and_routes_match_implementation():
    from backend.api import OPS
    manifest, handoff = read_json('app.json'), read_json('HANDOFF.json')
    assert handoff['agent_names'] == [read_json(p)['name'] for p in manifest['agents']]
    assert handoff['instructions']['skills'] == manifest['skills']
    assert handoff['api_routes'] == [dict(method=m,path=p,operation=o) for m,p,o in OPS]
    assert handoff['entry_points']['gateway_hooks'] == manifest['backend']['hooks']


def test_ui_version_and_export_contract_are_explicit():
    source = (ROOT/'ui/presentation.mjs').read_text()
    assert re.search(r"VERSION\s*=\s*['\"]0\.5\.1['\"]", source)
    native = (ROOT/'ui/index.mjs').read_text()
    assert "from '@kirocrew/app-sdk'" in native
    assert 'useAppInfo' in native and 'conversationOnly:true' in native
    assert 'apiRef.current' in native and 'activeRef.current' in native
    assert "redirect:'error'" in native
    assert "from './app.mjs'" in native


def test_source_references_do_not_leave_missing_ui_modules():
    for path in (ROOT/'ui').glob('*.mjs'):
        for rel in re.findall(r"(?:from\s*|import\s*)['\"](\./[^'\"]+)['\"]",path.read_text()):
            assert (path.parent/rel).is_file(), (path.name,rel)
    server=(ROOT/'backend/server.py').read_text()
    assert 'presentation.mjs' in server


def test_native_chat_wrapper_includes_shared_privacy_notice():
    # Static host-wrapper check; the bridge does not mount the real ChatPanel.
    native = (ROOT/'ui/index.mjs').read_text()
    assert "import {NATIVE_CHAT_WARNING} from './presentation.mjs'" in native
    assert "const warningId = useRef(null)" in native
    assert "'rs-native-panel-warning-' + crypto.randomUUID()" in native
    assert "'aria-describedby': warningId.current" in native
    assert "React.createElement('p', {id: warningId.current, className: 'rs-inline-note rs-native-chat-warning'}, NATIVE_CHAT_WARNING)" in native


def test_acceptance_template_is_not_an_invented_live_pass():
    receipt=read_json('docs/HOST_ACCEPTANCE_TEMPLATE.json')
    assert receipt['status']=='not_run'
    assert receipt['completed_at'] is None
    assert all(c['status']=='not_run' and c['evidence'] is None for c in receipt['checks'])
    assert 'user KiroCrew' in ' '.join(read_json('HANDOFF.json')['pending_live_acceptance'])


def test_handoff_internal_markdown_links_are_real():
    documents=['AGENTS.md','AI_HANDOFF.md','docs/INDEX.md','README.md']
    for relative in documents:
        path=ROOT/relative
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if target.startswith(('http:','https:','#','mailto:')):
                continue
            target=target.split('#')[0]
            assert (path.parent/target).exists(), (relative,target)


def test_no_runtime_or_font_files_in_handoff():
    from tools.release import inventory
    files=inventory()
    assert not any(Path(p).suffix.lower() in ('.ttf','.otf','.woff','.woff2','.db','.sqlite3','.pyc') for p in files)
    assert not any(Path(p).name in ('.env','.app_secret','controller.lock') for p in files)
    assert not any('node_modules' in Path(p).parts for p in files)


def test_gui_capture_receipt_identifies_real_but_bridged_images():
    import hashlib
    receipt=read_json('reports/gui-capture.json')
    assert receipt['release']=='0.5.1'
    # The gallery is evidence for the UI recorded in that validation run.
    captured_source=read_json('reports/validation.json')['source_fingerprint']['files']
    assert receipt['ui_source_sha256']=={name:digest for name,digest in captured_source.items() if name.startswith('ui/')}
    assert receipt['browser_errors']==[]
    assert [c['file'] for c in receipt['captures']]==['guided.png','overview.png','dark.png','foundations.png','experiments.png','approval.png','manuscript.png','evidence.png','documents.png','runs.png','improve.png','recovery.png','mobile.png','mobile-navigation.png']
    assert 'bridge' in ' '.join(receipt['limitations']).lower()
    for item in receipt['captures']:
        assert not item['horizontal_overflow']
        assert hashlib.sha256((ROOT/'screenshots'/item['file']).read_bytes()).hexdigest()==item['sha256']
