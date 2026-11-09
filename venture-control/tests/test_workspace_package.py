"""Current single-package contract; historical roster/provenance remain separate."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).parents[1]
def read(path):return json.loads((ROOT/path).read_text())

def test_single_manifest_preserves_all_roles_and_denied_effects():
 m=read('app.json')
 assert len(m['agents'])==23 and len(set(m['agents']))==23
 assert 'agents/venture-control-conductor.json' in m['agents']
 assert len(m['skills'])==30 and 'setup/session-folders' in m['skills'] and m['ui']['entry']=='dist/index.mjs'
 assert 'agents/product-lead.json' in m['agents'] and 'agents/chief-of-staff.json' in m['agents']
 # Venture 0.11.0: the 14 Apple copies are gone; software-engineering-control's Apple team covers them.
 assert 'agents/ios-engineer.json' not in m['agents'] and 'agents/principal-apple-architect.json' not in m['agents']
 # Venture 0.12.0: 16 roles retired (data/roster.v1.json names each duty's new owner).
 # Venture 0.13.0: 7 more retired (30 -> 23); skills 18 -> 23, then 0.14.0-0.16.0 added 7 (30).
 assert 'agents/integration-engineer.json' not in m['agents'] and 'agents/evaluation-engineer.json' not in m['agents']
 assert 'agents/apple-planner.json' not in m['agents'] and 'agents/engineering-platform-lead.json' not in m['agents']
 assert 'modules/research/agents/research-opportunity-lead.json' in m['agents']
 assert 'modules/finance/agents/finance-lead.json' in m['agents']
 assert m['backend']['hooks']['routes']=='suite_routes:register_routes'
 assert m['backend']['entryPoint']=='backend/server.py'
 assert m['backend']['gatewayClient']=='app-token-v1'
 assert m['permissions']['events']==[]
 assert 'chatFolders' not in m and 'mcpServers' not in m and 'crons' not in m
 assert all(m['permissions'][k] is False for k in ('spawn','storage','cron'))
 assert m['permissions']['network'] is True and m['permissions']['mcpTools']==['chat_tag_assign','chat_tag_create','session_create','session_send']  # Venture 0.18.2
 assert len(m['ui']['pages'])==1

def test_extension_has_exact_new_roles_without_tool_grants():
 e=read('company/workspace-extension.v1.json');m=read('app.json')
 # The extension declares the current-manifest roles the historical capture
 # lacks, in two groups: the reconciled workspace roles (app-root paths, which
 # adopt the unified workspace and its three collaboration modes) and the
 # single-package module leads (module paths, which are their own modules and
 # never carried those modes). Both groups are asserted exactly.
 # Venture 0.12.0: frontend-engineer retired (its web work belongs to the software-engineering-control app).
 workspace_roles={'policy-compliance-reviewer','client-delivery-lead',
                  'sales-lead','customer-success-lead','legal-contracts-reviewer','bookkeeping-lead',
                  # R21 2026-10-08: the three new department leads.
                  'operations-admin-lead','people-contractors-lead','data-metrics-lead'}
 module_roles={'finance-lead','research-opportunity-lead'}
 conductor={'venture-control-conductor'}
 assert {r['agentId'] for r in e['agents']}==workspace_roles|module_roles|conductor
 module_paths={r['agentId']:r['agentPath'] for r in e['agents'] if r['agentId'] in module_roles}
 assert module_paths=={'finance-lead':'modules/finance/agents/finance-lead.json',
                       'research-opportunity-lead':'modules/research/agents/research-opportunity-lead.json'}
 for record in e['agents']:
  assert record['agentPath'] in m['agents']
  a=read(record['agentPath'])
  assert a['name']==record['agentId'] and a['model']=='auto' and a['tools']==record['declaredToolAccess']
  assert 'execute_bash' not in a['allowedTools'] and 'fs_write' not in a['allowedTools']
 for record in e['agents']:
  if record['agentId'] in workspace_roles:
   a=read(record['agentPath'])
   assert a['includeMcpJson'] is False
   assert all(mode in a['prompt'] for mode in ('Teach me','Build with me','Execute and report'))
 assert e['historical_index_preserved'] is True

def test_every_group_and_review_owner_resolves_to_declared_role():
 declared={read(p)['name'] for p in read('app.json')['agents']}
 for n in read('workspace/layout.v1.json')['nodes']:
  assert n['agent'] in declared|{'aws-operator-swe'}
  if n['app']!='venture-control':assert n['app']=='software-engineering-control' and n['agent']=='aws-operator-swe'
 for d in read('workspace/coverage.v1.json')['domains']:assert d['owner'] in declared|{'aws-operator-swe'}
 assert 'agents/aws-operator-swe.json' not in read('app.json')['agents']

def test_historical_index_is_preserved_current_index_is_exact():
 historical=read('company/suite-operating-index.v1.json')
 assert len(historical['agents'])==46
 m=read('app.json');current=read('company/suite-display-index.v2.json')
 assert len(current['agents'])==len(m['agents'])==23
 assert {r['agentPath'] for r in current['agents']}==set(m['agents'])
 for r in current['agents']:
  assert hashlib.sha256((ROOT/r['agentPath']).read_bytes()).hexdigest()==r['sourceSha256']
  assert r['toolBindingState']=='unbound'
  assert r['declaredToolAccess']==json.loads((ROOT/r['agentPath']).read_text())['tools']

def test_no_additional_research_or_finance_install_required():
 for name in ('research','finance'):
  assert (ROOT/'modules'/name/'module-source-manifest.v0.json').is_file()
  assert not (ROOT/'modules'/name/'app.json').exists()
  assert not (ROOT.parent/('venture-'+name)/'app.json').exists()

def test_shared_skill_and_existing_coordinators_reference_same_contract():
 guide=(ROOT/'skills/venture-workspace/SKILL.md').read_text()
 for key in ('Teach me','Build with me','Execute and report','ui-designer','security-review','aws-cli'):assert key in guide
 for role in ('chief-of-staff','product-lead'):
  a=read(f'agents/{role}.json');assert 'venture-workspace' in a['prompt']
  assert 'skill://~/.kiro/crew/skills/venture-control/venture-workspace/SKILL.md' in a['resources']

def _working_bash():
 # On Windows the first 'bash' on PATH is often the WSL launcher stub, which
 # exits 127 without a distribution. Git Bash is a real POSIX shell.
 import os,shutil
 candidates=[]
 if os.name=='nt':
  candidates+=[os.path.join(os.environ.get(v,''),'Git','bin','bash.exe') for v in ('ProgramFiles','ProgramW6432','LOCALAPPDATA')]
 candidates.append(shutil.which('bash'))
 for bash in candidates:
  if bash and os.path.isfile(bash):
   try:
    if subprocess.run([bash,'-c','true'],capture_output=True,timeout=20).returncode==0:return bash
   except (OSError,subprocess.TimeoutExpired):pass
 return None

def test_repository_verifier_is_source_scoped_not_runtime_certification():
 import pytest
 path=ROOT.parent/'verify-venture-suite.sh'
 bash=_working_bash()
 if bash is None:pytest.skip('no working POSIX bash on this host')
 subprocess.run([bash,'-n',path.as_posix()],check=True,capture_output=True,timeout=30)
 assert 'verify_single_venture.py' in path.read_text()
 ast.parse((ROOT.parent/'tools/verify_single_venture.py').read_text())
