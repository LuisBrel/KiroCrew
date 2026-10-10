# Review changes independently of implementation


**Load:** `evidence-traceability`, `qa-testing`, `apple-security-review`, topic skills.

Assign a different agent/session or human where practical; otherwise label review as self-review and keep the independent-review gate open. A new persona in the same response is not evidence of independent execution.

1. Read acceptance criteria and previous failures before the implementation summary. Inspect the diff, not only the final files. Confirm allowed paths and no unrelated changes.
2. Check the skill/gate/source mappings for new dependencies, permissions, account or business-model changes. Add triggered conditional requirements rather than silently marking them N/A.
3. Rerun risk-relevant tests on the exact candidate revision and inspect counts/logs. Validate native behavior for UI/storage/StoreKit changes; portable tests alone are insufficient.
4. Review failure and recovery paths, accessibility, localization, concurrency, cancellation, logs/secrets and irreversible operations. A green happy-path screenshot cannot override failed recovery tests.
5. Confirm evidence file hashes, build/commit, toolchain, dates and data provenance. Do not attest to a test that the reviewer did not see or run.
6. Classify findings by severity and concrete reproduction. Any data-loss, security, purchase or compliance blocker prevents acceptance; minor cosmetic issues need explicit disposition.
7. Record decision, remaining risks and exact revision with `templates/REVIEW_RECORD.example.json`. Link actual attachments. A new source/code change invalidates affected evidence and requires rerun, not merely editing the timestamp.

**Output:** independent findings and signed-in-process reviewer identity (local records are not cryptographic identity verification). **Stop:** fabricated evidence, unexplained skipped tests or code changes after the checks. Merging remains governed by repository permissions and owner instruction.
