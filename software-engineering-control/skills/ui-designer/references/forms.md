# Forms — policy and decision rules

This file owns form **policy**: which fields exist at all, which control each data kind gets,
when validation fires, what an error says and where it goes, when to split into steps, how
saving works, and how sensitive input is handled. It loads in Mode C (spec) for any screen
that collects input, and in Mode E when the user asks for a form. The concrete markup,
label/description/error wiring, grid, and label placement live in
`references/components/form-layout.md` — decide here, build there.

Copy wording is owned by `references/content.md`. ARIA and WCAG mapping by
`references/accessibility.md`. Every value below comes from `references/tokens.md`.

---

## 1. Ask for less — the four questions that kill a field

**Every field costs completion.** Field count is the single highest-leverage form decision
available to you, and it is the one a model reliably skips because adding a field feels like
thoroughness. It is not. Removing a field improves completion more than any amount of styling,
validation polish, or motion you can add afterwards.

Run all four questions against **every** field before it enters the spec. One "no" deletes it.

| # | Question | Delete it if… |
|---|---|---|
| 1 | **What decision or action changes if this is blank?** | nothing downstream reads it. "Nice to have for analytics" is nothing |
| 2 | **Can the system already derive it?** | it is inferable from another field, the account, the URL, the locale, the IP, the file, or a prior answer. Country from a phone prefix. City/state from a postal code. Company from an email domain |
| 3 | **Is now the moment it is needed?** | it is only needed at a later step, or on first *use* rather than at signup. Move it there |
| 4 | **Would the user have to leave to look it up?** | yes, and it is not required — make it optional and clearly skippable, or collect it later |

Then apply these three:

- **Mark optional, not required.** If more than half the fields are required, label the few
  optional ones "(optional)" and mark nothing else. If most are optional, mark required with
  `*` plus a legend, and set `required` on the input. Never both conventions in one form.
- **Split a field only when the parts are used separately.** One `name` field beats
  first/middle/last unless you actually address people by first name in mail.
- **Never ask twice.** WCAG 2.2 SC 3.3.7 (Redundant Entry): information already given in the
  same process is auto-populated or selectable. "Confirm email" is a re-entry field; replace it
  with a visible value the user can read back.

```text
WRONG  Signup: name, email, password, confirm password, company, company size,
       job title, phone, country, how did you hear about us, referral code
RIGHT  Signup: email, password.  Everything else moves into the product,
       asked at the moment it is used, prefilled where derivable.
```

*Diagnosis: WRONG has eleven fields and four of them (confirm password, company size, how did
you hear, referral code) fail Q1 outright. Country fails Q2. Each abandoned signup costs more
than the analytics field was worth.*

---

## 2. Data kind → control

Pick from this table. Do not invent a control, and do not build a custom widget where a native
one exists — native input types get the correct mobile keyboard, OS autofill, dictation, and
assistive-technology behaviour for free.

| Data kind | Control | Why | Mobile |
|---|---|---|---|
| Short text (name, title, city) | `<input type="text">` | 1 line, no wrapping | `autocomplete` token so autofill works |
| Long text (description, note) | `<textarea>`, 3 rows, grows to 10 then scrolls | wrapping and newlines are content | never auto-focus; the keyboard hides the field |
| Number (count, quantity) | `<input type="number" inputmode="numeric">` or text + `inputmode` | steppers help for small ranges | `inputmode="numeric"` gives the digit pad |
| Currency | text `inputmode="decimal"`, symbol as static prefix inside the field | `type="number"` strips leading zeros and rejects grouping separators | decimal pad; never a spinner |
| Date (known, e.g. birthday) | `<input type="date">` | native picker + typed entry both work | native wheel/calendar, correct locale order |
| Date (near, e.g. "next Tuesday") | text field with a calendar popover, both typed and clicked | typing beats clicking for anyone who knows the date | popover must be ≥ 44px targets, full-width sheet under 640px |
| Date range | **two** date inputs, start and end, sharing one calendar | one input holding two values cannot be corrected in place | stacked, not side by side |
| Time | `<input type="time">` | native, locale-aware 12/24h | native picker |
| Duration | number + unit select (`15` `minutes`), or a fixed choice set | free-text "1h30" needs a parser and a parse-error state | digit pad + select |
| Single choice, **2–5 options** | radio group in a `<fieldset>` with a `<legend>` — **or** a segmented control if all labels are ≤ 12 chars and mutually exclusive views | all options visible, one tap, no hidden state | radios stack vertically; segmented control needs ≥ 44px height |
| Single choice, **6–20 options** | `<select>` | list is too long to show, too short to need search | native wheel/sheet — a custom listbox loses this |
| Single choice, **20+ options** | combobox: text input + filtered listbox, type-ahead, "no matches" state | scrolling 200 options is not a choice mechanism | keyboard opens on focus; keep the list under the field |
| Multiple choice, 2–8 | checkbox group in a `<fieldset>` | independent booleans, all visible | 44px rows |
| Multiple choice, 9+ | multi-select combobox with selected items as removable chips above the input | shows what is selected without opening | chips wrap; each has a 44px remove target |
| Boolean — a setting that applies immediately | switch/toggle | reads as "on/off now", no save needed | 44px |
| Boolean — a term accepted on submit | single checkbox with the statement as its label | consent must be an explicit act inside the submit | label text is the whole tap target |
| File | drop zone **plus** a real `<input type="file">` button | drag-only excludes keyboard and touch | button first; show accepted types, max size, and per-file progress |
| Tags / keywords | text input, Enter or comma commits, existing tags as removable chips, suggestions from prior values | free entry with reuse | chips must not push the input off-screen |
| Address | country `<select>` **first**, then the fields that country actually uses | field set and label ("postal code" vs "ZIP", "state" vs "province") depend on country | one column, `autocomplete` tokens per line |
| Phone | text `type="tel" inputmode="tel"` + separate country-code select; never mask keystrokes | masks fight paste and non-US formats | telephone pad |
| Country | `<select>` sorted alphabetically, with type-ahead | 200 options but universally known values | native select |

**The radio / select / segmented rule, exactly:**

| Options | Comparison matters? | Control |
|---:|---|---|
| 2–5 | yes — user weighs them | **radio group** |
| 2–5 | no — labels are short, they switch a view | **segmented control** (`role="radiogroup"`, arrow keys move and select) |
| 6–20 | — | **`<select>`** |
| 21+ | — | **combobox with filter** |

```html
<!-- WRONG: three options in a select -->
<select name="plan"><option>Monthly</option><option>Yearly</option><option>Lifetime</option></select>

<!-- RIGHT -->
<fieldset><legend>Billing period</legend>
  <label><input type="radio" name="plan" value="monthly" checked> Monthly — $12/mo</label>
  <label><input type="radio" name="plan" value="yearly"> Yearly — $120/yr, 2 months free</label>
  <label><input type="radio" name="plan" value="lifetime"> Lifetime — $499 once</label>
</fieldset>
```

*Diagnosis: the select hides two of three options behind a tap and makes the user open a menu
to compare prices — the exact comparison the choice is about. Three options is a radio group.*

---

## 3. Validation timing — the policy that matters most

This is the section a weaker model gets wrong, and getting it wrong makes a form feel hostile
before the user has finished their first field. The failure has a name: **validating while the
user is still typing their first character**, so `a` is reported as "not a valid email" and the
field is red before it could possibly be right.

**The five rules. No exceptions.**

1. **Never validate while the user is typing in a field that has not yet errored.** No red
   border, no message, no icon, on any keystroke of a first pass.
2. **Validate on `blur`, and only if the field has content.** Leaving a field empty is not an
   error until submit — the user may be coming back.
3. **Re-validate on every `change` ONLY after that field has already errored.** Then clearing
   the error the instant it becomes valid is correct and feels responsive. This asymmetry is
   the whole trick: strict on the way out, eager on the way back.
4. **Validate everything on submit**, including untouched fields, including cross-field rules
   ("end date must be after start date") that no single blur can check.
5. **Never move focus and never reflow on a keystroke.** No auto-advance between fields (it
   breaks correction and paste), no message that appears above the field and pushes it down, no
   input that reformats the caret out from under the user.

**Async checks** (username taken, coupon valid, address deliverable): debounce **400ms** after
the last keystroke, show a pending indicator *inside* the field's trailing slot, never disable
the input while checking, and always re-run the same check server-side on submit. If the check
fails to complete, submit anyway and let the server be the authority — a network error is not a
validation error.

**The state machine.** One field, six states. `references/states.md` owns the visual treatment.

| State | Entered when | Shows | Next validation runs on |
|---|---|---|---|
| `pristine` | render | label, placeholder/hint, default border | `blur` **if** content exists |
| `touched` | received focus, then blurred with no content | unchanged from pristine | `submit` |
| `dirty` | content changed, still focused | default border. **No validity feedback at all** | `blur` |
| `validating` | async check debounced 400ms | pending indicator in the trailing slot; no error, no success | check resolves |
| `invalid` | a rule failed on blur or submit | `danger` border, error icon, one message below, `aria-invalid="true"` | every `change` (rule 3) |
| `valid` | rules passed after having been `invalid` | default border. A check mark **only** if the check was async or non-obvious | every `change` |

Two things this table forbids that models add anyway: a green border and check mark on every
correctly-filled field (visual noise, and it rewards typing your own name), and an error that
persists after the user has fixed it because re-validation only runs on blur.

```tsx
// WRONG — errors on the first keystroke, and never clears until blur
<input value={email} onChange={e => { setEmail(e.target.value);
                                      setError(isEmail(e.target.value) ? '' : 'Invalid email'); }} />

// RIGHT — blur validates; change only re-validates a field already in error
<input value={email}
  onBlur={() => { if (email) setError(validateEmail(email)); }}
  onChange={e => { setEmail(e.target.value);
                   if (error) setError(validateEmail(e.target.value)); }} />
```

*Diagnosis: WRONG shows "Invalid email" after the letter `a`. RIGHT is silent until the user
leaves the field, then becomes eager — because once they know there is a problem, immediate
confirmation that it is fixed is help, not noise.*

---

## 4. Error policy

| Rule | Detail |
|---|---|
| **One error per field** | Show the single most actionable failure, not a list. "Password must be at least 12 characters" — not that plus three unmet character classes |
| **Location** | Below the field, above the next field, `space-1` (4px) away so it reads as belonging to that field. Never in a tooltip, never in a toast, never only at the top |
| **Never color alone** | `danger` border **plus** an icon **plus** text (WCAG 1.4.1). `references/tokens.md` §3 |
| **Wording** | Owned by `references/content.md`. The policy here: name the field, state the constraint, give the fix. Never "Invalid input", never "Error", never a regex, never a raw server code alone (show it, but as secondary copy the user can copy) |
| **Summary at top** | Add one only at **~8 or more fields**, or when errors can scroll out of view. It lists each failing field as a link to that field, is inserted after submit, and receives focus. Under 8 fields it is redundant scroll work |
| **On submit** | Move focus to the **first invalid field** in DOM order (or to the summary if there is one). Do not scroll without focusing — a keyboard user ends up looking at one field and typing into another |
| **Never clear input** | A failed submit preserves every value, including passwords, selections, uploaded file references, and scroll position. Clearing a form on failure is the most punishing thing a form can do |
| **Server errors** | Field-attributable errors render on their field. Non-attributable ones (rate limit, outage) render in one block at the form level with a retry affordance, and the submit button returns to enabled |

**Never use a disabled submit button as the only validation feedback.** It is a dead end: the
button gives no reason, names no field, and cannot be focused or read by assistive technology
in most implementations, so the user is left clicking a control that does nothing and has no
way to discover why. Keep submit **enabled** until it is pressed, let the press produce real
errors with real messages, and disable it only *during* the in-flight request (with a label
change: "Saving…"). The one exception: a submit may be disabled while a required checkbox of
terms is unchecked **and** the reason is stated next to the button in text.

---

## 5. Progressive disclosure

| Pattern | Rule |
|---|---|
| **Conditional field** | Reveal **in place**, immediately after the control that triggered it, indented or bordered so the dependency is visible. Never in a modal, never at the bottom of the form |
| **No layout jump** | The revealed block appears with `base` (180ms) height/opacity on `--ease-enter`; the trigger control does not move. If revealing pushes the submit button off-screen, the block was in the wrong place |
| **Hiding discards nothing silently** | If the user answered a conditional field then changed the trigger, keep the value in memory; if they switch back, it is still there. If the value will actually be dropped on submit, say so |
| **Optional section** | A collapsed group with a real `<button aria-expanded>` toggle and a summary of what is inside ("Shipping address — same as billing"). Collapsed by default only if the default is correct for most users |
| **"Advanced"** | One group, at the bottom, collapsed, containing settings with safe defaults. Nothing required may live inside it. If a required field is in "Advanced", it is not advanced |

**The hard rule: a conditional field must not change the meaning of an already-answered
question.** Revealing a field is additive. Re-labelling, re-scoping, or re-defaulting a field
the user has already filled invalidates an answer they cannot see you changing.

```text
WRONG  "Account type: [Business]" → the already-answered "Name" field silently
       relabels to "Legal entity name" and keeps the person's own name in it.
RIGHT  "Account type: [Business]" → a new field appears below: "Legal entity
       name (optional — defaults to your account name)". "Name" is untouched.
```

*Diagnosis: WRONG submits a personal name as a legal entity name and the user had no signal.
Reveal new fields; never mutate answered ones.*

---

## 6. Multi-step forms

**Split when** either is true: more than ~10 fields, or the fields span 2 or more distinct
topics ("who you are" / "how you pay" / "what you want"). Do **not** split to make a short form
feel substantial — three steps of two fields each is worse than one form of six.

| Requirement | Exact behaviour |
|---|---|
| Progress | "Step 2 of 4" **plus** the step names. A bare bar with no total is unusable. Total must be known before step 1 |
| Per-step validation | Validate the current step on Next (§3 rules apply per field). Never let a user reach step 4 and then be sent back to step 1 |
| Back | Preserves **everything**, on every step, both directions. Back is not a reset. Browser Back and the in-form Back button behave identically |
| Step navigation | Completed steps are clickable; future steps are not. Current step is marked with text or an icon, not color alone |
| Resumability | If the process can exceed one sitting (application, onboarding, KYC), persist server-side against the account and offer "Resume where you left off". Say that progress is saved |
| Final review | Any step-based form that commits money, a legal agreement, or a deletion ends in a review step with edit links per section. WCAG 3.3.4 |
| Submit | One submit, on the last step only. Enter inside a field advances the step; it does not submit the whole flow early |

**What to persist, and where.**

| Data | Where | Note |
|---|---|---|
| Non-sensitive answers, current step | `sessionStorage`, keyed per form, cleared on success | survives reload, dies with the tab |
| Long-running application state | server, against the account | the only durable option |
| Passwords, card numbers, CVV, SSN/national IDs, health data, one-time codes, security answers | **nowhere local.** Not `localStorage`, not `sessionStorage`, not IndexedDB, not a URL, not a cookie, not a log line | these persist past the session, are readable by any script on the origin, and end up in crash dumps and screen recordings. Keep them in component state only, and drop them on unmount |

---

## 7. Saving

**Decision rule — pick one per surface, never both:**

| Condition | Mechanism |
|---|---|
| Creating a new object, or a set of fields that is only valid together (payment, address, credentials) | **Explicit save.** One primary button, a Cancel, and nothing is written until pressed |
| Editing existing values independently, or a settings surface where each row stands alone | **Autosave per field on blur**, with per-field status |
| A document/editor surface | **Autosave debounced 1000ms** after the last keystroke, plus on blur and on navigate-away |

**Explicit save requirements.** Dirty state is visible (the save bar appears, or the button
leaves its resting state — never rely on the user remembering). The bar is sticky at the bottom
of the form region at `z.sticky` (100), contains "Save changes" + "Discard", and states what
will be saved when it is ambiguous. Submit disables during flight and its label says the verb
in progress ("Saving…"). Success is confirmed where the user is looking — an inline status
message, not only a toast that has already faded.

**Autosave requirements.** A per-field or per-form status with three states and no others:
`Saving…` → `Saved 14:32` → `Couldn't save — Retry`. Never a permanently visible "Saved" badge
with no timestamp; it is indistinguishable from a stale one. Announce status changes politely
(WCAG 4.1.3), not assertively — an autosave must not interrupt typing.

**Unsaved-changes guard.** With explicit save and a dirty form: warn on in-app navigation using
the router's navigation-blocking mechanism, and on tab close using the browser's
`beforeunload` confirmation (which cannot be customised — do not try). The dialog offers
**Save**, **Discard**, **Cancel** — three choices, because a two-choice dialog forces a data
loss the user did not intend. `references/components/modal-dialog.md`. No backdrop dismissal on
this dialog.

**Conflict handling.** If the record changed since load (version/etag mismatch): do not
overwrite and do not silently reload. Show which fields differ, whose change is newer, and
offer "Keep mine" / "Use theirs" per conflicting field. The user's typed text is never
discarded without being shown to them first.

**Optimistic save** is allowed when the operation almost always succeeds and is reversible:
apply the change immediately, keep the prior value, and on failure restore it, restore focus to
the field, show the error on that field, and say that nothing was saved. An optimistic update
with no visible rollback is a lie the user acts on.

---

## 8. Sensitive input

**Passwords.**

| Rule | Why |
|---|---|
| One password field. No "confirm password" | Replace it with a show/hide toggle — SC 3.3.7, and a mismatch error teaches nothing |
| Show/hide is a `<button type="button">` inside the field, ≥ 44×44 hit area, default state hidden | It must not submit the form and must not be a `<div>` |
| Its accessible name is the **action**, and it changes: "Show password" ⇄ "Hide password" | A name of just "eye", an unlabelled icon, or a static name that lies about the current state all fail SC 2.5.3 and leave a screen-reader user unable to tell the state. Alternative: keep one name and expose state with `aria-pressed` — pick one approach, not both |
| Toggling never clears the value and never moves focus off the input | |
| **Never block paste**, on any field, ever | Password managers paste. Blocking it forces weaker, hand-typed passwords and violates SC 3.3.8 (Accessible Authentication) |
| **Length over composition.** Minimum 12, maximum ≥ 64, all Unicode allowed, no forced character classes | Composition rules produce `Password1!` and defeat generators. State the rule *before* the field, and show which requirement is unmet as it becomes satisfied — not as an error on keystroke one |
| `autocomplete="current-password"` on sign-in, `"new-password"` on create/change; a `"username"` field precedes it | This is what lets a manager save and fill correctly |
| Never render the password in the DOM outside the input, never put it in a URL, never send it to analytics | |

**One-time codes.** Use **one** `<input>` with `autocomplete="one-time-code"`
`inputmode="numeric"`, not six single-character boxes. Six boxes break paste, break
autofill/SMS suggestion, break Backspace across boundaries, produce six labels for one value,
and give a screen reader six unlabelled fields. If a segmented look is required, keep the
single real input and draw the segments; do not split the value across elements. Show the code
in plain text (it expires), state the expiry, and offer "Resend" with a visible cooldown.

**Payment.** Use the payment provider's hosted fields or a platform payment sheet so raw card
data never touches your DOM or your server. If you must render fields: `cc-number`
(`inputmode="numeric"`), `cc-exp`, `cc-csc`, `cc-name` autocomplete tokens; accept spaces and
strip them yourself; never mask keystrokes; never truncate a pasted number; CVV is `type="text"`
with `inputmode="numeric"`, never `type="password"`; show accepted card brands before entry,
not as a post-hoc error.

**The absolute rule: a form never logs its own values.** No `console.log(formState)`, no
analytics event carrying field contents, no error report with the request body attached, no
"debug" query param echoing inputs. Log field *names* and error *codes* only. This holds in
development too — that is where the log statement gets committed from.

---

## 9. Form accessibility must-haves

Ten items. Each is required; full requirement text and the SC it maps to are in
`references/accessibility.md`, wiring in `references/components/form-layout.md`.

1. **Every control has a programmatic label** — `<label for>` or a wrapping `<label>`. A
   placeholder, a title attribute, and adjacent text are not labels (SC 3.3.2, 4.1.2).
2. **Placeholder is never the label**, and never carries the format requirement either. Format
   hints go in persistent help text (SC 3.3.2).
3. **Help text and error are associated via `aria-describedby`** on the input, so they are
   announced with the field rather than skipped.
4. **Error state is programmatic**: `aria-invalid="true"` on the field plus the visible message
   in its described-by text (SC 3.3.1, 3.3.3).
5. **Required is conveyed in text and in the accessible name**, not by a red asterisk alone
   (SC 3.3.2, 1.4.1).
6. **Grouped controls use `<fieldset>` + `<legend>`** — radios, checkbox groups, and any set of
   fields sharing one question (SC 1.3.1).
7. **`autocomplete` tokens on every field that has one** (SC 1.3.5) and correct `inputmode` /
   `type` so mobile keyboards match the data.
8. **Keyboard-complete**: tab order follows visual order, no positive `tabindex`, every action
   reachable, Enter submits from a single-line field, Escape closes any popover the form opens
   (`references/interaction.md`).
9. **Focus is visible on every control** — `outline: 2px solid var(--color-focus-ring);
   outline-offset: 2px` on `:focus-visible`. Never removed, never relying on a border change
   (SC 2.4.7, 1.4.11).
10. **Status and error announcements use a live region** already present in the DOM —
    `role="status"` / `aria-live="polite"` for save state, `role="alert"` for a submit failure
    (SC 4.1.3). A region injected at the same moment as its text may not be announced.

---

## 10. Form review checklist

Fourteen items. All must pass before a form ships. Run `python scripts/audit_ui.py <path>` for
the mechanical subset (Gate 4); the rest are judgement and are checked by reading the form.

- [ ] Every field survives all four questions in §1; nothing is collected "for later".
- [ ] Every data kind uses the control from §2's table, and the option-count thresholds hold.
- [ ] No field shows an error on the first keystroke of a first pass (§3 rule 1).
- [ ] A field already in error clears the instant it becomes valid (§3 rule 3).
- [ ] Submit validates untouched and cross-field rules, and focuses the first invalid field.
- [ ] One error per field, positioned below it, naming the fix — not "Invalid input".
- [ ] Submit is enabled before the first press; disabled only in flight, with a label change.
- [ ] A failed submit loses nothing: values, selections, files, scroll position all intact.
- [ ] Every field has a real label, `autocomplete`, correct `type`/`inputmode`; groups have a
      `<fieldset>`/`<legend>`; focus ring present on all controls.
- [ ] Dirty state is visible, and unsaved changes are guarded with Save / Discard / Cancel.
- [ ] Autosave (if used) shows Saving → Saved *with a time* → Couldn't save + Retry.
- [ ] No sensitive value is persisted locally, logged, or placed in a URL (§6, §8).
- [ ] Paste works in every field; the password field has one labelled show/hide toggle.
- [ ] Usable at 320px wide, at 200% text zoom, one-handed, with 44×44 targets, and with the
      long-content cases from `references/states.md` (60-character labels, wrapped errors).
