"""Real planner/transaction code with synthetic native folder snapshots."""
import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import AsyncMock
import pytest

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('single_package_layout_under_test',ROOT/'workspace/layout.py')
L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
LAYOUT=json.loads((ROOT/'workspace/layout.v1.json').read_text())
def regs():
 d={}
 for n in LAYOUT['nodes']:d.setdefault(n['app'],set()).add(n['agent'])
 return d

def plan(rows,**kw):return L.plan_layout(rows,LAYOUT,registered=regs(),**kw)
class State:
 def __init__(self,rows=(),fail=False):self.rows=copy.deepcopy(list(rows));self.lock=asyncio.Lock();self.writes=0;self.pushes=0;self.fail=fail
 async def mutate_folders(self,fn):
  async with self.lock:
   before=copy.deepcopy(self.rows);changed,result=fn(self.rows)
   if changed:
    if self.fail:self.rows=before;raise OSError('synthetic persistence failure')
    self.writes+=1
   return result
 def push_slots_update(self):self.pushes+=1
async def apply(state,p,**kw):return await L.apply_layout(state,p,layout=LAYOUT,registered=regs(),authorize=AsyncMock(return_value=True),**kw)

# Venture 0.13.0: the shipped layout has no AWS node (software-engineering-control owns AWS and its folders).
# The planner keeps its optional-role path; these tests prove it on the 0.12.0 AWS node added back.
AWS_NODE={'key':'aws-deploy','name':'AWS & Deployment','parent':'venture','agent':'aws-operator-swe',
          'app':'software-engineering-control'}
def with_aws():
 layout=copy.deepcopy(LAYOUT);layout['nodes'].append(dict(AWS_NODE));return layout

def test_one_package_roles_and_shared_aws():
 assert {n['app'] for n in LAYOUT['nodes']}=={'venture-control'}
 assert len(LAYOUT['nodes'])==2  # R21: four new folders; Venture 0.12.0: three gone; 0.13.0: one per area; 0.18.0: tags, two nodes
 assert next(n for n in LAYOUT['nodes'] if n['key']=='conductor')['app']=='venture-control'
 assert 'software-engineering-control' in L.APPS and L.AWS_APP=='software-engineering-control'

def test_empty_tree_has_one_root_and_explicit_defaults():
 p=plan([])
 assert len(p['after'])==2
 roots=[r for r in p['after'] if not r['parent_id']]
 assert len(roots)==1 and roots[0]['name']=='Venture'
 assert all(r['default_agent'] for r in p['after'])
 assert not p['permissions_changed'] and not p['execution_authorized']

def test_manual_root_reused_without_ownership_or_default_changes():
 rows=[{'id':'old','name':'Venture','parent_id':'','default_agent':'','custom':'retain','tags':['user']},
       {'id':'chat-group','name':'Existing conversations','parent_id':'old'}]
 p=plan(rows,anchors={'venture':'old'})
 old=next(r for r in p['after'] if r['id']=='old')
 assert not old.get('owner_app') and old['default_agent']=='' and old['custom']=='retain'
 assert old['parent_id']=='' and len([r for r in p['after'] if r['name']=='Venture'])==1
 assert next(r for r in p['after'] if r['id']=='chat-group')==rows[1]
 assert L._inheritance(rows,'chat-group')==L._inheritance(p['after'],'chat-group')
 assert next(r for r in p['after'] if r.get('workspace_key')=='conductor')['default_agent']=='venture-control-conductor'
 assert next(r for r in p['default_readback'] if r['key']=='venture')['status']=='existing-context-preserved'
 assert rows[0].get('workspace_key') is None

def test_matching_name_requires_explicit_selection_not_duplicate():
 with pytest.raises(L.LayoutError,match='anchor'):plan([{'id':'v','name':'Venture','parent_id':''}])

def test_existing_subfolder_reused_and_custom_context_preserved():
 # Venture 0.18.0: the one sub-folder the layout makes is Conductor.
 rows=[{'id':'v','name':'Venture','parent_id':''}, {'id':'r','name':'Conductor','parent_id':'v','default_agent':'my-specialist','hidden':True}]
 with pytest.raises(L.LayoutError,match='anchor'):plan(rows,anchors={'venture':'v'})
 p=plan(rows,anchors={'venture':'v','conductor':'r'})
 assert len([r for r in p['after'] if r['name']=='Conductor'])==1
 r=next(r for r in p['after'] if r['id']=='r')
 assert r['default_agent']=='my-specialist' and r['hidden'] and not r.get('owner_app')

@pytest.mark.parametrize('default',['','default','some-other-role'])
def test_no_default_priming_required(default):
 p=plan([{'id':'v','name':'Venture','parent_id':'','default_agent':default}],anchors={'venture':'v'})
 assert next(r for r in p['after'] if r['id']=='v')['default_agent']==default


def test_old_root_mount_plan_is_explicitly_rejected():
 with pytest.raises(L.LayoutError,match='nest'):plan([{'id':'v','name':'Venture','default_agent':'chief-of-staff'}],mounts={'v':'venture'})


def test_saved_replay_and_fresh_preview_are_both_idempotent():
 async def run():
  rows=[{'id':'v','name':'Venture','parent_id':''}]
  kw={'anchors':{'venture':'v'}};p=plan(rows,**kw);state=State(rows)
  assert (await apply(state,p,**kw))['status']=='applied'
  assert (await apply(state,p,**kw))['status']=='unchanged'
  fresh=plan(state.rows,**kw)
  assert fresh['changes']==[]
  assert (await apply(state,fresh,**kw))['status']=='unchanged'
  assert state.writes==1
 asyncio.run(run())


def test_repeat_non_root_mount_is_idempotent():
 rows=[{'id':'x','name':'Prior business','parent_id':'','default_agent':'specific'}]
 p=plan(rows,mounts={'x':'conductor'})
 assert plan(p['after'],mounts={'x':'conductor'})['changes']==[]


def test_no_automatic_mounts_from_app_owner_alone():
 rows=[{'id':'x','name':'Old finance','owner_app':'venture-finance','parent_id':''}]
 p=plan(rows)
 assert next(r for r in p['after'] if r['id']=='x')==rows[0]

@pytest.mark.parametrize('owner',['learning-hub','apple-engineering-control','unrelated'])
def test_foreign_owner_cannot_be_anchored(owner):
 with pytest.raises(L.LayoutError,match='borrow'):plan([{'id':'x','name':'Venture','owner_app':owner}],anchors={'venture':'x'})


def test_legacy_module_root_is_left_alone_and_cannot_be_anchored():
 # Venture 0.18.0: no layout node is a module's, so a retired module's root is another app's folder.
 rows=[{'id':'r','name':'Research','owner_app':'venture-research','default_agent':'research-opportunity-lead'}]
 assert next(r for r in plan(rows)['after'] if r['id']=='r')==rows[0]
 for key in ('venture','conductor'):
  with pytest.raises(L.LayoutError,match='borrow'):plan(rows,anchors={key:'r'})
 with pytest.raises(L.LayoutError,match='unknown workspace key'):plan(rows,anchors={'research':'r'})

@pytest.mark.parametrize('field,value',[('default_agent','other'),('project_dir','/a'),('tags',['t'])])
def test_existing_inherited_context_cannot_change(field,value):
 rows=[{'id':'v','name':'Venture','parent_id':'',field:value},
       {'id':'r','name':'Front desk','parent_id':'','owner_app':'venture-control','default_agent':'venture-control-conductor'}]
 # For a default_agent only, the front desk already has its own explicit agent;
 # the move is safe. A missing boundary would be blocked.
 if field=='default_agent':rows[1].pop('default_agent')
 with pytest.raises(L.LayoutError,match='inherited'):plan(rows,anchors={'venture':'v','conductor':'r'})

@pytest.mark.parametrize('value',[None,{},[False],[{'id':'x'},{'id':'x'}],[{'id':'x','parent_id':'x'}],[{'id':'x','parent_id':'absent'}],[{'id':'x','tags':'secret'}],[{'id':'x','order':True}]])
def test_malformed_snapshot_fails(value):
 with pytest.raises(L.LayoutError):plan(value)

@pytest.mark.parametrize('kw',[{'anchors':{'unknown':'x'}},{'anchors':{'conductor':'x','venture':'x'}},{'anchors':{'venture':'none'}},{'anchors':{'venture':'x'},'adoptions':{'venture':'x'}},{'anchors':{'venture':'x'},'mounts':{'x':'conductor'}}])
def test_invalid_selections_fail(kw):
 with pytest.raises(L.LayoutError):plan([{'id':'x','name':'Venture'}],**kw)


def test_optional_aws_does_not_force_another_venture_install():
 layout=with_aws()
 p=L.plan_layout([],layout,registered=regs())
 assert len(p['after'])==2 and len(p['unavailable_optional_roles'])==1
 assert not any(row.get('default_agent')=='aws-operator-swe' for row in p['after'])
 r=regs();r['software-engineering-control']={'aws-operator-swe'}
 assert len(L.plan_layout([],layout,registered=r)['after'])==3


def test_missing_own_role_blocks():
 r=regs();r['venture-control'].remove('venture-control-conductor')
 with pytest.raises(L.LayoutError,match='registration'):L.plan_layout([],LAYOUT,registered=r)


def test_snapshot_drift_cannot_overwrite_concurrent_folder():
 async def run():
  p=plan([]);s=State([{'id':'new','name':'Unrelated'}])
  with pytest.raises(L.LayoutError,match='snapshot'):await apply(s,p)
  assert s.rows==[{'id':'new','name':'Unrelated'}]
 asyncio.run(run())

@pytest.mark.parametrize('kind',['ownership','default','name','deletion','injected-folder'])
def test_rehashed_tampered_plan_still_refused(kind):
 async def run():
  rows=[{'id':'v','name':'Venture','parent_id':''}];s=State(rows);kw={'anchors':{'venture':'v'}};p=plan(rows,**kw)
  r=next(r for r in p['after'] if r['id']=='v')
  if kind=='ownership':r['owner_app']='venture-control'
  if kind=='default':r['default_agent']='chief-of-staff'
  if kind=='name':r['name']='Renamed'
  if kind=='deletion':p['after']=[r for r in p['after'] if r['id']!='v'];[r.update(parent_id='') for r in p['after'] if r['parent_id']=='v']
  if kind=='injected-folder':p['after'].append({'id':'evil','name':'Extra','parent_id':''})
  p['after_sha256']=L.digest(p['after']);p.pop('plan_sha256');p['plan_sha256']=L.digest(p)
  with pytest.raises(L.LayoutError):await apply(s,p,**kw)
  assert s.rows==rows and s.writes==0
 asyncio.run(run())


def test_persistence_failure_and_denial_are_not_success():
 async def run():
  p=plan([]);s=State(fail=True)
  with pytest.raises(OSError):await apply(s,p)
  assert not s.rows and not s.pushes
  for answer in (False,None,'true'):
   with pytest.raises(PermissionError):await L.apply_layout(s,p,layout=LAYOUT,registered=regs(),authorize=AsyncMock(return_value=answer))
 asyncio.run(run())
