# Model Detect Contradiction

- **Status:** implemented

- **Category:** model
- **Action level:** A1
- **Handler:** `model_detect_contradiction`
- **Boundary:** Produces a strictly schema-validated proposal. It cannot directly mutate Luis-B, publish a knowledge claim, persist a journal interpretation, or execute an external action. Raw prompt, context, output, and credentials are excluded from canonical model-run audit records.