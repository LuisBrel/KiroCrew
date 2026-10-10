---
name: uploads
description: "Use when building or reviewing a file upload endpoint: authorization, content sniffing vs extension, size limits, streaming, checksums, cancelled or resumable uploads, temp storage, malware scanning, and cleanup."
---

> Detailed compatibility reference. Start with `backend-api`; this retained card is not separately auto-discovered.

# Uploads

## Purpose

Validate authorization, media type, extension, size, streaming, checksums, cancellation, temporary storage, malware boundary, and incomplete cleanup.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Validate authorization, media type, extension, size, streaming, checksums, cancellation, temporary storage, malware boundary, and incomplete cleanup.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Authorize before reading the body: the caller may write to the target and the per-user quota is checked first.
- Enforce a maximum size at the proxy and in the app (reject on `Content-Length`, stop reading chunked bodies past the limit) and return 413.
- Decide the type by sniffing magic bytes against an allowlist; never trust the client `Content-Type` or extension, and never serve uploads inline from the app origin.
- Stream to temporary storage instead of buffering in memory, store under a random server-side name, and keep the original filename only as escaped metadata.
- Verify a client-supplied checksum (`Content-MD5`, `x-amz-checksum-sha256` or a SHA-256 field) and reject mismatches.
- Keep files in quarantine until a malware scan passes, then move them to the served location.
- Clean up cancelled or abandoned uploads: remove temp files on disconnect and expire S3 multipart uploads with an `AbortIncompleteMultipartUpload` lifecycle rule.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Uploads** is checked.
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
Responsible persona: `backend-api-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
