---
name: diagnosing-bugs
description: "Reproduce and diagnose defects or performance regressions; bounded static analysis when the runtime is unavailable."
---

# Diagnosis

Use the accepted scope and `implement` delivery contract. Read relevant code,
prior evidence and changes without modifying unrelated work. Read `GLOSSARY.md`
(if it exists) for a clear model of the relevant modules, and check ADRs in the
area you touch. If only a legacy `CONTEXT.md` exists, read it as the glossary and propose renaming it to `GLOSSARY.md`; never keep both.

## Reproduction available

Build a small pass/fail signal for the exact symptom. Capture the failing run,
minimize the reproduction, and rank falsifiable causes. Probe one distinguishing
condition at a time. For performance, measure a stable baseline before changing
code. Apply the scoped fix, add a regression fixture and rerun the original case.
Remove temporary instrumentation and retain only necessary evidence.

## Static mode

When execution is unavailable, inspect the data/control path, validate against
contracts and classify findings as confirmed-by-inspection, hypothesis, or blocked.
Bound investigation to the requested files/defect class. State the exact missing
runtime evidence and supply a runnable reproduction/test where possible. Do not
claim the bug was reproduced, fixed in production, or absent because a test could
not run. Static findings can still justify a scoped repair with explicit limits.

Redact secrets in logs and traces. Production probes, traffic, instrumentation
and external publication need specific authorization. Existing HITL templates
are optional; never force manual steps the available tools can perform safely.
