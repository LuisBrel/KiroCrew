# YouTube and YouTube Studio site pack

Browser recipes for YouTube and YouTube Studio. Read `references/sites/common.md`
first. Personal Crew Radar uses Ego Lite through local Laya for every YouTube
read and page handoff. Do not use `gapi yt`, a YouTube API, Atom feeds,
third-party scraping services, hidden endpoints, or an alternate YouTube data
transport for Radar. If Ego Lite cannot verify a visible page, stop and report it.

Personal Crew Radar's YouTube panel covers discovery, viewer-library review and
tracked-channel checks. These existing Studio recipes remain separate browser
workflows; Creator Studio management and publishing are not part of Radar or its
scheduled lanes.

## Bounded public-data report

For a small, finite list of public video, channel or playlist URLs, follow the
[ego(lite) YouTube scraper workflow](https://lite.ego.app/solutions/youtube-scraper):
use the visible page in an authorized browser Space, copy only fields the current
page actually displays, and return Markdown or CSV rows with the source URL,
check time and access status. Keep unavailable fields explicit; never infer
counts or claim a partial playlist is complete. Stop and report a sign-in,
consent, age, region, CAPTCHA or rate-limit gate for Luis to handle. Do not bypass
the gate, download media, engage with videos, or expand beyond the URL list he
provided. Keep collection bounded to the user-selected pages and the small
tracked-channel batch configured by Radar. If a requested task exceeds
visible-page limits, report the gap and wait for a smaller list; do not switch
to another transport.

## Before you start

- YouTube's Terms do not allow access "using any automated means (such as robots,
  botnets or scrapers)" except as robots.txt or written permission allow, and its
  fake-engagement policy bans anything that "artificially increases the number of
  views, likes, comments, or other metrics ... by using automatic systems". So every
  like, subscribe and comment is Luis's own, approved one at a time (T2), never in
  bulk, and reading stays at a viewer's pace.
- Confirm the signed-in channel (avatar menu) before any T1 or T2 action: a comment
  from an account without a channel creates one (doc).
- Build links with `python3 tools/sites/urls.py yt_search|yt_watch|yt_playlist|yt_channel|yt_feed|studio_url`.
- Player shortcuts (`k` pause, `c` captions, `j`/`l` seek) work after a click on the
  player (doc). Pause playback when reading a page so a video is not left playing.

## Actions

### youtube.search - Search
Tier: T0
Link: `yt_search "<query>"` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_search 'linear algebra lecture'>");
await page.waitForLoadState("load", { timeout: 20_000 });
const hits = await page.evaluate(() => [...document.querySelectorAll("a#video-title")].slice(0, 15).map((a) => ({
  title: a.textContent.trim(), href: a.href })));
console.log({ hits });
```
Notes: `a#video-title` is `obs`; use the snapshot when it returns nothing.

### youtube.watch - Open a video and read its details
Tier: T0
Link: `yt_watch <id> t=<seconds>` (obs; the documented path is Share, "Start at")
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_watch dQw4w9WgXcQ>");
await page.waitForLoadState("load", { timeout: 20_000 });
await page.click("<ref: video player>", { label: "focus player" });
await page.keyboard.press("k");
const info = await page.evaluate(() => ({
  title: document.querySelector("h1")?.innerText ?? null,
  channel: document.querySelector("#owner #channel-name")?.innerText ?? null,
  description: document.querySelector("#description")?.innerText.slice(0, 5000) ?? null }));
console.log(info);
```
Notes: `k` pauses the player (doc). The selectors are `obs`.

### youtube.transcript - Read the transcript
Tier: T0
Recipe:
```js
await page.click("<ref: description '...more'>", { label: "expand description" });
await page.click("<ref: Show transcript>", { label: "show transcript" });
await page.waitForSelector("ytd-transcript-segment-renderer", { state: "attached", timeout: 15_000 });
const lines = await page.evaluate(() => [...document.querySelectorAll("ytd-transcript-segment-renderer")]
  .map((s) => s.innerText.replace(/\s+/g, " ").trim()));
console.log({ count: lines.length, text: lines.join("\n").slice(0, 60000) });
```
Notes: "Show transcript" sits in the description and exists only when the video has
captions (doc). The segment tag is `obs`. A transcript is far cheaper to read than the
watch page snapshot.

### youtube.captions - Turn captions on or off
Tier: T0
Recipe:
```js
await page.click("<ref: Subtitles/closed captions (c) button>", { label: "toggle captions" });
await page.waitForTimeout(1_000);
console.log(await page.snapshot());
```
Notes: a player toggle only. Caption style under Settings, Subtitles/CC, Options is a
setting and not part of this action.

### youtube.channel - Open a channel
Tier: T0
Link: `yt_channel @<handle> videos|shorts|streams|playlists|about` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_channel @<handle> videos>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```
Notes: On 2026-11-29, a read-only check of the public NASA Videos tab showed
`ytd-rich-item-renderer` cards with the title in
`.ytLockupMetadataViewModelTitle` and visible metadata in
`yt-content-metadata-view-model`. The thumbnail's text was a duration, not the
title. Radar's shared Laya executor handles this layout. On the same date a
read-only NASA Shorts check required one bounded scroll to reveal titles in
`.shortsLockupViewModelHostOutsideMetadataEndpoint`; a Live-tab check returned
three visible cards. These are single-channel observations, not completeness
guarantees. Each read extracts only the current viewport after any scroll.

### youtube.playlist-view - Open a playlist
Tier: T0
Link: `yt_playlist <list id>` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_playlist <list id>>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot({ scope: "full_page" }));
```

### youtube.library-feeds - History, subscriptions, liked videos, Watch later
Tier: T0
Link: `yt_feed history|subscriptions|playlists|liked|watch_later` (obs)
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_feed watch_later>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```
Notes: history is private viewing data: report only what was asked. On
2026-11-30, visible liked-video and history cards used
`yt-lockup-view-model` with `.ytLockupMetadataViewModelTitle`; Radar's
extractor returned a bounded viewport subset. Empty results do not establish
that a list is empty or that the account identity has been verified.

### youtube.studio-view - Studio dashboard, Content list, comments or analytics
Tier: T0
Link: `studio_url dashboard`, `studio_url analytics|comments <video id>` (obs); documented path: Studio, Content
Recipe:
```js
await reuseOrGoto(page, "<urls.py studio_url dashboard>");
await page.waitForLoadState("load", { timeout: 30_000 });
console.log(await page.snapshot());
```
Notes: Analytics is outside Personal Crew Radar. Review it in the visible Studio UI.

### youtube.watch-later-add - Save to Watch later
Tier: T1
Recipe:
```js
await page.click("<ref: More (...) under the video>", { label: "more actions" });
await page.click("<ref: Save>", { label: "open save menu" });
await page.click("<ref: Watch later checkbox>", { label: "save to watch later" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `yt_feed watch_later`, `--expect "<video title>"`.

### youtube.playlist-create-private - Create a private playlist
Tier: T1
Recipe:
```js
await page.click("<ref: Save to playlist on the exact video>", { label: "open save menu" });
await page.click("<ref: Create a new playlist>", { label: "new playlist" });
await page.fill("<ref: Choose a title>", "<name>");
// Snapshot and verify that visibility says Private before creating.
await page.click("<ref: Create in new playlist dialog>", { label: "create playlist" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `yt_feed playlists`, confirm the exact name and Private, then open the playlist and confirm the selected video.
Notes: observed 2026-11-30 in Ego Lite. The library's global Create menu did not offer playlists; the video's Save flow created the private playlist with that video. Never retry an uncertain Create; inspect the library first.

### youtube.playlist-rename-private - Rename a private playlist
Tier: T1
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_playlist exact playlist id>");
console.log(await page.snapshot());
await page.click("<ref: Edit playlist>", { label: "edit playlist" });
await page.fill("<ref: Choose a title>", "<new title>");
// Snapshot and verify the exact target, new title and Private visibility before Save.
await page.click("<ref: Save in edit dialog>", { label: "save playlist title" });
await page.reload({ timeout: 30_000, waitUntil: "domcontentloaded" });
console.log(await page.snapshot());
```
Read-back: after reload, check exact playlist ID, new title and Private visibility; an uncertain Save must be inspected before any retry.
Notes: observed and verified after reload in an owner-authorized private disposable playlist on 2026-11-30.

### youtube.playlist-reorder-private - Move a video to the top or bottom of a private playlist
Tier: T1
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_playlist exact playlist id>");
console.log(await page.snapshot());
await page.click("<ref: Action menu for the exact video>", { label: "open video menu" });
await page.click("<ref: Move to top or Move to bottom>", { label: "reorder test video" });
await page.reload({ timeout: 30_000, waitUntil: "domcontentloaded" });
console.log(await page.snapshot());
```
Read-back: after reload, confirm the exact playlist, its Private visibility and the order of the intended video IDs.
Notes: moves to the top and bottom were verified after reload on an owner-authorized private disposable playlist on 2026-11-30; the panel's library rows were fixtures during that test. Arbitrary positions have not been live verified. Never repeat an uncertain move before reading the current order.

### youtube.playlist-add-remove - Add to or remove from a private playlist
Tier: T1
Recipe:
```js
await page.click("<ref: Save to playlist on the exact video>", { label: "open save menu" });
// Snapshot; select the unique exact private playlist only if it is Not selected.
await page.click("<ref: exact private playlist>", { label: "add to playlist" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `yt_playlist <list id>`, verify the exact video after adding; for removal verify it is absent after a fresh reload.
Notes: observed 2026-11-30 in Ego Lite. To remove, open the exact video's Action menu on the exact private playlist, select the uniquely labeled Remove from that playlist, and reload to verify. On a public or unlisted playlist this is visible to others: use `playlist-visibility` rules (T2). A click receipt alone is not a successful change.

The playlist page also exposes an **Add videos** picker. Its accessible result
does not itself expose a video ID. Radar's native add executor identifies the
picker as the exact page's child frame through Ego Lite's documented CDP
interface, and verifies that the sole visible option's `i.ytimg.com/vi/VIDEO_ID/`
thumbnail matches the reviewed video, both before selection and immediately
before the final add. It rechecks the resulting playlist after reload. A live
owner-authorized test added a video and restored the test playlist on 2026-11-30.
If frame linkage, thumbnail identity, selection, or post-write state is
ambiguous, stop; never repeat an uncertain add. The separate save menu's title
alone does not bind it to a playlist ID and must not be used for automated adds.

### youtube.playlist-visibility - Make a playlist public or unlisted, or edit a public one
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_playlist <list id>>");
console.log(await page.snapshot());
// GATE: show the playlist, its current and new visibility (or the change to a public playlist); wait for Luis's yes
await page.click("<ref: privacy drop-down below the title>", { label: "open privacy" });
await page.click("<ref: Public / Unlisted / Private>", { label: "set visibility" });
```
Read-back: reload the playlist, `--expect "<new visibility>"`.
Approval: playlist name, old and new visibility. A channel can create only so many public playlists a day (doc).

### youtube.playlist-delete - Delete a playlist
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py yt_playlist <list id>>");
console.log(await page.snapshot());
// GATE: show the playlist name and video count; it cannot be restored; wait for Luis's yes
await page.click("<ref: More (...) on the playlist>", { label: "playlist menu" });
await page.click("<ref: Delete playlist>", { label: "delete playlist" });
await page.click("<ref: Delete (confirm)>", { label: "confirm delete" });
```
Read-back: `yt_feed playlists`, `--absent "<name>"`.
Approval: the playlist and its video count.

### youtube.like - Like, dislike or undo
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: show the video title and channel and the choice (like, dislike, undo); wait for Luis's yes
await page.click("<ref: like or dislike button>", { label: "rate video" });
```
Read-back: snapshot shows the button pressed (`aria-pressed`), `--expect "<button state>"`; a like also lands in `yt_feed liked`.
Approval: the video and the choice. One video per yes.

### youtube.subscribe - Subscribe, unsubscribe or set the bell
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: show the channel and the change (subscribe, unsubscribe, bell: all, personalized, none); wait for Luis's yes
await page.click("<ref: Subscribe / Subscribed button>", { label: "change subscription" });
```
Read-back: reload the exact channel page and check "Subscribed" (or the exact channel's "Subscribe" button).
Approval: the channel and the exact change.
Notes: observed 2026-11-30 in an owner-authorized Ego Lite test. The subscribed button opened a notification menu; Unsubscribe opened a confirmation dialog naming the channel. Check that exact name before confirming. Never repeat an uncertain change before reading current state.

### youtube.recommendation-feedback - Mark a video or channel as not interesting
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: show the exact video/channel and the selected feedback; wait for Luis to apply it.
// Radar's local mute is separate and can be applied locally without changing YouTube.
await task.handOff();
// Luis chooses "Not interested" for a video or "Don't recommend channel" for a channel.
await page.waitForTimeout(1_000);
console.log(await page.snapshot());
```
Read-back: inspect the exact target's menu/state or the YouTube feedback confirmation.
Record the Radar proposal as confirmed only after Luis reports or the page confirms the native action.
Approval: the exact video or channel and the exact feedback action. The recipe never clicks a
recommendation-feedback control itself; Luis applies the account-level change in YouTube.

### youtube.comment - Post, reply to, edit or delete a comment
Tier: T2
Recipe:
```js
await page.click("<ref: Add a comment box>", { label: "open comment box" });
await page.fill("<ref: comment input>", "<approved comment, read from a file>");
console.log(await page.snapshot());
// GATE: show the video, the exact comment (or the reply and its parent), and the posting channel; wait for Luis's yes
await task.handOff();   // Luis clicks Comment; or, if he said "you click it": await page.click("<ref: Comment button>", { label: "post comment" })
```
Read-back: the comment appears under the video by Luis's channel, `--expect "<first words of the comment>"`.
Approval: the video, the exact text, the channel. Edit and delete (More on the comment) need their own yes.

### youtube.studio-upload - Upload a video
Tier: T2
Link: `studio_url upload` (obs); documented path: Studio, CREATE, Upload videos
Recipe:
```js
await reuseOrGoto(page, "<urls.py studio_url upload>");
await page.waitForLoadState("load", { timeout: 30_000 });
console.log(await page.snapshot());
// GATE: show the file, title (max 100), description (max 5,000), audience (made for kids or not: Luis decides), and visibility (Private unless he says otherwise); wait for Luis's yes
const chooserPromise = page.waitForFileChooser({ timeout: 10_000 });
await page.click("<ref: Select files>", { label: "choose video file" });
const fileChooser = await chooserPromise;
await fileChooser.setFiles("<task folder>/<video file>");
```
Read-back: Studio, Content: the video is listed with the approved title and visibility, `--expect "<title>"`.
Approval: file, title, description, audience, visibility. The details are then filled
with `page.fill` and Luis clicks Save. Closing the window before Visibility saves the
video as private (doc).

### youtube.studio-edit-details - Edit a video's title, description or thumbnail
Tier: T2
Link: `studio_url edit <video id>` (obs); documented path: Studio, Content, the video
Recipe:
```js
await reuseOrGoto(page, "<urls.py studio_url edit <video id>>");
await page.waitForLoadState("load", { timeout: 30_000 });
console.log(await page.snapshot());
// GATE: show the field, old value and new value; wait for Luis's yes
await page.fill("<ref: Title or Description field>", "<approved value>");
await page.click("<ref: Save>", { label: "save details" });
```
Read-back: reload the edit page, `--expect "<approved value>"`.
Approval: field, old value, new value. A custom thumbnail needs a verified account (doc).

### youtube.studio-visibility - Change a video's visibility or schedule it
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py studio_url dashboard>");
console.log(await page.snapshot());
// GATE: show the video, its current and new visibility (Public, Unlisted, Private, or Schedule with date and zone); wait for Luis's yes
await page.click("<ref: Visibility down arrow on the video row>", { label: "open visibility" });
await page.click("<ref: the approved option>", { label: "set visibility" });
await page.click("<ref: Save>", { label: "save visibility" });
```
Read-back: Content list shows the new visibility, `--expect "<new visibility>"`.
Approval: video, old and new visibility. Only Public appears in search and subscriber feeds (doc).

## Stop and hand over

Common §6 applies; after a CAPTCHA or "confirm you're not a bot" page, no more YouTube
calls this session. Also stop on "Your ability to comment is paused" (up to 24 hours,
doc), a daily upload or thumbnail limit message, a strike, warning or Community
Guidelines notice, or a phone-verification prompt.

## Pacing

These limits are this pack's own (YouTube publishes no numeric rate): at most 3
comments, 5 likes and 5 subscription changes per session, each 60 s or more apart; at
most 30 watch-page loads per task; transcripts one video at a time. Never repeat the
same comment text on several videos (YouTube's spam policy names exactly that).

## Research

- Terms of Service, automated access and engagement manipulation: https://www.youtube.com/t/terms (read 2026-10-01).
- Spam policy (comment spam, automated mass-production): https://support.google.com/youtube/answer/2801973 (read 2026-10-01).
- Fake engagement policy (automatic systems, strikes): https://support.google.com/youtube/answer/3399767 (read 2026-10-01).
- Keyboard shortcuts (click the player first): https://support.google.com/youtube/answer/7631406 (read 2026-10-01).
- Share and "Start at": https://support.google.com/youtube/answer/57741 (read 2026-10-01).
- Embed player parameters (`start`, `end`, `list`): https://developers.google.com/youtube/player_parameters (read 2026-10-01).
- Show transcript: https://support.google.com/youtube/answer/15930243 (read 2026-10-01).
- Captions: https://support.google.com/youtube/answer/100078 (read 2026-10-01).
- Playlists (create, save, delete, daily public limit): https://support.google.com/youtube/answer/57792 and https://support.google.com/youtube/answer/3127309 (read 2026-10-01).
- Like and dislike: https://support.google.com/youtube/answer/6083270 (read 2026-10-01).
- Subscribe and the bell: https://support.google.com/youtube/answer/3382248 and https://support.google.com/youtube/answer/4489286 (read 2026-10-01).
- Comments (post, edit, delete, pause up to 24 h): https://support.google.com/youtube/answer/6000964 (read 2026-10-01).
- Studio upload (15 at a time, title 100, description 5,000, closing saves as private): https://support.google.com/youtube/answer/57407 (read 2026-10-01).
- Upload length and size: https://support.google.com/youtube/answer/71673 (read 2026-10-01).
- Edit details and thumbnails: https://support.google.com/youtube/answer/57404 and https://support.google.com/youtube/answer/72431 (read 2026-10-01).
- Visibility: https://support.google.com/youtube/answer/157177 (read 2026-10-01).
- Not documented (`obs`): the `/watch?v=` `t=` and `index=` parameters, `/results`,
  `/feed/*`, `@handle` tabs, Studio video paths, and the page element names.
