# Create Transfer Challenge

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Design a cross-domain task that tests whether a reviewed concept can be applied outside its original context.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A challenge with source concept, target domain, task, rubric, prerequisite and explicit analogy break condition.

## Failure behavior

Do not call surface similarity transfer. Completion requires submitted evidence and assessment.
