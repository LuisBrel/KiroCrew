"""Narrow I/O adapters. No implicit default agent, URL fetching, or mutating retry."""
from __future__ import annotations
import asyncio
import json
import os
import time
import re
from pathlib import Path
from urllib.parse import quote, urlsplit
from typing import Callable, Awaitable
import aiohttp
from .common import StudioError, require, dumps, text, finite_tree, read_limited

# Keep one identity per process across a hook reload, like common.StudioError: a
# reloaded ``class`` statement mints a new class, and a holder bound earlier (a
# caller's ``except DispatchUnknown``) stops matching. Observed: tests/test_hardening
# failed twice whenever a hook test had reloaded this module first.
_PUBLISHED_DISPATCH_UNKNOWN = globals().get('DispatchUnknown')
_PUBLISHED_REMOTE_STOP_UNKNOWN = globals().get('RemoteStopUnknown')

class DispatchUnknown(StudioError):
    def __init__(self):super().__init__('dispatch_unknown','Gateway launch response was lost. Inspect the native workflow list before another launch; no automatic retry.',503)
class RemoteStopUnknown(StudioError):
    def __init__(self):super().__init__('remote_stop_unconfirmed','Remote termination could not be confirmed. Inspect the native workflow before retrying.',503)

if _PUBLISHED_DISPATCH_UNKNOWN is not None:DispatchUnknown=_PUBLISHED_DISPATCH_UNKNOWN
if _PUBLISHED_REMOTE_STOP_UNKNOWN is not None:RemoteStopUnknown=_PUBLISHED_REMOTE_STOP_UNKNOWN


def parse_object(raw) -> dict:
    if isinstance(raw,dict):finite_tree(raw);return raw
    require(isinstance(raw,str),'invalid_model_output','Model returned an unsupported value.',502)
    s=raw.strip()
    if s.startswith('```'):
        s=re.sub(r'^```(?:json)?\s*','',s);s=re.sub(r'\s*```$','',s)
    try:out=json.loads(s,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite')))
    except (ValueError,TypeError):raise StudioError('invalid_model_output','Expected exactly one JSON object from the model.',502)
    require(isinstance(out,dict),'invalid_model_output','Model output must be an object.',502)
    finite_tree(out)
    return out

class GatewayProvider:
    def __init__(self,base: str,headers: dict[str,str],*,poll_seconds: float=1.0):
        p=urlsplit(base)
        require(p.scheme in ('http','https') and p.hostname in ('127.0.0.1','::1','localhost') and p.path in ('','/') and not p.username and not p.password and not p.query and not p.fragment,'invalid_gateway','Gateway bridge must be an explicit loopback origin.')
        self.base=base.rstrip('/');self.headers={k:v for k,v in headers.items() if k in ('Authorization','Cookie','X-Session-Key','Origin')};self.poll_seconds=poll_seconds;self.current=None
        require(bool(self.headers.get('Authorization') or self.headers.get('Cookie')),'gateway_auth_required','No delegated browser authentication is available.',401)
        self.headers['Origin']=self.base
    async def request(self,method: str,path: str,data=None):
        allowed=(
            (method=='GET' and path in ('/api/agents/installed','/api/chat/folders','/api/chat/slots'))
            or (method=='POST' and path in ('/api/workflows/run','/api/chat/folders','/api/chat/slots'))
            or (method=='PATCH' and re.fullmatch(r'/api/chat/folders/[a-f0-9]{12}',path) is not None)
            or (method=='PATCH' and re.fullmatch(r'/api/chat/slots/rs-[a-f0-9]{32}/(?:folder|title)',path) is not None)
            or (method=='GET' and re.fullmatch(r'/api/workflows/runs/[A-Za-z0-9_-]+',path) is not None)
            or (method=='POST' and re.fullmatch(r'/api/workflows/runs/[A-Za-z0-9_-]+/cancel',path) is not None)
        )
        require(allowed,'forbidden_gateway_route','Bridge route not allowed.',403)
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=45),trust_env=False) as s:
                async with s.request(method,self.base+path,headers=self.headers,json=data,allow_redirects=False) as r:
                    raw=await read_limited(r.content,2_000_000)
                    require(len(raw)<=2_000_000,'gateway_response_limit','Gateway response too large.',502)
                    if method=='POST' and path=='/api/workflows/run' and r.status==503:
                        try:refusal=json.loads(raw)
                        except (ValueError,UnicodeError):refusal=None
                        code=refusal.get('code') if isinstance(refusal,dict) else None
                        if isinstance(code,str) and code in ('workflow_initialization_failed','workflows_unavailable'):
                            # Core's readiness middleware returns these before dispatch.
                            # Preserve uncertainty for every other 5xx or lost reply.
                            raise StudioError(code,'Host workflows are unavailable before dispatch; no run was started.',503)
                    require(200<=r.status<300,'gateway_refused',f'Gateway returned HTTP {r.status}. Check authentication, permissions and workflow availability.',r.status if 400<=r.status<600 else 502)
                    try:return json.loads(raw)
                    except ValueError:raise StudioError('invalid_gateway_response','Gateway did not return JSON.',502)
        except (aiohttp.ClientError,asyncio.TimeoutError):
            if method=='POST':raise DispatchUnknown()
            raise StudioError('gateway_unavailable','Gateway request failed or timed out.',503)
    async def complete(self,agent: str,prompt: str,model: str,tokens: int,timeout: float,record_id: Callable[[str],Awaitable[None]]) -> dict:
        require(agent in ('rs-supervisor','rs-mentor','rs-methodologist','rs-investigator','rs-examiner','rs-writer','rs-evidence-triage'),'invalid_agent','No default-agent fallback is allowed.')
        deadline=time.monotonic()+timeout
        async def bounded_request(method,path,data=None):
            remaining=deadline-time.monotonic()
            require(remaining>0,'model_timeout','Model step exhausted its wall-clock budget.',408)
            return await asyncio.wait_for(self.request(method,path,data),remaining)
        try:
            inventory=await bounded_request('GET','/api/agents/installed')
        except asyncio.TimeoutError:
            raise StudioError('model_timeout','Agent preflight exhausted the approved time budget.',408)
        rows=inventory if isinstance(inventory,list) else inventory.get('agents',[]) if isinstance(inventory,dict) else []
        matches=[a for a in rows if isinstance(a,dict) and a.get('name')==agent]
        require(len(matches)==1 and matches[0].get('filename','').startswith('research-studio--') and not matches[0].get('mcp_servers'), 'agent_preflight_failed', 'The app-owned agent inventory check failed. No default-agent fallback was attempted.',409)
        source=(Path(__file__).resolve().parent.parent/'workflows/one_step.py').read_text(encoding='utf-8')
        try:
            out=await bounded_request('POST','/api/workflows/run',{'source':source,'name':'Research Studio / '+agent,'args':{'agent':agent,'prompt':prompt,'model':model},'budget_total':tokens,'timeout_secs':max(60,min(3600,int(deadline-time.monotonic())))})
        except (asyncio.CancelledError,asyncio.TimeoutError):
            # A cancellation during a POST does not establish whether a run started.
            raise DispatchUnknown()
        except StudioError as e:
            if e.code in ('invalid_gateway_response','gateway_response_limit','response_limit') or (e.code=='gateway_refused' and e.status>=500):
                raise DispatchUnknown()
            raise
        rid=out.get('run_id') if isinstance(out,dict) else None
        if not isinstance(rid,str) or re.fullmatch(r'[A-Za-z0-9_-]+',rid) is None:
            raise DispatchUnknown()
        self.current=rid
        terminal=False
        try:
            await record_id(rid)
            while time.monotonic()<deadline:
                r=await bounded_request('GET','/api/workflows/runs/'+rid)
                require(isinstance(r,dict),'invalid_gateway_response','Workflow snapshot is not an object.',502)
                if r.get('status')=='finished':
                    terminal=True
                    result=r.get('result')
                    require(isinstance(result,dict) and result.get('ok') is True,'empty_model_result','The workflow finished without an agent result.',502)
                    return parse_object(result.get('payload'))
                if r.get('status') in ('failed','cancelled'):
                    terminal=True
                    raise StudioError('model_run_failed','Gateway workflow failed or was cancelled; inspect its native run record.',502)
                await asyncio.sleep(min(self.poll_seconds,max(0,deadline-time.monotonic())))
            raise StudioError('model_timeout','Model step exceeded its approved wall-clock limit.',408)
        except asyncio.CancelledError:
            if not terminal: await asyncio.shield(self.cancel())
            raise
        except Exception as error:
            # A polling error is not a stop. Try to stop the known run; otherwise
            # surface uncertainty and preserve its native ID rather than report failure
            # while a remote worker silently continues.
            if not terminal: await asyncio.shield(self.cancel())
            if isinstance(error,asyncio.TimeoutError):
                raise StudioError('model_timeout','The approved time budget was exhausted.',408)
            raise
        finally:self.current=None

    async def cancel(self):
        if not self.current:return
        rid=self.current
        async def stop():
            await self.request('POST','/api/workflows/runs/'+rid+'/cancel',{})
            for _ in range(20):
                row=await self.request('GET','/api/workflows/runs/'+rid)
                if isinstance(row,dict) and row.get('status') in ('finished','failed','cancelled'):
                    return True
                await asyncio.sleep(self.poll_seconds)
            return False
        try:
            if await asyncio.wait_for(stop(),30):return
        except (StudioError,aiohttp.ClientError,asyncio.TimeoutError):pass
        raise RemoteStopUnknown()

# Crossref is the app's only call to a service outside this machine (the gateway
# bridge above is loopback-only). It is OFF unless the operator opts in by setting
# this variable to exactly "1" in the KiroCrew/controller process environment before
# start. A model, an agent or a project record cannot set it. Documented in
# policies/authority-contract.json under "external_network".
CROSSREF_OPT_IN='RESEARCH_STUDIO_ALLOW_CROSSREF'
CROSSREF_DISABLED='Crossref is off: Research Studio makes no external calls unless the operator sets RESEARCH_STUDIO_ALLOW_CROSSREF=1 before starting it. Record sources by hand instead.'


def crossref_allowed() -> bool:
    return os.environ.get(CROSSREF_OPT_IN,'')=='1'


async def crossref_search(query: str,limit: int=10) -> list[dict]:
    """Metadata only. Fixed origin, no redirects, bounded GET retries and response.

    Refused before any socket is opened unless the operator opted in."""
    require(crossref_allowed(),'external_network_disabled',CROSSREF_DISABLED,403)
    params={'query':query,'rows':limit}
    for attempt in range(3):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25),trust_env=False) as s:
                async with s.get('https://api.crossref.org/works',params=params,headers={'User-Agent':'Research-Studio/0.5.1 (local scholarly metadata client)'},allow_redirects=False) as r:
                    if r.status in (429,502,503,504) and attempt<2:
                        await asyncio.sleep(1+attempt);continue
                    require(r.status==200,'literature_unavailable',f'Crossref returned HTTP {r.status}.',502)
                    raw=await read_limited(r.content,2_000_000);require(len(raw)<=2_000_000,'literature_limit','Metadata response exceeds the limit.',502)
                    data=json.loads(raw)
                    items=data.get('message',{}).get('items',[])
                    require(isinstance(items,list),'literature_shape','Unexpected metadata response.',502)
                    sources=[]
                    for item in items[:limit]:
                        doi=str(item.get('DOI',''))[:300]
                        title='; '.join(map(str,item.get('title',[])))[:1000] or doi or 'Untitled metadata record'
                        sources.append({'title':title,'doi':doi,'url':'https://doi.org/'+quote(doi,safe='/'),'access':'metadata','passage':'','location':'Crossref metadata API','license':'Metadata returned by Crossref; full-text rights not established.','limitations':'Bibliographic discovery only; source content and claim support not verified.','retracted':False,'verification':'metadata only','retraction_status':'not independently checked','publisher':str(item.get('publisher',''))[:500]})
                    return sources
        except (aiohttp.ClientError,asyncio.TimeoutError):
            if attempt<2:await asyncio.sleep(1+attempt);continue
            raise StudioError('literature_unavailable','Metadata service unavailable; no fabricated or stale fallback was used.',503)
        except (ValueError,AttributeError,TypeError):raise StudioError('literature_shape','Metadata response could not be parsed.',502)
    raise StudioError('literature_unavailable','Metadata service unavailable.',503)
