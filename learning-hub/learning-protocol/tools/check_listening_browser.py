"""Actual audio decode/play/save/reopen checks on a trusted personal HTML edition.

This is software verification, not human listening or pronunciation evaluation.
No microphone, online voice, user browser profile or external service is used.
"""
from __future__ import annotations
import argparse,hashlib,json,tempfile
from pathlib import Path


def check(path,report_dir):
    from playwright.sync_api import sync_playwright
    path=Path(path).resolve();report_dir=Path(report_dir);report_dir.mkdir(parents=True,exist_ok=True)
    original_hash=hashlib.sha256(path.read_bytes()).hexdigest();network=[];errors=[]
    with tempfile.TemporaryDirectory(prefix='lp-audio-browser-',dir=report_dir) as temp, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,chromium_sandbox=True,args=['--mute-audio'])
        context=browser.new_context(accept_downloads=True,viewport={'width':1300,'height':1000})
        context.on('request',lambda req:network.append(req.url) if req.url.startswith(('https:','http:')) else None)
        page=context.new_page();page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(path.as_uri(),wait_until='load',timeout=120000)
        page.locator('#listening-panel').evaluate('(n)=>{n.open=true}')
        data=page.evaluate("JSON.parse(document.getElementById('learning-audio-data').textContent)")
        assert len(data['studios'])==len(data['media'])==8
        identifiers=[s['id'] for s in data['studios']]
        decoded=[]
        for identifier in identifiers:
            audio=page.locator('[data-listen="'+identifier+'"]')
            audio.evaluate('(a)=>{a.load()}')
            page.wait_for_function('(id)=>{let a=document.querySelector(`[data-listen="${id}"]`);return a.readyState>=2&&a.duration>5}',arg=identifier,timeout=30000)
            decoded.append(audio.evaluate('(a)=>a.duration'))
        first=data['studios'][0];identifier=first['id']
        page.locator('[data-speak="'+identifier+'"]').click()
        page.wait_for_function('(id)=>document.querySelector(`[data-listen="${id}"]`).currentTime>0.1',arg=identifier,timeout=20000)
        page.locator('[data-listen="'+identifier+'"]').evaluate('(a)=>a.pause()')
        for index,q in enumerate(first['questions']):
            page.locator(f'[data-answer="{identifier}:{index}"][value="{q["correct"]}"]').check()
        page.locator('[data-score="'+identifier+'"]').click()
        read=lambda:page.evaluate("JSON.parse(document.getElementById('learning-audio-data').textContent)")
        assert read()['attempts'][identifier]['first']['condition']=='audio-only self-report'
        assert read()['attempts'][identifier]['first']['correct']==3
        page.locator('[data-transcript="'+identifier+'"]').evaluate('(n)=>{n.open=true}')
        page.wait_for_function('(id)=>JSON.parse(document.getElementById("learning-audio-data").textContent).attempts[id].transcript',arg=identifier)
        page.locator('[data-score="'+identifier+'"]').click()
        assert read()['attempts'][identifier]['latest']['condition']=='assisted listening/reading'
        assert read()['attempts'][identifier]['first']['condition']=='audio-only self-report'
        assert page.evaluate("JSON.parse(document.getElementById('learning-progress-data').textContent).summary.overall.done")==0
        page.locator('[data-transcript="'+identifier+'"]').evaluate('(n)=>{n.open=false}')
        page.locator('[data-result="'+identifier+'"]').scroll_into_view_if_needed()
        page.screenshot(path=str(report_dir/'listening-panel.png'))
        import base64
        fixture=Path(temp)/'synthetic-recording-fixture.m4a'
        fixture.write_bytes(base64.b64decode(data['media'][identifier]['base64']))
        upload=page.locator('[data-recording="'+identifier+'"]')
        upload.locator('xpath=ancestor::details[1]').evaluate('(n)=>{n.open=true}')
        upload.set_input_files(str(fixture))
        page.wait_for_function('(id)=>Boolean(JSON.parse(document.getElementById("learning-audio-data").textContent).recordings[id])',arg=identifier)
        dimension=page.locator('[data-dimension="'+identifier+':intelligibility"]')
        dimension.select_option('3')
        assert dimension.input_value()=='0','Must not rate unplayed audio from text alone'
        personal_audio=page.locator('[data-own-audio="'+identifier+'"]')
        personal_audio.evaluate('(a)=>{a.load()}')
        page.wait_for_function('(id)=>document.querySelector(`[data-own-audio="${id}"]`).readyState>=2',arg=identifier)
        personal_audio.evaluate('(a)=>a.play()')
        page.wait_for_function('(id)=>document.querySelector(`[data-own-audio="${id}"]`).currentTime>0.1',arg=identifier)
        personal_audio.evaluate('(a)=>a.pause()')
        dimension.select_option('2')
        assert read()['pronunciation'][identifier]['dimensions']['intelligibility']==2
        page.locator('[data-reviewer="'+identifier+'"]').fill('Automated fixture — not a pronunciation reviewer')
        page.locator('[data-pronunciation-notes="'+identifier+'"]').fill('Persistence test only. No human speech was assessed.')
        with page.expect_download(timeout=60000) as event:page.locator('#save-copy').click()
        saved=Path(temp)/'personal-saved.html';event.value.save_as(saved)
        reopened=context.new_page();reopened.on('pageerror',lambda err:errors.append(str(err)))
        reopened.goto(saved.as_uri(),wait_until='load',timeout=120000)
        restored=reopened.evaluate("JSON.parse(document.getElementById('learning-audio-data').textContent)")
        assert restored['attempts']==read()['attempts']
        assert restored['media']==data['media']
        assert restored['recordings']==read()['recordings']
        assert restored['pronunciation']==read()['pronunciation']
        assert reopened.locator('[data-answer="'+identifier+':0"]:checked').count()==1
        assert reopened.evaluate("JSON.parse(document.getElementById('learning-progress-data').textContent).summary.overall.done")==0
        assert not network and not errors,(network,errors)
        report={'passed':True,'source_sha256':original_hash,'clips_decoded':len(decoded),
            'durations_seconds':decoded,'actual_playback_advanced':True,'save_download_reopened':True,
            'first_and_assisted_attempts_distinguished':True,'audio_bytes_and_answers_preserved':True,'local_recording_and_listener_notes_saved':True,'unplayed_audio_rating_rejected':True,'dimension_ratings_saved':True,
            'section_mastery_unchanged':True,'external_requests':network,'browser_errors':errors,
            'browser_version':browser.version,'human_listening_or_pronunciation_assessed':False,
            'scope':'Browser media/data behavior only. The test chooses authored answers; it is not a learner comprehension score.'}
        browser.close()
    assert hashlib.sha256(path.read_bytes()).hexdigest()==original_hash
    (report_dir/'listening-browser-report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('html',type=Path);p.add_argument('--report-dir',type=Path,required=True);a=p.parse_args()
    print(json.dumps(check(a.html,a.report_dir),indent=2))
