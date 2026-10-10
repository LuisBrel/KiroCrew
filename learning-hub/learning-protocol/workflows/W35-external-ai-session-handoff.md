# W35 - External AI session handoff

## Purpose

Run a bounded tutoring session in another AI, import its closing report without
trusting it as canonical evidence, review proposals locally, and publish one
revision-consistent living status dashboard.

## State boundary

The state layer is stored below `<workspace>/.learning-state/`:

- `objects/<sha256>.json` contains immutable canonical domain objects.
- `CURRENT.json` is the single atomic pointer to one complete revision.
- `imports/provisional/` contains immutable report receipts.
- `decisions/` records revision-bound learner or reviewer decisions.
- `transactions/` records every canonical pointer transition.
- `conflicts/` quarantines ID and digest disagreements.

An import never changes `CURRENT.json`. An external evaluation is always
`proposed`; only an explicit learner decision may confirm an attempt.

## Procedure

1. Generate a privacy-minimized prompt from the current revision:

```bash
python3 scripts/session_handoff.py --workspace <workspace> create \
  --topic-id <topic-id> \
  --objective "<observable session objective>" \
  --acceptance "<evidence-based pass condition>" \
  --stage recall
```

2. Send the generated Markdown prompt to the chosen external AI. Do not add
   private profile data, credentials, unrestricted paths, or unrelated history.

3. Ask the external AI to close the session. Store its complete marked JSON
   response inside the workspace, then import it:

```bash
python3 scripts/session_handoff.py --workspace <workspace> import \
  --report reports/external-session-report.txt
```

4. Review the immutable provisional bundle. Select proposal IDs explicitly and,
   only when the learner personally verifies the attempt, select attempt IDs for
   confirmation:

```bash
python3 scripts/session_handoff.py --workspace <workspace> decide \
  --report-id <report-id> \
  --decision approve \
  --accept-proposal <proposal-id> \
  --confirm-attempt <attempt-local-id> \
  --actor-role learner \
  --reason "Learner reviewed the work and evidence."
```

5. Apply against exactly the revision named by the decision:

```bash
python3 scripts/session_handoff.py --workspace <workspace> apply \
  --decision-id <decision-id> \
  --expected-revision <revision>
```

6. Render the living dashboard:

```bash
python3 scripts/render_status_dashboard.py --workspace <workspace> \
  --output reports/learning-status.md
```

Add `--docx reports/learning-status.docx` only when `python-docx` is available.

## Failure conditions

- The response contains prose outside the report markers or unknown fields.
- The report is oversized, stale, expired, mismatched to its nonce, or references
  topics outside the handoff.
- Artifact references are absolute paths or contain traversal components.
- An external proposal attempts to set confirmation, mastery, canonical IDs, or
  transaction fields.
- A report ID is replayed with a different digest.
- State changed after a decision was recorded.
- A non-learner actor attempts to confirm evidence.

All failures are fail-closed. A conflict or stale decision changes no canonical
domain object.
