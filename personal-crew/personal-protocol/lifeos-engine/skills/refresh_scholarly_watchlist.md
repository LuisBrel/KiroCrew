# refresh_scholarly_watchlist

- **Status:** implemented

Refresh a due or explicitly forced scholarly watchlist under the Source Verifier identity.

- **Action level:** A2
- **Authorized role:** Source Verifier
- **Process:** DOI mode performs optional update discovery followed by direct DOI refresh; arXiv mode performs a bounded Atom publication scan over the configured query and submission-date window
- **Output:** pending DOI observations or provenance-linked arXiv publication discovery records, plus an auditable run record
- **ArXiv safety:** abstract text is hashed and bounded metadata is retained; raw feed content is not persisted, and papers are not automatically imported, summarized, or applied as knowledge
- **Forbidden:** automatic observation application, source-status clearing from absence, or capability changes