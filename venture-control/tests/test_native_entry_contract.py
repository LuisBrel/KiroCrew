"""Updated explicit one-package contract; does not claim a browser/live install."""
from pathlib import Path
import json

REPO=Path(__file__).resolve().parents[2]
ROOT=REPO/'venture-control'

def manifest():return json.loads((ROOT/'app.json').read_text())

def test_one_package_one_page_without_standalone_departments():
 data=manifest()
 assert data['name']=='venture-control' and data['displayName']=='Venture'
 assert data['ui']['pages']==[{'route':'/apps/venture-control','label':'Venture','icon':'Orbit'}]
 assert data['ui']['entry']=='dist/index.mjs'
 for module in ('research','finance'):
  assert not (REPO/('venture-'+module)/'app.json').exists()
  assert not (ROOT/'modules'/module/'app.json').exists()
  assert (ROOT/'modules'/module/'module-source-manifest.v0.json').is_file()

def test_resource_and_api_changes_are_the_explicit_reviewed_scope():
 data=manifest()
 # R21 2026-10-08: +3 department leads, +3 skills -graphify, +5 SOPs -the folded weekly-board ritual.
 # Venture 0.11.0 (2026-11-08): -14 Venture Apple copies (software-engineering-control's Apple team covers them).
 # Venture 0.12.0 (2026-11-08): -16 retired roles +3, four skill merges, two SOPs parked.
 # Venture 0.13.0-0.16.0 (2026-11-08): -7 retired roles; +12 skills; +16 SOPs.
 assert len(data['agents'])==23 and len(data['skills'])==30 and len(data['sops'])==34
 assert 'modules/research/agents/research-opportunity-lead.json' in data['agents']
 assert 'modules/finance/agents/finance-lead.json' in data['agents']
 assert data['backend']['hooks']['routes']=='suite_routes:register_routes'
 assert data['backend']['entryPoint']=='backend/server.py'
 assert data['backend']['gatewayClient']=='app-token-v1'
 assert set(data['permissions']['api'])=={
  '/api/app-projections/agents','/apps/venture-control/api/projection','/api/apps/venture-control/records',
  '/api/apps/venture-control/workspace',
  # R20 W3: Venture's own probe path (the host SDK refuses undeclared paths) and ONE Core read,
  # the owner-only security event log behind the Web activity view.
  '/api/apps/venture-control/permission-probe','/api/sel/events',
  # R20 W3b: Venture's own owner-only web switch route.
  '/api/apps/venture-control/web-switch',
  # Venture 0.17.0: Venture's own owner-only views (Business folder reads and the approvals mark).
  '/api/apps/venture-control/views',
  # R20 W5: ONE Core read, the installed-agent list behind the Apple team line.
  '/api/agents/installed'}
 assert data['permissions']['events']==[]
 assert all(data['permissions'][k] is False for k in ('spawn','storage','cron'))
 # Venture 0.18.2: network declares the three research roles' web tools; mcpTools is the host's allow-list.
 assert data['permissions']['network'] is True
 assert data['permissions']['mcpTools']==['chat_tag_assign','chat_tag_create','session_create','session_send']
 assert 'mcpServers' not in data and 'crons' not in data
 # Every role declares minimal tools; nothing that writes or runs a command is auto-approved.
 for p in data['agents']:
  spec=json.loads((ROOT/p).read_text())
  # R18 V2: the conductor alone may hold the two session verbs, never auto-approved.
  # Venture 0.18.0: and the two tag verbs for the role tag on a chat it starts, also never auto-approved.
  session={'@kirocrew-dashboard/session_create','@kirocrew-dashboard/session_send',
           '@kirocrew-dashboard/chat_tag_assign','@kirocrew-dashboard/chat_tag_create'} if spec['name']=='venture-control-conductor' else set()
  # R20 W1: the three research roles alone hold web_fetch/web_search, in tools only.
  web={'web_fetch','web_search'} if spec['name'] in {'research-opportunity-lead','ux-researcher','lead-researcher'} else set()
  assert set(spec['tools'])<={'fs_read','grep','glob','code','thinking','fs_write','execute_bash'}|session|web
  assert not ({'fs_write','execute_bash','web_fetch','web_search'}|session)&set(spec['allowedTools'])

def test_current_roster_uses_manifest_but_historical_provenance_is_preserved():
 data=manifest();index=json.loads((ROOT/'company/suite-display-index.v2.json').read_text())
 assert len(index['agents'])==len(data['agents'])
 assert {a['agentPath'] for a in index['agents']}==set(data['agents'])
 assert all(a['app']=='venture-control' and a['toolBindingState']=='unbound' for a in index['agents'])
 prior=json.loads((ROOT/'company/suite-operating-index.v1.json').read_text())
 assert len(prior['agents'])==46  # The historical captured index was not overwritten.

def test_native_guidance_is_still_reachable():
 assert 'skills/venture-workspace' in manifest()['skills']
 skill=ROOT/'skills/venture-workspace'
 assert '[references/native-work.md](references/native-work.md)' in (skill/'SKILL.md').read_text()
 doc=(skill/'references/native-work.md').read_text()
 for term in ('artifact_save','artifact_versions','task_id','workflow_run_id','publication-blocked'):
  assert term in doc

def test_dashboard_is_live_readback_not_a_second_native_store():
 ui=(ROOT/'ui/src/App.tsx').read_text()
 for label in ('Research','Finance','Tasks & Artifacts','Workspace setup'):assert label in ui
 assert "from '../../data/research-register.v1.json'" not in ui
 assert "from '../../data/finance-register.v1.json'" not in ui
 routes=(ROOT/'records/routes.py').read_text()
 for name in ('api_artifacts_list','api_artifact_detail','api_artifacts_create','api_tasks_list','list_items'):
  assert name in routes
 assert 'sqlite3.connect' not in routes and 'get_default_store()' not in routes

def test_compiled_ui_uses_module_jsx_runtime_not_a_global_react():
 build=(ROOT/'ui/build.mjs').read_text()
 bundle=(ROOT/'ui/dist/index.mjs').read_text()
 assert "jsx: 'automatic'" in build
 assert 'React.createElement' not in bundle
 assert 'react/jsx-runtime' in bundle
