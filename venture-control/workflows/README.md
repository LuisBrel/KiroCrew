# Venture coordination through existing native workflows

The primary conversation is **Venture** or **Venture / Control**, with the existing
`chief-of-staff`. The dashboard is oversight. Keep native Tasks, native workflow
execution and native Artifacts; do not add another queue, dashboard or authority.

## Scope of this implementation

`coordination_plan.py` uses Core's documented META/workflow shape and only
`ctx.args`, synchronous `ctx.phase` and awaited `ctx.agent`. Its three stages are
coordinator classification, specialist plan and a different planning reviewer:

| Area | Lead | Separate reviewer |
|---|---|---|
| web-aws | engineering-platform-lead | security-privacy-reviewer |
| business | client-delivery-lead | product-manager |
| research | research-opportunity-lead | chief-of-staff |
| finance | finance-lead | policy-compliance-reviewer |

These are requested template identities, not proof of registered executors.
The coordinator reviewing research did not author that specialist's plan.
This procedure plans and critiques; it does not implement, deploy or approve.

## Both native input forms are supported

Existing structured callers pass exactly request_id, objective, repository,
candidate_sha, working_mode and constraints. A saved native command can now pass
Core's `{input: text}` wrapper with this deterministic format:

```text
venture-plan-v1
request_id: owner-selected-correlation
repository: owner/repository
candidate_sha: 0123456789abcdef0123456789abcdef01234567
working_mode: build-with-me
constraint: No deployment or external communication.
---
Describe the bounded objective here, including its relevant failure cases.
```

This is a syntax example, not a real repository/revision or approval. The four
scope headers appear once each. Zero to twelve `constraint:` headers may follow.
The first standalone `---` separates the header from the literal objective.
Additional delimiters or header-looking text in the objective remain task data.
Modes are teach-me, build-with-me and execute-and-report. Windows CRLF and outer
blank lines are accepted; ambiguous/duplicate headers and invalid values are not.

The coordinator should perform serialization for the user, not demand repeated
manual form entry. Reuse actual verified current context and owner-provided scope;
ask only for missing details. Do not let a model invent a commit, repository,
capability, account or approval to make intake succeed.

A plain request such as “build a website” returns `needs-owner-input` with the
missing fields and no agent call. Invalid headers return `blocked-invalid-intake`.
Complete wrapped requests pass the same validator and execute the same planning
stages as structured arguments. No eval, JSON parser clone, imports, persistence,
new context port, model-based extraction or extra execution system is added.

Bounds: 16,000 input characters; four exact scope fields; at most 18 header lines;
6,000 objective characters; 12 constraints of 1,000 characters; the existing
combined request/plan budgets remain. Native schema re-asks can add provider turns,
so three ctx.agent calls are not a financial cap. Configure finite host budgets.

## Admission, evidence and artifacts

The host must verify actual role registration, caller/private scope, effective
tools/models and approved budgets. Planning-only prose is not a tool sandbox.
This file grants no tools and never enables a whole Core server to repair missing
access. A model reply is data, not permission. Unknown scope and invalid outputs
stop explicitly. Cancellation and host errors propagate without an autonomous
retry. The coordinator can still discuss a plan when dispatch is unavailable,
but must not claim that specialists ran.

Results contain an artifact proposal, not a saved artifact: no invented slug,
version, receipt or task ID. Review/redact it and use the permitted native artifact
save/update/get/version path, retaining actual returned identities and readback.
Never move private output into a global store to bypass a refusal. Request IDs are
correlation labels only. Source code remains canonical in Git.

## Reproducible verification

Use the exact reviewed Core source, not a substitute validator:

```bash
python venture-control/maintenance/verify_coordination_source.py \
  --core-root "${KIROCREW_REPO:?set the reviewed Core source root}"
KIROCREW_TEST_ROOT="${KIROCREW_REPO:?set the reviewed Core source root}" \
  python -m pytest -q venture-control/tests/test_coordination_plan.py \
  venture-control/tests/test_native_coordination_source.py \
  venture-control/tests/test_chat_intake.py \
  venture-control/tests/test_cross_platform_roles.py
```

The reviewed Core validator blob is 72202c203bf239bca07fcda63780927293703a74 from
Core revision 09f5f0d2f71378ff4c2f2c72b957f8303d2a36f0. It accepted this updated
workflow and its context surface. The full affected Python selection passed
175 tests on 2026-09-19, including the unchanged original workflow suite and the
updated saved-command regression. Models and host calls were deterministic test
doubles; the hash-matched Core file was a source snapshot, not a live installation.
The chat-intake suite also ran under the exact native SAFE_BUILTINS.

These checks do not certify live identity, delegation, privacy isolation, actual
TaskRunner/Artifact operations or production delivery. Saving the source under a
native command still requires owner-supported registration and an admitted host.
