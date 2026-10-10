# Form layout — anatomy, error wiring, save behaviour

This file owns the **mechanics** of a form: how the parts of a field stack and space, how errors
are wired to assistive technology, how submit and save behave, and the save-bar, autosave and
wizard patterns. Validation *policy* — when to validate, what the message says, how to split a
long form — is `references/forms.md`: read that for timing and copy, this for structure and
markup. Loaded in Mode E for any form, input, settings page, or wizard.

## 1. Field anatomy — five parts, one order, fixed gaps

Order, top to bottom, always: **label → hint → control → error → counter.** Nothing else goes
between them; the counter appears only when `maxLength` is enforced.

| Gap | Token | px | Why not the neighbouring value |
|---|---|---:|---|
| label → hint | `1` | 4 | 8 detaches the hint from the label it explains |
| label → control (no hint) | `1` | 4 | 8 reads as "unlabelled input near some text" |
| hint → control | `1` | 4 | |
| control → error | `1` | 4 | the message must belong to *this* field, not the next one |
| control → counter | `1` | 4 | |
| field → field | `4` | 16 | `3`/12 compact, `5`/20 comfortable |
| group → group, last field → submit row | `6` | 24 | |

**The named failure mode:** using 16px between label and input *and* between fields. Every gap is
then equal, the eye cannot tell which label owns which input, and the form reads as ten unrelated
rows. Inside-gap must be ≤ half the around-gap (`references/tokens.md` §7).

Label: `body` weight 600 `text`. Hint: `caption` `text-muted`. Error: `caption` `text-danger`
**plus an icon or glyph** — never color alone. Counter: `caption` `text-muted` `tabular-nums`.

## 2. Label placement — top by default

**Top-aligned is the default and deviating needs a reason.** The eye travels one vertical
column so scan time is lowest; there is no width negotiation with the longest label; labels
wrap to two lines without pushing controls sideways; and it is the only placement that
survives 320px and 200% text zoom unchanged.

Inline (label left of control) is acceptable in exactly two cases:

1. **A settings list of short toggles or selects** where the label is the row's sentence and the
   control sits at the right edge — `Two-factor authentication ⟶ [ on ]`. The row is the unit.
2. **A dense numeric grid** in `technical-dense` or `dark-console` where every label in the
   column is ≤ 10 characters and the same width.

Everything else: top. Floating labels are not on the list — they animate on every focus, shrink
below the 12px floor (`references/tokens.md` §6), and collide with hint text.

```html
<!-- WRONG -->
<input type="email" placeholder="Email address">

<!-- RIGHT -->
<label for="email" class="text-body font-semibold text-text">Email address</label>
<p id="email-hint" class="text-caption text-text-muted">Used for receipts only.</p>
<input id="email" type="email" autocomplete="email" inputmode="email"
       aria-describedby="email-hint" placeholder="you@example.com">
```

*Diagnosis: WRONG has no label, so AT announces "edit text, blank"; the placeholder vanishes the
instant the user types, so they cannot tell which field they are fixing when they come back;
placeholder gray is `text-subtle` (a 3:1 token) doing body work; and autofill cannot identify the
field. RIGHT keeps a placeholder as a **format example** — its only legitimate use.*

When context makes purpose obvious (a search box beside a magnifier), keep the `<label>` in the
DOM clipped to 1px — not `display:none`, which removes it from the accessibility tree.
`aria-label` is last resort: invisible to sighted users and to translation tooling.

## 3. Required vs optional, and grouping

**Mark the minority.** Mostly-required form: append `(optional)`, weight 400 `text-muted`, to the
few optional labels. Mostly-optional form: mark the required ones instead. Marking all fifteen
required fields with an asterisk conveys nothing and adds fifteen glyphs.

The visible mark is for sighted users; the native `required` attribute is what AT reads. **Ship
both**, plus a legend `* required` above the form when `*` is the mark. If a requirement becomes
conditional, set `aria-required="true"` *and* re-render the label text.

**`fieldset`/`legend` vs a plain heading** — closed rule:

| Use | When |
|---|---|
| `<fieldset><legend>` | the group **is the label**: radio group, checkbox group, address lines, a date split into day/month/year. Without the legend, "Day" is ambiguous |
| `<h2>`/`<h3>` + `<div>` | the group is a *section* of unrelated fields ("Billing", "Notifications"). A legend here makes AT prefix every field with the section name |

`fieldset` carries UA styling that fights layout: reset with `border-0 p-0 m-0` and style the
`legend`, which must be the fieldset's first child or the association is lost.

## 4. One column by default; widths that signal length

**Single column unless one of these three is true.** Two columns force an F-pattern, double the
plausible tab paths, and collapse to one column at `sm` anyway — two layouts maintained to save
vertical space nobody was scrolling.

1. **Fields that are one semantic unit**: first/last name, city/state/postal, expiry/CVC,
   min/max of a range. One line because they are one answer.
2. **An `internal-admin` / `data-tool` bulk-edit grid** where density is the requirement.
3. **A ≥ 1024px settings page with a label column** — §2's inline case: a label column, not
   two field columns.

Never split unrelated fields across columns to "balance" the form. Collapse with
`grid-cols-1 md:grid-cols-2` and `gap-x-3 gap-y-4` (12px / 16px).

**Width communicates expected input length.** A 4-digit year in a full-width box tells the user
they got the field wrong.

| Width | px | Fields |
|---|---:|---|
| xs | 88 | quantity, 2-letter state, CVC, port, age, percent |
| sm | 160 | postal code, date, phone, time, currency amount, OTP |
| md | 320 | name, email, username, URL — the single-line default |
| lg | 480 | street address, subject line, long title |
| full | — | textarea, and any field inside a ≤ 480px container |

Cap a one-column form at `max-w-[560px]`: past that a full-width input is a 100-character line.
Textareas get `rows={4}` minimum and `resize-y` — never `resize: none`.

## 5. State matrix — text field (Gate 2). All twelve rows ship; views: `references/states.md`

| State | Border | Background | Text | Other |
|---|---|---|---|---|
| default | `border` | `surface` | `text` | placeholder `text-subtle` |
| hover | `border-strong` | `surface` | `text` | `transition-colors duration-fast` (120ms) |
| focus-visible | unchanged | `surface` | `text` | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` |
| typing | `border-strong` | `surface` | `text` | `caret-color: var(--color-accent)` |
| filled | `border` | `surface` | `text` | no special style; filled is not a state to decorate |
| disabled | `border` | `surface-sunken` | `text-subtle` | `cursor-not-allowed`, no hover, not focusable |
| read-only | `border` | `surface-sunken` | `text` | focusable and selectable — §11 |
| error | `danger` | `surface` | `text` | `aria-invalid="true"` + message + icon |
| error + focus | `danger` | `surface` | `text` | ring stays `focus-ring`, **not** `danger` |
| loading (async check) | `border` | `surface` | `text` | spinner at the right inset edge, `aria-busy="true"` on the wrapper |
| success (async check) | `ok` | `surface` | `text` | only for verified async values, never "you typed something" |
| at max length | `border` | `surface` | `text` | counter `warn` at 90%, `danger` at 100% |

Two mistakes this table exists to prevent: a red focus ring on an errored field (`danger` would
then mean both "error" and "focused"), and `opacity-50` on the disabled wrapper, which drags the
label below 4.5:1 with it.

## 6. Error wiring — five mechanical requirements

1. **`aria-invalid="true"` on the control** while invalid; remove the attribute when valid.
2. **`aria-describedby` → the error element's `id`**, hint id first, error id last, space-separated.
3. **The error text is in the DOM.** A message living only in a tooltip or in a red border is
   wired to nothing.
4. **On submit failure, focus the first invalid control** (`.focus()` after render, from a ref
   map kept beside the error state). Scrolling is not focusing.
5. **Over ~8 fields, render an error summary at the top** with in-page links.

```tsx
// RIGHT — described, not announced twice
<input id={id} aria-invalid={error ? true : undefined}
  aria-describedby={[hint && hintId, error && errId].filter(Boolean).join(' ') || undefined} />
{error && <p id={errId} className="text-caption text-danger">Expiry must be in the future.</p>}
// WRONG
<input id={id} className="border-danger" />
{error && <p role="alert" className="text-red-600">Invalid input</p>}
```

*Diagnosis: WRONG conveys the error to a screen-reader user through nothing — no `aria-invalid`,
no `aria-describedby`, so the message is read as loose page text. `role="alert"` per field means
a six-error submit fires six competing announcements and the user hears fragments of each.
"Invalid input" does not say how to fix it (`references/forms.md` owns copy), and `text-red-600`
is a Tailwind literal, not a token (`references/tokens.md` §1).*

**Which live region, where** — per-field messages are *described*, the summary is *announced*:

| Element | Mechanism |
|---|---|
| per-field error | none of its own — `aria-describedby` reads it when focus reaches the field |
| async single-field result ("username taken") | `aria-live="polite"` on that one container |
| submit-failure summary | `role="alert"`, **or** `tabIndex={-1}` + `.focus()` — one, not both |
| character counter | `aria-live="polite"`, or omit. Never `assertive` |

```tsx
{errors.length > 0 && (                       /* renders above the first field, in DOM order */
  <div role="alert" className="mb-6 rounded-sm border border-danger bg-surface-sunken p-4">
    <h2 className="text-h4 text-text">{errors.length} fields need attention</h2>
    <ul className="mt-2 list-disc pl-4 text-body">{errors.map((e) => (   /* real anchors */
      <li key={e.id}><a href={`#${e.id}`} className="text-accent underline">{e.label}: {e.message}</a></li>
    ))}</ul>
  </div>)}
```

## 7. Submit behaviour

| Requirement | Exact behaviour |
|---|---|
| in-flight | `disabled` the submit button and change the label: `Save changes` → `Saving…`. Never a bare spinner replacing the label — the label is what tells AT what is happening |
| double submit | guard on a `submitting` flag, not on `disabled` alone; Enter can fire before the re-render. Return early if already submitting |
| values on failure | **never clear the form** — not one field. Re-render from the same state object |
| Enter | submits from a single-line input in a form with `<button type="submit">`. Must not submit from a `<textarea>` (Enter inserts a newline) and cannot work at all with a `<div onClick>` |
| other buttons | every non-submit button gets `type="button"`. A default-type button inside a form submits it — the most common accidental-submit bug |
| button width | reserve the widest label (`min-w-[128px]`) so `Saving…` does not shrink the button |
| success | a settings save keeps the user in place (bar disappears, inline confirmation); a create action navigates |
| never | disable submit because the form is incomplete — a disabled button gives no explanation and is not focusable. Leave it enabled and validate on submit |

## 8. Autosave vs explicit save, and the save bar

| Autosave | Explicit save |
|---|---|
| single-user document content: notes, editor body, canvas, drafts | anything with side effects: permissions, billing, alert recipients, API keys, DNS |
| trivially reversible, previous value recoverable | validated as a set (fields depend on each other) |
| the user expects a document, not a form | record is shared, or the save is audited |
| archetype `editor` | `internal-admin`, `dashboard` settings, `data-tool` |

**Indicating autosave:** a `caption` `text-muted` status beside the title — `Saved 14:22` /
`Saving…` / `Not saved — retrying` — with `aria-live="polite"`; never a toast per keystroke.
Debounce at 1000ms idle or 5s elapsed, and flush on blur and on page hide.

**The save bar — six rules:**

1. `sticky bottom-0 z-sticky`, `border-t border-border`, `bg-surface-raised`, `px-6 py-3`.
2. **Rendered only when the form is dirty.** A permanent bar with a disabled Save is a permanent
   56px of dead chrome.
3. Contents left to right: the words `Unsaved changes`, spacer, `Discard`, `Save changes`.
4. `Discard` is `type="button"`, resets to the last saved values, and confirms only if more than
   ~5 fields changed.
5. The form gets `pb-20` (80px) so the bar never covers the last field.
6. Unsaved-changes guard: a `beforeunload` listener while dirty (the browser shows its own generic
   prompt — the text is not customisable) **plus** a router-level block, because `beforeunload`
   does not fire on a client-side route change. Remove the listener when the form goes clean; a
   stale one blocks every later exit. Fade the bar in once at `duration-fast` (120ms)
   `ease-enter`; never a 240ms slide per dirty flip.

## 9. Mobile keyboards — `autocomplete`, `type`, `inputmode`

Wrong here is invisible on a desktop and hostile on a phone. Copy the row; do not improvise.

| Field | `type` | `autocomplete` | `inputmode` |
|---|---|---|---|
| Full name | `text` | `name` (`given-name`/`family-name` if split) | — |
| Email | `email` | `email` | `email` |
| Username | `text` | `username` | — |
| Password (login) | `password` | `current-password` | — |
| Password (signup) | `password` | `new-password` | — |
| One-time code | `text` | `one-time-code` | `numeric` |
| Phone | `tel` | `tel` | `tel` |
| Street address | `text` | `street-address` (`address-line1`/`2` if split) | — |
| City | `text` | `address-level2` | — |
| State / region | `text` | `address-level1` | — |
| Postal code | `text` | `postal-code` | `numeric` if digits-only |
| Country | select | `country-name` | — |
| Card number | `text` | `cc-number` | `numeric` |
| Search | `search` | `off` | `search` |

- **`type="number"` only for a true steppable quantity.** It adds spinners, rejects leading
  zeros, drops non-numeric input silently, and the scroll wheel changes the value. Digit strings
  (codes, cards, postal) are `type="text" inputmode="numeric"`.
- `enterkeyhint` matches what the key does: `next` mid-form, `done` on the last field, `send`
  when Enter submits, `search` in a search box.
- Never `autocomplete="off"` on an address or payment field to "keep it clean". Legitimate only
  for a one-time code, a search box, and values that must not be remembered.

## 10. Three-step wizard

| Concern | Rule |
|---|---|
| progress | a step list with numbers **and** labels, current one marked `aria-current="step"` plus a visual state, and a heading `Step 2 of 3: Plan`. A bare progress bar names nothing |
| validation | validate **on Next, current step only.** Never validate step 3's fields when leaving step 1 |
| Back | preserves every value, does not re-validate, is `type="button"`. Losing state on Back is the classic wizard bug: hold all steps' values in one state object *above* the step components, so an unmounted step keeps its data |
| forward jump | allowed only to already-completed steps; a step ahead of current is not a link |
| focus on change | move focus to the new step's heading (`tabIndex={-1}` + `.focus()`), not the first input — the user needs to hear which step they are on |
| last step | a review screen listing every answer with a per-section `Edit` link, then one submit. If it all fits on one screen at 768px it was never a wizard: splitting a 6-field form into 3 steps triples the interaction cost |

## 11. Read-only, view/edit toggle, destructive fields

**Read-only ≠ disabled.** `readOnly` stays focusable, tab-reachable and selectable and is announced
as read-only; `disabled` is skipped by Tab and is not reliably copyable. A value the user must copy
— API key, account ID, generated URL — is `readOnly` on `surface-sunken` with a copy button, never
`disabled`.

**View/edit toggle**, for settings read far more often than changed: the row shows label + value
as text with a right-aligned `Edit`; `Edit` swaps **that row only** to a field, focuses it, and
shows inline `Cancel` / `Save`; Escape cancels and restores the previous value, Enter commits;
both modes get `min-h-[44px]` or the page jumps on every click; one row in edit mode at a time,
and opening a second prompts if the first is dirty.

**Destructive field placement.** Never in the field flow, never adjacent to `Save`. `Delete
account` gets its own section at the **bottom**, after `border-t border-border` and 48px
(`space-12`) of separation, with a `danger` **outline** — a filled red button is the visually
heaviest thing on the page and pulls the eye all day. It needs a typed resource-name confirmation
or an undo window (`references/affordances.md` owns confirm-vs-undo), is never covered by the save
bar, and is not part of the form's submit.

## 12. Reference implementation

```tsx
// Field.tsx — the only text-field wrapper in the app. Every value is a token.
import { useId, type InputHTMLAttributes } from 'react';
const W = { xs: 'w-[88px]', sm: 'w-[160px]', md: 'w-[320px]', lg: 'w-[480px]', full: 'w-full' };
type P = { label: string; hint?: string; error?: string; optional?: boolean;
  width?: keyof typeof W; value: string; onChange: (v: string) => void }
  & Omit<InputHTMLAttributes<HTMLInputElement>, 'value' | 'onChange' | 'width'>;
export function Field({ label, hint, error, optional, width = 'md',
                        value, onChange, maxLength, ...rest }: P) {
  const id = useId(), hintId = `${id}-hint`, errId = `${id}-err`;      // ids AT relies on
  return (
    <div className="flex flex-col">
      <label htmlFor={id} className="mb-1 text-body font-semibold text-text">{label}
        {optional && <span className="font-normal text-text-muted"> (optional)</span>}</label>
      {hint && <p id={hintId} className="mb-1 text-caption text-text-muted">{hint}</p>}
      <input id={id} value={value} maxLength={maxLength} {...rest}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={error ? true : undefined}
        aria-describedby={[hint && hintId, error && errId].filter(Boolean).join(' ') || undefined}
        className={`${W[width]} min-h-[44px] rounded-sm border bg-surface px-3 text-body text-text
          placeholder:text-text-subtle transition-colors duration-fast
          focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2
          focus-visible:outline-focus-ring disabled:cursor-not-allowed
          disabled:bg-surface-sunken disabled:text-text-subtle
          ${error ? 'border-danger' : 'border-border hover:border-border-strong'}`} />
      {error && <p id={errId} className="mt-1 flex gap-1 text-caption text-danger">
        <span aria-hidden="true">▲</span>{error}</p>}
      {maxLength && <p aria-live="polite"
        className="mt-1 text-caption tabular-nums text-text-muted">{value.length}/{maxLength}</p>}
    </div>
  );
}

// SettingsForm.tsx — explicit save; the bar exists only while dirty.
export function SettingsForm({ saved, onSave }: Props) {
  const [v, setV] = useState(saved);
  const [submitting, setSubmitting] = useState(false);
  const dirty = JSON.stringify(v) !== JSON.stringify(saved);
  useEffect(() => {                                   // guard only while dirty
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);   // no stale blocker
  }, [dirty]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting) return;                           // double-submit guard
    setSubmitting(true);
    try { await onSave(v); } finally { setSubmitting(false); }  // values survive failure
  }
  return (
    <form onSubmit={submit} className="max-w-[560px] pb-20">
      <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
        <legend className="mb-2 text-h4 font-semibold text-text">Notifications</legend>
        <Field label="Reply-to address" type="email" autoComplete="email" inputMode="email"
               hint="Receipts and alerts are sent from this address."
               value={v.email} onChange={(s) => setV({ ...v, email: s })} />
        <Field label="Digest hour" width="sm" optional inputMode="numeric"
               value={v.hour} onChange={(s) => setV({ ...v, hour: s })} />
      </fieldset>
      {dirty && (                                     /* never a permanent bar */
        <div role="region" aria-label="Unsaved changes"
             className="sticky bottom-0 z-sticky flex items-center gap-3 border-t
                        border-border bg-surface-raised px-6 py-3">
          <span className="mr-auto text-body-sm text-text-muted">Unsaved changes</span>
          <button type="button" onClick={() => setV(saved)} disabled={submitting}
                  className="min-h-[44px] rounded-sm border border-border px-4 text-body
                             text-text hover:border-border-strong">Discard</button>
          <button type="submit" disabled={submitting}   /* min-w so 'Saving…' cannot shrink it */
                  className="min-h-[44px] min-w-[128px] rounded-sm bg-accent px-4 text-body
                             text-accent-text hover:bg-accent-hover disabled:opacity-70">
            {submitting ? 'Saving…' : 'Save changes'}</button>
        </div>)}
    </form>
  );
}
```

## 13. Checklist — 14 items, all blocking

1. Every control has a real `<label for>` (or a clipped visually-hidden one). No placeholder-as-label.
2. Gaps are 4 / 4 / 4 / 16 per §1, from `--space-*`. No off-scale px anywhere.
3. Labels top-aligned, or the deviation is one of §2's two cases.
4. The minority of required/optional is marked — visible mark **and** native `required`.
5. Radio and checkbox groups sit in a `fieldset` with a `legend`; sections use a heading.
6. One column unless §4 case 1, 2 or 3 applies. Container capped at 560px.
7. Field width matches expected input length (§4 table).
8. All twelve rows of the §5 matrix implemented, including read-only and at-max-length.
9. `aria-invalid` + `aria-describedby` → error id on every invalid control; error text in the DOM, and it says how to fix.
10. Submit failure focuses the first invalid field; ≥ 8 fields also renders a `role="alert"` summary with in-page links.
11. Submit disables and relabels in flight, guards double submit, loses no values on failure; non-submit buttons are `type="button"`.
12. Save bar appears only when dirty, has Discard, and is backed by a `beforeunload` **and** a router-level guard, both cleaned up.
13. `type` / `autocomplete` / `inputmode` match §9; no `type="number"` for digit strings; no gratuitous `autocomplete="off"`.
14. `python scripts/audit_ui.py <path>` exits 0.
