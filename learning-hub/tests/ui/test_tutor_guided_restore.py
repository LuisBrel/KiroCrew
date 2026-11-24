"""The Study Loop card must never re-open itself on a fresh Tutor visit.

Luis reported the Guided Study card appearing inside the tutor conversation "out of the blue"
on page load, without pressing "Guided study": a finished or abandoned loop left a stored flag
(learning-hub:tutor-guided:v1:<id> == 'true', or a legacy tutor-surface 'guided' value) and
bindCourse re-opened the card from it on every visit. The fix routes the bind-time decision
through the pure helper guidedRestoreDecision, which always answers open=false and reports a
stale flag so the view can clear it.

These pin the helper under node, without a browser. The DOM wiring (card not shown on reload,
card shown only after the button / Home intent) is covered by the Chromium tests in
test_chat_tutor.py."""
import json
import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]
UI = LH / 'ui'


def _imports(*pairs):
    return '\n'.join(f"import * as {name} from {json.dumps((UI / rel).resolve().as_uri())};" for name, rel in pairs)


def test_guided_restore_never_auto_opens_and_flags_stale_state(run_node):
    out = run_node(_imports(('t', 'app/views/tutor.mjs')) + r"""
console.log(JSON.stringify({
  // A finished/abandoned loop left the open flag 'true': it must NOT re-open the card.
  staleOpen: t.guidedRestoreDecision('true', null),
  // The legacy surface flag 'guided' is equally stale and must be cleared, not restored.
  staleSurface: t.guidedRestoreDecision(null, 'guided'),
  // Both set at once (older state): still no auto-open, still flagged stale.
  both: t.guidedRestoreDecision('true', 'guided'),
  // A clean visit (nothing stored): no auto-open, nothing to clear.
  clean: t.guidedRestoreDecision(null, null),
  // An explicitly-closed flag ('false') is not stale and is not restored.
  closed: t.guidedRestoreDecision('false', null),
  isFn: typeof t.guidedRestoreDecision === 'function',
  // The focus-mode helpers another worker added must still be present (same file).
  focusStillThere: typeof t.focusControl === 'function' && typeof t.focusTitle === 'function',
}));
""")
    # The card never auto-opens on a bind, whatever the stored flags say.
    for case in ('staleOpen', 'staleSurface', 'both', 'clean', 'closed'):
        assert out[case]['open'] is False, case
    # A stale flag (an old loop's leftover) is reported so the view clears it on bind.
    assert out['staleOpen']['clearStale'] is True
    assert out['staleSurface']['clearStale'] is True
    assert out['both']['clearStale'] is True
    # A clean or explicitly-closed state carries nothing stale to clear.
    assert out['clean']['clearStale'] is False
    assert out['closed']['clearStale'] is False
    assert out['isFn'] and out['focusStillThere']
