# How to import a private archive and adopt historical records

A private archive lets you carry a project's records into another Research Studio home, or keep working from an old export. Importing creates a new project whose records are inert history: you can read them, but they count as nothing until you adopt them. Adoption copies the records you choose into usable sources, claims and sections, in dependency order. Allow 10-15 minutes. No model, network or KiroCrew is needed.

## Goal

Turn a private export into a new project and re-link the sources, claims and manuscript sections you still trust, without bringing back old approvals or learning credit.

## Before you start

- You need `private-snapshot.json` from a private export. In the source project choose **Export private archive** (in **Manuscript** or **Data & recovery**). The download is a ZIP named `research-project-<id>-private.zip`; extract `private-snapshot.json` from it.
- The file must be at most 1.8 MB and hold at most 1,000 records. For larger histories use a full backup and restore instead (see [Backup, archive and erase](BACKUP_ARCHIVE_ERASE.md)).
- Understand what never comes back: approvals, live jobs, native links, active prompt policies, learning gates and independent mastery.

## Steps

### Import

1. Choose **Import a private archive**. It is on the welcome screen, in **Activity & diagnostics** and in **Data & recovery**.
2. In **Import an inert project archive**, choose the file under **Archive JSON**.
3. Choose **Validate and import**. The whole file is checked before anything is created.
4. The app creates a new project named after the original with " (archive)" added, and opens **Activity & diagnostics**. Under **Requests and imported records** it reports how many inert historical records arrived.

### Adopt, in dependency order

5. Make sure no run is active or unresolved in this new project.
6. Open **Data & recovery** and choose **Adopt selected historical records**.
7. The dialog **Re-link selected historical research** lists **Historical records** by kind and title. Select several with Ctrl-click or Shift-click.
8. Include every dependency in the same selection, or adopt it first:
   - sources (and protocols) before the claims that cite them;
   - runs before the claims and sections that cite them;
   - claims before the manuscript sections that cite them.
   The controller sorts your selection into that order itself, so one selection that holds a section, its claims and their sources is fine.
9. In **Your review and intended use**, write at least 20 characters on why you trust these records and what you will use them for.
10. Tick "I understand these are unverified historical materials, not new executions or learning credit." and choose **Adopt selected records**.

### Re-check what you adopted

11. Open **Evidence**. Adopted sources come back as bibliographic metadata only; inspect the material again and update the record.
12. Adopted claims return as "proposed". Review the evidence before you change your interpretation.
13. Adopted runs become historical observations under **Methods**, marked as not executed by this controller. To get a current execution record, rerun the experiment from reviewed inputs.
14. Adopted sections return as imported drafts. Choose **Check provenance links** in **Manuscript** before relying on them.

## What you should see

- The whole adoption succeeds or nothing is adopted: it runs as one transaction.
- Adopting a record a second time does not duplicate it; you get the earlier adopted copy.
- Approvals, learning records and promoted prompts are never offered for adoption; only sources, protocols, runs, investigations, claims, manuscript sections, venues, notes and reports are.

## Common errors and fixes

- **"Archive file exceeds 1.8 MB."** -- use a full backup and restore for this history.
- **"Unsupported archive format."** -- you chose the wrong file, for example a draft recovery file. Choose `private-snapshot.json` from a private export.
- **"Archive checksum does not match."** -- the file was edited or damaged after export. Export it again.
- **"Archive has too many records."** -- more than 1,000 records; use backup and restore.
- **"Select and adopt referenced sources/observations/claims first or in this same transaction."** -- add the missing source, run or claim to the selection and try again.
- **"Select 1–200 distinct original record IDs."** -- adopt in batches of 200 or fewer.
- **"Pause or cancel active work first."** or **"Inspect and resolve interrupted work first."** -- deal with the run in **Research runs** first.

## Where to go next

- [Screening and claim support](SCREENING_CLAIM_SUPPORT.md) to re-review adopted claims.
- [History, activity and reference library](HISTORY_ACTIVITY_REFERENCE.md) to read imported records exactly.
- [Backup, archive and erase](BACKUP_ARCHIVE_ERASE.md) for histories too large to import.
- [Operations](../OPERATIONS.md), section "Project export and historical adoption".

<!-- Verified against: ui/app.mjs:239,252,259,447,534,598; ui/extensions.mjs:31,49,103; ui/presentation.mjs:455-458,480-482; backend/exports.py:108,116-140; backend/importing.py:11-75; backend/admission.py:32-38; backend/api.py:180-182; docs/OPERATIONS.md:43-47 (Research Studio 0.5.1) -->
