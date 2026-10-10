# Scholarly Update Discovery and Watchlists

The existing bounded arXiv watchlist now has an operational breakthrough-radar extension documented in [51_SCHOLARLY_BREAKTHROUGH_RADAR.md](51_SCHOLARLY_BREAKTHROUGH_RADAR.md). The extension preserves discovery-only metadata handling and human review while adding versioned category groups, opportunity cards, and a local Buzz publication path.

## Status

This document defines the `0.9.0.dev1` Crossref update-discovery and arXiv publication-watchlist boundary inside the Knowledge & Capability Engine.

The subsystem is disabled unless the selected scholarly provider is available and the user has created an active research grant for the Source Verifier and the exact provider domain. Crossref uses `api.crossref.org`; arXiv uses `export.arxiv.org`.

## 1. Threat and correctness model

Scholarly metadata is useful but not self-authenticating truth. It may be incomplete, delayed, duplicated, corrected, or ambiguous. Therefore:

```text
Crossref query result
        ≠
canonical source status

absence of update metadata
        ≠
proof that a source is current

update discovery
        ≠
direct verification of the affected DOI
```

Discovery only prioritizes work. Every watched source still receives a direct DOI refresh, and every resulting observation remains pending human review.

## 2. Bounded Crossref update discovery

The query constructor accepts only:

```text
https://api.crossref.org/v1/works
```

and only allow-listed update types such as:

- retraction;
- correction;
- expression of concern;
- withdrawal.

Additional controls include:

- one to 100 rows;
- strict ISO date filters;
- rejection of reversed ranges;
- selected metadata fields only;
- no arbitrary filter injection;
- user/agent/provider/domain research grants;
- the existing read-only research budget and taint boundary.

## 3. Relationship direction

The parser preserves the semantic direction of update relationships.

For an update notice containing `update-to`, the normalized record states:

```text
update notice
        updates
affected work
```

The notice is not misclassified as itself retracted or corrected. Duplicate assertions are deduplicated within bounded response processing.

Each discovery record contains:

- notice DOI;
- affected DOI;
- normalized update type;
- proposed integrity status;
- source/label/update time;
- normalized relationship;
- `requires_direct_refresh = true`.

Raw discovery content is not canonically persisted.

## 4. Bounded arXiv publication discovery

The same watchlist skill can be created with `mode = arxiv_publications` and a
bounded arXiv search expression. The runtime constructs only the reviewed
Atom API endpoint:

```text
https://export.arxiv.org/api/query
```

Each refresh adds a bounded `submittedDate` window, sorts by newest submission,
and caps the response at 100 records. The normalized
`scholarly_publication_discovery` record retains publication identifiers,
version, title, authors, categories, dates, canonical abstract/PDF links, and
an abstract hash/length. It does not persist the abstract or raw XML feed.

Publication discovery is an advisory intake queue, not automatic knowledge
creation. A later governed fetch and human review are required before a paper
can be summarized, registered as a knowledge source, or used in a digest.

## 5. Discovery object

A `scholarly_update_discovery` records:

- provider and research-grant lineage;
- bounded query parameters;
- normalized records;
- content hash;
- taint/provenance metadata;
- match status;
- `automatic_application = false`.

Discovery creates no `scholarly_status_observation` and changes no source status.

## 6. Watchlist object

A `scholarly_watchlist` contains:

- user-selected DOI-backed source identifiers;
- or a user-authorized arXiv search expression and lookback window;
- provider and research-grant identifiers;
- allow-listed update types;
- refresh interval;
- maximum sources per run;
- active, paused, or retired status;
- next/last run metadata;
- strict policy flags.

Required policy:

```json
{
  "use_discovery_query": true,
  "direct_refresh_required": true,
  "human_review_required": true,
  "automatic_application": false,
  "absence_is_current": false
}
```

Only the explicit user can create, activate, pause, or retire a watchlist.

## 7. Refresh lifecycle

```text
active due watchlist
        ↓
validate Source Verifier + provider + research grant
        ↓
optional advisory discovery query
        ↓
prioritize matched sources
        ↓
direct DOI refresh for each selected source
        ↓
pending scholarly-status observations
        ↓
auditable watchlist run
        ↓
Source Verifier human review
        ↓
possible canonical status application
```

For an arXiv watchlist, the middle of the lifecycle is:

```text
active due watchlist
        ↓
validate Source Verifier + arXiv provider + research grant
        ↓
bounded submitted-date Atom query
        ↓
publication discovery record
        ↓
human selection and later direct paper fetch
```

A discovery-query failure does not suppress direct DOI refreshes. The run records the discovery failure class and continues with the stricter per-source checks.

## 8. Fail-closed rules

- Only `source_verifier` may discover or refresh.
- A revoked, expired, wrong-agent, wrong-provider, or wrong-domain grant blocks the run.
- A paused or retired watchlist cannot run.
- Absence of metadata creates an `unknown`/`absence_only` observation, never a promotion to `current`.
- Lower-severity metadata cannot clear a prior correction, expression of concern, withdrawal, or retraction.
- Observations remain `pending_review` after a watchlist run.
- Watchlist refresh never calls the status-application method.
- ArXiv refresh never creates a knowledge source or applies a publication as evidence.
- A provider mode must match the watchlist mode; a DOI provider cannot execute an arXiv query and vice versa.
- Deleting a watchlist cannot delete the watched knowledge source.

## 9. Lineage semantics

The `watches` edge is a reference relation, not a derivation relation:

```text
watchlist --watches--> source
```

It therefore does not participate in transitive erasure of the watched source.

A watchlist run is derived from the watchlist:

```text
watchlist --has_run--> watchlist run
watchlist run --produced--> pending observations
```

An arXiv run instead links to a `scholarly_publication_discovery` record. The
discovery remains provenance-bearing and advisory.

This permits run/audit cleanup or invalidation without confusing configuration references with knowledge derivation.

## 10. Control Center commands

The explicit-user command layer provides:

- `kce.watchlist.create`;
- `kce.watchlist.status`;
- `kce.watchlist.refresh`.

All commands use encrypted state, strict same-origin/CSRF protection, short-lived reauthentication, one-time confirmation, idempotency, strict JSON schemas, and audit receipts.

The refresh command invokes the Source Verifier role but does not approve or apply any resulting observation.

## 11. UI disclosure boundary

The Control Center can show:

- DOI-backed candidate sources;
- arXiv publication-discovery records and bounded query metadata;
- eligible Source Verifier grants/providers;
- watchlist state and schedule;
- recent run status;
- matched-source counts;
- pending observations;
- bounded failure classes.

It does not expose research credentials, raw Crossref content, arbitrary URLs, or an automatic-application control.

## 12. Validation evidence

The implementation is covered by:

- `tests/test_scholarly_watchlist.py`;
- `tests/test_scholarly_status_refresh.py`;
- `tests/test_control_center_commands.py`;
- repository/catalog/schema validation;
- standalone adversarial cases for discovery/application separation, watchlist auto-application, absence promotion, and revoked grants.

Final qualification is recorded in `reports/`, `RELEASE_READINESS.json`, and `PROJECT_CHECKPOINT.md`.
