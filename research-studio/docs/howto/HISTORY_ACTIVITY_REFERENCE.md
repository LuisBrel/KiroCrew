# How to page through history, read exact records, check activity and use the reference library

Research Studio's list views show a bounded summary, not every record and not every field. This guide shows you how to page back through older records of one kind, read any record in full, check what changed and whether the controller is healthy, and search the reference library of reviewed projects. It takes about 10 minutes and needs no model, network or KiroCrew.

## Goal

Find an older record, read its exact stored content, confirm recent activity and controller health, and look up a reference project without mistaking it for an installed integration.

## Before you start

- Open a project that has some records.
- Know the rule: summaries omit large bodies (documents, jobs, run outputs). When you need the full inputs, read the exact record.

## Steps

### Page through history

1. Open **Data & recovery** in the sidebar and find **Bounded history**.
2. The line under the buttons gives the snapshot revision and either "All current records fit in the list window." or "Older records are available through history."
3. In **Record type**, choose a kind, for example claim, run or note.
4. Choose **Load first page**. The 20 newest records of that kind appear, newest first, each with its kind and ID.
5. When more exist, a **Next page** button appears. Choose it to load the next 20 older records.
6. If you change the record type, choose **Load first page** again.

### Read an exact record

1. On any listed record, choose **Read exact record**.
2. The dialog **Exact authenticated record** shows the record as stored, with every field.
3. Treat its contents as private: it may hold source passages or evaluation material. Do not paste challenge answers into proposal evidence.
4. In **Experiments**, **Inspect complete execution** opens the same exact view for a run.

### Check activity and diagnostics

1. Open **Activity & diagnostics**.
2. **Activity and recovery** lists recent actions, each with its actor, time and the start of its audit hash.
3. Under **Controller diagnostics**, choose **Refresh health checks** to re-read the controller's health. It changes nothing.
4. **Requests and imported records** lists capability requests and says how many inert historical records the project holds. **Import a private archive** is here too.
5. Under **Research notes**, choose **Add a note** to record a decision, reflection or next action.

The audit hash chain detects accidental edits. It does not protect against an owner who can rewrite the database.

### Search the reference library

1. Open **Reference library**.
2. Type in **Find a reference**, and narrow with the category list (**All categories** shows everything).
3. The count line reads "… of … reviewed projects · design references, not installed dependencies". Every card carries **Not installed**.
4. Open a card's link to read the project itself. Check its current licence and interface before using any of its code.
5. If nothing matches, choose **Clear filters**.

## What you should see

- Pages never mix two project revisions: a page belongs to the revision it was loaded under.
- The exact record shows fields that the list summary leaves out.
- The library is a dated design review. Nothing in it is installed or integrated.

## Common errors and fixes

- **"Project changed; restart the record listing."** -- the project changed between pages. Choose **Load first page** again.
- **No Next page button** -- you have reached the oldest record of that kind.
- **A record type is missing from Record type** -- the list holds only kinds this project already has records of.
- **"No matching references"** -- try a broader term or another category, or choose **Clear filters**.
- **A summary looks incomplete** -- that is expected for large bodies. Choose **Read exact record**.

## Where to go next

- [Import a private archive](IMPORT_PRIVATE_ARCHIVE.md) to bring older history into a project.
- [Run control and recovery](RUN_CONTROL_RECOVERY.md) when Activity shows interrupted work.
- [Backup, archive and erase](BACKUP_ARCHIVE_ERASE.md) for whole-home recovery.
- [GUI guide](../GUI_GUIDE.md) and [Operations](../OPERATIONS.md), section "Maintenance and limits".

<!-- Verified against: ui/extensions.mjs:8,15,31,43,113,119-123; ui/app.mjs:51,250,255-258,259; ui/presentation.mjs:66-68,451-458; backend/store.py:312-325; backend/api.py:102-120,183,187-194; docs/OPERATIONS.md:57 (Research Studio 0.5.1) -->
