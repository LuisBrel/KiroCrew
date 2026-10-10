---
name: course-runtime-publisher
description: "Use when a validated course content contract and study artifacts must be converted into a persistent learner workspace with curriculum graph, adaptive roadmap, course Agent Skill, source manifest, initial progress state, and stable update identifiers."
license: MIT
compatibility: "KopfSprung workspace and local Agent Skills host"
metadata:
  version: "1.0.0"
  category: runtime
---

# Course Runtime Publisher

## Purpose

Bridge static course synthesis into interactive long-term learning. Publication creates the files that agents use to teach, resume, assess, review, and preserve evidence.

## Publication command

```bash
python aion.py course publish <slug> --workspace /path/to/AionLearning
```

Optional source-skill link:

```bash
python aion.py course publish <slug> \
  --workspace /path/to/AionLearning \
  --book-skill-dir ~/.agents/skills/<source-skill>
```

## Generated runtime artifacts

- `curricula/<slug>.json`
- `roadmaps/<slug>.json`
- `courses/<slug>/course-manifest.json`
- `skills/course-<slug>/SKILL.md` and unit references
- merged `sources/source-manifest.json`
- not-started progress nodes that preserve any existing evidence
- copied study documents under `artifacts/<slug>/`

## Publication invariants

1. Never erase learner evidence during republishing.
2. Preserve stable topic IDs where unit, section, and meaning are unchanged.
3. Treat official document order as a draft sequence, not proof of every prerequisite edge.
4. Mark absent referenced sources `needs-review`.
5. Do not mark topics mastered because documents were generated.
6. Keep source-skill content private when source rights require it.
7. Set an exact next action: diagnostic placement for the first eligible topic.

## After publication

1. Run workspace validation.
2. Register the workspace course-skill directory in the trusted Agent Skills host if desired.
3. Run diagnostic placement.
4. Review inferred prerequisite edges.
5. Begin the smallest unfinished lesson and record a session receipt.

Load `references/update-policy.md` before publishing a new edition.
