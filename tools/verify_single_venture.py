#!/usr/bin/env python3
"""Verify a single Venture SOURCE package. Does not certify native installation."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def read(path):return json.loads(path.read_text(encoding='utf-8'))
# R20 W5 (Luis 2026-10-04 12:17): Venture's 10 Apple builder copies are writer tier. They plan and
# write files; real Apple build, test and release work goes to the Apple team app, so none runs a command.
APPLE_PLANNERS=frozenset({'apple-backend-engineer','apple-frontend-engineer','apple-qa-release-engineer',
 'apple-design-system-engineer','ios-engineer','ipados-engineer','macos-engineer','watchos-engineer',
 'visionos-engineer','widget-app-intents-engineer'})
# R20 W7 (Luis 2026-10-04 12:17, pick 10): the bookkeeping role drafts books, invoices and tax-prep
# notes for an accountant; it never files, pays, submits or sends, so it holds reads and a gated
# fs_write and nothing else (no execute_bash, no code, no web tool, no MCP tool).
BOOKKEEPER='bookkeeping-lead';BOOKKEEPER_TOOLS=['fs_read','grep','glob','thinking','fs_write'];BOOKKEEPER_ALLOWED=['fs_read','grep','glob','thinking']
def check(root: Path, *, require_build=False, core_root: Path|None=None):
 root=root.resolve(strict=True);app=root/'venture-control';manifest=read(app/'app.json')
 if manifest.get('name')!='venture-control':raise ValueError('wrong package identity')
 if manifest.get('displayName')!='Venture':raise ValueError('single display identity missing')
 for old in ('venture-research','venture-finance'):
  if (root/old/'app.json').exists():raise ValueError('a retired standalone manifest still exists: '+old)
 if manifest['ui']['pages']!=[{'route':'/apps/venture-control','label':'Venture','icon':'Orbit'}]:raise ValueError('one Venture page is required')
 if manifest['ui']['entry']!='dist/index.mjs':raise ValueError('invalid App Kit UI-relative entry')
 expected_api={'/api/app-projections/agents','/apps/venture-control/api/projection','/api/apps/venture-control/records','/api/apps/venture-control/workspace',
  # R20 W3: the probe line's own path (the host SDK refuses any undeclared path) and ONE Core read,
  # GET /api/sel/events (owner-only in Core), behind the Web activity view. Never a write grant.
  '/api/apps/venture-control/permission-probe','/api/sel/events',
  # R20 W3b: the owner-only web switch (GET state, POST one role or all off), Venture's own namespace.
  '/api/apps/venture-control/web-switch',
  # R20 W5: ONE Core read, GET /api/agents/installed (Core's installed-agent list, GET only), behind
  # the "Apple team app: present / not present / unknown" line. Never a write grant.
  '/api/agents/installed'}
 if set(manifest['permissions']['api'])!=expected_api:raise ValueError('unexpected API scope')
 if manifest.get('minKiroCrewVersion')!='0.8.0':raise ValueError('reviewed native API floor is missing')
 for k in ('network','spawn','cron','storage'):
  if manifest['permissions'].get(k) is not False:raise ValueError('unexpected capability widening: '+k)
 if manifest['permissions'].get('mcpTools')!=[]:raise ValueError('source package must not grant all-agent tools')
 if any(k in manifest for k in ('crons','mcpServers')):raise ValueError('unexpected runtime surface')
 backend=manifest['backend']
 if backend['hooks']['routes']!='suite_routes:register_routes':raise ValueError('single route hook missing')
 # R20 W3b: one start hook re-applies the owner's web switch setting after an app update.
 if backend['hooks']!={'routes':'suite_routes:register_routes','on_startup':'suite_routes:on_startup'}:raise ValueError('unexpected backend hooks')
 if backend.get('entryPoint')!='backend/server.py' or backend.get('port')!='auto' or backend.get('healthCheck')!='/health' or backend.get('routes')!='/api/apps/venture-control' or backend.get('type')!='python':raise ValueError('projection backend declaration missing')
 if backend.get('gatewayClient')!='app-token-v1':raise ValueError('reviewed Core app gateway client opt-in missing')
 for required in ('backend/server.py','backend/proxy_auth.py'):
  if not (app/required).is_file():raise ValueError('projection backend file missing: '+required)
 if manifest['permissions'].get('events')!=[]:raise ValueError('projection dashboard must not request retired event telemetry')
 if manifest['version']!=read(app/'ui/package.json')['version']:raise ValueError('UI/manifest version mismatch')
 names=set()
 for kind in ('agents','skills','sops'):
  values=manifest.get(kind,[])
  if len(values)!=len(set(values)):raise ValueError('duplicate '+kind)
  for rel in values:
   if not isinstance(rel,str):raise ValueError('invalid resource path')
   p=Path(rel)
   if p.is_absolute() or '..' in p.parts:raise ValueError('invalid resource path')
   target=(app/p).resolve(strict=True)
   if not target.is_relative_to(app):raise ValueError('resource escapes package')
   if kind=='skills':
    if not target.is_dir() or not (target/'SKILL.md').is_file():raise ValueError('skill entry missing: '+rel)
   else:
    if not target.is_file():raise ValueError('resource missing: '+rel)
   if kind=='agents':
    spec=read(target);name=spec.get('name')
    if not isinstance(name,str) or not name or name in names:raise ValueError('duplicate/missing agent')
    names.add(name)
    tools,allowed=spec.get('tools'),spec.get('allowedTools')
    # R18 V2: only the conductor may hold the two session verbs, and never auto-approved.
    session={'@kirocrew-dashboard/session_create','@kirocrew-dashboard/session_send'} if name=='venture-control-conductor' else set()
    # R20 W1 (Luis 2026-10-04): only the three research roles hold web_fetch/web_search, in tools only.
    web={'web_fetch','web_search'} if name in {'research-opportunity-lead','ux-researcher','apple-market-researcher'} else set()
    if not isinstance(tools,list) or not all(isinstance(t,str) for t in tools) or not set(tools)<={'fs_read','grep','glob','code','thinking','fs_write','execute_bash'}|session|web:raise ValueError('unexpected source grant: '+name)
    if name in APPLE_PLANNERS and 'execute_bash' in tools:raise ValueError('Apple planning copy can run commands: '+name)
    if name==BOOKKEEPER and (tools!=BOOKKEEPER_TOOLS or allowed!=BOOKKEEPER_ALLOWED):raise ValueError('bookkeeping role must hold reads and a gated fs_write only: '+name)
    if isinstance(allowed,list) and set(allowed)&session:raise ValueError('session start auto-approved: '+name)
    # A web tool is never auto-approved, so KiroCrew Core's own permission system decides each call.
    if isinstance(allowed,list) and set(allowed)&{'web_fetch','web_search'}:raise ValueError('web call auto-approved: '+name)
    # A fetched page must not be able to change files or run commands.
    if set(tools)&{'web_fetch','web_search'} and set(tools)&{'fs_write','execute_bash','code'}:raise ValueError('web agent can write or run: '+name)
    if not isinstance(allowed,list) or not all(isinstance(t,str) for t in allowed) or not set(allowed)<=set(tools)-{'fs_write','execute_bash'}-session:raise ValueError('write or command auto-approved: '+name)
    if spec.get('includeMcpJson') is not False:raise ValueError('global MCP config not excluded: '+name)
    if any(k in spec for k in ('hooks','mcpServers','toolsSettings')):raise ValueError('runtime surface in agent: '+name)
 if not {'chief-of-staff','research-opportunity-lead','finance-lead'}<=names:raise ValueError('an internal department role is absent')
 index=read(app/'company/suite-display-index.v2.json')
 if {r['agentId'] for r in index['agents']}!=names or len(index['agents'])!=len(names):raise ValueError('current roster differs from manifest')
 for row in index['agents']:
  if row['app']!='venture-control' or row['toolBindingState']!='unbound' or row['declaredToolAccess']!=read(app/row['agentPath']).get('tools'):raise ValueError('roster invents runtime authority')
  if hashlib.sha256((app/row['agentPath']).read_bytes()).hexdigest()!=row['sourceSha256']:raise ValueError('roster digest drift')
 layout=read(app/'workspace/layout.v1.json')
 if {n['app'] for n in layout['nodes']}-{'venture-control','aws-operations'}:raise ValueError('layout still requires split Venture packages')
 if any(n['agent'] not in names for n in layout['nodes'] if n['app']=='venture-control'):raise ValueError('folder default absent from package')
 for module in ('research','finance'):
  if not (app/'modules'/module/'module-source-manifest.v0.json').is_file():raise ValueError('module provenance missing')
  if (app/'modules'/module/'app.json').exists():raise ValueError('nested independently installable module')
 py_count=0
 for p in app.rglob('*.py'):
  if any(x in p.parts for x in ('.team-candidates','node_modules','__pycache__')):continue
  ast.parse(p.read_text(encoding='utf-8'),filename=str(p));py_count+=1
 if require_build:
  dist=app/'ui/dist/index.mjs'
  if not dist.is_file() or not dist.stat().st_size:raise ValueError('real UI build missing')
  subprocess.run(['node','--check',str(dist)],check=True,capture_output=True,timeout=30)
  if (app/'.single-package-build-required').exists():raise ValueError('candidate is not marked built')
 if core_root:
  contracts={
   'src/kiro_crew/dashboard/handlers/artifacts.py':{'api_artifacts_list','api_artifact_detail','api_artifacts_create'},
   'src/kiro_crew/dashboard/handlers/tasks.py':{'api_tasks_list'},
   'src/kiro_crew/dashboard/handlers/knowledge.py':{'list_items','list_sources'},
   'src/kiro_crew/dashboard/handlers/_shared.py':{'require_owner_dashboard_request'},
  }
  for relative,wanted in contracts.items():
   tree=ast.parse((core_root/relative).read_text(encoding='utf-8'))
   defs={n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
   defs.update(alias.asname or alias.name for n in tree.body if isinstance(n,ast.ImportFrom) for alias in n.names)
   if not wanted<=defs:raise ValueError('required native handler contract unavailable: '+relative)
  gateway_client=core_root/'src/kiro_crew/apps/gateway_client.py'
  if not gateway_client.is_file():raise ValueError('required Core app gateway client unavailable')
  tree=ast.parse(gateway_client.read_text(encoding='utf-8'),filename=str(gateway_client))
  defs={n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
  if not {'fetch_own_agent_projection','AppGatewayClientUnavailable'}<=defs:raise ValueError('required Core app gateway client contract unavailable')
 return {'source_package':'venture-control','version':manifest['version'],'agents':len(names),
         'skills':len(manifest['skills']),'sops':len(manifest['sops']),'python_files_parsed':py_count,
         'built_entry_checked':require_build,'installed_acceptance':False,'agent_permissions_proven':False,
         'native_source_contract_checked':core_root is not None}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--require-build',action='store_true');p.add_argument('--core-root',type=Path);a=p.parse_args()
 try:print(json.dumps(check(a.root,require_build=a.require_build,core_root=a.core_root),indent=2))
 except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:print('FAIL: '+str(e),file=sys.stderr);sys.exit(1)
