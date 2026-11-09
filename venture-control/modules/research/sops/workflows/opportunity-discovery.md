# Opportunity Discovery

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `schedule:weekly_or_founder_request`
- Schedule state: `not-created`

## Objective

Produce evidence-backed, scored opportunity candidates without contact, spend, or publication.

## App-local instruction

# Opportunity Discovery prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: opportunity-discovery
name: Opportunity Discovery
trigger: schedule:weekly_or_founder_request
objective: Produce evidence-backed, scored opportunity candidates without contact,
  spend, or publication.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: frame-search
  owner_agent: research-opportunity-lead
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/opportunity-discovery.md#app-local-instruction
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
  step_id: search-local
  owner_agent: research-opportunity-lead
  required_capability: search
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/opportunity-discovery.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - local_evidence
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: browse-approved-sources
  owner_agent: research-opportunity-lead
  required_capability: browsing
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/opportunity-discovery.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - web_evidence
  execution_mode: read_only
  approval: none
  gates:
  - P0_ACCEPTED
  - EGRESS_POLICY_ACTIVE
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: synthesize
  owner_agent: knowledge-curator
  required_capability: research-synthesis
  skill_ref: modules/research/skills/opportunity-research/SKILL.md
  prompt_ref: modules/research/sops/workflows/opportunity-discovery.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - evidence_matrix
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 5
  step_id: score
  owner_agent: knowledge-curator
  required_capability: opportunity-scoring
  skill_ref: modules/research/skills/opportunity-scoring/SKILL.md
  prompt_ref: modules/research/sops/workflows/opportunity-discovery.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - opportunity_score
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 6
  step_id: handoff
  owner_agent: knowledge-curator
  required_capability: project-tracking
  skill_ref: skills/venture-workspace/SKILL.md
  prompt_ref: modules/research/sops/workflows/opportunity-discovery.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - candidate_record
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
