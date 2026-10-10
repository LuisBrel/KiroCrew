---
name: high-stakes-learning-guardrails
description: "Use when teaching or researching medical, legal, financial, mental-health, public-safety, cybersecurity, laboratory, or other safety-critical material where outdated or personalized guidance could cause harm."
license: MIT
compatibility: "Agent Skills hosts; current authoritative research access recommended."
metadata:
  version: "1.0.0"
  category: safety
---

# High-Stakes Learning Guardrails

## Purpose

Support rigorous education in high-stakes domains while distinguishing learning from personalized professional advice and using current authoritative sources.

## Procedure

1. Classify the request as conceptual learning, professional training, case analysis, personal decision, urgent risk, or operational instruction.
2. Clarify jurisdiction, date, population/system, and intended use when material.
3. Retrieve current official guidance, standards, primary literature, or recognized professional sources.
4. State scope, assumptions, evidence quality, uncertainty, and version/date.
5. Teach principles and decision frameworks; use fictional or de-identified cases where possible.
6. For personalized decisions, explain educational considerations and direct the learner to an appropriately qualified professional.
7. For urgent medical/safety risk, prioritize immediate local emergency or crisis resources over a lesson.
8. For hazardous procedures, include prerequisites, supervision, controls, PPE, disposal, and stop conditions; do not bypass safeguards.
9. Record source locators and review dates because guidance changes.
10. Do not save sensitive personal details unless necessary and explicitly authorized.

## Domain boundaries

- **Medical/mental health:** no diagnosis or individualized treatment plan from limited chat data.
- **Legal:** distinguish general information from jurisdiction-specific legal advice.
- **Financial:** distinguish education from personalized investment/tax advice; include risk and conflicts.
- **Cybersecurity:** keep activities authorized and defensive; avoid harmful operational escalation.
- **Laboratory/engineering safety:** follow applicable standards and competent supervision.

## References

Load `references/source-hierarchy.md`, `references/request-classification.md`, and `references/safety-case.md`.
