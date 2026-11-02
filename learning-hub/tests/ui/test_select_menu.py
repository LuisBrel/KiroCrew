"""The shared custom dropdown: grouped presentation, keyboard use and native compatibility."""
import json
import pathlib


LH = pathlib.Path(__file__).resolve().parents[2]
MODULE = (LH / "ui/app/select-menu.mjs").resolve().as_uri()


def test_custom_select_is_grouped_keyboard_accessible_and_syncs_native_state(harness, tmp_path):
    page_file = tmp_path / "select.html"
    page_file.write_text(f"""<!doctype html><html><body>
<main class="lh-app"><div id="host"></div><output id="chosen"></output></main>
<script type="module">
  import {{createCustomSelect}} from {json.dumps(MODULE)};
  const select = document.createElement('select');
  select.id = 'scope'; select.dataset.test = 'scope';
  const course = document.createElement('optgroup'); course.label = 'Course';
  course.append(new Option('The whole course', 'course', true, true));
  const unit = document.createElement('optgroup'); unit.label = 'Unit 1 · Vision';
  unit.append(new Option('Entire unit · Vision', 'unit:u1'));
  const section = new Option('1.1 · The Human Visual System', 'section:s-1-1');
  section.dataset.depth = '1'; unit.append(section);
  select.append(course, unit);
  select.addEventListener('change', () => document.getElementById('chosen').textContent = select.value);
  const menu = createCustomSelect(select, {{label: 'Choose scope'}});
  select._menu = menu;
  document.getElementById('host').append(menu.el);
  window.__selectReady = true;
</script></body></html>""", encoding="utf-8")
    h = harness()
    page = h.page
    page.goto(page_file.as_uri(), timeout=20000)
    page.wait_for_function("window.__selectReady === true")

    trigger = page.locator(".lh-select-trigger")
    assert trigger.get_attribute("aria-haspopup") == "listbox"
    assert trigger.get_attribute("aria-label") is None
    assert len(trigger.get_attribute("aria-labelledby").split()) == 2
    trigger.click()
    assert page.locator(".lh-select-group-title").all_text_contents() == ["Course", "Unit 1 · Vision"]
    assert page.locator('[role="option"][aria-selected="true"]').inner_text() == "The whole course"
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    assert page.locator("#chosen").inner_text() == "section:s-1-1"
    assert page.locator(".lh-select-value").inner_text() == "1.1 · The Human Visual System"

    # The hidden native control remains the compatibility/state surface for existing tests and
    # automation. Programmatic selection emits change and the visible control follows it.
    page.locator('select[data-test="scope"]').select_option("unit:u1")
    assert page.locator(".lh-select-value").inner_text() == "Entire unit · Vision"
    trigger.click()
    page.keyboard.press("Escape")
    assert trigger.get_attribute("aria-expanded") == "false"
    assert page.evaluate("document.activeElement.classList.contains('lh-select-trigger')")
    trigger.click()
    page.keyboard.press("Tab")
    assert trigger.get_attribute("aria-expanded") == "false"
    assert not page.locator(".lh-select-pop").is_visible()
    assert h.app_errors() == [] and h.non_file_requests() == []
