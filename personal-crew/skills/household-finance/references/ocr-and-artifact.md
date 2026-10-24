# Private OCR, intake and HTML artifact

## Local document extraction

`finance.py ocr --file … --confirm-sensitive` extracts one PDF or image on this
Mac. It uses native PDF text first and macOS Vision only where a page has no
usable text or is an image. It makes no model call and opens no network socket.

The command copies the source to `data/finance/sources/`, writes page text under
`data/finance/ocr/<sha>/pages/`, and writes `draft.json`. Directories are mode
0700 and files mode 0600. The receipt contains only the draft id/path/hash, page
and method counts, aggregate confidence, anomaly kinds and `ledger_changed`.
It never prints financial values, invoice text, account identifiers or the
source path.

Review the private draft locally. Then import it only with:

```bash
finance.py promote-draft DRAFT_ID --confirm-import
```

The flag is an execution latch. Review is still required.

## CSV and JSON intake

Use `preview-import --file bundle.json` or
`preview-csv --kind usage|bills|expenses --file input.csv`. Each validates the
whole import on a private preview and leaves the ledger unchanged. The receipt
contains counts, anomaly kinds and a preview id. The private preview holds the
normalised rows. Promote exactly that reviewed preview with
`promote-import PREVIEW_ID --confirm-promote`.

Structured inputs reject credential, IBAN, card-number, full-account and payment
secret keys. Raw documents may already contain those values, so `ocr` requires
explicit file-level confirmation and keeps its source private.

## Pepe Energy baseline

The managed Ego Lite pack is
`vendor-skills/ego-browser/references/sites/pepe-energy.md`. Capture selected
read-only API responses into a private file, then:

```bash
finance.py preview-pepe --file /private/api-baseline.json --with-ocr
finance.py promote-import PREVIEW_ID --confirm-promote
```

The adapter uses a field allowlist. It does not copy names, addresses, bank
details, payment URLs, full supply-point identifiers or login state into the
ledger. With `--with-ocr`, invoice periods are reconciled across the API and
local PDF drafts; matching bills are enriched rather than duplicated. Missing
months are omitted, never stored as zero.

## Stable HTML artifact

```bash
finance.py artifact
finance.py publish-artifact
```

`artifact` runs deterministic analysis, writes a versioned analysis and replaces
one private HTML file:

`data/finance/artifacts/dashboard/personal-finance-overview.html`

Its version history is in `state.json`. A rebuild with unchanged deterministic
content does not create a new version. `publish-artifact` updates the KiroCrew
HTML artifact with the stable slug `personal-finance-overview`; it never creates a
second slug and never changes sharing. It refuses before writing if that slug is
shared/published or is not an HTML artifact, and it requires the remote version to
advance on update and the full remote HTML to match the local private file. Both
commands return only the slug, version, hash/path, analysis id and readiness.

The HTML is owner-only, self-contained, mobile-first and has no external script or
resource. It shows source/freshness, bills and usage, tariff/power/meter facts,
payments/debt/budgets, anomalies, savings candidates, evidence gaps and the
READ ONLY / OWNER APPROVAL REQUIRED / BLOCKED queue. Keep long reasoning in that
artifact and report only the safe receipt in Conductor chat.
