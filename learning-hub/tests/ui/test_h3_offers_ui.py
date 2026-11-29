"""R16 H3: tutor resource offers in the browser (Off / Ask / Auto).

Drives the REAL ui/app/views/tutor-offers.mjs in Chromium over file:// through a fake
tutor ctx that follows the R16 hook contract (settingsSlot, onReply, appendCard, session,
api). The settings route and createResource are fakes, so nothing leaves the page and no
resource is really made. ctx.onReply is driven directly, as tutor.mjs (H1) will drive it.
The fake createResource appends its card through ctx.appendCard and returns it, as H2's
does, so ``appends`` must equal the number of creates: the module itself never appends.
"""
import json
import pathlib

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]


def module_url(rel):
    return (LH / rel).resolve().as_uri()


OFFERS = module_url("ui/app/views/tutor-offers.mjs")
READER = module_url("ui/app/render-client.mjs")
LH_CSS = (LH / "ui" / "app" / "lh.css").resolve().as_uri()
SETTINGS = "/apps/learning-hub/api/tutor/settings"

BAYES = {"kind": "diagram", "topic": "Bayes' rule", "label": "Make a diagram of Bayes' rule?"}
CARDS = {"kind": "flashcards", "topic": "conditional probability", "label": "Make flashcards on conditional probability?"}
QUIZ = {"kind": "quiz", "topic": "Bayes' rule", "label": "Quiz me on Bayes' rule?"}
TEXT = "The posterior is the prior times the likelihood, divided by the evidence."

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>H3 offers</title>
<link rel="stylesheet" href="__LH_CSS__">
<style>body{margin:0;background:#888} .stage{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:20px;padding:20px;background:var(--lh-bg);min-height:100vh;box-sizing:border-box}
.pop{padding:14px;border:1px solid var(--lh-border);border-radius:var(--lh-r-md);background:var(--lh-card);box-shadow:var(--lh-shadow);align-self:start}
.pop h3{margin:0 0 10px;font:650 14px/1.4 var(--lh-sans);color:var(--lh-text)} .fake-card{padding:10px 14px;border:1px solid var(--lh-border);border-radius:12px;background:var(--lh-card);color:var(--lh-text);font:13px var(--lh-sans)}</style>
</head><body><div class="lh-app" id="app">
<div class="stage"><div class="lh-chat"><ol class="lh-log" id="log" style="height:auto"></ol>
<div class="lh-composer"><textarea id="box" aria-label="Message the tutor"></textarea><div id="composer-slot"></div></div></div>
<div class="pop" role="dialog" aria-label="Tutor settings"><h3>Tutor settings</h3><div id="settings"></div></div></div></div>
<script type="module">
import {mountOffers} from '__OFFERS__';
import {ensureStyles} from '__READER__';
const cfg = window.__h3 || {};
const app = document.getElementById('app');
app.dataset.theme = cfg.theme || 'light';
ensureStyles(app);
const log = document.getElementById('log');
const t = window.__t = {gets: [], posts: [], calls: [], cards: 0, settings: {offers: cfg.mode || 'ask', pack: 'ask', pack_on_idle: false, idle_minutes: 20},
  appends: 0, replies: [], fns: [], handle: null, n: 0};
const wait = ms => new Promise(r => setTimeout(r, ms));
const api = {
  async get(path) {
    t.gets.push(path);
    if (cfg.getMs) await wait(cfg.getMs);
    if (path !== '__SETTINGS__' || cfg.getFails) throw Object.assign(new Error('404'), {status: 404});
    return {...t.settings};
  },
  async post(path, body) {
    t.posts.push({path, body: JSON.parse(JSON.stringify(body))});
    if (cfg.postMs) await wait(cfg.postMs);
    if (path !== '__SETTINGS__' || cfg.postFails) throw Object.assign(new Error('500'), {status: 500});
    for (const k of Object.keys(body)) if (!(k in t.settings)) throw Object.assign(new Error('400'), {status: 400});
    Object.assign(t.settings, body);
    return {...t.settings};
  },
};
const state = {awaiting: false, sending: false, running: false, lock: null};
const listeners = new Set();
// tutor.mjs's ctx.session has no subscribe (H1): cfg.noSubscribe drives the module's polling path.
const session = {state: () => state, canSend: () => !state.awaiting, fill() {}, send() { return true; }, slot: 'learning-statistics-1'};
if (!cfg.noSubscribe) session.subscribe = fn => { listeners.add(fn); return () => listeners.delete(fn); };
t.busy = on => { state.awaiting = !!on; for (const fn of Array.from(listeners)) fn(state); };
async function createResource(ctx, kind, {topic, prompt}) {
  t.calls.push({kind, topic, prompt, course: ctx.courseId});
  await wait(cfg.createMs ?? 60);
  if (cfg.createFails) throw new Error('backend down');
  const card = document.createElement('div');
  card.className = 'fake-card';
  card.textContent = kind + ': ' + topic;
  ctx.appendCard(card);               // as H2 does: append, then return the same card
  t.cards += 1;
  return card;
}
function mount() {
  t.fns = [];
  const ctx = {root: app, win: window, api, courseId: 'statistics', sectionId: 's-2-1', sectionTitle: "Bayes' rule", session,
    composerSlot: document.getElementById('composer-slot'), headerSlot: null, settingsSlot: document.getElementById('settings'),
    appendCard(card) { t.appends += 1; const li = document.createElement('li'); li.className = 'h3-card'; li.append(card); log.append(li); },
    onReply(fn) { t.fns.push(fn); return () => { t.fns = t.fns.filter(f => f !== fn); }; }};
  const delayOptions = cfg.defaultAutoDelay ? {} : {autoDelayMs: cfg.autoDelayMs ?? 300};
  t.handle = mountOffers(ctx, {createResource, ...delayOptions});
}
function bubble(text) {
  const li = document.createElement('li');
  li.className = 'lh-msg tutor';
  li.id = 'r' + (t.n += 1);
  const who = document.createElement('span'); who.className = 'lh-who'; who.textContent = 'Tutor';
  const b = document.createElement('div'); b.className = 'lh-bubble lh-rich'; b.textContent = text;
  li.append(who, b);
  log.append(li);
  return li;
}
const fire = (r, el) => { for (const fn of t.fns.slice()) fn({text: r.text, render: {html: '', engine: 'markdown', offers: r.offers}, el}); };
t.reply = (text, offers) => { const r = {text, offers}; const el = bubble(text); r.el = el; t.replies.push(r); fire(r, el); return el.id; };
t.rerender = id => { const r = t.replies.find(x => x.el.id === id); fire(r, r.el); };
t.rebubble = id => { const el = document.getElementById(id); const b = document.createElement('span'); b.textContent = 'Re-rendered.'; el.replaceChildren(b); };
t.reopen = () => {
  t.handle.destroy();
  log.replaceChildren();
  mount();
  for (const r of t.replies) { r.el = bubble(r.text); fire(r, r.el); }
};
mount();
window.__lhReady = true;
</script></body></html>"""


@pytest.fixture
def page_file(tmp_path):
    html = (PAGE.replace("__LH_CSS__", LH_CSS).replace("__OFFERS__", OFFERS).replace("__READER__", READER)
            .replace("__SETTINGS__", SETTINGS))
    path = tmp_path / "h3-offers.html"
    path.write_text(html, encoding="utf-8")
    return path


@pytest.fixture
def open_page(harness, page_file):
    def go(config=None, scheme="light", *, clock=False):
        cfg = dict(config or {})
        cfg.setdefault("theme", scheme)
        h = harness(viewport=(1180, 760), color_scheme=scheme)
        if clock:
            h.page.clock.install(time="2026-10-02T10:00:00Z")
        h.page.add_init_script("window.__h3 = " + json.dumps(cfg) + ";")
        h.page.goto(page_file.as_uri(), timeout=20000)
        h.page.wait_for_function("window.__lhReady === true", timeout=15000)
        h.page.wait_for_function("window.__t.gets.length === 1")
        return h
    return go


def t(page, expr):
    return page.evaluate(f"() => window.__t.{expr}")


def live_reply(page, text, offers):
    page.evaluate("() => window.__t.busy(true)")
    page.evaluate("() => window.__t.busy(false)")
    return page.evaluate("([text, offers]) => window.__t.reply(text, offers)", [text, offers])


def chips(page):
    return page.locator(".lh-offer").all_inner_texts()


def clean(h):
    assert h.app_errors() == [], h.errors
    assert h.non_file_requests() == []
    page = h.page
    assert t(page, "appends") == t(page, "cards")                  # the module never appends a card itself
    assert page.locator("#settings textarea, #log textarea, [type=submit]").count() == 0
    assert page.evaluate("() => Array.from(document.querySelectorAll('#log button, #settings button'))"
                         ".every(b => b.getAttribute('type') === 'button')")


# ------------------------------------------------------------------ the setting

def test_the_setting_offers_off_ask_auto_with_one_line_each_and_saves_through_the_route(open_page):
    h = open_page()
    page = h.page
    box = page.locator("[data-lh-offers='settings']")
    box.wait_for()
    assert box.locator("legend").inner_text() == "Resource suggestions"
    for mode, label in (("off", "Off"), ("ask", "Ask"), ("auto", "Auto")):
        radio = page.get_by_role("radio", name=label, exact=True)
        assert radio.get_attribute("value") == mode
        help_id = radio.get_attribute("aria-describedby")
        assert page.locator(f"#{help_id}").inner_text().strip()
    assert page.get_by_role("radio", name="Ask", exact=True).is_checked()
    assert t(page, "gets") == [SETTINGS] and t(page, "posts") == []

    page.get_by_role("radio", name="Auto", exact=True).check()
    page.wait_for_function("document.querySelector('.lh-offer-status').textContent === 'Saved: Auto.'")
    assert t(page, "posts") == [{"path": SETTINGS, "body": {"offers": "auto"}}]
    assert t(page, "settings")["offers"] == "auto" and t(page, "settings")["pack"] == "ask"
    clean(h)


def test_a_saved_choice_is_read_and_a_failed_save_puts_the_last_saved_one_back(open_page):
    h = open_page({"mode": "off", "postFails": True})
    page = h.page
    page.wait_for_function("document.querySelector('input[value=off]').checked")
    page.get_by_role("radio", name="Auto", exact=True).click()   # the save fails, so the radio goes back
    page.wait_for_function("document.querySelector('.lh-offer-status').dataset.tone === 'warning'")
    assert page.locator("input[value=off]").is_checked()
    assert "could not be saved" in page.locator(".lh-offer-status").inner_text()
    assert t(page, "posts") == [{"path": SETTINGS, "body": {"offers": "auto"}}]


def test_an_unreadable_setting_falls_back_to_ask_and_says_so(open_page):
    h = open_page({"getFails": True})
    page = h.page
    page.wait_for_function("document.querySelector('.lh-offer-status').textContent.includes('could not be read')")
    assert page.locator("input[value=ask]").is_checked()
    live_reply(page, TEXT, [BAYES])
    page.locator(".lh-offer").wait_for()
    assert "Make a diagram of Bayes' rule?" in chips(page)[0]


# ------------------------------------------------------------------ Off

def test_off_shows_nothing_and_makes_nothing(open_page):
    h = open_page({"mode": "off"})
    page = h.page
    page.wait_for_function("document.querySelector('input[value=off]').checked")
    live_reply(page, TEXT, [BAYES, CARDS])
    page.wait_for_timeout(700)
    assert page.locator(".lh-offers, .lh-offer, .lh-offer-note").count() == 0
    assert t(page, "calls") == [] and t(page, "cards") == 0
    clean(h)


# ------------------------------------------------------------------ Ask

def test_ask_shows_a_chip_makes_nothing_before_the_click_and_exactly_one_after(open_page):
    h = open_page()
    page = h.page
    rid = live_reply(page, TEXT, [BAYES])
    chip = page.locator(f"#{rid} .lh-offer")
    chip.wait_for()
    assert "Make a diagram of Bayes' rule?" in chip.inner_text()
    group = page.locator(f"#{rid} .lh-offers")
    assert group.get_attribute("role") == "group" and group.get_attribute("aria-label") == "Tutor suggestions"
    page.wait_for_timeout(800)                                   # well past the Auto delay: still nothing
    assert t(page, "calls") == [] and t(page, "cards") == 0

    for _ in range(3):                                           # re-render and poll: one chip, no call
        page.evaluate("id => window.__t.rerender(id)", rid)
    assert page.locator(".lh-offer").count() == 1 and t(page, "calls") == []

    page.get_by_role("button", name="Make a diagram of Bayes' rule?", exact=True).click()
    page.wait_for_function("window.__t.cards === 1")
    [call] = t(page, "calls")
    assert call["kind"] == "diagram" and call["topic"] == "Bayes' rule" and call["course"] == "statistics"
    assert call["prompt"] is None              # R17 K5: the topic is the subject; an offer adds no learner focus
    page.locator(f"#{rid} .lh-offer-note[data-state=made]").wait_for()
    assert page.locator(".lh-offer").count() == 0

    page.evaluate("id => window.__t.rerender(id)", rid)
    page.evaluate("() => window.__t.reopen()")                   # history replay in a new mount
    page.wait_for_timeout(400)
    assert page.locator(".lh-offer, .lh-offer-note").count() == 0
    assert len(t(page, "calls")) == 1 and t(page, "cards") == 1
    clean(h)


def test_a_rerendered_reply_element_keeps_its_one_chip(open_page):
    h = open_page()
    page = h.page
    rid = live_reply(page, TEXT, [BAYES])
    page.locator(f"#{rid} .lh-offer").wait_for()
    page.evaluate("id => window.__t.rebubble(id)", rid)      # render.into() replaces the bubble's children
    page.wait_for_function("id => document.querySelectorAll(`#${id} .lh-offer`).length === 1", arg=rid)
    page.evaluate("id => window.__t.rerender(id)", rid)
    assert page.locator(".lh-offer").count() == 1 and t(page, "calls") == []
    page.get_by_role("button", name="Dismiss: Make a diagram of Bayes' rule?").click()
    page.evaluate("id => window.__t.rebubble(id)", rid)
    page.wait_for_timeout(200)
    assert page.locator(".lh-offers, .lh-offer").count() == 0  # a dismissed chip is not put back
    clean(h)


def test_a_double_click_still_makes_one(open_page):
    h = open_page({"createMs": 400})
    page = h.page
    live_reply(page, TEXT, [BAYES])
    button = page.get_by_role("button", name="Make a diagram of Bayes' rule?", exact=True)
    button.wait_for()
    page.evaluate("() => { const b = document.querySelector('.lh-offer-make'); b.click(); b.click(); }")
    page.wait_for_function("window.__t.cards === 1")
    page.wait_for_timeout(300)
    assert len(t(page, "calls")) == 1


def test_dismissals_are_remembered_per_reply_across_rerender_reopen_and_reload(open_page):
    h = open_page()
    page = h.page
    rid = live_reply(page, TEXT, [BAYES, CARDS])
    page.locator(f"#{rid} .lh-offer").nth(1).wait_for()
    page.get_by_role("button", name="Dismiss: Make a diagram of Bayes' rule?").click()
    assert page.locator(f"#{rid} .lh-offer").count() == 1
    focused = page.evaluate("() => document.activeElement.closest('.lh-offer')?.dataset.kind || document.activeElement.id")
    assert focused == "flashcards"
    page.evaluate("id => window.__t.rerender(id)", rid)
    assert chips(page) and len(chips(page)) == 1 and "flashcards" in chips(page)[0]

    page.evaluate("() => window.__t.reopen()")
    page.wait_for_function("document.querySelectorAll('.lh-offer').length === 1")
    assert "flashcards" in chips(page)[0]

    other = page.evaluate("([t, o]) => window.__t.reply(t, o)", ["A different reply about the same rule.", [BAYES]])
    page.locator(f"#{other} .lh-offer").wait_for()             # dismissed for THAT reply only

    page.get_by_role("button", name="Dismiss: Make flashcards on conditional probability?").click()
    page.reload()
    page.wait_for_function("window.__lhReady === true")
    page.evaluate("([t, o]) => window.__t.reply(t, o)", [TEXT, [BAYES, CARDS]])
    page.wait_for_timeout(300)
    assert page.locator(".lh-offer").count() == 0              # both remembered in local storage
    assert t(page, "calls") == []


# ------------------------------------------------------------------ Auto

def test_auto_makes_each_offer_once_after_a_visible_note_that_can_be_cancelled(open_page):
    auto_delay_ms, create_ms = 5000, 60
    half_delay_ms = auto_delay_ms // 2
    h = open_page({"mode": "auto", "defaultAutoDelay": True, "createMs": create_ms}, clock=True)
    page = h.page
    page.wait_for_function("document.querySelector('input[value=auto]').checked")
    page.clock.pause_at("2026-10-02T11:00:00Z")
    rid = live_reply(page, TEXT, [BAYES, CARDS])
    notes = page.locator(f"#{rid} .lh-offer-note[data-state=auto]")
    notes.nth(1).wait_for()
    assert "A diagram of Bayes' rule will be made in a few seconds." in notes.nth(0).inner_text()
    assert notes.nth(0).get_attribute("role") == "status"
    page.clock.run_for(half_delay_ms)
    page.evaluate("id => { window.__t.rerender(id); window.__t.rerender(id); }", rid)   # a poll mid-countdown
    assert page.locator(".lh-offer-note[data-state=auto]").count() == 2

    page.get_by_role("button", name="Cancel: Flashcards on conditional probability").click()
    cancelled = page.locator(f"#{rid} .lh-offer[data-kind=flashcards]")
    cancelled.wait_for()                                        # back to a chip the learner can still use
    assert page.evaluate("() => document.activeElement.closest('.lh-offer')?.dataset.kind") == "flashcards"

    page.clock.run_for(auto_delay_ms - half_delay_ms - 1)
    assert t(page, "calls") == []
    page.clock.run_for(1)
    assert [c["kind"] for c in t(page, "calls")] == ["diagram"]
    page.clock.run_for(create_ms)
    assert t(page, "cards") == 1
    page.locator(f"#{rid} .lh-offer-note[data-state=made]").wait_for()

    page.evaluate("id => window.__t.rerender(id)", rid)
    page.evaluate("() => window.__t.reopen()")
    page.clock.run_for(auto_delay_ms)
    assert [c["kind"] for c in t(page, "calls")] == ["diagram"]  # never twice, not even after a reopen

    page.get_by_role("button", name="Make flashcards on conditional probability?", exact=True).click()
    page.clock.run_for(create_ms)
    assert t(page, "cards") == 2
    assert [c["kind"] for c in t(page, "calls")] == ["diagram", "flashcards"]
    clean(h)


def test_auto_never_makes_a_reply_from_history_or_one_already_shown(open_page):
    h = open_page({"mode": "auto", "autoDelayMs": 200})
    page = h.page
    page.wait_for_function("document.querySelector('input[value=auto]').checked")
    rid = page.evaluate("([t, o]) => window.__t.reply(t, o)", [TEXT, [BAYES]])   # no busy turn: a replay
    page.locator(f"#{rid} .lh-offer").wait_for()
    page.wait_for_timeout(600)
    assert t(page, "calls") == []

    h2 = open_page({"mode": "ask", "autoDelayMs": 200})
    p2 = h2.page
    rid2 = live_reply(p2, TEXT, [QUIZ])
    p2.locator(f"#{rid2} .lh-offer").wait_for()
    p2.get_by_role("radio", name="Auto", exact=True).check()     # switching later never makes old replies
    p2.wait_for_function("document.querySelector('.lh-offer-status').textContent === 'Saved: Auto.'")
    p2.wait_for_timeout(600)
    assert t(p2, "calls") == [] and p2.locator(f"#{rid2} .lh-offer").count() == 1


def test_auto_works_without_a_session_subscribe_by_polling_the_state(open_page):
    h = open_page({"mode": "auto", "autoDelayMs": 200, "noSubscribe": True})
    page = h.page
    page.wait_for_function("document.querySelector('input[value=auto]').checked")
    page.evaluate("() => window.__t.busy(true)")
    page.wait_for_timeout(900)                                   # a real turn takes seconds; the poll is 400 ms
    page.evaluate("() => window.__t.busy(false)")
    page.evaluate("([t, o]) => window.__t.reply(t, o)", [TEXT, [BAYES]])
    page.wait_for_function("window.__t.cards === 1")
    rid2 = page.evaluate("([t, o]) => window.__t.reply(t, o)", ["A second reply with no turn before it.", [QUIZ]])
    page.locator(f"#{rid2} .lh-offer").wait_for()                # no new turn: a chip, not a make
    page.wait_for_timeout(500)
    assert [c["kind"] for c in t(page, "calls")] == ["diagram"]
    clean(h)


def test_switching_away_from_auto_cancels_a_countdown(open_page):
    h = open_page({"mode": "auto", "autoDelayMs": 1500})
    page = h.page
    page.wait_for_function("document.querySelector('input[value=auto]').checked")
    rid = live_reply(page, TEXT, [BAYES])
    page.locator(f"#{rid} .lh-offer-note[data-state=auto]").wait_for()
    page.get_by_role("radio", name="Off", exact=True).check()
    page.wait_for_function("document.querySelectorAll('.lh-offer-note, .lh-offer').length === 0")
    page.wait_for_timeout(1800)
    assert t(page, "calls") == []


def test_a_failed_make_offers_try_again(open_page):
    h = open_page({"createFails": True})
    page = h.page
    rid = live_reply(page, TEXT, [BAYES])
    page.get_by_role("button", name="Make a diagram of Bayes' rule?", exact=True).click()
    page.locator(f"#{rid} .lh-offer[data-state=failed]").wait_for()
    assert page.locator(f"#{rid} .lh-offer .eyebrow").text_content() == "Try again" and t(page, "cards") == 0
    page.get_by_role("button", name="Try again Make a diagram of Bayes' rule?", exact=True).wait_for()


# ------------------------------------------------------------------ input the page must not trust

def test_invalid_offers_are_ignored_and_at_most_three_are_shown(open_page):
    h = open_page()
    page = h.page
    junk = [{"kind": "essay", "topic": "x"}, {"kind": "quiz"}, {"kind": "quiz", "topic": "   "}, None, "diagram",
            {"kind": "quiz", "topic": "t" * 161}]
    valid = [{"kind": k, "topic": f"topic {k}"} for k in ("image", "diagram", "narration", "podcast", "video")]
    rid = live_reply(page, TEXT, junk + valid + [{"kind": "image", "topic": "TOPIC  image"}])
    page.locator(f"#{rid} .lh-offer").nth(2).wait_for()
    page.wait_for_timeout(200)
    assert page.locator(".lh-offer").count() == 3
    assert [x.get_attribute("data-kind") for x in page.locator(".lh-offer").all()] == ["image", "diagram", "narration"]
    assert "Make an image of topic image?" in chips(page)[0]  # a missing label gets the default question


def test_hostile_labels_and_topics_are_shown_as_text(open_page):
    h = open_page()
    page = h.page
    evil = {"kind": "quiz", "topic": "<script>window.__pwned=1</script>",
            "label": "<img src=x onerror=\"window.__pwned=1\"> Quiz me?\u202e"}
    rid = live_reply(page, TEXT, [evil])
    page.locator(f"#{rid} .lh-offer").wait_for()
    text = page.locator(f"#{rid} .lh-offer .text").inner_text()
    assert text == "<img src=x onerror=\"window.__pwned=1\"> Quiz me?"
    assert page.locator("#log img, #log script").count() == 0
    page.get_by_role("button", name="Dismiss: <img src=x onerror=\"window.__pwned=1\"> Quiz me?").wait_for()
    assert page.evaluate("() => window.__pwned") is None
    clean(h)


# ------------------------------------------------------------------ keyboard

def test_the_chip_works_from_the_keyboard(open_page):
    h = open_page()
    page = h.page
    rid = live_reply(page, TEXT, [BAYES, CARDS])
    page.locator(f"#{rid} .lh-offer").nth(1).wait_for()
    page.locator("#box").focus()
    page.keyboard.press("Shift+Tab")
    # Back from the message box: the last chip's Dismiss, then its make button.
    assert page.evaluate("() => document.activeElement.dataset.action") == "dismiss"
    page.keyboard.press("Shift+Tab")
    assert page.evaluate("() => document.activeElement.dataset.action") == "make"
    page.keyboard.press("Enter")
    page.wait_for_function("window.__t.cards === 1")
    assert [c["kind"] for c in t(page, "calls")] == ["flashcards"]
    page.locator(f"#{rid} .lh-offer [data-action=dismiss]").focus()
    page.keyboard.press("Space")
    page.wait_for_function("document.querySelectorAll('.lh-offer').length === 0")
    assert len(t(page, "calls")) == 1
    page.locator("input[value=auto]").focus()
    page.keyboard.press("ArrowRight")                           # radios: arrows move and save
    page.wait_for_function("window.__t.posts.length === 1")
    assert page.evaluate("() => document.activeElement.value") in ("off", "ask")


# ------------------------------------------------------------------ screenshots

@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_h3_offer_screenshots(open_page, shots_dir, scheme):
    h = open_page({"mode": "ask", "autoDelayMs": 60000}, scheme=scheme)
    page = h.page
    r1 = live_reply(page, "Bayes' rule turns P(E|H) into P(H|E): multiply the prior by the likelihood, then divide by "
                          "the evidence. With a 1% base rate and a 90% accurate test, a positive result still means "
                          "only about 8% chance of the condition.", [BAYES, CARDS])
    page.locator(f"#{r1} .lh-offer").nth(1).wait_for()
    page.get_by_role("radio", name="Auto", exact=True).check()
    page.wait_for_function("document.querySelector('.lh-offer-status').textContent === 'Saved: Auto.'")
    r2 = live_reply(page, "Try it yourself: 2% base rate, 95% sensitivity, 10% false positives.", [QUIZ])
    page.locator(f"#{r2} .lh-offer-note[data-state=auto]").wait_for()
    bg = page.evaluate("() => getComputedStyle(document.querySelector('.lh-offer')).backgroundColor")
    text = page.evaluate("() => getComputedStyle(document.querySelector('.lh-offer .text')).color")
    assert bg != text
    page.screenshot(path=str(shots_dir / f"h3-offers-{scheme}.png"), full_page=False)
    clean(h)
