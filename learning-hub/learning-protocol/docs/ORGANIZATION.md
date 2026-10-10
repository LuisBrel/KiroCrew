# Learning Protocol organization

Learning Protocol separates maintained knowledge, source contracts, generated
artifacts, learner state, and convenience copies. A file belongs to one
authoritative layer even when it is published to another layer.

## Repository layers

| Layer | Location | Authority |
| --- | --- | --- |
| Maintained knowledge | `knowledge/` | Canonical curricula, competency matrices, project ladders, research notes, and source manifests |
| Source contracts | `input/` | Course and program content used by generators |
| Runtime and generators | `tools/`, `scripts/`, `workflows/` | Executable pipeline and governed operations |
| Stable publication | `output/german/`, `output/python/`, `output/status/` | Canonical generated learner-facing copies |
| Build evidence | `output/<build>/assets/` | Validation reports, render QA, manifests, and source reconciliation |
| Learner state | Workspace/state paths defined by the runtime | Mastery evidence and session continuity; never inferred from document existence |
| Desktop delivery | `~/Desktop/Learning Protocol Outputs/` | Convenience copies only; replaceable from repository publication outputs |

## Desktop policy

- Keep German, Python, status, and university-course deliveries in separate
  named folders under `Learning Protocol Outputs/`.
- Keep old or differently named exports under `Archive/`; do not mix them with
  current published documents.
- Keep university source folders in their original location because course
  contracts and source-relative figures may depend on the path.
- Copy current university study-pack documents into the Desktop delivery tree
  when convenient, but do not remove the source-adjacent `study_pack/` copy.
- Do not delete unfamiliar documents during cleanup. Archive them with a clear
  label unless exact duplication and deletion are explicitly approved.
- Do not move Microsoft Word `~$` lock files while Word may be using them.

See [Outputs and Desktop delivery](output-and-desktop-layout.md) for the current
layout and refresh procedure.

Former `KopfSprung` identifiers remain only where required for runtime,
assistant, package, or schema compatibility.
