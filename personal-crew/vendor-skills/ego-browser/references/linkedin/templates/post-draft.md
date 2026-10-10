# Post Draft — how `../../data/linkedin/drafts/<slug>.txt` works

The draft file holds the post body and nothing else, because the linter and LinkedIn both read it verbatim.

## When to use

- After Gate 1 (`../../data/linkedin/briefs/<slug>.md` complete) and Gate 2 (falsification recorded).
- Before Gate 3 (`python tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt` must exit 0).
- This file is documentation. Do **not** copy it to `../../data/linkedin/drafts/`. What you create there is a `.txt` file containing only post text.

---

## 1. The one rule

`../../data/linkedin/drafts/<slug>.txt` contains **the exact characters that will be entered into the LinkedIn composer, and nothing else.** `tools/linkedin/format_post.py` writes it from the source `<slug>.md`: edit the `.md` and format again, never the `.txt` (`references/linkedin/formatting.md` §1).

Not allowed anywhere in the file:

| Forbidden | Why |
|---|---|
| YAML front-matter (`---` blocks) | The linter counts it as body text; you would publish it |
| Markdown in the `.txt`: `**bold**`, `_italics_`, backticks, `[text](url)`, `#` headings | LinkedIn renders it literally (voice.md section 5); in the `.md`, `format_post.py` converts `**bold**`, `*italic*`, lists and headings |
| Comments of any kind (`<!-- -->`, `#`, `//`) | There is no comment syntax in a LinkedIn post |
| Annotations like `[HOOK]`, `[STEEL-MAN]`, `<fold>`, `C3` | They are mental structure, not text |
| Notes to self, alternate versions, "TODO", two candidate hooks | Pick one before saving; alternates live in the brief |
| Character counts, linter output, source URLs (unless the user chose an in-body link) | Metadata belongs in the brief |
| Trailing whitespace, tabs, 2+ consecutive blank lines | Linter ERRORs |
| A `<slug>.txt.bak` or `<slug>-v2.txt` beside it | One slug, one draft file. Iterate in place. |

`format_post.py` writes it as UTF-8 with LF line endings and no trailing newline; do not re-save it in an editor.

```bash
# create it (slug must match the brief filename exactly)
# then check it
python tools/linkedin/lint_post.py ../../data/linkedin/drafts/2026-07-27-vllm-prefix-cache-math.txt
```

## 2. Where the metadata lives instead

| Metadata | Home |
|---|---|
| slug, subject, company, archetype, hook_pattern | `../../data/linkedin/briefs/<slug>.md` section 1 |
| thesis, reader takeaway, audience | brief sections 2-4 |
| every source URL, tier, retrieval date, ledger id | brief section 5 (claim ledger) |
| falsification record | brief section 6 |
| arithmetic and assumptions | brief section 7 |
| first comment text | brief section 13 |
| hashtag reasoning | brief section 14 (the final hashtags are the last line of the draft) |
| character count | computed by `add-post` from the `.txt` draft; recorded in `posts.jsonl` as `char_count` |
| approval, post URL, metrics | `../../data/linkedin/posts.jsonl` (see `references/linkedin/state-schema.md` section 6) |

Rule of thumb: if a reader on LinkedIn would not see it, it does not go in the `.txt`.

## 3. Visual skeleton

Below is the shape of the file. The `⌐----- fold -----` line is a **mental aid only. It must NOT appear in the file.** Same for the bracketed block labels — they name the blocks from `references/linkedin/voice.md` section 5 and are never typed into the draft.

```
[HOOK: 1-2 lines. A concrete fact or the specific claim. Numbers early.]

⌐----- fold: ~200 characters or 3 lines, whichever comes first -----

[CONTEXT: 2-3 lines. What was announced and by whom, neutrally.]

[THE SECOND LOOK: 3-6 lines. The number, the fine print, the mechanism, the
limitation, the arithmetic. Longest block. This is the post.]

[STEEL-MAN: 1-3 lines. Strongest case for the other side, then your position.]

[CLOSE: 1-2 lines. What to do, test, watch, or discount. Plus the "link in the
first comment" pointer if there is one.]

[optional final line: 1-3 hashtags, space-separated]
```

Fold discipline: everything the reader needs to decide to expand must sit above the marker. Check it by counting characters to the first paragraph break — the linter reports the fold preview too.

Paragraph mechanics (enforced by the linter): 2-4 lines per paragraph, exactly one blank line between paragraphs, never a blank line between every sentence, target 900-1,600 characters total.

## 4. Character count

```bash
# characters, including spaces and newlines
wc -m ../../data/linkedin/drafts/2026-07-27-vllm-prefix-cache-math.txt
```

`wc -m` counts the trailing newline, so it may read one higher than the linter. The linter's number is authoritative for Gate 3; `add-post` writes its own `len()` of the stripped draft text to `posts.jsonl.char_count`.

| Count | Verdict |
|---|---|
| under 900 | Usually the specific is missing. Add the number or the mechanism, do not pad. |
| 900-1,600 | Working range. |
| 1,601-3,000 | Allowed, but cut. Two ideas in one post says nothing (voice.md section 3). |
| over 3,000 | LinkedIn rejects it. Hard ERROR. |

## 5. Filled example

This is the complete contents of `../../data/linkedin/drafts/2026-07-27-vllm-prefix-cache-math.txt` — every character, nothing more.

```
vLLM's automatic prefix caching is documented as a win for queries that "share the same prefix." That condition does most of the work, and it's the part the speedup numbers get quoted without.

The feature caches KV blocks for a prompt prefix so a later request with the identical prefix skips recomputing it. Published gains land in the 2-4x range on time-to-first-token for long shared system prompts.

The arithmetic that decides your bill is the share of prefill the cache covers. With a 1,000-token shared system prompt and 200 tokens of user input, the cache covers 83% of the prefill. Swap in per-user context - a retrieved document, a conversation history, a tenant id in the header of the prompt - and the shared span drops to whatever sits above the first unique token. A maintainer put it plainly on issue 4412: with no shared prefix, there is nothing to hit.

The counter-case is fair, and it's why the default is right: nearly every production deployment does have a fixed system prompt, the memory cost is capped by a block budget, and a feature that helps most deployments and no-ops for the rest is a sensible default. My objection is narrower. The 2-4x figure is measured on the favourable traffic shape and repeated as if it were universal.

So measure your own prefix-reuse rate before you plan capacity around it. Sort a day of production prompts, find the length of the common leading span, divide by mean prompt length. Below roughly 30% you are budgeting for a speedup you will not get.

Docs and the issue thread in the first comment.

#LLMInference #vLLM
```

Why it passes: opens on a quoted condition from the primary source, the number lands in the first three lines, the mechanism is named (KV block reuse on a shared span) along with where it stops, the arithmetic is shown, the steel-man is generous and specific, the close is an action the reader can run today, no markdown, no emoji, two hashtags, real paragraphs. 1,579 characters.

## 6. Before you call it done

- [ ] File contains post text only — no front-matter, no comments, no labels, no fold marker
- [ ] One blank line between paragraphs, never two; no trailing whitespace
- [ ] Written by `format_post.py` (exit 0, every WARN handled); no markdown left in it
- [ ] Hook lands fully above the fold
- [ ] 0-3 hashtags on the final line, or no hashtag line at all
- [ ] Filename is `../../data/linkedin/drafts/<slug>.txt` with the slug from the brief, unchanged
- [ ] Self-audit against `references/linkedin/quality-gate.md` done, and the draft rewritten once
- [ ] `python tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt` exits 0; every WARN either fixed or justified in one line in the brief

Then present the text verbatim to the user with the fold preview, character count, hashtags, and first-comment plan for **Gate 4**. Do not publish before the user approves that exact text.
