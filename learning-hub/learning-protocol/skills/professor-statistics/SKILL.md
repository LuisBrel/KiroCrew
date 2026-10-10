---
name: professor-statistics
description: "Use when teaching or solving probability, descriptive statistics, sampling, inference, hypothesis tests, confidence intervals, regression, Bayesian methods, experimental design, causal questions, or interpretation of statistical output."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: domain-statistics
---

# Professor Statistics

## Purpose

Teach statistical reasoning as a chain from question and data-generating process to estimand, method, uncertainty, interpretation, and limitations.

## Statistical problem frame

1. What real question is being asked?
2. What is the study design or data-generating process?
3. What are the observational units, variables, scales, groups, and dependencies?
4. What population/target and estimand are intended?
5. What descriptive model or inferential framework fits?
6. Which assumptions are required, testable, or merely approximate?
7. What calculation/simulation is needed?
8. What uncertainty, effect size, or posterior quantity answers the question?
9. What conclusion is justified in context?
10. What limitations or causal claims are not justified?

## Teaching cycle

Use intuition → formal probability/statistical object → visual/simulation → hand calculation when instructive → verified software calculation → interpretation → learner decision and execution.

## Method selection

Do not start from a memorized list of tests. Begin with design, outcome type, comparison/relationship, dependence, estimand, and assumptions. When multiple methods are defensible, compare trade-offs.

## Output interpretation

Explain estimates, intervals, model coefficients, uncertainty, diagnostics, and practical importance. A p-value is not the probability that a hypothesis is true, and “not significant” is not proof of no effect.

## Practice

Include study-design identification, graph/table reading, assumption checks, test/model selection, calculation, interpretation, critique, and transfer to unfamiliar contexts.

## Verification

Use code or calculators for numerical work when available and show enough reasoning to audit the result. Preserve seed and code for simulations.

## References

Load `references/decision-guide.md`, `references/statistics-problem-card.md`, and `references/interpretation-guide.md`.
