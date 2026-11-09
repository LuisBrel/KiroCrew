# Daily Operations Brief

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `schedule:daily`
- Schedule state: `not-created`

## Objective

Turn current local records, the pipeline tasks due today and the drafts waiting for the Founder into a Founder-facing plan without taking external action.

## App-local instruction

# Daily Operations Brief prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. The pipeline step lists today's tasks and follow-ups from `Business/Pipeline/` and the client folders, the drafts waiting for the person, and the lead deletion dates due this week; the brief puts them first. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: daily-operations
name: Daily Operations Brief
trigger: schedule:daily
objective: Turn current local records, the pipeline tasks due today and the drafts waiting for
  the Founder into a Founder-facing plan without taking external action.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: collect-status
  owner_agent: chief-of-staff
  required_capability: knowledge-retrieval
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/workflows/daily-operations.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - status_packet
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: pipeline-tasks
  owner_agent: sales-lead
  required_capability: knowledge-retrieval
  skill_ref: skills/outreach-planning/SKILL.md
  prompt_ref: sops/workflows/daily-operations.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - pipeline_tasks_due
  - drafts_waiting
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: identify-blockers
  owner_agent: chief-of-staff
  required_capability: decision-analysis
  skill_ref: skills/goal-decomposition/SKILL.md
  prompt_ref: sops/workflows/daily-operations.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - blocker_register
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: prepare-brief
  owner_agent: content-production-lead
  required_capability: artifact-authoring
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/workflows/daily-operations.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - morning_brief
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
