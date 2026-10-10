---
title: "Generalist-Creator Resource and Curriculum Directory"
subtitle: "Books, papers, courses, official channels, databases, software, and a recommended learning order"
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

# How to use this directory

Choose resources according to prerequisites and active projects. A resource is completed only when it produces retrieval, exercises, a model, an explanation, or a project output.

Evidence labels:

- **A:** peer-reviewed synthesis, primary scientific/government source, established textbook.
- **B:** university course, standards institution, scholarly monograph, authoritative educational source.
- **C:** strong practitioner method.
- **D:** inspiration/case study.
- **Caution:** useful but contested, oversimplified, commercial, or historically narrow.

# 1. Learning science

## Beginner

### Dunlosky et al. - “Improving Students' Learning” - A

DOI: <https://doi.org/10.1177/1529100612453266>

Learn: relative evidence for practice testing, distributed practice, interleaving, elaboration, rereading, and highlighting.

Use: read summary and sections on practice testing/distributed practice; redesign one study week.

### Make It Stick - Brown, Roediger, McDaniel - B/C

Learn: retrieval, spacing, interleaving, desirable difficulties through accessible examples.

Caution: popular synthesis; use the papers for precise claims.

## Intermediate/advanced

- Karpicke and Roediger (2008), retrieval: <https://doi.org/10.1126/science.1152408>
- Cepeda et al. (2006), spacing meta-analysis: <https://doi.org/10.1037/0033-2909.132.3.354>
- Firth et al. (2021), interleaving review: <https://doi.org/10.1002/rev3.3266>
- Sweller et al. (2019), cognitive load: <https://doi.org/10.1007/s10648-019-09465-5>

# 2. Cognitive myths and limits

- Rayner et al. (2016), reading speed/comprehension: <https://doi.org/10.1177/1529100615623267> - A.
- Pashler et al. (2008), learning styles: <https://doi.org/10.1111/j.1539-6053.2009.01038.x> - A.
- Simons et al. (2016), brain training: <https://doi.org/10.1177/1529100616661983> - A.
- Melby-Lervag et al. (2016), working-memory training: <https://doi.org/10.1177/1745691616635612> - A.
- Macnamara et al. (2014), deliberate practice: <https://doi.org/10.1177/0956797614535810> - A.
- Cowan (2001), working memory: <https://doi.org/10.1017/S0140525X01003922> - A.

Use these before purchasing speed-reading, IQ-hacking, or universal brain-training programmes.

# 3. Mathematics

## Foundations

### Khan Academy - B/C

<https://www.khanacademy.org/>

Use for arithmetic through calculus and statistics. Complete mastery checks and written problems; do not only watch videos.

### OpenStax - B

<https://openstax.org/>

Free peer-reviewed textbooks. Recommended: Prealgebra, Elementary Algebra, College Algebra, Precalculus, Calculus, Introductory Statistics.

### OpenLearn and university preparatory mathematics - B

Use for additional foundations and structured pacing.

## Visual intuition

### 3Blue1Brown - C/B

<https://www.3blue1brown.com/>

Series: Essence of Linear Algebra, Essence of Calculus, probability-related videos.

Use: watch after or alongside exercises. Visual understanding does not replace procedural practice.

## University depth

### MIT OpenCourseWare - B

<https://ocw.mit.edu/>

Recommended sequences:

- 18.01 Single Variable Calculus;
- 18.02 Multivariable Calculus;
- 18.06 Linear Algebra;
- 6.041/18.600 Probability;
- 18.05 Introduction to Probability and Statistics;
- Mathematics for Computer Science.

Prerequisites matter. Begin at the verified level.

### Book of Proof - Richard Hammack - B

Free text for logic and proof: <https://www.people.vcu.edu/~rhammack/BookOfProof/>

# 4. Statistics, causal reasoning, and experimentation

### OpenIntro Statistics - B

<https://www.openintro.org/book/os/>

Use for exercises and applied statistical foundations.

### NIST/SEMATECH Engineering Statistics Handbook - A/B

<https://www.itl.nist.gov/div898/handbook/>

Learn: measurement, exploratory analysis, experiment design, process control, reliability.

### *Statistics for Experimenters* - Box, Hunter, Hunter - A/B

Use while conducting real experiments.

### *Design and Analysis of Experiments* - Douglas Montgomery - A/B

Advanced practical reference after probability/statistics foundations.

### *Causal Inference: The Mixtape* - Scott Cunningham - B

<https://mixtape.scunning.com/>

Use for modern observational causal methods; requires regression foundations.

### NIH Rigor and Reproducibility - A/B

<https://www.nigms.nih.gov/training/Pages/clearinghouse-for-training-modules-to-enhance-data-reproducibility>

Modules on transparency, blinding/randomisation, sample size/outliers/exclusion, technical/biological replicates.

# 5. Programming and computer science

## Beginner

### CS50 - Harvard - B

Official course: <https://cs50.harvard.edu/x/>

Learn: computational thinking, C/Python/SQL/web concepts, problem sets.

### Python official tutorial - B

<https://docs.python.org/3/tutorial/>

Use alongside projects; version-specific official documentation is the authority.

### Automate the Boring Stuff with Python - C

Practical beginner automation. Verify security and privacy before automating accounts or sensitive files.

## Intermediate

### MIT 6.0001 / 6.0002 - B

Use for computation and modelling foundations.

### Algorithms - Princeton/Coursera materials or CLRS - B

CLRS is an advanced reference; begin with implementations and simpler courses.

### The Missing Semester of Your CS Education - MIT - B

<https://missing.csail.mit.edu/>

Learn: shell, editors, version control, debugging, data wrangling, security.

### SQLBolt / official database tutorials - C/B

Use to begin; then study relational modelling, transactions, indexes, and query plans.

## Systems and networking

- *Computer Systems: A Programmer's Perspective* - B.
- *Operating Systems: Three Easy Pieces* - B, free: <https://pages.cs.wisc.edu/~remzi/OSTEP/>
- *Computer Networking: A Top-Down Approach* - B.
- OWASP Top 10 official: <https://owasp.org/www-project-top-ten/> - B.

Cybersecurity practice must be restricted to owned systems, labs, or explicit authorisation.

# 6. AI and machine learning

### NIST AI Risk Management Framework - A/B

<https://www.nist.gov/itl/ai-risk-management-framework>

Learn: governance, mapping, measurement, and management of AI risk.

### Elements of AI - University of Helsinki - B

<https://www.elementsofai.com/>

Conceptual beginner course.

### fast.ai - C/B

<https://www.fast.ai/>

Practical deep learning. Pair with mathematics, evaluation, ethics, and data governance.

### Stanford CS229 / CS231n / NLP courses - B, advanced

Use official lectures/notes with prerequisites in linear algebra, calculus, probability, and programming.

### Papers with Code - C

<https://paperswithcode.com/>

Useful for methods and implementations; benchmark performance does not guarantee robustness or real-world utility.

# 7. Research tools and open science

- Google Scholar: <https://scholar.google.com/> - broad search.
- Semantic Scholar: <https://www.semanticscholar.org/> - discovery and citation context.
- PubMed: <https://pubmed.ncbi.nlm.nih.gov/> - biomedical.
- Crossref Search: <https://search.crossref.org/> - DOI verification.
- OpenAlex: <https://openalex.org/> - open scholarly graph.
- arXiv: <https://arxiv.org/> - preprints; not peer review.
- SSRN: <https://www.ssrn.com/> - working papers/preprints.
- Retraction Watch Database: <https://retractiondatabase.org/>.
- Zotero: <https://www.zotero.org/> - reference management.
- OSF: <https://osf.io/> - project records and preregistration.
- National Academies reproducibility report: <https://nap.nationalacademies.org/catalog/25303/reproducibility-and-replicability-in-science>.

# 8. Science foundations

## Physics

- OpenStax University Physics - B.
- MIT OCW 8.01 and 8.02 - B.
- PhET Interactive Simulations - B: <https://phet.colorado.edu/>.
- Feynman Lectures - B/D, free: <https://www.feynmanlectures.caltech.edu/>. Excellent enrichment; not always the easiest first textbook.

## Chemistry

- OpenStax Chemistry - B.
- MIT OCW introductory chemistry - B.
- Royal Society of Chemistry education resources - B: <https://edu.rsc.org/>.

Do not conduct unsupervised synthesis or experiments involving unknown chemicals, fumes, pressure, fire, or reactive materials.

## Biology

- OpenStax Biology - B.
- MIT OCW 7.01SC - B.
- HHMI BioInteractive - B: <https://www.biointeractive.org/>.
- NIH and NCBI Bookshelf - A/B: <https://www.ncbi.nlm.nih.gov/books/>.

## Earth and climate

- NASA Earth Observatory: <https://earthobservatory.nasa.gov/> - B.
- NOAA Climate: <https://www.climate.gov/> - A/B.
- IPCC reports: <https://www.ipcc.ch/reports/> - A.

## Astronomy

- NASA science: <https://science.nasa.gov/> - A/B.
- OpenStax Astronomy - B.

## Neuroscience

- *Neuroscience* texts and NCBI Bookshelf - B.
- Society for Neuroscience BrainFacts: <https://www.brainfacts.org/> - B.

Avoid using single brain images or neurotransmitter stories as complete explanations of complex behaviour.

# 9. Engineering and making

### NASA Systems Engineering Handbook - A/B

<https://www.nasa.gov/reference/systems-engineering-handbook/>

Learn: stakeholder needs, requirements, architecture, verification, validation, risk, lifecycle.

### MIT OpenCourseWare engineering courses - B

Use introductory mechanics, circuits, design, controls, and manufacturing sequences with prerequisites.

### Arduino official documentation - B/C

<https://docs.arduino.cc/>

Use only safe low-voltage projects; follow component and power limits.

### Raspberry Pi official learning - B/C

<https://www.raspberrypi.org/learn/>

### KiCad and FreeCAD official documentation - B/C

- <https://www.kicad.org/help/documentation/>
- <https://wiki.freecad.org/>

### iFixit repair guides - C

<https://www.ifixit.com/Guide>

Caution: do not open hazardous, mains-powered, pressurised, medical, or safety-critical equipment without appropriate training.

# 10. Systems and complexity

### Donella Meadows - *Thinking in Systems* - B

Beginner-friendly systems thinking.

### MIT System Dynamics - B

<https://systemdynamics.mit.edu/>

### Santa Fe Institute Complexity Explorer - B

<https://www.complexityexplorer.org/>

Courses on complexity, networks, nonlinear dynamics, and agent-based modelling.

### John Sterman - *Business Dynamics* - A/B, advanced

Use for formal system dynamics and modelling.

# 11. Creativity, design, and invention

### Herbert Simon - *The Sciences of the Artificial* - A/B

Learn: design as transforming existing situations into preferred ones; bounded rationality and artificial systems.

### Stanford d.school resources - B/C

<https://dschool.stanford.edu/resources>

Useful for observation, framing, prototyping, and testing. Avoid workshop theatre without evidence or implementation.

### IDEO Field Guide - C

Practical human-centred design methods. Commercial/practitioner source.

### TRIZ literature - C/Caution

Use contradiction and inventive-principle prompts; evidence for broad guaranteed creativity claims is limited.

### USPTO / WIPO patent tools - A/B

- <https://ppubs.uspto.gov/pubwebapp/>
- <https://patentscope.wipo.int/>

Learn classifications, claims, prior art, and document families. Legal advice requires professionals.

### Uzzi et al. (2013) - A

DOI: <https://doi.org/10.1126/science.1240474>

Learn: conventional foundations combined with selected atypical links.

# 12. Decision-making and forecasting

### Tetlock and Gardner - *Superforecasting* - C/B

Accessible account of probabilistic forecasting research.

### Good Judgment Open - C/B

<https://www.gjopen.com/>

Use for prediction practice and calibration.

### *Thinking in Bets* - Annie Duke - C

Practitioner framework for decisions under uncertainty; do not treat poker as a complete model of life decisions.

### *The Signal and the Noise* - Nate Silver - C

Useful examples; verify domain-specific claims and dated forecasts.

# 13. Writing, explanation, and visualisation

- *The Sense of Style* - Steven Pinker - C/B.
- *On Writing Well* - William Zinsser - C.
- *Style: Lessons in Clarity and Grace* - B/C.
- Purdue OWL: <https://owl.purdue.edu/> - B.
- PlainLanguage.gov: <https://www.plainlanguage.gov/> - B.
- Edward Tufte's books - B/C; principles require contextual judgment.
- *The Craft of Research* - Booth et al. - B.
- Nature Masterclasses and university scientific-writing resources - B/C.

# 14. Humanities and social science

## Philosophy

- Stanford Encyclopedia of Philosophy: <https://plato.stanford.edu/> - A/B.
- Internet Encyclopedia of Philosophy: <https://iep.utm.edu/> - B.
- *The Pig That Wants to Be Eaten* for prompts - D/C.

## History

Use university survey courses, primary-source readers, and historiography. Recommended platforms: Yale Open Courses, Open Yale history; BBC In Our Time as an introduction, not final authority.

## Economics

- CORE Econ: <https://www.core-econ.org/> - B.
- MIT OCW introductory micro/macro - B.
- Our World in Data: <https://ourworldindata.org/> - B; inspect original datasets and definitions.

## Psychology

Begin with a current university textbook and APA/APS research. Avoid pop psychology built around a single dramatic study.

## Sociology/anthropology/political science

Use OpenStax introductions, university lectures, ethnographies, and primary institutional data. Learn within-group variation and power analysis.

## Literature and art

Read primary works, historical context, and criticism. Visit museums, theatre, music, and architecture with observation questions rather than status signalling.

# 15. Staying informed

## Source categories

- Reuters/AP or equivalent wire for event facts.
- Public broadcasters with corrections standards.
- National statistical offices.
- Central banks and finance ministries for primary economic material.
- WHO, UN, OECD, World Bank, EU institutions, and national agencies where relevant.
- Nature, Science, PNAS, major disciplinary journals for research alerts; individual papers still require appraisal.
- NIST, NASA, NIH, NSF, NOAA, IPCC and equivalents for technical updates.
- Our World in Data for accessible data synthesis with source tracing.

Use social media mainly for discovery, then verify through primary or established sources.

# 16. Podcasts and documentary use

High-quality options depend on episode and guest. Useful starting points:

- BBC *In Our Time* - broad intellectual orientation, B/C.
- Complexity Podcast / Santa Fe Institute - B/C.
- university public lectures and seminar recordings - B.
- NASA, NIH, NIST, Royal Institution, MIT, Stanford, Harvard, Yale official channels - B.
- *The Knowledge Project* and similar practitioner interviews - C/Caution; verify claims.

Documentaries are narrative evidence. Use them to generate questions, then consult sources.

# 17. Recommended official YouTube searches

- `MIT OpenCourseWare linear algebra Gilbert Strang`
- `MIT OpenCourseWare probability statistics`
- `Harvard CS50 full course official`
- `3Blue1Brown essence of calculus official`
- `NIST design of experiments lecture`
- `NIH rigor reproducibility module`
- `NASA systems engineering handbook webinar`
- `Santa Fe Institute complexity explorer lecture`
- `Stanford d.school prototyping official`
- `Royal Institution science lecture official`
- `Museum lecture history of technology official`

# 18. First-year consumption order

| Month | Foundation | Project output |
|---|---|---|
| 1 | Learning science + verified math level | Study protocol and baseline project |
| 2 | Arithmetic/algebra + Python basics | Calculator/data script |
| 3 | Functions/graphs + source literacy | Data explanation |
| 4 | Statistics foundations | Descriptive analysis |
| 5 | Systems thinking | System map |
| 6 | Anchor-domain course | Intermediate project |
| 7 | Research methods | Reproduction plan |
| 8 | Experiment design | Small replication/variation |
| 9 | Engineering/design | Prototype or usability study |
| 10 | Humanities/economics bridge | Context/ethics brief |
| 11 | Frontier research | Problem portfolio |
| 12 | Original variation | Final report and portfolio |

# 19. Sources to reject or heavily qualify

- “Become a polymath in 30 days.”
- passive mega-course collections;
- speed-reading guarantees;
- photographic-memory promises;
- learning-style matching products;
- universal brain-training transfer;
- unverified nootropic stacks;
- “first principles” used without measurements or domain knowledge;
- lists of mental models without exercises;
- AI-generated citations not opened and checked;
- lone-genius biographies that erase teams and institutions;
- dangerous maker/science tutorials without risk controls;
- innovation workshops producing sticky notes but no tests;
- claims that one can predict or manufacture major breakthroughs reliably.
