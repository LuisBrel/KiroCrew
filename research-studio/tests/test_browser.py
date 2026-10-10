"""Chromium DOM + real HTTP backend via an explicit test transport bridge.
Managed Chromium blocks loopback navigation here. Production navigation/CSP and
native browser token storage are NOT established by these tests.
"""
import base64
import urllib.request
import urllib.error
import contextlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
TOKEN='research-studio-browser-test-token-only'

@pytest.fixture(scope='module')
def live_server(tmp_path_factory):
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    home=tmp_path_factory.mktemp('browser-data')
    process=subprocess.Popen([sys.executable,'-m','backend.server','--home',str(home),'--port',str(port)],cwd=ROOT,env={**{k:v for k,v in os.environ.items() if k not in ('RS_GATEWAY_URL','RS_GATEWAY_TOKEN')},'RS_LOCAL_TOKEN':TOKEN},stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1',port))==0:break
        if process.poll() is not None:raise RuntimeError(process.stderr.read().decode())
        time.sleep(.05)
    else:process.terminate();raise RuntimeError('Server failed to start')
    yield f'http://127.0.0.1:{port}'
    process.terminate()
    try:process.wait(timeout=10)
    except subprocess.TimeoutExpired:process.kill();process.wait()

@pytest.fixture(scope='module')
def browser():
    binary=os.environ.get('RS_CHROMIUM_PATH') or shutil.which('chromium')
    if not binary:pytest.skip('Chromium not available; install a compatible Chromium and the development requirements separately.')
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,executable_path=binary,args=['--no-sandbox'])
        yield b;b.close()

def mount_page(page):
    page.evaluate("() => window.__studioDispose?.()")
    page.set_content('<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0"><div id="studio" class="rs-studio"></div></body></html>')
    page.add_style_tag(content=(ROOT/'ui/studio.css').read_text())
    ext_url=page.evaluate("code => URL.createObjectURL(new Blob([code],{type:'text/javascript'}))",(ROOT/'ui/extensions.mjs').read_text())
    presentation_url=page.evaluate("code => URL.createObjectURL(new Blob([code],{type:'text/javascript'}))",(ROOT/'ui/presentation.mjs').read_text())
    code=(ROOT/'ui/app.mjs').read_text().replace("'./presentation.mjs'",json.dumps(presentation_url)).replace("'./extensions.mjs'",json.dumps(ext_url))+"\nwindow.__mountStudio=mountStudio;"
    page.add_script_tag(content=code,type='module')
    page.wait_for_function('typeof window.__mountStudio === "function"')
    page.evaluate("""() => {
      const api={
        async get(path){return this.request('GET',path)},
        async post(path,data){return this.request('POST',path,data)},
        async request(method,path,data){const r=await window.__studioHTTP({method,path,data});if(r.status>=400)throw new Error(r.body.error||'Request failed');return r.body},
        async download(path){const r=await window.__studioHTTP({method:'GET',path,binary:true});if(r.status>=400)throw new Error('Export failed');const b=Uint8Array.from(atob(r.body),c=>c.charCodeAt(0));return new Blob([b],{type:'application/zip'})}
      };
      window.__studioDispose=window.__mountStudio(document.querySelector('#studio'),{api,host:false});
    }""")
    expect(page.get_by_role('button',name='＋ New project',exact=True)).to_be_visible()

@pytest.fixture
def page(browser,live_server):
    context=browser.new_context(viewport={'width':1440,'height':1050},accept_downloads=True)
    page=context.new_page()
    def bridge(args):
        assert args['path'].startswith('/api/apps/research-studio/')
        data=json.dumps(args['data']).encode() if args.get('data') is not None else None
        req=urllib.request.Request(live_server+args['path'],data=data,method=args['method'],headers={'Authorization':'Bearer '+TOKEN,'X-Studio-Client':'1','Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=30) as r:
                raw=r.read();return {'status':r.status,'body':base64.b64encode(raw).decode() if args.get('binary') else json.loads(raw)}
        except urllib.error.HTTPError as e:return {'status':e.code,'body':json.loads(e.read())}
    page.expose_function('__studioHTTP',bridge)
    mount_page(page)
    yield page
    context.close()

def create(page,title='Browser study'):
    page.get_by_role('button',name='＋ New project',exact=True).click()
    dialog=page.locator('dialog');dialog.locator('[name=title]').fill(title)
    dialog.get_by_role('button',name='Create project',exact=True).click()
    expect(page.locator('h1')).to_have_text(title)
    expect(page.get_by_role('heading',name='Your attempt')).to_be_visible()

def save_attempt(page,content='Compare two sample sizes under independence and measure the variability of sample means.'):
    page.locator('form[data-form=attempt] textarea').fill(content)
    page.get_by_role('button',name='Save my attempt',exact=True).click()
    expect(page.get_by_role('button',name='Run structural check',exact=True)).to_be_enabled()

def test_create_real_project(page):
    create(page,'Actual browser project')
    expect(page.get_by_text('Independent competence: not certified',exact=True)).to_be_visible()

def test_guided_attempt_feedback_and_advance(page):
    create(page,'Guided browser project');save_attempt(page)
    page.get_by_role('button',name='Run structural check',exact=True).click()
    expect(page.get_by_role('heading',name='Review and iterate')).to_be_visible()
    page.locator('[name=reflection]').fill('I narrowed the scope and distinguished the outcome from the hypothesis.')
    page.locator('[name=acknowledge]').check();page.get_by_role('button',name='Accept review and advance',exact=True).click()
    expect(page.get_by_role('heading',name='Find and inspect evidence',exact=True)).to_be_visible()

def test_hint_is_recorded_before_display(page):
    create(page,'Assistance browser project')
    page.get_by_role('button',name='Give me one small step',exact=True).click()
    expect(page.get_by_role('heading',name='One small next action')).to_be_visible()
    page.locator('[data-view=learning]').click()
    expect(page.get_by_text('Step 1: hint',exact=False)).to_be_visible()

def test_experiment_is_real_and_exportable(page):
    create(page,'Experiment browser project');page.locator('[data-view=experiments]').click()
    page.get_by_role('button',name='Review experiment plan',exact=True).click()
    expect(page.get_by_role('heading',name='Approve this exact run?')).to_be_visible()
    page.locator('dialog [name=confirm]').check();page.get_by_role('button',name='Approve and start',exact=True).click()
    expect(page.get_by_text('completed',exact=True)).to_be_visible(timeout=15000)
    page.locator('[data-view=experiments]').click()
    expect(page.get_by_text('Observed ratio',exact=True)).to_be_visible()
    page.locator('[data-view=manuscript]').click()
    with page.expect_download() as download:page.get_by_role('button',name='Export research bundle',exact=True).click()
    assert download.value.suggested_filename.endswith('.zip')

def test_source_xss_is_text_not_code(page):
    create(page,'Source browser project');page.locator('[data-view=evidence]').click()
    page.locator('[name=title]').fill('<img src=x onerror="window.rsPwned=1">')
    page.locator('[name=url]').fill('https://example.org/source')
    page.locator('form[data-form=source] button[type=submit]').click()
    expect(page.get_by_role('link',name='<img src=x onerror="window.rsPwned=1"> ↗')).to_be_visible()
    assert page.evaluate('window.rsPwned') is None

def test_model_absence_is_not_simulated(page):
    create(page,'Model unavailable project');save_attempt(page)
    page.get_by_role('button',name='Ask the mentor to evaluate',exact=True).click()
    page.get_by_role('dialog',name='Choose a configured mentor model').get_by_role('button',name='Review mentor plan',exact=True).click()
    page.locator('dialog [name=confirm]').check();page.get_by_role('button',name='Approve and start',exact=True).click()
    expect(page.get_by_text('blocked',exact=True)).to_be_visible(timeout=10000)
    expect(page.locator('.rs-banner.rs-error').filter(has_text='No authenticated KiroCrew workflow provider')).to_be_visible()

def test_mobile_has_no_document_overflow(page):
    create(page,'Mobile project');page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.locator('[data-view=learning]').click()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')

def test_native_unavailable_refuses_without_fake_binding(page):
    create(page,'Native availability project')
    page.get_by_role('button',name='Create native project link',exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('require an authenticated KiroCrew')
    expect(page.get_by_text('Not linked',exact=True)).to_be_visible()

def test_manuscript_revision_is_durable(page):
    create(page,'Manuscript browser project');page.locator('[data-view=manuscript]').click()
    page.locator('form[data-form=manuscript] textarea').fill('We used a prespecified synthetic study. This does not establish a result about human learning.')
    page.get_by_role('button',name='Save section revision',exact=True).click()
    expect(page.get_by_text('We used a prespecified synthetic study.',exact=False).last).to_be_visible()
    mount_page(page);expect(page.locator('h1')).to_have_text('Manuscript browser project')
    page.locator('[data-view=manuscript]').click()
    expect(page.get_by_text('We used a prespecified synthetic study.',exact=False).last).to_be_visible()

def test_library_can_filter(page):
    create(page,'Library browser project');page.locator('[data-view=library]').click()
    page.locator('#library-query').fill('ScienceBuddy')
    expect(page.locator('#library-list article')).to_have_count(1)

def test_no_javascript_errors(page):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    create(page,'Navigation project')
    for name in ['guide','evidence','methods','experiments','runs','manuscript','learning','improve','library','activity']:
        page.locator('[data-view='+name+']').click()
    assert errors==[]


def test_unsaved_attempt_does_not_leak_between_projects(page):
    create(page, 'Draft isolation first')
    page.locator('form[data-form=attempt] textarea').fill('PRIVATE DRAFT ONLY IN FIRST PROJECT')
    create(page, 'Draft isolation second')
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('')
    page.locator('#project-select').select_option(label='Draft isolation first')
    expect(page.locator('form[data-form=attempt] textarea')).to_have_value('PRIVATE DRAFT ONLY IN FIRST PROJECT')


def test_default_dark_primary_button_has_readable_contrast(page):
    create(page, 'Appearance project')
    page.get_by_role('button',name='Change appearance',exact=True).click()
    colors=page.locator('form[data-form=attempt] .primary').evaluate("el => {const s=getComputedStyle(el);return [s.color,s.backgroundColor]}")
    import re
    def luminance(color):
        values=[float(n)/255 for n in re.findall(r'[\d.]+',color)[:3]]
        linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
        return sum(a*b for a,b in zip(linear,[.2126,.7152,.0722]))
    a,b=sorted(map(luminance,colors))
    assert (b+.05)/(a+.05)>=4.5
