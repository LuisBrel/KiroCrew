# React + Tailwind — implementation conventions

This file owns Mode D when the target is React with Tailwind: how tokens reach Tailwind, how
classes are organised, how state is expressed, which hooks to write, and one worked component. It
loads after the spec is approved (Gate 5) and assumes the token file passes Gate 4. Values come
from `references/tokens.md`, state matrices from `references/states.md`, keyboard models from
`references/interaction.md` — this file does not re-derive them.

## 1. The eight non-negotiables

Every component satisfies all eight. Not "usually". Each has a script that catches it.

| # | Rule | The specific wrong thing you are about to do | Caught by |
|---|---|---|---|
| 1 | **Tokens only** — no hex, no `bg-gray-100`, no `p-[15px]`, no `duration-300` | reaching for `text-gray-600` because it is the class you have seen most | `TOKEN001`/`002`/`004` |
| 2 | **Semantic element** — `<button>`, `<a href>`, `<input>`, `<table>`, `<nav>` | `<div onClick>` with `cursor-pointer`, or `<a href="#">` as a button | `SEM001`, `SEM002` |
| 3 | **Forward `ref`, spread the rest** — `{...rest}` last, `className` merged | swallowing `aria-*`, `id`, `onBlur`, so the component cannot be labelled | review |
| 4 | **State as data attributes on the DOM**, not only in JS | a chain of ternaries inside `className` | §4 |
| 5 | **All ten interactive states styled** — default, hover, active, focus-visible, disabled, loading, error, selected, indeterminate, read-only | styling default + hover and shipping | `STATE001`/`002` |
| 6 | **Keyboard model complete** for the widget's role | mouse-only dropdown; no Escape on an overlay | `FOCUS004` |
| 7 | **Accessible name on every control** — real `<label>`, or `aria-label` if icon-only | placeholder as the label | `A11Y002`, `A11Y003` |
| 8 | **Focus visible, never removed** | `outline-none` with no replacement ring | `FOCUS001` |

On #8: `scripts/tokens.py emit --format css` ships a global `outline: 2px solid
var(--color-focus-ring); outline-offset: 2px` on `:focus-visible` for `a, button, input, select,
textarea, summary, [tabindex]`, so for native elements you write **no focus classes at all**. Add
`focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring` only for
a focusable thing outside that list (a `[role="option"]` row) or a ring inside a clipped container.
```tsx
// WRONG
<div className="cursor-pointer rounded-md bg-blue-600 p-[10px] text-white
                outline-none hover:opacity-80" onClick={onSave}>Save</div>

// RIGHT
<button type="button" onClick={onSave} disabled={saving}
  className="rounded-sm bg-accent px-3 py-2 text-body text-accent-text transition-colors
    duration-fast hover:bg-accent-hover disabled:cursor-not-allowed
    disabled:bg-surface-sunken disabled:text-text-subtle">
  {saving ? 'Saving…' : 'Save'}
</button>
```

*Diagnosis: WRONG has seven defects — not focusable, not in the tab order, no Enter/Space, no role
or name for a screen reader, two hard-coded colours, `10px` off the 4px scale, `outline-none`
deleting the only focus indicator, and `hover:opacity-80` fading the label's contrast with the
fill. RIGHT is one element and every state is a real style.*

## 2. Wiring tokens into Tailwind

**The mechanism, both versions: Tailwind's colour and size names map to `var(--color-*)`, and the
variables live on `:root`.** That indirection is the only reason a theme, a density and a user
accent change at runtime with no rebuild (`references/tokens.md` §11). A utility that compiles to
a hex kills runtime theming, and nobody notices until dark mode is toggled.

**Determine the version before writing a line. Never guess silently.** Run
`grep -n '"tailwindcss"' package.json` and `ls tailwind.config.*`, then state what you found:
"Tailwind v3 per package.json, so config-based mapping."

| Signal | Verdict |
|---|---|
| `"tailwindcss": "^3.x"`; a `tailwind.config.js` with `content: [...]`; `@tailwind base;` in CSS | v3 |
| `"tailwindcss": "^4.x"`; `@import "tailwindcss";` and no config file; `@tailwindcss/postcss` | v4 |
| conflicting signals (v4 dep, stale v3 config) | say so and ask |
| no Tailwind in `package.json` at all | do not add it — use `references/html-css.md` |

**v3 — `tailwind.config.js`.** `scripts/tokens.py emit --format tailwind` writes the whole fragment;
merge it into `theme.extend` and never hand-edit it. Every entry is a name pointing at a variable —
`colors: { surface: 'var(--color-surface)' }` for the seventeen semantic names and six ramps, then
`spacing`, `borderRadius`, `fontSize` (`['var(--text-body)', { lineHeight: 'var(--leading-body)'
}]`), `transitionDuration`, `zIndex` and `boxShadow` alike.

**v4 — CSS-first `@theme`.** No JS config. The namespace prefix decides which utilities get
generated: `--color-*` → `bg-`/`text-`/`border-`, `--radius-*` → `rounded-`, `--text-*` → font size,
`--shadow-*` → `shadow-`, `--ease-*` → `ease-`. Spacing derives from one multiplier, so
`--spacing: 4px` reproduces the 4px scale exactly (`p-4` = 16px).
```css
@import "tailwindcss";
@import "./tokens.css";          /* the emitted :root variables. Load this first. */

@theme inline {
  --color-surface: var(--color-surface);   /* one line per semantic token */
  --spacing: 4px;
  --radius-sm: 4px; --radius-md: 8px; --radius-lg: 12px;
}
```

`inline` is what keeps the utility pointing at the variable instead of baking in its value.
**Verify, do not trust:** build, then search the output CSS for `.bg-surface`. If it reads
`background-color: var(--color-surface)`, runtime theming works; if it reads a hex, fall back to
arbitrary values (`bg-[var(--color-surface)]`) or a stylesheet swap — and say which you used.

Two traps in either version. **The `/opacity` modifier:** `bg-text/40` needs the colour in a form
Tailwind can splice alpha into, and a bare `var(--color-text)` may emit a declaration the browser
drops silently — for a translucent overlay or `::backdrop`, define it once in CSS as a component
token. **Dark mode needs nothing extra in Tailwind:** the variables change under
`:root[data-theme="dark"]` and every utility follows, so never write `dark:bg-neutral-800`, which
reintroduces the palette you just removed. `dark:` is only for a *structural* difference, e.g.
`shadow-md dark:shadow-none`.

## 3. Class organisation

**The `cn()` util. Six lines. Put it at `src/lib/cn.ts` and import it everywhere.**
```ts
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
```

`clsx` flattens conditionals and arrays; `twMerge` resolves conflicts last-wins. Without it,
`cn('p-2', 'p-6')` emits both and CSS source order — not your intent — decides. **The consumer's
`className` is always the last argument**: the only reason someone can fix a one-off spacing
problem without a new prop or a fork.

Gotcha for this token set: `text-body` (a size) and `text-text-muted` (a colour) share the
`text-` prefix. Check once that `cn('text-body', 'text-text-muted')` returns **both**; if one is
dropped, the merge library is grouping them, and tailwind-merge exposes an extend entry point for
registering custom size and colour groups.

**Ordering inside a class string**, so a missing state is visible in review: layout → box →
typography → colour → border → shadow → motion → `hover:` → `focus-visible:` → `active:` →
`disabled:` → `data-[…]:` → `aria-[…]:` → responsive.

**Variants as a plain object, not a ternary chain.** `cva` is optional.
```tsx
const variant = {
  primary: 'bg-accent text-accent-text hover:bg-accent-hover',
  secondary: 'bg-surface text-text border border-border hover:bg-surface-sunken',
  danger: 'bg-danger text-accent-text hover:brightness-95',
  ghost: 'bg-transparent text-text-muted hover:bg-surface-sunken hover:text-text',
} as const
const size = { sm: 'h-8 px-2 text-body-sm', md: 'h-10 px-3 text-body' } as const
// then: className={cn(BASE, variant[kind], size[s], className)}
// WRONG: className={`px-3 ${kind === 'primary' ? 'bg-accent text-accent-text'
//   : kind === 'danger' ? 'bg-danger text-accent-text' : 'bg-surface'} ${extra}`}
// Diagnosis: an unlisted kind falls through to a silent default, the hover state is
// missing from two branches, and `extra` cannot override px-3.
```

Reach for `cva` only at three or more independent axes plus compound rules (`ghost` + `sm` needs
different padding). Below that it is a dependency bought for a type you could write.

## 4. State as data attributes

Put state **on the DOM**, then style it with a data variant: one source of truth, inspectable in
devtools, assertable in a test, and the styles read as a matrix instead of nested ternaries.
```tsx
// WRONG
<li className={`px-3 py-2 ${isSelected ? 'bg-accent-50 text-accent' : ''}
                ${isOpen ? 'rounded-b-none' : ''} ${busy ? 'opacity-50' : ''}`}>

// RIGHT
<li data-state={isOpen ? 'open' : 'closed'} data-selected={isSelected || undefined}
    aria-busy={busy || undefined}
    className="px-3 py-2 text-body text-text transition-colors duration-fast
      hover:bg-surface-sunken data-[selected]:bg-accent-50 data-[selected]:text-accent
      data-[state=open]:rounded-b-none aria-busy:text-text-subtle">
```

*Diagnosis: WRONG cannot express "selected **and** hovered" without a fourth ternary,
`opacity-50` drops the text under 4.5:1 (`STATE001`), and busy is invisible to a screen reader.
RIGHT sets three attributes both a test and a screen reader can see.*

| Need | Write |
|---|---|
| own state | `data-state="open\|closed\|loading\|selected\|indeterminate"` → `data-[state=open]:` |
| boolean state | `data-selected={x \|\| undefined}` → `data-[selected]:`. Omit the attribute when false — `data-selected="false"` still matches the variant |
| validity | `aria-invalid={hasError \|\| undefined}` → `aria-[invalid=true]:border-danger` |
| parent → child, sibling → sibling | `group` on the parent + `group-hover:` / `group-data-[state=open]:` on the child; `peer` on the input + `peer-disabled:` / `peer-invalid:` on the label |
| disabled | the real `disabled` attribute → `disabled:`. A class alone does not stop the click |

Two hard rules. **Never `opacity` for disabled** — it fails contrast; use
`disabled:bg-surface-sunken disabled:text-text-subtle disabled:cursor-not-allowed`. And **never
`pointer-events-none` on a container to fake disabled** — it kills the tooltip explaining why the
control is disabled (`SEL002`).

## 5. Composition

**Compound components with context.** Use when the parts must be arrangeable by the consumer and
share state (tabs, accordion, select, table). `Object.assign(Tabs, { List, Tab, Panel })` gives
`<Tabs.Tab>` from one import.
```tsx
const TabsCtx = React.createContext<{ value: string; set: (v: string) => void } | null>(null)
function useTabs(part: string) {
  const ctx = React.useContext(TabsCtx)
  if (!ctx) throw new Error(`<Tabs.${part}> must be inside <Tabs>`)   // the throw is the
  return ctx        // feature: a misplaced part fails loudly, not as a dead control
}
```

**Slots vs children.** One arbitrary region → `children`. Two or more named regions
(header/body/footer, leading/trailing icon) → named props taking `ReactNode` (`icon`, `footer`),
never `children` plus positional guessing. Consumer must control the rendered element (a router
`Link` instead of `<a>`) → `asChild`:

a `Slot` that calls `React.cloneElement(children, { ...props, ...children.props, className:
cn(props.className, children.props.className) })` — child props last so they win, and `className`
merged explicitly because spreading would otherwise drop one side. Four caveats. (1) Exactly one element child; a fragment or a string throws. (2) Merge `className`
and every `on*` handler by hand or one side is dropped silently. (3) `ref` needs composing, and how
differs by version — in React 19 `ref` is a normal prop, before that use `forwardRef` plus a merge
helper. (4) The child must forward props to a DOM node, which a third party may not.

**A polymorphic `as` prop is usually not worth it:** generics nobody can read and broken
autocomplete, to avoid writing a second component. Write `<Button>` and `<ButtonLink>`.

## 6. The six hooks worth writing

Use `useId` from React — it exists, it is SSR-safe, and a hand-rolled counter is the classic
hydration mismatch. `const id = useId()`, then derive `${id}-error` and `${id}-help`.

**useControllableState**, described rather than shown because the trap is one line: hold
`useState(defaultValue)` internally, treat the component as controlled when `prop !== undefined`,
return `[controlled ? prop : internal, set]`, and inside `set` write internal state **only when
uncontrolled** before always calling `onChange?.(next)`. Writing internal state while controlled
gives two sources of truth that drift.
```ts
// pointerdown, not click: click fires after mouseup, so a text drag starting inside
// and ending outside would close the panel. Ignore non-primary buttons.
function useOnClickOutside(ref: React.RefObject<HTMLElement>, onOutside: () => void) {
  React.useEffect(() => {
    const h = (e: PointerEvent) => {
      if (e.button !== 0) return
      if (ref.current && !ref.current.contains(e.target as Node)) onOutside()
    }
    document.addEventListener('pointerdown', h)
    return () => document.removeEventListener('pointerdown', h)
  }, [ref, onOutside])
}

// SSR-safe: server and first client render both return `initial`, so no mismatch.
function useMediaQuery(query: string, initial = false) {
  const [matches, setMatches] = React.useState(initial)
  React.useEffect(() => {
    const mql = window.matchMedia(query)
    const on = () => setMatches(mql.matches)
    on(); mql.addEventListener('change', on)
    return () => mql.removeEventListener('change', on)
  }, [query])
  return matches
}
const usePrefersReducedMotion = () => useMediaQuery('(prefers-reduced-motion: reduce)', false)
function useDebouncedValue<T>(value: T, ms = 200) {
  const [debounced, setDebounced] = React.useState(value)
  React.useEffect(() => {
    const t = setTimeout(() => setDebounced(value), ms)
    return () => clearTimeout(t)          // without this, every keystroke lands
  }, [value, ms])
  return debounced
}
```

**Focus trap: prefer native `<dialog>` with `showModal()`.** It traps focus, makes the rest of the
page inert, gives a `::backdrop`, closes on Escape, and returns focus to the opener — free, in
every current browser. A hand-written trap must enumerate focusable elements, re-query after every
DOM change, handle Shift+Tab at both edges, and restore focus on unmount: 60 lines that will still
be wrong somewhere. Write your own only for a non-modal overlay that must still constrain focus,
and say in a comment why `<dialog>` was insufficient. Two details you own: call `showModal()` from
an effect (the `open` attribute gives a *non-modal* dialog with no trap), and block Escape on a
dirty form with `onCancel` + `preventDefault()`.

## 7. Forms

**Controlled or uncontrolled, one rule:** controlled (`value` + `onChange`) only if a *render*
depends on each keystroke — live validation, a character counter, a dependent field, a filtered
list. Otherwise uncontrolled with `defaultValue`, read on submit via `new
FormData(e.currentTarget)`. A controlled field nothing observes re-renders the whole form per
keypress and buys nothing.

**Timing** (full matrix in `references/forms.md`): validate on `blur`, not `change`; after a
failed submit revalidate on `change` so the error clears as they fix it; never show an error on
a field the user has not visited.

Use the platform check and replace its message — the built-in string is untranslated and says
nothing actionable. On the input: `onInvalid={(e) =>
e.currentTarget.setCustomValidity('Enter a work email like name@company.com.')}` plus
`onInput={(e) => e.currentTarget.setCustomValidity('')}`. That second handler is mandatory, or a
non-empty custom message keeps the field invalid forever.

**The accessible error wiring — four parts, all four or it is decoration:** a real `<label
htmlFor>`; `aria-invalid={!!error || undefined}` on the field; `aria-describedby` pointing at the
message's id; the message next to the field with that id. Styled with
`aria-[invalid=true]:border-danger`; §10 shows it assembled. A red border alone conveys by colour
only (1.4.1); a summary at the top of the form is an addition, never a replacement.

**Pending state:** disable submit in flight, change its label to what is happening (`Saving…`, not
a spinner alone), keep every entered value on failure, and put the outcome in a live region. React
19 offers `useActionState` and `useOptimistic`; a `useState` status string works anywhere and is
what §10 uses.

## 8. Performance that actually affects the interface

| Concern | Threshold / rule |
|---|---|
| Virtualize | over ~200 visible rows, or any row containing a chart. Below that, pagination is simpler and keeps Ctrl+F working |
| `key` | a stable id from the data. **Never the array index** in a sortable or filterable list — React reuses the wrong node and typed input jumps rows |
| `React.memo` | usually not the fix. The cause is normally a fresh object or array literal in a prop, or state held too high. Move state down, profile, then memo |
| Animation | `transform` and `opacity` only. Never `width`, `height`, `top`, `margin` (`MOTION003`) |
| Overlays | `React.lazy` the modal, command palette, date picker, chart library — none are on the first-paint path |
| Fonts / images | `font-display: swap` plus a real fallback stack, never blocking first paint; always `width` and `height` (or `aspect-ratio`) on images so nothing shifts on load (`ROBUST001`) |
| Skeletons | reserve the final layout's exact box. A spinner over a blank page and a jump on arrival are the same bug |

## 9. SSR and hydration hazards

1. **No `window`, `document`, `localStorage` or `matchMedia` at module scope or in a render body.**
   Read them in `useEffect`. The mistake is `const isDark = window.matchMedia(...)` up top.
2. **`useId` for every generated id.** `Math.random()` or a module counter differs between server
   and client, and the label silently stops labelling.
3. **Theme flash.** A theme read from `localStorage` in an effect paints light first, then snaps.
   Fix: a blocking inline `<script>` in `<head>` setting
   `document.documentElement.dataset.theme` before first paint. A deferred module is too late.
4. **Reduced motion is read at render time, not once at startup.** Use the §6 hook so a mid-session
   OS change is honoured. The emitted CSS already collapses `--duration-*` to `0ms` under
   `prefers-reduced-motion`; the hook is for what CSS cannot express (skipping an auto-scroll).
5. **Do not gate content on `mounted`.** `if (!mounted) return null` fixes the warning by deleting
   the server-rendered HTML, costing the first paint and the crawler.

## 10. Worked example — SettingsPanel

A form, a native select, a table with an empty state, and a confirm dialog. Every value is a
token, every state styled, keyboard-complete. Read it as the shape your output should have; the
two hoisted class strings are §3's variant-map rule at its smallest scale.
```tsx
'use client'
import { useEffect, useId, useRef, useState } from 'react'
import { cn } from '@/lib/cn'

type Member = { id: string; email: string; seats: number }
const RETENTION = [['7', '7 days'], ['30', '30 days'], ['365', '1 year']] as const
const FIELD = `h-10 min-w-0 rounded-sm border border-border bg-surface px-3 text-body text-text
  placeholder:text-text-subtle transition-colors duration-fast hover:border-border-strong
  aria-[invalid=true]:border-danger read-only:bg-surface-sunken disabled:bg-surface-sunken`
const BTN = `h-10 rounded-sm px-4 text-body transition-colors duration-fast
  disabled:cursor-not-allowed disabled:bg-surface-sunken disabled:text-text-subtle`   // §3

export function SettingsPanel({ members, onInvite, onRemove }: {
  members: Member[]
  onInvite: (email: string, retention: string) => Promise<void>
  onRemove: (id: string) => Promise<void>
}) {
  const [email, setEmail] = useState('')
  const [retention, setRetention] = useState('30')
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle')
  const [pending, setPending] = useState<Member | null>(null)
  const id = useId(), errId = `${id}-error`
  const error = status === 'error' ? 'That address was rejected. Check the domain.' : null

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setStatus('saving')
    try { await onInvite(email, retention); setEmail(''); setStatus('saved') }
    catch { setStatus('error') }                       // the typed value is kept
  }
  return (
    <section className="rounded-md border border-border bg-surface p-6">
      <h2 className="text-h4 text-text">Workspace access</h2>
      <p className="mt-1 text-body-sm text-text-muted">Invites arrive within a minute.</p>
      <form onSubmit={submit} noValidate className="mt-6 flex flex-wrap items-end gap-3">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <label htmlFor={id} className="text-body-sm text-text">Work email</label>
          <input id={id} type="email" required autoComplete="email" value={email}
            onChange={(e) => { setEmail(e.target.value); if (error) setStatus('idle') }}
            aria-invalid={!!error || undefined} aria-describedby={error ? errId : undefined}
            className={cn(FIELD, 'w-full')} />
        </div>
        <div className="flex flex-col gap-1">
          <label htmlFor={`${id}-r`} className="text-body-sm text-text">Log retention</label>
          <select id={`${id}-r`} value={retention} className={cn(FIELD, 'px-2')}
            onChange={(e) => setRetention(e.target.value)}>
            {RETENTION.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
          </select>
        </div>
        <button type="submit" disabled={status === 'saving' || email.length === 0}
          className={cn(BTN, 'bg-accent text-accent-text hover:bg-accent-hover')}>
          {status === 'saving' ? 'Inviting…' : 'Invite'}
        </button>
      </form>
      {error ? <p id={errId} className="mt-1 text-caption text-danger">{error}</p> : null}
      <p aria-live="polite" className="mt-1 text-caption text-ok">
        {status === 'saved' ? 'Invitation sent.' : ''}</p>

      <div className="mt-6 flex items-baseline justify-between">
        <h3 className="text-body text-text">Members</h3>
        <span className="text-caption text-text-muted tabular-nums">
          {members.length} of 25 seats</span>
      </div>
      {members.length === 0 ? (
        <p className="mt-3 rounded-sm border border-border bg-surface-sunken p-4 text-body-sm
          text-text-muted">Nobody has joined yet. Invite someone above.</p>) : (
        <div className="mt-3 max-h-80 overflow-y-auto rounded-sm border border-border">
          <table className="w-full border-collapse text-body-sm">
            <caption className="sr-only">Workspace members and their seat counts</caption>
            <thead className="sticky top-0 z-sticky bg-surface-sunken">
              <tr className="[&>th]:p-3 [&>th]:font-semibold [&>th]:text-text">
                <th scope="col" className="text-left">Email</th>
                <th scope="col" className="text-right">Seats</th>
                <th scope="col"><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.id} className="border-t border-border transition-colors
                  duration-fast hover:bg-surface-raised">
                  <td className="max-w-0 truncate p-3 text-text" title={m.email}>{m.email}</td>
                  <td className="p-3 text-right text-text tabular-nums">{m.seats}</td>
                  <td className="p-3 text-right"><button type="button"
                    onClick={() => setPending(m)} className="rounded-sm px-2 py-1 text-body-sm
                      text-danger transition-colors duration-fast hover:bg-surface-sunken">
                    Remove<span className="sr-only"> {m.email}</span>
                  </button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>)}
      <ConfirmDialog open={!!pending} title="Remove member?" confirmLabel="Remove"
        body={pending ? `${pending.email} loses access immediately.` : ''}
        onCancel={() => setPending(null)} onConfirm={async () => {
          if (pending) await onRemove(pending.id); setPending(null) }} />
    </section>
  )
}

// Native <dialog> supplies the focus trap, the backdrop, Escape and focus return, so this
// stays short enough to be correct. Style ::backdrop in CSS (see the §2 opacity trap).
function ConfirmDialog({ open, title, body, confirmLabel, onCancel, onConfirm }:
  { open: boolean; title: string; body: string; confirmLabel: string
    onCancel: () => void; onConfirm: () => Promise<void> }) {
  const ref = useRef<HTMLDialogElement>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    const el = ref.current; if (!el) return
    if (open && !el.open) el.showModal()            // showModal, not the open attribute
    if (!open && el.open) el.close()
  }, [open])
  return (
    <dialog ref={ref} onClose={onCancel} aria-labelledby="cd-title"
      className="confirm-dialog w-[min(30rem,calc(100vw-2rem))] rounded-md border border-border
        bg-surface-raised p-6 text-text shadow-lg">
      <h2 id="cd-title" className="text-h4">{title}</h2>
      <p className="mt-2 text-body text-text-muted">{body}</p>
      <div className="mt-6 flex justify-end gap-3">
        <button type="button" onClick={onCancel} disabled={busy}
          className={cn(BTN, 'border border-border text-text hover:bg-surface-sunken')}>
          Cancel</button>
        <button type="button" autoFocus aria-busy={busy || undefined} disabled={busy}
          onClick={async () => { setBusy(true); try { await onConfirm() } finally { setBusy(false) } }}
          className={cn(BTN, 'bg-danger text-accent-text hover:brightness-95')}>
          {busy ? 'Removing…' : confirmLabel}</button>
      </div>
    </dialog>
  )
}
```

Seven decisions a weaker model skips, none optional: `type` on every button (a bare button inside a
form submits it — `SEM005`); `noValidate` plus explicit `aria-invalid` so the messages are yours;
the typed email surviving a failed submit; `aria-live` so success is announced, not only shown;
`max-w-0 truncate` with a `title` so a long address truncates and stays readable; `sr-only` text
inside Remove so twelve identical buttons get twelve distinct accessible names; and no backdrop
dismissal on a destructive confirmation. Then run `python scripts/audit_ui.py src/`.

## 11. React review checklist

Fifteen items. Every one is a yes, or the component is not done.

1. Zero hex values, zero `bg-*-500` palette classes, zero off-scale px in the diff.
2. Every clickable thing is a `<button>` or an `<a href>` with a real destination.
3. Every control has an accessible name; icon-only controls carry `aria-label`.
4. Every `<button>` inside a `<form>` has an explicit `type`.
5. Hover, active, focus-visible, disabled and loading are styled; disabled avoids `opacity`.
6. Focus indicator present; no `outline-none` without a replacement ring.
7. Overlays: Escape closes, focus enters on open and returns to the trigger; destructive ones do not dismiss on a backdrop click.
8. Lists use a stable `key` from the data, never the index.
9. State lives in `data-*` / `aria-*` attributes, not only in a ternary.
10. `className` merges via `cn()` with the consumer's value last; `{...rest}` and `ref` reach the DOM node.
11. Empty, loading and error branches exist for every data-driven view.
12. `useId` for ids; no `window` at module scope; no `Math.random()` in render.
13. Only `transform` and `opacity` animated; no duration above 300ms.
14. Long strings truncate with a `title` and stay selectable; numbers use `tabular-nums`, right-aligned.
15. `python scripts/audit_ui.py <paths>` and `python scripts/tokens.py contrast --tokens <file>` both exit 0.
