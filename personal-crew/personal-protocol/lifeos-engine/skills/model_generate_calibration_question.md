# Model Generate Calibration Question

- **Status:** implemented

- **Category:** iics
- **Action level:** A1
- **Handler:** `model_generate_calibration_question`
- **Boundary:** Produces a strictly schema-validated proposal. It cannot directly mutate Luis-B, publish a knowledge claim, persist a journal interpretation, or execute an external action. Raw prompt, context, output, and credentials are excluded from canonical model-run audit records.