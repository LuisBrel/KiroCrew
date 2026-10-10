# Rank Knowledge Candidate

- **Category:** knowledge
- **Action level:** A1
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Rank bounded knowledge candidates using relevance, importance, reliability signals, novelty, durability, transfer value, urgency, cognitive cost and hype risk.

## Preconditions

The caller must have an active role grant and the referenced canonical objects must exist within its access profile. Inputs are schema checked and external/model content remains untrusted.

## Output

A score in [0,1] with visible components. It is a triage signal, not a truth or publication score.

## Failure behavior

Fail closed on non-numeric/out-of-range inputs. Never let popularity or novelty override missing reliability.
