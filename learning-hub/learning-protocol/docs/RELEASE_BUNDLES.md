# Complete, versioned review delivery

`tools/release_bundle.py` stages a complete bundle before moving it into a new
versioned directory. It never precreates the directory passed to the document
exporter. This fixes the earlier collision where an HTML preview occupied the
intended release directory after the source commit had already been pushed.

A bundle requires a clean committed checkout. Every DOCX must pass its matching
content/render checks and contain only pristine completion state. Optional HTML
alternatives must match the exact Word/PDF hashes and carry a passing actual
saved-copy browser receipt. A stale page, personal checkmark or wrong-course
receipt stops export. All selected files, including HTML, enter one manifest,
checksum list and complete ZIP. An old incomplete export is not overwritten.

From `learning-protocol/`:

```bash
uv run --locked python tools/release_bundle.py \
  output/exports/Learning_Guides_my_version \
  --interactive-spec output/my-task/interactive-spec.json
```

The specification is an array of objects with exactly `course`, `html` and
`browser_receipt`. Use paths to the corresponding generated HTML and JSON
acceptance receipt. The CLI does not upload, use credentials or modify learner
state. Publishing to the authorized private GitHub release is a separate step,
followed by downloading every asset and verifying its size and checksum.
