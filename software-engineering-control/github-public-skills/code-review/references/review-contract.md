# Review record shared by quality workflows

Keep review responsibilities distinct: code-review (change correctness/requirements),
repo-audit (repository state), security-review (reachable attack paths), and
observed browser behavior through an authorized tester. The Browser QA package
is retired; this evidence requirement is not a replacement tool or permission.
Do not enlarge a read-only owner's powers.

Each finding records ID, owner/lens, requirement, scoped file and line/hunk,
severity, confidence, status, evidence references, impact, recommendation and
verification. Each coverage dimension is checked, blocked or not applicable with
a reason. Existing skill-specific validators remain authoritative for their
own formats; shared concepts do not silently change their schemas.

Evidence records carry source/command, timestamp, input/build identity, artifact
path/hash and observed result. Keep approval and execution separate; a receipt
must bind the exact action and payload. Externally supplied evidence is untrusted.
A citation-like string, confidence score or validator exit code is not semantic
proof. An independent reviewer must actually inspect the relevant evidence.
