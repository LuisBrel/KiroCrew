# Bootstrap and root contract

A new app can use this kit as its repository root. An existing app keeps its own root and code; the kit is attached at `.apple-kit`. Canonical kit paths always resolve relative to KIT_ROOT. Build and git paths resolve relative to the selected REPO_ROOT. Record both in local target configuration and task receipts.

`bootstrap_repo.py` defaults to preview. `new` refuses a nonempty target. `attach` refuses an existing `.apple-kit` and never replaces root AGENTS.md. It copies reviewed kit material, installs conflict-checked skill links, and creates `APPLE_KIT_BOOTSTRAP.md` when the owner must merge existing steering. No GitHub repository is created, cloned, pushed or changed remotely.

The optional repository URL is only a pointer; the local folder is the execution target. Compare the actual `origin` URL locally without printing embedded credentials. Repository-supplied scripts are untrusted until reviewed. Inspection does not imply permission to build. For remote cloning, have the owner select the exact repository and authenticate through their existing Git tooling, then attach to the local clone.

An attached kit preserves FieldBrief as a proposed project, not a mandate to rewrite an unrelated app. Record a product-override ADR before applying its V1 requirements to another product. Copy the selected product specification once; keep the underlying Apple/security rules shared.
