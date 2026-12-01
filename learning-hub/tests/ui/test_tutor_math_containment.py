"""The signed-area derivation stays inside the Tutor reply at 390 CSS pixels."""
from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot


EQUALITY = (r'\int_{-1}^{1}(1-x)\,dx = \left[x-\frac{x^2}{2}\right]_{-1}^{1} = '
            r'\left(1-\frac12\right) - \left(-1-\frac12\right) = 0.5 - (-1.5) = 2.')
ANSWER = r'The left part uses \(f(x)=1-x\). Antiderivative check: \(' + EQUALITY + r'\) ✓'


def test_full_equation_stays_inside_reply_and_scrolls_with_keyboard(harness, tmp_path, shots_dir):
    rows = [{'role': 'user', 'seq': 1, 'content': 'Where would you split the integral of |x-1| on [-1,2]?'},
            {'role': 'assistant', 'seq': 2, 'content': ANSWER, 'meta': {'stop_reason': 'stop'}}]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    message = page.locator('.lh-msg[data-role="assistant"] .lh-chat-message-content')
    formula = message.get_by_role('region', name='Scrollable equation')
    expect(formula).to_have_count(1)
    wrappers = message.locator('.lh-tutor-math-scroll')
    expect(wrappers).to_have_count(2)
    assert wrappers.first.get_attribute('tabindex') is None
    expect(formula.locator('math annotation')).to_have_text(EQUALITY)
    assert formula.evaluate('el => el.scrollWidth > el.clientWidth && el.scrollLeft === 0')
    assert message.evaluate('el => el.scrollWidth === el.clientWidth')
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth && innerWidth === 390')
    formula.screenshot(path=shots_dir/'signed-area-equation-start-at-390.png')
    formula.focus()
    formula.press('ArrowRight')
    page.wait_for_function("document.activeElement?.scrollLeft > 0")
    for _ in range(12):
        formula.press('ArrowRight')
    page.wait_for_function("document.activeElement.scrollWidth - document.activeElement.clientWidth - document.activeElement.scrollLeft <= 1")
    expect(formula).to_be_focused()
    formula.screenshot(path=shots_dir/'signed-area-equation-end-at-390.png')
    page.set_viewport_size({'width': 1440, 'height': 1000})
    expect(message.get_by_role('region', name='Scrollable equation')).to_have_count(0)
    assert_clean(ctx)
