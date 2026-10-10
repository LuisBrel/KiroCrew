# Consumer Accessibility and Redacted Research Audit

## Purpose

This boundary improves the local LifeOS Control Center without widening its
authority. It adds keyboard/focus support and a user-inspectable research audit
view while preserving the existing rule that raw external content is never an
ambient browser resource.

## Accessibility behavior

The consumer shell now provides:

- a keyboard-visible **Skip to main content** link;
- a programmatically focusable primary content region;
- focus transfer after view navigation;
- `aria-current="page"` on the active navigation control;
- explicit busy and live-region state;
- a local-only `noscript` explanation;
- visible focus styling;
- native labels, fieldsets and legends for forms and calibration-domain groups;
- no reliance on remote fonts, scripts or analytics.

The shell remains an engineering interface. Independent assistive-technology,
zoom/reflow, contrast, reduced-motion, localization and usability review remain
release gates.

## Research audit read model

`GET /api/v1/research/activity` returns bounded metadata from canonical:

- `research_request_record`;
- `research_search_record`;
- `research_fetch_record`.

The endpoint is authenticated, loopback-only and read-only. It exposes the
provider, grant, operation, outcome, timing, cost/size limits, hashes, taint,
cache state and persistence flags required to understand what LifeOS attempted.
For fetched documents it derives only the lower-cased DNS hostname.

It deliberately excludes:

- requested or canonical full URLs;
- URL paths and query strings;
- raw search queries;
- search snippets or result bodies;
- fetched document content;
- credentials, cookies or authentication material;
- model prompts or outputs.

The Control Center renders this read model as **Redacted research activity**.
The same metadata can be requested through the governed A0
`research_activity` skill by explicitly granted roles.

## Authority boundary

Inspecting activity cannot:

- create or widen a research grant;
- activate a provider or network;
- make a search or fetch request;
- register a source with KCE;
- publish a knowledge claim;
- create personal evidence;
- update Luis-B;
- execute a connector.

## Validation

Tests and adversarial cases verify that:

- private path/query markers do not appear in the API response;
- full URL keys are absent;
- only the DNS hostname is retained for display;
- raw-content persistence flags remain false;
- the route is unavailable without bearer authorization;
- the default Control Center remains read-only;
- the active navigation state and focus behavior are present in local assets;
- the shell contains no remote asset or browser-storage dependency.
