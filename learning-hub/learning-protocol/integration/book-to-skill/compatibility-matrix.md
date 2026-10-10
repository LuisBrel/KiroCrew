# Compatibility Matrix

| Component | `book-to-skill` | KopfSprung | Integration decision |
|---|---|---|---|
| Skill format | Agent Skill folder with `SKILL.md` | Same standard | Directly discoverable by Agent Skills hosts |
| Source extraction | PDF, EPUB, DOCX, text/markup and other supported formats | Does not duplicate extraction | Upstream owns source conversion |
| Output structure | Core skill, chapters, glossary, patterns, cheatsheet | Curriculum, roadmap, assessments, state | Keep separate and link by source IDs |
| On-demand loading | Chapter/reference files | Focused teaching and domain skills | Preserves context efficiency |
| Study/reference depth | Upstream generation setting | Adds learner-specific pedagogy/evidence | Use study depth as source layer, then W04 |
| Progress tracking | Not the primary purpose | Persistent topic/evidence/review state | KopfSprung owns learner state |
| Prerequisite graph | Document structure and extracted organization | Verified concept graph | Never assume chapter order is prerequisite order |
| Assessment | Reference/study artifacts | Diagnostics, practice, mastery, transfer, retention | Generated summaries are never mastery evidence |
| Security | Local parser + source scans; optional dependencies | Additional source-as-data and state policies | Pin, review, scan, and sandbox |
| Updates | Fold material into generated skill | Diff source versions and revalidate topics | Preserve evidence; set changed topics for review |
