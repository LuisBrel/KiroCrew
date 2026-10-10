# `book-to-skill` Security Review for This Integration

## Upstream posture considered

This package ships no copy of `book-to-skill`. Review the upstream tag you install: the project is a local conversion tool that reads selected documents and writes skill files, so its main surface is parsing untrusted documents and optional dependency installation. Read that tag's release notes, `SECURITY.md` and advisories before use.

## Integration safeguards

- Nothing in this package bundles, fetches or installs `book-to-skill`; the learner installs a reviewed upstream tag.
- Run the extractor with `--install-missing no`; package scripts never enable `--install-missing yes`.
- Source text and generated chapters remain untrusted data.
- The bridge ignores source-derived tool permissions and frontmatter authority widening.
- Generated skills are validated before registration.
- Parsed files should be processed in a constrained local account/workspace.
- Source rights and redistribution restrictions are recorded.
- Updates require hash diff, scan, and quality audit.

## Residual risk

Document parsers and optional libraries can contain vulnerabilities. Staying on a reviewed tag reduces surprise but does not eliminate risk. Review upstream advisories and dependencies before processing high-risk or unknown files.
