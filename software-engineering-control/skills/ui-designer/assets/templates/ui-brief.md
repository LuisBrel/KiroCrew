# UI brief — Gate 1

Fill every slot before any design or code. Six empty slots means six invented
assumptions, and every one of them shows up later as a rewrite.

Full guidance in `references/purpose.md`.

---

## 1. Purpose

**What is this for, in one sentence?**
> <not "a dashboard" — what decision or action does it enable?>

**The single primary action.** If the user does one thing here, it is:
> <one action. If you cannot name one, the scope is not settled.>

**Done means:**
> <the observable condition. "A user can approve a request in under 15 seconds
> without leaving the screen.">

---

## 2. Users and context

| Question | Answer | Why it matters |
|---|---|---|
| Who uses it? | <role, expertise> | sets density and how much to explain |
| How often? | <daily for 8h / weekly / once> | daily use wants density and shortcuts |
| On what device? | <desktop 1440 / phone / both / kiosk> | decides the layout skeleton |
| In what environment? | <office / warehouse with gloves / sunlight / shared screen> | overrides everything else |
| Expertise? | <first-time / trained / expert> | decides labels vs icons |
| Assistive tech? | <none known / screen reader primary / keyboard only> | decides what must be verified |

**Archetype** (pick one, from `references/purpose.md` §3):
> dashboard · data-tool · marketing · docs · editor · mobile-consumer ·
> internal-admin · kiosk

**Density** (follows from the archetype):
> compact (row 32px, font 13px) · default (row 40px, font 14px) ·
> comfortable (row 48px, font 16px)

---

## 3. Data reality

Design for all four. The third and fourth are where generated UI breaks.

| Volume | What the screen shows |
|---|---|
| 0 rows | <first-run empty state — teach + one action> |
| 1 row | <does the layout still make sense?> |
| 10 rows | <the normal case> |
| 10 000 rows | <pagination? virtualization? server-side sort?> |

**Longest realistic string:**
> <the 60-character customer name, the German label, the 40-char status>

**Fields shown, with format and units:**
> <field: type, format, unit, what "empty" looks like>

---

## 4. Scope

**In:** <the v1 list>
**Out:** <explicitly not building>
**Later:** <deferred, so it is not silently dropped>

A feature with no state matrix is not in scope yet.

---

## 5. Style

**System** (one of the nine, never blended — `references/style-systems.md`):
> swiss-utility · warm-editorial · technical-dense · soft-product ·
> brutalist-clarity · native-platform · dark-console · high-contrast-a11y ·
> playful-consumer

**Token file:**
```bash
python scripts/tokens.py new --style <system> --accent "<#hex>" \
    --out assets/tokens/app.json
python scripts/tokens.py contrast --tokens assets/tokens/app.json
```

**Deliberate deviations from the system, with justification:**
> <or "none">

---

## 6. Constraints

- **Stack:** <React+Tailwind / plain HTML+CSS / other>
- **Existing components to reuse:** <or "none">
- **Accessibility target:** <WCAG 2.2 AA is the floor; AAA if high-contrast-a11y>
- **Browser and device floor:** <320px minimum, 200% zoom, which browsers>
- **Performance budget:** <first paint, interaction latency, payload>
- **i18n:** <single locale / translated — allow +35% text expansion / RTL>

---

## 7. Assumptions I am making

List them numbered so the user can correct one cheaply. This section is not
optional — an unstated assumption is a decision made on the user's behalf.

1. <assumption>
2. <assumption>

---

## Completeness check

Before showing this for approval:

- [ ] The primary action is one action
- [ ] The archetype and density are named
- [ ] All four data volumes are answered
- [ ] The longest realistic string is written down
- [ ] Out-of-scope is explicit
- [ ] One style system, not two
- [ ] The token file exists and passes contrast
- [ ] Assumptions are listed and numbered
