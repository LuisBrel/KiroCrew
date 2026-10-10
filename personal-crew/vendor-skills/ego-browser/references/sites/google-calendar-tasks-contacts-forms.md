# Google Calendar, Tasks, Contacts and Forms site pack

Browser recipes for Luis's Calendar, Tasks, Contacts and Forms. Read
`references/sites/common.md` first. Fallback: `gapi cal|tasks|contacts|forms`
(`google-workspace` skill).

## Before you start

- Confirm the signed-in account and, for Calendar, the calendar the event belongs to
  and its time zone (Settings shows the primary zone; Luis is in Europe/Madrid).
- Build links with `python3 tools/sites/urls.py calendar_view|calendar_search|calendar_new_event|tasks_home|contacts_url|doc_url form|form_responses|doc_new form`.
- An event with guests is never private: saving it sends invitations or updates.
- Calendar shortcuts (`c`, `e`, views `d`/`w`/`m`/`a`) need "Enable keyboard
  shortcuts" in Settings; use buttons and links instead.

## Actions

### google-calendar-tasks-contacts-forms.calendar-view - Look at a day, week or month
Tier: T0
Link: `calendar_view day|week|month|agenda <YYYY-MM-DD>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py calendar_view week 2026-10-05>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot({ scope: "full_page" }));
```
Notes: event chips carry time and title in their accessible names; a private calendar
the account cannot see is unavailable, not empty.

### google-calendar-tasks-contacts-forms.calendar-search - Search events
Tier: T0
Link: `calendar_search "<text>"` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py calendar_search 'dentist'>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot({ scope: "full_page" }));
```

### google-calendar-tasks-contacts-forms.event-read - Read an event
Tier: T0
Recipe:
```js
await page.click("<ref: event chip>", { label: "open event" });
await page.waitForSelector("loc=role:dialog", { state: "visible", timeout: 10_000 });
console.log(await page.snapshot({ scope: "subtree", root: "<ref: event dialog>" }));
```

### google-calendar-tasks-contacts-forms.event-create-private - Create an event without guests
Tier: T1
Link: `calendar_new_event "<title>" start=<YYYYMMDDTHHMMSS> end=<...> ctz=Europe/Madrid` (obs; documented path: Create, then Save)
Recipe:
```js
await reuseOrGoto(page, "<urls.py calendar_new_event 'Dentist' start=20261005T090000 end=20261005T100000 ctz=Europe/Madrid>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
await page.click("<ref: Save button>", { label: "save event" });
await page.waitForTimeout(3_000);
```
Read-back: `calendar_view day <date>`, `--expect "<title>"` and the start time.
Notes: the link only fills the editor; Save creates the event. Do not add guests here.

### google-calendar-tasks-contacts-forms.event-edit-private - Edit an event without guests
Tier: T1
Recipe:
```js
await page.click("<ref: event chip>", { label: "open event" });
await page.click("<ref: Edit event>", { label: "edit event" });
await page.fill("<ref: field to change>", "<new value>");
await page.click("<ref: Save button>", { label: "save event" });
await page.waitForTimeout(3_000);
console.log(await page.snapshot());
```
Read-back: `calendar_view day <date>`, `--expect "<new value>"`.
Notes: a repeating event asks "This event / This and following / All events": ask Luis
which. If the event has guests, this is `event-edit-invite` (T2).

### google-calendar-tasks-contacts-forms.event-create-invite - Create an event with guests
Tier: T2
Link: `calendar_new_event ... guests=<a>,<b>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py calendar_new_event 'Review' start=... end=... guests=a@example.com ctz=Europe/Madrid>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
// GATE: show title, time and zone, guests, description and video link; saving emails every guest; wait for Luis's yes
await task.handOff();   // Luis clicks Save, then Send on "Send invitation emails?"
```
Read-back: open the event, `--expect "<guest address>"` and the title.
Approval: the full event and the guest list.

### google-calendar-tasks-contacts-forms.event-edit-invite - Edit an event that has guests
Tier: T2
Recipe:
```js
await page.click("<ref: event chip>", { label: "open event" });
await page.click("<ref: Edit event>", { label: "edit event" });
await page.fill("<ref: field to change>", "<new value>");
console.log(await page.snapshot());
// GATE: show old and new values and that guests get an update email; wait for Luis's yes
await page.click("<ref: Save button>", { label: "save event" });
await page.click("<ref: Send / Don't send (Luis's choice)>", { label: "update guests" });
```
Read-back: open the event, `--expect "<new value>"`.
Approval: old and new values and whether to email the guests.

### google-calendar-tasks-contacts-forms.event-delete - Delete an event
Tier: T2
Recipe:
```js
await page.click("<ref: event chip>", { label: "open event" });
console.log(await page.snapshot());
// GATE: show the event, its date and its guests (they get a cancellation); wait for Luis's yes
await page.click("<ref: Delete event>", { label: "delete event" });
```
Read-back: `calendar_view day <date>`, `--absent "<title>"`.
Approval: the event and, for a repeating event, which occurrences.

### google-calendar-tasks-contacts-forms.rsvp - Answer an invitation
Tier: T2
Recipe:
```js
await page.click("<ref: event chip>", { label: "open invitation" });
console.log(await page.snapshot());
// GATE: show the event, the answer (Yes, No or Maybe) and any note; the organizer is told; wait for Luis's yes
await page.click("<ref: Yes / No / Maybe>", { label: "send rsvp" });
```
Read-back: reopen the event, `--expect "<Going: Yes>"` (the answer shown).
Approval: the event and the exact answer.

### google-calendar-tasks-contacts-forms.tasks-view - Look at tasks
Tier: T0
Link: `tasks_home` (doc: Tasks on the web is "Tasks in Calendar")
Recipe:
```js
await reuseOrGoto(page, "<urls.py tasks_home>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot({ scope: "full_page" }));
```

### google-calendar-tasks-contacts-forms.task-add - Add a task
Tier: T1
Recipe:
```js
await reuseOrGoto(page, "<urls.py tasks_home>");
await page.click("<ref: Add a task>", { label: "add task" });
await page.fill("<ref: task title field>", "<title>");
await page.keyboard.press("Enter");
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `tasks_home`, `--expect "<title>"`.

### google-calendar-tasks-contacts-forms.task-edit - Edit, complete or add a subtask
Tier: T1
Recipe:
```js
await page.click("<ref: task>", { label: "open task" });
await page.click("<ref: Mark complete, a field, or Add a subtask>", { label: "edit task" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `tasks_home`, `--expect` the new value (or the task under Completed).

### google-calendar-tasks-contacts-forms.task-delete - Delete a task
Tier: T2
Recipe:
```js
await page.click("<ref: Task options (More) on the task>", { label: "task options" });
console.log(await page.snapshot());
// GATE: show the task (and, for a repeating task, Delete or Delete all); wait for Luis's yes
await page.click("<ref: Delete>", { label: "delete task" });
```
Read-back: `tasks_home`, `--absent "<title>"`.
Approval: the task title and due date.

### google-calendar-tasks-contacts-forms.contacts-view - Look up contacts
Tier: T0
Link: `contacts_url search "<name>"`, `contacts_url person <id>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py contacts_url search 'Ana'>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```
Notes: print names and the fields asked for, not whole address books.

### google-calendar-tasks-contacts-forms.contacts-export - Export contacts to a file
Tier: T0
Recipe:
```js
await reuseOrGoto(page, "<urls.py contacts_url home>");
await page.click("<ref: Selection actions>", { label: "selection menu" });
await page.click("<ref: All>", { label: "select all" });
await page.click("<ref: More actions>", { label: "more actions" });
await page.click("<ref: Export>", { label: "export" });
const downloadPromise = page.waitForEvent("download", { timeout: 30_000 });
await page.click("<ref: Export (dialog, Google CSV)>", { label: "export csv" });
const download = await downloadPromise;
await download.saveAs("<task folder>/contacts.csv");
console.log({ saved: download.suggestedFilename() });
```
Notes: the file is personal data: keep it in the task folder, never commit it, delete it when done.

### google-calendar-tasks-contacts-forms.contact-create - Create a contact
Tier: T1
Link: `contacts_url new` (obs); documented path: Create contact
Recipe:
```js
await reuseOrGoto(page, "<urls.py contacts_url new>");
await page.fill("<ref: First name>", "<first name>");
await page.fill("<ref: Email>", "<email>");
await page.click("<ref: Save>", { label: "save contact" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `contacts_url search "<name>"`, `--expect "<name>"` (search can lag; the list shows it at once).

### google-calendar-tasks-contacts-forms.contact-edit - Edit a contact
Tier: T1
Recipe:
```js
await reuseOrGoto(page, "<urls.py contacts_url person <id>>");
await page.click("<ref: Edit contact>", { label: "edit contact" });
await page.fill("<ref: field>", "<new value>");
await page.click("<ref: Save>", { label: "save contact" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: same page, `--expect "<new value>"`.

### google-calendar-tasks-contacts-forms.contact-delete - Delete a contact
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py contacts_url person <id>>");
console.log(await page.snapshot());
// GATE: show the contact's name and the fields that will be lost; wait for Luis's yes
await page.click("<ref: More actions>", { label: "contact menu" });
await page.click("<ref: Delete>", { label: "delete contact" });
await page.click("<ref: Delete (confirm)>", { label: "confirm delete" });
```
Read-back: `contacts_url search "<name>"`, `--absent "<name>"`.
Bulk: yes
Approval: the contacts and their count.

### google-calendar-tasks-contacts-forms.contacts-merge - Merge duplicates
Tier: T2
Link: `contacts_url merge` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py contacts_url merge>");
console.log(await page.snapshot({ scope: "full_page" }));
// GATE: list each pair to merge and the count; wait for Luis's yes
await page.click("<ref: Merge on the approved pair>", { label: "merge contacts" });
```
Read-back: `contacts_url search "<name>"` shows one entry, `--expect "<name>"`.
Bulk: yes
Approval: the pairs and their count. Never press "Merge all" without that count.

### google-calendar-tasks-contacts-forms.forms-view - Open a form or its responses
Tier: T0
Link: `doc_url form <id> edit`, `form_responses <id>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py form_responses <id>>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot({ scope: "full_page" }));
```
Notes: responses are other people's data: summarize, do not copy them out wholesale.

### google-calendar-tasks-contacts-forms.form-create - Create a form
Tier: T1
Link: `doc_new form` (forms.new, obs); documented path: forms.google.com, Blank form
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_new form>");
await page.waitForLoadState("load", { timeout: 20_000 });
await page.fill("<ref: form title>", "<title>");
await page.waitForTimeout(2_000);
console.log({ url: await page.url() });
```
Read-back: `drive_search 'type:form title:"<title>"'`, `--expect "<title>"`.

### google-calendar-tasks-contacts-forms.form-edit-draft - Edit a form not yet published
Tier: T1
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_url form <id> edit>");
await page.click("<ref: Add question>", { label: "add question" });
await page.fill("<ref: question title>", "<question>");
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: same page, `--expect "<question>"`.
Notes: once the form is published or accepting responses, every edit is `form-publish` (T2).

### google-calendar-tasks-contacts-forms.form-publish - Publish, send, or change a live form
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_url form <id> edit>");
console.log(await page.snapshot());
// GATE: show the form, who it goes to (link, emails), whether it accepts responses and any change to a live form; wait for Luis's yes
await page.click("<ref: Publish / Send / accepting-responses toggle>", { label: "publish form" });
```
Read-back: snapshot shows the published state or the responder link, `--expect "<state>"`.
Approval: recipients or link audience, and the exact change.

### google-calendar-tasks-contacts-forms.form-delete - Delete a form
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py drive_search 'type:form title:\"<title>\"'>");
console.log(await page.snapshot());
// GATE: show the form, its response count and that responses go with it; wait for Luis's yes
await page.click("<ref: form row>", { label: "select form" });
await page.keyboard.press("Delete");
```
Read-back: `drive_view trash`, `--expect "<title>"`.
Approval: the form and its response count.

## Stop and hand over

Common §6 applies. A "Send invitation emails?" or "Send update emails?" dialog is a
T2 step in itself: if it appears during a T1 action, the event has guests; cancel the
dialog with Luis, do not choose for him.

## Pacing

3 s or more between writes; at most 10 events or tasks changed per task without a
fresh count. Tasks allows up to 100,000 tasks and 20,000 open tasks per list (doc).

## Research

- Calendar keyboard shortcuts (must be switched on): https://support.google.com/calendar/answer/37034 (read 2026-10-01).
- Create and edit events (Create, Save, Edit event, guest permissions): https://support.google.com/calendar/answer/72143 (read 2026-10-01).
- Tasks on the web is Tasks in Calendar: https://support.google.com/tasks/answer/7675772 (read 2026-10-01).
- Tasks create, complete, delete, subtasks, limits: https://support.google.com/tasks/answer/7675838 (read 2026-10-01).
- Create a contact: https://support.google.com/contacts/answer/1069522 (read 2026-10-01).
- Export contacts (Google CSV, vCard): https://support.google.com/contacts/answer/7199294 (read 2026-10-01).
- Create a form: https://support.google.com/docs/answer/6281888 (read 2026-10-01).
- Not documented (`obs`): `render?action=TEMPLATE` and its `text`, `dates`, `details`,
  `location`, `add`, `ctz` parameters; the `/r/<view>/<y>/<m>/<d>` and `/r/search`
  forms; the Contacts paths; `forms.new`. Not checked: invite, RSVP and delete help
  pages, Contacts edit and merge pages, Forms publish and responses pages.
