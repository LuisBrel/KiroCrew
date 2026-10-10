# IU BSc Applied Artificial Intelligence Example

This example shows how KopfSprung can represent the supplied IU module handbook. It is a **starting map**, not a replacement for the currently enrolled curriculum, individual course books, exam guidance, or chosen electives.

## Source

- IU Module Handbook, Bachelor of Science Applied Artificial Intelligence (FS-OI-BAAI), 180 CP, dated 23 April 2024.
- The handbook provides module/course descriptions, outcomes, contents, prerequisites, workload, and exam type.

## Important reconciliation

A supplied legacy Mathematics: Analysis tutor prompt added a Differential Equations unit. The official DLBDSMFC01 course contents in the handbook list:

1. sequences and series
2. functions and inverse functions
3. differential calculus
4. integral calculus
5. differential calculus in `R^n`

Differential equations are therefore placed in `optional-extensions.md`, not inside the official Analysis course track. The detailed legacy sequence map is retained only as a revalidation candidate until the actual course book is supplied.

## Files

- `degree-map.json` — semester/core and option catalog from the handbook
- `core-semesters-1-4-roadmap.md` — dependency-aware handbook-level core roadmap
- `dependency-map.md` — high-value prerequisite relationships
- `tracks/` — handbook-grounded topic maps for all semester 1–4 core courses
- `german-a1-b2/` — a CEFR-aligned teaching roadmap anchored to the handbook's A1–B2 outcomes
- `state/` — unverified progress candidates derived from the supplied old conversation

## Recommended first build

1. Convert each actual IU course book with `book-to-skill`.
2. Run the source-to-mastery pipeline per course.
3. Reconcile this handbook-level map with the actual course book and exam guide.
4. Run diagnostics before importing any legacy completion claim.
