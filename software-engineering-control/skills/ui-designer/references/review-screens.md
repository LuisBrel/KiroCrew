# Review screens and data grids

Read this before building or changing a screen where an operator reviews records, confirms changes or works in
a data grid. Each rule came from a real screen a user sent back.

## Rules

- When a review screen opens with a date or time filter, do not default it to "All". The user came for current
  and upcoming work; history buries it.
- When a confirmation table shows old and new values, do not render a column whose two sides are equal in every
  row, or a column that is empty in every row. `A -> A` reads as a change that is not one.
- When several lines of one record look identical in every shown column, do not print one row each. Print one
  row and a count.
- When a screen has scope controls (search, region) and refinement controls (time, status), do not put
  refinement first. Scope picks the set; refinement narrows it.
- When captions, source labels, refresh or export buttons sit in the title bar while the grid is short of
  height, do not leave them there. Fold them into one compact toolbar.
- When a results panel grows past a few lines, do not leave it open by default: show a one-line summary with
  counts and let the user expand it. Never fold a failed or unchecked result out of sight.
- When a dialog holds a wide table, do not let the whole dialog scroll sideways or push its buttons off screen.
  Size it to the viewport and let only the table scroll.
- When a form repeats the same fields for several records, do not stack bare unlabelled inputs. Group them per
  record under a heading with visible labels, and offer "apply to all" for a shared value.
- When a control is disabled for a missing permission or dependency, do not leave it silently grey. Say why,
  next to it or in a tooltip.
- When you colour a surface, do not use fixed colours or set a background without its text colour. Use the
  theme tokens with a fallback, or the other theme becomes unreadable.

## A grid fed by a database or an API

- When source fields may be dropped, hidden or missing from an export, do not change the screen until every
  field is accounted for: trace the read path (query, backend transform, column list, export) and mark each
  field rendered, carried but hidden, dropped, derived or deliberately excluded.
- When a catch-all tab collects unknown values, do not map or exclude them before you know the real values: a
  new upstream code is data to show, not bad data.
- When IDs repeat in the grid, do not call them duplicates before checking the grain: a row may be a detail line.
- When a filter runs after the fetch, do not call it less database work. Never invent values for empty source
  columns.
