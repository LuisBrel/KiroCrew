# Modal dialogs — and the close-affordance contract

This file owns every overlay that blocks the page: when a modal is the wrong tool, the native `<dialog>` path,
the close contract, focus handling, scroll lock, action naming, and confirm-vs-undo. Loaded in Mode E when the
task mentions a modal, dialog, sheet, confirmation, or "are you sure". Values come from `references/tokens.md`,
states from `references/states.md`, keyboard from `references/interaction.md` — cite them, do not restate them.

## 1. Four situations where a modal is the wrong choice

The default failure is reaching for a modal because it is easy to render. A modal is correct only when the user
**must** resolve one short decision before anything else continues.

| Situation | Why the modal fails | Use instead |
|---|---|---|
| The content **is** the task: 12-field form, wizard, record detail | No URL, no back button, no history; its scroll fights the page's. Users lose work pressing Back | A route / full page |
| The user must read the page behind it: filter panel, comment thread, inspector | Blocking the background hides the thing being edited, so it gets opened and closed repeatedly | Non-modal side drawer |
| A short anchored choice: pick a status, a date, an overflow ⋯ menu | A page-blocking overlay for a 6-item list is 3× the ceremony of the decision | Popover / menu at the trigger |
| Reporting an outcome already chosen: "Saved", "3 rows deleted" | Demands a click to dismiss something needing no decision | Toast with Undo (§12) |

Also never on first page load (consent nag, newsletter, tour): the user has not acted, so nothing is blocking anything — put it inline or in a dismissible bar.

## 2. Decision table — pick exactly one

| Pattern | Background | Closes with | Use when | Not for |
|---|---|---|---|---|
| **Modal dialog** | inert + backdrop | ✕, Escape, backdrop\* | one blocking decision, ≤ 6 fields | anything with its own URL |
| **Non-modal dialog** | interactive | ✕, Escape | a floating tool kept open while working | destructive confirmation |
| **Drawer / sheet** | declare modal or not | ✕, Escape, backdrop\* if modal | side inspector; bottom sheet on mobile | primary navigation |
| **Popover / menu** | interactive | Escape, outside click, Tab away | ≤ ~10 anchored options; no ✕ needed | anything with a submit button |
| **Full page / route** | n/a | Back, Cancel, Save | the task itself; anything shareable | a yes/no question |

\* backdrop click closes **only** when dismissible — §4.3. `aria-haspopup="dialog"` on the trigger is optional
and usually noise. Never `aria-haspopup="true"` — that value means *menu*.

## 3. The native `<dialog>` element

`showModal()` is the default implementation; do not hand-roll a `<div>` overlay when it applies. **Free, so do not
write it yourself:** Tab containment; the background made inert (unclickable, untabbable — no `aria-hidden`
juggling); top-layer rendering, so the `z-index` scale in `tokens.md` §8 is never consulted; a styleable
`::backdrop`; Escape (fires `cancel`, then `close`); initial focus on `autofocus` else the first focusable
descendant; focus restored to the previous element on `close()`.

| Real limitation | What to do |
|---|---|
| Background scroll not reliably locked | Lock it yourself — §7 |
| `open` as a React prop desynchronises, and renders a *non-modal* dialog | Never `open={open}`; call `showModal()`/`close()` in an effect (§14) |
| Escape closes without telling React | `onCancel` → `preventDefault()` → your own `onClose` |
| Backdrop clicks target the dialog box itself | Keep `padding: 0` on `<dialog>`; pad the inner header/body/footer, or the padding becomes a close-hit area |
| Entry animation needs discrete-property transitions | `@starting-style` + `allow-discrete`, or toggle a class (§11) |
| `::backdrop` may not inherit custom properties | Declare its colour on `:root`, or use a literal `rgb(0 0 0 / 0.45)` — the one sanctioned literal here |

If the target excludes `<dialog>`, describe the fallback rather than assuming a polyfill: a `role="dialog"
aria-modal="true"` container, `inert` on the app root, and a manual Tab cycle.

## 4. The close contract

All four clauses hold on every modal; missing one is a Gate 3 failure (`references/affordances.md`).

**4.1 A visible labelled close control, top-right** — always, even when the footer has Cancel.

```tsx
// WRONG
<div className="absolute right-4 top-4 cursor-pointer" onClick={close}>✕</div>

// RIGHT
<button type="button" onClick={close} aria-label={`Close ${title}`}
        className="-m-2 grid h-11 w-11 place-items-center rounded-sm text-text-muted
          hover:bg-surface-sunken hover:text-text focus-visible:outline focus-visible:outline-2
          focus-visible:outline-offset-2 focus-visible:outline-focus-ring">
  <XIcon aria-hidden="true" className="h-4 w-4" />
</button>
```
*Diagnosis: WRONG has no keyboard access, no role, no accessible name, no focus ring, a ~16px target, and "✕" is announced as "multiplication x"; RIGHT holds a 16px icon in a 44px target via `-m-2`, so layout does not grow.*

**4.2 Escape always closes.** No exceptions — not even a destructive confirm, because Escape means *cancel*, the
safe outcome. Free with `<dialog>`; never swallow `cancel` without closing yourself.

**4.3 Backdrop click closes only when dismissible.** Two classes, decided at author time. Non-dismissible never means trapped: ✕ and Escape still work.

| Class | Click | Examples |
|---|---|---|
| Dismissible | closes | detail preview, read-only info, lightbox, shortcut sheet, a picker with no typed input |
| Non-dismissible | ignored | destructive confirm, a form with unsaved input, an in-flight submit, a required step |

**4.4 Never backdrop-dismiss over unsaved input — guard instead.** A dialog is *dirty* when any field differs from
its value at open. While dirty, backdrop click is ignored and ✕ / Escape / Cancel open the guard.

```tsx
// WRONG — silently destroys four minutes of typing
<dialog onClick={(e) => { if (e.target === ref.current) onClose(); }}>

// RIGHT
const requestClose = () => (isDirty ? setGuardOpen(true) : onClose());
<dialog onClick={(e) => { if (dismissible && !isDirty && e.target === ref.current) onClose(); }}
        onCancel={(e) => { e.preventDefault(); requestClose(); }}>
```
*Diagnosis: WRONG treats every backdrop click as consent; RIGHT lets dirtiness veto the cheapest, most accidental dismissal path while keeping Escape and ✕ working.*

Guard copy — name the object and the consequence. `beforeunload` is a separate browser-owned guard for tab close:
register it only while dirty, and it does not replace this dialog.

| Slot | Right | Wrong |
|---|---|---|
| Title | `Discard changes?` | `Are you sure?` |
| Body | `Your edits to "Q3 forecast" haven't been saved. Closing now discards them.` | `Unsaved changes will be lost.` |
| Safe action (focused) | `Keep editing` | `No` / `Cancel` |
| Destructive action | `Discard changes` | `Yes` / `OK` |

## 5. Focus management, in order

1. **On open, focus one thing**, in this order: (a) the first text input, if the dialog's job is typing; (b) the
   safe/cancel action, if its job is confirming something destructive; (c) the dialog container, if it is read-only
   content. **Never** the destructive primary — an Enter keypress already in flight would fire it. Not the title,
   not the ✕: focusing ✕ makes the first Enter close the dialog.
2. **Trap while open.** Free with `showModal()`. Hand-rolled: cycle Tab between first and last focusable
   descendants, ✕ included. **On close, return focus to the trigger** — free with `<dialog>` if it still exists.
3. **When the trigger unmounted** (its row was deleted, its toolbar collapsed), focus the nearest surviving
   ancestor: the list/table that contained it → the page heading region with `tabindex="-1"` → `document.body`
   last. Announce the outcome in a polite live region, because focus landing on a container says nothing.

```tsx
// WRONG — focus falls to <body>; the keyboard user restarts at the top of the page
const del = async () => { await deleteRow(id); setOpen(false); };

// RIGHT
const del = async () => {
  await deleteRow(id);
  setOpen(false);
  requestAnimationFrame(() => tableRef.current?.focus()); // container has tabindex="-1"
  announce(`Invoice ${id} deleted`);                      // aria-live="polite" region
};
```
*Diagnosis: WRONG destroys the element that held focus, so the browser resets to the document root.*

## 6. Roles and labelling

| Concern | Rule |
|---|---|
| `role` | Native `<dialog>` already has `role="dialog"`. Add nothing |
| `aria-modal` | Do **not** set it on a `<dialog>` opened with `showModal()`; the platform conveys modality. Use `aria-modal="true"` only on a hand-rolled `role="dialog"` div |
| `role="alertdialog"` | Only when it interrupts unprompted **and** carries a message needing acknowledgement: session expiring, unsaved-changes guard, permanent-delete confirm. "Rename file" is not one |
| Name and description | `aria-labelledby` → the visible `<h2>` title (every modal has one; `<h2>`, never a restarted `<h1>`). `aria-describedby` → the one-sentence body paragraph, **not** the whole scrolling body |

```tsx
// WRONG — bodyId wraps 40 fields
<dialog role="dialog" aria-modal="true" aria-label="dialog" aria-describedby={bodyId}>
// RIGHT
<dialog aria-labelledby={titleId} aria-describedby={descId}>
  <h2 id={titleId}>Delete workspace</h2>
  <p id={descId}>This removes 214 projects and cannot be undone.</p>
```
*Diagnosis: WRONG duplicates implicit semantics, names the dialog "dialog", reads 40 fields aloud first.*

## 7. Scroll lock and long content

Removing the scrollbar reflows the page ~15px wider, so reserve the gutter permanently and lock on `html` — never
`position: fixed` on `<body>`, which resets scroll to the top and is the most common regression here. If iOS Safari forces it, save `window.scrollY` and restore it with `scrollTo` after.

```css
html { scrollbar-gutter: stable; }
html:has(dialog[open]) { overflow: hidden; }          /* on html: scroll position survives */
dialog.modal {                                        /* body scrolls; header + footer stay */
  display: flex; flex-direction: column; padding: 0;  /* padding: 0 — see section 3 */
  max-height: min(40rem, 100dvh - var(--space-8));    /* dvh, not vh: mobile browser chrome */
}
.modal-header, .modal-footer { flex: 0 0 auto; padding: var(--space-6); }
.modal-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain;
              padding: var(--space-6); }
```

`min-height: 0` is load-bearing: without it the flex child refuses to shrink below its content and the footer is
pushed off-screen. `overscroll-behavior: contain` stops scroll chaining to the page at the end of the body. Give header and footer a `--color-border` rule so the scroll boundary is visible.

## 8. Actions — placement, order, naming

**One convention, product-wide:** footer, right-aligned, primary **last** (rightmost), Cancel to its left,
`gap: var(--space-3)`. A tertiary action kept away from the primary may sit far-left with
`justify-content: space-between`. Never mix right-primary and left-primary across two dialogs in one product. **The primary names the action** and must make sense read alone.

| Wrong | Right | Why |
|---|---|---|
| `OK` | `Delete 3 items` | Users click without reading the body; the button is the last defence |
| `Yes` / `No` | `Discard changes` / `Keep editing` | "Yes" to "Discard changes?" is ambiguous read aloud |
| `Submit`, `Confirm` | `Send invitation`, `Cancel subscription` | Names the effect, not the mechanism |

```tsx
// WRONG
<footer className="flex justify-center gap-2">
  <button className="bg-red-600 text-white">Yes</button><button>No</button></footer>

// RIGHT
<footer className="flex justify-end gap-3 border-t border-border p-6">
  <button type="button" onClick={requestClose}
          className="h-9 rounded-sm border border-border px-4 text-body">Cancel</button>
  <button type="button" onClick={confirm} disabled={busy}
          className="h-9 rounded-sm bg-danger px-4 text-body text-accent-text disabled:opacity-60"
  >{busy ? 'Deleting…' : 'Delete 3 items'}</button>
</footer>
```
*Diagnosis: WRONG centres the actions so their position moves with label length, hard-codes `bg-red-600`
(`TOKEN001`), labels both buttons meaninglessly, puts the destructive one first, and has no in-flight state.*

Destructive treatment: `bg-danger` with `accent-text` re-verified against it (`tokens.md` §3 flags that pair), the
count in the label, no backdrop dismissal, not the focused element. In flight: disable the primary, swap to the
present participle, keep Cancel enabled only if the request is abortable, and **never close before the response** — a
dialog that vanishes then errors has nowhere to put the error. Errors render in the body above the fields in a focused `role="alert"` region, values preserved.

## 9. Nested dialogs — one level only

A dialog may open the unsaved-changes guard or one confirm; two levels means the flow belongs on a page. Escape closes
**the top dialog only** (automatic with `<dialog>`'s top-layer stack; hand-rolled, stop propagation at the topmost
overlay). The child does not re-dim: a second `::backdrop` over the first doubles the darkening, so set the nested one
to `transparent` and separate with `--shadow-lg` in light mode or `border` plus a lightness step in dark (`tokens.md` §8). Closing the child returns focus to whatever held it in the parent, not its first field.

## 10. Mobile, under 640px

A centred card wastes the screen and puts ✕ out of thumb reach. Go full-screen — or a bottom sheet for ≤ 3 choices.

| Property | ≥ 640px | < 640px |
|---|---|---|
| Size | `min(32rem, 100vw - 2rem)` × `min(40rem, 100dvh - 32px)` | `100vw × 100dvh` |
| Radius / padding | `--radius-lg` per style system / `--space-6` | `0` (top-only for a sheet) / `--space-4` |
| Footer | row, right-aligned | `flex-col-reverse`, full-width, `min-height: 44px` |
| Bottom inset | — | `padding-bottom: max(var(--space-4), env(safe-area-inset-bottom))` |
| Entry | scale + fade | slide up from the bottom edge |

Keep ✕ top-right even full-screen. A back-chevron top-left is acceptable *instead*, only when the dialog is genuinely a navigation step. Never both.

## 11. Animation

| Phase | Duration | Easing | Transform |
|---|---:|---|---|
| Enter | 240ms `--duration-slow` | `--ease-enter` | `opacity 0→1`, `scale(0.96)→1` |
| Exit | 180ms `--duration-base` | `--ease-exit` | reverse — **exit is faster than enter** |
| Backdrop | matches the phase | same | `opacity` only |
| Mobile sheet | same | same | `translateY(100%)→0` instead of scale |

Scale never starts below `0.95` (reads as a zoom) or above `1.0` (a shrink-in reads as a mistake). Never animate
`width`, `height`, `top`, `max-height` — `tokens.md` §9 tier 3. Reduced motion keeps the opacity transition and
drops the transform; do not delete the transition (`tokens.md` §9). If the target excludes `@starting-style` or
`transition-behavior: allow-discrete`, toggle an `.is-open` class one frame after mount with the same numbers.

```css
dialog.modal { opacity: 0; transform: scale(0.96);
  transition: opacity var(--duration-slow) var(--ease-enter),
              transform var(--duration-slow) var(--ease-enter),
              overlay var(--duration-slow) allow-discrete,
              display var(--duration-slow) allow-discrete; }
dialog.modal[open] { opacity: 1; transform: scale(1); }
@starting-style { dialog.modal[open] { opacity: 0; transform: scale(0.96); } }
/* durations already collapse to 0ms via the token media query; only drop the transform */
@media (prefers-reduced-motion: reduce) { dialog.modal, dialog.modal[open] { transform: none; } }
```

## 12. Confirm vs undo

**Default: act immediately, then offer Undo for 10 seconds in a toast.** A confirm taxes every user to protect the
rare mistake; undo costs only the user who erred, and it survives the click-through reflex that makes confirms
ineffective. A confirm dialog is **mandatory** in exactly these five cases, and nowhere else:

| # | Case | Example |
|---|---|---|
| 1 | Unrecoverable loss — no tombstone, no trash, no backup | Purge an audit log; empty a bucket |
| 2 | The effect leaves the system and reaches other people | Send 4,000 emails; publish; invite |
| 3 | Money or quota moves irreversibly | Charge a card; release funds |
| 4 | A one-way state transition | Submit an exam; close an account; finalise a period |
| 5 | Discarding in-progress work the user typed | The §4.4 guard |

Escalate case 1 to typed confirmation (type the resource name) only above roughly 50 affected objects, or when the
object is shared with other people. Below that it is theatre users learn to paste through.

```tsx
// WRONG — a blocking dialog for a recoverable action, and no undo either
onDelete={() => setConfirmOpen(true)}          // deleting one draft comment

// RIGHT
onDelete={async () => {
  const undo = optimisticallyRemove(comment.id);
  toast('Comment deleted', { action: { label: 'Undo', onClick: undo }, duration: 10_000 });
  await api.delete(comment.id);                // on failure: restore state + error toast
}}
```
*Diagnosis: WRONG spends a blocking dialog on a trivially reversible action.* Never both silent and permanent: an action that is neither confirmed nor undoable is a bug, whatever its size.


## 13. State matrix — Gate 2, every row specified before shipping (`references/states.md`)

| State | Behaviour |
|---|---|
| Closed | Not in the DOM, or `<dialog>` without `open`. No tab stops. Background scrollable |
| Opening · idle | 240ms enter, Escape still cancels mid-enter · then focus per §5.1, background inert, scroll locked |
| Open, scrolled | Body scrolls, header/footer fixed, boundary rules visible, page behind unmoved |
| Content overflow | Long unbroken title wraps (`overflow-wrap: anywhere`), never truncates; body scrolls |
| Dirty | Backdrop click ignored; ✕/Escape/Cancel open the guard; `beforeunload` registered |
| Submitting | Primary disabled + present participle; Cancel enabled only if abortable; Escape ignored until settled; no auto-close |
| Error, retryable | `role="alert"` message above the fields, focused; all values preserved; primary re-enabled with its original label |
| Error, permanent | Message plus one exit path; primary replaced by `Close` |
| Offline | Primary disabled **with the reason shown beside it**; retries when connectivity returns |
| Success | Dialog closes, toast confirms, focus returns per §5.2/§5.3 |
| Destructive confirm | `role="alertdialog"`, no backdrop dismiss, focus on the safe action, count in the primary label |
| Nested child open | Parent stays mounted and visible, backdrop unchanged, its controls not focusable |
| < 640px · reduced motion | Full-screen per §10 with safe-area inset · opacity only, 0ms |
| Closing | 180ms exit; input refused immediately, so a double Enter cannot submit twice |

✕ and each footer button additionally specify `default · hover · active · focus-visible · disabled · loading`. The
focus style is exactly `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` on `:focus-visible`.

## 14. Reference implementation

```tsx
import { useEffect, useId, useRef, type ReactNode } from 'react';

type ModalProps = {
  open: boolean; onClose: () => void;    // caller routes onClose through its dirty check
  title: string; description?: string; children: ReactNode; footer: ReactNode;
  dismissible?: boolean;                 // false for destructive confirms and dirty forms
  alert?: boolean;                       // true -> role="alertdialog" (section 6)
};

export function Modal({ open, onClose, title, description,
                        dismissible = true, alert = false, children, footer }: ModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId(), descId = useId();

  useEffect(() => {  // imperative, not `open={open}`: the attribute renders a NON-modal dialog
    const d = ref.current; if (!d) return;
    if (open && !d.open) d.showModal(); else if (!open && d.open) d.close();
  }, [open]);

  useEffect(() => {  // browsers do not lock document scroll reliably; html, not body
    if (!open) return;
    const html = document.documentElement, prev = html.style.overflow;
    html.style.overflow = 'hidden';
    return () => { html.style.overflow = prev; };
  }, [open]);

  // caller: autofocus per 5.1; dismissible={false} when dirty; wrap onClose in the 4.4 guard
  return (
    <dialog ref={ref}
      role={alert ? 'alertdialog' : undefined}  /* no aria-modal: showModal conveys it */
      aria-labelledby={titleId} aria-describedby={description ? descId : undefined}
      onCancel={(e) => { e.preventDefault(); onClose(); }}      /* Escape -> our state */
      onClick={(e) => { if (dismissible && e.target === ref.current) onClose(); }}
      className="modal m-auto flex w-[min(32rem,100vw-2rem)] max-h-[min(40rem,100dvh-2rem)]
        flex-col overflow-hidden rounded-lg border border-border bg-surface-raised p-0 text-text
        shadow-lg backdrop:bg-[rgb(0_0_0/0.45)] max-sm:h-dvh max-sm:max-h-none
        max-sm:w-screen max-sm:rounded-none">
      <header className="flex shrink-0 items-start gap-4 border-b border-border p-6 max-sm:p-4">
        <h2 id={titleId} className="flex-1 text-h4 font-semibold [overflow-wrap:anywhere]">
          {title}</h2>
        <button type="button" onClick={onClose} aria-label={`Close ${title}`}   /* see 4.1 */
          className="-m-2 grid h-11 w-11 place-items-center rounded-sm text-text-muted
            transition-colors duration-fast hover:bg-surface-sunken hover:text-text
            focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2
            focus-visible:outline-focus-ring"><XIcon aria-hidden="true" className="h-4 w-4" />
        </button></header>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-6 max-sm:p-4">
        {description && <p id={descId} className="text-body text-text-muted">{description}</p>}
        {children}</div>{/* body scrolls, header + footer stay: section 7 */}
      <footer className="flex shrink-0 justify-end gap-3 border-t border-border p-6
        max-sm:flex-col-reverse max-sm:p-4
        max-sm:pb-[max(1rem,env(safe-area-inset-bottom))]">{footer}</footer>
    </dialog>);
}
```

## 15. Checklist — 12 items, all must pass

1. A modal is the right pattern (§1, §2) — not a page, drawer, popover, or toast.
2. Labelled ✕ top-right, keyboard reachable, 44×44 hit area, styled hover and `:focus-visible`.
3. Escape closes in every variant, including destructive confirms.
4. Backdrop click closes if and only if dismissible; never while dirty or submitting.
5. Dirty state opens the guard with the §4.4 copy; the safe action is focused.
6. Focus enters per §5.1, is trapped, returns to the trigger or a named surviving container + announcement.
7. `aria-labelledby` on a visible `<h2>`, `aria-describedby` on one sentence, no redundant `role`/`aria-modal`.
8. Scroll locked on `html`, `scrollbar-gutter: stable`, position intact, `overscroll-behavior: contain`.
9. Header and footer fixed, body scrolls, `min-height: 0` present, `max-height` in `dvh`.
10. Primary names the action with its count; footer order matches the one convention; in-flight keeps it open.
11. Full-screen under 640px with safe-area inset and stacked full-width buttons.
12. Enter 240ms / exit 180ms, reduced motion drops the transform, `python scripts/audit_ui.py <path>` exits 0.
