# LinkedIn Publishing

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `task:approved_post_brief`
- Schedule state: `not-created`

## Objective

Draft and review a LinkedIn post; external publication remains Founder-approved.

## App-local instruction

# LinkedIn Publishing prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: linkedin-publishing
name: LinkedIn Publishing
trigger: task:approved_post_brief
objective: Draft and review a LinkedIn post; external publication remains Founder-approved.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: research
  owner_agent: research-opportunity-lead
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: sops/workflows/linkedin-publishing.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - evidence_packet
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: draft
  owner_agent: content-production-lead
  required_capability: content-drafting
  skill_ref: skills/content-production/SKILL.md
  prompt_ref: sops/workflows/linkedin-publishing.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - post_draft
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: quality-gate
  owner_agent: growth-marketing-lead
  required_capability: distribution-planning
  skill_ref: skills/distribution-planning/SKILL.md
  prompt_ref: sops/workflows/linkedin-publishing.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - reviewed_post
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: publish-request
  owner_agent: growth-marketing-lead
  required_capability: external-publish
  skill_ref: skills/distribution-planning/SKILL.md
  prompt_ref: sops/workflows/linkedin-publishing.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - publication_receipt
  execution_mode: irreversible
  approval: founder_required
  gates:
  - P0_ACCEPTED
  - APPROVAL_ROUTER_ACCEPTED
  - PUBLISHING_CREDENTIALS_BROKERED
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
