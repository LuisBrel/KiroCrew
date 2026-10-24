# Local analysis and evidence contract

## Deterministic first

`finance.py analyze` does the arithmetic. The local model receives the resulting
JSON and explains:

- what changed in the latest bill;
- which invoice lines or usage periods drive the difference;
- what is unusual relative to the recorded baseline;
- which spending, debt and recurring commitments need attention;
- what evidence is missing.

The model must not recalculate totals mentally, estimate a hidden charge, invent a
tariff or treat a missing field as zero.

## Local-only proof

The `finance-analyst` agent is pinned to:

`qwen::qwen3.8-27b-solstice-oq4e`

This is the advertised local oMLX Qwen model. Requested and configured are not
runtime proof. Before sensitive interpretation, record:

- exact model ID from the live model list;
- effective backend/provider;
- one bounded canary completion with non-sensitive text;
- the model actually selected by the session.

If any value differs or the backend is not local, stop. Do not offer a cloud
fallback.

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
