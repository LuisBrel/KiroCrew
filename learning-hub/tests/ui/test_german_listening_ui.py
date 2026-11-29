"""Native Study and extracted offline pack, with actual MP3 playback."""
import importlib.util
import json
from mimetypes import guess_type
from pathlib import Path
import re
from urllib.parse import urlsplit
from zipfile import ZipFile

import pytest

expect = pytest.importorskip('playwright.sync_api').expect


ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT / 'learning-protocol/knowledge/german-a1-b2/listening-studios.json').read_bytes())
BUILDER = ROOT / 'learning-protocol/tools/build_german_listening_pack.py'
PLAN, SHOP = CATALOG['studios'][:2]
CARD = '[data-part="listening-studio"]'


def serve_test_asset(route):
    path = urlsplit(route.request.url).path
    audio = re.fullmatch(r'/apps/learning-hub/api/courses/german/study/(s-[\d-]+)/listening/(DE-LISTEN-[A-Z0-9-]+)', path)
    if audio:
        section, identifier = audio.groups()
        assert identifier in CATALOG['study_locations']['german'][section]
        target = ROOT / 'ui' / 'app' / 'german-listening' / f'{identifier}.mp3'
        return route.fulfill(path=target, content_type='audio/mpeg')
    target = (ROOT / path.lstrip('/')).resolve()
    if ROOT in target.parents and target.is_file():
        return route.fulfill(path=target, content_type='application/javascript' if target.suffix == '.mjs' else guess_type(target.name)[0])
    return route.fulfill(status=404)


def play(page, card):
    audio = card.locator('audio')
    audio.evaluate('audio => audio.play()')
    page.wait_for_function('id => document.querySelector(`#${id} audio`).currentTime > 0.3', arg=card.get_attribute('id'))
    assert audio.evaluate('audio => audio.played.length === 1 && audio.duration > 3 && !audio.error')
    return audio


def choose(card, studio, *, first_wrong=False):
    for index, question in enumerate(studio['questions']):
        choice = question['correct']
        if first_wrong and index == 0:
            choice = (choice + 1) % len(question['options'])
        card.locator('fieldset').nth(index).locator(f'input[value="{choice}"]').check()
    card.get_by_role('button', name='Check answers').click()
    return card.locator('[data-part="listening-result"]')


def test_study_listening_feedback_and_navigation_stop_audio_on_phone(harness):
    h = harness(viewport=(390, 844), is_mobile=True, has_touch=True)
    page = h.page
    page.route('http://learning-hub.test/**', serve_test_asset)
    page.add_init_script('window.__lhHarness = {fixtures: ["shell", "german-listening"]};')
    page.goto('http://learning-hub.test/tests/ui/harness/index.html#/german/u4/s-4-1/study')
    card = page.locator(f'#{PLAN["id"]}')
    jump = page.get_by_role('button', name='Listening practice')
    jump.focus()
    page.keyboard.press('Enter')
    expect(card.get_by_role('heading')).to_be_focused()
    expect(card.get_by_text('Synthetic German narration')).to_be_visible()
    assert page.locator(CARD).count() == 1
    assert page.evaluate('document.documentElement.scrollWidth === document.documentElement.clientWidth')
    expect(card.locator('details')).not_to_have_attribute('open', '')
    card.get_by_role('button', name='Check answers').click()
    expect(card.get_by_text('Answer every question before checking.')).to_be_visible()
    expect(card.locator('input').first).to_be_focused()
    result = choose(card, PLAN, first_wrong=True)
    expect(result).to_contain_text(f'{len(PLAN["questions"])-1} of {len(PLAN["questions"])} correct. Answer practice.')
    expect(card.locator('q').first).to_have_text(PLAN['questions'][0]['evidence'])
    expect(card.locator('details')).not_to_have_attribute('open', '')
    assert not page.evaluate('window.__lhApi.calls.some(call => call.method === "POST")')

    save = card.get_by_role('button', name='Save practice result')
    save.click()
    retry = card.get_by_role('button', name='Retry saving this result')
    expect(retry).to_be_visible()
    retry.click()
    expect(card.get_by_role('button', name='Result saved')).to_be_disabled()
    expect(card.get_by_text('Saved to this lesson’s study evidence.')).to_be_visible()

    page.evaluate('location.hash = "#/german/u5/s-5-2/study"')
    shop = page.locator(f'#{SHOP["id"]}')
    shop.wait_for()
    audio = play(page, shop)
    result = choose(shop, SHOP)
    expect(result).to_contain_text('Audio played before this check.')
    shop.get_by_text('Show transcript', exact=True).click()
    expect(shop.locator('details [lang="de"]')).to_have_text(SHOP['transcript'])
    shop.get_by_text('Show transcript', exact=True).click()
    expect(shop.locator('details')).not_to_have_attribute('open', '')
    choose(shop, SHOP)
    expect(result).to_contain_text('Assisted practice after playback.')
    previous = audio.element_handle()
    page.evaluate('location.hash = "#/german/u5/s-5-3/study"')
    page.locator('article#s-5-3').wait_for()
    expect(page.locator(CARD)).to_have_count(0)
    assert previous.evaluate('audio => audio.paused && !audio.hasAttribute("src")')
    assert page.evaluate('window.__lhApi.calls.filter(call => call.method === "POST").map(call => call.path)') == [
        '/apps/learning-hub/api/courses/german/study/s-4-1/listening/DE-LISTEN-A1-PLAN/results',
    ] * 2
    assert not h.app_errors()


def test_extracted_pack_plays_all_levels_and_keeps_attempts_on_page(harness, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BUILDER.parent))
    spec = importlib.util.spec_from_file_location('build_german_listening_pack', BUILDER)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    zip_path = tmp_path / 'listening.zip'
    builder.build_zip(zip_path)
    before = zip_path.read_bytes()
    builder.build_zip(zip_path)
    assert zip_path.read_bytes() == before
    with ZipFile(zip_path) as archive:
        assert archive.testzip() is None
        archive.extractall(tmp_path / 'offline')

    h = harness(viewport=(320, 780), is_mobile=True, has_touch=True)
    page = h.page
    page.context.set_offline(True)
    page.goto((tmp_path / 'offline' / 'listening' / 'index.html').as_uri())
    expect(page.locator(CARD)).to_have_count(10)
    expect(page.get_by_role('navigation', name='Levels').get_by_role('link')).to_have_count(5)
    page.get_by_role('link', name='C1', exact=True).click()
    assert page.url.endswith('#C1')
    assert page.evaluate('document.documentElement.scrollWidth === document.documentElement.clientWidth')
    previous = None
    for row in CATALOG['studios']:
        card = page.locator(f'#{row["id"]}')
        current = play(page, card)
        if previous:
            assert previous.evaluate('audio => audio.paused')
        previous = current
    last = page.locator(f'#{CATALOG["studios"][-1]["id"]}')
    last.get_by_text('Show transcript', exact=True).click()
    result = choose(last, CATALOG['studios'][-1])
    expect(result).to_contain_text('Assisted practice after playback.')
    expect(page.get_by_role('button', name='Save practice result')).to_have_count(0)
    assert not h.non_file_requests()
    assert not h.app_errors()
