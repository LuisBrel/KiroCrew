---
name: learner-profile
description: "Use when onboarding a learner, updating goals or constraints, selecting teaching adaptations, or resolving missing personal context that materially changes a learning plan. Do not use for ordinary topic questions when the profile is already sufficient."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: state
---

# Learner Profile

## Purpose

Create and maintain a compact, evidence-aware learner model. Capture only information that improves teaching, planning, accessibility, or scheduling.

## Procedure

1. Read the existing profile before asking questions.
2. Infer only safe, explicit facts from provided materials; mark inferred fields with confidence and source.
3. Ask no more than ten focused questions in a first onboarding pass.
4. Separate preferences from demonstrated competence.
5. Record goals as observable outcomes and dates as constraints, not promises.
6. Store accessibility needs, notation preferences, device/tool constraints, weekly capacity, and feedback style.
7. Link each active track to its diagnostic and roadmap rather than storing detailed progress in the profile.
8. Revisit the profile when observed behavior contradicts a preference or self-rating.

## Minimum profile fields

- learner ID and display name
- goals and priority order
- active domains/tracks
- available hours and scheduling constraints
- prior education and self-assessed levels
- demonstrated diagnostic levels
- preferred explanation and feedback modes
- accessibility/language needs
- tools and environments
- consented personal context
- profile version and last update

## Boundaries

Do not collect credentials, unnecessary health details, or unrelated personal history. Never treat “I am bad at math” as a stable ability claim.

## Output

Write or update `profile/learner-profile.json` using the supplied schema. Report only changed fields and any decisions they affect.

## References

Use `references/onboarding-question-bank.md` and `references/profile-versus-progress.md`.
