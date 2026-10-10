# Web frontend verification

This is a task-driven extension of the canonical ui-designer skill, not a new
frontend authority. The host must make this exact skill and its applicable
references available to the role. A prompt saying “use the skill” is not proof
that the role loaded it.

## Design and implementation

Use the existing product design system. Establish the user, primary action,
realistic data and a state matrix before coding. Review one representative
screen and token direction with the owner. Reuse semantic components; preserve
selectable text, labelled controls, keyboard focus, error recovery and reduced
motion. Treat responsive layout and text expansion as requirements, not polish.

For forms, define validation, pending submission, success, duplicate submission,
server failure and recovery. For dialogs, test keyboard entry, visible focus,
escape/close, focus containment where appropriate and focus return. Test empty,
loading, partial data and long content where the feature can encounter them.
Avoid introducing an unrelated visual system or styling framework merely
because an agent knows it. Native Apple interfaces retain their native skills.

## Required evidence

For a user-facing implementation, collect candidate-bound evidence for:

- purpose, states and approved tokens;
- keyboard/focus behavior and manual accessibility review;
- responsive rendering, text scaling, long labels and reduced motion;
- loading, empty, error, success and recovery paths where applicable;
- automated accessibility, types, behavior and regression checks;
- real rendered screenshots reviewed against the intended design;
- measured performance against a stated budget.

Use independent review for security, accessibility and release-critical changes.
An automated scan is not a complete accessibility certification. A screenshot
is not a working-interaction test. A build is not a visual review. Agent-written
PASS text is not a trusted receipt. Missing or unavailable checks stay NOT_RUN
or UNKNOWN and block the corresponding release gate.

`python scripts/verify_web_evidence.py --evidence <packet.json> --root <evidence-dir>`
checks packet structure, candidate identity, reviewer independence and retained
artifact hashes. Paths must stay inside the supplied evidence directory. It
does not run a browser, authenticate the reviewer, certify WCAG conformance or
authorize publication. A structurally complete packet still goes to host review.

## Maintenance loop

When a failure recurs, retain the failing example, fix the canonical rule or
component, and add a regression case. Re-evaluate fixes on new examples so the
team is not simply learning to satisfy a checklist. Load only task-relevant
references and keep generated App Kit mirrors hash-checked against this source.

## Primary references checked 2026-09-18

- Playwright, Best Practices: https://playwright.dev/docs/best-practices
- W3C WAI, Understanding Focus Visible: https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html
- AWS Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html

These references inform testing and review; they do not certify this implementation.
