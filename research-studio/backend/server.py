"""Explicit loopback-only application server for development and offline use."""
from __future__ import annotations
import argparse
import json
import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit
from aiohttp import web

# `python backend/server.py` cannot resolve the package this module's own relative
# import needs, so it failed with a bare "attempted relative import with no known
# parent package" before anything else could explain it. Every documented and
# tested invocation uses the module form (START_HERE.md, tools/capture_ui.py,
# tests/test_browser.py), so say that here, ahead of the import that cannot work.
if __name__=='__main__' and __package__ in (None,''):
    raise SystemExit('Run the standalone server as a module: python -m backend.server --home <private data dir> [--port 5487]')
from .api import Runtime,OPS,wrapped,ROOT

def create_app(home: str | Path,token: str):
    rt=Runtime(home)
    @web.middleware
    async def guard(request,handler):
        host=request.host.split(':')[0]
        if host not in ('127.0.0.1','localhost'):return web.json_response({'error':'Host not allowed.'},status=403)
        origin=request.headers.get('Origin')
        if origin and origin!='http://'+request.host:return web.json_response({'error':'Origin not allowed.'},status=403)
        if request.path.startswith('/api/'):
            supplied=request.headers.get('Authorization','')
            if not secrets.compare_digest(supplied,'Bearer '+token):return web.json_response({'error':'Authentication required.','code':'unauthorized'},status=401)
            if request.method not in ('GET','HEAD') and request.headers.get('X-Studio-Client')!='1':return web.json_response({'error':'Client request marker required.'},status=403)
            request['studio_operator']=True
        response=await handler(request)
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['Cache-Control']='no-store'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return response
    app=web.Application(middlewares=[guard],client_max_size=11_000_000)
    for method,path,op in OPS:app.router.add_route(method,'/api/apps/research-studio'+path,wrapped(rt,op))
    async def static(request):
        name=request.match_info.get('name','index.html')
        if name not in ('index.html','app.mjs','studio.css','standalone.mjs','extensions.mjs','presentation.mjs'):raise web.HTTPNotFound()
        return web.FileResponse(ROOT/'ui'/name)
    app.router.add_get('/',static);app.router.add_get('/ui/{name}',static)
    async def close(app):await rt.close()
    app.on_cleanup.append(close);return app

def main():
    parser=argparse.ArgumentParser(description='Research Studio loopback server. No cloud services enabled implicitly.')
    parser.add_argument('--home',default=str(Path.home()/'.local/share/research-studio'))
    parser.add_argument('--port',type=int,default=5487)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('port must be 1024–65535')
    token=os.environ.get('RS_LOCAL_TOKEN') or secrets.token_urlsafe(32)
    if len(token)<24:parser.error('RS_LOCAL_TOKEN must be at least 24 characters')
    app=create_app(args.home,token)
    print(f'Open http://127.0.0.1:{args.port}/#token={token}',flush=True)
    print('Token is ephemeral; keep this URL private. Data home:',args.home,flush=True)
    web.run_app(app,host='127.0.0.1',port=args.port,access_log=None)
if __name__=='__main__':main()
