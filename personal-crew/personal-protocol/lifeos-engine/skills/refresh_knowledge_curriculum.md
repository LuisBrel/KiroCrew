# Refresh Knowledge Curriculum

- **Category:** knowledge
- **Action level:** A2
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Reconcile curriculum-node availability and completion with current prerequisite state and user-produced capability evidence.

## Preconditions

The curriculum and referenced capability records must exist. Completion requires evidence-backed capability at or above the node target.

## Output

Updated node states and the resulting curriculum status.

## Failure behavior

Prerequisite completion may unlock a node but never completes it. Reading or AI-generated explanation cannot count as completion evidence.
