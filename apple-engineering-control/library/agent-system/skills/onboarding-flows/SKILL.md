---
name: onboarding-flows
description: "Design and verify first-run, launch screen and permission-request flows: get users to value fast, ask for permissions in context, keep onboarding skippable and re-findable, and test every exit."
---

> Reference card for the `product-specification` entry skill, loaded directly by the agents that need it.

# Onboarding, First Run and Launch

## Purpose

The first minute decides whether the app gets used. Onboarding exists to get the user to the first useful result, not
to explain every feature. Anything the user can learn later, from the interface itself, does not belong in it.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`. In addition you need: the first task the
product promises (from `docs/product/PRD.md`), the permissions the app requests and why, and whether an account is
truly required before value.

## Procedure

1. Launch screen: match the first real screen's layout and background so launch feels instant; no logo splash, no
   text that needs localization, no artificial delay.
2. Value first: let the user try the core task before asking for an account when the product allows it. If an account
   is required, say why in one sentence and offer Sign in with Apple where accounts exist.
3. Keep it short: at most a few screens, each with one idea, a visible way to skip, and a way to go back. Never block
   the app behind an unskippable tutorial.
4. Permissions in context: request camera, location, notifications, contacts or tracking at the moment the feature
   needs it, after a short in-app explanation. Handle "Don't Allow" with a working degraded path and a route to
   Settings; never re-prompt in a loop.
5. Re-findable: anything shown once (tips, setup choices) can be found again in the app or Settings.
6. Returning users: onboarding never reappears after an update unless something genuinely new needs a decision;
   state survives reinstall only where the data model allows it.
7. Accessibility and locale: every onboarding screen works with VoiceOver, the largest text size, and the longest
   supported language; animations respect Reduce Motion.

## Validation

- Fresh-install run reaches the first useful result; record the number of taps and screens.
- Each permission is tested allowed, denied and later revoked in Settings, with the app still usable.
- Skip, back and kill-and-relaunch mid-onboarding all leave the app in a sensible state.
- A returning-user launch shows no onboarding.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill. Also stop and
hand back when the check needs a device, simulator or Xcode run this host cannot do: record it as
`NOT_RUN_ENVIRONMENT_UNAVAILABLE` with the exact Mac step.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- Apple Human Interface Guidelines (the current page for each topic below; re-read it at implementation time,
  this card summarizes the review in our own words and does not reproduce Apple text):
  https://developer.apple.com/design/human-interface-guidelines
- `agent-system/registries/skills-index.yaml` - owner, triggers and replacement entry skill.

Last verified: 2026-10-08
Verification status: written for the KiroCrew package; platform behavior still depends on the declared host toolchain.
Responsible persona: `interaction-designer`
Required recheck interval: 90 days.
