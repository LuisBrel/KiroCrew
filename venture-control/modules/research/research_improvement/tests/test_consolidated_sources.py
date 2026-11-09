"""Source ownership and broad Research scope; not live role admission."""
from pathlib import Path
import hashlib,json
import pytest
ROOT=Path(__file__).parents[5]
COMP=Path(__file__).parents[1]

def test_reference_worker_matches_import_and_no_second_checkout_required():
    raw=(COMP/'backends/tiny_context.py').read_bytes()
    lock=json.loads((COMP/'worker.lock.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==lock['worker_sha256']
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==lock['upstream']['git_blob']
    assert lock['repository']=='nibelung-vault/kirocrew_apps' and lock['runtime_admitted'] is False

def test_license_and_preserved_placeholder_are_exact_upstream_blobs():
    for path,blob in [(COMP/'licenses/AirMLX-Apache-2.0.txt','261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64'),
                      (ROOT/'docs/consolidation/AI-Venture.gitattributes.txt','dfe0770424b2a19faf507a501ebfc23be8f54e7b')]:
        raw=path.read_bytes();assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==blob

def test_existing_research_role_broadens_subject_not_permission():
    p=ROOT/'venture-control/modules/research/agents/research-opportunity-lead.json';s=json.loads(p.read_text())
    # R13: minimal read-only tools; nothing that writes or runs a command.
    # R20 W1: web_fetch and web_search added in tools only, never auto-approved.
    assert set(s)=={'name','description','model','prompt','tools','allowedTools','resources','includeMcpJson'}
    assert s['name']=='research-opportunity-lead' and s['model']=='auto'
    assert s['tools']==['fs_read','grep','glob','thinking','web_fetch','web_search'] and s['includeMcpJson'] is False
    assert s['allowedTools']==['fs_read','grep','glob','thinking']
    assert not {'fs_write','execute_bash','code'}&set(s['tools'])
    for topic in ['general research','method learning','literature review','Teach me','Build with me','Execute and report','external runtime root']:
        assert topic in s['prompt']

def test_provenance_does_not_authorize_repository_deletion():
    p=json.loads((ROOT/'docs/consolidation/component-provenance.json').read_text())
    assert p['repository_deletion_authorized'] is False
    assert len(p['components'])==4

def test_scope_pins_reproducibility_environment_and_observation_limits():
    pytest.importorskip("fcntl", reason="managed_cycle imports POSIX-only storage")
    import sys
    sys.path.insert(0,str(COMP))
    import managed_cycle
    s=managed_cycle.scope({'max_rss_bytes':1234})
    assert set(s['environment']['packages'])=={'torch','safetensors','psutil'}
    assert s['environment']['python']
    assert s['observation_policy']['max_rss_bytes']==1234
    assert s['native_task_id'] is None
