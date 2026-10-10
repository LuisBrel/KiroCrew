# Reviewed interfaces and design sources

## KiroCrew compatibility snapshot

Reviewed public `kirodotdev/KiroCrew` main commit:
`65b08d3f963cb5b81b5ea7c06047e4dca763c602` (17 September 2026).
This is a source review, not a running-host test.

- AppRoute and hook/module loading: `src/kiro_crew/apps/route_registry.py`, `module_loader.py`, `context.py`.
- Workflow routes and payloads: `src/kiro_crew/dashboard/handlers/workflows.py`.
- Workflow execution/status contracts: `docs/system-specs/modules/workflows.md`.
- Native folders/slots: `src/kiro_crew/dashboard/chat_folders.py`, `dashboard/routes/sessions.py`.
- Installed agent identity: `src/kiro_crew/agent_discovery.py`, `apps/bridges.py`.
- Host frontend: `website/src/app-sdk/index.ts`, `docs/app-kit/api-reference.md`.

Primary source base: https://github.com/kirodotdev/KiroCrew/tree/65b08d3f963cb5b81b5ea7c06047e4dca763c602

Important distinctions reflected in the implementation:

The Python `kirocrew-client` is documented as not published to PyPI. This app uses explicit HTTP contracts instead. App profile filenames are namespaced, but dispatch uses the declared agent name. App hooks are trusted in-process Python, not an app sandbox. SDK/frontend permission checks are not server-side identity. A finished workflow can lack an agent result; success requires a nonempty valid structured payload. The host can clamp timeouts and has its own usage accounting. Source compatibility is rechecked on the real host rather than inferred from `0.8.0` alone.

## Other primary references

- Crossref metadata REST API: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Quarto manuscript source/output model: https://quarto.org/docs/manuscripts/
- Docker resource constraints: https://docs.docker.com/engine/containers/resource_constraints/
- SQLite transactions: https://www.sqlite.org/lang_transaction.html
- Python SQLite backup API: https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup
- Original research-project landscape: `../research/REPOSITORY-CATALOG.md` and machine-readable `repository-review.json`.

External service behavior, licenses and submission policies can change. The research catalog is a dated review, not a continuously verified package registry. No upstream benchmark result is claimed to have been reproduced here.

Current custom-agent profile fields and default resource inheritance: https://kiro.dev/docs/custom-agents/configuration-reference/ (CLI 3.0 / IDE 1.0 reference, reviewed 17 September 2026). The shipped defensive permission rules require target-parser compatibility verification.

## Additional 0.3 primary sources

- UCI Iris identity, attribution and variant notes: https://archive.ics.uci.edu/dataset/53/iris
- cryptography AES-GCM: https://cryptography.io/en/latest/hazmat/primitives/aead/
- cryptography Scrypt: https://cryptography.io/en/latest/hazmat/primitives/key-derivation-functions/
- pypdf extraction limitations: https://pypdf.readthedocs.io/en/stable/user/extract-text.html
- IES/WWC learning practice guide: https://ies.ed.gov/ncee/wwc/PracticeGuide/1

The instructional modules are original writing, not copied textbooks. Evidence supporting general teaching techniques is not a validation of this application's learning outcomes. Library/API documentation is not a security certification. The bundled dataset was transported locally from installed scikit-learn, not claimed freshly fetched from UCI.

## 0.4 GUI sources

The pinned host API reference was reread for useAppApi, host-owned session identity, useAppInfo/active behavior, and ChatPanel/conversationOnly. See DESIGN_SYSTEM.md for WAI-ARIA/WCAG primary references used to guide dialogs, focus and target sizes. This does not represent live host compatibility or WCAG conformance.
