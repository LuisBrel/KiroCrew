"""The voice-settings popup, in Chromium over file:// (no network).

The page is tests/ui/harness/voice-dialog.html: a stand-in studio page, the hook ctx
content-studio.mjs builds (createApi, createDialogs, createToaster) and an in-page answer
for the settings + preview routes (voice-dialog-api.mjs). The module under test is the
real ui/app/voice-dialog.mjs (openVoiceSettings). LH_UI_SHOTS keeps screenshots.
"""
import json
import pathlib

import pytest

VD = pathlib.Path(__file__).resolve().parent / 'harness' / 'voice-dialog.html'
STATUS = '.lh-voice-dialog [role="status"]'
PLAYER = '.lh-voice-dialog audio[data-part="voice-preview"]'
NOTICE = "document.querySelector('.lh-voice-dialog [role=status]').textContent"


def open_voice(harness, config=None, color_scheme='light', viewport=(1100, 1000)):
    h = harness(viewport=viewport, color_scheme=color_scheme)
    h.page.add_init_script('window.__lhHarness = ' + json.dumps(config or {}) + ';')
    h.page.goto(VD.as_uri(), timeout=20000)
    h.page.wait_for_function('window.__lhReady === true', timeout=15000)
    h.page.wait_for_selector('.lh-voice-dialog .lh-voice-engine', timeout=10000)
    return h, h.page


def clean(h):
    errors = [e for e in h.app_errors() if 'favicon' not in e.get('url', '')]
    assert errors == [], errors
    assert [u for u in h.non_file_requests() if not u.startswith('data:')] == []


def engine_radio(page, engine):
    return page.locator(f'.lh-voice-engine input[type=radio][value="{engine}"]')


def preview(page, code):
    return page.locator('.lh-voice-dialog button', has_text=f'Preview {code}')


# ------------------------------------------------------- the engines and their readiness

def test_the_engines_are_listed_and_a_preview_is_only_offered_when_a_voice_exists(harness, shots_dir):
    h, page = open_voice(harness)
    assert page.locator('.lh-voice-dialog').is_visible()
    rows = page.eval_on_selector_all('.lh-voice-engine', """els => els.map(e => [
      e.querySelector('input').value, e.querySelector('span').textContent, e.querySelectorAll('span')[1].textContent])""")
    # Each engine with the languages it can narrate (its readiness), in GUI order.
    assert rows == [['qwen3-tts-local', 'Qwen3-TTS', 'en / de'],
                    ['kokoro-mlx-local', 'Kokoro-82M', 'en'],
                    ['dia-mlx-local', 'Dia (two hosts)', 'en']], rows
    page.screenshot(path=str(shots_dir / 'voice-dialog-engines.png'))

    # The default engine (Qwen3-TTS) can audition English, so its Preview EN is enabled.
    assert engine_radio(page, 'qwen3-tts-local').is_checked()
    assert preview(page, 'EN').is_enabled()
    assert preview(page, 'EN').get_attribute('title') is None

    # Dia advertises English but carries no single voice at all: a Preview could only ever
    # fail, so it is disabled and its title says why.
    engine_radio(page, 'dia-mlx-local').click()
    page.wait_for_function("document.querySelector('.lh-voice-engine input[value=\"dia-mlx-local\"]').checked")
    dia = preview(page, 'EN')
    assert dia.is_disabled()
    title = dia.get_attribute('title')
    assert title and 'no en voice' in title.lower(), title

    # Kokoro cannot narrate German, so its Preview DE is disabled and says so.
    engine_radio(page, 'kokoro-mlx-local').click()
    page.wait_for_function("document.querySelector('.lh-voice-engine input[value=\"kokoro-mlx-local\"]').checked")
    de = preview(page, 'DE')
    assert de.is_disabled()
    de_title = de.get_attribute('title')
    assert de_title and 'cannot narrate de' in de_title.lower(), de_title
    clean(h)


# ------------------------------------------------------- an audition: running -> ready

def test_pressing_preview_disables_it_then_shows_the_player_when_the_record_is_ready(harness, shots_dir):
    h, page = open_voice(harness, {'preview': {'state': 'ready'}})
    en = preview(page, 'EN')
    assert en.is_enabled()
    en.click()
    # Disabled while the audition runs.
    page.wait_for_function(f"{NOTICE}.includes('Rendering')")
    assert preview(page, 'EN').is_disabled()
    # The record turns ready: the player is shown, aimed at the audio URL, and the notice says so.
    page.wait_for_function(f"() => {{ const a = document.querySelector('{PLAYER}'); return a && !a.hidden; }}", timeout=8000)
    page.wait_for_function(f"{NOTICE} === 'Preview ready.'")
    assert preview(page, 'EN').is_enabled()
    page.screenshot(path=str(shots_dir / 'voice-dialog-preview-ready.png'))
    media = page.evaluate('window.__vd.media')
    assert media == ['/apps/learning-hub/api/content/previews/pv-1a2b3c4d/audio'], media
    clean(h)


# ------------------------------------------------------- an audition: running -> failed

def test_a_failed_preview_shows_the_sentence_the_record_carries(harness):
    sentence = 'The narration engine did not return any audio for this line.'
    h, page = open_voice(harness, {'preview': {'state': 'failed', 'error': sentence}})
    preview(page, 'EN').click()
    # The popup shows the record's own sentence (no wrapping, no raw server text of its own).
    page.wait_for_function(f'{NOTICE} === {json.dumps(sentence)}', timeout=8000)
    assert preview(page, 'EN').is_enabled()
    assert page.locator(PLAYER).evaluate('a => a.hidden') is True
    clean(h)


def test_the_dialog_says_what_the_chosen_engines_delivery_actually_does(harness):
    """Measured, not advertised (docs/MEDIA_WRITING_RULES.md): the popup says what each engine's
    delivery actually does, because a preset that promises a pace the engine cannot give is a promise
    the learner would only discover in the audio."""
    h, page = open_voice(harness)
    note = page.locator('[data-part="engine-note"]')
    assert note.count() == 1
    assert 'not a pace request' in note.text_content()
    page.locator('.lh-voice-engines label', has_text='Kokoro').click()
    page.wait_for_function("document.querySelector('[data-part=engine-note]').textContent.includes('speed multiplier')")
