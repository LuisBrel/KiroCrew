# Work through the study yourself

This exercise is an apprenticeship, not an examination certificate. Keep your own answers separate from the supplied paper. Record help honestly. Use the Foundations modules for arithmetic, fractions, means, spread, validation and uncertainty when needed.

## 1. Formulate before computing

Write the question in your own words. Identify the dataset version, training/test units, classifier, comparison and primary measurement. Predict whether the centroid method should beat the majority baseline and describe a result that would surprise you. Distinguish that prediction from a causal claim.

## 2. Inspect data and provenance

Read data/provenance.json. Explain the difference between a dataset name, repository DOI, license, transport version and byte hash. Count 150 data rows, four measurement columns and three labels. Check the unit labels. Explain why two files called Iris might not be byte-identical. Do not infer the correctness of the measurements from a valid hash.

## 3. Reproduce a transformation by hand

First practise with a different toy training feature: 2, 4, 6.

Given: x = [2, 4, 6], n = 3.

Mean formula: mu = (sum of x) / n.
Substitute: mu = (2 + 4 + 6) / 3 = 12 / 3 = 4.

Deviations: 2 − 4 = −2; 4 − 4 = 0; 6 − 4 = 2.
Squared deviations: (−2)^2 = 4; 0^2 = 0; 2^2 = 4.
Sum: 4 + 0 + 4 = 8.
Population variance used by this scaler: 8 / 3.
Scale: s = sqrt(8 / 3).

For a new measurement x_new = 5, z = (x_new − mu) / s.
Substitute: z = (5 − 4) / sqrt(8 / 3) = 1 / sqrt(8 / 3).
Check: the result is positive because 5 is above the training mean 4. State why this example uses a population denominator for a deterministic preprocessing scale rather than claiming an unbiased variance estimator.

Then choose one recorded feature mean/scale in an actual exported split and reproduce one test-row transformation. Do not recompute the scale from all rows. Explain why this matters even without using test labels.

## 4. Reconstruct a prediction

Use that transformed row and recorded class centroids. For each class, subtract the centroid's feature values, square each difference and sum. Select the smallest sum using the documented tie rule. Compare with the saved prediction. A discrepancy is a debugging observation: locate the first differing operation rather than edit the answer.

## 5. Reconstruct a reported result

Count correct labels for one split. Accuracy=correct/test count. Convert it to a percentage. Subtract the majority-baseline accuracy. Reproduce the three-split descriptive average and locate that exact value in the manuscript. Explain why observed accuracy, uncertainty, execution status and independent understanding are different records.

## 6. Run and inspect the workflow

Run the supplied reproduction tool after reading its source; it executes exported code and is not a sandbox for arbitrary archives. Require MATCH, not merely exit status0. Inspect the input/code/data hashes. Explain what an exact rerun establishes and what it cannot establish about new populations or better algorithms.

## 7. Design a new investigation

Choose an unfamiliar seed set or a stronger method. Before running, write a new protocol and primary outcome. A fixed additional seed set is available through the existing Iris planner; implementing another algorithm requires reviewed custom code in the optional executor or a reviewed new fixed tool. Do not imply unsupported tools are already installed. Record amendments rather than rewriting the earlier protocol.

## 8. Write and defend

Draft a methods paragraph from the execution record, not by copying the example. Write a results sentence bounded to the actual dataset/splits and one limitation addressing overlapping data. Ask a reviewer to challenge leakage, comparator strength and inference scope. Revise with visible reasons.

##Transfer tasks for a later session

A dataset contains repeated measurements from each person. Explain which split prevents person-specific leakage and how that differs from Iris stratification. Another dataset's future measurements are time-ordered: propose a split and explain the new assumptions. A result improves on only one of ten tried seeds: decide what must be reported. These are new reasoning tasks; use a named human review or provisional mentor feedback, not the numerical answer-key checker.

##Example review rubric

Use 0–4 per criterion: question precision; provenance understanding; train-only reasoning; correct calculation; uncertainty and limitations; reproducible communication.0 means not yet demonstrated, not low ability.1 is heavily guided,2 partially guided,3 independently justified on the presented task,4 independently transferred to a new task. Keep “not assessed” separate. A reviewer must cite actual work and declare assistance/conditions. The application does not certify reviewer identity, independence or doctoral competence.
