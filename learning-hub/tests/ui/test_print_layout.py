"""Embedded Study and Tutor print the scrollable content of the active view."""

from pytest import importorskip, mark

expect = importorskip('playwright.sync_api').expect


@mark.parametrize('view', ['study', 'tutor'])
def test_print_reflows_embedded_app_beyond_dashboard_scrollport(harness, view):
    page = harness().open({'mode': 'host', 'fixtures': ['shell', 'reader'], 'hostTheme': 'kiro-dark'},
                          '#/math-analysis/unit-1/sec-1-2/' + view)
    content = page.locator('.lh-reader' if view == 'study' else '.lh-log')
    expect(content).to_be_visible()

    # Emulate the gateway's viewport, positioned shell and nested scrollport.
    page.evaluate("""view => {
      const app = document.querySelector('.lh-app');
      const shell = document.createElement('div');
      shell.id = 'host-print-fixture';
      shell.className = 'dashboard-wrapper';
      shell.style.cssText = 'height:400px;overflow:hidden;position:absolute;display:grid;inset:0';
      const scrollport = document.createElement('main');
      scrollport.style.cssText = 'height:360px;overflow:auto';
      const chrome = document.createElement('header');
      chrome.textContent = 'Dashboard toolbar';
      app.before(shell);
      shell.append(chrome, scrollport);
      scrollport.append(app);
      const content = app.querySelector(view === 'study' ? '.lh-reader' : '.lh-log');
      for (let i = 0; i < 60; i++) {
        const row = document.createElement(view === 'study' ? 'p' : 'li');
        row.textContent = 'Print fixture row ' + i;
        content.append(row);
      }
      if (view === 'tutor') content.dataset.scrolled = '';
    }""", view)

    expect(page.locator('#host-print-fixture')).to_have_css('overflow-y', 'hidden')
    expect(page.locator('#host-print-fixture > header')).to_be_visible()
    expect(page.locator('.lh-app')).to_have_css('color-scheme', 'dark')

    page.get_by_role('button', name='Find in lesson' if view == 'study' else 'Find in conversation').click()
    find = page.get_by_role('search', name='Find in this lesson' if view == 'study' else 'Find in this conversation')
    expect(find).to_be_visible()

    page.emulate_media(media='print')
    page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
    expect(find).to_be_hidden()
    expect(page.locator('#host-print-fixture > header')).to_be_hidden()
    expect(page.locator('#host-print-fixture')).to_have_css('position', 'static')
    expect(page.locator('#host-print-fixture > main')).to_have_css('overflow-y', 'visible')
    expect(page.locator('.lh-print-host-ancestor > head')).to_have_count(1)
    expect(page.locator('.lh-app')).to_have_css('color-scheme', 'light')
    assert page.locator('#host-print-fixture').bounding_box()['height'] > page.evaluate('innerHeight')

    if view == 'study':
        expect(page.locator('.lh-study > .lh-card').first).to_have_css('break-inside', 'auto')
    else:
        log = page.locator('.lh-log')
        expect(log).to_have_css('overflow-y', 'visible')
        expect(log).to_have_css('mask-image', 'none')
        assert log.evaluate('node => node.scrollHeight === node.clientHeight')
        expect(page.locator('.lh-tutor .lh-composer')).to_be_hidden()

    # A second beforeprint recalculates visibility. If the host tab became
    # inactive, the prior pass must release its markers before checking again.
    scrollport = page.locator('#host-print-fixture > main')
    for name, value in [('hidden', ''), ('inert', ''), ('aria-hidden', 'true'), ('style', 'display:none')]:
        previous = scrollport.get_attribute(name)
        scrollport.evaluate('(node, pair) => node.setAttribute(...pair)', [name, value])
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        expect(page.locator('#host-print-fixture > header')).to_be_visible()
        expect(page.locator('.lh-app[data-lh-print-active]')).to_have_count(0)
        expect(page.locator('.lh-print-host-ancestor')).to_have_count(0)
        scrollport.evaluate('''(node, [name, value]) => {
          if (value === null) node.removeAttribute(name);
          else node.setAttribute(name, value);
        }''', [name, previous])

    page.evaluate("""() => {
      window.dispatchEvent(new Event('beforeprint'));
      window.dispatchEvent(new Event('beforeprint'));
      window.dispatchEvent(new Event('afterprint'));
    }""")
    assert page.locator('.lh-app').get_attribute('data-lh-print-active') is None
    expect(page.locator('.lh-print-host-ancestor')).to_have_count(0)

    page.emulate_media(media='screen')
    expect(find).to_be_visible()
    expect(page.locator('#host-print-fixture > header')).to_be_visible()
    expect(page.locator('#host-print-fixture')).to_have_css('overflow-y', 'hidden')
    expect(page.locator('#host-print-fixture')).to_have_class('dashboard-wrapper')

    page.evaluate("""() => {
      window.dispatchEvent(new Event('beforeprint'));
      window.__lhHost.unmount();
    }""")
    expect(page.locator('.lh-print-host-ancestor')).to_have_count(0)
    expect(page.locator('#host-print-fixture')).to_have_class('dashboard-wrapper')


def test_disposing_a_second_embedded_mount_leaves_the_active_print_owner(harness):
    page = harness().open({'mode': 'host', 'fixtures': ['shell', 'reader']},
                          '#/math-analysis/unit-1/sec-1-2/study')
    expect(page.locator('.lh-reader')).to_be_visible()
    page.evaluate("""async () => {
      const {mountLearningHub} = await import('../../../ui/app/main.mjs');
      const second = document.createElement('div');
      second.id = 'second-learning-hub';
      document.getElementById('app').append(second);
      window.secondLearningHub = mountLearningHub(second, {api: window.__lhApi, host: true});
    }""")
    second = page.locator('#second-learning-hub')
    expect(second.locator('.lh-reader')).to_be_visible()
    page.emulate_media(media='print')
    page.evaluate("window.dispatchEvent(new Event('beforeprint'))")

    owner = page.locator('.lh-app[data-lh-print-active]')
    expect(owner).to_have_count(1)
    expect(second).to_be_hidden()
    page.evaluate("window.secondLearningHub.dispose()")
    expect(owner).to_have_count(1)
    expect(page.locator('#app')).to_have_class('lh-print-host-ancestor')

    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    expect(owner).to_have_count(0)
    assert page.locator('#app').get_attribute('class') is None
