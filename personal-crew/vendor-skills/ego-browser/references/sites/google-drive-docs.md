# Google Drive, Docs, Sheets and Slides site pack

Browser recipes for Luis's Drive and the Docs editors. Read `references/sites/common.md`
first. Fallback: `gapi drive|docs|sheets|slides` (`google-workspace` skill).

## Before you start

- Confirm the signed-in account (avatar menu) before any T1 or T2 action.
- Build links with `python3 tools/sites/urls.py drive_view|drive_search|drive_folder|drive_file|doc_url|doc_export|doc_new`.
- Text in a Docs, Sheets or Slides editor is not reliably in the DOM (the editors draw
  much of it themselves; inferred, not checked). To read a file, export it as text
  or CSV (`read-text`) instead of scraping the editor.
- "Private" means only Luis has access: open Share and check that the dialog lists
  no other person and General access is "Restricted". An edit to anything else is
  `edit-shared` (T2), because collaborators see it at once.

## Actions

### google-drive-docs.browse - Open My Drive, a folder or a view
Tier: T0
Link: `drive_view my-drive|recent|shared|starred|trash`, `drive_folder <id>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py drive_view recent>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### google-drive-docs.search - Search Drive
Tier: T0
Link: `drive_search "<query>"` (obs URL form; operators doc: `type:document|spreadsheet|presentation|pdf|folder`, `owner:me`, `sharedwith:`, `title:`, `after:2026-09-01`, `before:`, `is:starred`, `is:trashed`, quotes, `-`)
Recipe:
```js
await reuseOrGoto(page, "<urls.py drive_search 'type:spreadsheet title:budget'>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### google-drive-docs.open - Open a file to look at it
Tier: T0
Link: `doc_url doc|sheet|slides <id> view`, `drive_file <id>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_url doc <id> view>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log({ title: await page.title(), url: await page.url() });
await page.screenshot({ path: "<task folder>/doc.png" });
```
Notes: `view` mode cannot type into the file by accident; prefer it to `edit` for reading.

### google-drive-docs.read-text - Read a file's text
Tier: T0
Link: `doc_export doc <id> txt`, `doc_export sheet <id> csv gid=<tab gid>`, `doc_export slides <id> txt` (obs; the documented path is File > Download)
Recipe:
```js
const downloadPromise = page.waitForEvent("download", { timeout: 30_000 });
await page.goto("<urls.py doc_export doc <id> txt>", { timeout: 30_000 }).catch(() => null);
const download = await downloadPromise;
await download.saveAs("<task folder>/<name>.txt");
console.log({ saved: download.suggestedFilename(), failure: await download.failure() });
```
Notes: a download aborts the navigation, so `goto` may reject; the download event is
the result. Read the saved file with your own file tools: far fewer tokens than a
snapshot of the editor.

### google-drive-docs.export - Download a copy in another format
Tier: T0
Link: `doc_export doc <id> pdf|docx|odt|rtf|txt|html|epub|md`, `sheet ... xlsx|ods|pdf|csv|tsv`, `slides ... pdf|pptx|odp|txt` (obs)
Recipe:
```js
const downloadPromise = page.waitForEvent("download", { timeout: 30_000 });
await page.goto("<urls.py doc_export sheet <id> xlsx>", { timeout: 30_000 }).catch(() => null);
const download = await downloadPromise;
await download.saveAs("<task folder>/<name>.xlsx");
console.log({ saved: download.suggestedFilename() });
```
Notes: if the link fails, use the documented menu: File > Download > a file type.

### google-drive-docs.version-history - Look at version history
Tier: T0
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_url doc <id> edit>");
await page.waitForLoadState("load", { timeout: 20_000 });
await page.keyboard.press("ControlOrMeta+Alt+Shift+h");
await page.waitForTimeout(3_000);
console.log(await page.snapshot());
```
Notes: opening history changes nothing; restoring a version is `restore-version` (T2).

### google-drive-docs.create - Create a new file
Tier: T1
Link: `doc_new doc|sheet|slides` (docs.new and the like, obs); documented path: Drive, New
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_new doc>");
await page.waitForLoadState("load", { timeout: 20_000 });
await page.click("<ref: title field 'Untitled document'>", { label: "rename new file" });
await page.keyboard.press("ControlOrMeta+a");
await page.keyboard.insertText("<title>");
await page.keyboard.press("Enter");
await page.waitForTimeout(2_000);
console.log({ url: await page.url(), title: await page.title() });
```
Read-back: `drive_search 'title:"<title>"'`, `--expect "<title>"`. The new file is in My Drive, private.

### google-drive-docs.make-copy - Make a copy
Tier: T1
Recipe:
```js
await page.click("<ref: File menu>", { label: "open File menu" });
await page.click("<ref: Make a copy>", { label: "make a copy" });
await page.waitForSelector("loc=role:dialog", { state: "visible", timeout: 10_000 });
await page.fill("<ref: Name field>", "<copy name>");
await page.click("<ref: OK / Make a copy>", { label: "confirm copy" });
await page.waitForTimeout(3_000);
console.log(await page.snapshot());
```
Read-back: `drive_search 'title:"<copy name>"'`, `--expect "<copy name>"`.
Notes: leave "Share it with the same people" and "Copy comments" unticked unless Luis asked: ticking either is a share.

### google-drive-docs.rename - Rename a file
Tier: T1
Recipe:
```js
await page.click("<ref: file row in Drive>", { label: "select file" });
await page.keyboard.press("F2");
await page.fill("<ref: new name field>", "<new name>");
await page.keyboard.press("Enter");
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `drive_search 'title:"<new name>"'`, `--expect "<new name>"`.

### google-drive-docs.move - Move to another folder
Tier: T1
Recipe:
```js
await page.click("<ref: file row in Drive>", { label: "select file" });
await page.keyboard.press("ControlOrMeta+Alt+m");
await page.waitForSelector("loc=role:dialog", { state: "visible", timeout: 10_000 });
await page.click("<ref: target folder>", { label: "choose folder" });
await page.click("<ref: Move>", { label: "move file" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `drive_folder <target id>`, `--expect "<file name>"`.
Notes: a shared folder passes its access down to the file. Moving into one is
`change-access` (T2): check the folder's Share dialog first.

### google-drive-docs.star - Star or unstar
Tier: T1
Recipe:
```js
await page.click("<ref: file row in Drive>", { label: "select file" });
await page.keyboard.press("ControlOrMeta+Alt+s");
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `drive_view starred`, `--expect "<file name>"`.

### google-drive-docs.edit-private - Edit a file only Luis can see
Tier: T1
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_url doc <id> edit>");
await page.waitForLoadState("load", { timeout: 20_000 });
await page.click("<ref: document body at the insertion point>", { label: "place cursor" });
await page.keyboard.insertText("<text, read from a file>");
await page.waitForTimeout(3_000);
await page.screenshot({ path: "<task folder>/after-edit.png" });
```
Read-back: re-export as text (`read-text`) and `readback.py --expect "<inserted text>"`.
Notes: check privacy first (Before you start). On macOS `page.keyboard.paste(text)` keeps
rich formatting; `insertText` is plain text.

### google-drive-docs.restore-from-trash - Restore from Trash
Tier: T1
Link: `drive_view trash` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py drive_view trash>");
await page.click("<ref: file row>", { button: "right", label: "open file menu" });
await page.click("<ref: Restore>", { label: "restore file" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `drive_search 'title:"<name>"'`, `--expect "<name>"`. Drive keeps trashed files 30 days (doc).

### google-drive-docs.edit-shared - Edit a file other people can see
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py doc_url doc <id> edit>");
await page.waitForLoadState("load", { timeout: 20_000 });
await page.screenshot({ path: "<task folder>/before-edit.png" });
// GATE: show who can see the file and the exact change (old text, new text, where); wait for Luis's yes
await page.click("<ref: document body at the insertion point>", { label: "place cursor" });
await page.keyboard.insertText("<approved text>");
```
Read-back: re-export as text and `readback.py --expect "<approved text>"`.
Approval: the people with access and the exact change. Prefer `suggest` when Luis does not own the file.

### google-drive-docs.comment - Add, reply to, resolve or delete a comment
Tier: T2
Recipe:
```js
await page.click("<ref: text to comment on>", { clickCount: 3, label: "select passage" });
await page.keyboard.press("ControlOrMeta+Alt+m");
await page.waitForSelector("<ref: comment box>", { state: "visible", timeout: 10_000 });
await page.fill("<ref: comment box>", "<approved comment>");
console.log(await page.snapshot());
// GATE: show the comment, the passage and any @-mentioned person (they get an email); wait for Luis's yes
await page.click("<ref: Comment button>", { label: "post comment" });
```
Read-back: open the comment history (`ControlOrMeta+Alt+Shift+a`) and `--expect "<comment>"`.
Approval: the exact comment and who it notifies. Resolve, re-open and delete need their own yes.

### google-drive-docs.suggest - Suggest an edit
Tier: T2
Recipe:
```js
await page.keyboard.press("ControlOrMeta+Alt+Shift+x");
await page.waitForTimeout(1_000);
console.log(await page.snapshot());
// GATE: show the exact suggestion and the file's owner; wait for Luis's yes
await page.click("<ref: document body at the insertion point>", { label: "place cursor" });
await page.keyboard.insertText("<approved suggestion>");
```
Read-back: re-export as text and `--expect "<approved suggestion>"`; the suggestion shows in the margin.
Approval: the suggestion verbatim.

### google-drive-docs.share - Share with a person
Tier: T2
Recipe:
```js
await page.click("<ref: Share button>", { label: "open share dialog" });
await page.waitForSelector("loc=role:dialog", { state: "visible", timeout: 10_000 });
await page.fill("<ref: Add people field>", "<address>");
await page.click("<ref: role menu: Viewer, Commenter or Editor>", { label: "choose role" });
console.log(await page.snapshot());
// GATE: show the address, the role, whether Notify people is ticked, and the message; wait for Luis's yes
await page.click("<ref: Send or Share>", { label: "share file" });
```
Read-back: reopen Share, `--expect "<address>"` with the role.
Approval: address, role, notify on or off, message. Editors can re-share by default (doc).

### google-drive-docs.change-access - Change general access, roles, ownership or stop sharing
Tier: T2
Recipe:
```js
await page.click("<ref: Share button>", { label: "open share dialog" });
await page.waitForSelector("loc=role:dialog", { state: "visible", timeout: 10_000 });
console.log(await page.snapshot());
// GATE: show the current access and the new access (for example Restricted -> Anyone with the link, Viewer); wait for Luis's yes
await page.click("<ref: the approved option>", { label: "change access" });
await page.click("<ref: Done or Save>", { label: "save access" });
```
Read-back: reopen Share, `--expect "<new access>"`.
Approval: old and new access verbatim. "Anyone with the link" or "Public" makes the file
public: Luis's yes must name that.

### google-drive-docs.upload - Upload a file
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py drive_folder <folder id>>");
console.log(await page.snapshot());
// GATE: show the local file, its size and the target folder (and who can see that folder); wait for Luis's yes
const chooserPromise = page.waitForFileChooser({ timeout: 10_000 });
await page.keyboard.press("Alt+c");
await page.keyboard.press("u");
const fileChooser = await chooserPromise;
await fileChooser.setFiles("<task folder>/<file>");
```
Read-back: `drive_search 'title:"<file name>"'`, `--expect "<file name>"`.
Approval: file, size, target folder and its sharing.

### google-drive-docs.trash - Move to Trash
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: list each file, its owner and the count; wait for Luis's yes
await page.click("<ref: selected file row>", { label: "select file" });
await page.keyboard.press("Delete");
```
Read-back: `drive_view trash`, `--expect "<file name>"`.
Bulk: yes
Approval: the list and the count. A shared file in Trash disappears for its collaborators too.

### google-drive-docs.restore-version - Restore an older version
Tier: T2
Recipe:
```js
await page.keyboard.press("ControlOrMeta+Alt+Shift+h");
await page.waitForTimeout(3_000);
await page.click("<ref: version entry>", { label: "open version" });
console.log(await page.snapshot());
// GATE: show the version's date and author, and that it replaces the current text for everyone; wait for Luis's yes
await page.click("<ref: Restore this version>", { label: "restore version" });
```
Read-back: re-export as text and `--expect "<a line only in the restored version>"`.
Approval: the version date and author.

## Stop and hand over

Common §6 applies. Docs-specific: "You need access" or "Request access" means the file
is not Luis's: never press Request access without a yes (it emails the owner). "This
document has reached the comment limit" and "can only be edited on up to 100 open tabs"
are limits, not errors to work around.

## Pacing

At most 25 exports or downloads per task; 3 s or more between writes; one editor
tab per file. A file can be shared with at most 600 addresses (doc).

## Research

- Make a copy, download, autosave: https://support.google.com/docs/answer/49114 (read 2026-10-01).
- Drive search operators: https://support.google.com/drive/answer/2375114 (read 2026-10-01).
- Drive keyboard shortcuts (`F2`, `Ctrl+Alt+m`, `Ctrl+Alt+s`, `Alt+c` then `u`): https://support.google.com/drive/answer/2563044 (read 2026-10-01).
- Docs keyboard shortcuts (comments, suggesting, version history): https://support.google.com/docs/answer/179738 (read 2026-10-01).
- Sharing, roles, 600 addresses, inherited folder access: https://support.google.com/drive/answer/2494822 (read 2026-10-01).
- Comments: https://support.google.com/docs/answer/65129 (read 2026-10-01).
- Trash, 30 days: https://support.google.com/drive/answer/1716222 (read 2026-10-01).
- Not documented (`obs`): the `/export?format=` and `/export/<fmt>` links, `docs.new`,
  `sheets.new`, `slides.new`, and the Drive view URLs. Not checked: Sheets and Slides
  shortcut pages, suggestion accept/reject, version history help.
