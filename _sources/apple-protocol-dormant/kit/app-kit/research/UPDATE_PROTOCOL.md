# Sources and update workflow

## What is authoritative
`research/sources.json` is the sole source registry. Each source has a stable ID, canonical URL, verification depth, origin, last semantic review, review interval and optional effective date. Read the source relevant to the actual platform, territory and feature. A future requirement and a currently effective rule are not interchangeable.

The seven requested areas are mapped in `compliance/user-requirements.json`. Each concrete gate has skill ownership, source IDs, applicability and evidence. Generated source/requirement tables are views, not separate databases.

## Two separate clocks
`last_retrieved_at`/observations record whether bytes could be fetched. `last_semantic_review` records whether someone actually read and interpreted the relevant rule. A 200 response, unchanged hash, crawl date, template or fresh download never renews semantic review automatically. Pages can move, render only JavaScript, vary by locale or change navigation without changing policy.

Use `python3 scripts/check_sources.py` to report review age without network access. Use `--fetch` only when authorized to make public HTTPS requests; optionally restrict `--ids A01,A02,A03`. No account cookies or credentials are sent. Results go to `.local/source-observations.json`, not the source registry. A hash is a change signal, not policy interpretation.

## Manual update loop
1. Open official current source and relevant section; record what it says, platform/territory, publication/effective date when stated, and retrieval limitation.
2. Compare against the current requirement. Classify `no_material_change`, `policy_change`, `api_change`, `tool_change` or `unresolved`.
3. Use `templates/SOURCE_REVIEW.md`. Update the registry date only after semantic review, and note the reviewer/decision reference. Do not fabricate a date for an undated rule.
4. Map impacted gate IDs, skills, workflows, code, config, disclosure pages and tests. Invalidate affected release evidence and open a task.
5. For dependencies/tools, review release notes/licenses/macros; change an exact pin in a reviewed diff. Do not follow `@latest` in an unattended build.
6. Run catalog generation/verification, affected tests and independent review. Record unresolved contradictions as blockers.

## Cadence is a proposal, not a running service
Mutable Apple policy and tool release pages: recheck during relevant work, at least weekly during active release preparation, and for every release candidate. Framework APIs: recheck before changing their integration. Client skill-discovery docs: recheck on client upgrades. Before submission, `source_review` must bind the candidate build/commit to a recent complete review of every source used by applicable gates. The supplied CI workflow is manual only; scheduling requires owner setup.

Historical market material remains a dated hypothesis. Re-running a source checker does not validate revenue, competitor defects, interviews or product-market fit.

## v2.1 observation and explicit review

The observer accepts bounded official HTML, Markdown, text and JSON endpoints. An explicit `fetch_url` is recorded separately from canonical URL. JavaScript/challenge shells are rejected even when navigation makes the response large. Redirects remain HTTPS and allowlisted; neither DNS nor TLS errors justify disabling verification. A requested failed/thin fetch returns nonzero. `--strict` also blocks new/changed/unreviewed sources.

After reading the actual source content and assessing affected requirements, preview:

```sh
python3 scripts/review_source.py --source-id A02 --observation .local/source-observations.json --reviewer "Actual reviewer" --summary "Describe the specific reviewed rule, effective date and impact."
```

Use `--apply` only to record a completed review. It requires a matching recent observation with normalization version 2, creates a review record, updates the hash/date and uses a lock to avoid concurrent registry writes. It does not close gates, modify policies or authenticate the reviewer's identity. Regenerate the catalog and revalidate affected code after approval. If a lock survives a crash, inspect active processes and the record before manual recovery; never delete another reviewer's lock automatically.

Browser research in this revision does not supply a comparable standalone-fetch hash. External HTTPS baselines remain unresolved because this execution host could not resolve public hosts. The updater's local HTTP cycle is a transport/mechanism test only. Retained unavailable API references are supplemented with readable official WWDC sources where useful, but are not relabeled as fully read current API documentation.

## v2.2 structured Apple sources
For a verified DocC JSON endpoint, use an explicit `fetch_url` and `content_profile: apple_docc_v1`. This profile retains article body, abstract, API availability/declarations, variants and relevant reference summaries while excluding legal/menu assets. Its code-string whitespace is preserved. Failed/short/unexpected content stays a failure. A baseline from another profile is not comparable and requires fresh review.

The registered profile and observed profile must match in `review_source.py`; an explicit reviewer still reads the relevant source and records the effect on code and requirements. Neither observation nor a web-page read alone provides an executed API test. Semantic review dates are UTC dates; the package's release label is Europe/Madrid. No guessed endpoint should be automatically marked read or installed as trusted guidance.
