import asyncio
import json
from pathlib import Path
import pytest
from backend.common import StudioError
from backend.providers import GatewayProvider,parse_object
from backend.native import NativeBinder

@pytest.mark.parametrize('base',['https://evil.example','http://127.0.0.1/path','http://user:pass@localhost','file:///tmp/a','http://localhost/?token=bad'])
def test_gateway_only_loopback_origin(base):
    with pytest.raises(StudioError):GatewayProvider(base,{'Authorization':'Bearer something'})

@pytest.mark.parametrize('raw',['hello','[]','{"x": NaN}','{"x":1} extra','```python\nprint(1)\n```'])
def test_model_parser_refuses_ambiguous_output(raw):
    with pytest.raises(StudioError):parse_object(raw)

def test_model_parser_accepts_object_and_json_fence():
    assert parse_object('```json\n{"x":1}\n```')=={'x':1}
    assert parse_object({'x':1})=={'x':1}

@pytest.mark.asyncio
async def test_missing_agent_fails_before_dispatch():
    p=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer something'})
    calls=[]
    async def req(m,path,data=None):calls.append(path);return {'agents':[]}
    p.request=req
    with pytest.raises(StudioError,match='agent'):await p.complete('rs-mentor','P','auto',1000,60,lambda x:None)
    assert calls==['/api/agents/installed']

@pytest.mark.asyncio
async def test_gateway_actual_response_contract():
    p=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer something'},poll_seconds=.001);requests=[];ids=[]
    async def req(m,path,data=None):
        requests.append((m,path,data))
        if path.endswith('installed'):return {'agents':[{'name':'rs-mentor','filename':'research-studio--rs-mentor.json','mcp_servers':[]}]}
        if path.endswith('/run'):return {'run_id':'wf-1'}
        return {'status':'finished','result':{'ok':True,'payload':'{"summary":"ok"}'}}
    async def record(x):ids.append(x)
    p.request=req
    assert await p.complete('rs-mentor','P','auto',1000,60,record)=={'summary':'ok'}
    assert ids==['wf-1'] and requests[1][2]['budget_total']==1000
    assert 'schema=' not in requests[1][2]['source']

class NativeFixture:
    def __init__(self):self.folders=[];self.slots=[];self.calls=[]
    async def request(self,method,path,data=None):
        self.calls.append((method,path,data))
        if path.endswith('installed'):return {'agents':[{'name':'rs-mentor','filename':'research-studio--rs-mentor.json','mcp_servers':[]}]}
        if path=='/api/chat/folders':
            if method=='GET':return list(self.folders)
            row={**data,'id':'folder-'+str(len(self.folders))};self.folders.append(row);return row
        if path=='/api/chat/slots':
            if method=='GET':return list(self.slots)
            row={'key':data['name'],'agent':data['agent'],'folder_id':data.get('folder_id','')};self.slots.append(row);return row
        if method=='PATCH' and path.startswith('/api/chat/folders/'):
            row=next(f for f in self.folders if f['id']==path.rsplit('/',1)[-1]);row.update(data);return row
        if method=='PATCH' and path.startswith('/api/chat/slots/'):
            key=path.split('/')[4];row=next(s for s in self.slots if s['key']==key)
            if path.endswith('/folder'):row['folder_id']=data['folder_id']
            return {'ok':True}
        raise AssertionError(path)

@pytest.mark.asyncio
async def test_unexpected_agent_inventory_shape_is_a_labelled_refusal(store,project):
    """A non-list, non-object inventory must refuse, not raise AttributeError.

    Observed: native.bind() read ``inventory.get('agents', [])`` without checking
    the shape, so a gateway answering with a string raised AttributeError and the
    route returned HTTP 500 instead of this adapter's own 409. providers.py, its
    sibling, already guarded both levels.
    """
    t=NativeFixture()
    async def unexpected(method,path,data=None):
        if path.endswith('installed'):return 'unexpected'
        return await NativeFixture.request(t,method,path,data)
    t.request=unexpected
    with pytest.raises(StudioError,match='mentor is not available'):
        await NativeBinder(store).bind(project['id'],t)


@pytest.mark.asyncio
async def test_native_link_is_additive_and_repeatable(store,project):
    n=NativeBinder(store);transport=NativeFixture()
    transport.folders.append({'id':'foreign','name':'Learning','project_dir':'/foreign'})
    first=await n.bind(project['id'],transport);second=await n.bind(project['id'],transport)
    assert first==second and len(transport.folders)==3 and len(transport.slots)==1
    assert transport.folders[0]=={'id':'foreign','name':'Learning','project_dir':'/foreign'}
    assert transport.folders[1]['project_dir']=='' and transport.folders[1]['default_agent']==''
    assert transport.folders[2]['project_dir']==project['workspace']
    assert transport.slots[0]['folder_id']==first['project_folder_id']
    assert not any(x[0]=='DELETE' for x in transport.calls)

@pytest.mark.asyncio
async def test_native_link_clears_legacy_shared_root_without_replacing_it(store,project):
    n=NativeBinder(store);t=NativeFixture()
    root_path=str(store.workspace(project['id']).parent)
    t.folders.append({'id':'existing-root','name':'Research Studio','project_dir':root_path,'default_agent':'rs-mentor'})
    bound=await n.bind(project['id'],t)
    assert bound['root_folder_id']=='existing-root'
    assert t.folders[0]=={'id':'existing-root','name':'Research Studio','project_dir':'','default_agent':''}
    assert len(t.folders)==2 and t.slots[0]['folder_id']==bound['project_folder_id']
    assert not any(method=='DELETE' for method,_,_ in t.calls)
    assert await n.bind(project['id'],t)==bound
    assert len(t.folders)==2 and len(t.slots)==1

@pytest.mark.asyncio
async def test_native_link_refuses_unconfirmed_root_clear(store,project):
    class IgnoredRootPatch(NativeFixture):
        async def request(self,method,path,data=None):
            if method=='PATCH' and path.startswith('/api/chat/folders/'):
                self.calls.append((method,path,data));return {'ok':True}
            return await super().request(method,path,data)
    t=IgnoredRootPatch();root_path=str(store.workspace(project['id']).parent)
    t.folders.append({'id':'existing-root','name':'Research Studio','project_dir':root_path,'default_agent':'rs-mentor'})
    with pytest.raises(StudioError,match='automatic or shared mentor workspace'):
        await NativeBinder(store).bind(project['id'],t)
    assert not t.slots and store.snapshot(project['id'])['project']['binding']['root_folder_id']=='existing-root'

@pytest.mark.asyncio
async def test_native_link_reuses_saved_empty_root_for_another_project(store,project):
    n=NativeBinder(store);t=NativeFixture()
    first=await n.bind(project['id'],t)
    other=store.create('Another study','What is the comparison?','literature','second-create')['project']
    second=await n.bind(other['id'],t)
    assert second['root_folder_id']==first['root_folder_id']
    assert len(t.folders)==3 and len(t.slots)==2
    assert t.folders[0]['project_dir']=='' and t.folders[0]['default_agent']==''
    assert t.folders[1]['project_dir']==project['workspace']
    assert t.folders[2]['project_dir']==other['workspace']
    assert {s['folder_id'] for s in t.slots}=={first['project_folder_id'],second['project_folder_id']}

@pytest.mark.asyncio
async def test_native_link_refuses_saved_root_retargeted_to_another_workspace(store,project):
    n=NativeBinder(store);t=NativeFixture();await n.bind(project['id'],t)
    t.folders[0]['project_dir']='/different-workspace'
    with pytest.raises(StudioError,match='points somewhere else'):
        await n.bind(project['id'],t)
    assert len(t.folders)==2 and len(t.slots)==1

@pytest.mark.asyncio
async def test_native_link_refuses_unconfirmed_project_session_mapping(store,project):
    class IgnoredSlotPatch(NativeFixture):
        async def request(self,method,path,data=None):
            if method=='PATCH' and path.endswith('/folder') and '/api/chat/slots/' in path:
                self.calls.append((method,path,data));return {'ok':True}
            return await super().request(method,path,data)
    t=IgnoredSlotPatch();t.slots=[{'key':'rs-'+project['id'],'agent':'rs-mentor','folder_id':''}]
    with pytest.raises(StudioError,match='exact project-folder session link'):
        await NativeBinder(store).bind(project['id'],t)
    assert store.snapshot(project['id'])['project']['binding']['root_folder_id']==t.folders[0]['id']

@pytest.mark.asyncio
async def test_native_lost_blank_root_response_cannot_create_a_duplicate(store,project):
    class LostRootReply(NativeFixture):
        async def request(self,method,path,data=None):
            result=await super().request(method,path,data)
            if method=='POST' and path=='/api/chat/folders' and data.get('project_dir')=='':
                raise StudioError('dispatch_unknown','Root create response lost.',503)
            return result
    t=LostRootReply();n=NativeBinder(store)
    with pytest.raises(StudioError,match='response lost'):await n.bind(project['id'],t)
    assert len(t.folders)==1
    assert store.snapshot(project['id'])['project']['binding']=={'root_create_pending':True}
    # The retry never repeats the root POST: it adopts the clean root the lost POST left.
    bound=await n.bind(project['id'],t)
    assert bound['root_folder_id']==t.folders[0]['id']
    assert 'root_create_pending' not in store.snapshot(project['id'])['project']['binding']
    assert len([x for x in t.calls if x[0]=='POST' and x[1]=='/api/chat/folders' and x[2].get('project_dir')==''])==1
    assert len(t.folders)==2 and t.folders[1]['parent_id']==t.folders[0]['id']

def team_folders(extra=()):
    """The sidebar tree the session-folders setup creates from setup/session-folders.json."""
    declared=json.loads((Path(__file__).parents[1]/'setup/session-folders.json').read_text(encoding='utf-8'))['folders']
    ids={};rows=[]
    for entry in [*declared,*extra]:
        parent,_,name=entry['path'].rpartition('/')
        ids[entry['path']]='team-%d'%len(rows)
        rows.append({'id':ids[entry['path']],'name':name,'parent_id':ids.get(parent,''),'project_dir':'','default_agent':''})
    return rows

@pytest.mark.asyncio
async def test_native_adopts_the_clean_session_folders_root(store,project):
    t=NativeFixture();t.folders=team_folders();before=[dict(f) for f in t.folders]
    bound=await NativeBinder(store).bind(project['id'],t)
    assert bound['root_folder_id']=='team-0'
    assert t.folders[:len(before)]==before
    assert [f['parent_id'] for f in t.folders[len(before):]]==['team-0']
    assert t.folders[-1]['project_dir']==project['workspace']
    assert not any(m=='POST' and p=='/api/chat/folders' and d.get('project_dir')=='' for m,p,d in t.calls)
    assert not any(m in ('PATCH','DELETE') and p.startswith('/api/chat/folders/') for m,p,_ in t.calls)
    assert await NativeBinder(store).bind(project['id'],t)==bound

@pytest.mark.asyncio
async def test_native_adopts_a_bare_team_root(store,project):
    t=NativeFixture();t.folders=team_folders()[:1]
    bound=await NativeBinder(store).bind(project['id'],t)
    assert bound['root_folder_id']=='team-0' and len(t.folders)==2

@pytest.mark.parametrize('case',['two roots','bound root','unexpected child','unexpected grandchild'])
@pytest.mark.asyncio
async def test_native_refuses_a_root_that_is_not_clean(store,project,case):
    t=NativeFixture();t.folders=team_folders()
    if case=='two roots':t.folders.append({'id':'second','name':'Research Studio','parent_id':'','project_dir':'','default_agent':''})
    if case=='bound root':t.folders[0]['project_dir']='/somewhere/else'
    if case=='unexpected child':t.folders=team_folders([{'path':'Research Studio/Notes'}])
    if case=='unexpected grandchild':t.folders=team_folders([{'path':'Research Studio/Conductor/Old'}])
    before=[dict(f) for f in t.folders]
    with pytest.raises(StudioError) as refused:
        await NativeBinder(store).bind(project['id'],t)
    assert refused.value.code=='native_root_uncertain'
    assert t.folders==before and not t.slots
    assert not any(m in ('POST','PATCH','DELETE') and p.startswith('/api/chat/folders') for m,p,_ in t.calls)
    assert 'root_create_pending' not in store.snapshot(project['id'])['project'].get('binding',{})

@pytest.mark.asyncio
async def test_native_refuses_to_change_unrelated_root_default(store,project):
    t=NativeFixture();root_path=str(store.workspace(project['id']).parent)
    t.folders.append({'id':'existing-root','name':'Research Studio','project_dir':root_path,'default_agent':'other-agent'})
    with pytest.raises(StudioError,match='owner-selected default agent'):
        await NativeBinder(store).bind(project['id'],t)
    assert t.folders[0]['default_agent']=='other-agent'
    assert not any(method=='PATCH' for method,_,_ in t.calls)

@pytest.mark.asyncio
async def test_native_new_slot_requires_folder_at_birth(store,project):
    class MissingBirthFolder(NativeFixture):
        async def request(self,method,path,data=None):
            row=await super().request(method,path,data)
            if method=='POST' and path=='/api/chat/slots':
                assert data['folder_id']==self.folders[-1]['id']
                return {k:v for k,v in row.items() if k!='folder_id'}
            return row
    t=MissingBirthFolder()
    with pytest.raises(StudioError,match='not born in the exact project folder'):
        await NativeBinder(store).bind(project['id'],t)
    assert not any(method=='PATCH' and '/api/chat/slots/' in path for method,path,_ in t.calls)

def test_mentor_greeting_is_project_agnostic_guidance():
    spec=json.loads((Path(__file__).parents[1]/'agents/rs-mentor.json').read_text())
    prompt=spec['prompt'].lower()
    assert 'on a greeting' in prompt and 'do not call tools' in prompt
    assert 'controller database' in prompt and 'never search sibling workspaces' in prompt
    assert 'for the supplied synthetic project' not in prompt
    assert 'the two sample sizes are 25 and 100' not in prompt
    assert spec['tools']==[] and spec['allowedTools']==[]

@pytest.mark.asyncio
async def test_native_parallel_link_serialized(store,project):
    n=NativeBinder(store);t=NativeFixture()
    await asyncio.gather(n.bind(project['id'],t),n.bind(project['id'],t))
    assert len(t.folders)==2 and len(t.slots)==1

@pytest.mark.asyncio
async def test_native_wrong_agent_not_overwritten(store,project):
    n=NativeBinder(store);t=NativeFixture();t.slots=[{'key':'rs-'+project['id'],'agent':'other'}]
    with pytest.raises(StudioError,match='another agent'):await n.bind(project['id'],t)
    assert not any(method=='PATCH' for method,_,_ in t.calls)

@pytest.mark.asyncio
async def test_native_moved_folder_not_reparented(store,project):
    n=NativeBinder(store);t=NativeFixture();await n.bind(project['id'],t)
    t.folders[1]['parent_id']='foreign'
    with pytest.raises(StudioError,match='moved'):await n.bind(project['id'],t)

@pytest.mark.asyncio
async def test_app_hook_denies_missing_authority(tmp_path):
    from backend.api import actor
    for request in ({},{'app':None},{'app':'other-app'}):
        with pytest.raises(StudioError):actor(request)
    assert actor({'app':''})=='operator'
