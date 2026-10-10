"""A real aiohttp boundary with synthetic native service functions.

These verify delegation, denial, identity preservation and data contracts. They
are NOT live KiroCrew integration or on-device authorization acceptance.
"""
import asyncio
import importlib
import json
from pathlib import Path
import sys
import types
from unittest.mock import AsyncMock

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import pytest

ROOT=Path(__file__).parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
R=importlib.import_module('records.routes')
F=importlib.import_module('records.finance')


def scenario_input():
 return {'name':'Test owner scenario','currency':'EUR','opening_cash':'1000','monthly_revenue':'100','monthly_cost':'200','months':6,'assumptions':['Constant inputs'],'sources':['Owner estimate, unverified']}


@pytest.fixture
def harness(monkeypatch):
 owner=types.ModuleType('kiro_crew.dashboard.handlers._shared')
 async def require_owner(request,operation):
  return None if request.get('user')=='owner' else web.json_response({'error':'not owner'},status=403)
 owner.require_owner_dashboard_request=require_owner
 manager=types.ModuleType('kiro_crew.apps.manager');manager.is_app_enabled=lambda name:True
 origin=types.ModuleType('kiro_crew.dashboard.origin');origin.check_origin=lambda request,**kw:request.headers.get('Origin')=='https://owner.invalid'
 monkeypatch.setitem(sys.modules,'kiro_crew.dashboard.handlers._shared',owner)
 monkeypatch.setitem(sys.modules,'kiro_crew.apps.manager',manager)
 monkeypatch.setitem(sys.modules,'kiro_crew.dashboard.origin',origin)
 calls=[];artifacts={}
 async def default(key,request):
  calls.append((key,dict(request.query),request.get('user'),dict(request.headers),dict(request.match_info)))
  if key=='artifacts':return web.json_response({'artifacts':list(artifacts.values())})
  if key=='artifact':
   item=artifacts.get(request.match_info['slug'])
   return web.json_response(item if item else {'error':'absent'},status=200 if item else 404)
  if key=='save_artifact':
   body=await request.json()
   if body['slug'] in artifacts:return web.json_response({'error':'exists'},status=409)
   row={**body,'version':1,'updated_at':'2026-01-01T00:00:00Z'};artifacts[body['slug']]=row
   return web.json_response(row,status=201)
  if key=='tasks':return web.json_response({'available':True,'tasks':[{'id':'t1','lane':request.query['lane'],'state':'completed'}]})
  if key=='knowledge':return web.json_response({'items':[{'id':'k1','title':'Evidence','source_id':request.query['source_id'],'summary':'Saved evidence','status':'reviewed'}],'total':1})
  if key=='sources':return web.json_response({'sources':[{'id':'s1','name':'Public source','source_type':'document','properties':{'credential':'never-return-this'}}]})
  raise AssertionError(key)
 responses={}
 def resolve(key):
  async def handler(request):
   if key in responses:return await responses[key](request)
   return await default(key,request)
  return handler
 monkeypatch.setattr(R,'_handler',resolve)
 @web.middleware
 async def auth(request,handler):
  if request.headers.get('Test-User'):request['user']=request.headers['Test-User']
  if request.headers.get('Test-App'):request['app']=request.headers['Test-App']
  if request.headers.get('Test-Internal'):request['internal_auth']=True
  request['unchanged-claim']='sentinel'
  return await handler(request)
 async def client():
  app=web.Application(middlewares=[auth]);app['state']={'test':'state'}
  app.router.add_get('/artifacts',R.artifacts)
  app.router.add_get('/sources',R.sources)
  app.router.add_get('/knowledge',R.knowledge)
  app.router.add_get('/tasks',R.tasks)
  app.router.add_post('/finance',R.create_scenario)
  app.router.add_get('/finance/{slug}',R.scenario)
  c=TestClient(TestServer(app));await c.start_server();return c
 return client,calls,artifacts,responses


def run(harness,fn):
 async def go():
  client=await harness[0]()
  try:await fn(client)
  finally:await client.close()
 asyncio.run(go())


@pytest.mark.parametrize('headers',[{}, {'Test-User':'not-owner'}, {'Test-User':'owner','Test-App':'venture-control'}, {'Test-User':'owner','Test-Internal':'yes'}, {'Test-User':'owner','X-Internal-Secret':'not-a-real-secret'}])
def test_non_owner_or_machine_call_cannot_read(harness,headers):
 async def check(c):
  response=await c.get('/artifacts',headers=headers)
  assert response.status in (401,403)
  assert not harness[1]
 run(harness,check)


def test_artifact_read_is_live_and_not_a_static_register(harness):
 harness[2]['report']={'slug':'report','name':'Report','version':5,'tags':['venture:research'],'kind':'markdown'}
 async def check(c):
  response=await c.get('/artifacts?module=research',headers={'Test-User':'owner'})
  data=await response.json();assert response.status==200 and data['status']=='live'
  assert data['items'][0]['version']==5 and data['items'][0]['slug']=='report'
  assert data['origin']=='native-artifacts' and not data['agent_access_proven']
  assert harness[1][0][0:3]==('artifacts',{'tag':'venture:research'},'owner')
 run(harness,check)


def test_empty_and_unavailable_are_different(harness):
 async def unavailable(req):return web.json_response({'available':False,'tasks':[]})
 harness[3]['tasks']=unavailable
 async def check(c):
  a=await (await c.get('/artifacts',headers={'Test-User':'owner'})).json()
  b=await c.get('/tasks?lane=lane-a',headers={'Test-User':'owner'});bad=await b.json()
  assert a['status']=='empty' and a['items']==[]
  assert b.status==503 and bad['status']=='unavailable' and bad['items'] is None
 run(harness,check)


@pytest.mark.parametrize('path',['/knowledge','/tasks'])
def test_missing_scope_never_falls_back_to_global_read(harness,path):
 async def check(c):
  r=await c.get(path,headers={'Test-User':'owner'});data=await r.json()
  assert data['status']=='unconfigured' and data['items'] is None and not harness[1]
 run(harness,check)


def test_source_scope_and_task_lane_are_enforced(harness):
 async def check(c):
  r=await c.get('/knowledge?source_id=s1',headers={'Test-User':'owner'});d=await r.json()
  assert d['items'][0]['source_id']=='s1'
  t=await (await c.get('/tasks?lane=lane-a',headers={'Test-User':'owner'})).json()
  assert t['items'][0]['lane']=='lane-a'
  assert harness[1][0][1]=={'source_id':'s1','page':'1','limit':'50'}
 run(harness,check)


@pytest.mark.parametrize('kind,path,payload',[('knowledge','/knowledge?source_id=s1',{'items':[{'id':'k','source_id':'other'}],'total':1}),('tasks','/tasks?lane=a',{'available':True,'tasks':[{'id':'t','lane':'other'}]})])
def test_cross_scope_native_response_is_not_displayed(harness,kind,path,payload):
 async def response(req):return web.json_response(payload)
 harness[3][kind]=response
 async def check(c):
  r=await c.get(path,headers={'Test-User':'owner'});d=await r.json()
  assert r.status==503 and d['items'] is None and 'escaped' in d['error']
 run(harness,check)


@pytest.mark.parametrize('path',['/artifacts?arbitrary=1','/artifacts?module=research&module=finance','/artifacts?module=foreign','/knowledge?source_id=s1&page=0','/knowledge?source_id=s1&page=1.5','/artifacts?include_slug=../secret','/artifacts?include_slug=report&session=x'])
def test_invalid_query_refused_without_expanded_read(harness,path):
 async def check(c):
  response=await c.get(path,headers={'Test-User':'owner'})
  assert response.status in (400,503)
  assert all(call[0]!='artifact' for call in harness[1])
 run(harness,check)


def test_source_selector_never_returns_properties_or_credentials(harness):
 async def check(c):
  r=await c.get('/sources',headers={'Test-User':'owner'});text=await r.text()
  assert r.status==200 and 'Public source' in text
  assert 'properties' not in text and 'never-return-this' not in text
 run(harness,check)


def test_explicit_owner_selected_artifact_read_preserves_existing_report(harness):
 harness[2]['existing-report']={'slug':'existing-report','name':'Existing','version':5,'tags':[],'content':'unchanged'}
 async def check(c):
  r=await c.get('/artifacts?module=research&include_slug=existing-report',headers={'Test-User':'owner'})
  d=await r.json();assert d['items'][0]['version']==5 and 'content' not in d['items'][0]
  assert harness[2]['existing-report']['content']=='unchanged'
 run(harness,check)


@pytest.mark.parametrize('headers',[{'Test-User':'owner'}, {'Test-User':'owner','Origin':'https://other.invalid'}, {'Test-User':'owner','Test-App':'venture-control','Origin':'https://owner.invalid'}])
def test_scenario_mutation_requires_real_owner_and_origin(harness,headers):
 async def check(c):
  r=await c.post('/finance',headers=headers,json=scenario_input())
  assert r.status==403 and not harness[2]
 run(harness,check)


def test_scenario_saved_natively_and_retry_is_idempotent(harness):
 async def check(c):
  headers={'Test-User':'owner','Origin':'https://owner.invalid'}
  first=await c.post('/finance',headers=headers,json=scenario_input());one=await first.json()
  assert first.status==201 and one['status']=='saved-and-read-back'
  second=await c.post('/finance',headers=headers,json=scenario_input());two=await second.json()
  assert second.status==200 and two['reused_existing'] is True
  assert one['artifact']['slug']==two['artifact']['slug'] and len(harness[2])==1
  assert sum(call[0]=='save_artifact' for call in harness[1])==1
  assert one['scenario']['financial_commitment_authorized'] is False
  assert all(call[2]=='owner' for call in harness[1])
 run(harness,check)


def test_native_rejection_is_not_reported_as_saved(harness):
 async def refuse(req):return web.json_response({'error':'native refusal'},status=403)
 harness[3]['save_artifact']=refuse
 async def check(c):
  r=await c.post('/finance',headers={'Test-User':'owner','Origin':'https://owner.invalid'},json=scenario_input())
  d=await r.json();assert r.status==503 and d['status']=='unavailable' and not harness[2]
 run(harness,check)


def test_bad_scenario_rejected_before_native_write(harness):
 async def check(c):
  v=scenario_input();v['months']=True
  r=await c.post('/finance',headers={'Test-User':'owner','Origin':'https://owner.invalid'},json=v)
  assert r.status==400 and not harness[1]
 run(harness,check)


def test_invalid_native_json_does_not_become_empty_success(harness):
 async def invalid(req):return web.Response(body=b'not-json',content_type='application/json')
 harness[3]['artifacts']=invalid
 async def check(c):
  r=await c.get('/artifacts',headers={'Test-User':'owner'});d=await r.json()
  assert r.status==503 and d['items'] is None
 run(harness,check)


def test_native_request_view_preserves_claims_and_headers():
 class Req(dict):
  headers={'Authorization':'test-owned-credential','X-Session-Key':'dashboard:ui'}
  content_type='application/json';content_length=1;can_read_body=True;app={'state':'real-existing-state'}
 original=Req(user='owner',restricted=True)
 view=R.NativeRequestView(original,path='/api/artifacts',query={'tag':'venture'},body={'name':'example'})
 assert view['user']=='owner' and view['restricted'] is True and view.app is original.app
 assert view.headers['Authorization']==original.headers['Authorization']
 assert view.headers['X-Session-Key']=='dashboard:ui'
 assert dict(original)=={'user':'owner','restricted':True}
 assert asyncio.run(view.json())=={'name':'example'}


def test_unknown_handler_cannot_be_selected_by_user():
 assert set(R.NATIVE)=={'artifacts','artifact','save_artifact','tasks','knowledge','sources'}
 assert all('delete' not in name for _,name,_ in R.NATIVE.values())

@pytest.mark.parametrize('header',['agent-session','wf-pool:probe:1'])
def test_session_specific_header_cannot_borrow_dashboard_owner(harness,header):
 async def check(c):
  r=await c.get('/artifacts',headers={'Test-User':'owner','X-Session-Key':header})
  assert r.status==403 and not harness[1]
 run(harness,check)


def test_bound_dashboard_header_remains_supported(harness):
 async def check(c):
  r=await c.get('/sources',headers={'Test-User':'owner','X-Session-Key':'dashboard:ui'})
  assert r.status==200 and harness[1][0][3]['X-Session-Key']=='dashboard:ui'
 run(harness,check)

@pytest.mark.parametrize('endpoint',['/artifacts?include_slug=requested','/finance/requested'])
def test_native_detail_cannot_substitute_another_identity(harness,endpoint):
 async def wrong(req):return web.json_response({'slug':'other','name':'Other','tags':['venture:finance'],'content':json.dumps(F.calculate(scenario_input()))})
 harness[3]['artifact']=wrong
 async def check(c):
  r=await c.get(endpoint,headers={'Test-User':'owner'});d=await r.json()
  assert r.status==503 and d['status']=='unavailable'
 run(harness,check)


def test_scenario_id_mismatch_does_not_claim_a_successful_save(harness):
 async def wrong(req):return web.json_response({'slug':'other','name':'Other','tags':['venture:finance'],'content':json.dumps(F.calculate(scenario_input()))})
 harness[3]['artifact']=wrong
 async def check(c):
  r=await c.post('/finance',headers={'Test-User':'owner','Origin':'https://owner.invalid'},json=scenario_input())
  d=await r.json();assert r.status==503 and d['status']=='unavailable'
  assert not any(call[0]=='save_artifact' for call in harness[1])
 run(harness,check)


def test_full_task_page_does_not_invent_a_complete_total(harness):
 async def many(req):return web.json_response({'available':True,'tasks':[{'id':f't{i}','lane':'a'} for i in range(200)]})
 harness[3]['tasks']=many
 async def check(c):
  r=await c.get('/tasks?lane=a',headers={'Test-User':'owner'});d=await r.json()
  assert r.status==200 and d['returned_count']==200 and d['total'] is None
  assert d['truncated'] and d['count_exact'] is False
 run(harness,check)

@pytest.mark.parametrize('bad',['venture:research',{'0':'venture:research'},[None]])
def test_malformed_tags_not_used_as_a_scope(harness,bad):
 harness[2]['report']={'slug':'report','tags':bad,'name':'Invalid tags'}
 async def check(c):
  r=await c.get('/artifacts?module=research',headers={'Test-User':'owner'})
  assert r.status==503 and (await r.json())['items'] is None
 run(harness,check)


def test_native_source_list_response_shape_used_by_real_core(harness):
 async def native_list(req):return web.json_response([{'id':'source-1','name':'One','source_type':'document','properties':{'not':'exposed'}}])
 harness[3]['sources']=native_list
 async def check(c):
  r=await c.get('/sources',headers={'Test-User':'owner'});d=await r.json()
  assert d['items'][0]['id']=='source-1' and 'properties' not in d['items'][0]
 run(harness,check)


def test_scenario_post_conflict_is_read_back_never_overwritten(harness):
 async def create_elsewhere(req):
  body=await req.json();harness[2][body['slug']]={**body,'version':1}
  return web.json_response({'error':'concurrent create'},status=409)
 harness[3]['save_artifact']=create_elsewhere
 async def check(c):
  r=await c.post('/finance',headers={'Test-User':'owner','Origin':'https://owner.invalid'},json=scenario_input())
  d=await r.json();assert r.status==200 and d['reused_existing'] is True and len(harness[2])==1
 run(harness,check)


def test_native_timeout_is_explicit_not_empty_success(harness,monkeypatch):
 monkeypatch.setattr(R,'TIMEOUT',0.001)
 async def slow(req):await asyncio.sleep(1);return web.json_response({'artifacts':[]})
 harness[3]['artifacts']=slow
 async def check(c):
  r=await c.get('/artifacts',headers={'Test-User':'owner'});d=await r.json()
  assert r.status==503 and d['items'] is None and 'timed out' in d['error']
 run(harness,check)


# --- R13 hardening: client errors are 400, owner data is never cached, Python text never leaks.

@pytest.mark.parametrize('path',['/knowledge?source_id=s1&page=\u00b2','/artifacts?arbitrary=1','/artifacts?module=foreign'],
                         ids=['superscript-page','unknown-field','unknown-module'])
def test_client_mistake_is_rejected_400_not_an_outage(harness,path):
 async def check(c):
  r=await c.get(path,headers={'Test-User':'owner'});d=await r.json()
  assert r.status==400 and d['status']=='rejected' and d['items'] is None and not harness[1]
 run(harness,check)


def test_null_native_total_is_not_a_type_error(harness):
 async def no_total(req):return web.json_response({'items':[{'id':'k','source_id':'s1'}],'total':None})
 harness[3]['knowledge']=no_total
 async def check(c):
  r=await c.get('/knowledge?source_id=s1',headers={'Test-User':'owner'});d=await r.json()
  assert r.status==200 and d['status']=='live' and d['truncated'] is False
 run(harness,check)


@pytest.mark.parametrize('path',['/sources','/tasks?lane=lane-a','/tasks','/knowledge?source_id=s1','/knowledge','/artifacts?arbitrary=1'])
def test_every_records_response_is_no_store(harness,path):
 async def check(c):
  r=await c.get(path,headers={'Test-User':'owner'})
  assert r.headers.get('Cache-Control')=='no-store'
 run(harness,check)


def test_scenario_save_and_read_are_no_store(harness):
 async def check(c):
  h={'Test-User':'owner','Origin':'https://owner.invalid'}
  saved=await c.post('/finance',headers=h,json=scenario_input())
  assert saved.headers.get('Cache-Control')=='no-store'
  slug=(await saved.json())['artifact']['slug']
  read=await c.get('/finance/'+slug,headers={'Test-User':'owner'})
  assert read.status==200 and read.headers.get('Cache-Control')=='no-store'
 run(harness,check)


def test_deeply_nested_scenario_body_is_rejected_not_a_500(harness):
 async def check(c):
  body='['*60000+']'*60000
  r=await c.post('/finance',headers={'Test-User':'owner','Origin':'https://owner.invalid','Content-Type':'application/json'},data=body)
  assert r.status==400 and (await r.json())['status']=='rejected' and not harness[1]
 run(harness,check)


def test_corrupt_stored_scenario_on_save_is_a_readback_failure_not_client_error(harness):
 async def corrupt(req):
  return web.json_response({'slug':req.match_info['slug'],'name':'x','tags':['venture:finance'],'content':'not json'})
 harness[3]['artifact']=corrupt
 async def check(c):
  r=await c.post('/finance',headers={'Test-User':'owner','Origin':'https://owner.invalid'},json=scenario_input())
  d=await r.json();assert r.status==503 and d['status']=='unavailable' and 'read back' in d['error']
 run(harness,check)


def test_python_exception_text_is_not_shown_to_the_browser():
 response=R._failure(TypeError("'>' not supported between instances of 'NoneType' and 'int'"))
 body=json.loads(response.body)
 assert response.status==503 and 'NoneType' not in body['error']
 assert R._failure(R.ReadbackError('native tasks service is unavailable')).body.decode().count('native tasks service')==1
