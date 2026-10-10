---
title: "Learning, Research, and Knowledge Operating System"
subtitle: "Exact protocols for learning, memory, reading, sources, notes, AI, and remaining informed"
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

# 1. The learning loop

The core loop is:

> **Question -> prior retrieval -> focused input -> generation/application -> feedback -> correction -> spaced retrieval -> project use**

Passive exposure can create familiarity without usable knowledge. A person has learned something when they can retrieve it, explain it, discriminate it from similar concepts, apply it to representative problems, and adapt it in a new context.

# 2. Evidence-based learning principles

## Retrieval practice

Attempt to recall before reviewing. Retrieval strengthens access and exposes gaps.

Protocol:

1. Close the source.
2. Write or say everything remembered.
3. Answer specific questions.
4. Check against the source.
5. correct in a different colour or section.
6. retrieve again later.

## Spacing

Distribute reviews over increasing intervals. The ideal interval depends on desired retention, difficulty, and prior knowledge.

Practical default:

- same day brief recall;
- 1 day;
- 3 days;
- 7 days;
- 14 days;
- 30 days;
- 60-90 days;
- then project- or exam-dependent maintenance.

Do not review automatically when recall is effortless; increase interval or demand application.

## Interleaving

Mix related problem types so that you must identify the method rather than repeat it mechanically. Interleaving is especially useful when discrimination between categories or procedures matters. It can feel worse during practice while improving later selection.

## Elaboration and self-explanation

Ask why a step follows, what assumptions it uses, how it relates to known material, and where it fails. Novices should compare explanations with worked examples to avoid elaborating misconceptions.

## Generation

Attempt an answer, prediction, diagram, or solution before receiving the complete explanation. Keep the attempt low-stakes and correct it promptly.

## Worked examples

For novices, studying well-designed worked examples reduces unnecessary cognitive load. Use faded examples: full solution -> missing final steps -> missing intermediate steps -> independent problem.

## Feedback

Good feedback is timely enough to correct, specific enough to act on, and connected to a retry. Merely receiving a score is weak feedback.

## Deliberate practice

Use tasks just beyond current reliable performance, immediate information about error, repeated correction, and expert models. Outside mature domains, feedback may be delayed or ambiguous; combine practice with projects and reality testing.

# 3. Four kinds of knowledge

| Type | Examples | Best learning methods |
|---|---|---|
| Factual | terms, dates, formulas | retrieval, spacing, mnemonics where useful |
| Conceptual | mechanisms, relationships, theories | explanation, examples, comparisons, concept maps |
| Procedural | solving, programming, instrument use | worked examples, guided practice, feedback, variation |
| Perceptual | recognising patterns, defects, signals | many labelled examples, contrast, expert feedback |

A complete curriculum deliberately trains all four.

# 4. Textbook protocol

## Before reading

1. Read contents, objectives, headings, summary, and key figures.
2. Write 3-7 questions.
3. retrieve what you already know.
4. identify prerequisites.

## During reading

1. Read one logical section.
2. explain each definition in your own words.
3. reproduce derivations or examples on paper.
4. predict the next step.
5. mark unresolved points, not every sentence.

## After reading

1. Close the book.
2. produce a one-page structure from memory.
3. solve representative exercises.
4. compare with the source.
5. create a small set of retrieval prompts.
6. schedule review.
7. use the concept in a project or explanation.

# 5. Academic paper protocol

## Pass 1 - orientation (5-15 minutes)

- title, abstract, figures, tables, headings, conclusion;
- research question;
- study type;
- claimed contribution;
- whether it deserves deeper reading.

## Pass 2 - method and argument

- population/data/materials;
- comparison and controls;
- measurement;
- sample size and uncertainty;
- analysis;
- assumptions;
- conflicts and funding;
- limitations.

## Pass 3 - reconstruction

- write the argument without looking;
- inspect supplementary material/code/data;
- trace central citations;
- find replications, critiques, corrections, or retractions;
- decide how much the paper should change your belief.

## Paper note fields

Claim; question; design; data; result; uncertainty; mechanism; assumptions; limitations; relation to other work; confidence; action.

# 6. Lecture and video protocol

1. Preview objectives and vocabulary.
2. Watch 10-20 minutes without transcribing every sentence.
3. Pause and retrieve the structure.
4. solve or predict before demonstrations.
5. create questions, not a transcript.
6. complete an exercise or explain the content without the video.

Increase playback speed only when comprehension and retrieval remain strong. Slow down for derivations, dense arguments, unfamiliar accents, or demonstrations.

# 7. Technical documentation protocol

1. Define the task.
2. locate the official version-specific documentation.
3. read the conceptual overview.
4. run the smallest documented example.
5. change one parameter.
6. induce a safe error and interpret the message.
7. write a minimal reusable example with version and dependencies.
8. test it later without copying.

# 8. Practical/manual skill protocol

1. Obtain safety instruction and appropriate supervision.
2. observe an expert or verified demonstration.
3. name tools, materials, hazards, and quality criteria.
4. practise components slowly.
5. receive immediate correction.
6. repeat under varied but safe conditions.
7. maintain tools and document procedure.
8. stop at competence boundaries.

# 9. Memory system

## What belongs in spaced repetition

Good candidates:

- high-value facts repeatedly needed;
- definitions and distinctions;
- formulas plus conditions;
- vocabulary;
- diagnostic patterns;
- short procedures;
- source-to-claim associations.

Poor candidates:

- long paragraphs;
- material never used;
- every highlighted sentence;
- questions without enough context;
- complex judgment better trained by cases;
- facts easily looked up and not needed for reasoning.

## Good prompt design

- one main retrieval target;
- enough context to avoid ambiguity;
- answer shorter than the question's purpose;
- include examples or contrasts;
- use images/diagrams where perceptual recognition matters;
- revise cards that repeatedly fail for wording rather than knowledge.

## Knowledge lattice

For each important concept, connect:

- definition;
- mechanism;
- example;
- counterexample;
- measurement;
- equations or structure;
- assumptions;
- failure modes;
- related concepts;
- project use.

This prevents an isolated-card collection.

## Mnemonics and memory palaces

Useful for ordered or arbitrary information, especially when rapid recall matters. Limits:

- construction and maintenance cost;
- weak understanding if used alone;
- interference with too many palaces;
- no automatic transfer to reasoning.

# 10. Research and information literacy

## Search ladder

1. Define terms and synonyms.
2. begin with a recent textbook or review.
3. search scholarly databases.
4. follow cited foundational work backward.
5. follow citing papers forward.
6. search for replication, critique, correction, and retraction.
7. inspect methods, data, code, patents, standards, and government datasets.
8. consult a librarian or expert.

## Databases

- Google Scholar: broad citation search.
- Semantic Scholar: discovery and citation context.
- PubMed: biomedical literature.
- Crossref: DOI and bibliographic verification.
- arXiv/SSRN: preprints; not peer review.
- Web of Science/Scopus where institutionally available.
- OpenAlex for open bibliographic data.
- USPTO/WIPO/Espacenet for patents.
- government statistical offices and standards organisations.
- Retraction Watch Database for retraction checks.

## Source hierarchy

Use the source closest to the claim:

- original law for legal text;
- official statistics for counts;
- methods paper/data for scientific findings;
- systematic review for broad intervention estimates;
- museum/archive for object history;
- local cultural sources for etiquette.

## Mini literature review

1. Specify question and inclusion boundaries.
2. record search strings, databases, and date.
3. screen titles/abstracts.
4. record inclusion/exclusion reasons.
5. extract design, sample, measures, results, and limitations.
6. compare studies in a synthesis matrix.
7. assess bias and heterogeneity.
8. distinguish consensus, disagreement, and absence of evidence.
9. write a conclusion proportional to evidence.
10. publish/update the search record.

# 11. Personal knowledge management

## Principle

PKM exists to support retrieval and projects. It is not an identity or a substitute for thinking.

## Minimal workflow

1. **Capture:** questions, sources, observations, decisions.
2. **Process:** decide relevance and write in your own words.
3. **Connect:** link to concepts, problems, and projects.
4. **Retrieve:** find and recall when needed.
5. **Use:** create an output, decision, experiment, or explanation.
6. **Archive/delete:** remove low-value material.

## Note types

- source note;
- concept note;
- bridge note;
- question note;
- project note;
- experiment note;
- decision note;
- evergreen explanation.

## Tool options

- Zotero for references and PDFs.
- Obsidian, Logseq, Notion, plain Markdown, or a wiki for connected notes.
- Anki for selected retrieval prompts.
- Git for versioned technical work.
- Simple folders when complexity is low.

Choose based on exportability, search, backup, privacy, and friction. Do not repeatedly migrate systems without a project need.

# 12. Staying informed without drowning

## Push versus pull

- **Push:** alerts, newsletters, feeds. Good for awareness; high distraction risk.
- **Pull:** search when a decision or project requires information. Better for depth.

## Daily scan - 15 to 30 minutes

- one reputable international/national news source;
- one local source;
- headlines from primary institutions relevant to active projects;
- no obligation to open every story;
- save no more than three items for weekly review.

## Weekly update - 60 to 120 minutes

1. Review saved items.
2. Trace important claims to primary sources.
3. update active-domain notes.
4. compare viewpoints.
5. remove feeds that produce outrage without decisions.
6. write a 200-word “what changed?” memo.

## Monthly deep update

- one review article or major report;
- one dataset or primary-source check;
- one expert lecture;
- update the frontier map;
- record what remains uncertain.

## Quarterly source audit

Assess:

- geographic diversity;
- political/ideological diversity;
- primary-source proportion;
- corrections policy;
- expertise;
- financial incentives;
- duplication;
- time consumed;
- decisions improved.

# 13. AI as cognitive extension

## Good uses

- generate practice questions;
- explain at multiple levels;
- critique drafts;
- translate provisionally;
- write code prototypes;
- compare models;
- brainstorm hypotheses;
- create simulations;
- organise a research plan;
- identify missing checks.

## Risks

- fabricated citations;
- confident factual errors;
- outdated knowledge;
- automation bias;
- privacy leakage;
- insecure code;
- superficial understanding;
- dependency and skill atrophy;
- homogenised ideas.

## AI verification protocol

1. State the task and acceptable uncertainty.
2. Ask for assumptions and source types.
3. verify consequential facts with primary sources.
4. open every citation; confirm it supports the claim.
5. run code in a safe environment and test edge cases.
6. compare with an independent method or model.
7. protect confidential, personal, and proprietary data.
8. write your own final explanation.
9. record where AI contributed when disclosure matters.
10. retain manual competence for critical steps.

# 14. Daily operating system

## 60-minute minimum learning block

- 10 min: retrieval from prior work.
- 20 min: focused input or worked example.
- 20 min: problems, application, or explanation.
- 10 min: correction and next review.

## 90-minute research block

- 10 min: define question and existing belief.
- 25 min: source search/read.
- 25 min: extract evidence and method.
- 20 min: synthesis or calculation.
- 10 min: write conclusion, uncertainty, next source.

## Weekly synthesis session

1. retrieve the week's main concepts.
2. select two apparently separate ideas.
3. map structural correspondence and differences.
4. identify a testable implication.
5. create a bridge note.
6. link it to an active project or problem portfolio.

# 15. Measurement

Avoid vanity metrics such as books purchased, videos watched, or notes accumulated.

Track:

- delayed retrieval accuracy;
- representative problems solved;
- transfer to new problems;
- sources evaluated;
- explanations produced;
- projects advanced;
- errors corrected;
- questions refined;
- decisions improved;
- time from need to reliable information.

# Selected sources

- Dunlosky et al. (2013): <https://doi.org/10.1177/1529100612453266>
- Karpicke and Roediger (2008): <https://doi.org/10.1126/science.1152408>
- Cepeda et al. (2006): <https://doi.org/10.1037/0033-2909.132.3.354>
- Firth et al. (2021), interleaving systematic review: <https://doi.org/10.1002/rev3.3266>
- Rayner et al. (2016): <https://doi.org/10.1177/1529100615623267>
- Pashler et al. (2008): <https://doi.org/10.1111/j.1539-6053.2009.01038.x>
- Simons et al. (2016): <https://doi.org/10.1177/1529100616661983>
- Melby-Lervag et al. (2016): <https://doi.org/10.1177/1745691616635612>
