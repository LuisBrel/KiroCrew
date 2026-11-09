# YouTube Production

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `parked` (Venture 0.12.0): kept on file for later; it is not in `app.json`, not in any workflow catalog, and nothing routes to it.
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `task:approved_content_brief`
- Schedule state: `not-created`

## Objective

Create a complete YouTube production package; publication is a separate Founder-approved step.

## App-local instruction

# YouTube Production prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: youtube-production
name: YouTube Production
trigger: task:approved_content_brief
objective: Create a complete YouTube production package; publication is a separate
  Founder-approved step.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: research
  owner_agent: research-opportunity-lead
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: sops/parked/youtube-production.md#app-local-instruction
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
  step_id: outline
  owner_agent: content-production-lead
  required_capability: content-drafting
  skill_ref: skills/content-production/SKILL.md
  prompt_ref: sops/parked/youtube-production.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - video_outline
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: script
  owner_agent: content-production-lead
  required_capability: content-drafting
  skill_ref: skills/content-production/SKILL.md
  prompt_ref: sops/parked/youtube-production.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - script_draft
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: production-packet
  owner_agent: content-production-lead
  required_capability: artifact-authoring
  skill_ref: skills/content-production/SKILL.md
  prompt_ref: sops/parked/youtube-production.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - production_packet
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 5
  step_id: distribution-plan
  owner_agent: content-production-lead
  required_capability: distribution-planning
  skill_ref: skills/outreach-planning/SKILL.md
  prompt_ref: sops/parked/youtube-production.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - distribution_plan
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 6
  step_id: publish-request
  owner_agent: growth-marketing-lead
  required_capability: external-publish
  skill_ref: skills/outreach-planning/SKILL.md
  prompt_ref: sops/parked/youtube-production.md#app-local-instruction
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
