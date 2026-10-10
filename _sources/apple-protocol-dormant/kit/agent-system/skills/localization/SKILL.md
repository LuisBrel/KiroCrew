---
name: localization
description: "Use when adding or reviewing localization: String Catalogs, plural and device variants, date, number and currency formatting, right-to-left layout, pseudolocalization, and localized App Store metadata."
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# Localization

## Purpose

Externalize user-facing strings, preserve interpolation context, test pluralization, long strings, locale formats, bidirectionality, and terminology consistency.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Externalize user-facing strings, preserve interpolation context, test pluralization, long strings, locale formats, bidirectionality, and terminology consistency.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Keep user-facing text in a String Catalog (.xcstrings) through LocalizedStringKey or String(localized:) with translator comments; concatenating translated fragments is a fail.
- Use the catalog's plural and device variants for counts instead of if count == 1 branches.
- Format values with FormatStyle (Date.FormatStyle, .currency(code:), Measurement) in the user's Locale; hard-coded date patterns or currency symbols are a fail.
- Run the scheme with the Double-Length and Right-to-Left pseudolanguages and look for truncation, clipping and layouts that fail to mirror because they use left and right instead of leading and trailing.
- Check the catalog for stale and untranslated entries, and treat the Export Localizations XLIFF as the reviewed artifact.
- Test one RTL language (Arabic or Hebrew) and one long-text language (German or Finnish) at accessibility Dynamic Type sizes.

## Apple guidance

- [Xcode localization guide](https://developer.apple.com/documentation/xcode/localization)
- [Right to left HIG](https://developer.apple.com/design/human-interface-guidelines/right-to-left)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Localization** is checked.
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
