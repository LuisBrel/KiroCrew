---
name: long-string-review
description: Use when translations, user names, dynamic values or accessibility labels may outgrow buttons, alerts, tab bars, table columns, widgets or complications, including pseudo-locale and truncation testing.
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# Long-string review

## Purpose

Test expanded translations, dynamic values, multiline controls, truncation alternatives, table columns, buttons, alerts, widgets, and accessibility names.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Test expanded translations, dynamic values, multiline controls, truncation alternatives, table columns, buttons, alerts, widgets, and accessibility names.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Run with the scheme's App Language set to Double-Length Pseudolanguage and Accented Pseudolanguage, plus German or Finnish if shipped; clipped, overlapping or ellipsized essential text fails.
- Text that can wrap allows multiple lines (`lineLimit(nil)`, `numberOfLines = 0`); where truncation is acceptable, the full string is reachable through a detail view, `.help` tooltip or the accessibility label.
- `.minimumScaleFactor` and `adjustsFontSizeToFitWidth` are used sparingly and never on body text, so nothing shrinks to an unreadable size.
- Buttons, segmented controls, tab items and toolbar labels size to content and have a fallback (icon-only with label, stacking, overflow menu) when space runs out.
- Interpolated values use String Catalog entries or `String(localized:)` with plural variants instead of concatenation, tested with the longest realistic values (a 40-character name, a seven-digit amount).
- `List`, `Table` and `NSTableView` columns, widget families and watchOS complications are checked with the longest strings; fixed widths that cut text fail.
- Repeat the pass at a large Dynamic Type size, because long translations and large text compound each other.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/writing — Writing clear interface text
- https://developer.apple.com/design/human-interface-guidelines/typography — Typography and text fitting

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Long-string review** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `content-designer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
