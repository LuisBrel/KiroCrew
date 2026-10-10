# Apple Protocol operating boundary

`apple-protocol-dormant/` is the sole editable Apple engineering source tree, relocated
here on 2026-09-27 from `nibelung-vault/agents`. Keep source personas, skills,
control-plane code, and integration generators here.

Nested under `apple-engineering-control/` on 2026-09-30 so the kit and the app
generated from it share one folder. The app package remains the only installable
surface; this directory is still source only.
Moved out of the app to `kirocrew_apps/_sources/apple-protocol-dormant/` on
2026-10-08, outside every app root, so no app install copies it;
`apple-engineering-control/tools/library_seal.py` still reads it from there.

- **Dormant by default.** Nothing in this directory is installed, enabled,
  registered or applied to a host. Do not add an `app.json` at this root, do not
  install this directory as a KiroCrew app, and do not run the team-profile
  applier from here without a separate explicit request.
- Do not create a second Apple engineering source tree. The legacy bundle box
  previously retained as custody was retired on 2026-09-27; those bundles are
  regenerable with `kit/scripts/create_git_bundles.py`, so do not restore, vendor
  or mirror a stale copy.
- Do not copy model weights, runtime state, credentials, raw responses, or
  generated build output into this package.
- `integration/` was the staged company-layer bridge; it was retired on 2026-09-14
  (destination `_STUDIO/company-layer` retired 2026-09-08). Do not recreate it or a
  second bridge.
- Preserve `provenance/` and validation receipts; do not rewrite them to hide a
  failed or unavailable check.

The canonical layout is documented in `CANONICAL_LAYOUT.md`.
