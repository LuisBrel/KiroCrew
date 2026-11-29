"""Study opens unit-linked slides inline and leaves other units clear."""


def test_unit_slides_open_on_demand_above_the_lesson(harness):
    from playwright.sync_api import expect

    h = harness(viewport=(390, 844))
    page = h.open({"fixtures": ["shell", "reader", "unit-slides"]}, "#/math-analysis/unit-1/sec-1-2/study")
    slides = page.get_by_role("region", name="University slides")
    expect(slides).to_be_visible()
    expect(slides.locator("iframe")).to_have_count(0)
    assert slides.evaluate("el => el.nextElementSibling.getAttribute('role')") == "tablist"

    deck = slides.get_by_text("Sequences and series slides", exact=True)
    deck.focus()
    deck.press("Enter")
    file = "/apps/learning-hub/api/courses/math-analysis/exam-prep/unit-slides/unit-1/session-1"
    frame = slides.locator("iframe")
    expect(frame).to_have_attribute("src", file + "#page=4&view=FitH")
    expect(frame).to_have_attribute("title", "Sequences and series slides")
    expect(slides.get_by_role("link", name="Open PDF in a new tab: Sequences and series slides")).to_be_visible()
    expect(slides.get_by_role("link", name="Download PDF: Sequences and series slides")).to_have_attribute("href", file)
    assert frame.evaluate("el => el.getBoundingClientRect().right <= window.innerWidth")

    page.evaluate("location.hash = '#/math-analysis/unit-1/sec-1-1/study'")
    expect(page.locator('.lh-study-pane[data-pane="lesson"] article#s-1-1')).to_be_visible()
    expect(frame).to_be_visible()
    assert page.evaluate("window.__lhApi.calls.filter(c => c.path.endsWith('/unit-slides/unit-1')).length") == 1

    page.evaluate("location.hash = '#/math-analysis/unit-2/sec-2-1/study'")
    expect(slides).to_be_hidden()
    expect(frame).to_have_count(0)


def test_failed_list_can_be_retried_and_missing_pdf_keeps_its_title(harness):
    from playwright.sync_api import expect

    page = harness().open({"fixtures": ["shell", "reader"]})
    page.evaluate("""async () => {
      const {createUnitSlides} = await import('../../../ui/app/views/unit-slides.mjs');
      let attempts = 0;
      const view = createUnitSlides({
        paths: {unitSlides: () => '/slides'},
        get: async () => {
          if (++attempts === 1) throw new Error('offline');
          return {course_id: 'python', unit_id: 'u3', decks: [],
            unavailable: [{id: 'session-2', title: 'Working with strings'}]};
        }
      });
      view.el.id = 'slides-under-test';
      document.body.append(view.el);
      await view.show('python', 'u3');
    }""")
    slides = page.locator("#slides-under-test")
    retry = slides.get_by_role("button", name="Retry slides")
    expect(retry).to_be_visible()
    retry.press("Enter")
    expect(slides.get_by_text("Working with strings", exact=False)).to_be_visible()
    expect(slides.get_by_role("link")).to_have_count(0)
    expect(slides.locator("iframe")).to_have_count(0)
