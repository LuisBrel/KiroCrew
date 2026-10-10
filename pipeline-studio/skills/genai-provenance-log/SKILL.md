---
name: genai-provenance-log
description: Log every generated or altered asset: model, version, prompt, seed, licence, host and receipt. Use whenever a receipt or new asset appears.
---

# GenAI provenance log

Read `docs/CONTENT_PROVENANCE.md` and `pipeline/artifact_provenance.py` (reference only)
in the configured video-pipeline repository.

## One row per asset

| Field | Content |
|---|---|
| `asset` | repository-relative path |
| `shot_id` | where it is used |
| `kind` | still, video, voice, music, effect, composite |
| `model` and `version` | from the receipt, never from memory |
| `host` | Mac local or the cloud route |
| `prompt` and `seed` | from the receipt |
| `references` | reference images or audio it loaded |
| `licence` | from the model record, with `licence_url` |
| `receipt` | the receipt path and its hash when given |
| `human_altered` | what a person changed, if anything |

## Rules

1. No receipt, no row: mark the asset `provenance missing` and raise it.
2. The log is also the GenAI-only EDL track the editor keeps.
3. Licence risk notes from the model record are copied, not judged. This is not legal
   advice; contract questions go to a human (Venture's legal-contracts reviewer drafts only).
