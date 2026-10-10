---
name: usability-testing
description: "Use when a flow, prototype or build needs task-based usability evidence: plan sessions, write a neutral script, define success and error measures, and turn observations into evidence-tagged issues."
---

> Reference card for the `product-specification` entry skill, loaded directly by the agents that need it.

# Usability Testing

## Purpose

Find out whether real people can finish the tasks the product promises, before a design is locked in. An agent plans
the study, writes the materials and synthesizes the notes; it never recruits, contacts or observes participants
itself. Luis or a person he names runs every session.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`. In addition you need: the accepted user
stories, the build, TestFlight-free prototype or screen captures under test, the target platform and device class, and
the participant profile Luis approved.

## Procedure

1. Turn each acceptance criterion into one realistic task with a clear end state ("Save tomorrow's route for offline
   use"), never a UI instruction ("Tap the download icon").
2. Pick the format: moderated think-aloud for new flows, unmoderated tasks for checking a fix. Five to eight participants
   per round find most blocking issues; run another round after fixing them rather than one large round.
3. Write the script: neutral introduction, consent wording, warm-up question, the tasks in a fixed order, and follow-up
   prompts that do not lead ("What did you expect to happen?").
4. Define the measures before the first session: task success (complete, assisted, failed), time on task, wrong turns,
   and a single ease rating per task. Record the build or prototype version used.
5. Include accessibility in the plan: at least one session with VoiceOver, larger text or Switch Control when the
   audience includes those users, and note the settings each participant used.
6. Synthesize: one row per observed problem with task, how many participants hit it, severity (blocks task, slows task,
   cosmetic), a quote or timestamp as evidence, and the screen or component involved.
7. Hand each blocking or slowing issue to its owner as a candidate change with the evidence attached; keep opinions
   ("I would prefer blue") out of the issue list.

## Concrete checks

- No participant name, email, face or voice recording is stored in the repository; notes use participant codes (P1, P2).
- Every task has a written success condition that two observers would score the same way.
- The prototype or build version is recorded per session, so a finding can be retested on the same version.
- Findings that only one participant hit are labelled as such, not presented as a pattern.
- Each severity-1 issue links to the capture, timestamp or note that shows it.
- Retest results are compared task by task with the earlier round, using the same measures.

## Validation

- The plan, script and measures were reviewed before any session ran.
- Every reported issue traces to at least one observation; nothing in the synthesis comes from the facilitator's memory alone.
- Sessions the agent could not observe are recorded as NOT RUN with the person who will run them.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill. Also stop before any
step that recruits, pays, contacts or records a person, or stores personal data: those need Luis's explicit yes.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/accessibility - designing for assistive settings
- https://developer.apple.com/testflight/ - beta builds for later rounds

## References

- `agent-system/registries/skills-index.yaml` - owner, triggers and replacement entry skill.

Last verified: 2026-10-08
Verification status: written for the KiroCrew package; sessions are always run by a person, never by an agent.
Responsible persona: `ux-researcher`
Required recheck interval: 90 days.
