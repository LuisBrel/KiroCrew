# Spec protocol — Mode C, the artifact Gate 5 approves

This file owns the *procedure* for producing the UI spec: why it comes before code, what makes
each of the 14 sections complete, how to write one from a one-sentence request, a worked spec to
imitate, and the transcription order from spec to code. It loads in Mode C.

The 14 headings and the 12-item completeness gate live in `assets/templates/ui-spec.md` — that
file is the format of record. Fill it; do not restate a different set of sections here or in your
output. When this file and the template disagree about *what the sections are*, the template wins.

---

## 1. Why a spec first

**The cost comparison.** Changing "the reviewer needs the requester's manager, not just their
username" costs one line in §9 and one string in §11 — 30 seconds. The same change after
implementation touches the row type, the column set and widths, the drawer layout, the fixtures,
the empty state, the two tests asserting column count, and the grid template. That is an
afternoon — and it is the afternoon where you quietly drop the requirement because the diff got
big.

**The five decisions code guesses silently.** Each gets made whether or not you write it down.
Written down, the user vetoes it for free; guessed, it surfaces in review.

| # | Decision | What code silently guesses | Where the spec forces it |
|---|---|---|---|
| 1 | **What the one primary action is** | that everything on screen is equally important, so nothing is emphasised | §1 |
| 2 | **Data volume** | ~5 rows, the length of the fixture array | §9 (0 · 1 · 10 · 10 000) |
| 3 | **Every non-happy state** | that the array is non-empty, the fetch succeeded, and strings are short | §8 |
| 4 | **The exact words** | "Something went wrong", "Submit", "No data" | §11 |
| 5 | **Who is reading it, on what** | a 1440px Chrome window with a mouse | §2 |

**The named failure you are about to commit.** You are about to read the request, feel you
already understand it, and open a `.tsx` file. That produces a spec written *after* the code, as
documentation of what you happened to build — and it cannot be vetoed, because vetoing it means
throwing code away. Write §1, §9 and §11 before any component exists, or the spec is theatre.

---

## 2. What makes each of the 14 sections complete

One row per section of `assets/templates/ui-spec.md`. The third column is the version that looks
filled in and fails the gate — the version you write if you hurry.

| § | Complete when | Fails as |
|---|---|---|
| 1 Purpose | One sentence, one verb, one actor; plus a "done" test an outsider could run | "Improve the access request experience" — no verb, no test |
| 2 Users | Named role, device, environment, session frequency, AT in use, expertise level | "Internal users on desktop" — no environment, no frequency |
| 3 Scope | **Out** and **Later** are non-empty. If nothing is out of scope, scope was not set | Only an **In** list, so every later request is in scope by default |
| 4 IA | Every screen and overlay named, with the transition that reaches it and the one that leaves | A box diagram with no edge labels — the transitions are the behaviour |
| 5 Layout | One named skeleton from `references/layout.md` §3, container widths in px, what scrolls vs is fixed, and the behaviour at all six of 320/640/768/1024/1280/1536 | "Responsive, stacks on mobile" — no width, no named breakpoint |
| 6 Style | One of the nine systems, spelled exactly; the token file path; density named; each deviation with its reason | Two systems ("swiss but friendly"), or a style with no token path |
| 7 Inventory | Every component, marked existing/new, with variants and the state most likely to be wrong | A list of nouns with no variants — variants are where the work hides |
| 8 Matrices | Every §7 component has all ten element states; every §4 view has all eleven view states | Three states listed, "etc." for the rest. "etc." is an empty slot |
| 9 Data | Every field with type, unit/format, empty rendering, overflow rendering; all four volumes answered; longest realistic string stated in characters | Field names and TS types only — no empty, no overflow, no volumes |
| 10 Interaction | Tab order as a numbered sequence, every shortcut, and where focus goes on open/close/delete/route change | "Keyboard accessible" — that is the goal, not the model |
| 11 Content | Every visible string, quoted, including both empty states, every error, and every toast | Headings written, error copy deferred to implementation |
| 12 A11y | Numbered WCAG criteria *this screen can plausibly fail*, each with its mitigation | "WCAG 2.2 AA" — names no criterion, so nothing is checkable |
| 13 Performance | First paint budget, interaction latency budget, payload budget, and the row count at which the list strategy changes | "Should be fast" |
| 14 Assumptions | Numbered, each with an owner and a default already applied | Buried at the bottom in prose, so no one corrects one |

**§8 and §11 carry the most weight and are the two you will most want to compress.** A thin §8
produces a demo; a thin §11 produces "Something went wrong."

---

## 3. Writing the spec from one sentence — the assumption ladder

The user says: *"an internal admin screen to review and approve pending access requests."* That
is the whole brief. You now have three kinds of unknown, each with its own treatment. Do not
turn them all into questions — a nine-question interrogation before any work is its own failure
mode; the user answers three and disengages.

**Rung 1 — Assume, with a stated default.** Anything where a wrong guess costs a paragraph.

| Unknown | Default you may apply |
|---|---|
| Archetype | from the eight; here `internal-admin` |
| Style system | the archetype's default from `references/purpose.md` §5 |
| Density | `compact` (row 32 / font 13) for admin and data tools, `default` (40/14) otherwise |
| Breakpoint set | 640 / 768 / 1024 / 1280 / 1536 |
| Motion | `fast120` hover, `base180` overlays, `slow240` drawers and modals |
| Empty/error/loading copy | write it; you can be corrected on a sentence |
| Locale, number and date format | en-US, ISO-8601 dates in data, relative in UI |
| Pagination | server-side, 50 per page |

**Rung 2 — Ask, because a wrong guess costs a rewrite.** Cap at **three** questions, asked
once, alongside the spec rather than before it.

| Must ask | Why a default is not safe |
|---|---|
| Is the decision reversible after submit? | Undo vs confirm changes the action model, the toast, and the audit trail |
| Is there an approval hierarchy or SLA clock? | A due-date column changes the table, the sort default, and the row emphasis |
| Real volume and the largest realistic tenant | 40 rows and 40 000 rows are two different products (§13) |

**Rung 3 — Refuse to invent.** Permissions semantics, retention, legal wording, anything
naming a real internal system, any threshold with a business meaning. These go in §14 owned by
the user, with `‹TBD›` as the §11 string — never a plausible-sounding invention, which the next
reader cannot distinguish from a real requirement.

**How to present assumptions.** Numbered, at the **top** of the spec, above §1, each with the
default already applied so the spec is readable end to end. Correcting one is then "change 4".

```markdown
<!-- WRONG: buried, unnumbered, un-actioned -->
## 14. Assumptions and open questions
We made some assumptions about the data model and the approval flow. Let us know if
anything looks off and we can adjust the design accordingly.
```

*Diagnosis: nothing is numbered, so there is no cheap way to reject exactly one; "let us know"
puts the work of finding the disputable claim on the reader; no default is stated, so the spec
below is unreadable without asking.*

```markdown
<!-- RIGHT -->
## Assumptions applied (correct any by number; the spec below assumes these)
1. Decisions are **reversible for 30s via undo**, not confirmed with a dialog. — *me*
2. No approval hierarchy; any admin may decide any request. — *you, blocking §4*
3. Peak 2 000 pending, largest tenant 10 000. Virtualize above 200. — *you, blocking §13*
4. Deny **requires** a reason (min 10 chars); approve does not. — *me*
5. Style `swiss-utility`, density `compact`, accent `#1f6feb`. — *me*
6. `‹TBD›` retention period for decided requests. — *you, blocks the archive tab only*
```

*Why this works: six lines, each independently rejectable, each with an owner, and two marked
as blocking a specific section so the user knows which answers unblock work.*

---

## 4. A fully worked spec

Read this as the shape of your output. It is complete: every string, three full state matrices,
all four volumes, no placeholders. Imitate its density.

### Assumptions applied (correct any by number)

1. Decisions are reversible for 30s via undo, not confirmed with a dialog. — *me*
2. No approval hierarchy; any admin may decide any request. — *you, blocking §4*
3. Peak 2 000 pending; largest tenant 10 000. — *you, blocking §13*
4. Deny requires a reason (≥ 10 chars); approve's reason is optional. — *me*
5. `swiss-utility`, `compact`, accent `#1f6feb`. — *me*
6. Bulk actions cap at 100 selected rows per submit. — *me*

### 1. Purpose and success

A platform admin clears the pending access-request queue, deciding each request with enough
context to be accountable for it. Primary action: **decide one request** (approve or deny).
Done when: a reviewer can take a 40-request queue to zero without leaving the screen, and any
decision from the last 30 seconds can be undone.

### 2. Users and context

Platform admins (4–9 people), 2–6 sessions/day, 5–20 minutes each, on a corporate laptop at
1440×900 or docked at 2560×1440, keyboard-heavy, indoors. Two use a screen reader occasionally
for verification; one uses 150% OS text scaling full-time. Experts: they know the resource
names and do not need explanatory copy. No mobile use, but the layout must survive 320px
because the page is linked from Slack and gets opened on a phone.

### 3. Scope

**In:** pending-request table, filters (status, resource, requester, age), detail drawer,
approve/deny with reason, bulk approve/deny, undo.
**Out:** creating requests, editing a resource's permission model, user management, email
notification config, an audit-log viewer.
**Later:** saved filter views, CSV export, delegated approval, an SLA breach report.

### 4. Information architecture

One screen, one overlay, one transient region.

```text
Requests table ──row click / Enter──> Detail drawer ──Approve/Deny──> table + undo toast
      │                                     │
      │                                     └──Esc / ✕ / backdrop──> table (focus returns to row)
      ├──filter──> filtered table ──0 matches──> filtered-empty state ──Clear all──> table
      └──select rows──> bulk bar ──Approve N / Deny N──> table + undo toast
```

### 5. Layout

Skeleton: **sidebar + content** (`references/layout.md` §3). Content max-width `none` — the
table earns every pixel. Page gutter follows `references/tokens.md` §7.

| Width | Behaviour |
|---|---|
| 320–639 | Sidebar collapses to a top bar. Table becomes a stacked card list, one request per card, 4 fields shown. Drawer becomes a full-screen sheet. Bulk selection hidden. |
| 640–767 | Same as 320 with 2-up filter chips. |
| 768–1023 | Table returns, 5 columns (Requester, Resource, Role, Age, Status). Drawer is a full-height sheet at 100% width. |
| 1024–1279 | 8 columns. Drawer overlays at 480px with a backdrop. Sidebar 200px. |
| 1280–1535 | 8 columns, drawer 520px, no backdrop — table stays interactive beside it. |
| ≥ 1536 | Same as 1280. Table grows; no max-width. Sidebar 240px. |

Fixed: sidebar, page header, table header row (`z.sticky` = 100), bulk action bar (bottom,
appears only with a selection). Scrolls: the table body only.

### 6. Style

`swiss-utility`, density `compact` (row 32px, font 13px = `body-sm`), tokens at
`assets/tokens/swiss-utility-light.json`, accent `#1f6feb`. Dark mode from the same accent
(`new --mode dark`), switched by `data-theme`. Radii `sm` (4px). Shadow family `minimal`; the
only visible shadows are `md` under the sticky header once scrolled and `lg` on the drawer
below 1280 where it overlays.

Deviations: **one.** The status column uses a colored dot plus the word (`ok`/`warn`/`danger`/
`text-muted`) — four hues on one screen. Justified because status is the most-scanned field and
1.4.1 forbids color alone: the word carries the meaning, the dot only speeds the scan.

### 7. Component inventory

| Component | Source | Variants | Riskiest state |
|---|---|---|---|
| Data table | new | selectable, sortable, sticky header | 10 000 rows + all-selected |
| Row checkbox | new | unchecked, checked, **indeterminate** (header only) | indeterminate after a filter change |
| Filter bar | new | 4 filters + chips + Clear all | filtered-to-zero |
| Select menu (Resource) | existing | searchable (> 10 options) | 400 options, no matches |
| Detail drawer | new | overlay (< 1280) / inline (≥ 1280) | open while its row is filtered out |
| Approve button | new | primary, in-drawer and in-bulk-bar | loading, then failed |
| Deny button + reason | new | secondary + required textarea | submit with 9 characters typed |
| Bulk action bar | new | 1 selected / N selected / > 100 selected | 100-row cap reached |
| Undo toast | existing | single / bulk | second decision within the 30s window |

### 8. State matrices

**8.1 Approve button** (primary; drawer footer and bulk bar). Tokens per
`references/tokens.md`; transitions `fast120` `--ease-enter` on `background-color` only.

| State | Visual | Behaviour | a11y |
|---|---|---|---|
| default | `bg-accent`, `text-accent-text`, radius `sm`, h 32px, hit area 44px | click / Enter / Space submits | `<button type="button">` |
| hover | `bg-accent-hover` | cursor pointer | — |
| active | `bg-accent-hover`, `transform: translateY(1px)` | fires on release | — |
| focus-visible | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` | — | ring never removed |
| disabled | `bg-surface-sunken`, `text-text-subtle`, `cursor: not-allowed` | no submit | `disabled` + `title` naming the reason |
| loading | label → "Approving…", spinner left, width **frozen** at pre-click px | pointer-events off, Escape does not cancel | `aria-busy="true"`; polite live region announces "Approving" |
| error | button returns to default; error renders **above** the footer, not in the button | input preserved, focus moves to the error text | `role="alert"` |
| selected/checked | n/a | — | — |
| indeterminate | n/a | — | — |
| read-only | rendered as text "Approved 2026-07-24 by dana" | not focusable | — |

Wrong version, for contrast:

```tsx
// WRONG
<button disabled={busy} className="bg-blue-600 hover:bg-blue-700 transition-all
  duration-300 focus:outline-none rounded px-3 py-1">
  {busy ? <Spinner/> : 'Approve'}
</button>
```

*Diagnosis: five defects. Hard-coded palette (`bg-blue-600`) that neither theme nor dark mode
can reach; `transition-all` animates layout; `300ms` is at the ceiling; `focus:outline-none`
deletes the focus ring with no replacement — the most common a11y failure there is; and
swapping the label for a bare spinner changes the button's width (layout shift) and removes its
accessible name mid-action.*

```tsx
// RIGHT
<button type="button" disabled={busy} aria-busy={busy}
  className="min-w-[7rem] h-8 px-3 rounded-sm bg-accent text-accent-text
             hover:bg-accent-hover disabled:bg-surface-sunken disabled:text-text-subtle
             transition-colors duration-fast focus-visible:outline focus-visible:outline-2
             focus-visible:outline-focus-ring focus-visible:outline-offset-2">
  {busy ? 'Approving…' : 'Approve'}
</button>
```

**8.2 Header select-all checkbox** — the control whose indeterminate state is always missed.

| State | Visual | Meaning | a11y |
|---|---|---|---|
| unchecked | empty box, `border` | no rows selected | native `<input type="checkbox">` |
| checked | `bg-accent` + white tick | **all rows on this page** selected | `aria-label="Select all 50 requests on this page"` |
| indeterminate | `bg-accent` + white dash | some but not all selected | `indeterminate` DOM property set; reported as "mixed" |
| hover | `border-strong` | — | — |
| focus-visible | 2px `focus-ring`, offset 2px | — | — |
| disabled | `border` at 40% on `surface-sunken` | zero rows, or every row already decided | `disabled` |
| loading | unchanged, non-interactive | page fetch in flight | table has `aria-busy="true"` |
| error | unchanged | selection is client-side; cannot fail | — |
| read-only | not rendered | archive view | — |
| after filter change | **resets to unchecked**, selection cleared | never carry a selection across a filter change — the user cannot see what they hold | live region: "Selection cleared" |

**8.3 Requests table view** — all eleven view states.

| State | Trigger | What renders |
|---|---|---|
| empty (first-run) | tenant has never had a request | Illustration-free panel, `h4` "No access requests yet", `body-sm` muted line, link "How requests are created" |
| empty (filtered) | filters match 0 of N | "No requests match these filters." + chip list + **Clear all** button, focus moved to it |
| loading (first paint) | initial fetch | Skeleton: 10 rows at exactly 32px, 8 shimmer-free `surface-sunken` bars at the real column widths. No spinner, no layout shift |
| loading (refresh) | filter change, poll, post-decision refetch | Existing rows stay, `opacity: 0.6`, header shows a 2px indeterminate progress bar. Rows stay readable and selectable-free |
| partial | 8 of 8 columns render, `requester.manager` missing from API | Cell shows `—` (em dash) with `title="Not available"`. Row is still decidable |
| error (retryable) | 5xx, timeout | Table replaced by panel: "Couldn't load requests." + `body-sm` "The request service didn't respond." + **Try again** + copyable `Trace 8f2c-…` |
| error (permanent) | 403 | "You don't have permission to review requests." + "Ask an owner in #access-admins to grant the Reviewer role." No retry button |
| offline | `navigator.onLine` false / fetch network error | Sticky `warn` bar: "You're offline. Showing requests as of 14:32. Decisions are disabled until you reconnect." All decide buttons disabled with that as their `title` |
| success | a decision lands | Row animates out over `base180`; count decrements; undo toast for 30s |
| too much data | > 200 rows in the response | Virtualized body, 50/page server-side, header reads "Showing 1–50 of 2,043". At > 10 000 the count reads "10,000+" and sort is server-side only |
| content overflow | 180-char justification, 64-char resource name, RTL requester name | Single-line truncate with visible ellipsis, full value in `title` and in the drawer, text stays selectable. Row height never grows. `dir="auto"` on user-supplied strings |

### 9. Data contract

| Field | Type | Format / unit | Empty | Overflow |
|---|---|---|---|---|
| `id` | string | `req_` + 12 chars | never empty | monospace, truncate mid, copy button, selectable |
| `requester` | string | `display (username)` | never empty | truncate at column width, `title` full, `dir="auto"` |
| `resource` | string | free text from the resource registry | never empty | truncate; full value in drawer |
| `role` | enum | one of 6 | never empty | fixed-width chip, no truncation possible |
| `justification` | string | free text, ≤ 2 000 chars | `—`, muted | 1 line in table, full text in drawer, wraps, selectable |
| `requested_at` | ISO-8601 | relative in UI ("3d ago"), absolute in `title` | never empty | n/a |
| `age_days` | int | derived; right-aligned, tabular figures | n/a | `warn` at ≥ 7, `danger` at ≥ 14 |
| `status` | enum | pending / approved / denied / expired | never empty | dot + word |
| `decided_by` | string \| null | username | `—` | truncate |
| `decision_reason` | string \| null | ≤ 500 chars | `—` | 2-line clamp in drawer, expandable |

Volumes: **0** → first-run empty state. **1** → same layout, no pagination control, header
"Showing 1 of 1". **10** → default rendering, no virtualization. **10 000** → server-side
pagination at 50/page, virtualized body, server-side sort, count capped at "10,000+", bulk
select applies to the current page only and says so. Longest realistic string: a 64-character
resource name and a 2 000-character justification.

### 10. Interaction and keyboard model

Tab order: 1 skip-link → 2 sidebar → 3 search input → 4 each filter → 5 Clear all →
6 select-all checkbox → 7 each sortable column header → 8 table body (**one** tab stop; arrow
keys move rows) → 9 pagination → 10 bulk bar when present.

| Key | Action |
|---|---|
| `↑` / `↓` | move row focus (roving `tabindex`, only the focused row is `tabindex="0"`) |
| `Home` / `End` | first / last row on the page |
| `Enter` | open the drawer for the focused row |
| `Space` | toggle that row's selection |
| `Esc` | close drawer (restoring focus to its row); with no drawer, clear the selection |
| `A` / `D` | approve / deny the focused row or the open drawer (not while a text field has focus) |
| `Ctrl/⌘ + Z` | undo, while the 30s window is open |
| `/` | focus the search input |

Focus rules: drawer open → focus the drawer's `h4`, trap inside, `aria-modal="true"` when it
overlays (< 1280) and **not** when it is inline (≥ 1280, where the table stays usable). Drawer
close → back to the originating row; if that row left the list, to the row now in its index,
else to the table header. After a decision → back to the table, focused row = next pending
row. Route change → focus the new `h1`. Filters live in URL query params so the view is
shareable and survives reload.

### 11. Content — every visible string

Page: `h1` "Access requests" · subtitle "Review and decide pending requests." · tab labels
"Pending 42" / "Decided" · search placeholder "Search requester or resource".
Filters: "Status" · "Resource" · "Requester" · "Age" · "Clear all" · chip pattern
"Status: Pending ✕" · menu search placeholder "Filter resources" · menu no-match "No resources
match 'xyz'".
Columns: "" (checkbox) · "Requester" · "Resource" · "Role" · "Justification" · "Requested" ·
"Age" · "Status" · "" (actions). Count: "Showing 1–50 of 2,043".
Status words: "Pending" · "Approved" · "Denied" · "Expired".
Drawer: title "Request from {requester}" · sections "Request" / "Requester" / "History" ·
labels "Resource" "Role" "Requested" "Justification" "Manager" "Previous requests" · close
button `aria-label="Close request details"`.
Actions: "Approve" / "Approving…" · "Deny" / "Denying…" · "Undo".
Deny form: label "Reason for denial" · required marker "(required)" · helper "The requester
sees this. Say what would make the request approvable." · placeholder none · counter "0 / 500".
Errors: reason too short → "Add at least 10 characters so the requester knows what to
change." · reason too long → "Trim to 500 characters. Currently 512." · submit failed,
retryable → "Couldn't record that decision. Nothing was changed — try again." · submit failed,
conflict → "Already decided by {name} at {time}. Reloading this request." · load failed →
"Couldn't load requests." + "The request service didn't respond." + "Try again" · no
permission → "You don't have permission to review requests." + "Ask an owner in
#access-admins to grant the Reviewer role."
Empty (first-run): "No access requests yet" + "Requests appear here when someone asks for
access to a resource you administer." + link "How requests are created".
Empty (filtered): "No requests match these filters." + "Clear all".
Offline: "You're offline. Showing requests as of {time}. Decisions are disabled until you
reconnect."
Toasts: "Approved {requester} → {resource}" + "Undo" · "Denied {requester} → {resource}" +
"Undo" · "Approved 12 requests" + "Undo" · "Undone." · "Couldn't undo — the decision was
already applied."
Bulk bar: "12 selected" · "Approve 12" · "Deny 12" · "Clear selection" · cap warning "Select
up to 100 requests at a time. 100 of 137 selected."
Confirm (bulk deny only): title "Deny 12 requests?" · body "All 12 requesters get the same
reason. This can be undone for 30 seconds." · buttons "Deny 12" / "Cancel".

### 12. Accessibility contract

| Criterion | Risk on this screen | Mitigation |
|---|---|---|
| 1.3.1 Info and Relationships | table built from divs | real `<table>`/`<th scope="col">`; `aria-sort` on the sorted header |
| 1.4.3 Contrast | `text-subtle` on `surface-sunken` in the table header strip | `tokens.py contrast --tokens <file>` exits 0 for all 20 pairs, both modes |
| 1.4.11 Non-text Contrast | checkbox border, status dots, focus ring | all ≥ 3:1; verified in the token file |
| 1.4.13 Content on Hover/Focus | truncation tooltips | `title` (native, dismissible, hoverable) — no custom hover card that vanishes |
| 2.1.1 Keyboard | row actions reachable only by hover | every action has a key: `Enter`, `A`, `D`; actions column is focusable |
| 2.1.2 No Keyboard Trap | drawer trap | trap is escapable by `Esc` and by the close button |
| 2.4.3 Focus Order | focus lost when the decided row unmounts | focus moves to the next pending row, defined in §10 |
| 2.4.7 Focus Visible | — | `outline: 2px solid var(--color-focus-ring); outline-offset: 2px` on `:focus-visible`, everywhere |
| 2.4.11 Focus Not Obscured | sticky header hides the focused row on `↑` | `scroll-margin-top` equal to the header height on every row |
| 2.5.8 Target Size | 32px compact rows | 44×44 hit area via padding on the row action and the checkbox |
| 3.3.1 Error Identification | error only as a red border | text error next to the field, `aria-describedby`, `aria-invalid="true"` |
| 3.3.2 Labels or Instructions | placeholder used as the reason label | real `<label for>`; the helper line is separate |
| 4.1.2 Name, Role, Value | icon-only close and sort buttons | `aria-label` on each; `aria-expanded` on the filter menus |
| 4.1.3 Status Messages | row count and decisions change silently | one `aria-live="polite"` region announces result counts, decisions, and "Selection cleared" |

Also: `prefers-reduced-motion` collapses `--duration-*` to 0ms (row exit becomes instant, not
absent); 200% OS text scaling keeps 5 columns by dropping Justification and Manager first;
`prefers-color-scheme` honored unless `data-theme` is set.

### 13. Performance budget

First contentful paint ≤ 1.2s, table interactive ≤ 1.8s on a corporate laptop over VPN. Key
response ≤ 100ms for `↑`/`↓`/`Space` (client-side only). Decision submit shows the loading
state within 100ms and resolves ≤ 800ms p95. JS ≤ 220KB gzipped; no icon font; no chart
library on this screen. Strategy changes: ≤ 200 rows plain DOM, > 200 virtualized body,
> 500 server-side sort and filter, > 10 000 count displayed as "10,000+" and the select-all
checkbox scopes to the current page only.

### 14. Assumptions and open questions

1–6 as listed at the top. Open, blocking nothing yet: (7) retention for decided requests
`‹TBD›` — *you*; (8) does denying notify the requester by email, and with what subject line
— *you*; (9) whether `expired` requests are re-openable — *you*.

---

## 5. From spec to code

Transcribe in this order. Each step is verifiable before the next begins; skipping ahead is how
values get hard-coded and states get dropped.

| # | Step | Done when |
|---|---|---|
| 1 | **Tokens** — generate, contrast-check, emit | `tokens.py validate` and `contrast` both exit 0; the CSS/Tailwind file exists |
| 2 | **Layout shell** — skeleton, regions, sticky/scroll, all six breakpoints | 320px and 2560px have no horizontal scrollbar; regions are empty boxes |
| 3 | **Static states** — every §8 row rendered from a fixture, no handlers | you can screenshot all eleven view states without clicking |
| 4 | **Interaction** — §10's tab order, keys, focus rules | the whole screen is drivable with the keyboard unplugged from the mouse |
| 5 | **Async** — loading, refresh, error, offline, optimistic + undo | every fetch path has a state from §8, including the 30s undo window |
| 6 | **Edge cases** — longest string, 0/1/10/10 000 rows, RTL, 200% text | the fixtures from §9 all render without layout change |
| 7 | **Audit** — `python scripts/audit_ui.py <dir>` and `tokens.py contrast --tokens <file>` | both exit 0. Findings are blocking |

**The deviation rule.** When implementation shows the spec is wrong — the drawer needs 560px,
the reason minimum should be 20 characters, `Space` fights page scroll — **edit the spec, then
the code.** Never a `// TODO: spec says 480 but we use 560`. Two reasons: the next reader reads
the spec and re-introduces the conflict, and comments that contradict the spec make the spec
untrusted, which returns you to guessing all five decisions in §1. If the deviation touches §1,
§3 or §12, it goes back through Gate 5 before you continue.
