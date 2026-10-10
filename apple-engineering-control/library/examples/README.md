# Synthetic examples
`synthetic_job.json` contains invented demonstration records, no real client data. `SAMPLE_JOB_REPORT.pdf` is a **ReportLab-generated illustrative target**, not an export from a working iOS app. Gray image areas are explicitly labeled placeholders; they are not generated evidence photos. The report demonstrates hierarchy, before/after grouping, follow-up status and clear limitations.

Recreate with `python3 scripts/make_example_report.py`. This script is an example for English mock data, not the production native renderer or a complete Unicode/font fallback implementation. Native implementation must satisfy the golden-fixture requirements in `docs/engineering/03_MEDIA_AND_PDF.md`.

Use synthetic or consented/redacted assets for tests and App Review. Do not put real customer faces, addresses, invoices, secrets or signing credentials into fixtures.
