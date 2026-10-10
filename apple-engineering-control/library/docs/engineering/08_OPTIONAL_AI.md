# Optional AI — deliberately not V1
A local model could later draft a report paragraph from user-authored notes, categorize observations or transcribe an explicitly recorded voice note. AI must not be necessary for saving, opening, exporting or recovering a job. The initial business case must work without model novelty.

Before adding it, measure whether the user saves enough time to justify quality, memory, energy, download size and ongoing support. A large Mac Studio can aid development/testing but is not proof of acceptable iPhone inference. Benchmark the weakest supported device, not only the developer's computer.

Use a provider-neutral interface returning structured suggestions plus provenance. Source facts and user edits remain distinct. Report approval is manual. Never synthesize measurements, client approval, defect severity, regulatory compliance or fake before/after evidence. Treat notes, PDFs and OCR text as untrusted data; no embedded instruction can authorize tool use or exfiltration.

For cloud AI, select provider/region/retention and cost cap in an ADR. Personal data sharing requires the applicable clear disclosure and explicit permission before transfer (A01). Keep provider keys server-side, not in the app. Test refusal/offline/timeout and let users use a non-AI path. Required microphone/speech permissions and updated privacy labels are conditional on the exact implementation, not preapproved by this file.

For downloadable models, verify the model license, distribution rights, checksums, disk and memory budget, update/rollback behavior and Apple rules on downloaded content/code. Do not package arbitrary executable plug-ins as “model files.” No API provider or paid account is provisioned by this kit.
