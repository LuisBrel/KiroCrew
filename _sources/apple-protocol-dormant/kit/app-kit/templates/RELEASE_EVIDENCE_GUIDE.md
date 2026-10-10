# Release evidence guide

Copy `compliance/release-gates.json` to `.local/releases/<candidate>.json`; preserve every gate and definition. Set the actual build/commit, artifact `{path, sha256}`, owner authorization `{reviewer, scope, build_id, commit, artifact_sha256}` and release-specific source review `{reviewer, reviewed_on, build_id, commit, source_ids, path, sha256}`. Paths are relative to the target repo, never absolute or symlinked.

Each passed gate needs owner/reviewer and evidence entries `{path, sha256}` pointing to completed JSON review records. Start with `REVIEW_RECORD.example.json` or the owner-attestation template; unresolved templates are invalid. Each record binds gateIDs, build, commit, named reviewer, date, summary and at least one redacted hashed attachment. Example attachment: native test output, inspected PDF/layout report or appropriately redacted account-completion note.

Use real observations. A file saying “passed” is not proof; reviewers must inspect underlying output and identity through the normal project process. Local hashes detect modification, not forgery or a dishonest attestation. Keep private account/certificate/tax/customer material out of the repo; redact before creating evidence.

`source_review` must cover applicable sourceIDs and be current for that exact candidate. Registry source dates must also reflect full reading. The kit's freshness policy is intentionally stricter than merely checking HTTP links.

Conditional gates remain in the file: `not_applicable` needs false applicability, named owner/reviewer and a specific rationale. Baseline gates cannot be disabled. `release_preflight.py` also checks actual clean Git HEAD in CLI mode. A success never uploads, signs or guarantees approval.
