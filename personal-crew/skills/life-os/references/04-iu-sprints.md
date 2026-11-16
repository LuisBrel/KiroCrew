# IU sprints — one module, 14 days, worked examples

150 ECTS remain to 17 March 2028. That is **2.14 ECTS/week**, one 5-ECTS module
every 14–16 days, 30 modules. At 14 days per sprint the calendar finishes about
10 weeks early — **the real constraint is the proctored exam slot, not study time.**
Book the exam on Day 1, for Day 14.

## Current sprint — DLBAIICV01 Introduction to Computer Vision

Unit 1 is done. **Units 2–5 remain.** 90-minute proctored exam.

| Unit | Content | Days |
|---|---|---|
| 2 | Image pre-processing: 2D convolution by hand, Gaussian and median filters, Sobel gradients, Canny | 1–3 |
| 3 | Feature extraction: Harris corners, SIFT/HOG descriptors, Otsu threshold, watershed | 4–6 |
| 4 | CNNs: output dimension `floor((W − K + 2P)/S) + 1`, pooling, backprop through a conv layer | 7–9 |
| 5 | Detection: IoU, NMS, YOLO vs R-CNN, optical flow | 10–12 |
| — | Two timed 90-min mocks, then the official exam | 13–14 |

`lifeos.py sprint --units-done N --exam YYYY-MM-DD` keeps the day count and the
days-per-unit estimate honest. If the real start date is earlier than the seeded
one, fix it once with `--start`.

## Order after this sprint

1. DLBDSSPDS01-01 Statistics: Probability & Descriptive Statistics
2. DLBDSMFC01 Mathematics: Analysis
3. DLBDSMFLA01 Linear Algebra
4. DLBDSSIS01 Inferential Statistics
5. then the core queue in `config/sprint-queue.json` (Python, Cloud, CV project, ML, NLP, security, ethics, German 10 ECTS, Edge AI, 45-ECTS thesis)

CV goes first because Unit 1 is already done and momentum is worth more than the
cleaner dependency order. From Sprint 2 onward the math order is the dependency
order — do not reorder it again.

## The 14-day protocol

1. **Day 1 — reverse-engineer the blueprint.** Open the sample exams and all unit
   self-tests, screenshot every question type. IU exams are standardised: roughly
   70% are structural clones with new coefficients. Book the proctored slot.
2. **Days 2–4 — only the missing mechanics.** For maths modules: fractions,
   exponent laws, logarithms, summation, function notation. For CV: convolution
   by hand and matrix indexing. Nothing else.
3. **Days 5–12 — worked-example fading, ~1.3 days per unit.** Read one solved
   example, cover it, solve three isomorphic problems by hand on grid paper, then
   move on. Do not read proofs front to back.
4. **Days 13–14 — interleaved timed mocks.** Shuffle problems across all units so
   the hard part is deciding *which* rule applies. 90 minutes, closed book.

## Exam mechanics worth memorising

- **Stats:** mean/variance/IQR, Pearson and Spearman `r`, `P(A|B) = P(B|A)P(A)/P(B)`, binomial and Poisson, `Z = (X − μ)/σ`.
- **Analysis:** L'Hôpital, power/product/quotient/chain rules, partials and gradient, Hessian extrema, integration by parts.
- **Linear algebra:** matrix product, transpose, inverse, Gaussian elimination and rank, 2×2/3×3 determinants, `det(A − λI) = 0`.
- **CV:** `O = floor((W − K + 2P)/S) + 1`, convolution vs correlation, Sobel `Gx/Gy`, Canny's four stages, `IoU = area(intersection)/area(union)`, NMS by descending score.

## Resources, in this order

Spanish first for the mechanic, English for the terminology the exam uses:
Matemáticas profe Alex, Unicoos, MateFacil → StatQuest, 3Blue1Brown, Paul's Online
Math Notes, Shree Nayar's *First Principles of Computer Vision*.

## German, and the 10 free credits

20 minutes every workday at 15:30 (10 Anki + 10 Nicos Weg / Easy German), plus
10 minutes on the Mon/Fri walk. The same habit later becomes **DLFSWG (10 ECTS)**
in Semester 6 — it is not a side quest, it is 10 credits and the cheapest ones in
the degree.

## Non-negotiables

- One module at a time. A second module mid-sprint is the failure mode this whole
  system exists to prevent.
- Exam booked by Day 3, or the sprint is not real.
- A missed day is repaired inside the same unit; it does not trigger a restart.
- `iu_morning_h` and `iu_examples` are logged daily — the score weights them 25 + 10.
