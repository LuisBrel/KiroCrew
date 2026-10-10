# University Course Project - Artificial Intelligence

## Course Info

- **Course Name:** Artificial Intelligence
- **Course Code:** DLBDSEAIS01
- **Institution:** IU International University of Applied Sciences
- **Course Type:** hybrid
- **Assessment Type:** exam

## Purpose

A study guide that takes the learner from Level 0 to research level in AI, in five levels,
while covering every section of IU's DLBDSEAIS01 module.

**This guide is built from verified public sources, not from the IU course book.** The IU course
book, slides and prep questions are not on this PC. Every section restates named public
sources: open textbooks, original papers, official documentation and official legal texts.
The source list is `source_manifest.json` in this folder; it is maintained by the source worker.
The structure below is this course's own curriculum (R24 B2), not IU's numbering. The IU-scope
map below shows where each IU section is covered.

## Source priority

1. Official IU module information for DLBDSEAIS01 (scope and assessment only)
2. Open textbooks stored in `sources/` (cited chapters only): Sutton and Barto (RL 2e), Prince (UDL),
   Zhang et al. (D2L), Murphy (PML1), Jurafsky and Martin (SLP3 draft), Barocas et al. (Fairness and
   ML), Hardt and Recht (PPA), Berkeley CS 188 notes, Poole and Mackworth (AIFCA 3e), Torralba, Isola
   and Freeman (Foundations of Computer Vision), Buchanan and Shortliffe (MYCIN). Link-only books
   (Deisenroth et al. MML, Goodfellow et al., Bishop, MacKay, Kochenderfer et al., Murphy PML2,
   Hastie et al. ESL 2e, James et al. ISLP, Nilsson) are further reading only, never a source reference.
3. Original papers (arXiv, journals, proceedings) for the methods they introduced
4. Official documentation and legal texts (Python, NumPy, scikit-learn, EU AI Act, GDPR, NIST),
   when the source worker has stored them
5. Learning Hub's own scheduler code, for the study-method section only
6. The authored course plan, cited only for statements about the course's own structure

## Levels

| Level | Units | Sections |
|---|---|---|
| Start here | 1 | 2 |
| Level 0: Foundations | 2, 3 | 10 |
| Level 1: Classical AI | 4, 5, 6, 7 | 20 |
| Level 2: Machine learning and deep learning | 8, 9 | 11 |
| Level 3: Modern AI | 10, 11 | 11 |
| Level 4: Research | 12 | 7 |

Each level ends with a project and a level-up check (section 1.1).

## Required structure

1. Start Here: How to Learn AI from Zero to Research
   - 1.1 The level map, projects and level-up checks
   - 1.2 How to study: retrieval, spacing and reading papers
2. Level 0: What AI Is and Where It Came From
   - 2.1 Defining AI and its historical developments
   - 2.2 The AI winters
   - 2.3 Expert systems
   - 2.4 Notable advances
   - 2.5 Narrow versus general AI and application areas
3. Level 0: Mathematics and Python Toolkit
   - 3.1 Linear algebra: vectors, matrices and linear maps
   - 3.2 Calculus: derivatives, gradients and the chain rule
   - 3.3 Probability, Bayes' rule and information
   - 3.4 Optimisation and gradient descent
   - 3.5 Python and NumPy: vectorized computation
4. Level 1: Classical AI: Search, Logic and Uncertainty
   - 4.1 Intelligent agents and environments
   - 4.2 Uninformed search and A* search
   - 4.3 Constraint satisfaction problems
   - 4.4 Adversarial search and games
   - 4.5 Logic, inference and planning
   - 4.6 Probabilistic reasoning and decisions
5. Level 1: Reinforcement Learning
   - 5.1 What is reinforcement learning?
   - 5.2 Markov decision processes and return
   - 5.3 Value functions, Bellman equations and dynamic programming
   - 5.4 Temporal-difference learning and SARSA
   - 5.5 Q-learning step by step
6. Level 1: Natural Language Processing Foundations
   - 6.1 Introduction to NLP and application areas
   - 6.2 Basic NLP techniques
   - 6.3 Vectorizing text: one-hot, bag-of-words and TF-IDF
   - 6.4 Word embeddings and semantic similarity
7. Level 1: Computer Vision Foundations
   - 7.1 Introduction to computer vision
   - 7.2 Image representation: pixels, channels and sampling
   - 7.3 Image geometry: the pinhole camera and projection
   - 7.4 Filtering and convolution
   - 7.5 Feature detection: edges, corners and descriptors
8. Level 2: Machine Learning Fundamentals
   - 8.1 Learning from data: tasks, splits and metrics
   - 8.2 Linear and logistic regression
   - 8.3 Overfitting, regularisation and cross-validation
   - 8.4 Classic models: trees, ensembles, k-NN and SVMs
   - 8.5 Unsupervised learning: clustering and PCA
9. Level 2: Deep Learning
   - 9.1 Neural networks: neurons, layers and activations
   - 9.2 Backpropagation and automatic differentiation
   - 9.3 Training deep networks
   - 9.4 Convolutional neural networks
   - 9.5 Semantic segmentation
   - 9.6 Attention and the Transformer
10. Level 3: Deep RL and Generative Models
   - 10.1 Deep reinforcement learning: DQN and policy gradients
   - 10.2 Autoencoders, VAEs and GANs
   - 10.3 Diffusion models
   - 10.4 Multimodal models: vision transformers and CLIP
11. Level 3: Large Language Models
   - 11.1 Tokenization and language modelling
   - 11.2 Pretraining large language models
   - 11.3 Fine-tuning and parameter-efficient adaptation
   - 11.4 Learning from human preferences: RLHF and DPO
   - 11.5 Prompting, in-context learning and test-time reasoning
   - 11.6 Retrieval-augmented generation
   - 11.7 LLM agents and tool use
12. Level 4: Research Practice and Responsible AI
   - 12.1 Reading and reproducing papers
   - 12.2 Experiment design, baselines and evaluation
   - 12.3 Scaling laws and compute
   - 12.4 Interpretability
   - 12.5 Alignment and safety
   - 12.6 AI law, ethics and governance
   - 12.7 Writing and publishing research

## IU-scope map

The 16 sections of IU DLBDSEAIS01, as listed in this file before R24, and where they are covered.
Every covering section is HIGH priority.

| IU section | Covered by | Also supports |
|---|---|---|
| 1.1 Historical Developments | 2.1 | - |
| 1.2 AI Winter | 2.2 | - |
| 1.3 Expert Systems | 2.3 | 4.5 |
| 1.4 Notable Advances | 2.4 | - |
| 2.1 Narrow versus General AI | 2.5 | - |
| 2.2 Application Areas | 2.5 | 6.1, 7.1 |
| 3.1 What is Reinforcement Learning? | 5.1 | - |
| 3.2 Markov Decision Process and Value Function | 5.2, 5.3 | - |
| 3.3 Temporal Difference and Q-Learning | 5.4, 5.5 | - |
| 4.1 Introduction to NLP and Application Areas | 6.1 | - |
| 4.2 Basic NLP Techniques | 6.2 | - |
| 4.3 Vectorizing Data | 6.3, 6.4 | - |
| 5.1 Introduction to Computer Vision | 7.1 | - |
| 5.2 Image Representation and Geometry | 7.2, 7.3 | - |
| 5.3 Feature Detection | 7.4, 7.5 | - |
| 5.4 Semantic segmentation | 9.5 | 9.4 |

## Assessment evidence

- IU module DLBDSEAIS01 is examined by an exam (Course Info above; kept from the earlier course
  project, which cited the IU course book).
- IU's public distance-learning page, fetched on 2026-10-05, states that IU offers 24/7 online
  exams programme-wide. It does not describe this module.
- The IU module description for DLBDSEAIS01 was not found on the fetched page. Its exam format,
  duration and weights are therefore not confirmed this round.
- The earlier course project said the coursebook names a final exam and unit knowledge tests, and
  that IU's prep questions stress Units 1-3 (expert systems, applications, RL, Markov property,
  value functions, policies, Q-learning). Those files are not on this PC, so this is carried
  forward unverified and is not an exam signal.
- Do not invent percentage weights, durations or "this always comes up" claims. A section's
  exam notes cite a source or stay empty.

## Deliverables and navigation

One offline `Study_Guide.html`: teaching in this structure's order, worked examples with Python
checks beside the teaching, quizzes and flashcards from the guide in Learning Hub's Practice tab.
Hybrid course: concepts first, then methods and formulas with symbols and verification; no forced
worked-example ladder.

## Special requirements

- Explain Q-learning granularly (5.5).
- Explain return and value notation granularly (5.2, 5.3).
- Explain vectorization granularly (6.3, 6.4).
- Explain convolution granularly (7.4, 9.4).
- Explain image geometry granularly (7.3).
- Explain feature detection granularly (7.5).
- Verify every numerical or symbolic example with Python or SymPy and record the check in
  `method_cards.json`.
- Every machine-written line traces to a named source (manifest id plus page or section).
  Content from the authored course plan is labelled as such.
- Exclude `study_outputs/**` from synthesis.
