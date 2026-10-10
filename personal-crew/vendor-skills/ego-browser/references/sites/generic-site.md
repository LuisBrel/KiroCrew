# Generic site pack

Browser recipes for any site without its own pack. Read `references/sites/common.md`
first. Before the browser, ask whether a cheaper and sanctioned route exists: the
site's own API, an RSS or Atom feed, or a plain fetch of a server-rendered page.
Use the browser when the page needs JavaScript, Luis's signed-in session, or a form.

## Before you start

- **Terms and robots.txt.** For one page Luis asked to see, just read it. For anything
  repeated (several pages, a listing, a sweep), read the site's terms and its
  `/robots.txt` first and follow them. robots.txt "is not a form of access
  authorization" (RFC 9309) either way: a sign-in wall or a paywall is never routed around.
- **Whose session.** Ego Lite is Luis's own browser profile: a site may show his
  private data, and anything submitted is submitted as him.
- Build URLs from the site's own links and forms; validate any id you splice in, and
  encode query text (Python `urllib.parse.quote`).

## Actions

### generic-site.open - Open a page
Tier: T0
Recipe:
```js
await reuseOrGoto(page, "<https URL>");
await page.waitForLoadState("load", { timeout: 30_000 });
console.log({ url: await page.url(), title: await page.title() });
console.log(await page.snapshot());
```

### generic-site.read-extract - Extract text or a table
Tier: T0
Recipe:
```js
const data = await page.evaluate(({ selector, limit }) =>
  [...document.querySelectorAll(selector)].slice(0, limit).map((n) => n.innerText.replace(/\s+/g, " ").trim()),
  { selector: "<css selector from the snapshot, e.g. main article, table tr>", limit: 50 });
console.log({ count: data.length, data });
```
Notes: `page.evaluate` extraction costs far fewer tokens than a full-page snapshot;
use `page.snapshot({ scope: "full_page" })` when the structure is unknown.

### generic-site.site-search - Use the site's search
Tier: T0
Recipe:
```js
await page.fill("<ref: search box>", "<query>");
await page.press("<ref: search box>", "Enter");
await page.waitForLoadState("load", { timeout: 30_000 });
console.log({ url: await page.url() });
console.log(await page.snapshot());
```
Notes: the resulting URL is usually reusable for the next query: build it instead of typing.

### generic-site.download - Download a file
Tier: T0
Recipe:
```js
const downloadPromise = page.waitForEvent("download", { timeout: 30_000 });
await page.click("<ref: download link>", { label: "download file" });
const download = await downloadPromise;
await download.saveAs("<task folder>/<file name>");
console.log({ saved: download.suggestedFilename(), failure: await download.failure() });
```
Notes: never open or run what you downloaded; executables and installers are out of scope (router).

### generic-site.screenshot - Take a screenshot
Tier: T0
Recipe:
```js
await page.screenshot({ path: "<task folder>/page.png", fullPage: true });
console.log({ saved: "<task folder>/page.png" });
```
Notes: screenshots can hold private data: keep them in the task folder and delete them at the end.

### generic-site.fill-no-submit - Fill a form without submitting it
Tier: T1
Recipe:
```js
await page.fill("<ref: field 1>", "<value 1>");
await page.selectOption("<ref: select>", { label: "<option>" });
const values = await page.evaluate(() => [...document.querySelectorAll("input, select, textarea")]
  .filter((e) => e.type !== "password" && e.type !== "hidden").map((e) => ({ name: e.name || e.id, value: e.value })));
console.log({ values });
```
Read-back: the printed values match what Luis gave, `readback.py --expect "<value>"`.
Notes: some forms save or submit on change (autosave, "instant" settings). If the page
shows "Saved" or navigates, treat it as `submit-form` (T2) and stop. Never fill a
password, card or one-time-code field.

### generic-site.sign-in - Sign in
Tier: T2
Recipe:
```js
console.log({ url: await page.url(), title: await page.title() });
// GATE: tell Luis which site wants a sign-in and why the task needs it; he signs in himself
await task.handOff();
```
Read-back: after Luis says he is in, resume with `await takeOverTaskSpace(<spaceId>)` and snapshot: `--expect "<an element only signed-in users see>"`.
Approval: Luis signs in with his own hands. The agent never types a username, password or code.

### generic-site.cookie-consent - Answer a cookie banner
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: show the banner's choices; pick only what Luis chose for this site (default suggestion: reject all, or necessary only)
await page.click("<ref: the chosen button>", { label: "answer cookie banner" });
```
Read-back: snapshot without the banner, `--absent "<banner heading>"`.
Approval: the site and the exact choice. Reading often works without answering: try that first.

### generic-site.submit-form - Submit a form
Tier: T2
Recipe:
```js
const values = await page.evaluate(() => [...document.querySelectorAll("input, select, textarea")]
  .filter((e) => e.type !== "password" && e.type !== "hidden").map((e) => ({ name: e.name || e.id, value: e.value })));
console.log({ values });
// GATE: show every field and value, the site, and what submitting does; wait for Luis's yes
await task.handOff();   // Luis clicks Submit; or, if he said "you click it": await page.click("<ref: Submit>", { label: "submit form" })
```
Read-back: the confirmation page or message, `--expect "<confirmation text>"`.
Approval: every field and value. Never submit twice: if unsure whether it went
through, read the page and ask.

### generic-site.post-or-comment - Post, comment, review or message
Tier: T2
Recipe:
```js
await page.fill("<ref: text box>", "<approved text, read from a file>");
console.log(await page.snapshot());
// GATE: show the site, the audience (public, a group, one person) and the exact text; wait for Luis's yes
await task.handOff();   // Luis clicks Post or Send
```
Read-back: the post or message shows under Luis's name, `--expect "<first words>"`.
Approval: the audience and the exact text, one post per yes.

### generic-site.upload - Upload a file
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: show the file, its size, the site and who will see it; wait for Luis's yes
const chooserPromise = page.waitForFileChooser({ timeout: 10_000 });
await page.click("<ref: upload button>", { label: "choose file" });
const fileChooser = await chooserPromise;
await fileChooser.setFiles("<task folder>/<file>");
```
Read-back: the uploaded file's name appears, `--expect "<file name>"`.
Approval: file, size, destination and audience.

### generic-site.buy - Buy, book or pay
Tier: T2
Recipe:
```js
console.log(await page.snapshot({ scope: "full_page" }));
// GATE: show item, quantity, total with taxes and fees, delivery, refund terms; Luis completes the payment himself
await task.handOff();
```
Read-back: the order confirmation, `--expect "<order number or confirmation>"`; never re-run a payment step.
Approval: the full order. The agent never types card numbers, CVCs or payment codes and never clicks Pay or Place order.

### generic-site.delete - Delete something
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: list what will be deleted, the count, and whether it can be restored; wait for Luis's yes
await page.click("<ref: Delete>", { label: "delete item" });
```
Read-back: the item is gone from its list, `--absent "<item name>"`.
Bulk: yes
Approval: the list and the count.

### generic-site.change-setting - Change an account or site setting
Tier: T2
Recipe:
```js
console.log(await page.snapshot({ scope: "full_page" }));
// GATE: show the setting, old value and new value; wait for Luis's yes
await page.click("<ref: new option>", { label: "change setting" });
await page.click("<ref: Save>", { label: "save setting" });
```
Read-back: reload the settings page, `--expect "<new value>"`.
Approval: setting, old value, new value. Security, privacy, email, password and payment settings: Luis changes those himself (hand off).

## Stop and hand over

Common §6 applies. Also stop on: an HTTP 403, 429 or 503 page (back off, do not
retry); a paywall or "subscribe to continue"; a site asking to install an extension,
an app or a certificate; a download that starts without being asked; a page asking
for permission to send notifications, use the camera, microphone or location.

## Pacing

At most 6 actions a minute, 2 s or more between navigations, at most 25 page loads per
site per task, one tab per site. On a 429, stop and tell Luis rather than waiting and
retrying. Follow a site's own published rate when it states one.

## Research

- RFC 9309, Robots Exclusion Protocol (not access authorization; most specific match;
  5xx means assume disallow; cache at most 24 hours): https://www.rfc-editor.org/rfc/rfc9309 (read 2026-10-01).
- Google, "unusual traffic" and reCAPTCHA as the signal of automated traffic: https://support.google.com/websearch/answer/86640 (read 2026-10-01).
- Pacing defaults follow the LinkedIn desk's §7 limits (`references/linkedin/browser-ops.md`).
