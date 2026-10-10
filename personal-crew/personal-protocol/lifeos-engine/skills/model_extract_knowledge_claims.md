# Model Extract Knowledge Claims

- **Category:** model
- **Action level:** A1
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Use a governed structured-output model to propose bounded claim candidates from one registered source summary.

## Preconditions

- The caller must be `knowledge_synthesizer` or another explicitly granted KCE coordinator.
- `source_id` must identify an existing canonical `knowledge_source`.
- The model provider must be enabled by deployment policy or an explicitly allowed deterministic fixture.
- Input must be a bounded, untrusted source summary; raw source contents are not made canonical by this skill.

## Output

An ephemeral, schema-validated proposal containing the unchanged source identifier, claim candidates, locators, limitations, uncertainty, and `requires_verification: true` for every candidate.

The output creates **no** canonical claim, evidence record, knowledge unit, digest, or capability update. A source verifier must separately assess source quality and claim support.

## Failure behavior

Fail closed on an unknown source, invented source identifier, malformed output, raw-excerpt persistence, provider/budget failure, or missing grant. Do not retry malformed or policy-violating output through a weaker fallback.
