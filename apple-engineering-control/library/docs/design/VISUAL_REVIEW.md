# Visual evidence and premium acceptance

## Two layers of review
`frontend_contract.py` checks structure, token generation, routing and some forbidden-pattern regressions. It does not run SwiftUI, inspect pixels or assess visual quality. `visual_review.py` validates candidate-specific review records and artifact integrity; it does not replace the reviewer or infer a pass from an image.

## Evidence procedure
1. Select the exact app repository and clean candidate commit. Record a source fingerprint for a dirty prototype; release evidence needs the agreed clean commit/build.
2. Run the native target on the declared device/simulator and OS. Use synthetic content for all distributable artifacts. Choose changed screens for a task or the full product for release.
3. Capture actual screenshots and, for interaction/motion, a recording or specific manual test notes. Record screen, state, device, OS, SDK, build, settings and capture time. Inspect at device scale and enlarged for clipping. Do not use a generated mockup as runtime evidence.
4. Review all criteria and matrix scenarios. Log severity, observed behavior, remediation and whether a repeat capture is required. Settings-origin must be `system` for release checks; preview-injected environments are useful design fixtures but not substitutes.
5. Fix a bounded set of issues, regenerate affected evidence, and review again. Stop at the task repair budget; unresolved major/critical issues block completion.

A review template is at `templates/visual-review.example.json`. It intentionally fails validation until completed. Store private captures under `.local/visual/`, not in the public app repo. The record contains file hashes, which prove integrity only—not that a screenshot depicts the claimed app or that a reviewer is independent.

```bash
python3 scripts/visual_review.py   --record .local/visual/review.json   --repo /absolute/path/to/app   --commit ACTUAL_COMMIT_SHA   --build ACTUAL_BUILD   --scope task
```

The path above is relative to KIT_ROOT. Artifacts must be within the selected app repository; place sensitive captures under its `.local/` and do not commit them. Do not upload private client photos to an agent/image reviewer without authorization. A task may cover an explicit subset of screens but must complete all required scenarios for that subset; a release additionally requires implemented target screens and release-scope review.

## Review rubric
Hierarchy: one clear purpose/action. Readability: real text, correct contrast, no clipping. Navigation: familiar back/dismiss and current location. State honesty: no false saved/purchased/sent claims. Input/focus: keyboard and assistive flow works. Accessibility: manual settings and VoiceOver verified. Material restraint: controls distinct from content. Content integrity: no fake/missing photo evidence. Localization: long and actual translated strings. Layout: phone and iPad windows behave deliberately.

No objective script score can certify "premium." At least one identified reviewer records actual observations and all open issues. A design gallery can pass a task review while the application release remains blocked.

### Practical coverage
Cover each selected screen under every required environment scenario and each declared content state at least once. Review high-risk intersections explicitly (for example, a long error at largest text size). The checker does not require every possible Cartesian combination. State scope and any extra intersections belong in the task acceptance criteria.
