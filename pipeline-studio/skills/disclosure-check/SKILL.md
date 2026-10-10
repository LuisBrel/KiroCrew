---
name: disclosure-check
description: Prepare the disclosure sheet: YouTube's altered-or-synthetic answer, the EU AI Act Art. 50 label, and C2PA status. Use before G7 Publish.
---

# Disclosure check

Sources, read 2026-10-05; re-read before each release:
- YouTube Help, disclosing use of altered or synthetic content: realistic generated
  content and AI music that is the main focus must be disclosed; clearly unrealistic
  animation is exempt. C2PA-signed uploads may be labelled automatically.
- European Commission guidelines on AI Act Art. 50 transparency (applies from 2 Aug 2026):
  people exposed to a deepfake must be told.
- C2PA FAQ: a Content Credential is a signed manifest holding hashes of the asset and its
  provenance.

## Sheet

1. **YouTube answer**: Yes or No, with the shots that make it so (from the provenance log).
2. **Art. 50**: does any shot show a real person, place or event in a way a viewer could
   take as real? If yes, the label text and where it appears.
3. **C2PA**: `C2PA: NOT CHECKED (no signer)`. No signer ships, so the sheet never says a
   master carries Content Credentials; keep any manifest a provider adds and never strip it.
   The engine's disclosure check (`pipeline/publish_disclosure.py`) reports the same line on
   every publish draft.
4. **On-screen and description text**: the generative-tools statement (genai-ethics-nonfiction).

This is not legal advice. The sheet is part of G7 Publish; Luis answers the upload form.
