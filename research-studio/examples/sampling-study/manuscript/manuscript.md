# A reproducible synthetic example of sample size and uncertainty

## Abstract

We used an original fixed Python simulation to compare variability of standard-normal sample means for sample sizes 25 and 100. Across 500 repetitions per size, using seed 2026, the observed ratio was 0.480388. This is an educational computational example, not an original empirical claim about a real population.

## Methods

Let X_1,...,X_n be independent draws with variance sigma^2=1. Their mean is Xbar=(X_1+...+X_n)/n. Independence gives Var(X_1+...+X_n)=n sigma^2, so Var(Xbar)=n sigma^2/n^2=sigma^2/n, and SD(Xbar)=sigma/sqrt(n). Comparing n=100 with n=25 predicts sqrt(25/100)=0.5. For each sample size the code generated R=500 means. Their spread was measured with sample SD, using the R-1 denominator. The stopping rule and seed were fixed before execution. Code, inputs, all means and environment are included.

## Results

The recorded sample SD for n=25 was 0.20729733; for n=100 it was 0.09958318. The ratio was 0.48038813, versus the theoretical 0.50000000. These numbers are read from the executed result, not supplied by a model.

## Limitations

This is one seeded finite simulation using Python random.Random.gauss and statistics.stdev. The observed Monte Carlo ratio need not equal the theoretical value exactly. Equality is not an acceptance criterion and no significance test was performed. Different interpreter implementations can affect reproducibility. No human-participant data, novel scientific contribution or tutor-learning effect is established.

## Disclosures

This worked example and text were prepared as part of the Research Studio software demonstration. The calculation was actually executed. The material is synthetic and must not be counted as the app user's independent work or submitted as a novel empirical paper without an appropriate substantive contribution and review.
