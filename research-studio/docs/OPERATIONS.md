# Operations and data lifecycle — 0.5.1

## Homes and runtime

KiroCrew hooks use `RESEARCH_STUDIO_HOME` when explicitly set; otherwise `$KIROCREW_HOME/research-studio-data` (crew default `~/.kiro/crew`). Standalone accepts `--home`, defaulting to `~/.local/share/research-studio`. Application code and data must remain separate. One controller owns a home; do not run two versions concurrently. PROJECT.md and steering files are readable companions, not authoritative approval records.

The standalone server uses `RS_LOCAL_TOKEN` only when explicitly provided; otherwise it generates an ephemeral private token. Model integration requires an explicit `RS_GATEWAY_URL` (loopback origin) plus a credential in the process: `RS_GATEWAY_COOKIE` with a dashboard session's `mc_token_5476=…` value, or `RS_GATEWAY_TOKEN` as a bearer where the host accepts one. The host's dashboard API authenticates the cookie — the same token the CLI prints is refused with 403 as a bearer on every route probed — so a bearer alone reaches nothing. Do not save either value in projects, shell history or archives. Hosted requests delegate existing owner authentication in memory. Native folders/sessions are created only through the explicit binder, never by editing global host JSON.

## Backup before opening an old home

Stop Research Studio and external editors; resolve active/uncertain work. From the new or existing release directory:

```sh
python tools/data.py backup --home /absolute/current-home --output /absolute/private-backup.zip
```

The 0.3 tool reads schema 1 and2 without upgrading the source. It takes the advisory controller lock, verifies SQLite/audit integrity and makes a consistent database copy. Keep a genuine pre-migration archive for rollback. Limits:10,000 workspace files,200 MB each,2 GB total; workspace roots/entries cannot be symlinks. Linked external data need separate backups. Existing output paths are never overwritten.

Optional authenticated encryption requires the reviewed cryptography dependency:

```sh
python tools/data.py backup --home /absolute/current-home --output /absolute/private-backup.rsb --encrypted
python tools/data.py restore --archive /absolute/private-backup.rsb --home /absolute/new-home --encrypted
```

A 12–1024 character passphrase is prompted twice when creating a backup. Keep it in your password manager; there is no recovery key. Encrypted plaintext-payload limit128 MiB. Temporary plaintext files are removed on success/error, but that is not secure-media erasure. Wrong passwords, tampering, truncation and extra bytes refuse; no plaintext fallback. Normal source data remain unencrypted.

Plain restore uses `restore --archive ... --home ...` without `--encrypted`. Only a NEW home is accepted. It checks member paths/types/sizes/hashes, validates SQLite, remaps workspaces, clears native bindings and promoted prompts, invalidates approvals, preserves historical practice and interrupts any old active/paused work. No remote operation is reattached or replayed. Configure the new home explicitly after reviewing its data; do not delete the old home prematurely.

## Upgrade and rollback

Retain the old release ZIP and a pre-upgrade backup. Disable the app; extract0.3 separately; run doctor/installer preview; use `--allow-existing` only after review. The first 0.3 open migrates schema 1 to2 under the controller lock. Old active prompt promotions used weaker evaluation, and the teaching content changed: historical gates/prompts remain in an upgrade-review record but current authority is reset for re-review. This is deliberate, not loss of historical answers.

Never downgrade a schema 2 database in place. To return to 0.2, restore the untouched schema 1 backup into a separate directory using the old compatible tool, review its state and point that version at it. A backup created after migration is not a pre-upgrade rollback copy. Future schema versions are refused by 0.3.

## Archive, continue and delete

The Data & recovery view exposes archive/restore, retention preview and an erasure preview. Archive freezes normal mutation. Restore makes the existing record usable again without replaying jobs. Retention preview lists old archived projects for your decision; it does not run deletion timers.

Erasure requires no active/unresolved jobs, archived state, a current database revision, an unchanged workspace inventory and the exact project title. Files move to a staging directory, database content is deleted transactionally, and staged files are removed. After an interruption, stop the controller and run:

```sh
python tools/data.py recover-erasure --home /absolute/home
```

An uncommitted file move is restored; a committed deletion's remaining staged files are cleaned. Do not manually merge staged files into another project. A quarantined conflict must be inspected before use.

Unknown old response receipts can prevent safe attribution and erasure. After backup and review, while stopped:

```sh
python tools/data.py retire-legacy-receipts --home /absolute/home --confirm
```

This discards only unattributed legacy response bodies while retaining non-replayable keys. It does not reconstruct an unknown outcome or silently retry work.

Deletion does not erase native sessions, cloud-provider logs, exports, backups, source datasets elsewhere or filesystem snapshots. Manage those independently with the appropriate access and retention controls.

## Project export and historical adoption

Research exports include selected records, manuscript HTML/Markdown/QMD, bibliography and reproducible fixed experiments. They are not automatically public-safe; inspect sensitive content and third-party rights. Private exports also contain learner/model/history records and an inert JSON snapshot. UI JSON import remains bounded (about1.8 MB client,2 MB route,1000 records); use full backup/restore for larger histories.

Archive import creates a new inert project. The adoption dialog can re-link up to200 selected research records after review. Include their source/claim dependencies; a missing dependency rolls back the whole adoption. Sources require new inspection; historical runs are observations, not new executions. Approvals, promoted prompts and learning authority are never adopted.

## Pausing and unresolved work

Pause waits for a completed action boundary. Cancel asks the execution owner to stop and attempts to confirm. Unknown launch/stop status becomes interrupted. Both new starts and resumption are blocked until the uncertainty is resolved. The Resolve action is your attestation after inspecting native workflow/container state; closing the browser proves nothing. Expired delegated credentials block further calls rather than broadening access.

## Maintenance and limits

Record pages use keyset cursors and a project revision; if the project changes, restart pagination. UI summaries omit large document/job/run bodies; fetch exact records on demand. Full exports, portfolios and some internal operations still scan retained history. Large-corpus sustained performance, Windows/macOS behavior, optional Docker and Quarto paths and live dependency advisories require target validation. Do not bulk-upgrade the gateway's environment or automatically install every repository in the research catalog.
