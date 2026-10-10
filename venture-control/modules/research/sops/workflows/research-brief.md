# Research Brief

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `task:research_request`
- Schedule state: `not-created`

## Objective

Answer a bounded research question with provenance, contradictions, and uncertainty.

## App-local instruction

# Research Brief prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: research-brief
name: Research Brief
trigger: task:research_request
objective: Answer a bounded research question with provenance, contradictions, and
  uncertainty.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: plan
  owner_agent: research-opportunity-lead
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/research-brief.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - research_plan
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: retrieve
  owner_agent: research-opportunity-lead
  required_capability: knowledge-retrieval
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/research-brief.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - evidence_set
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: optional-web
  owner_agent: research-opportunity-lead
  required_capability: browsing
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/research-brief.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - supplemental_evidence
  execution_mode: read_only
  approval: none
  gates:
  - P0_ACCEPTED
  - EGRESS_POLICY_ACTIVE
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: verify
  owner_agent: research-opportunity-lead
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/research-brief.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - verified_claims
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 5
  step_id: author
  owner_agent: knowledge-curator
  required_capability: artifact-authoring
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  template_ref: modules/research/templates/research/document.md
  prompt_ref: modules/research/sops/workflows/research-brief.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - research_brief
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
