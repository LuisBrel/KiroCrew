# W39 - External AI Tutor Handoff

## Trigger

The learner wants to study with an AI that cannot directly update the Learning
Protocol repository, or wants to close such a session and preserve continuity.

## Steps

1. Read learner state and select one program/topic objective.
2. Generate the start prompt with `scripts/tutor_handoff.py`.
3. Require the external tutor to return only the strict session report JSON.
4. Import the report without confirmation and inspect the proposed evidence.
5. Obtain learner confirmation for accurate activity records.
6. Re-run the importer with `--confirm`.
7. Regenerate `Learning_Roadmap_Status.docx`.

## Gate

The report is hash-identified and idempotent, all topic IDs resolve, no
unconfirmed claim advances state, and the exact next action survives in files.
