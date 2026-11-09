---
name: situation-advice
description: "Answer \"what do I do now?\" about a business situation: facts apart from guesses, a green, amber or red risk level, one recommendation with steps, do and don't, draft messages, the rules that apply, the professional to ask and the decision left to the person. Red flags stop the flow; twelve playbooks cover the common cases."
version: 1.0.0
owner_agent: chief-of-staff
required_capabilities:
- decision-analysis
- knowledge-retrieval
activation_state: ACTIVE
---

# Situation advice ("ask the chief")

The person describes a situation and asks what to do. The answer always has the same eight parts, in the same
order, so it can be checked and filed. It is a draft for the person; nothing is sent, signed or promised.

## The brief

Collect before answering, and ask for what is missing (one question at a time):

- who is involved, and in which countries; business or consumer
- what happened, and what was said, sent or signed (with the files)
- money involved, deadlines and any date already passed
- what data is involved, personal data especially
- what the person wants to happen

## The answer, always in this order

1. **Facts**: what the files and the person's words show, kept apart from assumptions, each assumption marked.
2. **Risk level**: green (routine), amber (act this week, a cost or a deadline at stake) or red (stop; a red flag
   below, or a legal deadline within days), and why.
3. **Recommendation**: one course of action and its steps, each step with who does it (the person or a named agent).
4. **Do and don't**: short lists for the next conversation or message.
5. **Draft messages**: in the other side's language (and English where the contract kit says so), for the person
   to send. Mark every draft "Draft. Not sent."
6. **Rules that apply**: library entry ids, links and checked dates (rules-library). A country without a checked
   pack is named as such (country-rules).
7. **Professional needed?** Who (lawyer, Steuerberater, gestor, insurer, the data protection authority) and the
   exact question to ask them.
8. **The person decides**: the choice in one line, with the options. Once the person decides, the decision goes
   into the decision register (`Business/Company/decisions.md`, or the project's `decisions.md` for a client
   project) with the date and the answer it rests on.

## Red flags (risk level red; stop the flow and say which)

- unlimited liability, or a personal guarantee
- rights to the work handed over before payment
- work asked for before a signed scope
- payment asked to go outside a platform the client came through
- an overpayment, a "refund the difference" request or another payment trick
- special-category data (health, beliefs, biometrics and the like) or data about children
- a party on a sanctions list
- a request for illegal work: scraping personal data, fake reviews, dark patterns, hidden AI
- threats or pressure to sign today
- a conflict with the person's employer (code-of-conduct rule 10)
- a country-specific question for a country with no checked pack

On a red flag the answer still gives parts 1, 2, 6, 7 and 8; the recommendation is to stop and ask the
professional, and no draft agrees to anything.

## Playbooks

Each playbook names the usual facts to collect, the usual risk and the first step. Adapt them; never skip the
eight parts.

| Situation | Usual risk | First step |
|---|---|---|
| New inquiry | green | discovery questions; a client check before any proposal |
| Scope creep | amber | name the signed scope; offer a change request with a price and date |
| Late payment | amber | friendly reminder; then the country's default interest and fixed fee (library) |
| Complaint | amber | acknowledge, collect facts, offer a fix within the contract; no admission of fault in writing |
| Client wants a discount | green | trade scope for price, never price alone; record the reason |
| Client asks us to process personal data | amber | data processing agreement with the AI-tool annex before any data arrives |
| Data breach | red | incident-commander and the 72-hour clock (incident-escalation) |
| Client sends their own contract | amber | contract-review; list clauses against the red flags |
| NDA request | green | NDA kit; mutual unless only one side shares |
| Subcontracting | amber | a subcontractor agreement with the same confidentiality and data terms, and the client's consent where needed |
| Platform client wants to move off-platform | red | read the platform's terms first; usually stay on the platform |
| Ending a client relationship | amber | notice per contract, handover, revoke our access, start the deletion timers (client-folders) |

## What this skill is not

It is not legal or tax advice. It grants no tool and approves nothing; every action stays the person's.
