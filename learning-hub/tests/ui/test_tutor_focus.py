"""In-Hub study-focus mode for the tutor chat: the pure-module pieces, under node.

The DOM wiring (data-tutor-focus on .lh-app, the Back-to-Hub button, Escape) is exercised by the
Chromium tests; here we pin the two pure helpers tutor.mjs exports for that mode so the control's
labels, titles, aria state and the focus-header topic text cannot drift without a test failing.
The module importing at all also proves the new wiring parses."""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui'


def _imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps((UI / rel).resolve().as_uri())};" for name, rel in pairs)


def test_focus_control_labels_and_title_text(run_node):
    out = run_node(_imports(('t', 'app/views/tutor.mjs')) + r"""
console.log(JSON.stringify({
  collapsed: t.focusControl(false),
  expanded: t.focusControl(true),
  truthy: t.focusControl('yes'),
  titleWith: t.focusTitle('  Convergence tests '),
  titleEmpty: t.focusTitle(''),
  titleNull: t.focusTitle(null),
  // the control is a labelled toggle, not a link to a new window like "Open in full chat"
  isFn: typeof t.focusControl === 'function' && typeof t.focusTitle === 'function',
  fullChatStillThere: typeof t.fullChatHref === 'function',
}));
""")
    # Collapsed: invites the learner to study full screen inside the Hub.
    assert out['collapsed']['label'] == 'Study full screen'
    assert out['collapsed']['pressed'] == 'false'
    assert 'inside the Hub' in out['collapsed']['title']
    # Expanded: the control now exits, aria-pressed flips, and Escape is advertised.
    assert out['expanded']['label'] == 'Exit full screen'
    assert out['expanded']['pressed'] == 'true'
    assert 'Escape' in out['expanded']['title']
    # Any truthy value is treated as "expanded" (the view passes the boolean state).
    assert out['truthy']['pressed'] == 'true'
    # The focus-header topic trims and labels the section; empty/invalid falls back.
    assert out['titleWith'] == 'Studying: Convergence tests'
    assert out['titleEmpty'] == 'Studying with your tutor'
    assert out['titleNull'] == 'Studying with your tutor'
    assert out['isFn'] and out['fullChatStillThere']
