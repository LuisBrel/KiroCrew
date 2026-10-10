# Content — microcopy, labels, errors, empty states

This file owns every word a user reads inside the interface: voice, button labels, field
labels, error messages, empty states, confirmations, number and date formatting, and the
internationalisation rules that keep all of it translatable. Load it in Mode C (spec) when
writing the copy column, in Modes D and E whenever a string is about to be typed, and in
Mode F as the content-copy lens (`references/critique.md`).

Copy is the one layer `scripts/audit_ui.py` cannot check — a grep cannot tell "Something
went wrong" from a real message. So this file is the gate, and the §11 checklist is run by
hand. Filler copy is the single fastest tell that an interface was generated:
`references/generated-ui-tells.md` catalogues the visual tells; these are the verbal ones.

---

## 1. Voice — six rules, then six pairs

Plain. Specific. Second person (`you`, `your`). Present tense. Active voice. Sentence case.

Never: an exclamation mark, "oops", "whoops", "uh oh", a joke inside an error, an apology for
the product ("we're so sorry"), a rhetorical question opener, or an em-dash aside where a
period works.

| # | WRONG | RIGHT | Diagnosis |
|---|---|---|---|
| 1 | "Oops! Something went wrong. 😞" | "Couldn't save the report. Your changes are still here — try Save again." | Emoji + interjection + no cause + no next step. Three failures in nine words. |
| 2 | "Your file has been successfully uploaded!" | "Uploaded `q3-forecast.csv` (2.4 MB)." | Passive, exclamation, and it never says *which* file. |
| 3 | "We're sorry, but you do not have the necessary permissions to perform this action." | "You need Editor access to publish. Ask the workspace owner, Dana Ruiz." | Apology instead of information; no named role, no path forward. |
| 4 | "Please be advised that this operation may take some time." | "Import takes about 2 minutes for 10,000 rows. You can leave this page." | "Please be advised" and "some time" carry zero information. |
| 5 | "Invalid input." | "Expiry must be MM/YY, like 09/28." | Names the verdict, not the rule. The user cannot act on it. |
| 6 | "Are you sure you want to do this?" | "Delete 3 workflows? Their run history is deleted too. This can't be undone." | "This" is unnamed and the consequence is hidden. |

Two more voice rules that get broken constantly:

- **Never say "we" for a machine failure.** "We couldn't reach the server" is fine; "we made
  a mistake" invites a support ticket. Use the object as the subject: "The server didn't
  respond."
- **Never say "simply", "just", or "easily".** If it were easy the user would not be reading
  the message. "Just add your API key" reads as an accusation when the key is the problem.

---

## 2. Buttons and actions

**Rule: verb + object, 1–3 words, naming the outcome.** The label answers "what will happen
when I press this", not "what kind of control is this". Sentence case. No trailing period.
No "…" unless the action opens a further step that the user must complete.

**A confirm button repeats the action of the thing that opened it.** If the dialog title says
"Delete 3 files?", the confirm button says "Delete 3 files" — never "OK", never "Yes",
never "Confirm". A user who reads only the button must still make the right choice.

| # | Bad | Good | Why |
|---|---|---|---|
| 1 | Submit | Send request | "Submit" describes the form, not the result |
| 2 | OK | Delete 3 files | Confirm repeats the action and the count |
| 3 | Yes | Cancel subscription | "Yes" is unreadable out of context |
| 4 | Save | Save draft / Publish | Two different outcomes were hiding behind one word |
| 5 | Done | Close / Apply filters | "Done" hides whether anything was committed |
| 6 | Click here | View invoice | Never name the input device |
| 7 | Learn more | How billing periods work | Says what you will learn |
| 8 | Get Started | Create your first project | Names the first real step |
| 9 | Continue | Continue to payment | Says where it goes |
| 10 | Upload | Choose CSV file | Names the artifact and the picker |
| 11 | Delete | Remove from list | Only if it is not a real deletion — match the truth |
| 12 | Reset | Clear all filters | "Reset" is ambiguous between form and data |
| 13 | Cancel (in a form) | Discard changes | "Cancel" next to "Cancel subscription" is a trap |
| 14 | Sign Up | Create account | Fewer readings, sentence case |
| 15 | Try again | Retry import | Names what retries |

Secondary and dismissive actions: **"Cancel" is only correct when nothing was entered.** Once
there is unsaved input, the pair is `Discard changes` / `Keep editing` — and the dialog's
default focus goes to the non-destructive one. `references/components/` has the button state
matrix; this file owns only the words.

In-flight labels: the button changes to a present participle and stays the same width so the
row does not reflow — `Send request` → `Sending…`, `Delete 3 files` → `Deleting…`. Never
blank, never a bare spinner replacing the text.

---

## 3. Labels and headings

| Rule | WRONG | RIGHT |
|---|---|---|
| Sentence case everywhere | "Billing Contact Email Address" | "Billing email" |
| No colon on a standalone label | "Email:" | "Email" |
| Nouns for labels, verbs for actions | Label "Export data" on a field | Label "Export format", button "Export data" |
| No "Enter your", "Please enter", "Type your" | "Please enter your full name" | "Full name" |
| No redundant context | On the Billing page: "Billing address line 1" | "Address line 1" |
| Abbreviate only if the audience owns the term | "TTL (seconds)" on a consumer form | "Cache duration (seconds)" — keep `TTL` for a devtool |
| Units in the label, not the placeholder | placeholder "in seconds" | "Timeout (seconds)" |
| Optional is marked, not required | "Company name (required)" on 9 of 10 fields | mark the one optional field "(optional)" |

Headings: one `h1`-level page title per view, and it matches the nav item the user clicked —
if the sidebar says "Runs" the page title is "Runs", not "Execution history". Section headings
are noun phrases under 6 words. Never a question as a section heading in an app view (docs
and marketing may; see `references/purpose.md` archetypes).

Required-field marking: a visible `*` plus the word "required" available to assistive tech,
and a legend stating what `*` means. Marking required is only worth it when most fields are
optional; otherwise mark the optional ones and say so at the top of the form.
`references/forms.md` owns the mechanics.

---

## 4. Error messages

The highest-value section in this file. A generated interface can be identified in one glance
at its error strings.

### 4.1 The four-part formula

Every error message contains, in this order:

1. **What happened** — in the user's terms, as a fact. "Couldn't publish the changelog."
2. **Which field, or why** — the specific cause. "The slug `2026-q3` is already used."
3. **What to do** — an imperative the user can actually perform. "Pick a different slug."
4. **A way forward** — a control, link, or code: a Retry button, a link to the conflicting
   item, the support path, or a copyable error code.

Parts 1–3 are mandatory. Part 4 is mandatory for anything the user cannot fix alone.

### 4.2 Hard rules

- **"Something went wrong" is never a final answer.** It is acceptable only as the first
  clause of a message that then says which operation failed and what to do. If you genuinely
  have no cause, the message is: what failed + the error code + retry + support path.
- **Always keep a copyable error code** for system, server, and integration errors. Short,
  stable, greppable: `ERR-IMPORT-4021`. It stays selectable and gets a copy button (Gate 3),
  and never `user-select: none`.
- **Expose the technical detail behind a disclosure, never as the whole message.** A
  collapsed "Details" containing the request id, status code, and timestamp. Never a raw
  stack trace, never a SQL fragment, never an internal hostname.
- **Never blame the user.** No "you failed to", "illegal", "forbidden", "bad request",
  "you did not". The subject is the field or the system, not the person.
- **Never guess about security.** For sign-in, do not reveal which half was wrong.
- **Errors live next to what failed** and are announced. Field errors: text under the input,
  `aria-invalid` on the input, and the message referenced by `aria-describedby`. Page-level
  errors: a region announced by assistive tech (`role="alert"` for the urgent case). Never a
  toast for a validation error — it disappears before the user reaches the field.

### 4.3 The four classes, and what each one owes the user

| Class | Cause | Owes | Retry? |
|---|---|---|---|
| **Validation** | the input is wrong | the exact rule and an example | no button — fixing the field clears it |
| **System** | network, timeout, server, integration | an error code + a Retry that preserves input | yes, and say what retry does |
| **Permission** | the user's role or plan | the required role or plan + who can grant it | no — offer the request path |
| **Not found** | the thing is gone, moved, or never existed | which identifier failed + where to go instead | no — offer search or the parent list |

### 4.4 Twelve before/after

| Case | WRONG | RIGHT |
|---|---|---|
| Required field | "This field is required." | "Enter a workspace name." |
| Format | "Invalid email." | "Email needs an @ and a domain, like dana@example.com." |
| Too long | "Maximum length exceeded." | "Description is 340 characters. Shorten it to 280." |
| Wrong credentials | "Incorrect password for dana@example.com." | "That email and password don't match. Check both, or reset your password." |
| Expired session | "Session invalid." | "You were signed out after 30 minutes idle. Sign in again — this draft is saved." |
| Network failure | "Network error." | "Can't reach the server. Check your connection, then Retry. Your form is intact." |
| Server error (500) | "Oops! Something went wrong." | "Couldn't run the export — the server failed. Retry, or contact support with code ERR-EXP-5031." |
| Permission denied | "Access denied." | "You need Admin access to change billing. Dana Ruiz can grant it." |
| Not found (404) | "404 Not Found" | "No run with id `r_8812`. It may have been deleted after 30 days. View all runs." |
| Conflict | "Save failed." | "Ines edited this page 2 minutes ago. Review their version, or overwrite it." |
| Rate limit | "Too many requests." | "Too many sign-in attempts. Try again in 4 minutes." |
| Quota exceeded | "Limit reached!" | "You've used all 5 seats on the Team plan. Remove a member or add seats." |

Diagnosis pattern across all twelve: every WRONG names a *category* of failure, and every
RIGHT names the *instance* — this field, this identifier, this number, this person, this
duration. If your message would be equally true on a different screen, it is too vague.

### 4.5 Shape of a field error

```html
<label for="slug">URL slug</label>
<input id="slug" aria-invalid="true" aria-describedby="slug-help slug-err">
<p id="slug-help">Lowercase letters, numbers and hyphens.</p>
<p id="slug-err">"2026 Q3" has a space. Try 2026-q3.</p>
```

*The help text stays. The error adds to it rather than replacing it, so the rule the user
broke is still on screen while they fix it.*

---

## 5. Empty states

Three kinds. They are different messages and confusing them is a Gate 2 failure
(`references/states.md`).

| Kind | When | Formula |
|---|---|---|
| **First-run** | nothing exists yet, ever | what this list will hold + why it is useful + one primary action to create the first one |
| **Filtered to nothing** | data exists, the filter excludes it | which filter excluded it + the count of hidden items + Clear filters |
| **Cleared / all-done** | the user emptied it on purpose | confirm the state in past tense + where the items went + no pressure to add more |

Never use the same string for the first two. Never show an illustration with no action. Never
say "No data" alone. Never call it "empty" — say what is missing.

**First-run:**
- "No API keys yet. A key lets a script authenticate as your workspace. **Create key**"
- "No runs yet. Runs appear here after a workflow executes. **Run a workflow**"
- "No teammates yet. Invite someone to share dashboards and comment on runs. **Invite by email**"

**Filtered to nothing:**
- "No runs match *Status: failed* in the last 24 hours. 412 runs are hidden. **Clear filters**"
- "No results for “kubernets”. Did you mean **kubernetes**?"
- "No invoices in 2024. Your account opened in March 2025. **Show all invoices**"

**Cleared / all-done:**
- "Inbox clear. 12 items archived today. **View archive**"
- "No pending approvals. New requests appear here."
- "All 8 alerts acknowledged. **View history**"

---

## 6. Confirmations and destructive copy

**Prefer an undo toast over a confirmation dialog.** A dialog costs every user a click to
prevent a rare mistake; undo costs only the user who erred. Use a dialog only when the action
is genuinely unrecoverable (permanent deletion, sending to a third party, spending money) or
affects other people.

| Rule | WRONG | RIGHT |
|---|---|---|
| Name the object and the count in the title | "Are you sure?" | "Delete 3 workflows?" |
| State what is irreversible, and what else goes | "This action cannot be undone." | "Their 1,204 run records are deleted too. This can't be undone." |
| Confirm button repeats the action | "OK" / "Yes, I'm sure" | "Delete 3 workflows" |
| Cancel is plain and non-scary | "No, keep them safe!" | "Cancel" |
| Undo toast names what happened | "Done." | "Archived 12 items. **Undo**" |
| High-risk actions ask for the name, not a checkbox | "☑ I understand" | "Type `prod-eu-1` to confirm" |

Undo toast rules: 5 seconds for a single reversible item, 10 for a bulk action, and it must
survive navigation within the app. If the operation cannot be undone after the toast expires,
say so in the toast. Never show an undo affordance that does not work.

Never dismiss a destructive dialog on a backdrop click or on Escape-with-changes (Gate 3).
Focus starts on the safe action.

---

## 7. Numbers, dates, units and names

| Thing | Rule | WRONG | RIGHT |
|---|---|---|---|
| Thousands | group by locale, via `Intl.NumberFormat` | `1204930` | `1,204,930` (en-US) / `1.204.930` (de-DE) |
| Money | store integer minor units, format at the edge with currency style; never a raw float | `$ 19.9` / `19.900000001` | `$19.90` · `€1.234,50` |
| Large counts | abbreviate only above 10,000, and only where space forces it; keep the exact value in the tooltip | `1.2K users` in a report | `1,204 users`; `1.2M` in a stat tile |
| Precision | one decimal for rates and ratios, none for counts; never more precision than the measurement | `99.99231% uptime` | `99.99% uptime` |
| Percentages | always give the baseline | `Conversion up 12%` | `Conversion 4.1%, up 0.4 points (of 41,200 sessions)` |
| Percent vs points | a change in a percentage is *points* | `up 12% from 3.7% to 4.1%` | `up 0.4 points` |
| Relative time | relative under 7 days, absolute after; `just now` under 60 s | `Modified 4,213 hours ago` | `Modified 2 Mar 2026` |
| Absolute on hover | every relative timestamp exposes the absolute one on hover **and** on keyboard focus | `2 h ago` with no detail | `2 h ago` → `28 Jul 2026, 14:02 (UTC+2)` |
| Machine dates | `<time datetime="2026-07-28T14:02:00Z">` so the value is unambiguous | `07/28/26` | `28 Jul 2026` + a `datetime` attribute |
| Exports and logs | ISO-8601, UTC, always | `7/28/2026 2:02 PM` | `2026-07-28T14:02:00Z` |
| Ambiguous numeric dates | never all-numeric where the audience is mixed-locale | `03/04/2026` | `4 Mar 2026` |
| Duration | largest two units, no more | `7384 seconds` | `2 h 3 min` |
| Units | attached, spaced per convention, never in a separate column header only | `Latency 240` | `240 ms` |
| Bytes | decimal `KB/MB/GB` (1 KB = 1000 B) for storage and transfer; `KiB/MiB` only in engineering tools; one decimal from MB up | `2411724 bytes` | `2.4 MB` |
| Ranges | en dash, unit once | `10 MB - 20 MB` | `10–20 MB` |
| Alignment | numbers right-aligned with tabular figures (Gate 3) | proportional digits in a table | `font-variant-numeric: tabular-nums` |
| Zero vs unknown | distinguish them | `0` for "not measured" | `0` vs `—` with a legend |

**Pluralisation.** Three cases, always: 0, 1, n. Never "1 items", never "0 items" where
"No items" reads better.

```text
0 → "No files selected"      1 → "1 file selected"      7 → "7 files selected"
```

Never build this with `count === 1 ? 'file' : 'files'` in the string layer — that is correct
only for English-like languages. Use an ICU plural message per §10 and let the platform's
plural-rules support pick the form. Languages with three to six plural categories exist and a
ternary silently produces broken grammar in all of them.

**Personal names — never assume.**

| Assumption | Reality | Do |
|---|---|---|
| given name + family name, in that order | ordering varies; some people have one name | one `Full name` field, plus optional `Preferred name` for greetings |
| a name fits 40 characters and uses A–Z | apostrophes, hyphens, spaces, diacritics, non-Latin scripts are all normal | accept up to 100+ characters and any Unicode letter; never uppercase it for the user |
| you can infer a salutation or pronoun | you cannot | use the person's name; when a pronoun is unavoidable and unknown, use **they/them** |
| addresses have a state and a 5-digit ZIP | most countries have neither | country first, then locale-appropriate fields; label the region field per country |
| an initial is a middle name | it may be the whole name | never require a middle name; never require a last name separately |

Number/date rendering inside tables and charts: `references/data-display.md`.

---

## 8. Tone by situation, and six dark patterns

| Situation | Tone | Do | Don't |
|---|---|---|---|
| Onboarding | direct, one step at a time | name the first concrete action and how long it takes | celebrate, gamify, or explain the whole product |
| Success | brief, factual, past tense, names the object | "Published to /changelog/2026-q3." | exclamation marks, confetti, "Awesome!" |
| Waiting | says what is happening and roughly how long | "Importing 10,000 rows — about 2 minutes." | "Please wait…", a bare spinner, a fake percentage |
| Degraded | names what is unavailable and what still works | "Live metrics are delayed. Historical data is current." | silence, or a full-page error for a partial failure |
| Error | §4 formula | the cause and the fix | apologies, humour, blame |
| Destructive | flat and precise, no drama | the object, the count, the consequence | "Danger!", "This is permanent!!!" |
| Permission request | says why, now, and what happens if you decline | "Allow notifications to get alerted when a run fails. You can change this later." | asking on first load with no reason |

**Six dark patterns. Never implement these, and name them if asked to.**

| Pattern | What it looks like | Instead |
|---|---|---|
| Confirmshaming | decline reads "No thanks, I don't want to save money" | "No thanks" |
| Forced continuity | trial converts to paid silently | email 3 days before, and a one-click cancel |
| Misdirection | the safe action is a grey link, the risky one is the big button | visual weight matches the user's likely intent, not the business's |
| Hidden costs | fees appear only at the last step | total including fees on the first price shown |
| Preselected consent | marketing opt-in checked by default | unchecked, separate from terms, specific about what is shared |
| Roach motel | one click to subscribe, a support ticket to leave | cancellation is the same number of steps as signup |

---

## 9. Placeholder vs helper text

| Slot | Contains | Never contains | Persistence |
|---|---|---|---|
| `placeholder` | one example of a valid value | the label, instructions, the format rule, "required", a unit | vanishes on first keystroke — assume it is unread |
| helper text | the constraint, the format, the consequence, where the value is used | the error, marketing copy, a repeat of the label | visible by default |

```html
<!-- WRONG: placeholder doing the label's job and the rule's job -->
<input placeholder="Enter your work email (required)">

<!-- RIGHT -->
<label for="email">Work email</label>
<input id="email" placeholder="dana@example.com" aria-describedby="email-help">
<p id="email-help">We send billing receipts here.</p>
```

*Diagnosis: the WRONG version has no label at all, so it is unreachable for assistive tech
and the rule disappears the moment the user types (Gate 3, `audit_ui.py` placeholder-as-label
rule).*

Helper text is **permanent** when it states a format, a limit, a consequence, or something
irreversible — the user needs it while typing and while re-reading. It may appear **on focus
only** when it is a non-essential elaboration on a dense form *and* the field already has a
self-explanatory label. A character counter appears at 80% of the limit, not from zero.

---

## 10. Internationalisation

Write every string as if it will be translated, even if it will not — the same discipline
prevents English-only bugs.

| Rule | WRONG | RIGHT |
|---|---|---|
| No concatenated sentences | `"Deleted " + n + " items"` | `t('deleted', {count: n})` with the whole sentence in the message |
| No baked word order | `t('deleted') + ' ' + name` | `t('deleted_file', {name})` = `"Deleted {name}"` |
| ICU plurals, not ternaries | `n === 1 ? 'file' : 'files'` | `{count, plural, =0 {No files} one {# file} other {# files}}` |
| No text baked into images or SVG assets | a PNG button label | live text over the asset |
| Reserve +35% width | a fixed-width 96px button reading "Save" | min-width plus intrinsic growth; German and Finnish run 30–40% longer |
| No fragment reuse across grammatical roles | one `"Export"` string used as a nav noun and a button verb | two keys: `nav.exports`, `action.export` |
| Locale-aware formatting, not hand-rolled | `n.toFixed(2)` for money | the platform number/date formatters with an explicit locale |
| Mark the language and direction | untagged mixed content | `lang` on the element, `dir="auto"` on user-generated text |

**The three strings that always break:** (1) any sentence assembled from fragments, because
the insertion point moves in other languages; (2) any pluralised count, because English has
two forms and other languages have up to six; (3) any string reused in two places, because
one of them needs a different case, gender, or part of speech. Audit these three first.

Layout consequences of translation — mirrored layouts, longer labels, taller rows — are in
`references/layout.md` and `references/typography.md`.

---

## 11. Review checklist and banned words

Run all twelve before declaring copy done. Any "no" is blocking.

1. Every button label is verb + object and names the outcome.
2. Every confirm button repeats the action from its title, with the count.
3. Every field has a real label; no placeholder is carrying a label or a rule.
4. Every error names the specific field, value, or identifier — not a category.
5. Every error says what to do next, and unfixable ones carry a copyable code.
6. No "Something went wrong" as a complete message anywhere.
7. First-run empty, filtered-empty, and all-done empty are three different strings.
8. Destructive copy names the object, the count, and what else is destroyed.
9. Every count handles 0, 1, and n; no "1 items".
10. Every relative timestamp exposes an absolute value on hover and on focus.
11. Every number has its unit and, for a percentage, its baseline.
12. No banned word below survives; no exclamation mark; sentence case throughout.

| Banned | Use instead |
|---|---|
| seamless, effortless, frictionless | delete — or state the fact: "no setup required" |
| powerful, robust, cutting-edge, next-generation | the specific capability and its number |
| delightful, magical, beautiful, amazing, awesome | delete |
| game-changer, revolutionary, unlock, supercharge, elevate | the actual verb: "reduces import time to 2 minutes" |
| dive in, get started, let's go | the first real action: "Create your first project" |
| simply, just, easily, obviously, of course | delete |
| oops, whoops, uh oh, yikes | what failed |
| please note, please be advised, kindly | delete |
| leverage, utilize | use |
| in order to | to |
| at this time, currently | now, or delete |
| invalid, illegal, forbidden, bad (of user input) | the rule that was broken |
| failed to (of the user) | make the system or field the subject |
| whitelist / blacklist | allowlist / denylist |
| master (of a branch, record, or copy) | primary, main |
| Something went wrong | what went wrong |
