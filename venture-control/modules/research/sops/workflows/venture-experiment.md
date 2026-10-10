# Venture Experiment

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `task:approved_experiment`
- Schedule state: `not-created`

## Objective

Run a bounded reversible experiment with measurable success and stop criteria.

## App-local instruction

# Venture Experiment prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: venture-experiment
name: Venture Experiment
trigger: task:approved_experiment
objective: Run a bounded reversible experiment with measurable success and stop criteria.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: define-hypothesis
  owner_agent: knowledge-curator
  required_capability: opportunity-scoring
  skill_ref: modules/research/skills/opportunity-scoring/SKILL.md
  template_ref: modules/research/templates/research/metrics-contract.json
  prompt_ref: modules/research/sops/workflows/venture-experiment.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - experiment_spec
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: cost-model
  owner_agent: finance-lead
  required_capability: financial-modeling
  skill_ref: modules/finance/skills/financial-analysis/SKILL.md
  prompt_ref: modules/research/sops/workflows/venture-experiment.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - cost_ceiling
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: implementation-plan
  owner_agent: engineering-platform-lead
  required_capability: coding
  skill_ref: skills/software-delivery/SKILL.md
  prompt_ref: modules/research/sops/workflows/venture-experiment.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - implementation_candidate
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: review
  owner_agent: engineering-platform-lead
  required_capability: security-review
  skill_ref: skills/venture-security-review/SKILL.md
  prompt_ref: modules/research/sops/workflows/venture-experiment.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - review_findings
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 5
  step_id: record
  owner_agent: knowledge-curator
  required_capability: project-tracking
  skill_ref: skills/venture-workspace/SKILL.md
  prompt_ref: modules/research/sops/workflows/venture-experiment.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - experiment_record
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
