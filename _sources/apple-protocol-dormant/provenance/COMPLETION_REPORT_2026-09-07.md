# Apple Protocol 1.2.1 completion and maintenance report

## Verified starting point

GitHub main already contained the complete v2.2 source integration through PR #5,
merge `a789cb4da3cd2030a7a91e7bdc9e694b6e20806f`. Earlier chat messages claiming that
integration or merge had not happened were incorrect. This revision improves that
actual merged system; it does not reimport an incomplete temporary transfer.

## Implemented repairs

| Area | Change |
|---|---|
| Prerequisite doctor | Required tools/dependencies fail explicitly; core/native profiles; read-only default; no pnpm dependency or automatic historical report mutation. |
| Supervised task handoff | Version-2 packets bind uncommitted owned source, repository instructions, profile, catalog and requirements; a separate verifier rejects stale, changed, wrong-root or expired packets. |
| Packet privacy | New output files are private and cannot overwrite prior records; no token, permission or execution grant is created. |
| Source-review consistency | Complete receipt and previous-state comparison under an exclusive canonical lock; stale concurrent writes fail, and projection interruption remains visible/recoverable. |
| JSON Schema | Modern Registry-based, bounded local-only references replace deprecated RefResolver; no automatic network reference retrieval. |
| Canonical file reads | Bounded regular-file reads reject links, growth and source changes during inspection. |
| Current status documentation | Historical standalone gaps no longer appear as unresolved current integration work; optional activation and customer-app/release obligations are classified separately. |
| Source maintenance | One additional official jsonschema reference is recorded in the canonical catalog and connected to the relevant skills. |

The library continues to have 34 primary skills, 97 specialist references, 32 roles,
90 Apple publication gates and 16 imported workflows. It now has 110 canonical
source records (93 in the generated app-kit view). These are inventory counts,
not claims that every source was newly reread in this maintenance pass.

## Verification process

The implementation added 31 parent regression cases, including failure paths.
Development checks passed 139 parent tests, 185 imported tests and seven installer
fixture tests. The local deprecated-schema warnings were eliminated; one warning
in the installed Starlette/AnyIO test-client dependency remains visible, not hidden.
The precommit artifact guard also caught a generated source-review lock; it was
removed from staging and covered by the root local-state ignore rule.
An initial documentation link escaped the nested module boundary; it was repaired
without weakening the link checker. Exact final results and code identities will
be appended after verification from a fresh export of the committed source.

## Deliverable boundaries

The source integration and engineering workflows are the deliverable. A passing
library does not complete FieldBrief's durable media/PDF/recovery or production
commerce, establish paying customers, activate live coding agents/company services,
or authorize signing, TestFlight or App Store submission. Optional hardware,
older-OS and hosted-CI activation remain separate product/environment decisions.
No independent human/agent approval is inferred from repeated implementer checks.

All repository changes in this continuation are confined to `apple-protocol-dormant/`.
Existing historical custody and verification receipts are preserved.

## Final committed-source verification

Code commit: `8a2807805ae3eebba20f176b6a0978a2b526d75a`. A clean export with a fresh virtual environment passed
**139 parent Python tests, 185 imported tests, seven installer tests, 16 TypeScript
tests, 20 existing Swift package tests and 37 imported domain tests**. Native
verification passed **49 FieldBrief iOS tests and three Atlas iOS tests**, with no
failures or skips. AtlasMac built unsigned. Native FieldBrief tests include its
domain tests; these counts must not be summed as unique tests.

The actual local API/browser passed nine scenarios without page errors. Pinned
XcodeBuildMCP 2.7.0 passed stdio initialization and read-only simulator discovery
with telemetry opted out and zero model calls. Both source freshness views passed
their declared intervals. A real CLI handoff smoke test accepted unchanged source
and rejected a later uncommitted change. The unset customer-app release candidate
was correctly rejected rather than confused with library readiness.

All 1370 tracked files and executable modes were compared with the committed
source after testing. Only expected generated historical report copies changed in
the disposable checkout; the canonical code remained unchanged. Two independently
built source ZIPs were byte-identical: `6636cbcf854fba38e0f6ae5b7743f96216911446f0b89b577f8383b95b55b280`.

[Machine-readable verification](COMPLETION_VERIFICATION_2026-09-07.json) includes
the source identity, results, limitations and local evidence hashes. The next
commit contains only these verification records; ordinary GitHub merge policy
and exact-head verification still apply. No hosted-CI or independent-review result
is fabricated. The requested integration/maintenance is complete within its stated
source-library scope; customer-app development and public release remain distinct.
