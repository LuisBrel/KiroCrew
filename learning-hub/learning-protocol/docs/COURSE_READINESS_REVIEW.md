# Course roadmap and source review — 14 September 2026

This review covers all six roadmap inventories, the complete Mathematics and Computer Vision unit/section outlines, and the Statistics outline recovered from historical extraction. It includes targeted content checks and repairs. **It is not a completed field-by-field factual review of every guide.** Existing grounding ledgers remain partial; generated examples and successful builds do not establish learner mastery.

## What is available

| Course | Roadmap and current guide contract | Source/review boundary |
|---|---|---|
| Mathematics | 40 topics: 15 P0 blocks, two fraction checkpoints, five IU units and 18 IU sections. Current guide covers five IU units/18 sections; its introduction now explains the P0 route. | All 18 copied sources registered (five official, 13 supplemental; 20 records including prior sources). Official TOC matches all five units/18 section titles. **P0 is a roadmap and tutor-supported prerequisite programme, not a newly completed 15-section textbook.** Resumption verified at P0.5.division; progress unchanged. |
| Computer Vision | 21 topics; five units/16 sections. | Official TOC matches the whole outline. Targeted linear/shift-invariance, semantic/instance segmentation and raw channel-storage checks agree with the guide's qualified explanations. No new claim-complete certification. |
| Statistics | 29 topics after repair; five units/24 local lessons. | Original PDF remains missing. Recovered page-marked coursebook text is registered as supplemental. Its five units/21 official sections map to the reorganized guide below. Two omitted lesson blocks were added; all 24 local lessons are not a claim of full content equivalence. |
| Artificial Intelligence | 22 topics: intake checkpoint plus five provisional units/16 sections recovered from a prior generated contract. | Original coursebook remains missing. One original IU practice exam (DLBDSEAIS01, EXAMID751824) was found on the mounted home Downloads/Files directory and registered as official assessment material. The recovered roadmap and historical guide are authored-unverified; no current validated full course contract exists. The generated outline is not certified official syllabus. |
| German | 149 topics across A1–B2; current guide contract 25 units/48 sections, plus canonical grammar integration. | Catalog topic IDs exactly match the programme. All four lexical files were read: A1 552, A2 550, B1 1,056, B2 1,432 (3,590 total); grammar has 55 domains. These are curriculum records, not every German word or measured mastery. |
| Python | 80 topics across 15 phases and 15 project gates; 27 guide units/55 sections. | Catalog IDs exactly match the programme. This broader Python-to-AI route is not automatically the same as the IU introductory Python exam syllabus. Source/claim review remains partial. |

## Statistics source-to-guide crosswalk

The source numbers below come from the retained historical extraction, not a currently authenticated PDF. Existing local topic IDs are preserved so learner records remain usable.

| Recovered source section | Local guide lesson(s) | Review finding |
|---|---|---|
| 1.1 Definitions | 1.1–1.2 | Reorganized basic concepts/sampling. |
| 1.2 Independent Events | 1.3 and 3.5 | Independence is taught in more than one local context. |
| 1.3 Conditional Probability | 1.3 | Tree-diagram presentation. |
| 1.4 Bayesian Statistics | 1.4 | Same subject. |
| 2.1 Random Variables | 2.1–2.2 | Definition and inverse-image terminology split. |
| 2.2 PMFs and Distribution Functions | 2.1 and distribution lessons | Distributed presentation; do not confuse local 2.2 with source 2.2. |
| 2.3 Important Discrete Random Variables | 2.3, 2.4, 2.6–2.7 | Model-family lessons; detailed family coverage remains reviewable. |
| 2.4 Important Continuous Random Variables | 2.4–2.5, 2.8 | Model-family lessons; not an assertion that every distribution example is covered. |
| 3.1 Joint Distributions | 3.1–3.3 | General definition plus selected multivariate families. |
| 3.2 Marginal Distributions | 3.1 | Joint/marginal/conditional lesson groups these operations. |
| 3.3 Independent Random Variables | 3.4–3.5 | Independence and its distinction from causality. |
| 3.4 Conditional Distributions | 3.1 and 3.4 | General and conditional-distribution treatment. |
| 4.1 Expectation | 4.1 | Same subject. |
| 4.2 Variance and Covariance | 4.2 | Same subject. |
| 4.3 Moments of Important Distributions | 2.3–2.8 and 4.1–4.2 | Distributed across model lessons; individual formula coverage not fully certified. |
| 4.4 Central Moments | 4.3 | Skewness and kurtosis. |
| 4.5 Moment Generating Functions | 4.2 | Combined with covariance/moments. |
| 5.1 Probability Inequalities | 5.1 | Existing lesson. |
| 5.2 Inequalities and Expectations | **5.3 added** | Cauchy–Schwarz and Jensen, conditions, examples and checks. |
| 5.3 Law of Large Numbers | 5.2 | Existing lesson retains its ID. |
| 5.4 Central Limit Theorem | **5.4 added** | Standard error, conditions, approximation versus exact normality, six varied examples. |

## Concrete changes and checks

- Removed the false Statistics tutor instruction restricting Unit 5 to “two official sections.” Added the two missing teaching blocks with six worked examples each, including reverse questions, conditions, checks and common errors. Basic numeric examples were independently checked by arithmetic; this does not prove the theorems.
- Corrected the joint-variable description to use a common probability space; qualified density equality to ignore sets of area zero. This is an explicitly authored mathematical precision note, not a silently rewritten source quotation.
- Clarified that absolute value is not strictly increasing on all real numbers: apply Markov directly to the nonnegative variable |X| for a two-sided event.
- The retained Statistics CLT text contains a malformed/ambiguous “equivalent” mean-distribution expression after its theorem. The new lesson uses the variance scaling σ²/n, supported by the source's immediately following Beta example and checked algebraically; it does not reproduce damaged extraction as a reliable formula.
- Mathematics source availability is corrected, and the P0 entry point is stated before the IU guide. The official book introduction does state an 80% unit knowledge-test threshold in this edition; this is a source-edition observation, not independent verification of today's exam rules or a personal mastery score.

## Evidence and remaining work

Owned output `course-readiness-review/` retains source/page passages, file hashes, the six-course inventory and validation/build receipts. Canonical `output/source-intake/recovered-secondary-2026-09-14/receipt.json` records the secondary recovery and unchanged non-curriculum state hashes. No source books or full retained passages are uploaded with this report.

Original Statistics and AI coursebooks still need to be supplied or located; the AI practice exam is now available. The complete fine-grained claim ledgers, all lesson examples and all teaching scenarios remain only partially reviewed. Final document builds and page QA are reported separately; this inventory is not their substitute. Preserve these distinctions when presenting readiness.

## Final changed-guide verification

Both final contracts validate and build successfully. Bundled LibreOfficeDev 26.8.0.0.alpha0 rendered Mathematics 179 pages and Statistics 371 pages, each with structure pass and zero geometry-issue pages. Reviewed Mathematics page 5 and Statistics pages 280/288/290 after separating worked arithmetic, stating formulas before use, and fixing inline sample-mean/square-root notation; the revised equations, labels and worked steps are readable. This is bounded changed-page QA, not all-page visual or whole-course factual approval. Exact final DOCX/contract/PDF hashes are in owned `output/course-readiness-review/final-guide-receipt.json`.

## AI practice-exam topic check

The original exam text was checked across all 13 pages (ten questions on pages 1–6; later pages exposed only footer text and were not visually certified blank). Dataset/development-set roles and confusion matrices are not explicit in the provisional roadmap. NLP winter and pivot translation also require deeper topic coverage checks. See `reports/AI_PRACTICE_EXAM_REVIEW_20260914.json`. These gaps reinforce the provisional label; the recovered outline is not complete exam preparation. The absence of reinforcement learning in one practice exam does not remove it from the syllabus.
