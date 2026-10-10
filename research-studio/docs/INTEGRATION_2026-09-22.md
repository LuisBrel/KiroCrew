# Research Studio 0.4.0 integration record — 2026-09-22

## Scope and provenance

`research-studio/` is a standalone KiroCrew App Kit candidate in
`nibelung-vault/kirocrew_apps`; it is not a Venture module or replacement. It was
imported from the owner-provided `Research-Studio-Consolidated-0.4.0.zip` after
validating its SHA-256 `b4b4174ec738bac2b8d3cb5e56bb4e7c2c8ed0660b10e227ba7fa382922c064b`,
size (3,077,781 bytes), safe single-root layout, CRCs, and all 222 payload hashes
recorded in the archive's `SHA256SUMS.json`. The archive contained 223 files.

## Current source compatibility review

The source manifest validates under KiroCrew Core `0.8.0` source at
`0905c6150b77bf8f7282bab7d3bb3bbfba2338db`. The package has the unique
`research-studio` ID, source-ESM UI entry (`ui/index.mjs`), and normal App Kit
route `/apps/research-studio`. The host supplies React and App SDK imports; this
package deliberately has no second React copy or npm/TypeScript build.

All seven declared agents remain no-tool and deny-by-default. This record makes
no installed or live-admission claim. Its in-process backend hooks are privileged
gateway code, so a repository-bound, per-app trusted-code grant and the normal
owner install/enable lifecycle are required before installation. Manifest
permissions and no-tool profiles are not an OS sandbox.

The current desktop gateway is a separately packaged `0.7.0` runtime. It cannot
host this candidate because the manifest requires Core `0.8.0`; the locally found
`0.8.0` disk image was rejected as stale, unsigned/ad-hoc, and without verified
provenance or rollback. No installation, trust grant, restart, model call,
network job, project-data migration, or native folder/session mutation occurred
for this import.

## Validation and repair

Initial isolated validation found three document-import failures on macOS/Python
3.13. `resource.setrlimit(RLIMIT_AS, ...)` can reject lowering the inherited
unlimited hard limit before parsing any document. The worker now treats only
`OSError` and `ValueError` from each optional OS resource limit independently as
a platform limitation; the existing parent wall-clock, byte limits, worker output
limits, strict filename/base64 validation, encrypted-PDF refusal, and a supported
CPU limit stay in force. Focused text/PDF/API regressions pass after the repair.

The final clean-source validation passed **322/322 tests**, including **53 local
browser cases**, with no failures, errors, or skips and 91% backend line
coverage. Browser cases ran against the local Chrome bundle through the package's
explicit HTTP bridge. They are lower-level local UI tests, not managed KiroCrew or
real-device acceptance. A deterministic private release archive passed `unzip -t`;
an independent fresh extraction passed manifest validation, the 223-file integrity
doctor, and the same 322/322 suite. The archive and its digest are private evidence,
not a published install artifact.

## Live acceptance prerequisites

Before live acceptance, obtain all of the following in order:

1. A signed, provenance-attested KiroCrew Core `0.8.0` package with a verified
   rollback artifact.
2. Coordinated owner approval for the controlled package replacement/restart.
3. A narrow owner-reviewed `research-studio` trusted-code grant for these exact
   reviewed backend hooks.
4. The supported App Kit install/enable flow, then actual host route,
   authenticated middleware, agent inventory, workflow cancellation, native
   Sessions/folders, and UI readback checks.

Until then this is a reviewed source candidate only, not an installed or admitted
Research Studio application.
