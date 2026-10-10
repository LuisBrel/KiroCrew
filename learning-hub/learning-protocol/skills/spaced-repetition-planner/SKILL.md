---
name: spaced-repetition-planner
description: "Use when scheduling or running delayed reviews, creating a review queue, adjusting intervals from recall quality, or balancing due reviews with new learning. Use for concepts, formulas, vocabulary, procedures, and recognition cues."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: review
---

# Spaced Repetition Planner

## Purpose

Schedule effortful retrieval at expanding intervals while adapting to actual performance and item type.

## Review cycle

1. Select due items by forgetting risk, prerequisite importance, and deadline.
2. Begin closed-book and require retrieval before recognition options.
3. Record accuracy, latency, confidence, support used, and error type.
4. Give corrective feedback and one immediate re-retrieval after an error.
5. Update interval and ease from performance.
6. Mix item types only after individual components are learnable.
7. Cap the session to a sustainable duration and carry excess due items explicitly.

## Default initial intervals

Use 1, 3, 7, and 21 days only as a bootstrap. The scheduler should shorten intervals after failed recall and lengthen them after accurate, confident, independent retrieval.

## Item forms

- free recall
- recognition cue
- explain/teach-back
- execute a minimal procedure
- distinguish confusable concepts
- transfer or application
- pronunciation/listening production

## Boundaries

Do not turn every lesson sentence into a card. Store high-value cues, formulas, vocabulary, decisions, misconceptions, and procedures that benefit from retrieval.

## References

Load `references/review-scoring.md` and `references/interleaving-policy.md`.
