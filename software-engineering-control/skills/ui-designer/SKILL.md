---
name: ui-designer
description: "Canonical web interface quality: purpose, design tokens, complete states, accessibility, responsive behavior and observed browser evidence."
---

# Web interface design

This is the canonical reusable web quality contract. Preserve project-specific
adapters rather than copying universal guidance into each project.

## Route and references

- Frame: `references/purpose.md`, `assets/templates/ui-brief.md`.
- Style/tokens: `references/style-systems.md`, `references/tokens.md`.
- Spec/states: `references/spec-protocol.md`, `references/states.md`.
- Build: `references/react-tailwind.md` or `references/html-css.md`;
  `references/generated-ui-tells.md` before new components.
- Components/interactions: `references/components.md`, the relevant component
  page, `references/affordances.md`, `references/interaction.md`, `references/content.md`.
- Critique/audit: `references/critique.md`, `references/craft.md`,
  `references/accessibility.md`, `references/web-verification.md`.
- Review screens and data grids: `references/review-screens.md`.

## Gates

1. Establish audience, device, purpose, realistic data volume, primary action,
   constraints and acceptance criteria before choosing pixels.
2. Cover interactive states, loading/empty/filtered/error/retry/offline/success,
   long labels/RTL/overflow and large data. Preserve selectable text, recovery,
   keyboard-complete controls, focus visibility/return and useful validation.
3. Reuse the governing tokens/components. Confirm contrast, reduced motion,
   touch targets, text scaling and responsive behavior. Run `scripts/tokens.py`
   contrast checks and `scripts/audit_ui.py` on the actual scoped files.
4. Obtain the required design approval before implementation; criticism by a
   subagent is not user approval. Build only the accepted behavior.
5. Use independent verification with an actually authorized live browser; identify the
   build, routes/viewports, expected/actual behavior and evidence. Static audits
   are not browser interaction tests; record blocked runtime coverage honestly.
   The Browser QA skill is retired; do not load or reinstall that package.

For an existing project, universal accessibility/security/correctness comes first, then live
project tokens/components and architecture, accepted behavior, and generic style
only where the project has no rule. Native Apple UI remains in its native domain.
At most five independent critique lenses and twelve total agents, no nested
orchestrators. Deduplicate findings; retain independent acceptance evidence.
