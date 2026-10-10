# Learning Protocol domain packs

Learning Protocol is one runtime with a shared learning core and subject-specific
domain packs. These manifests are routing metadata; they do not copy or move
skills, assistants, workflows, or MCP servers.

The source directories remain flat for compatibility with Agent Skills
hosts that discover `skills/*/SKILL.md`. A domain pack adds the skills, assistant
profiles, and workflow entry points relevant to a subject and inherits the core
pack.

Use the portable [`study-pack`](../../skills/study-pack/) skill as
the front door for arbitrary course folders. When Learning Protocol is available,
select the matching domain pack for tutoring, mastery, progress, and review.

## Packs

| Pack | Focus | MCP bindings |
|---|---|---|
| `core` | Shared learner state, pedagogy, grounding, assessment, and QA | shared verification/research services |
| `german` | German and CEFR language learning | `language-tutor` |
| `math` | Mathematics and analysis | `math-sympy`, `reproducibility` |
| `statistics` | Statistics and data reasoning | `math-sympy`, `reproducibility` |
| `programming-ai` | Programming, AI, and technical projects | `forge`, `math-sympy`, `reproducibility` |
| `humanities-writing` | Humanities, social sciences, and academic writing | shared research services |
| `business-economics` | Business and economics | shared research/verification services |
| `science-engineering` | Science and engineering | `math-sympy`, `reproducibility` |
| `course-factory` | Source intake, study-pack compilation, publishing, and document QA | `course-manager`, `forge` |

Live MCP implementations remain centralized in `../../mcps/`. Learning Protocol
only declares the bindings it needs.
