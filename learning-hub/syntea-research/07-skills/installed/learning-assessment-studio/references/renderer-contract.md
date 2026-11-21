# Renderer Contract

## Shared shell

Show:

- assessment title and mode;
- stable current position and total;
- section name, if any;
- remaining time only when the mode permits it;
- one primary action;
- draft/recovery status for written or multi-step work.

Do not show hidden answer state, correctness, or rationale before the declared
feedback boundary.

## Single choice

- One native radio or an accessible radio-group equivalent.
- One selected option at a time.
- Visible option label after shuffle.
- Submit disabled until a valid selection exists, with the reason visible.

## Multiple select

- Independent native checkboxes.
- Explicit "select all that apply" wording.
- Show partial-credit policy before submission.
- Do not auto-submit on selection.

## Matching

- Prefer a select/combobox per left item.
- Enforce one-to-one assignment when required.
- If options are reusable, state that explicitly.
- Never require drag-and-drop.

## Ordering

- Provide Move up / Move down controls.
- Preserve focus on the moved row.
- Announce the new position in a live region.
- If drag is offered, it is an enhancement, not the only path.

## Numeric

- Use a numeric input where appropriate.
- Show expected unit and format.
- Preserve the raw response for review.
- Apply tolerance and rounding only on the server.

## Open response

- Multiline textarea with word/character count.
- Autosave a draft with a recoverable status.
- Keep spell-check enabled.
- Show rubric criteria if the exercise intends to scaffold them; otherwise keep
  hidden details out of the learner payload.

## Exam navigation

- Keep answered/unanswered status distinct from correctness.
- Preserve answers across back/forward navigation.
- Do not release correctness per section unless the exam policy says so.
- On submit, show a result summary, answer release according to policy, and a
  diagnostic debrief.

## Accessibility

- Native controls where possible.
- Visible focus.
- 44 px minimum touch target where practical.
- 320 px minimum layout support.
- 200% zoom without loss of function.
- No color-only state.
- Reduced-motion support.
- Stable live regions that do not announce every keystroke.
