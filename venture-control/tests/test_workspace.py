"""Source-only coverage and owner-authorized layout regression tests."""
from __future__ import annotations
import asyncio
import copy
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
from unittest.mock import AsyncMock
import pytest
ROOT=Path(__file__).parents[1]
def load(name):
 spec=importlib.util.spec_from_file_location('venture_workspace_'+name,ROOT/'workspace'/f'{name}.py')
 module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
 return module
L=load('layout'); C=load('coverage')
LAYOUT=json.loads((ROOT/'workspace/layout.v1.json').read_text())
CATALOG=json.loads((ROOT/'workspace/coverage.v1.json').read_text())
NOW=datetime(2026,9,18,12,tzinfo=timezone.utc)
def registered():
 result={}
 for n in LAYOUT['nodes']:result.setdefault(n['app'],set()).add(n['agent'])
 return result

async def apply(state, plan, **kwargs):
 return await L.apply_layout(state, plan, layout=LAYOUT, registered=registered(), **kwargs)

def inventory(area='aws'):
 scope={'account':'123456789012','region':'eu-west-1'} if area=='aws' else {'repository':'example/project','project':'test-only'}
 return {'candidate_sha':'a'*40,'collected_at':NOW.isoformat(),'complete':True,
         'targets':[{'id':'test-scope','area':area,'scope':scope,'services':['s3'] if area=='aws' else [],
                     **({'resources':[], 'empty_services':['s3']} if area=='aws' else {})}]}

def evidence(inv):
 missing=C.assess(CATALOG,inv,[],now=NOW)['gaps']; by_id={t['id']:t for t in inv['targets']}
 owner={d['id']:d['owner'] for d in CATALOG['domains']}
 return [dict(target=g['target'],check=g['check'],candidate_sha=inv['candidate_sha'],
              scope_sha256=C.sha(by_id[g['target']]),status='PASS',observed_at=NOW.isoformat(),
              reviewer=owner.get(g['check'].split('/')[0],'aws-operator-swe'),implementer='different-implementer',
              artifact_sha256='b'*64,receipt='host-receipt-not-authenticated-in-tests',exception_reason='')
         for g in missing]

def test_one_workspace_and_coverage_counts():
 # R21 2026-10-08: + Product & Design/Apple, Operations & Admin, People & Contractors, Data & Metrics.
 # Venture 0.12.0 (2026-11-08): - Product & Design/Apple, Web & AWS Engineering/Frontend and Backend & Data.
 # Venture 0.13.0 (2026-11-08): one folder per area (data/roster.v1.json folderMoves): 18 -> 8 nodes, and
 # the AWS & Deployment node left (software-engineering-control owns AWS and its folders).
 # Venture 0.18.0: tags replace the area folders: 8 -> 2 nodes (Venture and Venture/Conductor).
 assert len(LAYOUT['nodes'])==2
 assert {n['app'] for n in LAYOUT['nodes']}=={'venture-control'}
 assert [n['key'] for n in LAYOUT['nodes'] if not n['parent']]==['venture']
 assert len(CATALOG['domains'])==18
 assert sum(len(d['checks']) for d in CATALOG['domains'])==87
 assert len(CATALOG['services'])==32
 assert sum(map(len,CATALOG['services'].values()))==64


def test_empty_and_repeat_layout_are_deterministic():
 a=L.plan_layout([],LAYOUT,registered=registered())
 b=L.plan_layout([],LAYOUT,registered=registered())
 assert a==b and len(a['after'])==2
 c=L.plan_layout(a['after'],LAYOUT,registered=registered())
 assert c['after']==a['after'] and c['changes']==[]
 assert a['execution_authorized'] is False


def test_anchors_take_own_or_user_roots_and_module_roots_stay_put():
 # Venture 0.18.0: two nodes and no module node. A retired module's root stays where its owner put it,
 # and it cannot be anchored any more: it is another app's folder.
 before=[{'id':'r','name':'Venture Research','owner_app':'venture-research','parent_id':'','default_agent':'research-opportunity-lead','custom':'keep'},
         {'id':'f','name':'Venture Finance','owner_app':'venture-finance','parent_id':'','default_agent':'finance-lead'},
         {'id':'a','name':'AWS operations','owner_app':'software-engineering-control','parent_id':'','default_agent':'aws-operator-swe'},
         {'id':'c','name':'Prior venture control','owner_app':'venture-control','parent_id':'','default_agent':'chief-of-staff'},
         {'id':'k','name':'Front desk','owner_app':'','parent_id':'','default_agent':'venture-control-conductor','custom':'keep'},
         {'id':'child','name':'saved work','owner_app':'venture-research','parent_id':'r'}]
 p=L.plan_layout(before,LAYOUT,registered=registered(),anchors={'venture':'c','conductor':'k'})
 out={r['id']:r for r in p['after']}
 groups={r['workspace_key']:r['id'] for r in p['after'] if 'workspace_key' in r}
 assert groups=={'venture':'c','conductor':'k'} and len(p['after'])==len(before)
 assert out['k']['parent_id']=='c' and out['k']['custom']=='keep' and not out['k']['owner_app']
 for row in before[:3]:
  assert out[row['id']]==row and 'workspace_key' not in out[row['id']]
 for anchors in ({'venture':'c','conductor':'r'},{'venture':'f'}):
  with pytest.raises(L.LayoutError,match='borrow'):
   L.plan_layout(before,LAYOUT,registered=registered(),anchors=anchors)
 for key in ('research','finance','aws-deploy'):
  with pytest.raises(L.LayoutError,match='unknown workspace key'):
   L.plan_layout(before,LAYOUT,registered=registered(),anchors={'venture':'c',key:'r'})
 assert out['child']['parent_id']=='r' and out['r']['custom']=='keep'
 assert before[0]['parent_id']=='' and before[4]['parent_id']==''


def test_explicit_adoption_preserves_name_default_and_hidden_state():
 n=next(n for n in LAYOUT['nodes'] if n['key']=='conductor')
 before=[{'id':'r','name':'My front desk','owner_app':n['app'],'parent_id':'', 'default_agent':n['agent'],'hidden':True}]
 p=L.plan_layout(before,LAYOUT,registered=registered(),adoptions={'conductor':'r'})
 row=next(r for r in p['after'] if r['id']=='r')
 assert row['name']=='My front desk' and row['hidden'] is True and row['default_agent']==n['agent']
 assert len(p['after'])==2


@pytest.mark.parametrize('bad',[None,{},[False],[{'id':[]}],[{'id':'x'},{'id':'x'}],[{'id':'x','parent_id':'missing'}],[{'id':'x','parent_id':'x'}]])
def test_bad_snapshots_fail_closed(bad):
 with pytest.raises(L.LayoutError):L.plan_layout(bad,LAYOUT,registered=registered())


@pytest.mark.parametrize('bad',[[],{},'yes',{'venture-control':'chief-of-staff-vc'}])
def test_registration_cannot_be_assumed(bad):
 with pytest.raises(L.LayoutError):L.plan_layout([],LAYOUT,registered=bad)


def test_foreign_owner_cannot_be_adopted():
 with pytest.raises(L.LayoutError):
  L.plan_layout([{'id':'user','name':'Keep','owner_app':'learning-hub','default_agent':'tutor'}],LAYOUT,registered=registered(),adoptions={'conductor':'user'})


def test_missing_required_group_is_a_named_error():
 x=copy.deepcopy(LAYOUT);x['nodes']=[n for n in x['nodes'] if n['key']!='conductor']
 with pytest.raises(L.LayoutError,match='required'):L.plan_layout([],x,registered=registered())


def test_unknown_adoption_or_unhashable_value_rejected():
 for a in ({'no-node':'x'},{'conductor':[]}):
  with pytest.raises(L.LayoutError):L.plan_layout([],LAYOUT,registered=registered(),adoptions=a)


class State:
 def __init__(self,rows=None,fail=False):
  self.rows=rows or [];self.lock=asyncio.Lock();self.fail=fail;self.writes=0;self.pushes=0
 async def mutate_folders(self,fn):
  async with self.lock:
   before=copy.deepcopy(self.rows)
   changed,result=fn(self.rows)
   if changed:
    if self.fail:self.rows[:]=before;raise OSError('simulated write failure')
    self.writes+=1
   return result
 def push_slots_update(self):self.pushes+=1


def test_apply_requires_native_approval_and_is_idempotent():
 async def run():
  state=State();p=L.plan_layout([],LAYOUT,registered=registered())
  for denied in (False,'true',None):
   with pytest.raises(PermissionError):await apply(state,p,authorize=AsyncMock(return_value=denied))
  assert state.rows==[]
  await apply(state,p,authorize=AsyncMock(return_value=True))
  await apply(state,p,authorize=AsyncMock(return_value=True))
  assert state.writes==1 and len(state.rows)==2
 asyncio.run(run())


def test_snapshot_drift_is_refused_not_overwritten():
 async def run():
  state=State();p=L.plan_layout([],LAYOUT,registered=registered());state.rows.append({'id':'new','name':'User added'})
  with pytest.raises(L.LayoutError,match='changed'):await apply(state,p,authorize=AsyncMock(return_value=True))
  assert state.rows==[{'id':'new','name':'User added'}]
 asyncio.run(run())


def test_plan_tampering_fails_even_before_approval():
 async def run():
  state=State();p=L.plan_layout([],LAYOUT,registered=registered());p['after'][0]['name']='tampered'
  authorize=AsyncMock(return_value=True)
  with pytest.raises(L.LayoutError):await apply(state,p,authorize=authorize)
  authorize.assert_not_awaited()
 asyncio.run(run())


@pytest.mark.parametrize('change',['delete','ownership','agent','name'])
def test_even_approved_plan_cannot_delete_or_rebind_existing_folder(change):
 async def run():
  original={'id':'keep','name':'Keep','owner_app':'learning-hub','default_agent':'tutor'}
  state=State([copy.deepcopy(original)]);p=L.plan_layout(state.rows,LAYOUT,registered=registered())
  if change=='delete':p['after']=[r for r in p['after'] if r['id']!='keep']
  else:
   field={'ownership':'owner_app','agent':'default_agent','name':'name'}[change]
   next(r for r in p['after'] if r['id']=='keep')[field]='bad'
  p['after_sha256']=L.digest(p['after']);p.pop('plan_sha256');p['plan_sha256']=L.digest(p)
  with pytest.raises(L.LayoutError):await apply(state,p,authorize=AsyncMock(return_value=True))
  assert state.rows==[original]
 asyncio.run(run())


def test_write_failure_is_not_success():
 async def run():
  state=State(fail=True);p=L.plan_layout([],LAYOUT,registered=registered())
  with pytest.raises(OSError):await apply(state,p,authorize=AsyncMock(return_value=True))
  assert state.rows==[] and not state.pushes
 asyncio.run(run())


def test_user_owned_venture_root_is_reported_not_claimed():
 before=[{'id':'mine','name':'Venture','parent_id':''}]
 with pytest.raises(L.LayoutError,match='anchor'):
  L.plan_layout(before,LAYOUT,registered=registered())
 p=L.plan_layout(before,LAYOUT,registered=registered(),anchors={'venture':'mine'})
 row=next(r for r in p['after'] if r['id']=='mine')
 assert not row.get('owner_app') and not row.get('default_agent')
 assert row['parent_id']=='' and row['workspace_anchor'] is True


@pytest.mark.parametrize('area',['aws','venture'])
def test_empty_evidence_means_gaps_not_clean(area):
 r=C.assess(CATALOG,inventory(area),[],now=NOW)
 assert r['status']=='blocked' and r['gaps'] and r['submitted_passes']==0
 assert r['write_authorized'] is False and r['secure'] is None


@pytest.mark.parametrize('area',['aws','venture'])
def test_complete_submitted_packet_still_not_verified_or_authorized(area):
 inv=inventory(area);r=C.assess(CATALOG,inv,evidence(inv),now=NOW)
 assert r['status']=='ready-for-host-verification' and not r['gaps']
 assert r['receipt_authenticity']=='not-verified-here' and not r['write_authorized']


@pytest.mark.parametrize('field,value,gap',[
 ('status','FAIL','FAIL'),('status','UNKNOWN','UNKNOWN'),('status','NOT_RUN','NOT_RUN'),
 ('status','NOT_APPLICABLE','UNJUSTIFIED_EXCEPTION'),('scope_sha256','c'*64,'WRONG_SCOPE_OR_CANDIDATE'),
 ('candidate_sha','c'*40,'WRONG_SCOPE_OR_CANDIDATE'),('observed_at','2020-01-01T00:00:00+00:00','STALE_OR_FUTURE'),
 ('observed_at','2099-01-01T00:00:00+00:00','STALE_OR_FUTURE'),('reviewer','wrong-owner','WRONG_REVIEW_OWNER'),
 ('artifact_sha256','','MISSING_ARTIFACT_DIGEST'),('receipt','','MISSING_HOST_RECEIPT')])
def test_evidence_failures_are_explicit(field,value,gap):
 inv=inventory();records=evidence(inv);records[0][field]=value
 r=C.assess(CATALOG,inv,records,now=NOW)
 assert any(g['gap']==gap for g in r['gaps']) and not r['write_authorized']


def test_self_review_is_not_independent():
 inv=inventory();records=evidence(inv);records[0]['implementer']=records[0]['reviewer']
 assert C.assess(CATALOG,inv,records,now=NOW)['gaps'][0]['gap']=='SELF_REVIEW'


@pytest.mark.parametrize('field,value',[('complete',False),('complete','true'),('collected_at','2020-01-01T00:00:00Z')])
def test_incomplete_or_stale_inventory_blocks(field,value):
 inv=inventory();inv[field]=value
 assert C.assess(CATALOG,inv,[],now=NOW)['blockers']


def test_unmapped_service_is_visible_blocker():
 inv=inventory();inv['targets'][0]['services']=['unknown-service'];inv['targets'][0]['empty_services']=['unknown-service']
 assert 'unmapped-service' in C.assess(CATALOG,inv,[],now=NOW)['blockers'][0]


@pytest.mark.parametrize('service',list(CATALOG['services']))
def test_each_supported_service_family_expands_into_checks(service):
 inv=inventory();inv['targets'][0]['services']=[service];inv['targets'][0]['empty_services']=[service]
 r=C.assess(CATALOG,inv,[],now=NOW)
 checks=[g['check'] for g in r['gaps'] if g['check'].startswith('service/'+service+'/')]
 assert len(checks)==len(CATALOG['services'][service])


@pytest.mark.parametrize('pillar',sorted(C.PILLARS))
def test_every_aws_pillar_is_required(pillar):
 bad=copy.deepcopy(CATALOG);bad['domains']=[d for d in bad['domains'] if d['pillar']!=pillar]
 with pytest.raises(C.CoverageError,match='pillar'):C.validate_catalog(bad)


def test_duplicate_evidence_and_target_refused():
 inv=inventory();records=evidence(inv)
 with pytest.raises(C.CoverageError):C.assess(CATALOG,inv,records+[records[0]],now=NOW)
 inv['targets'].append(copy.deepcopy(inv['targets'][0]))
 with pytest.raises(C.CoverageError):C.assess(CATALOG,inv,[],now=NOW)


@pytest.mark.parametrize('value',[None,False,[],{},''])
def test_malformed_inventory_fails_closed(value):
 with pytest.raises(C.CoverageError):C.assess(CATALOG,value,[],now=NOW)


def test_missing_implementer_cannot_claim_independence():
 inv=inventory();records=evidence(inv);records[0]['implementer']=''
 with pytest.raises(C.CoverageError):C.assess(CATALOG,inv,records,now=NOW)


def test_nonfinite_and_unknown_scope_rejected():
 inv=inventory();inv['targets'][0]['area']=[]
 with pytest.raises(C.CoverageError):C.assess(CATALOG,inv,[],now=NOW)
 with pytest.raises(C.CoverageError):C.sha({'bad':float('nan')})


def test_approved_but_forged_added_folder_is_recomputed_from_trusted_layout():
 async def run():
  state=State();p=L.plan_layout([],LAYOUT,registered=registered())
  p['after'][0]['project_dir']='/unapproved-root'
  p['after_sha256']=L.digest(p['after']);p.pop('plan_sha256');p['plan_sha256']=L.digest(p)
  with pytest.raises(L.LayoutError,match='trusted layout'):
   await apply(state,p,authorize=AsyncMock(return_value=True))
  assert state.rows==[]
 asyncio.run(run())


def test_review_description_tampering_cannot_hide_real_changes():
 async def run():
  state=State();p=L.plan_layout([],LAYOUT,registered=registered())
  p['changes']=[];p.pop('plan_sha256');p['plan_sha256']=L.digest(p)
  with pytest.raises(L.LayoutError,match='trusted layout'):
   await apply(state,p,authorize=AsyncMock(return_value=True))
 asyncio.run(run())


def test_explicit_user_root_mount_preserves_ownership_and_history():
 before=[{'id':'private-venture','name':'My Venture','parent_id':'','default_agent':'personal-choice'}]
 p=L.plan_layout(before,LAYOUT,registered=registered(),mounts={'private-venture':'conductor'})
 out={r['id']:r for r in p['after']}
 assert not out['private-venture'].get('owner_app')
 assert out['private-venture']['name']=='My Venture'
 assert out['private-venture']['default_agent']=='personal-choice'
 assert not p['unowned_candidates']

@pytest.mark.parametrize('mounts',[{'missing':'conductor'},{'x':'missing'},{'x':[]},'all'])
def test_invalid_mounts_are_refused(mounts):
 with pytest.raises(L.LayoutError):L.plan_layout([],LAYOUT,registered=registered(),mounts=mounts)

def test_mount_cannot_take_another_apps_root():
 with pytest.raises(L.LayoutError):
  L.plan_layout([{'id':'x','owner_app':'learning-hub'}],LAYOUT,registered=registered(),mounts={'x':'conductor'})


def test_move_cannot_silently_change_inherited_agent():
 before=[{'id':'old','name':'Old front desk','owner_app':'venture-control','parent_id':''}]
 p=L.plan_layout(before,LAYOUT,registered=registered())
 assert next(r for r in p['after'] if r['id']=='old')['parent_id']==''
 with pytest.raises(L.LayoutError,match='inherited'):
  L.plan_layout(before,LAYOUT,registered=registered(),anchors={'conductor':'old'})
 assert before[0]['parent_id']==''


@pytest.mark.parametrize('field,value',[('project_dir','/owner-project'),('tags',['private-tag'])])
def test_adopted_parent_cannot_change_existing_child_scope(field,value):
 before=[{'id':'root','name':'Venture','owner_app':'venture-control','default_agent':'chief-of-staff','parent_id':'',field:value},
         {'id':'r','name':'Front desk','owner_app':'venture-control','default_agent':'venture-control-conductor','parent_id':''}]
 with pytest.raises(L.LayoutError,match='inherited'):
  L.plan_layout(before,LAYOUT,registered=registered(),anchors={'venture':'root','conductor':'r'})



@pytest.mark.parametrize('spelling',['upper','fullwidth'])
def test_self_review_is_detected_across_case_and_width(spelling):
 inv=inventory();records=evidence(inv);reviewer=records[0]['reviewer']
 forged={'upper':reviewer.upper(),
         'fullwidth':''.join(chr(ord(c)+0xFEE0) if '!'<=c<='~' else c for c in reviewer)}[spelling]
 records[0]['implementer']=forged
 assert C.assess(CATALOG,inv,records,now=NOW)['gaps'][0]['gap']=='SELF_REVIEW'
