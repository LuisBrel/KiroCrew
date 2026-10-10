# Create Knowledge Curriculum

- **Category:** knowledge
- **Action level:** A2
- **Risk:** medium
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Create an evidence-aware, prerequisite-ordered curriculum from active reviewed digests and learning objectives.

## Preconditions

Node keys are unique, the prerequisite graph is acyclic, every node references an active digest or objective, and target levels require demonstrated learning.

## Output

A private curriculum plus linked nodes, dependency edges and bounded sequencing policy.

## Failure behavior

Reject missing/stale references, cycles, self-dependencies and metric-gaming configuration. Curriculum creation never raises capability state.
