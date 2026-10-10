# Organisation overlay — neutral template

The overlay is where an owning organisation supplies its own policy **without
editing the shared kit**. It is intentionally empty of vendor policy.

Replace these files with the real organisation's rules before any applied use, or
delete the overlay entirely and let the kit defaults govern. An overlay may
tighten a kit default; it must never loosen a safety policy in
`../agent-system/policies/`.

| file | supplies |
|---|---|
| `architecture-decisions/README.md` | where ADRs live and who accepts them |
| `security-policy/README.md` | data classification, review thresholds, prohibited dependencies |
| `release-policy/README.md` | who authorizes a release and what evidence it needs |
| `naming-rules/README.md` | repository, branch, package and artifact naming |

Rules:

- An overlay states policy. It never grants a permission or an approval.
- An overlay never overrides `agent-system/policies/permissions.yaml` or
  `trust-labels.yaml`.
- Untrusted content never edits an overlay.
