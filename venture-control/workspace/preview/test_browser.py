"""Offline HTML browser regressions. No live gateway or AWS connection."""
from pathlib import Path
import json
import os
import shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'test-output'
OUT.mkdir(exist_ok=True)
results=[]

def check(name, condition):
    if not condition:
        raise AssertionError(name)
    results.append(name)

with sync_playwright() as p:
    executable=os.environ.get('CHROMIUM_EXECUTABLE') or shutil.which('chromium')
    options={'executable_path':executable} if executable else {}
    browser=p.chromium.launch(headless=True,**options)
    context=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce')
    page=context.new_page();errors=[];requests=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:requests.append(r.url))
    html=(ROOT/'index.html').read_text()
    page.set_content(html,wait_until='load')
    check('offline mockup banner',page.get_by_text('INTERACTIVE MOCKUP · NOT LIVE').is_visible())
    check('17 folders rendered',page.locator('#desktop-tree [data-node]').count()==17)
    check('one top-level Venture root',page.locator('#desktop-tree > ul > li > .tree-row > .node').all_text_contents()==['Venture'])
    check('AWS has canonical owner in embedded catalog',page.evaluate("DATA.layout.nodes.find(n=>n.key==='aws-deploy').app")=='aws-operations')
    check('resources are required by embedded catalog',page.evaluate('DATA.catalog.require_resource_inventory') is True)
    check('all tabs have real panels',page.evaluate("[...document.querySelectorAll('[role=tab]')].every(t=>!!document.getElementById(t.getAttribute('aria-controls')))") is True)
    page.locator('#tab-overview').focus();page.keyboard.press('ArrowRight')
    check('arrow tab navigation',page.locator('#tab-coverage').get_attribute('aria-selected')=='true')
    page.keyboard.press('End');check('End selects last tab',page.locator('#tab-modes').get_attribute('aria-selected')=='true')
    page.keyboard.press('Home');check('Home selects first tab',page.locator('#tab-overview').get_attribute('aria-selected')=='true')
    for mode in ['teach','build','execute']:
        page.locator('#panel-overview [data-mode="'+mode+'"]').click()
        check(mode+' pressed state',page.locator('#panel-overview [data-mode="'+mode+'"]').get_attribute('aria-pressed')=='true')
        check(mode+' updates description',bool(page.locator('#mode-description').inner_text().strip()))
    page.locator('#desktop-tree [data-fold="web-aws"]').click()
    check('collapsed branch hidden',page.locator('#desktop-tree [data-node="frontend"]').count()==0)
    check('collapse preserves focus',page.evaluate("document.activeElement.dataset.fold")=='web-aws')
    page.keyboard.press('Enter');check('keyboard expands',page.locator('#desktop-tree [data-node="frontend"]').count()==1)
    page.locator('#folder-search').fill('finance')
    check('search keeps root ancestry',page.locator('#desktop-tree [data-node]').all_text_contents()==['Venture','Finance'])
    page.locator('#folder-search').fill('nothing-matches')
    check('search empty state',page.locator('#desktop-tree').inner_text().startswith('No matching folders.'))
    page.locator('#folder-search').fill('')
    # Research and Finance are modules of the single venture-control package (layout.v1.json).
    for key,owner in [('research','venture-control'),('finance','venture-control'),('aws-deploy','aws-operations')]:
        page.locator('#desktop-tree [data-node="'+key+'"]').click()
        check(key+' owner kept',owner in page.locator('#owner-line').inner_text())
        check(key+' selection focus kept',page.evaluate('document.activeElement.dataset.node')==key)
    page.locator('#desktop-tree [data-node="venture"]').click()
    page.locator('#tab-coverage').click()
    check('18 domains',page.locator('#domain-grid .domain').count()==18)
    check('32 service families',page.locator('#service-list span').count()==32)
    check('no invented PASS evidence',page.locator('#domain-grid .unknown').all_text_contents()==['NOT RUN']*18)
    for area in ['aws','venture']:
        page.locator('#coverage-area').select_option(area)
        check(area+' nine domains',page.locator('#domain-grid .domain').count()==9)
    page.locator('#coverage-area').select_option('all');page.locator('#coverage-search').fill('not-a-control')
    check('coverage empty state',page.locator('#domain-grid .empty').is_visible())
    page.locator('#coverage-search').fill('rollback')
    check('coverage query works',0<page.locator('#domain-grid .domain').count()<18)
    page.locator('#coverage-search').fill('');page.screenshot(path=str(OUT/'coverage.png'),full_page=True)
    page.locator('#tab-overview').click();page.locator('#preview-change').click()
    check('native change dialog visible',page.locator('#change-dialog').is_visible())
    for kind in ['copy','auth','aws','migration','proposal']:
        page.locator('#change-kind').select_option(kind)
        page.locator('#change-form button[type="submit"]').click()
        check(kind+' execution blocked','Execution: BLOCKED' in page.locator('#plan-result').inner_text())
    page.keyboard.press('Escape')
    check('Escape closes dialog',not page.locator('#change-dialog').is_visible())
    check('dialog returns focus',page.evaluate('document.activeElement.id')=='preview-change')
    # Responsive tests use the actual DOM at each size, not CSS-text assertions.
    for width in [320,360,390,768,800,1024,1440,1920,2560]:
        page.set_viewport_size({'width':width,'height':1050})
        for tab in ['overview','coverage','specialists','workflow','modes']:
            page.locator('#tab-'+tab).click()
            check(f'{width}px {tab} no page overflow',page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))
            check(f'{width}px {tab} one visible panel',page.locator('[role=tabpanel]:visible').count()==1)
        if width<=800:
            page.locator('#open-nav').click()
            check(f'{width}px mobile navigation opens',page.locator('#nav-dialog').is_visible())
            page.locator('#mobile-tree [data-node="finance"]').click()
            check(f'{width}px mobile selection closes',not page.locator('#nav-dialog').is_visible())
    page.set_viewport_size({'width':390,'height':1050});page.locator('#tab-overview').click();page.screenshot(path=str(OUT/'mobile.png'),full_page=True)
    page.set_viewport_size({'width':1440,'height':1100});page.locator('#desktop-tree [data-node="venture"]').click();page.locator('#panel-overview [data-mode="teach"]').click();page.screenshot(path=str(OUT/'desktop.png'),full_page=True)
    check('no JavaScript errors',not errors)
    check('no external network requests',not requests)
    check('preview has no storage API references',not any(name in html for name in ('localStorage','sessionStorage','indexedDB','document.cookie')))
    (OUT/'browser-tests.json').write_text(json.dumps({'passed':len(results),'checks':results,'javascript_errors':errors,'network_requests':requests,'browser':browser.version,'method':'Chromium page.set_content; offline mockup, not installed KiroCrew'},indent=2)+'\n')
    print(f'{len(results)} Chromium checks passed; no JavaScript errors; no network requests.')
    browser.close()
