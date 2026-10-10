# HTML Report Format

This format is optional (SKILL.md step 4). The architectural review is rendered as a single self-contained HTML file saved at a path the user names (OS temp directories are cleaned automatically).

**By default the file loads nothing from the network**: no `<script>` tags, no remote stylesheets or fonts, all styles in one inline `<style>` block, and every diagram drawn with the hand-built and inline-SVG patterns below. The default scaffold pins this with a Content-Security-Policy that blocks every remote load. Tailwind and Mermaid exist only as an [optional CDN variant](#optional-cdn-variant-consent-required): use it only when the user has explicitly agreed, in this conversation, that opening the file will fetch remote scripts. Without that consent, add no script tag of any kind.

## Scaffold (default, no network)

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta http-equiv="Content-Security-Policy"
          content="default-src 'none'; style-src 'unsafe-inline'; img-src data:" />
    <title>Architecture review for {{repo name}}</title>
    <style>
      body { margin: 0; background: #fafaf9; color: #0f172a; font-family: system-ui, sans-serif; }
      main { max-width: 64rem; margin: 0 auto; padding: 3rem 1.5rem; }
      article, .card { border: 1px solid #e2e8f0; border-radius: .5rem; background: #fff; padding: 1rem; margin-bottom: 2.5rem; }
      .files { font-family: ui-monospace, monospace; font-size: .875rem; }
      .label { font-size: .75rem; text-transform: uppercase; letter-spacing: .05em; }
      .badge { display: inline-block; border-radius: .25rem; padding: 0 .5rem; font-size: .75rem; }
      .strong { background: #d1fae5; } .explore { background: #fef3c7; } .speculative { background: #f1f5f9; }
      .adr { background: #fffbeb; border-left: 4px solid #f59e0b; padding: .5rem .75rem; }
      .before-after { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
      /* diagram layer: dashed seam lines, leakage edges, deep modules */
      .seam { stroke-dasharray: 4 4; }
      .leak { stroke: #dc2626; }
      .deep { background: linear-gradient(135deg, #0f172a, #1e293b); color: #fff; }
    </style>
  </head>
  <body>
    <main>
      <header>...</header>
      <section id="candidates">...</section>
      <section id="top-recommendation">...</section>
    </main>
  </body>
</html>
```

## Header

Repo name, date, and a compact legend: solid box = module, dashed line = seam, red arrow = leakage, thick dark box = deep module. No introduction paragraph. Straight into the candidates.

## Candidate card

The diagrams carry the weight. Prose is sparse, plain, and uses the glossary terms ([glossary.md](glossary.md)) without ceremony.

Each candidate is one `<article>`:

- **Title**: short, names the deepening (e.g. "Collapse the Order intake pipeline").
- **Badge row**: recommendation strength (`Strong` = emerald, `Worth exploring` = amber, `Speculative` = slate), plus a tag for the dependency category (`in-process`, `local-substitutable`, `ports & adapters`, `mock`).
- **Files**: monospaced list (`.files`).
- **Before / After diagram**: the centrepiece. Two columns, side by side (`.before-after`). See patterns below.
- **Problem**: one sentence. What hurts.
- **Solution**: one sentence. What changes.
- **Wins**: bullets, ≤6 words each. e.g. "Tests hit one interface", "Pricing logic stops leaking", "Delete 4 shallow wrappers".
- **ADR callout** (if applicable): one line in an amber-tinted box (`.adr`).

No paragraphs of explanation. If the diagram needs a paragraph to be understood, redraw the diagram.

## Diagram patterns

Pick the pattern that fits the candidate. Mix them. Don't make every diagram look the same. Variety is part of the point. Every pattern here is inline SVG or plain HTML, so it works in the default no-network file.

### Inline-SVG graph (the workhorse for dependencies / call flow)

Use it when the point is "X calls Y calls Z, and look at the mess." Modules are `<rect>` + `<text>`, edges are `<line>` or `<path>` with one arrow `<marker>`, leakage edges carry `class="leak"`, seams `class="seam"`. Lay the nodes out by hand on a simple grid; a few nodes per column reads better than an auto-layout.

```html
<div class="card">
  <svg viewBox="0 0 520 120" width="100%" role="img" aria-label="OrderHandler calls OrderValidator calls OrderRepo, which leaks into PricingClient">
    <defs>
      <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M0,0 L10,5 L0,10 z" fill="currentColor" />
      </marker>
    </defs>
    <g fill="none" stroke="#334155" stroke-width="1.5">
      <rect x="10" y="40" width="100" height="40" /><rect x="150" y="40" width="100" height="40" />
      <rect x="290" y="40" width="100" height="40" /><rect x="410" y="40" width="100" height="40" />
      <line x1="110" y1="60" x2="150" y2="60" marker-end="url(#arrow)" />
      <line x1="250" y1="60" x2="290" y2="60" marker-end="url(#arrow)" />
      <line class="leak seam" x1="390" y1="60" x2="410" y2="60" marker-end="url(#arrow)" />
    </g>
    <g font-size="10" text-anchor="middle" fill="#0f172a">
      <text x="60" y="64">OrderHandler</text><text x="200" y="64">OrderValidator</text>
      <text x="340" y="64">OrderRepo</text><text x="460" y="64">PricingClient</text>
    </g>
  </svg>
</div>
```

For "before: 6 round-trips; after: 1", draw a sequence as vertical lifelines (`<line>`) with horizontal message arrows.

### Hand-built boxes-and-arrows

Modules as `<div>`s with borders and labels. Arrows as inline SVG `<line>` or `<path>` elements positioned absolutely over a relative container. Reach for this when you want the "after" diagram to feel like one thick-bordered deep module with greyed-out internals.

### Cross-section (good for layered shallowness)

Stack horizontal bands (fixed height, thick left border) to show layers a call passes through. Before: 6 thin layers each doing nothing. After: 1 thick band labelled with the consolidated responsibility.

### Mass diagram (good for "interface as wide as implementation")

Two rectangles per module: one for interface surface area, one for implementation. Before: interface rectangle is nearly as tall as the implementation rectangle (shallow). After: interface rectangle is short, implementation rectangle is tall (deep).

### Call-graph collapse

Before: a tree of function calls rendered as nested boxes. After: the same tree collapsed into one box, with the now-internal calls shown faded inside it.

## Optional CDN variant (consent required)

Only when the user has explicitly agreed that opening the file will load remote scripts from public CDNs. Then, and only then:

- remove the Content-Security-Policy `<meta>` from the default scaffold and add these two scripts to `<head>`:

  ```html
  <script src="https://cdn.tailwindcss.com"></script>
  <script type="module">
    import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
    mermaid.initialize({ startOnLoad: true, theme: "neutral", securityLevel: "strict" });
  </script>
  ```

- state in the report header that the file loads Tailwind and Mermaid from public CDNs;
- Mermaid `flowchart`/`graph` and sequence diagrams may then replace hand-drawn SVG for graph-shaped diagrams, wrapped in a styled card and coloured with `classDef` (leakage edges red, the deep module dark):

  ```html
  <div class="card">
    <pre class="mermaid">
      flowchart LR
        A[OrderHandler] --> B[OrderValidator]
        B --> C[OrderRepo]
        C -.leak.-> D[PricingClient]
        classDef leak stroke:#dc2626,stroke-width:2px;
        class C,D leak
    </pre>
  </div>
  ```

Keep mixing in the hand-built patterns even here: don't lean on Mermaid for everything, it'll start to look generic.

## Style guidance

- Lean editorial, not corporate-dashboard. Generous whitespace. Serif optional for headings.
- Colour sparingly: one accent (emerald or indigo) plus red for leakage and amber for warnings.
- Keep diagrams ~320px tall so before/after sits comfortably side by side without scrolling.
- Use small uppercase tracked labels (`.label`) for module labels inside diagrams, so they read as schematic, not as UI.
- The default report contains no scripts at all. In the consented CDN variant the only scripts are the Tailwind CDN and the Mermaid ESM import. Either way: no app code, no interactivity beyond Mermaid's own rendering.

## Top recommendation section

One larger card. Candidate name, one sentence on why, anchor link to its card. That's it.

## Tone

Plain English, concise, but the architectural nouns and verbs come straight from [glossary.md](glossary.md). Concision is not an excuse to drift.

**Use exactly:** module, interface, implementation, depth, deep, shallow, seam, adapter, leverage, locality.

**Never substitute:** component, service, unit (for module) · API, signature (for interface) · boundary (for seam) · layer, wrapper (for module, when you mean module).

**Phrasings that fit the style:**

- "Order intake module is shallow: interface nearly matches the implementation."
- "Pricing leaks across the seam."
- "Deepen: one interface, one place to test."
- "Two adapters justify the seam: HTTP in prod, in-memory in tests."

**Wins bullets** name the gain in glossary terms: *"locality: bugs concentrate in one module"*, *"leverage: one interface, N call sites"*, *"interface shrinks; implementation absorbs the wrappers"*. Don't write *"easier to maintain"* or *"cleaner code"*, because those terms aren't in the glossary and don't earn their place.

No hedging, no throat-clearing, no "it's worth noting that…". If a sentence could be a bullet, make it a bullet. If a bullet could be cut, cut it. If a term isn't in [glossary.md](glossary.md), reach for one that is before inventing a new one.
