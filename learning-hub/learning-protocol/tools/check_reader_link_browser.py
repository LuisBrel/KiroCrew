"""Actual browser navigation tests for the generated PDF-link overlays."""
from __future__ import annotations
import hashlib
import json


def read_links(page):
    return page.evaluate("JSON.parse(document.getElementById('guide-links-data').textContent)")


def go(page,number):
    page.locator('#page-number').fill(str(number));page.locator('#go-page').click()
    page.wait_for_function('(n)=>{const i=document.getElementById("guide-page");return +i.dataset.page===n&&i.complete&&i.naturalWidth>0}',arg=number)


def aligned(page,rows):
    observed=page.locator('#page-links .page-link').evaluate_all('''nodes=>{
      const r=document.getElementById('guide-page').getBoundingClientRect();
      return nodes.map(n=>{const b=n.getBoundingClientRect();return [(b.left-r.left)/r.width,(b.top-r.top)/r.height,b.width/r.width,b.height/r.height]});
    }''')
    assert len(observed)==len(rows),'Rendered link count differs'
    assert all(abs(a-b)<0.002 for box,row in zip(observed,rows) for a,b in zip(box,row['box'])),'Overlay geometry drifted'


def exercise(page):
    links=read_links(page);data=page.evaluate("JSON.parse(document.getElementById('learning-progress-data').textContent)")
    assert data['reader_profile']=='offline-links-v2'
    assert len(links)==data['page_count']
    pair=None
    for index,rows in enumerate(links):
        for position,row in enumerate(rows):
            if row.get('label','').lower()!='answer / correction' or 'page' not in row:continue
            destination=row['page']
            returns=[(j,r) for j,r in enumerate(links[destination-1])
                if r.get('page')==index+1 and r.get('label','').lower()=='return to question']
            if returns:pair=(index+1,position,row,*returns[0]);break
        if pair:break
    assert pair is not None,'No genuine answer/return link pair found'
    source,position,answer,return_position,back=pair
    go(page,source);aligned(page,links[source-1])
    page.locator('#page-links .page-link').nth(position).click()
    page.wait_for_function('(n)=>+document.getElementById("guide-page").dataset.page===n',arg=answer['page'])
    page.wait_for_function('document.getElementById("guide-page").complete')
    aligned(page,links[answer['page']-1])
    page.locator('#page-links .page-link').nth(return_position).click()
    page.wait_for_function('(n)=>+document.getElementById("guide-page").dataset.page===n',arg=source)
    page.locator('#page-zoom').select_option('150')
    page.wait_for_function('document.getElementById("page-surface").style.width==="150%"')
    aligned(page,links[source-1])
    page.locator('#page-zoom').select_option('100')
    page.set_viewport_size({'width':390,'height':844});aligned(page,links[source-1])
    page.set_viewport_size({'width':1350,'height':950})
    link=page.locator('#page-links .page-link').nth(position)
    link.focus();link.press('Enter')
    page.wait_for_function('(n)=>+document.getElementById("guide-page").dataset.page===n',arg=answer['page'])
    reference=next(( (i+1,j,r) for i,rows in enumerate(links) for j,r in enumerate(rows)
        if 'page' in r and r['page']!=i+1 and r['label'].lower() not in ('answer / correction','return to question')),None)
    assert reference is not None,'No contents/reference link found'
    start,j,row=reference;go(page,start)
    page.locator('#page-links .page-link').nth(j).click()
    page.wait_for_function('(n)=>+document.getElementById("guide-page").dataset.page===n',arg=row['page'])
    for i,rows in enumerate(links):
        if any('url' in r for r in rows):
            go(page,i+1)
            assert page.locator('#page-links a[target="_blank"]').evaluate_all(
                'nodes=>nodes.every(n=>n.rel==="noopener noreferrer" && /^https?:/.test(n.href))')
    go(page,source)
    assert page.evaluate("JSON.parse(document.getElementById('learning-progress-data').textContent).state")==data['state']
    return {'internal_answer_return_round_trip':True,'link_overlay_alignment':True,
        'keyboard_link_activation':True,'reference_navigation':True,'safe_external_link_policy':True,
        'internal_links':sum('page' in r for rows in links for r in rows),
        'external_links':sum('url' in r for rows in links for r in rows),
        'link_data_sha256':hashlib.sha256(json.dumps(links,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()}
