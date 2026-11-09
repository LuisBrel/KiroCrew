# Pipeline templates

Blank records for `Business/Pipeline/` (lead-finding and outreach-planning skills; the lead-finding,
outreach-campaign and sales-pipeline SOPs). They hold no lead data.

- `lead.json`: one minimal record per lead, `Business/Pipeline/leads/{slug}.json`: the business, where each item
  came from and when, the register check, the website findings, the score, the routes the legal gate chose, the
  stage, the tasks, the last contact and the deletion date (6 months after the last contact, or after `created`
  while there is none).
- The lead's folder, `Business/Pipeline/leads/{slug}/`, holds its discovery notes, proposal versions, NDA drafts
  and sent log until it is won (client-folders); it is deleted with the record.
- `do-not-contact.json`: `Business/Pipeline/do-not-contact.json`, only what is needed to recognise a person or
  business that objected, the channels and the date. An entry is never removed by an agent.
- `consent-log.json`: `Business/Pipeline/consent-log.json`, each consent in full (who, what they agreed to, the
  text shown, when, how, where the proof is) and each withdrawal.
- `weekly-plan.json`: one per week, the hours available, the person's job hours per day where the working-time limit
  counts both jobs, the blocks with their tasks and due dates, the flags and last week's numbers.

Stages of a lead: `found`, `verified`, `checked`, `route_chosen`, `contacted`, `replied`, `call`, `proposal`, `won`
or `lost`; a won lead becomes a client (client-onboarding SOP), and the client stages `onboarded`, `delivered`,
`invoiced`, `paid` and `referral_asked` live in the client's folder.

Each JSON template wraps a blank record in `data`; a filled copy holds that `data` object only.
`external_effects_authorized` is false and cannot be changed to authorize anything.
