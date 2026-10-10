#!/usr/bin/env python3
"""Report source age; optionally observe public HTTPS pages. Never marks a semantic review complete."""
from __future__ import annotations
import argparse,hashlib,json,re,time
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from pathlib import Path
from kitlib import KIT_ROOT,load,now,write_json,source_problems
ALLOWED={'itunes.apple.com','developer.apple.com','apps.apple.com','www.xcodebuildmcp.com','xcodebuildmcp.com','github.com','api.github.com','raw.githubusercontent.com','agentskills.io','developers.openai.com','learn.chatgpt.com','openai.com','code.claude.com','cursor.com','git-scm.com','docs.github.com','companycam.com','siteauditpro.com','anybox.app','store.noodlesoft.com','www.revenuecat.com','pypi.org'}
MAX_BYTES=3_000_000
DOWNLOAD_SECONDS=60  # the socket timeout bounds each read, not the whole download

def allowed(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname not in ALLOWED or u.username or u.password or u.port not in (None,443):
        raise ValueError('Only registered public HTTPS source hosts are allowed')
    return url
class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        allowed(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
class Text(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.data=[]
    def handle_starttag(self,tag,attrs):
        if tag in {'script','style','nav','footer'}:self.skip+=1
    def handle_endtag(self,tag):
        if tag in {'script','style','nav','footer'}:self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip:self.data.append(data)
def observe(s):
    profile=s.get('content_profile','default_v2')
    result={'content_profile':profile,'source_id':s['id'],'url':s['url'],'fetch_url':s.get('fetch_url',s['url']),'normalizer_version':2,'retrieved_at':now(),'semantic_review_updated':False}
    try:
        allowed(s['url'])
        req=Request(allowed(s.get('fetch_url',s['url'])),headers={'User-Agent':'AppleEngineeringKit-SourceCheck/2.2','Accept':'text/markdown,text/html,application/json,text/plain'})
        with build_opener(SafeRedirect()).open(req,timeout=12) as r:
            allowed(r.url);deadline=time.monotonic()+DOWNLOAD_SECONDS
            chunk=r.read1(65536) if hasattr(r,'read1') else None
            if not isinstance(chunk,(bytes,bytearray)):body=r.read(MAX_BYTES+1)  # no incremental read available
            else:
                chunks=[chunk];size=len(chunk)
                while chunk and size<=MAX_BYTES:
                    if time.monotonic()>deadline:raise ValueError('Source download exceeded its time budget')
                    chunk=r.read1(65536);chunks.append(chunk);size+=len(chunk)
                body=b''.join(chunks)
            if len(body)>MAX_BYTES:raise ValueError('Source exceeds bounded download size')
            if r.status!=200:raise ValueError('Unexpected HTTP status')
            text=body.decode('utf-8',errors='replace')
            shell=any(marker in text.lower() for marker in ['this page requires javascript','verify you are human','enable javascript and cookies','access denied'])
            content_type=r.headers.get('Content-Type','').split(';',1)[0].lower()
            shell=shell and content_type=='text/html'
            apple_catalog = urlsplit(s.get('fetch_url',s['url'])).hostname=='itunes.apple.com' and urlsplit(s.get('fetch_url',s['url'])).path=='/lookup'
            if content_type not in {'text/html','text/plain','text/markdown','application/json','application/octet-stream'} and not (apple_catalog and content_type=='text/javascript'):raise ValueError('Unsupported source content type')
            if content_type=='application/json' or (apple_catalog and content_type=='text/javascript'):
                payload=json.loads(text)
                if profile=='apple_docc_v1':
                    from docc_normalizer import normalize
                    text=normalize(payload)
                elif profile!='default_v2':
                    raise ValueError('Unknown source content profile')
                if s.get('json_fields'):
                    if not isinstance(payload,dict) or not all(key in payload for key in s['json_fields']):raise ValueError('Requested JSON source fields missing')
                    payload={key:payload[key] for key in s['json_fields']}
                if profile=='default_v2':text=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':'))
            if profile=='apple_docc_v1' and content_type!='application/json':raise ValueError('Registered DocC endpoint did not return JSON')
            if profile not in {'default_v2','apple_docc_v1'}:raise ValueError('Unknown source content profile')
            if 'html' in r.headers.get('Content-Type',''):
                parser=Text();parser.feed(text);text=' '.join(parser.data)
            text=text.strip() if profile=='apple_docc_v1' else re.sub(r'\s+',' ',text).strip()
            digest=hashlib.sha256(text.encode()).hexdigest()
            compatible=s.get('baseline_content_profile','default_v2')==profile
            baseline=s.get('baseline_sha256') if compatible else None
            result['baseline_profile_matches']=compatible
            result.update(status='unreadable_or_thin' if shell or len(text)<250 else 'unbaselined' if not baseline else 'same_hash' if digest==baseline else 'changed',sha256=digest,normalized_characters=len(text),http_status=r.status,content_type=content_type,final_url=r.url)
    except Exception as e:
        # No headers, cookies, env or remote response body are logged.
        result.update(status='fetch_error',error_type=type(e).__name__)
        if getattr(e,'reason',None) is not None:result['reason_type']=type(e.reason).__name__
        reason=result.get('reason_type','')
        result['next_action']='Check DNS/network on this host; do not disable TLS validation.' if reason in {'gaierror','NameResolutionError'} else 'Check exact URL, network, TLS trust and content type; no semantic approval was recorded.'
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ids',default='');p.add_argument('--fetch',action='store_true');p.add_argument('--strict',action='store_true');p.add_argument('--today',type=date.fromisoformat,default=date.today());a=p.parse_args()
    data=load(KIT_ROOT/'research/sources.json')['sources'];wanted=set(filter(None,a.ids.split(',')))
    if wanted-set(s['id'] for s in data):p.error('Unknown source ID')
    data=[s for s in data if not wanted or s['id'] in wanted]
    findings=source_problems({s['id']:s for s in data},[s['id'] for s in data],a.today)
    out={'checked_on':a.today.isoformat(),'network_requested':a.fetch,'source_count':len(data),'semantic_review_issues':findings,'observations':[], 'note':'HTTP/hash observations do not renew semantic review. Registry is never mutated.'}
    if a.fetch:
        out['observations']=[observe(s) for s in data]
        write_json(KIT_ROOT/'.local/source-observations.json',out)
    print(json.dumps(out,indent=2))
    failed=bool(findings) or any(x['status'] in {'fetch_error','unreadable_or_thin','changed','unbaselined'} for x in out['observations'])
    # A requested network check may not silently succeed when every request failed.
    network_failed=any(x['status'] in {'fetch_error','unreadable_or_thin'} for x in out['observations'])
    raise SystemExit(2 if network_failed or (a.strict and failed) else 0)
