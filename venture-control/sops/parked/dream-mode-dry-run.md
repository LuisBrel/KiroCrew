# Dream Mode Dry Run

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `parked` (Venture 0.12.0): kept on file for later; it is not in `app.json`, not in any workflow catalog, and nothing routes to it.
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `schedule:nightly`
- Schedule state: `not-created`

## Objective

Run bounded analysis and proposals only; never produce irreversible effects.

## App-local instruction

# Dream Mode Dry Run prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: dream-mode-dry-run
name: Dream Mode Dry Run
trigger: schedule:nightly
objective: Run bounded analysis and proposals only; never produce irreversible effects.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: scan-local-state
  owner_agent: chief-of-staff
  required_capability: knowledge-retrieval
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/parked/dream-mode-dry-run.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - night_state
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: generate-proposals
  owner_agent: knowledge-curator
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: sops/parked/dream-mode-dry-run.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - proposal_set
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: stress-test
  owner_agent: finance-lead
  required_capability: financial-modeling
  skill_ref: modules/finance/skills/financial-analysis/SKILL.md
  prompt_ref: sops/parked/dream-mode-dry-run.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - stress_test
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: morning-report
  owner_agent: content-production-lead
  required_capability: artifact-authoring
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/parked/dream-mode-dry-run.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - dream_report
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
