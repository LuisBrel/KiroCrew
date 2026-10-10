# YouTube and YouTube Studio site pack

Browser recipes for YouTube and Luis's YouTube Studio. Read `references/sites/common.md`
first. Fallback: `gapi yt` (`google-workspace` skill), which also holds what the
browser cannot reach cheaply (YouTube Analytics queries).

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
Notes: history is private viewing data: report only what was asked.

### youtube.studio-view - Studio dashboard, Content list, comments or analytics
Tier: T0
Link: `studio_url dashboard`, `studio_url analytics|comments <video id>` (obs); documented path: Studio, Content
Recipe:
```js
await reuseOrGoto(page, "<urls.py studio_url dashboard>");
await page.waitForLoadState("load", { timeout: 30_000 });
console.log(await page.snapshot());
```
Notes: for numbers over time, `gapi yt analytics` costs fewer tokens than reading charts.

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
await page.click("<ref: More (...) under the video>", { label: "more actions" });
await page.click("<ref: Save>", { label: "open save menu" });
await page.click("<ref: Create new playlist>", { label: "new playlist" });
await page.fill("<ref: playlist name>", "<name>");
await page.selectOption("<ref: privacy select>", { label: "Private" });
await page.click("<ref: Create>", { label: "create playlist" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `yt_feed playlists`, `--expect "<name>"`, and the playlist shows Private.
Notes: if the privacy control is not a select, click the Private option's ref instead.

### youtube.playlist-add-remove - Add to or remove from a private playlist
Tier: T1
Recipe:
```js
await page.click("<ref: More (...) under the video>", { label: "more actions" });
await page.click("<ref: Save>", { label: "open save menu" });
await page.click("<ref: checkbox of the private playlist>", { label: "toggle playlist" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `yt_playlist <list id>`, `--expect` (or `--absent`) `"<video title>"`.
Notes: on a public or unlisted playlist this is visible to others: use `playlist-visibility` rules (T2).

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
Read-back: snapshot shows "Subscribed" (or "Subscribe"), `--expect "<state>"`.
Approval: the channel and the exact change.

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
