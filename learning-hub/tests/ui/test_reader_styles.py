"""Study-reader guide-fragment styles: trap cards, symbol legends, formula cards, practice QA.

The reader injects A3 section HTML and styles it from READER_CSS in ui/app/render-client.mjs.
Those rules were dropped when the standalone guide.css was ported, so these checks pin the
layout back: the rule text under node, and the computed grid/contents pairing in Chromium.
The browser check skips with the fixture's reason when no local Chromium can be launched.
"""
import json
import pathlib
import re

LH = pathlib.Path(__file__).resolve().parents[2]
RENDER = LH / 'ui' / 'app' / 'render-client.mjs'
READER_URI = RENDER.resolve().as_uri()
FIXTURES = ['shell', 'reader']
ROUTE = '#/math-analysis/unit-1/sec-1-2/study'

# Pure modules import dom.mjs; it touches `document` only when called, so node needs a stub.
DOM_SHIM = "globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};\n"


def reader_css(run_node):
    script = DOM_SHIM + f"import {{READER_CSS}} from {json.dumps(READER_URI)};\nconsole.log(JSON.stringify(READER_CSS));"
    return run_node(script)


def rules(css):
    """Top-level (selector, declarations) pairs with comments gone and whitespace collapsed."""
    body = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    return [(' '.join(sel.split()), ' '.join(decls.split()))
            for sel, decls in re.findall(r'([^{}]+)\{([^{}]*)\}', body)]


def has_rule(parsed, selector, *declarations):
    for sel, decls in parsed:
        if selector in [part.strip() for part in sel.split(',')] and all(d in decls for d in declarations):
            return True
    return False


def test_reader_css_ports_the_guide_fragment_layout(run_node):
    css = reader_css(run_node)
    parsed = rules(css)

    # Watch-out cards: one compact block per trap, labels as small uppercase lines.
    assert has_rule(parsed, '.lh-app .lh-reader .trap-cards .trap', 'display: grid', 'border-top: 1px solid var(--lh-border)')
    assert has_rule(parsed, '.lh-app .lh-reader .trap-cards > .trap:first-of-type', 'border-top: none')
    assert has_rule(parsed, '.lh-app .lh-reader .trap .k', 'display: block', 'text-transform: uppercase')
    assert has_rule(parsed, '.lh-app .lh-reader .trap .mistake .k', 'color: var(--lh-warning)')
    assert has_rule(parsed, '.lh-app .lh-reader .trap .fix .k', 'color: var(--lh-success)')
    assert has_rule(parsed, '.lh-app .lh-reader .trap-cards .mistake::before', 'content: none')
    assert has_rule(parsed, '.lh-app .lh-reader .trap-cards .fix::before', 'content: none')
    assert has_rule(parsed, '.lh-app .lh-reader .argmap .arg', 'display: grid', 'border-top: 1px solid var(--lh-border)')
    assert has_rule(parsed, '.lh-app .lh-reader .argmap .mistake::before', 'content: none')
    assert has_rule(parsed, '.lh-app .lh-reader .argmap .fix::before', 'content: none')
    assert has_rule(parsed, '.lh-app .lh-reader .arg .mistake .k::before', 'content: "\\2717 "')
    assert has_rule(parsed, '.lh-app .lh-reader .arg .fix .k::before', 'content: "\\2713 "')
    assert has_rule(parsed, '.lh-app .lh-reader .argmap .arrow', 'color: var(--lh-accent)')

    # A plain caution block keeps its single mark; the trap override must come after it.
    plain = css.find('.lh-app .lh-reader .caution .mistake::before')
    trap = css.find('.lh-app .lh-reader .trap-cards .mistake::before')
    assert plain >= 0 and trap > plain

    # Symbols legend: a real two-column grid, rows are presentational wrappers only.
    assert has_rule(parsed, '.lh-app .lh-reader .symbols', 'display: grid', 'grid-template-columns: max-content 1fr')
    assert has_rule(parsed, '.lh-app .lh-reader .symrow', 'display: contents')
    assert has_rule(parsed, '.lh-app .lh-reader .symbols dt', 'text-align: right')
    assert has_rule(parsed, '.lh-app .lh-reader .symbols dd', 'margin: 0')
    assert has_rule(parsed, '.lh-app .lh-reader .symlegend', 'margin: 8px 0 2px')
    assert has_rule(parsed, '.lh-app .lh-reader .symhead', 'margin: 2px 0 4px')
    assert has_rule(parsed, '.lh-app .lh-reader .symbols dd .sf', 'display: block')

    # Formula card: .fname is the title, the expression is centred and scrolls horizontally.
    assert has_rule(parsed, '.lh-app .lh-reader .formula.fcard', 'padding: 12px 14px')
    assert has_rule(parsed, '.lh-app .lh-reader .fcard .fname', 'margin: 0 0 8px')
    assert has_rule(parsed, '.lh-app .lh-reader .fcard .expr', 'text-align: center', 'overflow-x: auto')
    assert has_rule(parsed, '.lh-app .lh-reader .fcard .fmeaning', 'margin: 0 0 6px')

    # Labels and values are one line unless a fragment deliberately makes the label a heading.
    assert has_rule(parsed, '.lh-app .lh-reader .kv > .k', 'display: inline')
    assert has_rule(parsed, '.lh-app .lh-reader .kv > .v', 'display: inline')

    # Practice/QA spacing and one-line tag chips.
    assert has_rule(parsed, '.lh-app .lh-reader .practice > h4', 'margin: 26px 0 10px')
    assert has_rule(parsed, '.lh-app .lh-reader .practice .qa', 'padding: 12px 14px')
    assert has_rule(parsed, '.lh-app .lh-reader .qline', 'margin: 0 0 6px')
    assert has_rule(parsed, '.lh-app .lh-reader .tags', 'display: flex', 'flex-wrap: wrap')
    assert has_rule(parsed, '.lh-app .lh-reader .tags .tag', 'display: inline-flex', 'align-items: baseline')
    assert has_rule(parsed, '.lh-app .lh-reader .tags .tag .k', 'margin-right: 0')


def test_ported_block_is_scoped_and_ascii():
    source = RENDER.read_text(encoding='utf-8')
    start = source.index('/* A3 guide fragments')
    end = source.index('`;', start)
    block = source[start:end]
    assert block.isascii(), 'the ported rules must stay ASCII-safe like the rest of the file'
    for sel, _ in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', block, flags=re.S)):
        for part in sel.split(','):
            assert part.strip().startswith('.lh-app .lh-reader'), part.strip()


PROBE = """
() => {
  const reader = document.querySelector('#lh-panel-study .lh-reader');
  const probe = document.createElement('section');
  probe.className = 'lh-style-probe';
  probe.innerHTML = `
    <section class="caution trap-cards role-mistake">
      <h4>Watch out</h4>
      <div class="trap">
        <div class="kv mistake role-mistake text"><b class="k">Watch out</b><span class="v">Tempting step.</span></div>
        <div class="kv fix role-fix text"><b class="k">How to avoid it</b><span class="v">Check the sign.</span></div>
      </div>
      <div class="trap">
        <div class="kv mistake role-mistake text"><b class="k">Watch out</b><span class="v">Second step.</span></div>
      </div>
    </section>
    <section class="caution lh-plain-caution">
      <div class="mistake"><b class="k">Watch out</b><span class="v">A plain caution keeps its mark.</span></div>
    </section>
    <div class="formula fcard">
      <h5 class="fname">Sum</h5>
      <div class="expr math">a + b</div>
      <p class="kv fmeaning"><b class="k">Meaning</b> <span class="v">Adds both terms.</span></p>
      <div class="symlegend"><p class="symhead">Symbols</p><dl class="symbols">
        <div class="symrow"><dt>a</dt><dd>first term</dd></div>
        <div class="symrow"><dt>b</dt><dd>second term</dd></div>
      </dl></div>
    </div>
    <section class="practice"><h4>Practice</h4><div class="qa"><div class="qline">Why?</div>
      <p class=tags><span class="kv tag"><b class="k">Type</b><span class="v">explain</span></span></p>
    </div></section>`;
  reader.appendChild(probe);
  return true;
}
"""

MEASURE = """
() => {
  const q = (s) => document.querySelector('#lh-panel-study .lh-reader .lh-style-probe ' + s);
  const cs = (el, pseudo) => getComputedStyle(el, pseudo || null);
  const k = q('.tags .tag .k');
  const v = q('.tags .tag .v');
  const traps = document.querySelectorAll('#lh-panel-study .lh-reader .lh-style-probe .trap');
  return {
    symbols: cs(q('.symbols')).display,
    columns: cs(q('.symbols')).gridTemplateColumns.split(' ').filter(Boolean).length,
    row: cs(q('.symrow')).display,
    ddMargin: cs(q('.symbols dd')).marginLeft,
    trap: cs(q('.trap')).display,
    firstTrapBorder: cs(traps[0]).borderTopWidth,
    secondTrapBorder: cs(traps[1]).borderTopWidth,
    mistakeBefore: cs(q('.trap .mistake'), '::before').content,
    fixBefore: cs(q('.trap .fix'), '::before').content,
    plainBefore: cs(q('.lh-plain-caution .mistake'), '::before').content,
    mistakeK: cs(q('.trap .mistake .k')).display,
    fixK: cs(q('.trap .fix .k')).display,
    mistakeColor: cs(q('.trap .mistake .k')).color,
    fixColor: cs(q('.trap .fix .k')).color,
    meaningK: cs(q('.fmeaning .k')).display,
    meaningV: cs(q('.fmeaning .v')).display,
    exprAlign: cs(q('.fcard .expr')).textAlign,
    exprOverflow: cs(q('.fcard .expr')).overflowX,
    tag: cs(q('.tags .tag')).display,
    chipLine: Math.abs(k.getBoundingClientRect().top - v.getBoundingClientRect().top) < 2
  };
}
"""


def test_browser_computes_the_symbols_grid_and_one_line_chips(harness):
    h = harness()
    page = h.open({'fixtures': FIXTURES}, ROUTE)
    page.wait_for_selector('#lh-panel-study .lh-reader')
    page.evaluate(PROBE)
    got = page.evaluate(MEASURE)

    assert got['symbols'] == 'grid'
    assert got['columns'] == 2
    assert got['row'] == 'contents'
    assert got['ddMargin'] == '0px'
    assert got['trap'] == 'grid'
    assert got['firstTrapBorder'] == '0px' and got['secondTrapBorder'] == '1px'
    assert got['mistakeBefore'] in ('none', 'normal', '""')
    assert got['fixBefore'] in ('none', 'normal', '""')
    assert got['plainBefore'] not in ('none', 'normal', '""')
    assert got['mistakeK'] == 'block' and got['fixK'] == 'block'
    assert got['mistakeColor'] != got['fixColor']
    assert got['meaningK'] == 'inline' and got['meaningV'] == 'inline'
    assert got['exprAlign'] == 'center' and got['exprOverflow'] in ('auto', 'scroll')
    # Inside the .tags flex row an inline-flex chip is blockified; either form is one line.
    assert got['tag'] in ('inline-flex', 'flex') and got['chipLine'] is True
    assert h.non_file_requests() == []


def test_reader_css_parses_in_chromium(harness):
    """The stylesheet the app adopts parses without dropping the ported block."""
    h = harness()
    page = h.open({'fixtures': FIXTURES}, ROUTE)
    page.wait_for_selector('#lh-panel-study .lh-reader')
    found = page.evaluate("""() => {
      const rules = [];
      for (const sheet of document.adoptedStyleSheets || []) for (const r of sheet.cssRules) rules.push(r.cssText);
      for (const sheet of Array.from(document.styleSheets)) {
        try { for (const r of sheet.cssRules) rules.push(r.cssText); } catch (e) { /* cross-origin */ }
      }
      const css = rules.join('\\n');
      return ['.trap-cards .trap', '.argmap .arg', '.symrow', '.symbols', '.tags .tag', '.formula.fcard'].map(sel => css.includes(sel));
    }""")
    assert found == [True] * 6
