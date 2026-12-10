"""Playwright end-to-end tests for:
1) Zero scroll jump & zero focus loss on Reveal Answer / Open-Ended rubric / Search.
2) Bidirectional Lesson concept highlight <-> Syntea MCQ + Open-Ended Card Deck.
3) Pop-up 4-zone Card Deck ergonomics on Desktop (1440x900) and iPhone 17e (390x844).
"""
import os
import tempfile
from pathlib import Path

# Optional screenshot folder: set LH_UI_SCRATCH to an existing directory to keep the verification shots.
SCRATCH = Path(os.environ.get("LH_UI_SCRATCH") or Path(tempfile.gettempdir()) / "lh-ui-scratch-unset")


def test_reveal_answer_zero_scroll_jump_and_search_focus(harness):
    h = harness(viewport=(1440, 900))
    page = h.open({"fixtures": ["shell", "reader", "syntea-fixes"]}, "#/math-analysis/unit-1/sec-1-3/study")
    page.wait_for_selector("#lh-panel-study[data-state='ready']", timeout=10000)
    page.wait_for_function(
        "() => document.querySelector('#lh-panel-study .lh-study-pane[data-pane=\"syntea\"]')?.dataset?.state === 'ready'",
        timeout=10000,
    )

    page.locator('#lh-panel-study [role="tab"]', has_text="Syntea & Exam Qs").click()
    syntea_pane = page.locator('#lh-panel-study .lh-study-pane[data-pane="syntea"]')
    # Pagination shows 20 initially + Show more button
    assert syntea_pane.locator("article.lh-syntea-card").count() == 20
    assert syntea_pane.get_by_role("button", name="Show 4 more").is_visible()

    # Scroll down to card #6 and click Reveal Correct Answer
    sixth_card = syntea_pane.locator("article.lh-syntea-card").nth(5)
    sixth_card.scroll_into_view_if_needed()
    y_before = page.evaluate("Math.round(window.scrollY)")
    assert y_before > 150

    sixth_card.get_by_role("button", name="Reveal Correct Answer").click()
    fb = sixth_card.locator(".lh-syntea-feedback")
    fb.wait_for(state="visible")
    # 3-state semantics: neutral info accent when revealed without picking (NOT error danger)
    assert fb.get_attribute("data-tone") == "info"
    # No trailing double periods ("..")
    assert ".." not in fb.inner_text()
    y_after = page.evaluate("Math.round(window.scrollY)")
    assert abs(y_after - y_before) < 40, f"Scroll jumped from {y_before} to {y_after}"

    # Open-Ended textarea keeps typed text and Reveal Blueprint does not jump scroll
    oe_card = syntea_pane.locator("article.lh-syntea-card[data-qid='syn-q2']")
    oe_card.scroll_into_view_if_needed()
    y_oe_before = page.evaluate("Math.round(window.scrollY)")
    ta = oe_card.locator("textarea.lh-exam-attempt")
    ta.fill("My ratio test step 1")
    oe_card.get_by_role("button", name="Show Answer Blueprint & Rubric").click()
    assert oe_card.locator(".lh-syntea-rubric").is_visible()
    assert ta.input_value() == "My ratio test step 1"
    y_oe_after = page.evaluate("Math.round(window.scrollY)")
    assert abs(y_oe_after - y_oe_before) < 40

    # Typing in Search keeps input focused across filter updates
    search_in = syntea_pane.locator("input.lh-syntea-search")
    search_in.scroll_into_view_if_needed()
    search_in.focus()
    page.keyboard.type("tail")
    assert page.evaluate("document.activeElement?.classList?.contains('lh-syntea-search')")
    assert not h.app_errors() and not h.non_file_requests()


def test_bidirectional_lesson_highlight_and_popup_card_deck_desktop_and_mobile(harness):
    # --- DESKTOP (1440x900) ---
    h = harness(viewport=(1440, 900))
    page = h.open({"fixtures": ["shell", "reader", "syntea-fixes"]}, "#/math-analysis/unit-1/sec-1-3/study")
    page.wait_for_function(
        "() => document.querySelector('#lh-panel-study .lh-study-pane[data-pane=\"syntea\"]')?.dataset?.state === 'ready'",
        timeout=10000,
    )

    # Highlight "Ratio test" from Knowledge Locator -> click yellow highlight -> open Concept Card Deck
    radar = page.locator('#lh-panel-study [data-part="syntea-lesson-radar"]')
    radar.locator("button.lh-concept-split-hl", has_text="Ratio test").click()
    bar = page.locator('#lh-panel-study [data-part="syntea-concept-bar"]')
    bar.wait_for(state="visible")
    assert "Highlighted: ratio test" in bar.inner_text()

    mark = page.locator('#lh-panel-study mark.lh-concept-mark').first
    mark.click()
    pop = page.locator('#lh-panel-study [data-part="concept-pop"]')
    pop.wait_for(state="visible")
    pop.get_by_role("button", name="Launch Card Deck").click()

    dlg = page.locator("dialog.lh-deck-dialog[open]")
    dlg.wait_for(state="visible")
    assert "Concept: ratio test" in dlg.inner_text()
    # Verify LaTeX formulas rendered to <math> DOM nodes and no cryptic § remains after Course Book
    dlg.locator(".lh-syntea-stem math").first.wait_for(state="attached", timeout=5000)
    assert dlg.locator(".lh-syntea-stem math").count() >= 1
    assert "Course Book Section 1.3" in dlg.locator(".lh-syntea-locator-text").inner_text()
    assert "§" not in dlg.locator(".lh-syntea-locator-text").inner_text()
    assert "Sec. 1.3" in dlg.locator(".lh-deck-jump").inner_text()
    if SCRATCH.exists():
        page.screenshot(path=str(SCRATCH / "verify_desktop_deck_light.png"))

    # Inside Deck: pick MCQ option, advance Next, switch to Open-Ended, self-check & Highlight back in Lesson
    dlg.locator(".lh-deck-filters button", has_text="Open-Ended").click()
    oe_dlg_card = dlg.locator(".lh-syntea-card[data-qid='syn-q2']")
    if oe_dlg_card.count():
        oe_dlg_card.get_by_role("button", name="Show Answer Blueprint & Rubric").click()
        oe_dlg_card.locator(".lh-syntea-check-list input[type='checkbox']").first.check()
        assert "1 / 2 included" in oe_dlg_card.inner_text()

    dlg.get_by_role("button", name="Highlight in Lesson").click()
    assert dlg.count() == 0
    resume_btn = page.locator('#lh-panel-study [data-part="syntea-concept-bar"] button', has_text="Resume Card Deck")
    resume_btn.wait_for(state="visible")
    resume_btn.click()
    page.locator("dialog.lh-deck-dialog[open]").wait_for(state="visible")
    page.keyboard.press("Escape")
    assert page.locator("dialog.lh-deck-dialog[open]").count() == 0
    assert not h.app_errors() and not h.non_file_requests()

    # --- IPHONE 17E PORTRAIT (390x844, touch) ---
    hm = harness(viewport=(390, 844), has_touch=True, is_mobile=True)
    mpage = hm.open({"fixtures": ["shell", "reader", "syntea-fixes"]}, "#/math-analysis/unit-1/sec-1-3/study")
    mpage.wait_for_function(
        "() => document.querySelector('#lh-panel-study .lh-study-pane[data-pane=\"syntea\"]')?.dataset?.state === 'ready'",
        timeout=10000,
    )
    # Zero horizontal overflow in Study view on iPhone 17e
    wide_els = mpage.evaluate("""(() => {
      const sel = '.lh-app, .lh-shell, .lh-main-shell, .lh-content, .lh-study, .lh-card, .lh-toolbar';
      const boxes = [...document.querySelectorAll(sel)].map(el => ({
        sel: el.className || el.tagName,
        w: Math.round(el.getBoundingClientRect().width),
        sw: Math.round(el.scrollWidth),
      }));
      return {vw: window.innerWidth, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, boxes};
    })()""")
    overflow = mpage.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert wide_els["vw"] <= 391 and overflow <= 1, f"Mobile horizontal overflow: {wide_els}"

    # Launch Open-Ended Deck on iPhone 17e: verify full-height sheet, safe font-size >= 16px, and heading focus (no auto keyboard pop)
    mpage.locator('#lh-panel-study [data-part="syntea-lesson-radar"] button', has_text="Launch Card Deck").click()
    mdlg = mpage.locator("dialog.lh-deck-dialog[open]")
    mdlg.wait_for(state="visible")
    box = mdlg.bounding_box()
    assert box["width"] >= 388 and box["height"] >= 820, box
    assert mpage.evaluate("document.activeElement?.dataset?.part === 'deck-heading'")

    mdlg.locator(".lh-deck-filters button", has_text="Open-Ended").click()
    ta_font = mpage.evaluate("getComputedStyle(document.querySelector('dialog.lh-deck-dialog textarea')).fontSize")
    assert float(ta_font.replace("px", "")) >= 16.0
    nav_h = mpage.evaluate("document.querySelector('dialog.lh-deck-dialog .lh-deck-nav-btn').getBoundingClientRect().height")
    assert nav_h >= 44
    bounds = mpage.evaluate("""(() => {
      const dlg = document.querySelector('dialog.lh-deck-dialog');
      const closeBtn = dlg.querySelector('button[aria-label="Close Card Deck"]').getBoundingClientRect();
      const nextBtn = Array.from(dlg.querySelectorAll('.lh-deck-nav-btn')).pop().getBoundingClientRect();
      const card = dlg.querySelector('.lh-syntea-card').getBoundingClientRect();
      const stage = dlg.querySelector('.lh-deck-stage');
      return {
        dlgW: dlg.getBoundingClientRect().width,
        closeRight: closeBtn.right,
        nextRight: nextBtn.right,
        cardRight: card.right,
        stageOverflow: stage.scrollWidth - stage.clientWidth,
        vw: window.innerWidth,
      };
    })()""")
    assert bounds["dlgW"] <= 391, bounds
    assert bounds["closeRight"] <= 391, bounds
    assert bounds["nextRight"] <= 391, bounds
    assert bounds["cardRight"] <= 391, bounds
    assert bounds["stageOverflow"] <= 1, bounds
    if SCRATCH.exists():
        mpage.screenshot(path=str(SCRATCH / "verify_iphone17e_deck.png"))
    mdlg.get_by_role("button", name="Close Card Deck").click()
    assert mpage.locator("dialog.lh-deck-dialog[open]").count() == 0

    # Switch to Dark mode and verify Concept Highlight marks use themed dark highlight tokens
    mpage.locator('#lh-panel-study [data-part="syntea-lesson-radar"] button.lh-concept-split-hl', has_text="Ratio test").click()
    for _ in range(3):
        if mpage.locator('.lh-app').get_attribute('data-theme') == 'dark':
            break
        mpage.locator('.lh-seg label:visible').first.click()
    assert mpage.locator('.lh-app').get_attribute('data-theme') == 'dark'
    mark_bg = mpage.evaluate("getComputedStyle(document.querySelector('#lh-panel-study mark.lh-concept-mark')).backgroundColor")
    assert mark_bg in ("rgb(107, 88, 20)", "rgb(90, 76, 26)", "#5a4c1a", "#6b5814"), mark_bg
    if SCRATCH.exists():
        mpage.screenshot(path=str(SCRATCH / "verify_iphone17e_dark_lesson.png"))
    assert not hm.app_errors() and not hm.non_file_requests()

    # Verify Exam Prep view table wrapping on mobile and cross-link to Study + Card Deck
    mpage.locator('.lh-mobile-toggle').click()
    mpage.locator('.lh-mobile-modes').get_by_role('button', name='Exam prep', exact=True).click()
    mpage.wait_for_selector('.lh-panel[data-view="exam-prep"]:not([hidden]) .lh-table-wrap', timeout=10000)
    assert mpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    mpage.locator('#lh-panel-exam-prep button', has_text='Launch Course Card Deck').click()
    mpage.locator('dialog.lh-deck-dialog[open]').wait_for(state='visible')
    mpage.keyboard.press('Escape')
    assert mpage.locator('dialog.lh-deck-dialog[open]').count() == 0
    mpage.locator('#lh-panel-exam-prep table button', has_text='Open in Study').first.click()
    mpage.wait_for_selector('.lh-panel[data-view="study"]:not([hidden])')
    assert not hm.app_errors() and not hm.non_file_requests()


def test_knowledge_locator_radio_script_sort_recall_popup_and_materials(harness):
    h = harness(viewport=(1440, 900))
    page = h.open({"fixtures": ["shell", "reader", "syntea-fixes"]}, "#/math-analysis/unit-1/sec-1-3/study")
    page.wait_for_function(
        "() => document.querySelector('#lh-panel-study .lh-study-pane[data-pane=\"syntea\"]')?.dataset?.state === 'ready'",
        timeout=10000,
    )

    # 1. Knowledge Locator split pills show clear Highlight / Practice labels & legend
    radar = page.locator('#lh-panel-study [data-part="syntea-lesson-radar"]')
    assert "Left:" in radar.locator(".lh-radar-legend").inner_text()
    assert "Highlight" in radar.locator("button.lh-concept-split-hl").first.inner_text()
    assert "Practice" in radar.locator("button.lh-concept-split-qs").first.inner_text()

    # 2. Radio Syntea drawer shows highlighted insights and opens full script dialog
    radio = radar.locator("details.lh-radio-drawer")
    radio.locator("summary").click()
    radio.locator("mark.lh-podcast-hl").first.wait_for(state="visible")
    assert "L = 1 is inconclusive" in radio.inner_text()
    radio.get_by_role("button", name="Read Full Script").click()
    rdlg = page.locator("dialog.lh-radio-dialog[open]")
    rdlg.wait_for(state="visible")
    assert rdlg.locator(".lh-radio-turn").count() == 4
    rdlg.get_by_role("button", name="Important Parts Only").click()
    assert rdlg.locator(".lh-radio-turn").count() == 2
    page.keyboard.press("Escape")
    assert page.locator("dialog.lh-radio-dialog[open]").count() == 0

    # 3. Syntea & Exam Qs tab sorts by Most Appeared (12x) and Least Appeared (1x)
    page.locator('#lh-panel-study [role="tab"]', has_text="Syntea & Exam Qs").click()
    syntea_pane = page.locator('#lh-panel-study .lh-study-pane[data-pane="syntea"]')
    sort_sel = syntea_pane.locator("select.lh-syntea-sort-select")
    sort_sel.select_option("most_appeared")
    assert "Appeared 12×" in syntea_pane.locator("article.lh-syntea-card").first.inner_text()
    sort_sel.select_option("least_appeared")
    assert "Appeared 1×" in syntea_pane.locator("article.lh-syntea-card").first.inner_text()

    # 4. Exam Prep shows nicely styled .lh-exam-table + downloaded Portfolio/Exam files
    page.get_by_role("tab", name="Exam prep", exact=True).click()
    ep_panel = page.locator('#lh-panel-exam-prep:not([hidden])')
    ep_panel.locator("table.lh-exam-table").first.wait_for(state="visible", timeout=10000)
    mats = ep_panel.locator('[data-part="exam-prep-materials"]')
    mats.wait_for(state="visible")
    assert "Portfolio Guidelines (Tasks & Requirements)" in mats.inner_text()
    assert mats.locator("a", has_text="Open").count() >= 2
    assert mats.locator("a", has_text="Download").count() >= 2

    # 5. Recall Start Recalling opens a within-GUI pop-up modal (sec-1-2 from reader fixture)
    h2 = harness(viewport=(1440, 900))
    page2 = h2.open({"fixtures": ["shell", "reader"]}, "#/math-analysis/unit-1/sec-1-2/study")
    page2.wait_for_selector("#lh-panel-study[data-state='ready']", timeout=10000)
    page2.locator('#lh-panel-study [role="tab"]', has_text="Exercises & Recall").click()
    start_recall = page2.locator('#lh-panel-study [data-part="start-recall"]').first
    start_recall.wait_for(state="visible")
    start_recall.click()
    recall_dlg = page2.locator("dialog.lh-recall-dialog[open]")
    recall_dlg.wait_for(state="visible")
    assert "Card 1 of" in recall_dlg.inner_text()
    recall_dlg.locator('[data-part="recall-reveal"]').click()
    recall_dlg.locator('[data-part="recall-right"]').click()
    assert "1 right" in recall_dlg.inner_text()
    page2.keyboard.press("Escape")
    assert page2.locator("dialog.lh-recall-dialog[open]").count() == 0
    assert not h.app_errors() and not h.non_file_requests()
    assert not h2.app_errors() and not h2.non_file_requests()
