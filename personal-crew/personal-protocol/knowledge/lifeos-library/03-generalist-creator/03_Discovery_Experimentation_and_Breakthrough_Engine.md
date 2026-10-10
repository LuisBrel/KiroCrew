---
title: "Discovery, Experimentation, and Breakthrough Engine"
subtitle: "A rigorous workflow for questions, hypotheses, experiments, prototypes, validation, and responsible original work"
author: "LifeOS Research Library"
date: "August 2026"
lang: en-GB
papersize: a4
geometry: margin=0.72in
fontsize: 10pt
mainfont: "Lato"
sansfont: "Lato"
monofont: "DejaVu Sans Mono"
colorlinks: true
linkcolor: NavyBlue
urlcolor: RoyalBlue
toc: true
toc-depth: 3
numbersections: false
header-includes:
  - | 
    \usepackage{microtype}
    \usepackage{booktabs}
    \usepackage{longtable}
    \usepackage{array}
    \usepackage{enumitem}
    \setlist{nosep}
    \usepackage{fancyhdr}
    \pagestyle{fancy}
    \fancyhf{}
    \fancyhead[L]{LifeOS Research Library}
    \fancyhead[R]{\leftmark}
    \fancyfoot[C]{\thepage}
    \setlength{\headheight}{14pt}
    \usepackage[most]{tcolorbox}
    \newtcolorbox{principlebox}{colback=blue!3!white,colframe=blue!35!black,boxrule=0.5pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
    \newtcolorbox{warningbox}{colback=red!3!white,colframe=red!35!black,boxrule=0.5pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
    \newtcolorbox{practicebox}{colback=green!3!white,colframe=green!35!black,boxrule=0.5pt,arc=2pt,left=6pt,right=6pt,top=5pt,bottom=5pt}
---

# Executive summary

Knowledge becomes creative capability only when it enters a cycle of observation, questioning, modelling, testing, building, criticism, and revision. The engine in this document is designed to increase the probability of useful discoveries and inventions without promising a “breakthrough on demand.”

The core cycle is:

> **Observe -> map the frontier -> select a problem -> form competing explanations -> derive predictions -> run the cheapest informative test -> analyse uncertainty -> replicate -> build -> validate -> communicate -> update**

A breakthrough is usually recognised retrospectively after a result changes a field, survives criticism, enables new capability, or is adopted. It cannot be established by personal excitement alone.

# 1. Definitions

## Discovery

Establishing a previously unknown or insufficiently understood phenomenon, relationship, mechanism, property, pattern, cause, or explanation.

## Invention

Creating a novel or meaningfully improved artefact, process, method, composition, algorithm, instrument, or system.

## Experiment

A structured investigation intended to discriminate between explanations, estimate effects, characterise a system, optimise a design, or explore an unknown region.

## Prototype

A preliminary implementation used to test feasibility, performance, usability, risk, or assumptions.

## Innovation

A new or improved solution that is implemented and creates practical or social value. Adoption, institutions, cost, regulation, maintenance, and distribution are part of innovation.

## Breakthrough

An unusually consequential advance in explanation or capability. It normally depends on validation, replication, further development, or adoption by others.

# 2. The Breakthrough Ladder

## Level 1 - Understand

- master vocabulary and foundational models;
- solve representative problems;
- identify standard methods and evidence;
- explain common failure modes.

## Level 2 - Reproduce

Repeat a known result, analysis, algorithm, simulation, or safe experiment. Reproduction reveals missing procedural knowledge.

## Level 3 - Vary

Change one meaningful variable: parameter, material, dataset, scale, boundary condition, environment, or user group.

## Level 4 - Compare

Evaluate alternatives under common criteria and conditions.

## Level 5 - Explain anomalies

Investigate observations that survive checks for coding error, contamination, drift, confounding, data leakage, selection, and multiple testing.

## Level 6 - Model and predict

Create an explanation that makes a new, checkable prediction.

## Level 7 - Combine fields

Transfer a method or mechanism through a defensible structural mapping.

## Level 8 - Create a method or system

Develop a new instrument, algorithm, procedure, representation, material, architecture, or workflow.

## Level 9 - Validate

Test on new data, settings, operators, instruments, populations, and implementations.

## Level 10 - Generalise and scale

Define operating range, reliability, cost, safety, maintainability, and real-world consequences.

# 3. Discovery territory and frontier map

Choose a territory narrow enough to investigate.

Weak: `AI in education`.

Better: `feedback systems for detecting the first incorrect algebraic step`.

Operational: `Can a tutoring model identify the first invalid transformation and generate feedback that improves transfer to structurally different problems?`

## Frontier map sections

1. **Established knowledge:** strong consensus and standard models.
2. **Active approaches:** current techniques and institutions.
3. **Measurements:** how outcomes are observed and their limitations.
4. **Disagreements:** credible competing views.
5. **Anomalies:** robust results not explained adequately.
6. **Bottlenecks:** cost, data, tools, theory, access, regulation, or coordination.
7. **Failed approaches:** what has been tried and why it failed.
8. **Enabling changes:** new instruments, algorithms, datasets, materials, or policies.
9. **Adjacent fields:** structurally relevant methods elsewhere.
10. **Open questions:** exact unknowns.

# 4. Problem portfolio

Maintain several candidate problems to avoid attachment to the first idea.

Score 1-5:

| Criterion | Question |
|---|---|
| Importance | Would progress matter? |
| Tractability | Can a meaningful test be run now? |
| Neglectedness | Is it underexplored relative to value? |
| Information value | Would the result change beliefs or decisions? |
| Learning value | Does it build reusable capability? |
| Personal fit | Do interest and strengths support persistence? |
| Access | Are tools, data, people, and permissions available? |
| Testability | Can claims be checked? |
| Cost/time | Is a useful version feasible? |
| Originality potential | Is there a credible gap? |
| Failure value | Would a negative result teach something? |
| Ethics/safety | Can it be investigated responsibly? |

High importance with low current tractability can remain in the portfolio while capabilities grow.

# 5. From curiosity to researchable question

A researchable question specifies:

- system or population;
- condition/intervention;
- comparison;
- outcome;
- measurement;
- time;
- boundary.

Weak: “Does technology help learning?”

Stronger: “Under equal practice time, does first-error feedback improve delayed transfer compared with correct-answer feedback among novice algebra learners?”

For engineering:

“Can a system deliver first-error feedback with sufficient accuracy, latency, privacy, and cost for interactive use?”

# 6. Current-model document

Before proposing novelty, write:

1. What happens?
2. What is the accepted explanation?
3. Which assumptions are required?
4. What evidence supports it?
5. What evidence conflicts?
6. Where does prediction fail?
7. What would a better model need to explain?
8. What terminology and prior art already exist?

# 7. Hypothesis generation

Generate more than one explanation.

Minimum set:

- three plausible mechanisms;
- one ordinary/no-effect explanation;
- one measurement-error explanation;
- one confounding/selection explanation;
- one unconventional but mechanistically defensible explanation.

For design, produce at least five concept architectures based on different principles.

## Useful generation methods

- decomposition;
- inversion;
- morphological analysis;
- analogical transfer;
- constraint removal/addition;
- scale change;
- component substitution;
- automation;
- modularisation;
- changing sensing, processing, or actuation location;
- biological or historical comparison where structure is real;
- TRIZ principles as prompts, not automatic solutions;
- SCAMPER for variations;
- design heuristics;
- random stimulus for divergence, followed by rigorous evaluation.

# 8. Discriminating predictions

For every hypothesis:

> If this explanation is correct, what should occur that is less likely under alternatives?

| Hypothesis | Prediction | Alternative prediction | Distinguishing measurement |
|---|---|---|---|
| H1 | Effect rises with A | No relationship | Measure X across A levels |
| H2 | Effect appears after delay | Immediate or absent | Time-series measurement |
| H3 | Measurement artefact | Effect disappears with blinded method | Independent assessment |

A strong experiment changes relative confidence among hypotheses. A weak experiment collects interesting data without discrimination.

# 9. Cheapest informative test

Start with the least expensive test that could materially change the project:

- literature or prior-art search;
- dimensional calculation;
- simulation;
- expert review;
- component test;
- paper prototype;
- small usability session;
- open-data reanalysis;
- sensitivity analysis;
- safe bench experiment.

Use the DARPA Heilmeier questions:

1. What are you trying to do?
2. How is it done now, and what are the limits?
3. What is new, and why might it succeed?
4. Who benefits?
5. What are the risks?
6. What will it cost?
7. How long will it take?
8. What tests show success?

Official reference: <https://www.darpa.mil/about/heilmeier-catechism>

# 10. Experimental design checklist

Before data collection, specify:

- question;
- primary and competing hypotheses;
- independent variables;
- dependent variables;
- controlled variables;
- confounders;
- primary outcome;
- secondary outcomes;
- measurement and calibration;
- control conditions;
- sample/trial unit;
- sample or trial count rationale;
- randomisation;
- blinding where possible;
- blocking;
- inclusion/exclusion criteria;
- missing-data handling;
- stopping rule;
- analysis plan;
- success/failure thresholds;
- safety limits;
- data format and backup;
- replication plan.

The NIST/SEMATECH Engineering Statistics Handbook is an authoritative practical reference: <https://www.nist.gov/programs-projects/nistsematech-engineering-statistics-handbook>

# 11. Controls, replication, and measurement

## Controls

- negative control;
- positive control;
- baseline;
- placebo/sham where ethical;
- reference implementation;
- calibration standard.

## Replication

Technical repetitions estimate procedural or measurement variation. Independent biological, participant, device, site, batch, or dataset units support broader inference. Repeated readings of one unit are not automatically independent samples.

## Randomisation

Randomisation helps prevent systematic assignment differences from being confused with the effect.

## Blinding

When possible, conceal condition from allocation, measurement, or analysis roles to reduce expectation and selection effects.

## Blocking

Group by known nuisance factors such as day, operator, batch, starting ability, site, or material lot.

## Measurement system

Record:

- accuracy;
- precision;
- resolution;
- calibration;
- drift;
- detection limits;
- environmental sensitivity;
- operator effects;
- missingness;
- data transformations.

# 12. Exploratory versus confirmatory work

## Exploratory

Used to generate hypotheses, inspect patterns, estimate variability, develop instruments, and identify promising variables.

## Confirmatory

Used to test specified predictions with predetermined outcomes, exclusions, stopping rules, and analysis.

Preregistration records a plan before results are known. It does not forbid exploration; it labels it accurately. Registered Reports evaluate the question and method before data collection and can reduce publication bias.

- Center for Open Science preregistration: <https://www.cos.io/initiatives/prereg>
- Open Science Framework: <https://osf.io/>

# 13. Research notebook

For every session record:

- date/time;
- objective;
- question;
- materials/data/software versions;
- procedure and parameters;
- deviations;
- raw observations;
- errors and failures;
- analysis;
- interpretation;
- alternatives;
- confidence;
- next experiment;
- files, images, diagrams, and version identifiers.

Label statements:

- observation;
- measurement;
- inference;
- hypothesis;
- speculation;
- decision;
- open question.

Never rewrite earlier expectations after seeing the result.

# 14. Anomaly Ledger

For every unexpected result:

1. What was expected?
2. What occurred?
3. How large is the discrepancy?
4. Could it be error, drift, contamination, code, leakage, selection, or chance?
5. Has it recurred?
6. Does it contradict the formal model or only intuition?
7. What alternatives exist?
8. What test discriminates them?
9. Has similar evidence been reported?
10. What is the cheapest replication?

# 15. Cross-domain discovery protocol

Map:

- components;
- flows;
- constraints;
- feedback;
- failure modes;
- optimisation targets;
- information pathways;
- bottlenecks;
- time delays;
- relevant equations.

Then state:

- what corresponds;
- what does not;
- what prediction or design change follows;
- what would falsify the analogy.

Reject merely metaphorical borrowing of `quantum`, `entropy`, `evolution`, `network`, or `complexity` where the technical structure is absent.

# 16. Invention pipeline

## 1. Need finding

Observe workarounds, errors, waste, danger, delay, exclusion, and unmet needs.

## 2. Problem specification

Define user, environment, function, performance, cost, safety, size, power, durability, maintenance, accessibility, and regulation.

## 3. Prior art

Search papers, products, patents, standards, open-source projects, historical designs, and failed attempts.

- USPTO Patent Public Search: <https://ppubs.uspto.gov/pubwebapp/>
- WIPO PATENTSCOPE: <https://patentscope.wipo.int/>

A patent search is not a legal freedom-to-operate opinion. Consult qualified professionals for consequential IP decisions.

## 4. Requirements

Replace adjectives with measurable criteria.

Weak: “easy to use.”

Measurable: “A first-time user completes the primary task within three minutes without assistance or critical error.”

## 5. Concepts and trade study

Compare performance, cost, risk, complexity, reliability, manufacturability, maintainability, safety, accessibility, and environmental effects.

## 6. Proof of concept

Test the most uncertain principle in isolation.

## 7. Prototype

Integrate required functions at the lowest useful fidelity.

## 8. Verification

Did the design meet specified requirements?

## 9. Validation

Does it solve the intended problem in the real context?

## 10. Reliability and misuse testing

Test boundary conditions, repetition, degraded inputs, component failure, environmental variation, foreseeable misuse, and recovery.

## 11. Documentation

Include design files, code, bill of materials, procedure, test data, limitations, safety, maintenance, and version history.

NASA's Systems Engineering Handbook provides a rigorous lifecycle reference: <https://www.nasa.gov/reference/systems-engineering-handbook/>

# 17. Creativity laboratory

## Daily - 10 minutes

- record three observations or frictions;
- write one “why?” and one “what would have to be true?”;
- generate three variants of one idea;
- identify one assumption.

## Weekly - 60 minutes

1. choose one problem;
2. select two distant fields;
3. create structural maps;
4. generate ten concepts;
5. eliminate unsafe or impossible options;
6. rank by information value;
7. design one cheap test.

## Monthly

Produce one artefact: a prototype, reanalysis, technical explanation, simulation, instrument, design study, or replication report.

# 18. Collaboration model

## Discovery cell

Two to four people who share incomplete ideas, challenge assumptions, run small tests, and preserve psychological safety.

## Expert network

Specialists for statistics, domain knowledge, safety, regulation, instruments, methods, and independent critique.

## Development team

Larger coordination for engineering, manufacture, deployment, data, regulation, operations, and maintenance.

Research by Wu, Wang, and Evans suggests smaller teams more often produce disruptive work while larger teams more often develop established directions. This is a statistical pattern, not a command to work alone. DOI: <https://doi.org/10.1038/s41586-019-0941-9>

# 19. Ninety-day Discovery Practicum

## Days 1-14 - reproduce

- select safe accessible work;
- map sources and procedure;
- reproduce result;
- compare discrepancies;
- document environment and versions.

## Days 15-30 - vary

- change one meaningful variable;
- state prediction first;
- define measurement and threshold;
- control confounders;
- analyse result.

## Days 31-45 - map frontier

Read one textbook chapter, one review, five influential works, five recent works, relevant patents/technical reports, and one credible contradictory source.

Produce concept map, contradiction log, methods matrix, and problem portfolio.

## Days 46-60 - hypotheses

Generate five mechanisms or concepts, predictions, safety review, and pilot protocol.

## Days 61-75 - pilot

Test procedure, measurement reliability, variability, feasibility, and assumptions. Do not present pilot estimates as definitive.

## Days 76-90 - confirm and communicate

Improve design, run a confirmatory test, attempt replication, assess robustness, write a report, seek expert criticism, and specify the next experiment.

# 20. Weekly Discovery Laboratory

For eight hours:

| Activity | Time |
|---|---:|
| Frontier reading/citation tracing | 90 min |
| Foundation study | 90 min |
| Question/anomaly review | 45 min |
| Experiment/prototype design | 60 min |
| Building/data collection | 150 min |
| Analysis/visualisation | 60 min |
| Notebook/synthesis | 45 min |
| Expert feedback | 30 min |

Minimum viable week:

- 20 minutes active-question review;
- 20 minutes retrieval;
- 30 minutes preparing/running one test;
- 20 minutes documenting;
- 10 minutes defining next action.

# 21. Breakthrough portfolio

A practical initial allocation:

- 60 percent foundation and reproduction;
- 25 percent adjacent development;
- 15 percent exploratory high-uncertainty work.

This is a heuristic. Adjust as competence and resources grow.

# 22. Failure and stopping rules

## Failed experiment

1. Preserve raw data and procedure.
2. Check implementation and measurement.
3. compare expected and actual variability.
4. determine whether the hypothesis, method, or power failed.
5. write a postmortem.
6. choose replicate, redesign, pivot, or stop.

## Negative result

A negative result can constrain models if the test was sensitive, well executed, and appropriately analysed. “No statistical significance” is not automatically evidence of no effect.

## Stopping criteria

Stop or pivot when:

- safety cannot be assured;
- required evidence is inaccessible;
- expected value is persistently low;
- the question is already answered;
- repeated failures reveal a false premise;
- costs exceed agreed limits;
- another problem offers greater value;
- continuing is driven mainly by sunk cost or identity.

# 23. Safety and ethics

Do not independently conduct:

- medical treatment experiments;
- drug/supplement trials;
- pathogen cultivation or genetic modification;
- hazardous chemical synthesis;
- high-voltage or high-pressure experimentation without training;
- radiation work;
- weapon development;
- unauthorised cybersecurity testing;
- invasive human/animal experiments;
- sensitive-data research without consent and protection.

Consequential work may require ethics review, licences, professional supervision, safety facilities, regulatory approval, data governance, and responsible disclosure.

# 24. Research Project Template

## Project definition

**Title:**  
**Domain:**  
**Problem:**  
**Why it matters:**  
**Who is affected:**  

## Existing knowledge

**Current method:**  
**Limitations:**  
**Strongest evidence:**  
**Conflicting evidence:**  
**Prior art:**  
**Adjacent fields:**  

## Research question

**Exact question:**  
**Primary hypothesis:**  
**Competing hypotheses:**  
**Predictions:**  
**What would change my mind:**  

## Experiment

**Variables:**  
**Controls:**  
**Confounders:**  
**Measurement/calibration:**  
**Sampling/trials:**  
**Randomisation/blinding:**  
**Inclusion/exclusion:**  
**Stopping rule:**  
**Analysis plan:**  
**Replication:**  

## Engineering

**Requirements:**  
**Constraints:**  
**Concepts:**  
**Risks:**  
**Proof-of-concept:**  
**Verification:**  
**Validation:**  

## Ethics and safety

**Potential harm:**  
**Privacy:**  
**Dual use:**  
**Required oversight:**  
**Stop conditions:**  

## Results

**Raw observations:**  
**Analysis:**  
**Uncertainty:**  
**Unexpected results:**  
**Alternative explanations:**  
**Limitations:**  
**Confidence:**  

## Next action

**Replicate / revise / abandon / scale / seek expert help:**  
**New questions:**  

# 25. Central rules

> Learn before claiming.  
> Reproduce before modifying.  
> Measure before optimising.  
> Compare before concluding.  
> Predict before observing.  
> Test alternatives rather than defending favourites.  
> Replicate before announcing.  
> Document failures as carefully as successes.  
> Connect fields structurally, not metaphorically.  
> Build what can be tested.  
> Let reality decide.

# Authoritative references

- Stanford Encyclopedia of Philosophy, “Scientific Discovery”: <https://plato.stanford.edu/entries/scientific-discovery/>
- Stanford Encyclopedia of Philosophy, “Experiment in Physics”: <https://plato.stanford.edu/entries/physics-experiment/>
- NIST/SEMATECH Engineering Statistics Handbook: <https://www.itl.nist.gov/div898/handbook/>
- NIH Rigor and Reproducibility modules: <https://www.nigms.nih.gov/training/Pages/clearinghouse-for-training-modules-to-enhance-data-reproducibility>
- National Academies, *Reproducibility and Replicability in Science*: <https://nap.nationalacademies.org/catalog/25303/reproducibility-and-replicability-in-science>
- Center for Open Science: <https://www.cos.io/>
- NASA Systems Engineering Handbook: <https://www.nasa.gov/reference/systems-engineering-handbook/>
- Uzzi et al. (2013): <https://doi.org/10.1126/science.1240474>
