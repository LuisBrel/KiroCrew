---
name: analytics-readout
description: Read post-release results Luis exports and turn them into notes for the next slate. Use after a piece has been public long enough for data.
---

# Analytics readout

Data arrives as an export Luis provides (YouTube Studio analytics lag 48-72 hours). No
agent connects to YouTube.

## The file you read

Luis places a YouTube Studio CSV export in the configured video-pipeline checkout's
`workspace/analytics/exports/` and normalizes it from Pipeline Studio's Analytics view. Read
`workspace/analytics/normalized/<export>.json` with fs_read (for `Table data.csv` that is
`table-data.json`):

- `source`: the export file, its bytes and sha256. Name it in the readout.
- `rows`: one per video, with `content`, `title`, `published` and `metrics`. Each metric is
  `{raw, value}`: quote `raw` exactly; compute only from `value`, which is null when the cell
  was empty or not a number.
- `totals`: the export's Total row, or null.
- `missing_metrics`: readout metrics the export does not have. Each is NOT CHECKED; never
  estimate one.
- `unmapped_columns` and each row's `other`: columns the normalizer did not recognise, kept
  as exported.
- `basis`: per video over the export's date range.

## Readout

1. Identify the piece, the date range and the export file you read.
2. Retention: average view duration and the drop points, mapped to the edit's beats.
3. Click-through: impressions and CTR per title and thumbnail variant, and the test winner.
4. Traffic sources and audience notes only as the export shows them.
5. Three findings, each tied to a beat, a format choice or a package choice.
6. Notes for studio-showrunner: what to repeat, what to drop, one idea the data suggests.

## Rules

- Quote numbers exactly as exported, with their basis (per video, per day). Never estimate
  a missing metric; write NOT CHECKED.
- A small sample is said to be small.
