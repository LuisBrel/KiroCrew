# Sample Statistics Lesson — Conditional Probability

> Static demonstration only. Reading this file is not learner evidence.

## Target

Calculate and interpret the probability of event $A$ among cases where event $B$ is already known to have occurred.

## Mental model

Conditional probability changes the reference group. Instead of asking “out of everyone, how many have A?”, ask “out of the people who satisfy B, how many also have A?”

## Formal definition

$$P(A\mid B)=\frac{P(A\cap B)}{P(B)},\qquad P(B)>0$$

## Concrete table

In a sample of 100 support tickets:

| | Urgent | Not urgent | Total |
|---|---:|---:|---:|
| Billing | 12 | 28 | 40 |
| Technical | 18 | 42 | 60 |
| Total | 30 | 70 | 100 |

Question: among billing tickets, what proportion are urgent?

The condition is `Billing`, so the denominator is the 40 billing tickets. The overlap `Urgent and Billing` is 12.

$$P(\text{Urgent}\mid\text{Billing})=\frac{12}{40}=0.30$$

Interpretation: **30% of the billing tickets in this sample are urgent.**

## Recognition cues

- “among ...”
- “given that ...”
- “of the cases with ...”
- denominator restricted to the conditioned group

## Common trap

Using the overall 100 tickets as the denominator would calculate a joint proportion, not the requested conditional proportion.

## You try

Using the same table, calculate and interpret $P(\text{Billing}\mid\text{Urgent})$. Then explain why it is not equal to $P(\text{Urgent}\mid\text{Billing})$.

## Transfer

Design a small contingency table where the two conditional probabilities are equal, and explain the structural reason.
