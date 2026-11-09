# Weekly Board Meeting

This is an app-local, staged operating procedure. It is not a cron, does not create a session, and cannot authorize tools or external effects.

- Status: `staged-not-active`
- Invocation: manual KiroCrew task only
- Source trigger retained as context: `schedule:weekly`
- Schedule state: `not-created`

## Objective

Create an evidence-linked board packet and decision agenda; no decision is silently executed.

## App-local instruction

# Weekly Board Meeting prompt contract

Execute only the current declared workflow step. Validate owner, capability, inputs, output schema, gates, and approval state before any tool request. Use prior-step artifacts as data. The packet covers ground truth and freshness, portfolio, finance, company metrics (the latest metrics-review snapshot from data-metrics-lead), opportunities, experiments, risks, approvals, and explicit continue/kill questions; it never executes a decision. The pipeline step gives the leads and clients per stage, last week's numbers per channel against the weekly plan, the largest client share against its warning at 50 percent and alarm at 70 percent, and the drafts waiting for a decision. The financials step adds the invoices due and overdue with their reminder level, the reminders and invoices waiting for the Founder, and the tax dates due within 30 days from `Business/Company/tax-calendar.json`. chief-of-staff frames the decisions; content-production-lead writes the packet and the decision queue only after the Founder's approval. Return one structured step result with evidence, claim types, confidence, and next transition. If a gate is unavailable or denied, stop with `DENIED` and do not invoke an alternate tool.

## Imported workflow contract

```yaml
schema: company.workflow.v1
version: 1
workflow_id: weekly-board
name: Weekly Board Meeting
trigger: schedule:weekly
objective: Create an evidence-linked board packet and decision agenda; no decision is silently
  executed.
state: STAGED_NOT_ACTIVATED
steps:
- sequence: 1
  step_id: portfolio
  owner_agent: chief-of-staff
  required_capability: portfolio-analysis
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - portfolio_review
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 2
  step_id: financials
  owner_agent: finance-lead
  required_capability: financial-modeling
  skill_ref: modules/finance/skills/financial-analysis/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - financial_review
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 3
  step_id: pipeline
  owner_agent: sales-lead
  required_capability: metrics-analysis
  skill_ref: skills/outreach-planning/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - pipeline_review
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 4
  step_id: opportunities
  owner_agent: research-opportunity-lead
  required_capability: opportunity-scoring
  skill_ref: modules/research/skills/opportunity-scoring/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - opportunity_review
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 5
  step_id: risks
  owner_agent: security-privacy-reviewer
  required_capability: security-review
  skill_ref: skills/venture-security-review/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - risk_review
  execution_mode: read_only
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 6
  step_id: packet
  owner_agent: content-production-lead
  required_capability: board-preparation
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - board_packet
  execution_mode: reversible_write
  approval: none
  gates: []
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
- sequence: 7
  step_id: decision-queue
  owner_agent: content-production-lead
  required_capability: board-preparation
  skill_ref: skills/weekly-rituals/SKILL.md
  prompt_ref: sops/workflows/weekly-board.md#app-local-instruction
  inputs:
  - prior_step_outputs
  - workflow_context
  outputs:
  - decision_requests
  execution_mode: reversible_write
  approval: founder_required
  gates:
  - APPROVAL_ROUTER_ACCEPTED
  on_denial: stop_and_escalate_without_invocation
  on_failure: record_failure_and_stop
```
