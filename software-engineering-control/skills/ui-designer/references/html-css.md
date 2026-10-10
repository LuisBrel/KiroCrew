# Zero-build HTML and CSS

This file owns the no-framework path: one `.html` file, one `.css` file, optionally one small
`.js` file, opened straight in a browser with no bundler and no install. It loads in Mode D
when React is not warranted, and it is the only path that works in a CMS block, a docs page,
or a `file://` handoff. Token values are not restated here — see `references/tokens.md`.

## 1. When this path is right, and when it is not

Use zero-build HTML/CSS when **any one** of these is true:

1. **A mockup or style preview** — "show me what it looks like", including two style systems
   side by side from `references/style-systems.md`.
2. **A single-screen tool** — a converter, a form that POSTs, an internal dashboard read by
   fewer than ten people.
3. **An embedded context** where no build runs: a CMS block, a docs page, a `file://` handoff.
4. **Longevity over features** — a file that still opens in 2036, no dependency awaiting a CVE.
5. **Progressive enhancement is a requirement**, not a preference: public sector, low
   bandwidth, "must work with JS blocked".

Do **not** use it when:

| Situation | Why it fails here | Go to |
|---|---|---|
| Shared state across ≥ 3 views | You hand-roll a reactive store and it desyncs | `references/react-tailwind.md` |
| Over ~500 rows filtering/sorting live | Manual DOM diffing; needs virtualization | same |
| The component is reused in an existing React app | Two systems for one button is worse than either | same |

The tradeoff: you lose componentization and type-checking; you gain zero install, instant
load, a file the user can read. Under ~400 lines of markup it wins.

## 2. Document skeleton

Exactly this `<head>` — every line is load-bearing, and the comments say why.

```html
<!doctype html>
<html lang="en" data-density="default">
<head>
  <meta charset="utf-8">                                <!-- first, before any text -->
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">        <!-- UA form controls + scrollbars follow -->
  <meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#0d1117" media="(prefers-color-scheme: dark)">
  <title>API keys — Settings · Acme</title>             <!-- specific → section → product -->
  <link rel="stylesheet" href="tokens.css"><link rel="stylesheet" href="app.css">  <!-- emitted, then yours -->
</head>
```

```html
<!-- WRONG --> <title>Home</title>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
```
*Diagnosis: `maximum-scale=1` and `user-scalable=no` block pinch-zoom, failing WCAG 1.4.4
outright — the most common accessibility defect in hand-written HTML. `Home` tells a user
with 14 tabs open nothing, and makes a useless bookmark.*

Landmarks and heading order, once per page:
- One `<header>`, one `<main id="main">`, one `<footer>`. A `<nav>`/`<aside>` gets `aria-label`
  when there are two or more of that kind.
- First focusable element is a skip link to `#main` (styled in §8, never `display:none`).
- Exactly one `<h1>`; never skip a level going down. Pick the level by depth and the size by
  token — `.text-h4` on an `<h2>` is correct and common.
- `<section>` needs an accessible name to be a landmark; without one use `<div>`.

## 3. A reset worth using

```css
*, *::before, *::after { box-sizing: border-box; }        /* padding never grows a box */
* { margin: 0; }                                          /* UA margins are arbitrary; opt in */
html { -webkit-text-size-adjust: 100%; }                  /* iOS stops inflating landscape text */
body { min-height: 100dvh; }                              /* dvh survives mobile URL bars */
body, input, button, select, textarea, optgroup { font: inherit; color: inherit; }  /* controls opt out */
img, svg, video, canvas { display: block; max-width: 100%; }  /* kills the inline-baseline gap */
img { height: auto; }                                     /* preserves ratio with width set */
ul[class], ol[class] { list-style: none; padding: 0; }     /* only lists you styled; keeps semantics */
p, h1, h2, h3, h4, li { overflow-wrap: break-word; }      /* a 60-char token cannot overflow */
h1, h2, h3, h4 { text-wrap: balance; line-height: 1.2; }  /* no one-word last line */
p { text-wrap: pretty; }                                  /* no orphan; ignored where unsupported */
button, [role="button"] { cursor: pointer; }              /* UA gives buttons default cursor */
:target { scroll-margin-block-start: var(--space-16); }   /* anchor lands below a sticky header */
table { border-collapse: collapse; }                      /* one 1px rule, not two */
textarea { resize: vertical; }                            /* horizontal resize breaks layouts */
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }                          /* never smooth-scroll for these users */
}
```

Do **not** add `* { transition: none }`, `outline: none`, `user-select: none`, or a global
`scroll-behavior: smooth` — the last causes motion sickness and is the most-copied bad line.

## 4. Tokens as CSS custom properties

Naming contract emitted by `python scripts/tokens.py emit --format css`: `--color-<semantic>`
(the 17 names), `--accent-<step>`/`--neutral-<step>` (ramps), `--space-<n>`,
`--radius-<sm|md|lg|full>`, `--font-size-<step>`, `--duration-<name>`, `--ease-<enter|exit|move>`,
`--shadow-<level>`, `--z-<layer>`, plus three density vars. Semantics: `tokens.md` §3, §10, §11.

```css
:root {
  color-scheme: light;
  --accent-200:#cddaf7; --accent-300:#a3c0f4; --accent-500:#2b78ec; --accent-600:#1560c6; --accent-700:#154d93;
  --color-surface:#ffffff; --color-surface-raised:#f7f7f8; --color-surface-sunken:#edeef0;
  --color-text:#24272c; --color-text-muted:#5c6371; --color-text-subtle:#747c8d;
  --color-border:#747c8d; --color-border-strong:#5c6371;
  --color-accent:var(--accent-600); --color-accent-hover:var(--accent-700);
  --color-accent-text:#ffffff; --color-focus-ring:var(--accent-500);
  --color-danger:#bf2432; --color-warn:#895902; --color-ok:#197230; --color-info:#0b62bd;
  --space-1:4px; --space-2:8px; --space-3:12px; --space-4:16px; --space-6:24px; --space-8:32px; --space-16:64px;
  --radius-sm:4px; --radius-md:8px; --radius-lg:12px; --radius-full:9999px;
  --font-size-caption:12px; --font-size-body-sm:13px; --font-size-body:14px; --font-size-h4:18px; --font-size-h2:24px;
  --duration-fast:120ms; --duration-base:180ms; --duration-slow:240ms;
  --ease-enter:cubic-bezier(0,0,.2,1); --ease-exit:cubic-bezier(.4,0,1,1);
  --shadow-sm:0 1px 2px rgba(16,22,26,.08); --shadow-lg:0 4px 8px rgba(16,22,26,.12);
  --z-raised:10; --z-sticky:100; --z-overlay:1000; --z-modal:1100; --z-toast:1200;
  --row-height:40px; --gap-base:12px; --font-size-base:14px;   /* density: only these three */
}
:root[data-theme="dark"] { color-scheme: dark;
  --color-surface:#0d1117; --color-surface-raised:#161b22; --color-surface-sunken:#010409;
  --color-text:#e6edf3; --color-text-muted:#959ca8; --color-border-strong:#959ca8;
  --color-accent:var(--accent-300); --color-accent-hover:var(--accent-200);
  --color-accent-text:#111318;                      /* flips: dark accent is a light fill */
  --color-danger:#efafb0; --color-warn:#f5d785; --color-ok:#54d77f; --color-info:#9bc2f8;
  --shadow-sm:none; --shadow-lg:none;               /* elevation is lightness in dark */
}
/* Explicit choice must beat the OS. Both selectors compute to the same specificity, so
   the :not() — not source order — is what makes a chosen light theme survive. */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { color-scheme: dark;
    /* the dark declarations again, verbatim — generated by `new --mode dark` + `emit` */ }
}
:root[data-density="compact"]     { --row-height:32px; --gap-base:8px;  --font-size-base:13px; }
:root[data-density="comfortable"] { --row-height:48px; --gap-base:16px; --font-size-base:16px; }
@media (prefers-reduced-motion: reduce) {           /* collapse, never delete transitions */
  :root { --duration-fast:0ms; --duration-base:0ms; --duration-slow:0ms; }
}
```

```css
@media (prefers-color-scheme: dark) { :root { --color-surface:#000; --color-text:#fff; } } /* WRONG */
```
*Diagnosis: three defects. No `:not([data-theme="light"])`, so a user who explicitly picked
light still gets dark; `#000` leaves nothing below it for `surface-sunken` and haloes on
OLED; `#fff` text is the pure-white glare `tokens.md` §5.4 forbids.*

Set it in a **blocking inline `<script>` in `<head>`** —
`document.documentElement.dataset.theme = localStorage.theme || ''` — or the page flashes light.

## 5. Modern CSS to use

| Feature | Use it for | Minimal form | Support note |
|---|---|---|---|
| Nesting | co-locating a component's states | `.card { & > h3 { … } &:hover { … } }` | All 2023+ browsers. `&` is required; bare `h3 {}` also works but write `&` |
| `:has()` | styling a parent from a child | `.field:has(input:user-invalid) label { color: var(--color-danger) }` | All 2023+. The only selector that reads forward; replaces most JS class toggling |
| `:where()` / `:is()` | zero-specificity defaults / grouping that keeps specificity | `:where(a){color:…}` · `:is(h1,h2,h3)+p{…}` | Universal. `:where` in resets so app CSS wins without `!important`; `:is` everywhere else |
| Container queries | a component that adapts to its slot | see below | All 2023+. Prefer over media queries for components |
| `clamp()` | fluid type and gutters | `padding-inline: clamp(1rem, 4vw, 2.5rem)` | Universal |
| `aspect-ratio` | reserving media space | `img { aspect-ratio: 16/9 }` | Universal. Kills layout shift |
| `gap` | all spacing between flex/grid children | `display:flex; gap:var(--space-2)` | Universal. Replaces every margin hack |
| Logical properties | RTL and vertical writing | `margin-inline-start`, `padding-block`, `inset-inline-end` | Universal. Use these, not `left`/`right` |
| `color-mix()` | one-off tints from a token | `background: color-mix(in oklab, var(--color-accent) 12%, transparent)` | All 2023+. Never for text — unverifiable contrast |
| `@layer` | ordering reset < base < components | `@layer reset, base, components, utilities;` | All 2022+. Later layer wins regardless of specificity |
| `:focus-visible` | the focus ring | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` | Universal. The offset is load-bearing (`tokens.md` §3) |
| `accent-color` | native checkbox/radio/range tint | `:root { accent-color: var(--color-accent) }` | Universal. One line instead of a custom checkbox |
| `scrollbar-gutter` | no width jump when content grows | `html { scrollbar-gutter: stable }` | Chromium + Firefox; Safari ignores it harmlessly |
| `text-wrap` | headline and paragraph ragging | `balance` on headings, `pretty` on `<p>` | Newer; degrades to normal wrapping. Free win |
| `popover` attribute | menus, tooltips, non-modal overlays | §6 | Newer (2024 baseline). Needs a `@supports` fallback |
| Anchor positioning | tethering a popover to its trigger | `anchor-name` / `position-anchor` | Chromium only as of 2026. **Always** ship an absolute-positioned fallback |

Two that need more than one line:
```css
.card { container-type: inline-size; }             /* the element being measured */
@container (min-width: 30rem) {                    /* NOT the viewport — this card's width */
  .card__body { display: grid; grid-template-columns: 1fr auto; gap: var(--space-4); }
}
/* Intrinsic grid: no breakpoints at all; wraps on available space. */
.grid-auto { display: grid; gap: var(--space-4);
  grid-template-columns: repeat(auto-fit, minmax(min(18rem, 100%), 1fr)); }
```

```css
.stat { font-size: clamp(0.7rem, 3vw, 4rem); }   /* WRONG */
```
*Diagnosis: the floor is 11.2px, under the 12px floor, and `3vw` alone computes 9.6px at
320px; a viewport-only term also ignores OS text zoom. A clamp floor is ≥ 0.75rem and the
middle term includes rem: `clamp(0.875rem, 0.8rem + 0.5vw, 1rem)`.*

## 6. Native elements that replace JavaScript

| Element | You get free | Limitation | CSS hook |
|---|---|---|---|
| `<dialog>` + `.showModal()` | focus moves in, focus trapped, Escape closes, returns focus to trigger, `inert` background, top layer | Backdrop click needs ~4 lines of JS; open/close animation needs `@starting-style` or `display` in `transition-behavior` | `dialog[open]`, `dialog::backdrop` |
| `<details>`/`<summary>` | click and Enter/Space toggle, `aria-expanded` implied, findable by Ctrl+F when open | No animation of the open height without JS; `name=` accordion grouping is newer | `details[open]`, `summary::marker` |
| `<select>` | full keyboard model, type-ahead, native mobile picker, `<optgroup>` headers | Option list is barely styleable; no multi-select chips, no search | `select:disabled`, `option:checked` |
| `<datalist>` | autocomplete suggestions with no JS, free-text still allowed | No styling of the list at all; inconsistent announcement across screen readers | none — accept the UA look |
| Constraint validation (`required`, `type`, `pattern`, `min`, `maxlength`) | client-side check, submit blocked, per-locale messages | Default bubbles are ugly and vanish; you must `novalidate` + render your own (§8) | `:user-invalid`, `:user-valid`, `:required` |
| `<output>` | live region by default, so calculated results are announced | Only announces text changes, not attribute changes | `output:empty` |
| `<progress>` (omit `value` for indeterminate) | a bar announced as a progressbar | Cross-browser styling is a rabbit hole; a styled `<div role="progressbar">` is often less work | `progress:indeterminate` |
| `popover` attribute | light-dismiss (Escape + outside click), top layer, no focus trap — correct for menus | Positioning is on you until anchor positioning is universal | `:popover-open` |

```html
<!-- RIGHT: a disclosure with zero JS -->
<details><summary>Advanced options</summary><div class="disclosure__body">…</div></details>
<!-- WRONG -->
<div class="summary" onclick="this.nextElementSibling.classList.toggle('open')">Advanced options</div>
```
*Diagnosis: no keyboard access, no role, no focus, no `aria-expanded`, invisible to
Ctrl+F, and it fails `audit_ui.py`'s div-as-button rule. `<details>` is fewer bytes.*

Rule: **if a native element does 80% of it, extend the native element.** Rebuilding a
`<select>` means rebuilding type-ahead, Home/End, Escape-restores-previous-value and the
mobile picker — the full keyboard model is in `SKILL.md` Gate 3.

## 7. Progressive enhancement

The baseline: **the page is useful with the `<script>` tag deleted.** Content is in the HTML,
links are real `href`s, forms have `action` + `method`, the initial sort order is sensible.

```css
@supports (anchor-name: --x)     { .menu { position-anchor: --trigger; } }         /* enhance */
@supports not (anchor-name: --x) { .menu { position: absolute; inset-block-start: 100%; } }
```
```js
if (HTMLDialogElement.prototype.showModal) document.body.classList.add('js-dialog'); // gate
```
Six patterns that genuinely need JS. Everything else on this page is CSS.
```js
// 1. Focus trap — ONLY if you cannot use <dialog>; showModal() does this natively.
const F='a[href],button:not([disabled]),input:not([disabled]),select,textarea,[tabindex]:not([tabindex="-1"])';
function trap(box, e) {
  if (e.key !== 'Tab') return;
  const n = [...box.querySelectorAll(F)].filter(el => el.offsetParent !== null);
  if (!n.length) return;
  const first = n[0], last = n.at(-1), a = document.activeElement;
  if (e.shiftKey && a === first) { last.focus(); e.preventDefault(); }
  else if (!e.shiftKey && a === last) { first.focus(); e.preventDefault(); }   // wrap both ways
}
// 2. Click-outside — pointerdown, not click, and always paired with Escape.
function dismissOn(panel, close) {
  const down = e => { if (!panel.contains(e.target)) close(); };
  const key  = e => { if (e.key === 'Escape') { close(); e.stopPropagation(); } };
  document.addEventListener('pointerdown', down); document.addEventListener('keydown', key);
  return () => { document.removeEventListener('pointerdown', down);
                 document.removeEventListener('keydown', key); };   // callers must call this
}
// 3. Type-ahead in a listbox: printable keys accumulate for 500ms, then reset.
let buf = '', t;
function typeAhead(items, key) {                   // items: array of elements
  if (key.length !== 1 || key === ' ') return null;
  clearTimeout(t); buf += key.toLowerCase(); t = setTimeout(() => buf = '', 500);
  return items.find(el => el.textContent.trim().toLowerCase().startsWith(buf)) || null;
}
// 4. Debounce a filter input. 150ms: below it you fire per keystroke, above it lags.
const debounce = (fn, ms = 150) =>
  { let id; return (...a) => { clearTimeout(id); id = setTimeout(() => fn(...a), ms); }; };
// 5. Sort a table body. Numeric-aware; caller sets aria-sort on the <th>.
function sortRows(tbody, col, dir) {               // dir: 1 asc, -1 desc
  const val = tr => tr.children[col].dataset.sort ?? tr.children[col].textContent.trim();
  const num = s => Number(String(s).replace(/[,\s$%]/g, ''));
  tbody.append(...[...tbody.rows].sort((a, b) => {   // append moves rows; no innerHTML rebuild
    const x = val(a), y = val(b), nx = num(x), ny = num(y);
    return dir * ((!isNaN(nx) && !isNaN(ny)) ? nx - ny : x.localeCompare(y, undefined, {numeric:true}));
  }));
}
// 6. Copy, with the visible confirmation that makes it a real affordance.
async function copy(text, btn) {
  try { await navigator.clipboard.writeText(text); } catch { return; }  // denied: claim nothing
  const was = btn.textContent; btn.textContent = 'Copied';
  setTimeout(() => { btn.textContent = was; }, 1200);   // revert; never leave a stale label
}
```

Each fits under 15 lines — the budget before a framework is cheaper. Writing a seventh? §1.

## 8. A complete worked page

A settings page: header with a theme toggle, sidebar nav, validated form, sortable table with
an empty state, `<dialog>` confirm. Copy it; `app.js` is §7 patterns 2, 5 and 6 on these IDs.

```html
<!doctype html>
<html lang="en" data-density="default">
<head><!-- exactly the five meta tags + title + two links from §2 --></head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="appbar"><span class="brand">Acme</span>
  <button type="button" id="theme-toggle" aria-pressed="false">Dark theme</button></header>
<div class="shell">
  <nav class="side" aria-label="Settings sections"><ul>
    <li><a href="/settings/keys" aria-current="page">API keys</a></li>
    <li><a href="/settings/profile">Profile</a></li>
    <li><a href="/settings/billing">Billing</a></li>
  </ul></nav>
  <main id="main">
    <h1>API keys</h1>
    <form class="card" id="new-key" action="/api/keys" method="post" novalidate>
      <h2>Create a key</h2>
      <div class="field"><label for="label">Label <abbr title="required" aria-hidden="true">*</abbr></label>
        <input id="label" name="label" required minlength="2" maxlength="40"
               autocomplete="off" spellcheck="false" aria-describedby="label-help label-err">
        <p class="help" id="label-help">Shown in the audit log. 2–40 characters.</p>
        <p class="err" id="label-err" role="alert" hidden></p>
      </div>
      <div class="field"><label for="scope">Scope</label>
        <select id="scope" name="scope">
          <optgroup label="Read"><option value="r:all" selected>All resources</option></optgroup>
          <optgroup label="Write"><option value="w:jobs">Jobs only</option></optgroup>
        </select></div>
      <button class="btn btn--primary" type="submit">Create key</button>
    </form>
    <h2>Existing keys <span class="count">2 of 5</span></h2>
    <div class="table-wrap">
      <table id="keys"><caption class="sr-only">API keys. Column headers sort the table.</caption>
        <thead><tr>
          <th scope="col" aria-sort="ascending"><button type="button" data-sort="0">Label</button></th>
          <th scope="col"><button type="button" data-sort="1">Created</button></th>
          <th scope="col" class="num"><button type="button" data-sort="2">Calls</button></th>
          <th scope="col"><span class="sr-only">Actions</span></th>
        </tr></thead>
        <tbody>
          <tr><th scope="row">ci-runner</th>
            <td><time datetime="2026-07-02">2 Jul 2026</time></td>
            <td class="num" data-sort="18204">18,204</td>
            <td><button type="button" class="btn btn--danger" data-revoke="ci-runner">Revoke</button></td></tr>
          <!-- …one <tr> per key, same shape -->
        </tbody>
      </table>
      <p class="empty" hidden>No keys yet. Create one above to start calling the API.</p>
    </div>
  </main>
</div>
<dialog id="confirm" aria-labelledby="confirm-title"><form method="dialog">
  <h2 id="confirm-title">Revoke <span id="confirm-name"></span>?</h2>
  <p>Requests signed with this key start failing immediately. This cannot be undone.</p>
  <footer><button class="btn" value="cancel">Cancel</button>
    <button class="btn btn--danger" value="revoke">Revoke key</button></footer>
</form></dialog>
<script src="app.js" defer></script>
</body></html>
```

```css
@layer reset, base, layout, components;   /* tokens.css owns :root; app.css owns the rest */
@layer base {
  body { background:var(--color-surface); color:var(--color-text); font:var(--font-size-base)/1.5 system-ui, sans-serif; }
  :focus-visible { outline:2px solid var(--color-focus-ring); outline-offset:2px; }   /* every control */
  h1 { font-size:var(--font-size-h2); }  h2 { font-size:var(--font-size-h4); margin-block:var(--space-6) var(--space-2); }
  .sr-only { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
  .skip { position:absolute; inset-block-start:-3rem; inset-inline-start:var(--space-4); z-index:var(--z-toast);
    padding:var(--space-2) var(--space-3); background:var(--color-surface-raised); border-radius:var(--radius-sm);
    transition:inset-block-start var(--duration-fast) var(--ease-enter); }
  .skip:focus { inset-block-start:var(--space-2); }   /* visible on focus, not hidden */
}
@layer layout {
  .appbar { display:flex; align-items:center; justify-content:space-between; gap:var(--space-4); position:sticky;
    inset-block-start:0; z-index:var(--z-sticky); min-height:56px; padding-inline:var(--space-4);
    background:var(--color-surface-raised); border-block-end:1px solid var(--color-border); }
  .brand { font-weight:600; }  .side ul { list-style:none; padding:0; display:grid; gap:var(--space-1); }
  .shell { display:grid; grid-template-columns:14rem minmax(0,1fr); gap:var(--space-8); max-width:80rem;
    margin-inline:auto; padding:var(--space-6) var(--space-4); }
  @media (max-width:767px) { .shell { grid-template-columns:minmax(0,1fr); gap:var(--space-4); }
                             .side ul { display:flex; gap:var(--space-1); overflow-x:auto; } }
  .side a { display:block; min-height:44px; padding:var(--space-2) var(--space-3); border-radius:var(--radius-sm);
    color:var(--color-text-muted); text-decoration:none; }
  .side a:hover { background:var(--color-surface-sunken); color:var(--color-text); }
  .side a[aria-current="page"] { color:var(--color-accent); font-weight:600;
    background:color-mix(in oklab, var(--color-accent) 10%, transparent); }
}
@layer components {
  .card { display:grid; gap:var(--space-4); max-width:36rem; padding:var(--space-4);
    background:var(--color-surface-raised); border:1px solid var(--color-border); border-radius:var(--radius-sm); }
  .field { display:grid; gap:var(--space-1); }  label { font-weight:600; font-size:var(--font-size-body-sm); }
  abbr { color:var(--color-danger); text-decoration:none; }
  input, select { min-height:44px; padding:var(--space-2) var(--space-3); background:var(--color-surface);
    color:var(--color-text); border:1px solid var(--color-border); border-radius:var(--radius-sm);
    transition:border-color var(--duration-fast) var(--ease-enter); }
  input:hover, select:hover { border-color:var(--color-border-strong); }
  .help { color:var(--color-text-muted); font-size:var(--font-size-caption); }
  .err  { color:var(--color-danger); font-size:var(--font-size-caption); }
  .err::before { content:"⚠ "; }                        /* never color alone (1.4.1) */
  .field:has(input:user-invalid) input { border-color:var(--color-danger); }
  .btn { min-height:44px; padding:var(--space-2) var(--space-4); font-weight:600; justify-self:start;
    background:var(--color-surface); color:var(--color-text); border:1px solid var(--color-border);
    border-radius:var(--radius-sm); transition:background-color var(--duration-fast) var(--ease-enter),
                                               border-color var(--duration-fast) var(--ease-enter); }
  .btn:hover { background:var(--color-surface-sunken); border-color:var(--color-border-strong); }
  .btn:active { translate:0 1px; }  .btn[disabled] { opacity:.55; cursor:not-allowed; }
  .btn--primary { background:var(--color-accent); color:var(--color-accent-text); border-color:var(--color-accent); }
  .btn--primary:hover { background:var(--color-accent-hover); border-color:var(--color-accent-hover); }
  .btn--danger { color:var(--color-danger); }
  .btn--danger:hover { background:color-mix(in oklab, var(--color-danger) 12%, transparent); }
  .num { text-align:end; font-variant-numeric:tabular-nums; }   /* columns cannot jitter */
  .count { color:var(--color-text-muted); font-size:var(--font-size-caption); font-weight:400; }
  .table-wrap { overflow-x:auto; border:1px solid var(--color-border); border-radius:var(--radius-sm); }
  table { width:100%; font-size:var(--font-size-body); }  tbody tr:hover { background:var(--color-surface-raised); }
  th, td { text-align:start; padding:0 var(--space-3); height:var(--row-height); white-space:nowrap;
    border-block-end:1px solid var(--color-border); }
  thead th { position:sticky; inset-block-start:56px; z-index:var(--z-raised);   /* under the appbar */
    background:var(--color-surface-sunken); font-size:var(--font-size-body-sm); }
  thead th button { all:unset; cursor:pointer; display:inline-flex; align-items:center; gap:var(--space-1);
    min-height:44px; font-weight:600; }
  th[aria-sort="ascending"] button::after { content:"▲"; font-size:.7em; }
  th[aria-sort="descending"] button::after { content:"▼"; font-size:.7em; }
  tbody tr:last-child :is(th,td) { border-block-end:0; }
  .empty { padding:var(--space-8) var(--space-4); text-align:center; color:var(--color-text-muted); }
  dialog { max-width:min(28rem, calc(100vw - var(--space-8))); padding:var(--space-6); box-shadow:var(--shadow-lg);
    background:var(--color-surface-raised); color:var(--color-text); border:1px solid var(--color-border);
    border-radius:var(--radius-md); }
  dialog::backdrop { background:rgb(0 0 0 / .45); }  dialog form { display:grid; gap:var(--space-4); }
  dialog footer { display:flex; gap:var(--space-3); justify-content:flex-end; }
}
```

Why it passes: every value is a token; `:focus-visible` is styled once, globally; sort headers
are real `<button>`s in `<th>` with `aria-sort`; the empty state is in the markup; the confirm
is a `<dialog>`, so Escape and focus-return are native; row headers are `<th scope="row">`;
numbers are `tabular-nums` and end-aligned; the table scrolls rather than collapsing at 320px;
the error carries an icon. Still run `python scripts/audit_ui.py` before believing that.

**Backdrop dismissal is deliberately absent** — this dialog is a destructive
confirmation, so a stray click must not dismiss it (`SKILL.md` Gate 3).

## 9. Print

A print stylesheet is a finished edge (`SKILL.md` "premium" property 6): invoices,
reports and settings pages do get saved to PDF, and the default result is navigation
on page 1 and a table split mid-row.

```css
@media print {
  .appbar, .side, .skip, .btn, dialog { display: none !important; }  /* chrome has no meaning on paper */
  :root { --color-surface:#fff; --color-text:#000; }                 /* ink, not screen tokens */
  .shell { display: block; padding: 0; }                             /* single column */
  thead { display: table-header-group; }                             /* header repeats per page */
  tr, .card, h2 { break-inside: avoid; }                             /* no row split across pages */
  a[href^="http"]::after { content: " (" attr(href) ")"; font-size: 90%; }
}
```

Five rules, five failures avoided. Check the print preview at A4 and Letter: 30 seconds.

## 10. Checklist

Every item is verifiable by reading the file. Do not tick one from memory.
1. `<meta name="viewport">` has **no** `maximum-scale` or `user-scalable=no`.
2. `<meta name="color-scheme">` present and `color-scheme` set in `:root` and dark.
3. Zero hex/rgb/px literals outside `tokens.css` (`audit_ui.py` `TOKEN001`/`TOKEN002`).
4. One `<h1>`, no skipped heading levels, `<main id="main">` + skip link first.
5. Every input has a real `<label for>`; no placeholder used as a label.
6. `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` on `:focus-visible`, and
   `outline: none` appears nowhere.
7. Every clickable is `<button>`/`<a href>` — no `onclick` on a `div` or `span`.
8. Interactive rows/controls have hover **and** active states; targets ≥ 44×44.
9. Overlays: `<dialog>`+`showModal()` or `popover`; Escape closes; no backdrop
   dismissal on destructive or dirty-form dialogs.
10. Empty state, error text, and long-string wrapping all present in the markup.
11. Works at 320px with no horizontal page scrollbar (tables scroll, pages do not), in light
    and dark, and under `prefers-reduced-motion: reduce`.
12. `python scripts/tokens.py contrast --tokens <file>` and
    `python scripts/audit_ui.py <file>` both exit 0.
