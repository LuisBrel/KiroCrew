"""Explicit HTTP/runtime fixtures: no external account, model or Docker is used."""
import asyncio
import json
import sys
import types
from pathlib import Path
import pytest

from backend import hooks
from backend.api import actor, provider_for
from backend.common import StudioError
from backend.providers import GatewayProvider, DispatchUnknown, crossref_search
from backend.execution import docker_run


class Body:
    def __init__(self, payload): self.payload=payload
    async def iter_chunked(self, _):
        for offset in range(0,len(self.payload),7):
            yield self.payload[offset:offset+7]


class Response:
    def __init__(self, data=None, status=200, raw=None):
        self.status=status
        self.content=Body(raw if raw is not None else json.dumps(data).encode())
    async def __aenter__(self):return self
    async def __aexit__(self,*_):return False


class Session:
    def __init__(self, response, calls):self.response=response;self.calls=calls
    async def __aenter__(self):return self
    async def __aexit__(self,*_):return False
    def request(self, method, url, **kwargs):
        self.calls.append((method,url,kwargs));return self.response
    def get(self, url, **kwargs):return self.request('GET',url,**kwargs)


def stub_session(monkeypatch, response):
    calls=[]
    def factory(**kwargs):
        assert kwargs['trust_env'] is False
        return Session(response,calls)
    monkeypatch.setattr('backend.providers.aiohttp.ClientSession',factory)
    return calls


@pytest.mark.asyncio
async def test_gateway_transport_keeps_delegated_auth_and_refuses_redirects(monkeypatch):
    calls=stub_session(monkeypatch,Response({'agents':[]}))
    p=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer test-only','X-Internal-Secret':'must-not-forward'})
    assert await p.request('GET','/api/agents/installed')=={'agents':[]}
    assert calls[0][2]['allow_redirects'] is False
    assert 'X-Internal-Secret' not in calls[0][2]['headers']
    with pytest.raises(StudioError):await p.request('GET','/api/chat/folders/../../secrets')


@pytest.mark.asyncio
async def test_gateway_folder_update_is_exactly_bounded(monkeypatch):
    calls=stub_session(monkeypatch,Response({'ok':True}))
    p=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer test-only'})
    folder_id='a1b2c3d4e5f6'
    assert await p.request('PATCH','/api/chat/folders/'+folder_id,{'project_dir':'','default_agent':''})=={'ok':True}
    assert calls[0][0]=='PATCH' and calls[0][1].endswith(folder_id)
    for method,path in [('DELETE','/api/chat/folders/'+folder_id),('PATCH','/api/chat/folders/not-a-folder'),('PATCH','/api/chat/folders/'+folder_id+'/owner'),('POST','/api/chat/folders/'+folder_id),('DELETE','/api/chat/folders')]:
        with pytest.raises(StudioError) as error:await p.request(method,path,{})
        assert error.value.code=='forbidden_gateway_route'
    assert len(calls)==1


@pytest.mark.asyncio
@pytest.mark.parametrize('status',[302,401,403,500])
async def test_gateway_non_success_never_becomes_a_result(monkeypatch,status):
    stub_session(monkeypatch,Response({},status=status))
    p=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer test-only'})
    with pytest.raises(StudioError):await p.request('GET','/api/agents/installed')


def provider_after_agent_preflight(monkeypatch, response):
    stub_session(monkeypatch, response)
    provider=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer test-only'})
    request=provider.request
    async def with_preflight(method,path,data=None):
        if path=='/api/agents/installed':
            return {'agents':[{'name':'rs-mentor','filename':'research-studio--rs-mentor.json','mcp_servers':[]}]}
        return await request(method,path,data)
    provider.request=with_preflight
    return provider


@pytest.mark.asyncio
@pytest.mark.parametrize('code',['workflow_initialization_failed','workflows_unavailable'])
async def test_known_workflow_503_is_definite_pre_dispatch(monkeypatch,code):
    provider=provider_after_agent_preflight(monkeypatch,Response({'error':'Workflow service is unavailable.','code':code},status=503))
    recorded=[]
    async def record(run_id):recorded.append(run_id)
    with pytest.raises(StudioError) as error:
        await provider.complete('rs-mentor','harmless prompt','auto',1000,60,record)
    assert error.value.code==code and error.value.status==503
    assert recorded==[] and provider.current is None


@pytest.mark.asyncio
async def test_unknown_workflow_503_remains_dispatch_unknown(monkeypatch):
    provider=provider_after_agent_preflight(monkeypatch,Response({'error':'Unknown server failure.'},status=503))
    async def record(_):raise AssertionError('no run id was returned')
    with pytest.raises(DispatchUnknown):
        await provider.complete('rs-mentor','harmless prompt','auto',1000,60,record)


@pytest.mark.asyncio
async def test_lost_workflow_launch_response_remains_dispatch_unknown(monkeypatch):
    provider=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer test-only'})
    async def request(method,path,data=None):
        if path=='/api/agents/installed':
            return {'agents':[{'name':'rs-mentor','filename':'research-studio--rs-mentor.json','mcp_servers':[]}]}
        raise asyncio.TimeoutError()
    provider.request=request
    async def record(_):raise AssertionError('no run id was returned')
    with pytest.raises(DispatchUnknown):
        await provider.complete('rs-mentor','harmless prompt','auto',1000,60,record)


@pytest.mark.asyncio
async def test_gateway_partial_packets_and_malformed_json(monkeypatch):
    stub_session(monkeypatch,Response({'complete':'all packets arrived'}))
    p=GatewayProvider('http://127.0.0.1:5476',{'Authorization':'Bearer test-only'})
    assert (await p.request('GET','/api/agents/installed'))['complete']=='all packets arrived'
    stub_session(monkeypatch,Response(raw=b'{truncated'))
    with pytest.raises(StudioError,match='did not return JSON'):await p.request('GET','/api/agents/installed')


@pytest.mark.asyncio
async def test_crossref_is_metadata_only_and_fixed_origin(monkeypatch):
    monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF','1')
    calls=stub_session(monkeypatch,Response({'message':{'items':[{'DOI':'10.1234/demo','title':['Original fixture title'],'publisher':'Fixture'}]}}))
    rows=await crossref_search('explicit public query',1)
    assert rows[0]['access']=='metadata' and rows[0]['passage']==''
    assert rows[0]['retraction_status']=='not independently checked'
    assert calls[0][1]=='https://api.crossref.org/works'
    assert calls[0][2]['params']=={'query':'explicit public query','rows':1}
    assert calls[0][2]['allow_redirects'] is False


@pytest.mark.asyncio
async def test_crossref_does_not_make_up_missing_content(monkeypatch):
    monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF','1')
    stub_session(monkeypatch,Response({'message':{'items':'not an array'}}))
    with pytest.raises(StudioError):await crossref_search('query',2)
    stub_session(monkeypatch,Response({},status=403))
    with pytest.raises(StudioError):await crossref_search('query',2)


@pytest.mark.asyncio
@pytest.mark.parametrize('value',[None,'','0','true','yes',' 1'])
async def test_crossref_is_refused_before_any_connection_without_the_opt_in(monkeypatch,value):
    """Policy gate (policies/authority-contract.json "external_network"): only exactly "1" opts in."""
    if value is None:monkeypatch.delenv('RESEARCH_STUDIO_ALLOW_CROSSREF',raising=False)
    else:monkeypatch.setenv('RESEARCH_STUDIO_ALLOW_CROSSREF',value)
    calls=stub_session(monkeypatch,Response({'message':{'items':[]}}))
    with pytest.raises(StudioError) as refused:await crossref_search('query',2)
    assert refused.value.code=='external_network_disabled' and refused.value.status==403
    assert 'RESEARCH_STUDIO_ALLOW_CROSSREF=1' in refused.value.message
    assert calls==[]


@pytest.mark.asyncio
async def test_host_hook_context_lifecycle(tmp_path,monkeypatch):
    calls=[]
    class AppRoute:
        def __init__(self,method,path,handler):self.method,self.path,self.handler=method,path,handler
    # The host's documented class contract is represented explicitly, not imported
    # from a pretend installed KiroCrew package.
    module=types.ModuleType('kiro_crew.apps.route_registry');module.AppRoute=AppRoute
    monkeypatch.setitem(sys.modules,'kiro_crew.apps.route_registry',module)
    monkeypatch.setenv('RESEARCH_STUDIO_HOME',str(tmp_path/'host-fixture'))
    ctx=types.SimpleNamespace()
    routes=hooks.register_routes(ctx)
    rt=ctx._research_studio_runtime
    from backend.api import OPS
    assert {(r.method,r.path) for r in routes}=={(method,path) for method,path,_ in OPS}
    assert len(routes)==len(OPS)==22 and routes[0].path=='/health'
    await hooks.on_startup(ctx)
    assert ctx._research_studio_runtime is rt
    await hooks.on_shutdown(ctx)
    assert ctx._research_studio_runtime is None and rt.jobs.lock.closed
    await hooks.on_shutdown(ctx)


@pytest.mark.parametrize('identity',[{}, {'app':None},{'app':'other-app'},{'app':'research-studio'}])
def test_host_operator_gate_refuses_missing_or_app_identity(identity):
    with pytest.raises(StudioError):actor(identity)
    assert actor({'app':''})=='operator'


def test_provider_configuration_does_not_trust_request_host():
    class Transport:
        def get_extra_info(self,name):
            return ('127.0.0.1',7654) if name=='sockname' else None
    class Request(dict):
        app={};transport=Transport();headers={'Cookie':'fixture-only','Host':'attacker.invalid'}
    provider=provider_for(Request(app=''))
    assert provider.base=='http://127.0.0.1:7654'
    assert 'Host' not in provider.headers


@pytest.mark.asyncio
async def test_docker_result_waits_for_positive_cleanup(monkeypatch):
    monkeypatch.setattr('backend.execution.shutil.which',lambda _: '/fixture/docker')
    calls=[];image='sha256:'+'a'*64
    async def execute(argv,payload,seconds,env=None):
        calls.append(argv)
        if argv[1:3]==['image','inspect']:
            return {'returncode':0,'stdout':image if argv[-1]=='{{.Id}}' else 'null','stderr':''}
        if argv[1]=='run':return {'returncode':0,'stdout':'42\n','stderr':''}
        return {'returncode':0,'stdout':'','stderr':''}
    monkeypatch.setattr('backend.execution.bounded_process',execute)
    result=await docker_run({'image':image,'code':'print(42)','seconds':5})
    assert result['status']=='completed' and result['output']['stdout']=='42\n'
    assert calls[-1][1:3]==['container','ls']
    assert '--network' in calls[2] and '--pull=never' in calls[2]


@pytest.mark.asyncio
async def test_docker_daemon_failure_is_not_proof_of_absence(monkeypatch):
    monkeypatch.setattr('backend.execution.shutil.which',lambda _: '/fixture/docker')
    image='sha256:'+'b'*64
    async def execute(argv,payload,seconds,env=None):
        if argv[1:3]==['image','inspect']:
            return {'returncode':0,'stdout':image if argv[-1]=='{{.Id}}' else 'null','stderr':''}
        if argv[1]=='run':return {'returncode':0,'stdout':'done','stderr':''}
        return {'returncode':1,'stdout':'','stderr':'daemon unavailable'}
    monkeypatch.setattr('backend.execution.bounded_process',execute)
    with pytest.raises(StudioError,match='confirm removal'):await docker_run({'image':image,'code':'print(42)','seconds':5})


def test_model_prose_may_be_one_string_or_an_array_of_strings():
    """A model may return a prose field as an array of strings.

    Observed live: a correct campaign synthesis was refused because `limitations`
    arrived as a JSON array, stranding three model calls and a real experiment.
    Joining non-empty strings is lossless; everything else is still refused.
    """
    from backend.common import StudioError, text_or_lines
    assert text_or_lines('one line', 'limitations') == 'one line'
    assert text_or_lines(['first', 'second line'], 'limitations') == 'first\nsecond line'
    assert text_or_lines('  padded  ', 'limitations') == 'padded'
    for bad in ({'a': 'b'}, 3, True, [], ['ok', 2], ['ok', ''], ['  '], None):
        with pytest.raises(StudioError):
            text_or_lines(bad, 'limitations')
