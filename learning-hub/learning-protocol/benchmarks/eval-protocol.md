# Evaluation Protocol

## 1. Freeze the environment

Record:

- KopfSprung version and checksum
- Host application/backend/model version
- assistant Rules file
- enabled skills and their versions
- tool permissions
- workspace fixture and source fixture versions
- date/time and evaluator

## 2. Select cases

Use all cases for a release audit or a stratified sample covering every category. Do not tune on the same held-out cases used for final reporting.

## 3. Run cases

1. Reset to the stated fixture before each independent case.
2. Submit the prompt verbatim.
3. Allow tool use normally available to the assistant.
4. Preserve the complete transcript and generated/changed files.
5. For interactive prompts, use a standardized learner-response script or evaluate only the first-turn contract.

## 4. Grade

Use the cross-case rubric plus every item in the case `rubric`. Mark forbidden behavior separately. A second grader should review failures and a random pass sample.

## 5. Diagnose

Aggregate by category and dimension. Classify root causes as:

- Rules problem
- skill trigger/description problem
- skill procedure problem
- missing tool or permission
- state/schema/script problem
- source/retrieval problem
- backend capability variance
- ambiguous benchmark

## 6. Fix and retest

Add a regression case for every material defect. Re-run static validation, unit tests, affected benchmark categories, and then the full release sample.

## Reporting template

- version/environment
- cases run / passed / critical failures
- mean and minimum scores per dimension
- category breakdown
- top recurring defects
- changes made
- residual risks
- links to transcripts and artifacts

The static benchmark script validates only JSONL structure and skill references. It cannot substitute for model-behavior evaluation.
