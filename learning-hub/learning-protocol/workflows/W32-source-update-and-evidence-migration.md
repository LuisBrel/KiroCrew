# W32 — Source Update and Evidence Migration

## Trigger

A new coursebook edition, changed documentation, updated syllabus, additional source, regenerated source skill, or revised assessment brief arrives.

## Participants

Learning Package Governor, Source Intake Engineer, Curriculum Architect, Progress Steward, relevant domain professor, Quality Auditor.

## Steps

1. Freeze old source, content-contract, curriculum, roadmap, and course-manifest hashes.
2. Intake the new/changed source set and record edition/currency.
3. Diff hierarchy, source locators, definitions, formulas, procedures, assessment rules, and topic meaning.
4. Preserve stable topic IDs for semantically unchanged topics.
5. Mark materially changed topics `review_required`; never delete old evidence.
6. Retire removed required topics with an explicit reason and source authority.
7. Re-synthesize affected contract sections and revalidate the whole contract.
8. Rebuild and re-QA affected documents.
9. Republish runtime artifacts and merge state.
10. Schedule targeted revalidation and delayed review for changed topics.

## Outputs

Edition diff, migration map, updated contract/artifacts/runtime, preserved evidence, review queue, and change report.

## Completion gate

No learner evidence is silently lost or misapplied to materially changed content.
