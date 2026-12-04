"""Exercise the actual Ego extraction callback against offline page fixtures."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'skills/personal-crew/scripts'))
import laya_ego_executor as executor


def test_visible_playlist_and_video_cards(chrome):
    page = chrome.new_page(viewport={"width": 1000, "height": 700})
    page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="""
      <style>ytd-rich-item-renderer,ytd-playlist-renderer,ytd-playlist-video-renderer {display:block;height:80px}</style>
      <ytd-rich-item-renderer><ytd-playlist-renderer>
        <a href="/watch?v=abcdefghijk&amp;list=PL1234">Play</a>
        <a id="title" href="/playlist?list=PL1234">Playlist</a>
      </ytd-playlist-renderer></ytd-rich-item-renderer>
      <ytd-playlist-video-renderer><a id="video-title" href="/watch?v=lmnopqrstuv&amp;list=PL1234">Video</a></ytd-playlist-video-renderer>
      <ytd-playlist-video-renderer><a id="video-title" href="/shorts/12345678901">Short</a></ytd-playlist-video-renderer>
      <ytd-rich-item-renderer><a href="/watch?v=zzzzzzzzzzz"><span>2:46</span></a>
        <h3><a class="ytLockupMetadataViewModelTitle" href="/watch?v=zzzzzzzzzzz">Actual upload title</a></h3>
        <yt-content-metadata-view-model>6 days ago</yt-content-metadata-view-model></ytd-rich-item-renderer>
      <ytd-rich-item-renderer><a href="/watch?v=yyyyyyyyyyy"><span>3:14</span></a></ytd-rich-item-renderer>
      <ytd-rich-item-renderer><a href="/shorts/abcdefghijk"></a><h3><a class="shortsLockupViewModelHostOutsideMetadataEndpoint" href="/shorts/abcdefghijk">Actual Short title</a></h3></ytd-rich-item-renderer>
      <ytd-playlist-video-renderer style="position:absolute;top:2000px"><a id="video-title" href="/watch?v=12345678901">Offscreen</a></ytd-playlist-video-renderer>
    """))
    page.goto('https://www.youtube.com/playlist?list=PL1234')
    script = executor._script('verify_read', {'spaceId': 1, 'expectedUrl': 'https://www.youtube.com/', 'expectedOrigin': 'https://www.youtube.com', 'href': None})
    callback = script.split('const youtubeRows = verified ? await page.evaluate(', 1)[1].split(').catch(() => { failure =', 1)[0]
    rows = page.evaluate(callback)
    assert [(row['kind'], row['title']) for row in rows] == [('playlist', 'Playlist'), ('video', 'Video'), ('video', 'Short'), ('video', 'Actual upload title'), ('video', 'Actual Short title')]
    assert rows[0]['url'].endswith('/playlist?list=PL1234')
    assert rows[3]['metadata'] == '6 days ago'
    page.close()


def test_visible_modern_history_and_liked_cards(chrome):
    page = chrome.new_page(viewport={"width": 800, "height": 600})
    page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="""
      <style>yt-lockup-view-model,ytd-rich-item-renderer {display:block;height:80px}</style>
      <ytd-rich-item-renderer><yt-lockup-view-model>
        <a href="/watch?v=abcdefghijk"><span>3:14</span></a>
        <h3><a class="ytLockupMetadataViewModelTitle" href="/watch?v=abcdefghijk">Visible video</a></h3>
      </yt-lockup-view-model></ytd-rich-item-renderer>
      <yt-lockup-view-model style="display:none"><h3><a class="ytLockupMetadataViewModelTitle" href="/watch?v=lmnopqrstuv">Hidden</a></h3></yt-lockup-view-model>
      <yt-lockup-view-model style="position:absolute;top:2000px"><h3><a class="ytLockupMetadataViewModelTitle" href="/watch?v=12345678901">Offscreen</a></h3></yt-lockup-view-model>
    """))
    script = executor._script('verify_read', {'spaceId': 1, 'expectedUrl': 'https://www.youtube.com/', 'expectedOrigin': 'https://www.youtube.com', 'href': None})
    callback = script.split('const youtubeRows = verified ? await page.evaluate(', 1)[1].split(').catch(() => { failure =', 1)[0]
    for url in ('https://www.youtube.com/playlist?list=LL', 'https://www.youtube.com/feed/history'):
        page.goto(url)
        rows = page.evaluate(callback)
        assert [(row['kind'], row['title']) for row in rows] == [('video', 'Visible video')]
    page.close()


def test_laya_link_candidates_are_in_viewport(chrome):
    page = chrome.new_page(viewport={"width": 800, "height": 600})
    page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="""
      <a href="/visible">Visible</a>
      <a href="/transparent" style="opacity:0">Transparent</a>
      <a href="/hidden" style="display:none">Hidden</a>
      <a href="/below" style="position:absolute;top:2000px">Below</a>
      <a href="/left" style="position:absolute;left:-200px">Left</a>
    """))
    page.goto('https://example.org/')
    script = executor._script('inspect', {'spaceName': 'fixture', 'url': 'https://example.org/'})
    callback = script.split('const links = await page.evaluate(', 1)[1].split(');\n  if (typeof snapshot', 1)[0]
    links = page.evaluate(callback)
    assert [(row['text'], row['href']) for row in links] == [('Visible', 'https://example.org/visible')]
    page.close()


def test_visible_transcript_extraction_uses_open_panel_only(chrome):
    page = chrome.new_page(viewport={"width": 800, "height": 600})
    page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="""
      <style>ytd-transcript-renderer,ytd-transcript-segment-renderer {display:block;height:50px}</style>
      <ytd-transcript-segment-renderer><span class="segment-timestamp">9:59</span><span class="segment-text">Outside panel</span></ytd-transcript-segment-renderer>
      <ytd-transcript-renderer><ytd-transcript-segment-renderer>
      <span class="segment-timestamp">0:01</span><span class="segment-text">Visible text</span>
      </ytd-transcript-segment-renderer>
      <ytd-transcript-segment-renderer style="display:none"><span class="segment-timestamp">0:02</span><span class="segment-text">Hidden text</span></ytd-transcript-segment-renderer>
      </ytd-transcript-renderer>
    """))
    page.goto('https://www.youtube.com/watch?v=abcdefghijk')
    script = executor._script('youtube_transcript_step', {'spaceId': 1, 'expectedUrl': 'https://www.youtube.com/watch?v=abcdefghijk', 'step': 'extract'})
    callback = script.split('segments = await page.evaluate(', 1)[1].split(');\n  } else failure', 1)[0]
    rows = page.evaluate(callback)
    assert rows == [{'time': '0:01', 'text': 'Visible text'}]
    assert executor._visible_transcript_segments(rows) == [{'start_ms': 1000, 'text': 'Visible text'}]
    page.close()


def test_subscription_preview_reads_only_one_visible_header_button(chrome):
    page = chrome.new_page(viewport={"width": 800, "height": 600})
    page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="""
      <ytd-c4-tabbed-header-renderer><ytd-subscribe-button-renderer><button>Subscribe</button></ytd-subscribe-button-renderer></ytd-c4-tabbed-header-renderer>
      <ytd-subscribe-button-renderer><button>Subscribed</button></ytd-subscribe-button-renderer>
    """))
    page.goto('https://www.youtube.com/@example/videos')
    script = executor._script('verify_read', {'spaceId': 1, 'expectedUrl': 'https://www.youtube.com/@example/videos',
                                               'expectedOrigin': 'https://www.youtube.com', 'href': None})
    callback = script.split('const youtubeSubscription = verified ? await page.evaluate(', 1)[1].split(').catch(() => null)', 1)[0]
    assert page.evaluate(callback) == 'Subscribe'
    page.evaluate("document.querySelector('ytd-c4-tabbed-header-renderer').insertAdjacentHTML('beforeend', '<ytd-subscribe-button-renderer><button>Subscribed</button></ytd-subscribe-button-renderer>')")
    assert page.evaluate(callback) is None
    page.evaluate("document.querySelector('ytd-c4-tabbed-header-renderer button').style.display = 'none'")
    assert page.evaluate(callback) == 'Subscribed'
    page.close()


def test_transcript_control_refuses_ambiguous_buttons(chrome):
    page = chrome.new_page(viewport={"width": 800, "height": 600})
    page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="""
      <ytd-video-description-transcript-section-renderer>
        <button>Show transcript</button><button>Show transcript</button>
      </ytd-video-description-transcript-section-renderer>
    """))
    url = 'https://www.youtube.com/watch?v=abcdefghijk'
    page.goto(url)
    script = executor._script('youtube_transcript_step', {'spaceId': 1, 'expectedUrl': url, 'step': 'show', 'receiptNonce': 'fixture'})
    result = page.evaluate("""async script => {
      const records = [], clicks = [];
      const p = {url: async () => location.href, evaluate: async (fn, arg) => fn(arg),
        click: async selector => clicks.push(selector), snapshot: async () => 'Video page'};
      const run = new Function('taskSpace', 'console', 'return (async () => {' + script + '\\n})()');
      await run(async () => ({page: () => p}), {log: value => records.push(JSON.parse(value))});
      return {records, clicks};
    }""", script)
    assert result['clicks'] == []
    assert result['records'][0]['failure'] == 'transcript_control_ambiguous'
    page.close()
