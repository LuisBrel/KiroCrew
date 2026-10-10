# Severity and confidence

## Severity

Rate the worst credible impact under documented preconditions:

- `critical`: broadly reachable compromise of core confidentiality, integrity,
  authentication, release supply chain, or destructive control; urgent response.
- `high`: serious cross-boundary access, code execution, major data exposure, or
  reliable privilege escalation with realistic prerequisites.
- `medium`: material security impact with meaningful constraints, limited scope,
  or a required authenticated position.
- `low`: narrow defense-in-depth weakness with small credible impact.
- `info`: non-vulnerability security observation or hardening opportunity.

Do not use CVSS arithmetic unless the user requires it. Explain the impact in
system terms.

## Confidence

- `high`: code path and missing control are directly evidenced; counterchecks
  performed.
- `medium`: path is credible but one runtime/configuration assumption remains.
- `low`: suspicious pattern or incomplete context; report as a question, not a
  high/critical finding.

Critical/high findings require high or medium confidence. Low confidence means
the finding is not ready at that severity.

## Severity checks

Ask:

- Who can reach it?
- Does it cross a tenant, privilege, network, filesystem, or trust boundary?
- What exact data/action becomes available?
- How many records/users/systems are affected?
- Is exploitation repeatable?
- What prerequisites or mitigations narrow it?

## Good and bad rating

Good:

> High, high confidence: any authenticated tenant user can fetch another
> tenant's invoice by ID; object ownership is not checked and the response
> contains billing PII.

Bad:

> Critical because IDORs are critical.

Severity belongs to the demonstrated impact, not the vulnerability label.
