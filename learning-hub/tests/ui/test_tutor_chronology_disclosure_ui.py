"""Exercise-first staging keeps the real original spoiler available on request."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from playwright.sync_api import expect
import pytest

from backend.tutor_chronology import select
from test_chat_tutor import assert_clean, boot, calls


HISTORY = ('I am learning how historians use sources. A town diary dated 1848 says the old bridge closed; '
           'a 1905 memoir says it stayed open. Let me sort two evidence cards by when they were written, '
           'then decide what else to check. Keep the final judgment open.')
RECORDED = Path(__file__).parent / 'harness/fixtures/chronology-occamy-12fb.txt'
SHA = '873caa40d8b6c16e67cee71694eb1c1260a2fab73ee9370cfdadb9deeace2942'
COURSE = 'interdisciplinary-knowledge'


def fixture(question=HISTORY, assistant=None, role='assistant'):
    notes = RECORDED.read_text() if assistant is None else assistant
    return [
        {'role': 'user', 'seq': 1, 'content': question, 'meta': {'learningHubChronology': select(COURSE, question)}},
        {'role': role, 'seq': 2, 'content': notes, 'meta': {'stop_reason': 'stop'}},
    ]


def test_recorded_spoiler_is_hidden_but_notes_copy_exact_original(harness, tmp_path):
    assert sha256(RECORDED.read_bytes()).hexdigest() == SHA
    ctx, page = boot(harness, tmp_path, {'initialRows': fixture()}, init="""
        Object.defineProperty(navigator, 'clipboard', {value: {writeText: async text => {window.__copiedNotes = text;}}});
    """)
    reply = page.locator('.lh-log li[data-role="assistant"] .lh-chat-message-content')
    expect(reply.locator(':scope > :first-child')).to_have_attribute('data-part', 'chronology')
    notes = reply.locator('details.lh-chronology-notes')
    expect(notes.locator('summary')).to_have_text('Tutor notes')
    expect(notes.locator('pre')).to_be_hidden()
    page.get_by_role('button', name='Find in conversation').click()
    search = page.get_by_role('searchbox', name='Find in conversation')
    search.fill('expected_order')
    expect(page.locator('.lh-lesson-find-status')).to_have_text('No matches')
    page.get_by_role('button', name='Close conversation find').click()

    exercise = reply.locator('[data-part="chronology"]')
    check = exercise.get_by_role('button', name='Check order')
    check.press('Enter')
    expect(exercise.get_by_role('status')).to_contain_text('another try')
    exercise.get_by_role('button', name='Move 1848 up').press('Enter')
    check.press('Enter')
    expect(exercise.get_by_role('status')).to_have_text('Correct chronological order.')
    expect(notes.locator('pre')).to_be_hidden()
    notes.locator('summary').press('Enter')
    expect(notes.locator('pre')).to_be_visible()
    assert notes.locator('code').text_content() == RECORDED.read_text()
    assert notes.locator('lh-sim, script, .lh-sim-host').count() == 0
    notes.get_by_role('button', name='Copy tutor notes').click()
    assert sha256(page.evaluate('window.__copiedNotes').encode()).hexdigest() == SHA
    page.get_by_role('button', name='Find in conversation').click()
    search.fill('expected_order')
    expect(page.locator('.lh-lesson-find-status')).to_have_text('1 of 2')
    assert not [item for item in calls(page, 'POST') if not item['path'].endswith(('/render', '/resume'))]
    assert_clean(ctx)


def test_print_includes_notes_only_after_learner_opens_them(harness, tmp_path):
    reader = pytest.importorskip('pypdf').PdfReader

    def hosted(**options):
        file = tmp_path / 'chat.html'
        file.write_text(file.read_text().replace('api: transport, host: false', 'api: transport, host: true'))
        return harness(**options)

    ctx, page = boot(hosted, tmp_path, {'initialRows': fixture()})
    notes = page.locator('details.lh-chronology-notes')
    expect(notes.locator('pre')).to_be_hidden()

    def pdf_text():
        page.emulate_media(media='print')
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        expect(page.locator('[data-lh-print-active] [data-part="chronology"]')).to_be_visible()
        try:
            return ' '.join(sheet.extract_text() for sheet in reader(BytesIO(page.pdf())).pages)
        finally:
            page.evaluate("window.dispatchEvent(new Event('afterprint'))")
            page.emulate_media(media='screen')

    first = pdf_text()
    assert 'Course tutor' in first and 'expected_order' not in first
    notes.locator('summary').click()
    expect(notes.locator('pre')).to_be_visible()
    assert 'expected_order' in pdf_text()
    assert_clean(ctx)


def test_separate_heldout_streaming_and_requested_solution_keep_distinct_visibility(harness, tmp_path):
    practice = ('Can I sort these workshop entries by date and check my ordering?\n'
                '2016-09-19: The supervisor reported the workbench had been moved.\n'
                '2016-09-04: A mechanic noticed a missing spring.\n'
                'Put earliest first. Keep the cause open.')
    spoiler = '  Earliest is SEPTEMBER SPOILER.\n\n\n<script id="chrono-spoiler">alert(1)</script>\n'
    recording = fixture(practice, spoiler, role='streaming')
    ctx, page = boot(harness, tmp_path, {'initialRows': recording})
    expect(page.get_by_text('Preparing the chronology exercise.')).to_be_visible()
    expect(page.get_by_text('SEPTEMBER SPOILER', exact=False)).to_have_count(0)
    assert_clean(ctx)

    stopped, stopped_page = boot(harness, tmp_path, {'initialRows': [*recording,
        {'role': 'system', 'seq': 3, 'content': 'Stopped', 'meta': {'kind': 'stop_event'}}]})
    partial = stopped_page.locator('.lh-chronology-notes')
    expect(partial.locator('code')).to_be_hidden()
    expect(stopped_page.locator('[data-part="chronology"]')).to_have_count(0)
    partial.locator('summary').press('Enter')
    expect(partial.locator('code')).to_be_visible()
    assert partial.locator('code').text_content() == spoiler
    assert_clean(stopped)

    def touch(**options):
        return harness(has_touch=True, **options)

    replay, final = boot(touch, tmp_path, {'initialRows': fixture(practice, spoiler)}, viewport=(390, 844))
    activity = final.locator('[data-part="chronology"]')
    notes = final.locator('.lh-chronology-notes')
    expect(notes.locator('code')).to_be_hidden()
    check = activity.get_by_role('button', name='Check order')
    check.tap()
    expect(activity.get_by_role('status')).to_contain_text('another try')
    activity.get_by_role('button', name='Move 2016-09-04 up').tap()
    check.tap()
    expect(activity.get_by_role('status')).to_have_text('Correct chronological order.')
    notes.locator('summary').tap()
    expect(notes.locator('code')).to_be_visible()
    assert notes.locator('code').text_content() == spoiler
    assert final.locator('#chrono-spoiler').count() == 0
    assert not [item for item in calls(final, 'POST') if not item['path'].endswith(('/render', '/resume'))]
    assert_clean(replay)

    ordinary = practice + ' Show the order immediately.'
    context, other = boot(harness, tmp_path, {'initialRows': fixture(ordinary, 'The requested solution is visible here.')})
    expect(other.get_by_text('The requested solution is visible here.')).to_be_visible()
    expect(other.locator('.lh-chronology-notes, [data-part="chronology"]')).to_have_count(0)
    assert_clean(context)
