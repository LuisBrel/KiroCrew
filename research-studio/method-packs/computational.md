# Computational research: design, execute, explain

## Purpose and boundaries

Use this procedure for a computational comparison, simulation or analysis where conclusions depend on data transformations and executable code. A successful process is not evidence that the right scientific question was asked. The deliverable is an argument connecting a declared question to inspectable inputs, an appropriate method, actual execution and qualified conclusions. The included Iris study is an educational reproducibility case, not a claim of algorithmic novelty.

## Before running

Write one primary question with the dataset or simulated population, comparison, primary outcome and scope of intended generalization. Define the unit of analysis. A row might be a measurement while the true independent unit is a patient, site or time period. Decide which observations belong together before splitting data. State what would count as a meaningful result and which alternatives could explain it.

Create a protocol containing the baseline, preprocessing, train/validation/test separation, primary metric, secondary analyses, seeds, repetition count, time and memory limits, and stopping rule. Record what was decided before inspecting outcomes. A protocol saved after seeing results is a useful record but not prospective evidence; do not relabel it as preregistration. Changing a dataset, split strategy or primary outcome creates an amendment and may invalidate earlier comparisons.

Inspect data provenance, permission and known limitations. Keep original bytes or an immutable version identifier when permitted. Document units, missing values, duplicates, label construction and exclusions. Missing is not zero. For privacy-sensitive data, use a permitted environment and remove unnecessary identifiers rather than uploading everything to a model.

## Build the smallest trustworthy experiment

First construct a small test with manually predictable outputs. For a mean, check a tiny array; for a classifier, check class labels and split membership; for a simulation, verify a limiting case. Tests should fail when the relevant transformation is deliberately broken. A test that merely asserts the script ran does not establish numerical or methodological correctness.

Use a simple baseline and justify it. Fit data-dependent preprocessing on training data only when evaluating generalization to unseen cases. Preserve the same evaluation split for paired method comparisons. Record code hash, dataset hash, parameters, interpreter/dependency versions, hardware where relevant, exit status and full bounded output. Do not copy expected results into a run record. The controller's fixed workers produce execution records; a model-generated report does not.

Run the predeclared configuration first. Diagnose errors separately from hypothesis failures. If the program crashes, save the failure and fix the implementation. If the result contradicts the hypothesis, preserve it and interpret it. Do not silently change seeds or metrics until the preferred conclusion appears.

## Worked example: Iris holdout comparison

The bundled task compares train-standardized nearest class centroid with a training-majority baseline. Each species has 50 rows in the supplied dataset copy. Holding out 15 per species gives 45 test and 105 training observations. The training means and scales are computed without test rows. The baseline predicts the most common training class, resolving a tie deterministically; under balanced test sampling its accuracy is 15/45 = 1/3.

For each declared seed, inspect training/test row IDs, class order, confusion matrix, correct count and accuracy. If 42 of 45 test rows are correct, accuracy is 42/45 = 0.9333… . A difference from 1/3 says something about this particular baseline and dataset, not every possible classifier or population. Repeated holdouts overlap; their minimum and maximum describe variability and are not an independent-replication confidence interval.

## Verification and challenge

Rerun the exact exported code and inputs and compare outputs. Then investigate a justified sensitivity: a different predeclared seed set, split size or metric. Keep reproduction and robustness separate. Ask whether preprocessing leakage, duplicate subjects, hidden filtering, weak baselines, test-set tuning or numerical precision could explain the result. The included leakage test alters only test measurements and checks that training preprocessing parameters remain unchanged.

## Teach and assess

The learner should define the metric, calculate one result by hand, explain train-only preprocessing, identify the independent unit, and justify a baseline before seeing the final report. After assistance, use a new task: repeated measurements from the same participant or a time-series forecast. Ask how the split must change and why. Score the mechanism and assumptions, not use of the phrase “best practice”.

## Completion record

Save the protocol, provenance, reviewed code, execution record, reproduction result, sensitivity results, a claim with limitations, and manuscript links. Mark untested generalization explicitly. Specialist GPU, statistical, causal or numerical tools require their own validated pack and authorized setup. No finite checklist guarantees a publishable contribution.

Reading: the local `examples/iris-study/data/provenance.json`; https://archive.ics.uci.edu/dataset/53/iris ; https://book.the-turing-way.org/ ; https://quarto.org/docs/manuscripts/
