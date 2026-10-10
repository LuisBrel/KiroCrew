# Design system — Pearl / Fieldwork

## Intent

Use quiet, readable surfaces to make research actions and evidence distinctions visible. Premium here means consistent spacing, hierarchy, restrained contrast and reliable interactions—not decorative agent activity or invented success metrics.

`ui/studio.css` is the design authority. `ui/presentation.mjs` supplies the original inline SVG glyphs, navigation group metadata, record-based overview, reading markup and non-sensitive preferences. No font files or external image/script dependencies are supplied. Use system sans-serif for interface text and the system serif stack for editorial reading/hero treatments.

## Tokens and layout

The `.rs-studio` namespace isolates styles. Core tokens cover background, surface, ink, muted text, border, accent, danger and shadow. Automatic native appearance uses the host's `--bg`, `--card`, `--text`, `--muted`, `--border` and `--accent` where available. Explicit light/dark overrides are user-selected. Filled accent buttons select black or white text from the computed accent luminance; this is not a complete audit of every arbitrary host palette.

A 254px desktop rail, thin toolbar, clear title/brief block and measured card grid form the shell. Container-query thresholds at 1120, 860 and 620px handle nested host surfaces and mobile widths. Large IDs/JSON/text are wrapped or locally scrollable. Do not hide required actions just to fit a screenshot.

Main hierarchy: page/project title → current task or view hero → form/record headings → supporting instructions → details. The serif overview hero is limited to orientation; technical controls remain plain. Hero counts are actual record counts, not claims of source validity or learner mastery.

### Token reference

All tokens live in one block at the top of `ui/studio.css`, between the `DESIGN TOKENS` and `END DESIGN TOKENS` markers. Copy that block to match this look elsewhere.

| Token | Light (Auto, host value first) | Dark |
|---|---|---|
| `--rs-bg` | `var(--bg, #f6f6f2)` | `var(--bg, #171d1a)` |
| `--rs-card` | `var(--card, #fff)` | `var(--card, #202923)` |
| `--rs-text` | `var(--text, #232d27)` | `var(--text, #edf2eb)` |
| `--rs-muted` | `var(--muted, #606c64)` | `var(--muted, #adb9af)` |
| `--rs-border` | `var(--border, #dee3dc)` | `var(--border, #3c4940)` |
| `--rs-accent` | `var(--accent, #385c49)` | `var(--accent, #b1d2ba)` |
| `--rs-on-accent` | `#fff` (recomputed from the accent's luminance at runtime) | `#16271b` |
| `--rs-danger` / `--rs-success` / `--rs-warning` | `#a8303a` / `#306344` / `#855818` | `#ffadb3` / `#b1d7b9` / `#e7c18b` |
| `--rs-soft` / `--rs-hover` | accent mixed 7% / 4% into the card | same formula |
| `--rs-shadow` | `0 2px 3px #18251c03, 0 14px 40px #18251c03` | `0 10px 32px #0000000c` |
| `--rs-serif` | `'Iowan Old Style', 'Palatino Linotype', 'Book Antiqua', Georgia, serif` | same |

Interface text uses the system sans stack set on `.rs-studio`. Explicit Light and Dark (`[data-appearance]`) use the literal values and ignore the host palette.

## Component rules

Buttons distinguish primary, secondary, icon-only, disabled, busy and destructive actions. Icon-only controls need accessible names. Cards, statuses, record rows, form controls, fieldsets, empty states, errors, dialogs, notifications, document text and writing previews share one vocabulary.

Use semantic labels, visible focus, explanatory empty states, explicit save confirmations and local error messages. Do not rely on color alone for run state. A “connected” signal requires observed connection evidence; native mounting alone is labelled as a host surface with acceptance still required.

The first-run tour banner (`.rs-tour-banner`) is a card with an accent left rule; the tour dialog adds a six-segment progress bar and a "Where" line. Tooltips (`.rs-tooltip`) invert the palette (`--rs-text` background, `--rs-card` text), sit 8px from their control, and use `forced-colors` system colours.

Modal dialog titles are labelled and programmatically focused. Tab/Shift+Tab remain inside; Escape closes when no write is in progress and focus returns to the invoker. Native ChatPanel is modeless to avoid breaking its host portal layers. Do not imply that supplemental native chat automatically records a learner assessment.

Animation is limited and respects `prefers-reduced-motion`; `forced-colors` and print have fallbacks. Prefer 38–42px interactive controls, with bounded smaller controls never below the tested minimum where visible. Container overflow, focus, drafts, disabled states and error recovery require tests, not just screenshots.

## Interaction contracts

- Rendered record truth comes from the controller, never locally fabricated jobs/scores.
- Restore drafts by the immutable editor context, not the current selector's new value.
- Changing a manuscript section must not relabel the previous buffer.
- Rerender must retain dialog inputs, focus/caret where possible, and success/error visibility.
- A busy operation cannot accept a duplicate button submission; failures do not auto-retry writes.
- Unsaved sensitive text stays in memory until explicit save/download; storage preference failure does not block the app.
- A hidden host panel pauses polling; model/controller work is not stopped merely because a view becomes invisible.

## References and limits

Primary guidance reviewed for this design:

- WAI-ARIA modal dialog pattern: https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/
- WCAG 2.2 target-size explanation: https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
- WCAG 2.2 focus-not-obscured explanation: https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html
- Pinned host SDK: https://github.com/kirodotdev/KiroCrew/blob/65b08d3f963cb5b81b5ea7c06047e4dca763c602/docs/app-kit/api-reference.md

These references inform implementation. They do not constitute full WCAG compliance, a screen-reader audit or certification. Read GUI_VALIDATION.md for exactly what was exercised; test all target host themes and actual keyboard/assistive-technology flows separately.
