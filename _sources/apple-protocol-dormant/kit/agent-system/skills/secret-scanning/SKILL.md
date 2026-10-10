---
name: secret-scanning
description: "Use when checking a repo, build artifact or app bundle for leaked credentials (API keys, tokens, private keys, .env files) before a commit or release, after a suspected leak, or when rotating."
---

> Detailed compatibility reference. Start with `apple-security-review`; this retained card is not separately auto-discovered.

# Secret scanning

## Purpose

Scan tracked and packaged files for credential patterns and high-entropy material, investigate findings, rotate confirmed secrets, and prevent recurrence.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Scan tracked and packaged files for credential patterns and high-entropy material, investigate findings, rotate confirmed secrets, and prevent recurrence.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Scan the full git history, not only the working tree (for example `gitleaks detect` or `trufflehog git`), because a secret deleted in a later commit is still exposed.
- Scan the built product as well: the `.ipa` or `.app` bundle, `Info.plist`, embedded config files and `.xcconfig` values, since secrets often enter at build time.
- Combine pattern rules (cloud key prefixes, PEM private key headers, provider token formats) with entropy checks, and triage each hit as confirmed, false positive or test fixture.
- For a confirmed secret, revoke or rotate it first, check the provider's logs for use, then purge it from history; deleting the line alone is not remediation.
- Add a pre-commit hook and a CI gate that fail on new findings, with an allowlist that records why each suppression is safe.
- Check that runtime secrets live in the Keychain or a server-side store, never in source, `UserDefaults` or the app bundle.
- Never paste a found secret value into a report, ticket or log; cite the file, line and key name instead.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Secret scanning** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
