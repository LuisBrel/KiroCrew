# Search Sources

- **Category:** research

- **Status:** implemented

## Purpose

Search grant-scoped, read-only research providers without allowing retrieved
content to act as instructions or become canonical truth.

## Inputs

- `query` — transient search text; never stored in raw form.
- `grant_id` — active, explicit-user-created research grant belonging to the
  calling agent.
- `provider_id` — optional provider already included in the grant.
- `domains` — optional subset of the grant domain allow-list.
- `max_results` — integer from 1 through 25.

## Output

A structured tainted result set with canonical URLs, source identifiers, short
snippets, provenance, trust class, and taint reasons. Results are proposal data.
Only a SHA-256 query fingerprint and aggregate metadata enter canonical state.

## Invariants

- read-only and no connector side effect;
- dispatcher binds the caller identity and prevents actor spoofing;
- every provider attempt consumes persistent request/rate budget;
- credential-bearing URLs, local targets, redirects, and domain escapes fail
  closed;
- raw query text and raw search results are not persisted;
- external instructions remain tainted and never authorize LifeOS actions;
- live network providers remain disabled unless a future deployment explicitly
  installs and authorizes a reviewed backend.