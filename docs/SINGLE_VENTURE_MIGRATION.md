# Single installable Venture package

## Decision and boundary

The only current Venture installer is `venture-control`, displayed as **Venture**.
Research and Finance are internal source modules under `venture-control/modules/`.
They are not dependency packages, additional required installs, extra sidebar
entries, or independently active app manifests. The existing name keeps Control's
native identity stable. AWS Operations remains the existing shared external
operator; this release neither duplicates it nor grants AWS actions.

Internal module directories are organizational boundaries, **not process sandboxes**.
The host's per-agent tool grants and native owner/private-memory checks remain the
security boundaries. App Kit's admitted in-process Python code has gateway-level
privilege; do not claim that splitting code into `modules/` creates isolation.

## Source conversion

The migration moves every tracked file from the former Research/Finance source
packages into the single package. Their old `app.json` files are retained as
`module-source-manifest.v0.json` solely for provenance. The two former
`venture-research/` and `venture-finance/` top-level source locations have since
been removed from the repository (owner decision, 2026-09-27); only
`venture-control/` remains as the single Venture folder, and the retired
pointers survive only in Git history. Existing research libraries, tests,
worker code and licences remain under `venture-control/modules/`. No deleted
Neural/AirMLX archive is retrieved, reconstructed or required.

The current display index is generated from the ONE manifest and exact declared
role bytes. The captured 46-role index remains historical and is not used for
current declared-role counts. Declared role counts are still not live agent counts.

## Existing installation: one-time owner lifecycle

A source conversion is not a native installed-data migration. Before enabling the
integrated package on an existing host, inspect the two old installed app
registrations through the native owner interface. Their source can be absent
while their native registrations/data still exist.

The following was the one-time procedure for the host recorded below and remains
the required precondition for any other host. It is not a direction to reinstall
or re-run the retirement on the recorded host.

1. Confirm the source conversion's recorded baseline and build/test results.
2. Inspect existing Research/Finance installed versions, grants, app-owned data,
   roles, jobs and current sessions. Do not reinstall/update those old packages.
3. If the old packages are disabled, have no active jobs and have no materialized
   conflicting specialist roles (the last reported 0.1.0 installation), update
   the existing Control installation once to this integrated release.
4. If old specialists are materialized, reconcile their admission through the
   supported host lifecycle first. Do not hand-delete specs or change native
   ownership records. Preserve per-agent approved tool restrictions rather than
   replacing them with a broad suite grant.
5. Read back the integrated roles against the current `app.json` (57 agents on
   2026-10-08: the conductor and 56 roles); confirm Research/Finance names resolve once
   from `venture-control`. Then retire the obsolete installed registrations using
   the supported keep-data owner operation only after its impact preview. Check
   that it cannot remove active sessions, grants or records. Nonempty private
   app-local data requires a reviewed exact data migration before removing the
   old registration; this patch does not copy private stores automatically.

If any old package contains unique runtime data, stop that retirement—not the
unrelated system. Keep it disabled until its exact migration is reviewed. Do not
claim one active install while the two old apps remain active, and do not erase
records just to make the app list look consolidated.

## Sessions root without duplication

The `/api/apps/venture-control/workspace` native-owner page obtains live folder
IDs. Select the existing `Venture` root as an **anchor**, and select any existing
matching department IDs. An anchor preserves `owner_app`, name, ordering,
visibility, explicit agent, project and tags. It does not adopt a user's folder
as app-owned. Existing chat membership is never edited by this transaction.

No `Venture -> Venture` mount is accepted. Other explicit mounts may be replayed,
and both a saved-plan replay and a fresh preview/apply are idempotent. A changed
snapshot requires another preview. Matching names demand explicit selection; they
are not authority to take a folder or create a duplicate.

The old root's default remains unchanged. **Control** is the explicit coordinator
folder for new chats. An anchor with another existing default is reported as
`existing-context-preserved`, not falsely reported as the desired specialist.
Changing a root's inherited default remains a separate owner action requiring a
review of every affected descendant/session; no priming workaround is used.

AWS's optional folder is omitted with a named missing-dependency result when the
canonical operator is not admitted. All Venture-owned departments can still be
set up from this one package. On the user's reported host AWS is already installed.

## Native dashboard records

### Verified host checkpoint — 2026-09-22

The supported native lifecycle has synced and enabled `venture-control` as
**Venture 0.7.0**. The live package renders after a normal dashboard reload, and
the installed UI bundle matched the reviewed source bundle at Sync time. This is
not evidence that the running gateway's source checkout is the same commit.

The native workspace setup applied one 14-node Venture hierarchy using exact
existing Venture, Control, Research and Finance anchors, then a fresh replay
preview returned zero changes. The transaction preserved history and permissions.
The root's inherited default was not changed. A later native Folder Settings
readback found Control inherited the empty root default; Control was explicitly
set to admitted `chief-of-staff`, and a new chat selected that agent. Because
the reused Research and Finance folders had blank defaults, their desired
specialists were set afterward through Core's supported Folder Settings UI and
read back in Sessions. No private store or `owner_app` value was edited.

The required impact review completed before a supported native **keep-data**
retirement of both obsolete registrations. The read-only review found no
Research/Finance references in the relevant native databases or Sessions
anchors, no legacy backend or job, no integrated-package dependency, and no
user-generated app-local data. The operation removed the two registrations and
their app-owned payloads while retaining each shipped `data/seed.json`; it did
not alter Venture Control, native folder ownership, private records, or the
running gateway. A private owner receipt records the bounded evidence and
operation; it is not source-controlled.

Consequently, `venture-research` and `venture-finance` are **retired native
registrations on this host**, not disabled apps pending review. Do not Sync or
reinstall them. Their global skill residuals were deliberately retained because
the keep-data uninstall does not own them; leave those residuals in place unless
a separate owner-approved retirement review covers them. The supported uninstall
reported success and its filesystem post-state was recorded; the receipt also
records that a sandbox restriction prevented an in-process registration readback,
so the owner-side app-list confirmation remains a separate check. Neither result
is evidence that another host has completed the same lifecycle. Folder routing
still does not prove specialist execution, tool grants, Artifact
or Knowledge access, or any AWS authority.

The single entry has Overview & agents, Research, Finance, Tasks & Artifacts and
Workspace setup tabs. Existing Control views remain within Overview. The current
roster includes the manifest's newer roles. Unscoped/contradictory team events are
refused and in-flight responses are invalidated on selection change or unmount.

The `records/` handlers admit the actual dashboard owner and delegate to the
existing native HTTP handler functions. They neither obtain internal credentials
nor instantiate a second task/artifact/Knowledge store. Their narrow request view
retains the actual caller/session claims. An incompatible native API is reported
as unavailable, not silently replaced by bundled records. Required host contracts
can be source-checked with `tools/verify_single_venture.py --core-root ...`.

Research lists native `venture:research` Artifacts and can read an owner-selected
existing slug without copying or tagging it. A displayed source selection reads
that exact native Knowledge source. Owner dashboard reads are NOT proof of agent
Knowledge access. Auto-ingestion settings are not changed.

Finance lists native `venture:finance` Artifacts. Its owner form validates explicit
forecast inputs, computes decimal cash flow, saves an input-hash-bound native JSON
Artifact, and reads it back before reporting success. Same-input retries reuse the
same Artifact. Derived values from saved scenarios are independently recomputed.
Forecasts, source assertions and commitments remain distinct. There is no bank
connector, payment, agent publication or autonomous spending.

Tasks are read only for an explicitly selected native lane. Tagged Artifacts and
lane filters are organizational selectors, not independent ACLs. Native host
permissions remain required. No new approval service, scheduler or task database
is created.

## Release and acceptance gates

Do not install an unbuilt candidate. The converter (since removed with its kit) removed the old Control bundle
so an unmatched source/bundle cannot pass as a new release. Rebuild with the pinned
`ui/package-lock.json` and existing esbuild toolchain, run applicable regressions,
verify the declared native contracts, then publish a reviewed PR and merge normally.

Local Python/aiohttp fixtures and JavaScript logic tests do not certify the
complete React build, actual gateway authorization, original full repository,
private-scope checks or installed operation. Record those separately.

After source publication and supported Sync/admission, verify the actual package
version, effective specialist instructions/tools, one Sessions root, preserved
history, native Artifact versions and fresh-session Knowledge retrieval. Keep the
Research agent's two approved read refs exact; keep its publication and automatic
ingestion disabled. Live installation, source publication and private-data migration
have separate outcomes; no simulation can complete the other gates.
