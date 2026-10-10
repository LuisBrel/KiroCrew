# create_scholarly_watchlist

- **Status:** implemented

Create a user-authorized scholarly watchlist. The existing skill supports two
governed modes:

- `doi_status`: watch canonical knowledge sources that have valid DOIs;
- `arxiv_publications`: scan bounded, user-specified arXiv search expressions
  for newly submitted publication metadata.

- **Action level:** A3
- **Explicit user authorization:** required
- **Required grant:** active Source Verifier research grant for the configured provider and its exact provider domain (`api.crossref.org` or `export.arxiv.org`)
- **Policy:** direct refresh required; human review required; no automatic application; absence is not current
- **arXiv output:** provenance-linked publication discovery only; paper text is not persisted and no knowledge source is created automatically
- **Forbidden:** sealed sources, non-DOI sources in `doi_status`, arbitrary URLs, and implicit network activation