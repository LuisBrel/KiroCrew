# Extract Supported Claims

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Create bounded canonical claim *candidates* from a registered source. The name is historical: extraction alone does not prove support.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

Claim identifiers with source candidates and empty evidence-link state until separately verified.

## Failure behavior

Reject unknown sources or invalid claim types. Do not create support evidence, units or digests in this step.
