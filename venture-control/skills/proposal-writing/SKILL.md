---
name: proposal-writing
description: "Turn a client's problem into a proposal the person can send: the problem in the client's words, the clarifying questions, likely causes, the software engineering estimate, three options, the proposal's fields, the checks, the language rule and where each version is kept; nothing is sent by an agent."
version: 1.0.0
owner_agent: sales-lead
required_capabilities:
- artifact-authoring
- content-drafting
- knowledge-retrieval
activation_state: ACTIVE
---

# Proposal writing

From a client's problem to a proposal the person can send. The proposal SOP (`sops/workflows/proposal.md`) runs the
steps; the discovery-call SOP comes first when the problem needs a call.

## The path

1. **The problem**, as the client describes it, in the client's words.
2. **The questions** that clarify it, asked in the discovery call or sent in writing. A question without an answer
   stays open in the proposal's assumptions.
3. **Likely causes** (product-lead), each marked as a guess until the client confirms it.
4. **The effort estimate** from software engineering: `swe/estimate.md` in the project folder, through the
   hand-off packet (swe-handoff). Software engineering never prices. Without a software engineering project, the
   person's own estimate, marked as such.
5. **Three options**: good, better, best. Each solves the problem at a different depth and says what it leaves out.
6. **The proposal** (below).
7. **The checks**: finance-lead checks each price against the cost floor (offer-design), legal-contracts-reviewer
   the terms (contracts-and-ndas), final-verification-agent the whole proposal.
8. **The person** approves and sends it.

When the problem is still fuzzy after the call, propose the paid discovery from offer-design instead.

## What a proposal holds

- the problem and the outcome, in the client's words
- scope and out of scope
- assumptions, each one a risk when it turns out wrong
- what the client provides (access, data, people, decisions) and by when
- the timeline with milestones, on dates the weekly hours support (offer-design)
- the three options, each with its price, VAT or the invoice note, deposit and payment terms
- acceptance criteria, each testable: the same criteria go into the hand-off packet
- how we use AI and the client's data: which tools, in which region, what data they see (the data processing
  annex lists them; contracts-and-ndas), and that anything we build that talks to people says it is AI (library
  entry `eu-ai-act-art50`)
- the change rule: a change is a written change request with its own price and date
- the contract it leads to: paid for time or paid for a result (contracts-and-ndas)
- the validity date
- the weekly status report and the review gates, as part of the service

## Language

The client's language, with an English version when the client wants one; the client's language wins unless the
two sides agree otherwise. Templates: `templates/sales/{en,de,es}/proposal.md`.

## Where it lives

`Business/Clients/{client}/01-sales/{date}_proposal_v{n}.md`, with the structured record in the form of
`templates/business/offer-proposal.json` beside it. For a lead that is not yet won, the same files go in
`Business/Pipeline/leads/{slug}/` and move with that folder at onboarding (client-folders). A version that was
sent is never edited; a change is a new version.

## Hard limits

- Never invent a client fact, a result, a reference or a testimonial.
- No price under the cost floor unless the person decided it; the decision is recorded in the file.
- No date the weekly hours do not support.
- The file says `Draft. Not sent.` until the person sends it. The sent log in `03-communication/` then records what
  was sent, when and which version (client-communication).
- A red flag from situation-advice (work before a signed scope, rights handed over before payment, unlimited
  liability, payment outside a platform) stops the proposal and goes to the chief.

## Output contract

Return a structured result containing `status`, `artifact_refs`, `evidence_refs`, `confidence`, `gates_checked`, and `next_action`. Never claim an invocation that did not occur.
