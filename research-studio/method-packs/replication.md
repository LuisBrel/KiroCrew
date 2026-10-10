# Reproduction and replication: investigate agreement and discrepancy

## Name the target precisely

State which result you aim to reproduce or replicate. Terms vary between fields, so define your usage. An exact computational reproduction reruns the stated code and inputs. A robustness check varies justified assumptions or settings. An independent replication uses meaningfully new evidence under a design suited to the target claim. Merely choosing another random seed on the same dataset is not automatically independent replication.

Choose a result important enough to examine but small enough to understand. Identify the relevant source passage, figure or table, metric, population/data and conditions. Write what agreement would look like, including acceptable numerical tolerance and expected sources of variation. Do not decide the tolerance after seeing the discrepancy.

## Recover the original procedure

Collect authorized code, dataset versions, dependency information, parameters, seeds and analysis decisions. Preserve hashes or immutable identifiers. Document unavailable material and ambiguous details. A package that imports successfully may still differ in default settings or numerical libraries. Check hidden preprocessing, exclusions, split assignment, stopping conditions and metric definitions.

Before running an unfamiliar repository, inspect its license, dependencies, install hooks, network behavior and execution instructions. Do not let a research agent install arbitrary software or execute downloaded code with host credentials. Use an appropriately isolated environment and explicit budgets. If essential details are missing, record a capability or clarification request rather than filling gaps silently.

## Begin with a small check

Recreate a simple intermediate quantity by hand or independent code. Check sample counts, units, missing-value treatment and the split boundary. Then run the declared target configuration and save the actual output, code and environment. Keep execution failure separate from a scientific disagreement: a missing dependency is not evidence against the original result.

If the run differs, first classify the discrepancy. It may reflect different data bytes, a software version, randomness, numerical precision, a transcription error, a misunderstood metric or a substantive methodological issue. Change one plausible factor at a time where possible. Preserve each attempted explanation and its outcome. Do not discard failed reproductions from the report.

## Worked example: inspect a denominator

Suppose a paper reports 42 correct predictions among 45 test cases. The accuracy is 42/45 = 0.9333… . Your script divides by all 150 rows and reports 0.28. The first disagreement is the denominator, not the model. Correct the definition, rerun, and retain a note explaining why the previous output was invalid.

For the bundled Iris study, exported worker code, input JSON, dataset bytes and expected output travel together. The explicit reproduction command checks their hashes and reruns the fixed program. Matching output establishes internal reproducibility under the recorded configuration. It does not establish a new discovery, external validity or the superiority of the method over strong alternative baselines.

## Design the next check

After an exact reproduction, select a meaningful robustness analysis or independent replication. Predeclare its objective, independent unit, sample selection, primary outcome and analysis where applicable. Explain which part of the original claim it tests. A different dataset may improve external relevance but introduce another population, labeling procedure or measurement scale; interpret disagreement in that light.

When multiple checks are performed, report the complete declared set, including null and unfavorable outcomes. Repeated holdouts on overlapping data are dependent. Do not construct a confidence interval treating every run as an independent new study. Avoid searching many settings and reporting only the one that supports your preferred interpretation.

## Teach, review and report

The learner should reconstruct one metric, explain the original design, identify a missing implementation detail, and propose a discriminating diagnostic before the agent runs a large investigation. After feedback, use another case with a different failure mode, such as train/test leakage or a version mismatch. Assessment should test diagnosis and reasoning, not memorization of the first fix.

Report the target claim, retrieved materials, exact differences from the original, environment, execution records, agreement criterion, observed discrepancies, diagnostic attempts, and bounded conclusions. A failure to reproduce can be informative without implying misconduct; a successful reproduction does not prove every original inference. Keep interpretation proportionate to the evidence and seek external domain review for substantive challenges.

The final package includes reproducible instructions, permitted data/code or acquisition references, a discrepancy log, complete results and a manuscript explaining what was and was not checked. Unavailable resources and unresolved ambiguities are legitimate outcomes, not gaps to conceal with generated prose.

Reading: https://book.the-turing-way.org/ ; local `examples/iris-study/` and `tools/reproduce.py`; appropriate original study and repository documentation.
