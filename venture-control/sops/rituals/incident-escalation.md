# Incident Escalation

This is an app-local, staged ritual. It has no automatic schedule and must be invoked explicitly through KiroCrew.

- owner_agent: incident-commander
- skill_ref: skills/venture-security-review/SKILL.md
- Escalates to: chief-of-staff for the Founder decision; security and privacy findings and notice drafts to security-privacy-reviewer; system incidents to the software-engineering-control app through venture-control-conductor.

## Instruction

# Incident escalation

State the observed event, affected boundary, direct evidence, containment state, unknowns, and Founder decision required. Do not claim containment without evidence.

For a personal-data breach, record first the date and time the Founder became aware of it: that starts the clock. When the business is the controller, the notice to the data protection authority is due within 72 hours unless the breach is unlikely to put anyone at risk (GDPR Art. 33; library entry `eu-breach-72h`, cited with its checked state). When the business processes the data for a client, the client must hear without undue delay, as the data processing agreement says. Give every deadline as a date and time, and say which ones are close.

Containment is a checklist for the Founder (revoke a share link, change a password, pause a campaign, ask a wrong recipient to delete); no agent takes these steps. Notice drafts go to security-privacy-reviewer, and the client message to client-delivery-lead, before the Founder sends anything.

A system incident (an app or site we delivered is down, wrong or leaking) is handed to the software-engineering-control app through the Venture conductor, with the facts log and no client contact details; Venture keeps the clock and the client communication.
