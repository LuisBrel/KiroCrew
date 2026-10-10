# Formatting: write, preview, insert, verify, approve, post

LinkedIn's post and comment boxes take plain text. There is no bold button, and
markdown such as `**this**` posts with the asterisks showing. Bold and italics
exist only as Unicode look-alike letters, and spacing survives only when each
line reaches the editor as its own line. Every past breakage of spacing, line
breaks, bold, italics or "fonts" is listed in §8 with the check that now catches
it. One tool does all the text work: `tools/linkedin/format_post.py`. It is
offline and needs no browser.

Paths: `../../data/linkedin/` is the desk folder relative to this skill; in an
ego-browser script use the absolute path that `python3 tools/linkedin/state.py where`
prints, written below as `<desk>`.

## 1. The flow

1. **Write** the source draft `../../data/linkedin/drafts/<slug>.md` in the syntax of §2.
2. **Format and preview.** This writes the exact text to insert, and the paste
   fallback, and prints counts, warnings and the text itself:

   ```bash
   python3 tools/linkedin/format_post.py ../../data/linkedin/drafts/<slug>.md --out ../../data/linkedin/drafts/<slug>.txt --html ../../data/linkedin/tmp/paste.html --preview
   ```

   Exit 4 means refused (a font outside §5, over the length limit, or empty):
   fix the source and run it again. Every `WARN` line is either fixed or shown to
   the user. From here on `<slug>.txt` is the post: never edit it by hand, edit
   the `.md` and format again.
3. **Lint** the formatted file, not the source:
   `python3 tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt` (Gate 3).
4. **Approve the text.** Show the preview block verbatim at Gate 4.
5. **Insert** with M1 (§6). On MISMATCH clear the composer
   (`references/linkedin/browser-ops.md` §4.5) and use M2. Two failed methods: stop
   and give the user the text (`references/linkedin/browser-ops.md` Appendix A).
6. **Read back and verify** (§7). Anything but `MATCH` stops the publish.
7. **Approve the post.** The final confirmation and the Post click follow
   `references/linkedin/browser-ops.md` §4.7: the user clicks Post unless they said
   "you click it" for this post. Nothing in this file publishes.

Comments and replies use the same steps with `--surface comment` and a
`<slug>.comment.md` source. A headline or About text uses `--surface headline` or
`--surface about`; the user pastes those into their profile themselves.

## 2. Source syntax

| You write | LinkedIn gets |
|---|---|
| `**bold**` | 𝗯𝗼𝗹𝗱 (sans-serif bold letters and digits) |
| `*italic*` | 𝘪𝘵𝘢𝘭𝘪𝘤 (digits stay plain: Unicode has no sans-serif italic digits) |
| `***bold-italic***` | 𝙗𝙤𝙡𝙙-𝙞𝙩𝙖𝙡𝙞𝙘 (digits use the bold ones) |
| `# Heading` (any level) | the heading text as a bold line |
| `- item`, `* item`, `+ item` | `- item` |
| `1. item`, `1) item` | `1. item` |
| two or more leading spaces, or a tab | one em space (U+2003) per level, up to 3: LinkedIn strips ASCII indentation |
| one or more blank lines | exactly one blank line; none at the start or end |
| trailing spaces or tabs; a tab inside a line | removed; a single space |
| CRLF, CR, U+2028, U+2029 | LF |
| non-breaking space; zero-width space, word joiner, BOM, soft hyphen | a plain space; removed |

Never touched: URLs (including `_` and `*` inside them), e-mail addresses,
`#hashtags`, `@mentions`, `` `inline code` `` and emoji. A marker around one of
them is dropped and the token stays plain, because styled tags and links do not
match search or open. Emphasis works within one line; an unpaired `**` stays as
typed and is reported. `_underscores_` are not emphasis here: write `*italic*`.

Formatting twice gives the same text as formatting once, so the formatted `.txt`
can be fed back in (that is how `--html` is rebuilt from it).

## 3. Lengths and how they are counted

| Surface | Limit | Status |
|---|---|---|
| `post` | 3,000 | LinkedIn Help [a528176](https://www.linkedin.com/help/linkedin/answer/a528176/) |
| `comment` | 1,250 | observed; sources range 1,250 to 1,750, so 1,250 is the safe one |
| `headline` | 220 | observed |
| `about` | 2,600 | observed |
| `message` | 8,000 | observed; counted only, this skill never sends messages |

The formatter counts **UTF-16 code units**, the unit a JavaScript character
counter uses: a styled letter and most emoji cost 2, a flag or a skin-tone emoji
4 or more. Sources disagree on what LinkedIn counts; this is the strictest
reading, and the one that matches a formatter that warns styled letters "may
count as 2" (§9). `lint_post.py` (FMT004) uses the same count. Line breaks,
spaces, hashtags and URLs count at full length.

## 4. The "see more" fold

LinkedIn does not publish where it cuts a post. Independent measurements put it
at about 210 characters on desktop, about 140 on mobile, and about 3 displayed
lines, where a blank line uses one of them. The formatter warns when the first
paragraph (the hook) is longer than 140 units or than 3 lines; `lint_post.py`
keeps its own 200-character hook checks (HOOK001, HOOK002). The About section
shows about 300 characters before its "See more".

## 5. Fonts: an allow-list, used sparingly

Allowed: sans-serif bold, sans-serif italic and sans-serif bold-italic, made only
by the formatter from `**`, `*` and `***`. Refused with exit 4 and the character
named: serif bold or italic, script, fraktur, double-struck, monospace, plain
sans-serif look-alikes, circled or other enclosed letters, fullwidth letters,
small caps, and combining underline or strike-through. Rare alphabets render as
boxes on some phones.

Accented letters (á é í ó ú ñ ü) have no styled form in Unicode. They stay plain
inside a styled run, and the formatter lists them. Decomposing them into a styled
base letter plus a combining accent was rejected: the accent sits misaligned in
many fonts and screen readers read it as a separate symbol.

**Use sparingly.** Screen readers announce each styled letter by its Unicode name
("mathematical sans-serif bold capital H") or skip it, and search does not match
it. So: at most 3 styled runs and 80 styled letters per post; never style names,
hashtags, mentions, links, numbers someone must read aloud correctly, or a whole
paragraph. Plain text is the default; one bold phrase in the hook is the typical
use. Past the budget the formatter warns and `lint_post.py` rejects (FMT006).

## 6. Inserting the text (ego-browser 2.0.0)

Every call below is in `references/api.md`; run the script through
`python3 tools/run_ego.py --helpers --timeout 120` (router §3).

**M1, the default: one line at a time.** LinkedIn's editor turns each Enter into a
new block and keeps an empty block as a blank line, so line breaks reach the
model exactly as written. A single paste of `\n\n` text is what collapsed blank
lines before (§8, Q3).

```js
const fs = await import("node:fs/promises");
const text = await fs.readFile("<desk>/drafts/<slug>.txt", "utf8");
const lines = text.split("\n");
await page.click("<composer ref>", { label: "focus the composer" });
await page.waitForFunction(() => !!document.activeElement?.closest(".ql-editor"), null, { timeout: 5_000 });
for (const [i, line] of lines.entries()) {
  if (line) await page.keyboard.insertText(line);
  if (/[#@][^\s#@]+$/.test(line)) await page.keyboard.insertText(" ");
  if (i < lines.length - 1) await page.keyboard.press("Enter");
}
await page.waitForTimeout(2_000);
const readback = await page.evaluate(await fs.readFile("<skill>/tools/linkedin/composer_readback.js", "utf8"));
await fs.writeFile("<desk>/tmp/readback.json", JSON.stringify(readback));
console.log(await page.snapshot());
```

- Wait for focus before the first character; typing into a field that is still
  taking focus is what swallowed first characters (Q10).
- A line that ends in a `#tag` or `@name` gets a space before Enter, so Enter
  closes the suggestion list instead of picking a suggestion (Q17). The readback
  ignores trailing spaces.
- Never press `Ctrl+Enter` or `Cmd+Enter`: on some LinkedIn surfaces it submits.
- The 2-second wait lets the editor finish its asynchronous re-render before the
  readback (Q18).

**M2, the fallback: one native paste with an HTML flavour.** Clear the composer
first (`references/linkedin/browser-ops.md` §4.5), then:

```js
const html = await fs.readFile("<desk>/tmp/paste.html", "utf8");
await page.keyboard.paste({ text, html });
```

`paste.html` holds one `<p>` per line and `<p><br></p>` for each blank line, the
block shape the editor keeps. Then wait, read back and verify exactly as in M1.

**Never write the post through `page.evaluate`** (no `innerHTML`, `textContent`,
`execCommand` or Quill `setContents`): the page can look right while the model
LinkedIn posts is wrong, and the Post button can stay disabled (Q5).
`page.evaluate` is read-only in this desk.

## 7. Read back and verify

```bash
python3 tools/linkedin/format_post.py --verify ../../data/linkedin/drafts/<slug>.txt --readback ../../data/linkedin/tmp/readback.json
```

`tools/linkedin/composer_readback.js` reads the focused editor (or the one in the
open dialog), and returns both the editor model's text and the DOM, one line per
block. Both must equal the formatted file. The verdict is `MATCH` (exit 0) or
`MISMATCH` (exit 3) with the reason, such as "blank lines collapsed", "styled
letters changed or were lost" or "first character swallowed", and a diff in which
invisible characters show as `<U+XXXX>`.

Ignored, and nothing else: line endings, trailing spaces, trailing newlines at the
end, and Unicode canonical equivalence (NFC). Kept and compared: every blank line,
every styled letter, straight versus curly quotes, non-breaking and zero-width
characters, and the first character. A `MISMATCH` means clear the composer and
move to the next method; never publish and fix afterwards.

## 8. Known editor failures and what catches them

Q1 to Q16 and Q18 to Q21 come from this repository: the retired `html-template.md`
(verified 2026-08-06), the retired `rich_copy.py`, `references/linkedin/browser-ops.md`
§4.8, `references/linkedin/voice.md` §5 and `references/linkedin/templates/post-draft.md`.
Q17 is inferred, not observed. Each has a case in `tests/test_ego_linkedin_format.py`.

| # | Failure | Cause | Now |
|---|---|---|---|
| Q1 | `**bold**` posted with the asterisks | the box is plain text | converted; leftovers fail FMT001 |
| Q2 | bold or italic gone after Post | editor bold attributes and `<strong>` are not part of a plain post (inferred) | Unicode letters; readback reports "styled letters changed or were lost" |
| Q3 | blank lines collapsed | one paste of `\n\n`, or a literal `\n` typed | M1 one Enter per line; readback |
| Q4 | double gaps | a block ending in a newline plus two Enters; `innerHTML` with `join('\n')` | runs collapse to one blank line; readback |
| Q5 | DOM right, posted text wrong, Post disabled | `innerHTML` or `execCommand` writes | `page.evaluate` read-only; model and DOM both compared |
| Q6 | `\1\1\1` typed instead of the post | a regex backreference escaped into the injected script | no generated script carries post text |
| Q7 | list lines merged into one | `\n` inside one `<p>` in the pasted HTML | one `<p>` per line |
| Q8 | `* item` lines turned italic | an italic pattern that crossed lines | emphasis is per line; a bullet needs a space after `*` |
| Q9 | bold running across paragraphs | an unpaired `**` matched later text | per line; unpaired stays and is reported |
| Q10 | first character missing | typing before the field had focus | wait for focus; readback |
| Q11 | odd gaps, broken copy-paste | `&nbsp;` between hashtags, zero-width characters | converted or removed; FMT007; readback |
| Q12 | stray `\r` or paragraph separators | Windows CRLF, macOS clipboard U+2029 | normalised on both sides |
| Q13 | trailing whitespace | editor leftovers | stripped |
| Q14 | indentation lost | LinkedIn strips leading spaces | em space per level |
| Q15 | rejected "under" 3,000 | code points under-count styled letters and emoji | UTF-16 count; FMT004 |
| Q16 | hook cut mid-thought | first paragraph past the fold | fold warning; HOOK001, HOOK002 |
| Q17 | hashtag swapped or a mention created | Enter picks a suggestion (inferred) | space before Enter; readback |
| Q18 | checks pass, then the text changes | the editor re-renders asynchronously | 2-second wait before the readback |
| Q19 | mojibake on emoji and dashes | a shell clipboard round-trip | file read as UTF-8 inside the script; written without BOM or CRLF |
| Q20 | accented letter missing from a bold word | no styled form exists | plain fallback, reported |
| Q21 | a URL's `_` or `*` became styling | emphasis parsed inside the URL | URLs, tags, mentions and code are protected |

## 9. Sources and what is not verified

- Post limit, and that LinkedIn may limit automated or excessive posting:
  [LinkedIn Help a528176](https://www.linkedin.com/help/linkedin/answer/a528176/).
- Bold and italic are documented for articles only:
  [LinkedIn Help a522427](https://www.linkedin.com/help/linkedin/answer/a522427/publish-articles-on-linkedin?lang=en).
- Field limits, the ~210/~140 fold, emoji counting as 2:
  [AuthoredUp](https://authoredup.com/blog/linkedin-character-limit) and
  [Eden](https://eden.so/blog/linkedin-character-limits/). Eden says LinkedIn counts
  one per character; AuthoredUp says emoji count 2. The formatter takes the stricter.
- Plain-text post box, the ~3-line fold, "styled letters may count as 2":
  [BoldlyType LinkedIn formatter](https://boldlytype.com/linkedin-text-formatter).
  Its accessibility FAQ claims a post toolbar with native bold; its formatter page
  and LinkedIn's own help say otherwise, and the formatter does not rely on one.
- Screen readers and Unicode styles:
  [BoldlyType](https://boldlytype.com/blog/screen-reader-unicode-text-guide) and
  [BoldlyType on counts](https://boldlytype.com/blog/how-fancy-text-inflates-your-character-count).

Not verified, because this desk never runs against LinkedIn in its own tests:
that M1 keeps every blank line in today's editor, that the space-before-Enter
closes the suggestion list, and LinkedIn's exact counting unit. The readback is
the check that does not depend on any of them.
