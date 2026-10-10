# Design system and component rules

## One source of truth
`design/tokens.json` owns spacing, radii, reading width and semantic roles. `scripts/generate_design_tokens.py` generates the Swift constants. Do not hand-edit the generated file or scatter new magic numbers through unrelated screens. A purposeful exception needs a short reason; token consistency is not a license to make every layout identical.

Spacing is a project 4-point rhythm (4, 8, 12, 16, 24, 32, 48). The 44-point minimum target and 720-point maximum prose width are our defaults, not universally correct dimensions. Labels may grow vertically. System toolbars, forms and lists should retain their platform spacing rather than being forced to reproduce a web mockup.

## Typography and color
Use semantic system text styles: body for editable content, headline for sections, subheadline for supporting detail, caption for nonessential metadata. Prefer medium/semibold emphasis over decorative ultralight text. Scale custom symbols or metrics when needed; never shrink a user's large text to fit an inflexible cell. [D04: Typography](https://developer.apple.com/design/human-interface-guidelines/typography).

Use primary/secondary text and semantic grouped backgrounds. Don't approximate system colors using hard-coded translucent white/black. Native tint is provisional brand accent, not a status language. Use text and symbols for Draft, Archived, Failed and Saved; never imply an in-memory draft was saved. [D06: Color](https://developer.apple.com/design/human-interface-guidelines/color).

## Components
| Component | Contract | Avoid |
|---|---|---|
| Job row | Title, site/customer context, genuine status, optional real thumbnail; one navigation target | Fake progress rings, double navigation targets, unreadable metadata |
| Content card | Opaque semantic surface, flexible content, consistent inset | Glass-effect card stacks or fixed text height |
| Status badge | Label + symbol; state comes from domain result | Green dot as the only save confirmation |
| Empty/error panel | Specific cause and useful next action; preserve entered data | Generic "Oops", cheerful error artwork, retry loop that discards input |
| Primary action | Verb/object, native Button, real action, adequate target | Gesture-only clickable Text or unlabeled floating icon |
| Media tile | Stable identity, downsampled image, bounded aspect ratio, load/failure state | Loading full-resolution photos in `body` |
| Progress | Actual stages or indeterminate progress, cancellable when safe | Invented percentage or blocking entire app unnecessarily |
| Destructive control | Native role, consequence explained, undo or confirmation as appropriate | Custom red button that bypasses confirmation semantics |

## Native shell
Use `NavigationStack`, `List`, `Form`, system sheets, toolbars, menus and share UI. Add bespoke components only for product-specific work. Cards are for custom content groups, not wrappers around every native list row. Never nest a scroll view and an unbounded list simply for a desired background effect.

## Motion and feedback
Animate an understandable change of state, not idle decoration. Use local transitions, not a single implicit animation across the entire navigation tree. Honor Reduce Motion. Haptics supplement visible confirmation; trigger once after actual success, not on an attempted save that might fail. No animation may postpone persistence or the user's escape route.

## Component lifecycle
Every component needs: purpose, allowed contexts, semantic labels, long-text behavior, dark/high-contrast behavior, loading/error/disabled state where relevant, preview fixtures and a real-runtime test path. Read [visual review](VISUAL_REVIEW.md) before declaring it finished.
