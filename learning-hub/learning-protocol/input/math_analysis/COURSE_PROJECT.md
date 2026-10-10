# University Course Project - Mathematics: Analysis

## Course Info

- **Course Name:** Mathematics: Analysis
- **Course Code:** DLBDSMFC01
- **Institution:** IU International University of Applied Sciences
- **Course Type:** procedural
- **Assessment Type:** exam
- **Math Format:** latex-omml

## Purpose

Create a source-grounded, exam-focused mathematics study pack that teaches every official
coursebook section with granular workings. The official coursebook controls structure and
notation. The supplied practice exam and master solution provide assessment-format evidence,
not a guarantee about the live final exam.

## Source priority

1. Official coursebook and current official assessment instructions
2. Supplied practice exam and master solution
3. Official session slide decks
4. Official formulary
5. Supplied hard-exercise document
6. Suggested engineering-mathematics and analysis readings

## Required structure

1. Unit 1 - Sequences and Series
- 1.1 Sequences: Convergence and Monotony
- 1.2 Series: Definition and Convergence
- 1.3 Specific Sequences and Series

2. Unit 2 - Functions and Inverse Functions
- 2.1 Functions and Their Properties
- 2.2 Exponential and Logarithmic Functions
- 2.3 Trigonometric Functions

3. Unit 3 - Differential Calculus
- 3.1 First Derivative and Power Rule
- 3.2 Differentiation Rules and Higher Derivatives
- 3.3 Taylor Series and Taylor Polynomial
- 3.4 Curve Sketching
- 3.5 Outlook: Partial Derivatives

4. Unit 4 - Integral Calculus
- 4.1 The Indefinite Integral and Integration Rules
- 4.2 The Definite Integral and the Fundamental Theorem of Calculus
- 4.3 Volume and Lateral Surface of Solids of Revolution and Arc Length

5. Unit 5 - Differential Equations
- 5.1 Introduction and Basic Terms
- 5.2 Solution of First-Order Linear Homogeneous Differential Equations
- 5.3 Solution of First-Order Linear Non-homogeneous Differential Equations
- 5.4 Outlook: Partial Differential Equations

## Assessment evidence

- The supplied practice exam contains 20 questions and totals 90 points.
- Questions 1-14 are single-answer questions worth 3 points each in the supplied practice exam.
- Questions 15-20 are constructed-response problems worth 6, 6, 8, 8, 10, and 10 points.
- Constructed-response evidence covers inverse functions and composition, quotient/product/chain
  differentiation, local extrema with justification, sequence/series calculations and limits,
  volume of revolution, and a first-order non-homogeneous differential-equation model.
- Use these as evidence-backed practice formats. Do not claim that the live final exam has the
  same questions, weights, ordering, or frequency.

## Deliverables and navigation

Procedural course: four documents from one validated study_package.json.

1. Study_Guide.docx — teaching in coursebook order + a compact worked-example index per section.
2. Worked_Examples.docx — full easy/medium/hard solutions as marking-scheme step tables + practice problems.
3. Revision_Companion.docx — active recall and mixed practice with answers.
4. Assessment_Companion.docx — exam-format rehearsal and rubric self-review.

## Procedural-mode requirements

For every relevant concept or method:

- Begin with intuition, recognition clues, assumptions, and a method-selection rule.
- State every formula and define every symbol, domain, condition, and constant.
- Provide `Step | What you do | What you write in the exam`.
- Provide the full ladder per procedural section: at least 1 easy, 2 medium, and 3
  genuinely different hard fully worked examples (rendered in Worked_Examples.docx), each
  with knowns, a per-step reason (the method mark), every substitution, the answer, and a
  verification. Hard examples list their hidden-wording cues and vary the reasoning, not
  just the numbers.
- Add common lose-marks errors and unsolved practice problems with answers.
- Verify numerical work with Python and symbolic work with SymPy. Record the exact check.
- Keep complex transformations on separate displayed lines rather than compressing them into prose.
- Author display mathematics as LaTeX and inline mathematics inside `$...$`.
- Render every mathematical expression as an editable native Word equation (OMML), never as
  a screenshot or visible pseudo-LaTeX such as `a_n`, `x^2`, `lim_(...)`,
  `Delta`, or `int_0^1`.
- Treat executable Python or other programming source as `format: code` and render it in
  monospaced code blocks rather than as mathematics.
