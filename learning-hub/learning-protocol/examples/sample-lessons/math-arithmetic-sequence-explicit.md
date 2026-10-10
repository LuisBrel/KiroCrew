# Sample Mathematics Lesson — Arithmetic Sequence, Explicit Form

> Static demonstration only. Reading this file is not learner evidence.

## Page 1 — The Idea

An arithmetic sequence changes by the same added amount each step. An explicit formula lets us jump directly to any position without listing all earlier terms.

Example:

```text
5, 9, 13, 17, ...
```

The common difference is `4`. To reach the tenth term, start at `5` and apply nine jumps of `4`.

Recognition check: in `12, 9, 6, 3, ...`, what is the common difference?

## Page 2 — The Mechanic

$$a_n = a_1 + (n-1)d$$

| Symbol | Meaning |
|---|---|
| $a_n$ | term at position $n$ |
| $a_1$ | first term |
| $n$ | target position |
| $d$ | common difference |

| Step | What you do | What you write |
|---|---|---|
| 1 | Identify the first term from position 1. | $a_1 = 5$ |
| 2 | Subtract consecutive terms and verify the difference. | $d=9-5=4$ and $13-9=4$ |
| 3 | Identify the requested position. | $n=10$ |
| 4 | Substitute every value with brackets. | $a_{10}=5+(10-1)\cdot4$ |
| 5 | Resolve brackets, multiplication, then addition. | $a_{10}=5+9\cdot4=5+36=41$ |

The result `41` is verified numerically.

Lose-marks alert: there are `n-1` jumps from the first term to the nth term, not `n` jumps.

## Page 3 — The Exam Sheet

### Example A

**Question:** The arithmetic sequence is $5,9,13,17,\ldots$. Find $a_{10}$.

$$a_1=5,\quad d=4,\quad n=10$$

$$a_n=a_1+(n-1)d$$

$$a_{10}=5+(10-1)\cdot4$$

$$a_{10}=5+9\cdot4$$

$$a_{10}=5+36$$

$$a_{10}=41$$

| Line | Annotation — reasoning |
|---|---|
| Knowns | The first term is 5, consecutive terms increase by 4, and the target is position 10. |
| Formula | The explicit arithmetic formula counts equal jumps from the first term. |
| Substitution | Replace $a_1$ by 5, $n$ by 10, and $d$ by 4 from the givens. |
| $10-1$ | There are nine transitions from term 1 to term 10. |
| Final | Add the total increase 36 to the first term 5. |

### Example B — hidden ingredients

**Question:** A warehouse has 120 prepared kits at the end of week 1. It prepares 35 additional kits each week. How many kits are prepared by the end of week 8, assuming the same linear pattern?

Step 0:

- “120 ... at the end of week 1” gives $a_1=120$ kits.
- “35 additional ... each week” gives $d=35$ kits/week.
- “end of week 8” gives $n=8$.

$$a_8=120+(8-1)\cdot35$$

$$a_8=120+7\cdot35$$

$$a_8=120+245$$

$$a_8=365$$

Conclusion: by the end of week 8, the linear pattern gives **365 prepared kits**.

### Guided practice

Find the 12th term of $7,12,17,22,\ldots$ using the full paper layout.

### Final transfer check

A subscription starts at 18 users in month 1 and gains 7 users each month. Determine the month in which it first reaches 81 users, and verify the result by substitution.
