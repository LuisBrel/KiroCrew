"""Shared HTTP handlers for a loopback server and KiroCrew AppRoute hooks."""
from __future__ import annotations
import asyncio
import json
import os
import secrets
import shutil
from pathlib import Path
from aiohttp import web
from .common import StudioError,digest,dumps,fields,finite_tree,integer,require,safe_id,scrub,text,read_limited
from .engine import Engine,CURRICULUM,METHODS
from .store import Store
from .jobs import Jobs
from .exports import project_zip,check_manuscript,archive_import
from .providers import GatewayProvider
ROOT=Path(__file__).resolve().parent.parent
MAX_BODY=2_000_000

class Runtime:
    def __init__(self,home: str | Path):
        self.store=Store(home);self.jobs=Jobs(self.store);self.engine=Engine(self.store);self.extraction_slots=asyncio.Semaphore(2)
        from .native import NativeBinder
        self.native=NativeBinder(self.store)
    async def close(self):await self.jobs.close()

def require_utf8(value) -> None:
    """Reject lone surrogates that JSON text permits but UTF-8 cannot encode.

    A body such as {"title":"\\ud800"} parses cleanly, so the store write or a
    later export raised an unhandled UnicodeEncodeError and the route answered a
    generic HTTP 500. Reject it here with the app's labelled 400 instead. A valid
    surrogate pair ("\\ud83d\\ude00" -> an emoji) still passes.
    """
    if isinstance(value,str):
        try:value.encode('utf-8')
        except UnicodeEncodeError:raise StudioError('invalid_unicode','Text must be UTF-8 encodable; lone surrogates are not allowed.')
    elif isinstance(value,list):
        for item in value:require_utf8(item)
    elif isinstance(value,dict):
        for key,item in value.items():require_utf8(key);require_utf8(item)


async def body(request,limit=MAX_BODY) -> dict:
    require(request.content_length is None or request.content_length<=limit,'request_too_large','Request is too large.',413)
    raw=await read_limited(request.content,limit)
    require(len(raw)<=limit,'request_too_large','Request is too large.',413)
    try:d=json.loads(raw,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite')))
    except (ValueError,UnicodeError):raise StudioError('invalid_json','Expected finite, valid JSON.')
    require(isinstance(d,dict),'invalid_object','Expected a JSON object.');finite_tree(d);require_utf8(d);return d

def actor(request) -> str:
    # Standalone middleware sets this only after bearer verification. Kiro middleware
    # sets app == '' for positively identified dashboard-user requests. Missing is denied.
    require(request.get('studio_operator') is True or request.get('app')=='','human_required','An authenticated dashboard user is required. Agent/app tokens cannot approve or mutate this studio.',403)
    return 'operator'

def provider_for(request):
    factory=request.app.get('studio_provider_factory')
    if factory:return factory(request)
    if request.get('studio_operator') is True:
        # Explicit environment opt-in for standalone usage. Never persist the token.
        # The host's dashboard API authenticates a session COOKIE: the same token the CLI
        # issues is refused with 403 as ``Authorization: Bearer`` on every route probed
        # (agents, chat folders, models, workflow runs), so a bridge that can only send a
        # Bearer could never reach the workflows the wiring guide documents. Either
        # credential is accepted here; set RS_GATEWAY_COOKIE to a dashboard session's
        # ``mc_token_5476=...`` value when the host wants a cookie.
        base=os.environ.get('RS_GATEWAY_URL');token=os.environ.get('RS_GATEWAY_TOKEN');cookie=os.environ.get('RS_GATEWAY_COOKIE')
        if base and (token or cookie):
            headers={'X-Session-Key':'dashboard:ui'}
            if token:headers['Authorization']='Bearer '+token
            if cookie:headers['Cookie']=cookie
            return GatewayProvider(base,headers)
        return None
    # Running inside the gateway. Derive loopback port from the socket, never the
    # untrusted Host header. Preserve only ephemeral delegated auth, never internal secrets.
    transport=request.transport; sock=transport.get_extra_info('sockname') if transport else None
    if not sock:return None
    scheme='https' if transport.get_extra_info('ssl_object') else 'http'
    base=scheme+'://127.0.0.1:'+str(sock[1])
    h={k:request.headers[k] for k in ('Authorization','Cookie','X-Session-Key') if k in request.headers}
    if not h.get('Authorization') and not h.get('Cookie'):return None
    return GatewayProvider(base,h)

async def handle(request: web.Request,rt: Runtime,op: str):
    actor(request)
    if op=='health':
        return {'app':'research-studio','version':'0.5.1','database':await asyncio.to_thread(rt.store.verify),'docker_cli':bool(shutil.which('docker')),'quarto_cli':bool(shutil.which('quarto')),'models':'Delegated KiroCrew workflow transport; no model bundled.','host_mode':'standalone' if request.get('studio_operator') else 'kirocrew','claims':['No autonomous learning credit','No automatic publication','No automatic software installation']}
    if op=='curriculum':
        from .learning import MODULES
        return {'curriculum':CURRICULUM,'methods':METHODS,'modules':MODULES}
    if op=='projects':return {'projects':await asyncio.to_thread(rt.store.projects)}
    if op=='create':
        d=await body(request);fields(d,{'title','question','method','key'},{'title','question','method','key'})
        require(isinstance(d['method'],str) and d['method'] in METHODS,'invalid_method','Unknown method pack.')
        return await asyncio.to_thread(rt.store.create,text(d['title'],'title',120),text(d['question'],'question',4000),d['method'],safe_id(d['key']))
    if op=='snapshot':
        from .transport import snapshot_summary
        phase=request.query.get('phase');module=request.query.get('module')
        require(phase is None or phase.isascii() and phase.isdigit() and len(phase)<3,'invalid_phase','Invalid focus phase.')
        return snapshot_summary(await asyncio.to_thread(rt.store.snapshot,safe_id(request.match_info['pid']),window=20,focus_phase=int(phase) if phase is not None else None,focus_module=module))
    if op=='records':
        from .transport import record_summary
        pid=safe_id(request.match_info['pid'])
        def qint(name,default=None):
            raw=request.query.get(name)
            if raw is None:return default
            require(raw.isascii() and raw.isdigit() and len(raw)<=12,'invalid_cursor','Invalid pagination integer.')
            return int(raw)
        kind=request.query.get('kind');safe_id(kind) if kind else None
        page=await asyncio.to_thread(rt.store.record_page,pid,kind=kind,before=qint('before'),limit=qint('limit',50),revision=qint('revision'))
        page['records']=[record_summary(r) for r in page['records']];return page
    if op=='record':
        return await asyncio.to_thread(rt.store.record_get,safe_id(request.match_info['pid']),safe_id(request.match_info['rid']))
    if op in ('learning','screening'):
        from .store import Tx
        from .learning import state, portfolio
        from .evidence import screening_summary
        def read():
            with rt.store.connection() as c:
                tx=Tx(c,safe_id(request.match_info['pid']));tx.project()
                return (portfolio(tx) if request.query.get('portfolio')=='1' else state(tx)) if op=='learning' else screening_summary(tx)
        return await asyncio.to_thread(read)
    if op=='document':
        from .documents import extract_document
        from .evidence import store_document
        d=await body(request,11_000_000)
        fields(d,{'project_id','source_id','filename','content_base64','rights','revision','key'},{'project_id','source_id','filename','content_base64','rights','revision','key'})
        pid=safe_id(d['project_id']);source=await asyncio.to_thread(rt.store.record_get,pid,safe_id(d['source_id']))
        require(source['kind']=='source','invalid_source','Select a source record.')
        text(d['rights'],'permission record',3000,10);integer(d['revision'],'revision',0,10**9);safe_id(d['key'])
        require(not rt.store.project_get(pid).get('archived_at'),'project_archived','Restore the archived project first.',409)
        async with rt.extraction_slots:parsed=await extract_document(d['filename'],d['content_base64'])
        payload={**parsed,'source_id':d['source_id'],'filename':d['filename'],'rights':d['rights']}
        def save(tx):
            require(not tx.project().get('archived_at'),'project_archived','Restore this archived project before importing a document.',409)
            return store_document(tx,payload)
        return await asyncio.to_thread(rt.store.mutate,pid,'document.import',payload,save,expected=d['revision'],key=d['key'],actor='operator')
    if op=='deletion_preview':
        from .lifecycle import delete_preview
        return await asyncio.to_thread(delete_preview,rt.store,safe_id(request.match_info['pid']))
    if op=='erase':
        from .lifecycle import erase_project
        return await asyncio.to_thread(erase_project,rt.store,await body(request))
    if op=='retention':
        from .lifecycle import retention_preview
        raw=request.query.get('days','90');require(raw.isascii() and raw.isdigit() and len(raw)<6,'invalid_days','Enter a whole number of days.')
        return await asyncio.to_thread(retention_preview,rt.store,int(raw))
    if op=='method':
        key=safe_id(request.match_info['mid']);require(key in METHODS,'invalid_method','Unknown method pack.')
        return {'id':key,'content':(ROOT/'method-packs'/(key+'.md')).read_text(encoding='utf-8')}
    if op=='manuscript_html':
        from .exports import manuscript_html
        pid=safe_id(request.match_info['pid']);snap=await asyncio.to_thread(rt.store.snapshot,pid);content=await asyncio.to_thread(manuscript_html,snap)
        return web.Response(text=content,content_type='text/html',headers={'Content-Disposition':'attachment; filename="research-manuscript.html"','Cache-Control':'no-store'})
    if op=='command':
        d=await body(request);fields(d,{'project_id','action','payload','revision','key'},{'project_id','action','payload','revision','key'})
        pid=safe_id(d['project_id']);action=text(d['action'],'action',80)
        result=await asyncio.to_thread(rt.engine.command,pid,action,d['payload'],expected=d['revision'],key=safe_id(d['key']))
        if action=='job.start':
            job=result['result'];actual=rt.jobs.get(pid,job['id'])
            if actual['status']=='queued':
                try:
                    provider=provider_for(request)
                except (StudioError, ValueError) as error:
                    rt.jobs.change(pid,job['id'],status='blocked',error={'code':'provider_configuration','message':'The configured model transport is invalid. Check the loopback origin and authentication before reviewing a new plan.'})
                else:
                    await rt.jobs.launch(pid,job['id'],provider)
        return result
    if op=='native':
        d=await body(request);fields(d,{'project_id'},{'project_id'})
        return await rt.native.bind(safe_id(d['project_id']),provider_for(request))
    if op=='control':
        d=await body(request);fields(d,{'project_id','job_id','action'},{'project_id','job_id','action'})
        return await rt.jobs.control(safe_id(d['project_id']),safe_id(d['job_id']),d['action'],provider_for(request))
    if op=='export':
        pid=safe_id(request.match_info['pid']);private=request.query.get('private')=='1'
        data=await asyncio.to_thread(project_zip,rt.store,pid,private)
        return web.Response(body=data,content_type='application/zip',headers={'Content-Disposition':'attachment; filename="research-project-'+pid[:8]+'.zip"','Cache-Control':'no-store'})
    if op=='validation':return check_manuscript(await asyncio.to_thread(rt.store.snapshot,safe_id(request.match_info['pid'])))
    if op=='import':
        d=await body(request);fields(d,{'archive','key'},{'archive','key'})
        return await asyncio.to_thread(archive_import,rt.store,d['archive'],safe_id(d['key']))
    if op=='catalog':return json.loads((ROOT/'research/repository-review.json').read_text(encoding='utf-8'))
    raise StudioError('not_found','Endpoint not found.',404)

OPS=[('GET','/health','health'),('GET','/curriculum','curriculum'),('GET','/projects','projects'),('POST','/projects','create'),('GET','/projects/{pid}','snapshot'),('POST','/command','command'),('POST','/native','native'),('POST','/control','control'),('GET','/projects/{pid}/export','export'),('GET','/projects/{pid}/validation','validation'),('POST','/import','import'),('GET','/catalog','catalog')]

OPS.extend([
 ('GET','/projects/{pid}/records','records'),('GET','/projects/{pid}/records/{rid}','record'),
 ('GET','/projects/{pid}/learning','learning'),('GET','/projects/{pid}/screening','screening'),
 ('POST','/documents','document'),('GET','/projects/{pid}/deletion-preview','deletion_preview'),
 ('POST','/erase','erase'),('GET','/retention','retention'),('GET','/methods/{mid}','method'),
 ('GET','/projects/{pid}/manuscript.html','manuscript_html')])

def wrapped(rt: Runtime,op: str):
    async def handler(request,ctx=None):
        try:
            result=await handle(request,rt,op)
            return result if isinstance(result,web.StreamResponse) else web.json_response(result,headers={'Cache-Control':'no-store'})
        except StudioError as e:return web.json_response({'error':e.message,'code':e.code},status=e.status,headers={'Cache-Control':'no-store'})
        except Exception as e:
            import logging
            # A StudioError can arrive as a *different* class object: the host can
            # hold more than one module object for an app, and a reloaded ``common``
            # mints a new class that the handler bound earlier cannot catch. Its
            # real reason must still reach the operator instead of an opaque 500
            # (observed live: a bounded ``invalid_integer`` became internal_error),
            # so recognize the shape. Success is still never reported.
            code=getattr(e,'code',None);message=getattr(e,'message',None);status=getattr(e,'status',None)
            if isinstance(code,str) and isinstance(message,str) and type(status) is int and 400<=status<600:
                return web.json_response({'error':message,'code':code},status=status,headers={'Cache-Control':'no-store'})
            # Name the class's module too: the bare name cannot distinguish a second
            # copy of a shared type, which is exactly what this branch exists for.
            logging.getLogger('research-studio').error('Endpoint %s failed (%s.%s)',op,type(e).__module__,type(e).__name__)
            return web.json_response({'error':'The operation failed. No success was reported. Check local diagnostics.','code':'internal_error'},status=500)
    return handler
