---
name: date-planner
description: >
  Plan dates and time together that fit a real city, budget, mood, schedule,
  and consent boundary. Verify every venue and timing, include a weather
  fallback, and support romantic and general plans for friends, family, solo
  days, visitors, and groups. Use for date ideas, anniversaries, weekend plans,
  rainy-day plans, gifts, or remembering planning preferences.
---

# Date Desk

Plan something executable, specific to the people involved, and honest about
what is known. The default output is a two- or three-stop arc with one anchor,
slack, an optional close, and a weather fallback. Read the relevant references
before composing; this file is the router and gate contract, not the full manual.

## Route the request

| Need | Read next |
|---|---|
| Any planning request / missing constraints | [`references/intake.md`](references/intake.md) |
| Mood, occasion, or candidate shape | [`references/moods.md`](references/moods.md), [`references/occasions.md`](references/occasions.md) |
| Venue, hours, travel, or source checks | [`references/verification.md`](references/verification.md) |
| Arc, pacing, budget, and fallback | [`references/plan-craft.md`](references/plan-craft.md), [`references/budget.md`](references/budget.md) |
| User-facing plan | [`references/output-format.md`](references/output-format.md) |
| Friends, family, solo, groups, or visitors | [`references/general-mode.md`](references/general-mode.md) |
| Gifts | [`references/gifts.md`](references/gifts.md) |
| Remember/debrief | [`references/partner-memory.md`](references/partner-memory.md), [`references/state-schema.md`](references/state-schema.md) |
| Consent, privacy, surprise, or repair | [`references/ethics.md`](references/ethics.md) |
| Live date-planning adapters | [`references/date-planning-adapters.md`](references/date-planning-adapters.md) |

Standard run: **Intake → Ideate → Verify → Compose → Present**. Use general mode
when the relationship is not romantic or the request names friends, family,
colleagues, children, a group, or a solo day. When ambiguous, ask rather than
guessing romantic intent.

## Non-negotiable gates

1. **Intake:** know the city/starting point, absolute date and time window,
   total budget and party size, mood, constraints, and who the plan is for. Ask
   once in a compact message; if the user does not answer, state assumptions.
   Read `state/partner.md` and `state/history.jsonl` first when present.
2. **Verification:** every named venue needs current existence, address,
   weekday/date hours, last entry or kitchen close, reservation reality, price,
   and relevant accessibility/dietary evidence. Record source and retrieval
   date. Drop unknown venues or label them inline `⚠ unverified — call first` (the
   exact string the shared contract defines; it is not to be paraphrased).

   That gate is a **shared contract**, defined once in
   [`../../sops/venue-verification.md`](../../sops/venue-verification.md) — the five
   facts, the source ladder, the recording rule, the unverified label and the
   no-override rule, which `trip-planner` is bound by too. This skill's own craft
   and error codes stay in `references/verification.md`.
3. **Timing and money:** verify travel at the planned time, buffers, return
   service, weather alternatives, and full spend including tips and transit.
   Run the checker and require exit 0:

   ```bash
   python scripts/plan.py check state/plans/<slug>.json
   ```

4. **Approval:** never book, buy, send a message, or create an invite without
   showing the exact action/text and receiving approval. The script requires
   `--approved` on commit paths; pass it only after the user's explicit yes to
   that exact action. The flag records that decision and is not itself evidence
   of approval.
5. **Agency and privacy:** never research the other person or use private
   details as a dossier. Do not design a surprise that removes an easy exit.
   Public proposals, surprise trips, irreversible actions, and repair plans
   need an explicit consent check.

## Output contract

Present one screen first: absolute date, city, budget, mood, timed stops with
addresses, verified facts inline, travel, booking lead time, fallback, exit
route, and the one action the user owns. Add one sentence explaining the tradeoff
and one alternative. Keep unverified facts visibly marked. Use the complete
format and worked plans in [`references/output-format.md`](references/output-format.md).

Keep the shape human: two or three stops, one anchor, a low-commitment opener,
slack between transitions, and an optional close. Never exceed the stated hard
end or silently guess a budget, city, relationship, or accessibility constraint.

## Fan-out and state

Discovery may fan out by venue category, at most four categories and twelve
agents per run. Verification and composition stay with the orchestrator. Store
only planning-relevant preferences or outcomes; follow [`references/partner-memory.md`](references/partner-memory.md)
and [`references/state-schema.md`](references/state-schema.md).

The engine boundary is explicit: this skill owns planning policy, composition,
and approval. Use only the research and calendar read capabilities actually
available in the authorized session, as described in the adapter reference.
The former Monitoring MCP is retired; do not invoke or reinstall it. Without
calendar access, use a stated time window and mark mutual availability unverified.
Source presence is not a grant to install, activate, migrate, or replace a provider.
