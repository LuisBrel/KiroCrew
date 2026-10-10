# Post-restructure re-validation — 2026-08-24

Re-ran the kit's own QA gates after the `apple-protocol-dormant` restructure
(`apple-ecosystem/Apple/Apple-Agent-System/` → `apple-protocol-dormant/kit/`).
Environment: macOS 26.5.1, arm64, Xcode 26.6 / Swift 6.3.3.

| Gate | Result |
|---|---|
| `scripts/doctor.py` | PASS (xcodegen unavailable — optional, not a failure) |
| `scripts/validate_repository.py` | **10/10 checks PASS** |
| `scripts/check_links.py` | PASS |
| `scripts/check_placeholders.py` | PASS |
| `scripts/scan_secrets.py` | PASS, 0 findings |
| `integration/generate_agent_defs.py` round-trip | 32 R4 YAMLs regenerated **byte-identical** |

## Manifest integrity (`dist-manifest/REPOSITORY_MANIFEST.json`, 968 entries)

- **964** files byte-identical to their v1.0.0 sha256
- **2** intentionally refreshed: `docs/reports/DOCTOR_REPORT.json`,
  `docs/reports/SECURITY_VALIDATION_REPORT.json` — these self-regenerate per
  machine/run; they now record this host (was the original Linux build host),
  status still PASS
- **2** absent by documented policy: `git-bundles/*.bundle` (binaries excluded
  from git; see `kit/git-bundles/README.md`)
- `LICENSE` restored into `kit/` after being raised to `apple-protocol-dormant/LICENSE`
  during restructure — kit manifest and "kit stays self-contained" design
  decision (GUIDE §4.2) both require it; root copy retained for folder-wide
  coverage (identical Apache-2.0 text)

## Conclusion

No content drift from the restructure. The v1.0.0 validation receipt
(`apple-agent-system-validation-summary.{md,json}`) remains accurate for kit
content; this document extends it to the new layout.
