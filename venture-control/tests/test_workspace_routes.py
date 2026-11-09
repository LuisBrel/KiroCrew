"""Real local HTTP tests; Core authentication/registration are explicit test doubles."""
from __future__ import annotations
import asyncio
import copy
import importlib
import json
import sys
import types
from pathlib import Path
from unittest.mock import Mock
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

ROOT=Path(__file__).parents[1]
sys.path.insert(0,str(ROOT))
R=importlib.import_module('workspace.routes')
LAYOUT=json.loads((ROOT/'workspace/layout.v1.json').read_text())

def registry():
 result={}
 for n in LAYOUT['nodes']:result.setdefault(n['app'],set()).add(n['agent'])
 return result

class State:
 def __init__(self): self.rows=[];self.lock=asyncio.Lock();self.writes=0;self.pushes=0;self.fail=False
 async def read_folders(self,fn):
  async with self.lock:return fn(self.rows)
 async def mutate_folders(self,fn):
  async with self.lock:
   before=copy.deepcopy(self.rows);changed,result=fn(self.rows)
   if changed:
    if self.fail:self.rows[:]=before;raise OSError('simulated failure')
    self.writes+=1
   return result
 def push_slots_update(self):self.pushes+=1

def stub(monkeypatch,name,**attrs):
 module=types.ModuleType(name);module.__dict__.update(attrs);monkeypatch.setitem(sys.modules,name,module);return module

@pytest.fixture
def env(monkeypatch):
 stub(monkeypatch,'kiro_crew',__path__=[])
 stub(monkeypatch,'kiro_crew.apps',__path__=[])
 stub(monkeypatch,'kiro_crew.config',__path__=[])
 stub(monkeypatch,'kiro_crew.dashboard',__path__=[])
 manager=stub(monkeypatch,'kiro_crew.apps.manager',is_app_enabled=lambda _:True)
 stub(monkeypatch,'kiro_crew.dashboard.handlers',__path__=[])
 async def require_owner(request, operation):
  return None if request.get('user')=='test-owner' else web.json_response({'error':'owner required'},status=403)
 stub(monkeypatch,'kiro_crew.dashboard.handlers._shared',require_owner_dashboard_request=require_owner)
 origin=stub(monkeypatch,'kiro_crew.dashboard.origin',check_origin=lambda req,**kw:req.headers.get('Origin')=='http://native.test')
 monkeypatch.setattr(R,'_registered',lambda _:registry())
 @web.middleware
 async def claims(req,handler):
  # Represents authenticated claims provided by Core. NOT a production auth route.
  kind=req.headers.get('X-Test-Caller','owner')
  if kind!='anonymous':req['user']='test-owner'
  if kind=='app':req['app']='venture-control'
  if kind=='other-app':req['app']='foreign'
  if kind=='internal':req['internal_auth']=True
  return await handler(req)
 def app(state=None):
  result=web.Application(middlewares=[claims]);result['state']=state or State()
  result.router.add_get('/workspace',R.index)
  result.router.add_post('/workspace/preview',R.preview)
  result.router.add_post('/workspace/apply',R.apply)
  return result
 return types.SimpleNamespace(app=app,manager=manager,origin=origin)

@pytest.mark.parametrize('kind,status',[('anonymous',401),('app',403),('other-app',403),('internal',403)])
def test_nonowner_requests_blocked_before_registration(env,monkeypatch,kind,status):
 probe=Mock(side_effect=AssertionError('must not inspect registrations'))
 monkeypatch.setattr(R,'_registered',probe)
 async def run():
  async with TestClient(TestServer(env.app())) as c:
   r=await c.post('/workspace/preview',json={},headers={'X-Test-Caller':kind,'Origin':'http://native.test'})
   assert r.status==status
  probe.assert_not_called()
 asyncio.run(run())

@pytest.mark.parametrize('header',['X-Internal-Secret','X-Session-Key'])
def test_internal_header_not_native_owner(env,header):
 async def run():
  async with TestClient(TestServer(env.app())) as c:
   r=await c.post('/workspace/preview',json={},headers={header:'test-only','Origin':'http://native.test'})
   assert r.status==403
 asyncio.run(run())

@pytest.mark.parametrize('origin',['','https://foreign.test'])
def test_origin_required(env,origin):
 async def run():
  async with TestClient(TestServer(env.app())) as c:
   r=await c.post('/workspace/preview',json={},headers={'Origin':origin})
   assert r.status==403
 asyncio.run(run())

def test_disabled_app_blocks_native_owner(env):
 env.manager.is_app_enabled=lambda _:False
 async def run():
  async with TestClient(TestServer(env.app())) as c:
   r=await c.post('/workspace/preview',json={},headers={'Origin':'http://native.test'})
   assert r.status==403
 asyncio.run(run())

@pytest.mark.parametrize('body',[[],{'approve':True},{'after':[]},{'mounts':[]},{'adoptions':{'x':[]}},{'mounts':{'x':''}}])
def test_unknown_or_malformed_payload(env,body):
 async def run():
  state=State()
  async with TestClient(TestServer(env.app(state))) as c:
   r=await c.post('/workspace/preview',json=body,headers={'Origin':'http://native.test'})
   assert r.status==409 and (await r.json())['status']=='blocked'
   assert not state.rows
 asyncio.run(run())

def test_malformed_large_and_wrong_media_type(env):
 async def run():
  async with TestClient(TestServer(env.app())) as c:
   for data,ctype,expected in [('{bad','application/json',409),('x'*33000,'application/json',413),('{}','text/plain',415)]:
    r=await c.post('/workspace/preview',data=data,headers={'Origin':'http://native.test','Content-Type':ctype})
    assert r.status==expected
 asyncio.run(run())

def test_preview_then_exact_owner_apply_and_readback(env):
 async def run():
  state=State()
  async with TestClient(TestServer(env.app(state))) as c:
   headers={'Origin':'http://native.test'}
   response=await c.post('/workspace/preview',json={},headers=headers)
   assert response.status==200
   p=(await response.json())['plan'];assert not state.rows
   payload={'plan_sha256':p['plan_sha256']}
   response=await c.post('/workspace/apply',json=payload,headers=headers)
   body=await response.json()
   assert response.status==200 and body['status']=='applied'
   assert body['aws_actions'] is False and body['agents_dispatched'] is False
   assert len(state.rows)==2 and state.writes==1
   response=await c.post('/workspace/apply',json=payload,headers=headers)
   assert response.status==200 and state.writes==1
 asyncio.run(run())

def test_stale_preview_and_corrupted_digest_are_rejected(env):
 async def run():
  state=State()
  async with TestClient(TestServer(env.app(state))) as c:
   headers={'Origin':'http://native.test'}
   r=await c.post('/workspace/preview',json={},headers=headers);p=(await r.json())['plan']
   state.rows.append({'id':'new','name':'Owner addition','parent_id':''})
   for digest in (p['plan_sha256'],'f'*64,'not-a-sha'):
    r=await c.post('/workspace/apply',json={'plan_sha256':digest},headers=headers)
    assert r.status==409
   assert state.rows==[{'id':'new','name':'Owner addition','parent_id':''}]
 asyncio.run(run())

def test_owner_mount_preserves_existing_manual_venture_history(env):
 async def run():
  state=State();state.rows=[{'id':'manual','name':'Venture client work','default_agent':'my-choice','parent_id':''},
                           {'id':'child','name':'Saved chat grouping','parent_id':'manual'}]
  async with TestClient(TestServer(env.app(state))) as c:
   h={'Origin':'http://native.test'};args={'mounts':{'manual':'conductor'}}
   r=await c.post('/workspace/preview',json=args,headers=h);p=(await r.json())['plan']
   assert not p['unowned_candidates']
   r=await c.post('/workspace/apply',json={**args,'plan_sha256':p['plan_sha256']},headers=h)
   assert r.status==200
   manual=next(r for r in state.rows if r['id']=='manual')
   assert manual['name']=='Venture client work' and manual['default_agent']=='my-choice'
   assert not manual.get('owner_app') and manual['parent_id']
   assert next(r for r in state.rows if r['id']=='child')['parent_id']=='manual'
 asyncio.run(run())

def test_registration_errors_and_disk_failures_never_report_success(env,monkeypatch):
 async def run():
  state=State()
  async with TestClient(TestServer(env.app(state))) as c:
   h={'Origin':'http://native.test'}
   r=await c.post('/workspace/preview',json={},headers=h);p=(await r.json())['plan']
   state.fail=True
   r=await c.post('/workspace/apply',json={'plan_sha256':p['plan_sha256']},headers=h)
   assert r.status==409 and not state.rows
   monkeypatch.setattr(R,'_registered',Mock(side_effect=R.LayoutError('missing app')))
   r=await c.post('/workspace/preview',json={},headers=h)
   assert r.status==409
 asyncio.run(run())

def test_html_and_route_registration(env,monkeypatch):
 async def run():
  async with TestClient(TestServer(env.app())) as c:
   r=await c.get('/workspace')
   assert r.status==200 and r.content_type=='text/html'
   assert 'Preview exact changes' in await r.text()
   assert r.headers['Cache-Control']=='no-store'
 asyncio.run(run())
 stub(monkeypatch,'kiro_crew.apps.route_registry',AppRoute=lambda *x:x)
 assert [r[:2] for r in R.register_routes()]==[('GET','/workspace'),('GET','/workspace/snapshot'),('POST','/workspace/preview'),('POST','/workspace/apply')]

@pytest.fixture
def registration(monkeypatch,tmp_path):
 stub(monkeypatch,'kiro_crew',__path__=[]);stub(monkeypatch,'kiro_crew.apps',__path__=[]);stub(monkeypatch,'kiro_crew.config',__path__=[])
 roots={};manifests={};inst=tmp_path/'registered';inst.mkdir()
 for app,names in registry().items():
  root=tmp_path/app;root.mkdir();roots[app]=root;paths=[]
  for name in sorted(names):
   rel=name+'.json';paths.append(rel);(root/rel).write_text(json.dumps({'name':name}))
   (inst/(app+'--'+name+'.json')).write_text(json.dumps({'name':name}))
  manifests[app]=types.SimpleNamespace(name=app,agents=paths,validate=lambda _:[])
 manager=stub(monkeypatch,'kiro_crew.apps.manager',get_app=lambda _:{'enabled':True,'resources':'gateway'})
 bridges=stub(monkeypatch,'kiro_crew.apps.bridges',_registration_source=lambda app:(manifests[app],roots[app]))
 execution=stub(monkeypatch,'kiro_crew.apps.execution',app_execution_denied=lambda *a,**k:None)
 stub(monkeypatch,'kiro_crew.config.paths',kiro_agents_dir=lambda:inst)
 return types.SimpleNamespace(roots=roots,manifests=manifests,inst=inst,manager=manager,bridges=bridges,execution=execution)

def test_exact_registration_snapshot(registration):
 assert R._registered(LAYOUT)==registry()

@pytest.mark.parametrize('bad',['disabled','uninstalled','self-managed','denied','manifest','missing','duplicate','name','escape'])
def test_invalid_registration_fails_closed(registration,bad,tmp_path):
 f=registration
 if bad=='disabled':f.manager.get_app=lambda _:{'enabled':False}
 if bad=='uninstalled':f.manager.get_app=lambda _:None
 if bad=='self-managed':f.manager.get_app=lambda _:{'enabled':True,'resources':'app'}
 if bad=='denied':f.execution.app_execution_denied=lambda *a,**k:'denied'
 if bad=='manifest':f.manifests['venture-control'].validate=lambda _:['bad']
 # Venture 0.13.0: the layout names no AWS role, so these cases break a Venture role instead
 # (0.18.0: the conductor, the one role the layout names).
 if bad=='missing':(f.inst/'venture-control--venture-control-conductor.json').unlink()
 if bad=='duplicate':(f.inst/'evil--venture-control-conductor.json').write_text('{"name":"venture-control-conductor"}')
 if bad=='name':(f.inst/'venture-control--venture-control-conductor.json').write_text('{"name":"different"}')
 if bad=='escape':
  (tmp_path/'outside.json').write_text('{"name":"venture-control-conductor"}');f.manifests['venture-control'].agents=['../outside.json']
 with pytest.raises((R.LayoutError,ValueError,OSError)):R._registered(LAYOUT)
