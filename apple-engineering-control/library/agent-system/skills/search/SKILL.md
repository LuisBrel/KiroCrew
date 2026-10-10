---
name: search
description: "Use when building or fixing in-app search with .searchable, search suggestions, scopes or tokens, UISearchController, debounced async queries, filters, empty results or accessible result counts."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Search

## Purpose

Debounce and cancel queries, define tokenization and empty behavior, preserve filters, paginate safely, and make result count and scope accessible.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Debounce and cancel queries, define tokenization and empty behavior, preserve filters, paginate safely, and make result count and scope accessible.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- SwiftUI search uses .searchable on the navigation container, with .searchSuggestions and .searchCompletion for suggestions, .searchScopes for scopes and the tokens variant of .searchable for discrete filters; UIKit uses UISearchController on navigationItem with a searchResultsUpdater. Failure looks like a hand-built TextField bar missing Cancel, keyboard and accessibility behaviour.
- Queries are debounced (about 300 ms via Task.sleep inside .task(id: query)) and each new query cancels the previous task, so only results for the current query are applied. Failure looks like results arriving out of order or one server request per keystroke.
- Matching rules are written down and tested: case- and diacritic-insensitive comparison (localizedStandardContains or String.CompareOptions), whitespace trimming, tokenization, and what an empty query shows (recents or the full list). Failure looks like 'cafe' not finding 'café'.
- No results shows ContentUnavailableView.search(text:) or an equivalent with a suggestion, and loading and error states look different from empty. Failure looks like a blank list during a slow query that users read as no results.
- Query, scope and filters survive opening a result and coming back, and survive scene restoration where relevant (@SceneStorage). Failure looks like Back clearing the search the user just typed.
- Paged results use stable identifiers, fetch the next page near the end of the list without duplicates, and cancel paging when the query changes. Failure looks like duplicated rows or page 2 of an old query appended to new results.
- Result-count and scope changes are announced to VoiceOver (AccessibilityNotification.Announcement), the field has a meaningful prompt, and keyboard users on iPad and macOS can reach it with a shortcut such as Command-F. Failure looks like VoiceOver users unable to tell that results changed.

## Apple guidance

- Search experience guidance: https://developer.apple.com/design/human-interface-guidelines/searching
- Search field behavior: https://developer.apple.com/design/human-interface-guidelines/search-fields

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Search** is checked.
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
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
