---
name: client-folders
description: "Keep one folder per client and one per client project in the Business folder: the fixed tree, client.json, project.json and retention.json, file names, the index page, one writer per folder, moving a won lead from Pipeline to Clients, offboarding, retention and the matching chat folder."
version: 1.2.0
owner_agent: client-delivery-lead
required_capabilities:
- artifact-authoring
- project-tracking
activation_state: ACTIVE
---

# Client folders

Everything about one client lives in one place, and every folder has one writer. The Business folder sits on the
person's disk, outside every app folder and every code repository: prices, contracts and client personal data never
go into a repository.

## The tree

```
Business/
  Company/            setup, insurance, tax calendar, policies, records of processing
  Library/            the rules library (EU/, DE/, ES/, one folder per new country, watch-list.md)
  Offers/  Marketing/  Templates/
  Pipeline/leads/     one minimal record per lead ({slug}.json) and its folder ({slug}/) until it is won,
                      do-not-contact.json, consent-log.json
  Clients/
    {client}/
      client.json
      00-checks/        register, VAT number (VIES) and sanctions checks, each dated
      01-sales/         discovery notes, proposal versions (lead/: the lead's folder as it was when won)
      02-contracts/     NDA, contract, data processing agreement, statement of work, change requests, signed copies
      03-communication/ approved drafts and the sent log (what, when, which version)
      04-projects/
        {project}/
          project.json
          spec/         the hand-off packet for software engineering (Venture writes, versioned)
          swe/          the exchange folder software engineering writes
          delivery/     status reports, acceptance note, handover to the client
          time/  expenses/
          decisions.md
      05-finance/       invoices, payments, reminders
      06-support/       tickets, complaints, retainer reports
      retention.json
  Products/           later, for own products
```

`{client}` and `{project}` are short slugs: lower case, letters, digits and hyphens, at most 40 characters, the same
slug in every folder and chat that belongs to them.

## The three record files

- `client.json`: legal name, country, VAT number and register number, contacts (name, role, e-mail), lead source,
  consent (what was agreed, when, where it is logged), `may_show_name` (may we name the client as a reference:
  `yes`, `no` or `ask`) and `client_share` (the client's share of business income over the last 12 months, as
  data-metrics-lead works it out from the books: company-metrics `client-share`). Nothing else personal.
- `project.json`: `project` (slug), `client` (slug), scope (one paragraph), start and target dates, budget,
  `swe_project` (the software engineering project name, `{client}--{project}` as `tools/folder_for.py` prints it, or `null`), `mode` (`coordinated` when software engineering
  works from `spec/`, `none` otherwise) and `status` (`proposed`, `active`, `paused`, `accepted`, `closed`).
- `retention.json`: one row per document type with the rule it follows and the date it may be deleted (see Retention).

Fill a file from the templates in `Templates/`; leave a field `null` when it is not known, never invent it.

## Names and the index page

- Files are named `{date}_{what}_v{n}.md` (date as `YYYY-MM-DD`, `what` as a short slug, `n` from 1). A new version is
  a new file; an old version is never edited after it was sent or signed.
- Each client folder has `index.md`, regenerated after every change from the files on disk: the record files, the
  latest version of every document, open dates (deadlines, renewals, deletion dates) and the projects with their
  status. It is a view; the files stay the source.

## One writer per folder

- Venture writes everything in the Business folder except `swe/`.
- Software engineering reads only `spec/` and writes only `swe/` (estimate, status, release notes, demo links, test
  summary, licences, security notes, handover). It never sees prices, contracts or client contact details, so none
  of those go into `spec/`.
- Inside Venture, the agent that owns a step writes its files; another agent reads them and asks the owner for a
  change. A write the person must approve stays a draft until the approval is recorded.

## From lead to client

A lead lives in `Pipeline/leads/` as a minimal record, `{slug}.json`. Until it is won, its discovery notes,
proposal versions, NDA drafts and sent log live in its folder `Pipeline/leads/{slug}/` beside the record, and they
are deleted with it. When the person confirms the lead is won, the client-onboarding SOP:

1. runs the client checks, before the first contract for work is sent;
2. creates `Clients/{client}/` with the tree above, fills `client.json` from the lead record and writes the dated
   checks into `00-checks/`;
3. moves the lead's folder as it is into `01-sales/lead/` (its drafts keep their marks in the `approvals.json`
   beside them), a signed NDA from it into `02-contracts/` and its `sent-log.md` into `03-communication/`, then
   deletes the lead record (the do-not-contact and consent logs stay where they are);
4. starts `retention.json` with the rows that already apply.

A lost lead and its folder are deleted on the schedule in its record; nothing moves.

## Starting a project

Create `04-projects/{project}/` with `project.json`, an empty `decisions.md` and the subfolders. When software
engineering takes part, write the hand-off packet into `spec/` (`handoff.json` and `spec.md`), set `swe_project`
and `mode: coordinated`, and create `swe/` empty. Linking a project later works the same way; unlinking sets `mode`
back to `none`, and from then on nothing new is expected in `swe/`.

## Offboarding

When a project or a client ends:

1. hand over to the client (the handover note in `delivery/`, the client's own data returned);
2. revoke our access to the client's systems and record the date in `decisions.md`;
3. mark the project `closed` (and the client, when it was the last project);
4. archive the folder read-only, with one copy offsite;
5. start the deletion timers in `retention.json`.

The client-offboarding SOP runs these steps. Its record goes in the project's `delivery/offboarding.json`
(`templates/clients/offboarding.json`); our access is revoked by the person or the client in each system's own
console, and personal data is deleted only after the person's yes.

## Retention

Keep each document type as long as the country of the business requires, then delete it on the date in
`retention.json`. Today's rules (cite them from the rules library, which is the source):

- Germany (`de-records`): invoices and accounting vouchers 8 years; books, annual accounts and inventories 10 years.
- Spain (`es-records`): books, invoices and business papers 6 years.
- Personal data that no retention rule covers is deleted once its purpose ends (lead records, contacts of a
  closed client), and a deletion request is handled as the data-subject-request procedure says.

Before a deletion, check the entry is still current; a date that has passed `next_check` is checked first.

## Safe keeping

The Business folder lives on an encrypted disk, with a backup and one copy offsite. Signed documents are kept as
received, never re-saved.

## The chat folder

Each client project has one chat folder, `Venture/{client}--{project}`, one level under Venture, and its chats
carry the title prefix `[{client}--{project}] `; the role is a tag on each chat (`role:<agent>`), never a folder.
Two hyphens join the client and the project: a slug never holds two in a row, so no two client projects and no
product share a name.
Work for the company that is not one client project goes in `Venture/Company`. Print the folder, tag and
prefix with `tools/folder_for.py` in the app folder (it creates nothing; the conductor's first start makes the
folder). Set the chat folder's work folder once to the matching disk folder. The software engineering chats for
the same project use the same name, `{client}--{project}`: its conductor in
`Software Engineering/{client}--{project}/Conductor` and its specialists in `Software Engineering/{client}--{project}`.
