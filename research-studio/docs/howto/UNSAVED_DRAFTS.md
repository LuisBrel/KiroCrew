# How to inspect, download and discard unsaved drafts

Typing in a Research Studio form does not save anything. Until you press the form's save button, your text is an unsaved draft held only in the open tab. This guide shows you how to see those drafts, keep a private copy and throw away the ones you do not need. It takes about five minutes and needs no model, network or KiroCrew.

## Goal

Know which of your typed text is not yet a project record, keep a copy of anything worth keeping, and discard the rest before you close or reload the tab.

## Before you start

- Have a project open, with some text typed into a form or a dialog that you have not saved.
- Know the rule: **saving writes a project record; typing does not.** A form you have changed shows **Unsaved · kept in this tab** next to its save button.

## Steps

### Inspect your drafts

1. Look at the top bar. While nothing is unsaved it shows **Host storage** (in KiroCrew) or **Local research records** (standalone). As soon as you type into a form, that label becomes the **Unsaved drafts** button.
2. Choose **Unsaved drafts**. The dialog **Unsubmitted work in this tab** opens.
3. Read each card. A form draft names its project, the view, the checkpoint step and the question scope it was typed under, followed by the exact field values. A card headed **Unsubmitted dialog** holds text from a dialog you closed without submitting.

### Keep the text you want

4. To keep the text as a real record, close the dialog, return to the form and use its own save button (for example **Save my attempt** or **Save section revision**). Only that creates a project record.
5. To keep a private copy instead, choose **Export private draft recovery**. Your browser downloads a JSON file of every draft in this tab.
6. Store that file somewhere private. It is a personal recovery aid: it is not a project archive and it cannot be imported.

### Discard what you do not need

7. On a form draft, choose **Discard this tab-local draft**.
8. On a dialog draft, choose **Discard this dialog draft**.
9. When no drafts remain, the top bar goes back to **Host storage** or **Local research records**.

## What you should see

- Moving between views keeps your drafts; each form gets its text back when you return.
- Closing a dialog that holds typed text shows: "Unsubmitted dialog text is kept in this tab. It is not saved to the project." Reopening the same dialog restores the text.
- Drafts typed under an earlier research question stay listed, but they are not filled into forms for the changed question.

What survives and what does not:

| Situation | Drafts kept? |
|---|---|
| Moving between views, closing and reopening a dialog | Yes, in this tab |
| Closing or reloading the tab | No |
| Disabling, remounting or reopening the app | No |
| The browser process stopping | No |
| A file you chose in a file picker | No, never kept |

Research Studio never writes draft text to browser storage or to a provider, so nothing comes back after a reload. Your browser may warn you when you leave with unsaved text, but that warning depends on the browser and is not a recovery mechanism.

## Common errors and fixes

- **A file selection disappeared** (for example the document file under **Documents & review**, or **Archive JSON** in the import dialog) -- drafts never record file pickers. Choose the file again just before you submit.
- **Text vanished after a reload** -- it was never saved. Before reloading, save it with the form's own button or choose **Export private draft recovery**.
- **"Unsupported archive format."** when you import the downloaded draft file -- the draft file is not a project archive. Open it in a text editor and copy the text back into the form by hand.
- **Run structural check is greyed out with "Save your attempt first. Reviews read the saved attempt, not unsaved text."** -- reviews never read a draft. Choose **Save my attempt** first.
- **The draft is under the old question** -- drafts are never moved onto a changed question automatically. Copy the text across yourself and check it still fits.

## Where to go next

- [Navigate and focus](NAVIGATE_AND_FOCUS.md) to move between views without losing drafts.
- [Backup, archive and erase](BACKUP_ARCHIVE_ERASE.md) for keeping saved records, as opposed to drafts.
- [GUI guide](../GUI_GUIDE.md), section "Drafts and explicit saving".
- [Tutorial](../TUTORIAL.md) for the first end-to-end project.

<!-- Verified against: ui/app.mjs:29,95-96,108,224,235,416,425,567-570,606-610; ui/presentation.mjs:271-273; backend/exports.py:118; docs/GUI_GUIDE.md:35-39 (Research Studio 0.5.1) -->
