# Sales Pipeline

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `task:approved_offer_work`
- Schedule state: `not-created`

## Objective

Prepare offer and outreach artifacts; communication and commitments remain Founder-controlled.

## App-local instruction

# Sales Pipeline prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: sales-pipeline
name: Sales Pipeline
trigger: task:approved_offer_work
objective: Prepare offer and outreach artifacts; communication and commitments remain
  Founder-controlled.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: offer-analysis
  owner_agent: research-opportunity-lead
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: sops/workflows/sales-pipeline.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - offer_evidence
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: economics
  owner_agent: sales-lead
  required_capability: financial-modeling
  skill_ref: modules/finance/skills/financial-analysis/SKILL.md
  template_ref: templates/business/pricing-scenarios.json
  prompt_ref: sops/workflows/sales-pipeline.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - unit_economics
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: offer-draft
  owner_agent: content-production-lead
  required_capability: artifact-authoring
  skill_ref: skills/content-production/SKILL.md
  template_ref: templates/business/offer-proposal.json
  prompt_ref: sops/workflows/sales-pipeline.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - offer_draft
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: outreach-plan
  owner_agent: sales-lead
  required_capability: distribution-planning
  skill_ref: skills/distribution-planning/SKILL.md
  prompt_ref: sops/workflows/sales-pipeline.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - outreach_plan
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 5
  step_id: communication-request
  owner_agent: sales-lead
  required_capability: external-communication
  skill_ref: skills/distribution-planning/SKILL.md
  prompt_ref: sops/workflows/sales-pipeline.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - communication_receipt
  execution_mode: irreversible
  approval: founder_required
  gates:
  - P0_ACCEPTED
  - APPROVAL_ROUTER_ACCEPTED
  - COMMUNICATION_CREDENTIALS_BROKERED
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 6
  step_id: commitment-request
  owner_agent: finance-lead
  required_capability: financial-commitment
  skill_ref: modules/finance/skills/financial-analysis/SKILL.md
  prompt_ref: sops/workflows/sales-pipeline.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - commitment_receipt
  execution_mode: irreversible
  approval: founder_required
  gates:
  - P0_ACCEPTED
  - FOUNDER_AUTHENTICATED
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
