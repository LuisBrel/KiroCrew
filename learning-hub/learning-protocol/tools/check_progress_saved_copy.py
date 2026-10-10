"""Optional browser acceptance test of a trusted generated reading edition.

Uses an installed Playwright and Chrome in a new, sandboxed ephemeral context.
Actually downloads a saved copy, reopens it and verifies progress. Does not run
untrusted uploaded HTML, use a logged-in profile or change persistent settings.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import tempfile


def check(path:Path,browser:str,report_dir:Path):
    from playwright.sync_api import sync_playwright
    path=Path(path).resolve();report_dir=Path(report_dir).resolve()
    if path.suffix!='.html' or path.stat().st_size>160*1024*1024:
        raise ValueError('Expected a bounded generated HTML')
    report_dir.mkdir(parents=True,exist_ok=True)
    source_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    requests=[];failures=[]
    with tempfile.TemporaryDirectory(prefix='lp-saved-progress-') as temp, sync_playwright() as pw:
        instance=pw.chromium.launch(executable_path=browser,headless=True,chromium_sandbox=True)
        context=instance.new_context(accept_downloads=True,viewport={'width':1350,'height':950})
        context.on('request',lambda request:requests.append(request.url) if request.url.startswith(('http:','https:')) else None)
        page=context.new_page();page.on('pageerror',lambda error:failures.append(str(error)))
        page.goto(path.as_uri(),wait_until='load',timeout=120000)
        page.wait_for_function("document.getElementById('guide-page').complete && document.getElementById('guide-page').naturalWidth > 0",timeout=60000)
        read_state=lambda p:p.evaluate("JSON.parse(document.getElementById('learning-progress-data').textContent)")
        original=read_state(page);count=len(original['manifest']['items'])
        assert original['summary']['overall']['done']==0,'Use a pristine release template'
        item=original['manifest']['items'][0];identifier=item['id']
        page.locator('[data-section]').first.check()
        updated=read_state(page)
        assert updated['summary']['overall']['done']==1
        assert updated['summary']['overall']['percent']==int(1000/count+0.5)/10
        assert updated['summary']['units'][item['unit_id']]['done']==1
        assert 'Unsaved' in page.locator('#save-status').inner_text()
        page.locator('[data-read]').first.click()
        assert int(page.locator('#page-number').input_value())==updated['pages'][identifier]
        navigation={}
        if original.get('reader_profile')=='offline-links-v2':
            from check_reader_link_browser import exercise,read_links
            navigation=exercise(page)
            page.locator('#page-zoom').select_option('150')
        page.screenshot(path=str(report_dir/'checked-reader.png'))
        with page.expect_download(timeout=60000) as awaited:page.locator('#save-copy').click()
        download=awaited.value;saved=Path(temp)/'saved.html';download.save_as(saved)
        assert saved.is_file() and saved.stat().st_size>path.stat().st_size*.9
        reopened=context.new_page();reopened.on('pageerror',lambda error:failures.append(str(error)))
        reopened.goto(saved.as_uri(),wait_until='load',timeout=120000)
        reopened.wait_for_function("document.getElementById('guide-page').naturalWidth > 0",timeout=60000)
        data=read_state(reopened)
        assert data['state']['checked'][identifier] is True
        assert data['summary']['overall']['done']==1
        assert reopened.locator('[data-section]').first.is_checked()
        assert reopened.locator('#progress-text').inner_text().count('[x]')==1
        assert reopened.evaluate("JSON.parse(document.getElementById('guide-pages-data').textContent).length")==original['page_count']
        assert reopened.locator('#plain-text').inner_text()==page.locator('#plain-text').inner_text()
        if navigation:
            assert read_links(reopened)==read_links(page)
            assert reopened.locator('#page-zoom').input_value()=='150'
            assert reopened.locator('#page-surface').evaluate('(n)=>n.style.width')=='150%'
            again=exercise(reopened)
            assert again==navigation
            navigation['links_survive_saved_copy']=True
            navigation['saved_zoom_preserved']=True
        with reopened.expect_download(timeout=30000) as awaited:reopened.locator('#save-record').click()
        record=Path(temp)/'progress.json';awaited.value.save_as(record)
        exported=json.loads(record.read_text());assert exported['state']['checked'][identifier]
        reopened.on('dialog',lambda dialog:dialog.accept())
        reopened.locator('#reset-progress').click()
        assert read_state(reopened)['summary']['overall']['done']==0
        reopened.locator('#record-file').set_input_files(str(record))
        reopened.wait_for_function("JSON.parse(document.getElementById('learning-progress-data').textContent).summary.overall.done===1")
        bad=Path(temp)/'other-course.json'
        exported['state']['course_id']='OTHER-COURSE';bad.write_text(json.dumps(exported))
        reopened.locator('#record-file').set_input_files(str(bad))
        reopened.wait_for_function("document.getElementById('save-status').textContent.includes('different course')")
        assert read_state(reopened)['summary']['overall']['done']==1
        assert hashlib.sha256(path.read_bytes()).hexdigest()==source_hash
        report={**navigation,'passed':True,'sections':count,'rendered_pages':original['page_count'],
            'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'actual_download_reopened':True,'checked_state_persisted':True,'live_unit_and_overall_percent':True,
            'all_pages_and_text_preserved':True,'json_export_import':True,'wrong_course_rejected':True,
            'no_external_requests':not requests,'runtime_errors':failures,'browser_version':instance.version,
            'mastery_changed':False,'word_application_ui_tested':False}
        assert not requests and not failures,(requests,failures)
        context.close();instance.close()
    (report_dir/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reader',type=Path)
    parser.add_argument('--browser',default='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    parser.add_argument('--report-dir',type=Path,required=True);args=parser.parse_args()
    print(json.dumps(check(args.reader,args.browser,args.report_dir),indent=2))
