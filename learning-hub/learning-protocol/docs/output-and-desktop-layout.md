# Outputs and Desktop delivery

## Authority rule

The repository is authoritative. `knowledge/` retains researched curriculum
knowledge and source ledgers. `output/` retains stable generated publications
and QA evidence. `~/Desktop/Learning Protocol Outputs/` is a clean delivery
surface for opening documents in Word.

Do not update only a Desktop copy. Change the maintained knowledge or source
contract, regenerate, validate, and then republish the Desktop copy.

## Current Desktop layout

```text
Learning Protocol Outputs/
  README.md
  German/
    five current German DOCX files
  Python/
    four foundation DOCX files
    Python_Zero_to_Production_AI_Master_Guide.docx
  Status/
    Learning_Roadmap_Status.docx
  University Courses/
    Computer Vision/
      Current/
      Legacy/
    Mathematics/
  Archive/
    Legacy Program Folders/
    Previous Top-Level Exports/
    Unclassified/
```

## Publication rules

1. Replace `German/`, `Python/`, and `Status/` from the matching stable
   repository publication folders.
2. Preserve the canonical repository documents and retained knowledge even
   after publishing Desktop copies.
3. Keep a source-adjacent university `study_pack/` because it is part of the
   path-first course workflow. A Desktop `University Courses/.../Current/`
   folder may contain an additional convenience copy.
4. Move prior named exports and obsolete program folders to `Archive/` rather
   than leaving them at the Desktop root.
5. Move unclassified or malformed files to `Archive/Unclassified/`; do not
   delete them without an explicit decision.
6. Leave active Microsoft Word `~$` lock files untouched. They can be removed
   after Word is closed and their owning documents are confirmed safe.

## Canonical generated sets

| Program | Repository publication | Retained knowledge |
| --- | --- | --- |
| German A1-B2 | `output/german/` | `knowledge/german-a1-b2/` and the published knowledge snapshot |
| Python zero to production AI | `output/python/` | `knowledge/python-zero-to-ai/` and the published knowledge snapshot |
| Learner roadmap/status | `output/status/` | Governed learner-state and session evidence |
| University course packs | Source folder `study_pack/` | Source contract, intake manifest, and build evidence |

## Refresh sequence

1. Regenerate or publish repository outputs.
2. Run the relevant validator and render QA.
3. Replace current Desktop delivery copies from `output/`.
4. Update the Desktop `README.md` date and inventory.
5. Archive displaced variants; never silently overwrite a differently named
   document whose provenance is unknown.
