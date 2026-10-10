# A traceable nearest-centroid comparison on a fixed Iris dataset version

## Abstract

This educational reproducibility study compares a train-standardized nearest-centroid classifier with a training-majority baseline on three predeclared stratified holdouts of a pinned Iris dataset. Mean held-out accuracies were 0.859259 and 0.333333, respectively. The descriptive mean difference was 0.525926. These repeated holdouts overlap; their range is not a confidence interval and they are not independent replications. The contribution here is an inspectable workflow, not a new algorithm or discovery.

## Introduction

Reliable comparison requires a specified target, baseline, measurement and scope. The research question concerns only the declared splits of this dataset version. A simple baseline makes the implementation easy to audit, but does not establish competitiveness with stronger classifiers. The learning objectives are to explain train/test separation, reproduce the result, trace a reported number to an execution, and identify limits of generalization.

## Related Work

Dataset identity and licensing are referenced to UCI Iris, DOI 10.24432/C56C76 [@source_09504cc2c2f64b06a66204ceeb50da38]. Exact acquisition and transformation provenance is recorded with the dataset. This example does not claim to reproduce the original Fisher analysis or an exhaustive literature review.

## Methods

Freeze seeds 11, 42 and 1936. Within each species, choose 15 of 50 rows as test rows and use the other 35 as training rows. Fit four means and population standard deviations on training rows only. Transform train and test with those same quantities. Fit one centroid per species and predict the nearest Euclidean centroid. Compare with the majority training label, resolving ties in fixed class order. Primary outcome: held-out accuracy for each split and descriptive mean difference. Do not tune from the test results. Preserve all predictions, row IDs, training statistics and dataset/code hashes.

For feature j, let mu_j = sum of training x_ij divided by training count. Let s_j = sqrt(sum of training (x_ij-mu_j)^2 / training count). Transform z_ij=(x_ij-mu_j)/s_j, using the same training-derived values for test rows. A zero scale is replaced by one. Each class centroid is the mean of its transformed training rows. Prediction minimizes the sum over j of (z_j-centroid_kj)^2; ties use fixed class order. Accuracy = correct predictions / test count. Difference = classifier accuracy minus baseline accuracy. No statistical significance test is asserted.

Train-only behavior has a regression test: modifying held-out measurements must not change fitted training means or scales.

## Results

| Seed | Training rows | Test rows | Correct | Centroid accuracy | Majority accuracy | Difference |
|---|---|---|---|---|---|---|
| 11 | 105 | 45 | 40 | 0.888889 | 0.333333 | 0.555556 |
| 42 | 105 | 45 | 37 | 0.822222 | 0.333333 | 0.488889 |
| 1936 | 105 | 45 | 39 | 0.866667 | 0.333333 | 0.533333 |

Mean accuracy: 0.859259. Descriptive range: 0.822222–0.888889. Mean baseline accuracy: 0.333333. Mean difference: 0.525926. Each value comes from the linked executed record; every prediction and split membership is preserved.

## Discussion

The classifier exceeded the deliberately weak balanced-class majority baseline on the declared splits. This supports the limited recorded comparison, not universal superiority. Alternative explanations and extensions include split sensitivity, data-version differences, feature selection, and stronger baselines. Testing any extension requires a new explicit plan; inspecting test results must not retroactively redefine the original protocol.

## Limitations

Same small historical dataset across splits; results do not establish broad superiority. Repeated holdouts overlap and are not independent replication; min/max are descriptive, not a confidence interval. Species-balanced sampling makes the majority baseline weak; stronger alternative classifiers need separate predeclared comparisons. Dataset version and row identity matter. No new data were collected. The candidate splits use the same historical data, and reported descriptive means do not quantify uncertainty for a new population. The dataset is small and not a validation of this application’s teaching effectiveness. No human expert review or journal acceptance is claimed.

## Contributions

The shipped example specifies a protocol, implements a transparent baseline comparison, records execution provenance and supplies an export that can be rerun. It contributes an instructional demonstration, not a new scientific method. Reader work and assessments are intentionally left uncompleted.

## Disclosures

This example manuscript and instructional material were authored with AI assistance during application development. The numerical results are outputs of the bundled Python implementation, not generated model guesses. No learner competence was assessed and no real-model research run or publication submission occurred. Review scientific claims and the target venue’s current policies before adapting the text.
