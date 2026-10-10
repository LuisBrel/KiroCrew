---
name: grilling
description: "Stress-test a plan through a bounded decision interview; modes: interview, interview-with-docs, asynchronous questionnaire."
---

# Decision interview

## Modes

- **Interview:** resolve the decision frontier with the user.
- **Interview-with-docs:** use the same interview, then `codebase-design` in
  domain mode to capture agreed terminology and significant decisions.
- **Asynchronous questionnaire:** identify the recipient's relevant knowledge
  and the decisions that need it; write a questionnaire without sending it.

## Procedure

1. Read the supplied plan and existing decisions. Look up environmental facts
   through available read tools instead of asking the user to rediscover them.
2. Maintain one decision record per question: ID, alternatives, dependencies,
   known facts, uncertainty, owner, decision, and consequences.
3. In live mode, ask only currently answerable questions, grouped in small
   rounds. Do not re-ask settled questions or answer for the user. Recommendations
   are proposals, not decisions. Respect a stated time/question budget.
4. In asynchronous mode, put purpose, audience, context, answer stubs, and an
   explicit "unknown / needs research" option in one Markdown document. Group by
   theme and cover each missing decision once. Recipient details remain private.
5. Finish with agreed decisions and remaining blockers. An unanswered frontier
   is not alignment. Stop before implementation or external publication unless
   separately requested and authorized.

Read `wayfinder` only for work needing a durable multi-session plan. An interview
alone does not create issues, branches, commits, accounts, or outbound messages.
