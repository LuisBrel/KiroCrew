# Local analysis and evidence contract

## Deterministic first

`finance.py review-local` runs the same deterministic analysis as `analyze`. The
local model receives the resulting JSON and explains:

- what changed in the latest bill;
- which invoice lines or usage periods drive the difference;
- what is unusual relative to the recorded baseline;
- which spending, debt and recurring commitments need attention;
- what evidence is missing.

The model must not recalculate totals mentally, estimate a hidden charge, invent a
tariff or treat a missing field as zero.

## Local-only proof

The loopback review command pins:

alias `qwen3.8-27b-solstice-oq4e`

This resolves through the fixed supervisor at `127.0.0.1:8199` to the advertised
oMLX model served at `127.0.0.1:8095`. Requested and configured are not runtime
proof. Before sensitive interpretation, the command records:

- exact model ID from the live model list;
- effective backend/provider;
- the served owner model from the live local catalog;
- the request's returned model metadata.

If any value differs or the backend is not local, stop. Do not offer a cloud
fallback.

The command's stdout is value-free: it contains the requested and served model,
analysis id, artifact hash/path and response length. The detailed explanation is
written mode 0600 under `data/finance/artifacts/` and must not be pasted into a
cloud Conductor chat.

## Evidence quality

- A provider invoice is stronger than a reconstructed price.
- A downloaded consumption interval is stronger than a screenshot.
- A screenshot can establish what the owner saw, but not every hidden fee.
- An absence from the property is owner-reported until supported by travel or
  other evidence.
- A legal threshold or charge rule needs an official source and the contract.

## User-facing output

Default to:

1. one-line conclusion;
2. latest-bill drivers;
3. consumption windows and anomalies;
4. debt/instalment exposure;
5. best next evidence or decision;
6. versioned artifact path.

Keep long tables out of chat. State confidence and missing evidence explicitly.

## Missing data

A missing bill, usage interval, meter reading, payment record, tariff field or
debt schedule is `unavailable`, `null` or omitted. It is never zero. Partial
coverage stays labelled `partial` with its observed percentage.

## HTML artifact

`finance.py artifact` writes the deterministic, owner-only
`personal-finance-overview` HTML and a private version state. It contains all
detail, source/freshness labels, evidence gaps and the action queue. Rebuilding
unchanged content keeps the same version; changed deterministic content creates
one new version of the same artifact.

`finance.py publish-artifact` updates that stable KiroCrew HTML artifact through
the localhost artifact CLI and reads it back. The receipt contains only slug,
versions, analysis id, path/hash and readiness. Never share or make the artifact
public.

## Document extraction

The OCR path is local and deterministic. Native PDF text is preferred; macOS
Vision is used only for pages that need visual recognition. Page method,
confidence, read time and source SHA are stored privately. The structured draft
must be reviewed before promotion. Error output and routine logs never contain
document text, financial values, names, addresses or identifiers.

The local model, when used, receives the deterministic analysis only after all
of these facts are fixed. It cannot replace OCR, parse missing lines, recalculate
totals or decide a high-risk action.
