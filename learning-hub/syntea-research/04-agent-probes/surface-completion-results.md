# Surface Completion Results

Date: 2026-10-31  
Task space: 11, `syntea-final-completion-20261031`  
Mode: authenticated, safe, read-only exploration plus reversible local UI tests

## Study Loop

Completed the saved Unit 1.2 loop end-to-end:

1. Warm Up: all five concept pairs matched.
2. Reading: coursebook opened at the requested cycle.
3. Deep Dive: personalised to low-light street photography; four Socratic
   turns completed with accurate feedback.
4. Quiz: Round 1 scored 3/3 and Round 2 scored 3/3.
5. Summary: strengths, improvement areas, and the 6/6 result were shown.
6. Progress: dashboard opened at 9% overall, 45% for Unit 1, and recommended
   Unit 1.3 Pinhole and Lens Cameras.

Problems:

- Summary elapsed time rendered as `0 min`.
- After reload, the Study Loop thread retained its conversation but its
  performance panel was not visibly restored.
- A live-state prompt received `status: "ok"` from `fetchProgress` but no
  structured numeric payload. The assistant correctly refused to guess.

## Coursebook

- Fresh mount: passed.
- Unit 1.4 opened in a 110-page reader.
- Zoom changed from 79% to 138% with fit-width applied.
- Vertical scrolling and rendered text layer worked.
- A previously reopened thread displayed the Book Reader app card but did not
  restore the reader panel; card activation also failed in that stale thread.

## Documents

- Current-course browser opened with two top-level documents.
- The Slide Sets folder listed six PDFs.
- `Unit1-Slides.pdf` previewed in a viewer showing `1 / 45`.
- A follow-up correctly named the file but incorrectly described page 1 as the
  only page while summarizing the full deck.
- No file download or upload was performed.

## Radio

- Fresh mount: passed.
- Sixteen episode entries loaded.
- Episode 1 played from the start.
- A transcript entry near 5:32 moved playback to approximately 5:34.
- Playback paused successfully and the transcript remained visible.

## Settings and course context

- Light theme selection stored `settings_theme_mode=light`.
- System theme was restored with `settings_theme_mode=system`.
- Bigger font stored `settings_font_size=bigger`; Standard was restored.
- Switched to Mathematics: Analysis, then restored Introduction to Computer
  Vision. Existing chats returned intact.

## Accessibility

Basic DOM and 320/390 px viewport checks are recorded in
`../evidence/accessibility-audit.json`.

Notable issues:

- Several icon-only controls lack accessible names.
- Radio episode play targets are 32 x 32 px and the download target is
  34 x 26 px.
- Ten visible radio images lacked alternative text.
- The fixed chat composer intercepted pointer events over lower controls in
  some states; keyboard activation worked.

## Final behavior probes

- Contradictory constraints were rejected correctly: four sections with five
  questions each cannot total twelve questions.
- Live progress values were not fabricated when the tool returned no numeric
  data.

## Evidence

- `raw/batch-15-surface-completion.json`
- `raw/batch-16-radio.json`
- Screenshots `M01` through `M17`
- Sanitized endpoint inventory: `../evidence/api-surface.json`
