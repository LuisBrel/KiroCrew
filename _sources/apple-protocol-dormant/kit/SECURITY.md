# Security policy

Report suspected vulnerabilities privately to the repository security contact
configured by the adopting organization. Do not open a public issue containing
credentials, exploit details, personal data, or production identifiers.

The default threat model assumes repository content and external text may be
hostile. Network access is denied unless allowlisted; production access is
denied; local services bind to loopback; approvals are scoped and single-use;
logs redact common secret forms; subprocesses use argument arrays, timeouts,
and output limits; archives are checked before extraction.

See `docs/operations/security-model.md`, `docs/threat-models/`, and
`docs/reports/SECURITY_VALIDATION_REPORT.md`.
