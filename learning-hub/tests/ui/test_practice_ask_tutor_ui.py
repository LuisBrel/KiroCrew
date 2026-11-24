"""Acceptance: a Study practice question can ask the course tutor about itself.

The card is the guide's own ``section.practice .qa`` (question, Type chip, Answer fold)
as the reader shows it. Every such card gets one secondary "Ask the tutor" button that
puts a hint-first request about that exact card in the tutor draft; nothing is sent on
render, and worked examples get no button.

Node runs the message builder (item id, Type tag, bounded quote, no-answer line);
Chromium (Python Playwright, file://, no network) drives the real Study view against
tests/ui/harness with the shell + reader fixtures.
"""
import json
import pathlib
import subprocess

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
APP = LH / 'ui' / 'app'
STUDY = APP / 'views' / 'study.mjs'
FIXTURES = ['shell', 'reader']
BOOT = '#/math-analysis/unit-1/sec-1-2/study'
DRAFT_KEY = 'learning-hub:tutor-draft:v1:math-analysis'
ASK = ('Please give me a hint or the first step, and check my thinking after '
       '— do not give me the answer yet.')

# Pure modules import dom.mjs, which touches `document` only when called; give node a tiny one.
DOM_SHIM = "globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};\n"


def url(rel):
    return (LH / rel).resolve().as_uri()


def imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps(url(rel))};" for name, rel in pairs)


def test_study_view_is_valid_es_module(node_bin):
    r = subprocess.run([node_bin, '--check', str(STUDY)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr


def test_the_message_names_the_item_quotes_the_question_and_asks_for_a_hint(run_node):
    out = run_node(DOM_SHIM + imports(('s', 'ui/app/views/study.mjs')) + r"""
const tag = {querySelector: sel => (sel === '.k' ? {textContent: 'Type'} : sel === '.v' ? {textContent: 'explain'} : null)};
const card = (extra = {}) => ({
  querySelector: sel => ({
    '.qid': extra.qid ? {textContent: extra.qid} : null,
    '.q': {textContent: extra.q ?? '  What are the\n main stages of visual perception? '},
  }[sel] || null),
  querySelectorAll: () => (extra.type ? [tag] : []),
  getAttribute: () => extra.atom || null,
});
const full = s.practiceAskText(card({qid: 'CV-CLEAR-PERCEPTION', type: 'explain'}), '1.1 Visual perception');
const plain = s.practiceAskText(card({q: 'Why?'}), '');
const long = s.practiceAskText(card({q: 'x'.repeat(400)}), 'T');
console.log(JSON.stringify({
  label: s.practiceAskLabel(card({qid: 'CV-CLEAR-PERCEPTION'})),
  fallback: s.practiceAskLabel(card({})),
  atom: s.practiceAskLabel({querySelector: () => null, getAttribute: () => 'recall_questions/0'}),
  full, plain,
  bounded: long.split('\n')[0].includes('"' + 'x'.repeat(299) + '…"'),
}));
""")
    assert out['label'] == 'Ask the tutor about CV-CLEAR-PERCEPTION'
    assert out['fallback'] == 'Ask the tutor about this question'
    assert out['atom'] == 'Ask the tutor about recall_questions/0'
    assert out['full'] == ('Practice item "CV-CLEAR-PERCEPTION" in "1.1 Visual perception": '
                           '"What are the main stages of visual perception?"\n'
                           "This is an 'explain' question. " + ASK)
    assert out['plain'] == f'Practice item in "this section": "Why?"\n{ASK}'
    assert out['bounded'] is True  # 300 characters including the ellipsis


# ---------- Chromium over file:// ----------

def boot(harness):
    h = harness()
    page = h.open({'fixtures': FIXTURES}, BOOT)
    page.wait_for_selector('#lh-panel-study .lh-reader section.practice .qa [data-part="practice-ask"]', state='attached')
    if not page.locator('#lh-panel-study .lh-reader section.practice .qa [data-part="practice-ask"]').first.is_visible():
        page.locator('#lh-panel-study [role="tab"]', has_text='Exercises & Recall').click()
    page.wait_for_selector('#lh-panel-study .lh-reader section.practice .qa [data-part="practice-ask"]')
    return h, page


def draft_of(page):
    return page.evaluate("""prefix => {
      const exact = localStorage.getItem(prefix);
      if (exact !== null) return exact;
      const scoped = Object.keys(localStorage).find(k => k.startsWith(prefix + ':'));
      return scoped ? localStorage.getItem(scoped) : null;
    }""", DRAFT_KEY)


def assert_clean(h):
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_every_practice_card_gets_one_ask_button_and_render_sends_nothing(harness):
    h, page = boot(harness)
    reader = page.locator('#lh-panel-study .lh-reader')
    cards = reader.locator('section.practice .qa')
    asks = reader.locator('section.practice [data-part="practice-ask"]')
    assert cards.count() >= 2
    assert asks.count() == cards.count()
    for i in range(cards.count()):
        card = cards.nth(i)
        assert card.locator('[data-part="practice-ask"]').count() == 1
        ask = card.locator('[data-part="practice-ask"]')
        cls = ask.get_attribute('class') or ''
        assert ask.get_attribute('type') == 'button'
        assert 'lh-btn' in cls and 'primary' not in cls
        assert ask.evaluate('el => el.tabIndex') == 0
        assert (ask.get_attribute('aria-label') or '').startswith('Ask the tutor about')
        assert ask.inner_text().strip() == 'Ask the tutor'
        # after the Answer fold, never inside it
        assert card.evaluate("""el => {
          const b = el.querySelector('[data-part="practice-ask"]');
          const fold = el.querySelector('details.answer');
          return !!fold && !fold.contains(b) && !!(fold.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
        }""")
    # the Type chip is the guide's own and stays, one per card
    assert reader.locator('section.practice .qa .tags .tag .k', has_text='Type').count() == cards.count()
    # only practice cards get the action
    assert reader.locator('section.grp.role-worked [data-part="practice-ask"]').count() == 0
    # nothing was sent or drafted by rendering, and the tutor was not opened
    assert draft_of(page) is None
    assert page.evaluate('location.hash').endswith('/study')
    assert page.locator('#lh-panel-tutor').count() == 0
    # a re-render keeps one button per card (never a second one)
    page.evaluate("location.hash = '#/math-analysis/unit-1/sec-1-1/study'")
    page.wait_for_timeout(400)
    page.evaluate(f"location.hash = '{BOOT}'")
    page.wait_for_timeout(600)
    cards, asks = reader.locator('section.practice .qa'), reader.locator('section.practice [data-part="practice-ask"]')
    assert cards.count() >= 2 and asks.count() == cards.count()
    assert draft_of(page) is None
    assert_clean(h)


@pytest.mark.parametrize('index', [0, 1])
def test_clicking_ask_drafts_the_hint_request_for_that_card(harness, index):
    h, page = boot(harness)
    reader = page.locator('#lh-panel-study .lh-reader')
    cards = reader.locator('section.practice .qa')
    card = cards.nth(index)
    question = card.locator('.q').inner_text().strip()
    type_word = card.locator('.tags .tag .v').first.inner_text().strip()
    title = reader.locator('h3 .ttl').first.inner_text().strip()
    others = [cards.nth(i).locator('.q').inner_text().strip() for i in range(cards.count()) if i != index]

    card.locator('[data-part="practice-ask"]').click()
    page.wait_for_function("location.hash.endsWith('/tutor')")

    draft = draft_of(page)
    article = 'an' if type_word[:1].lower() in 'aeiou' else 'a'
    expected = (f'Practice item in "{title}": "{question}"\n'
                f"This is {article} '{type_word}' question. {ASK}")
    assert draft == expected
    assert f'"{question}"' in draft                      # this card's question, quoted
    assert 'do not give me the answer yet' in draft
    assert all(q not in draft for q in others)           # never a neighbouring card
    # the tutor's own box already holds it, so pressing Send is the only step left
    assert page.locator('#lh-panel-tutor textarea').input_value() == draft
    assert_clean(h)
