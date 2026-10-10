"""Real HTTP + real planner, synthetic native owner and registration services."""
import asyncio
import copy
import importlib
import json
from pathlib import Path
import sys
import types
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

ROOT=Path(__file__).parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
R=importlib.import_module('workspace.routes')
LAYOUT=json.loads((ROOT/'workspace/layout.v1.json').read_text())

class State:
 def __init__(self):
  self.rows=[{'id':'existing-root','name':'Venture','parent_id':'','default_agent':'','custom':'retain'},
             {'id':'existing-research','name':'Research','parent_id':'existing-root','default_agent':'my-research-choice'},
             {'id':'saved-child','name':'Saved conversations','parent_id':'existing-research'}]
  self.lock=asyncio.Lock();self.writes=0
 async def read_folders(self,fn):
  async with self.lock:return fn(copy.deepcopy(self.rows))
 async def mutate_folders(self,fn):
  async with self.lock:
   before=copy.deepcopy(self.rows)
   try:
    changed,result=fn(self.rows)
    if changed:self.writes+=1
    return result
   except BaseException:self.rows=before;raise
 def push_slots_update(self):pass

@pytest.fixture
def native(monkeypatch):
 def stub(name,**attrs):
  module=types.ModuleType(name);module.__dict__.update(attrs);monkeypatch.setitem(sys.modules,name,module);return module
 async def owner(req,operation):return None if req.get('user')=='owner' else web.json_response({'error':'owner required'},status=403)
 stub('kiro_crew.dashboard.handlers._shared',require_owner_dashboard_request=owner)
 stub('kiro_crew.dashboard.origin',check_origin=lambda req,**kw:req.headers.get('Origin')=='https://owner.invalid')
 manager=stub('kiro_crew.apps.manager',is_app_enabled=lambda _:True)
 registry={}
 for node in LAYOUT['nodes']:registry.setdefault(node['app'],set()).add(node['agent'])
 monkeypatch.setattr(R,'_registered',lambda layout:copy.deepcopy(registry))
 @web.middleware
 async def auth(req,handler):
  kind=req.headers.get('Test-Caller','owner')
  if kind!='anonymous':req['user']='owner' if kind!='member' else 'not-owner'
  if kind=='app':req['app']='venture-control'
  if kind=='internal':req['internal_auth']=True
  return await handler(req)
 async def client(state):
  app=web.Application(middlewares=[auth]);app['state']=state
  app.router.add_get('/workspace',R.index);app.router.add_get('/workspace/snapshot',R.snapshot)
  app.router.add_post('/workspace/preview',R.preview);app.router.add_post('/workspace/apply',R.apply)
  c=TestClient(TestServer(app));await c.start_server();return c
 return client,manager

def run(native,fn):
 async def go():
  state=State();client=await native[0](state)
  try:await fn(client,state)
  finally:await client.close()
 asyncio.run(go())

@pytest.mark.parametrize('kind,status',[('anonymous',401),('member',403),('app',403),('internal',403)])
def test_real_request_claims_gate_the_entire_owner_surface(native,kind,status):
 async def check(c,state):
  for path in ('/workspace','/workspace/snapshot'):
   r=await c.get(path,headers={'Test-Caller':kind});assert r.status==status
  assert state.writes==0
 run(native,check)

@pytest.mark.parametrize('headers',[{'X-Internal-Secret':'dummy'},{'X-Session-Key':'wf-pool:test:1'},{'Origin':'https://foreign.invalid'},{}])
def test_mutation_cannot_borrow_machine_or_session_authority(native,headers):
 async def check(c,state):
  r=await c.post('/workspace/preview',json={},headers=headers)
  assert r.status==403 and state.writes==0
 run(native,check)


def test_snapshot_and_setup_are_real_read_only_views(native):
 async def check(c,state):
  r=await c.get('/workspace/snapshot');data=await r.json()
  assert data['folders']==state.rows and data['layout']==LAYOUT and data['read_only']
  page=await c.get('/workspace');text=await page.text()
  assert page.status==200 and 'Preview exact changes' in text
  assert '8a50d1ab81a2' not in text and 'existing-root' not in text
  assert state.writes==0 and page.headers['Cache-Control']=='no-store'
 run(native,check)


def test_owner_anchor_applies_without_duplication_or_default_priming(native):
 async def check(c,state):
  before=copy.deepcopy(state.rows);headers={'Origin':'https://owner.invalid','X-Session-Key':'dashboard:ui'}
  args={'anchors':{'venture':'existing-root','research':'existing-research'}}
  preview=await c.post('/workspace/preview',json=args,headers=headers)
  assert preview.status==200;plan=(await preview.json())['plan']
  assert state.rows==before and not state.writes
  result=await c.post('/workspace/apply',json={**args,'plan_sha256':plan['plan_sha256']},headers=headers)
  assert result.status==200 and (await result.json())['status']=='applied'
  assert len([row for row in state.rows if row['name']=='Venture'])==1
  assert len([row for row in state.rows if row['name']=='Research'])==1
  assert next(row for row in state.rows if row['id']=='existing-root')['default_agent']==''
  assert next(row for row in state.rows if row['id']=='existing-research')['default_agent']=='my-research-choice'
  assert next(row for row in state.rows if row['id']=='saved-child')==before[2]
  assert not next(row for row in state.rows if row['id']=='existing-root').get('owner_app')
  # A saved request replay AND fresh preview/apply must both be no-ops.
  replay=await c.post('/workspace/apply',json={**args,'plan_sha256':plan['plan_sha256']},headers=headers)
  assert replay.status==200
  fresh=(await (await c.post('/workspace/preview',json=args,headers=headers)).json())['plan']
  assert fresh['changes']==[]
  again=await c.post('/workspace/apply',json={**args,'plan_sha256':fresh['plan_sha256']},headers=headers)
  assert again.status==200 and state.writes==1
 run(native,check)


def test_old_nested_root_plan_rejected_at_http_boundary(native):
 async def check(c,state):
  r=await c.post('/workspace/preview',json={'mounts':{'existing-root':'venture'}},headers={'Origin':'https://owner.invalid'})
  assert r.status==409 and 'nest' in (await r.json())['error'] and state.writes==0
 run(native,check)


def test_stale_owner_preview_does_not_overwrite_a_new_folder(native):
 async def check(c,state):
  h={'Origin':'https://owner.invalid'};args={'anchors':{'venture':'existing-root','research':'existing-research'}}
  p=(await (await c.post('/workspace/preview',json=args,headers=h)).json())['plan']
  state.rows.append({'id':'new','name':'Unrelated later change','parent_id':''})
  r=await c.post('/workspace/apply',json={**args,'plan_sha256':p['plan_sha256']},headers=h)
  assert r.status==409 and state.writes==0 and state.rows[-1]['id']=='new'
 run(native,check)


def test_disabled_owner_package_blocks_even_authenticated_owner(native):
 native[1].is_app_enabled=lambda _:False
 async def check(c,state):
  r=await c.get('/workspace');assert r.status==403 and state.writes==0
 run(native,check)

@pytest.mark.parametrize('body',[{'approve':True},{'after':[]},{'anchors':{'venture':[]}},[],{'anchors':'all'}])
def test_untrusted_state_or_approval_fields_never_reach_transaction(native,body):
 async def check(c,state):
  r=await c.post('/workspace/preview',json=body,headers={'Origin':'https://owner.invalid'})
  assert r.status==409 and state.writes==0
 run(native,check)


def test_host_metadata_loss_is_not_a_verified_folder_success(native):
 async def check(c,state):
  original=state.mutate_folders
  async def losing(fn):
   result=await original(fn)
   # Simulate a host persistence/normalization mismatch, not real Core behavior.
   for row in state.rows:row.pop('workspace_anchor',None)
   return result
  state.mutate_folders=losing
  h={'Origin':'https://owner.invalid'};args={'anchors':{'venture':'existing-root','research':'existing-research'}}
  p=(await (await c.post('/workspace/preview',json=args,headers=h)).json())['plan']
  response=await c.post('/workspace/apply',json={**args,'plan_sha256':p['plan_sha256']},headers=h)
  data=await response.json()
  assert response.status==409 and data['status']=='applied-readback-mismatch'
  assert data['native_readback_verified'] is False
 run(native,check)
