# Section completion in a self-contained study guide

The course remains one complete learner document. Section completion is a personal
self-report; it is not an exam score, evidence of independent skill, or mastery.
Reference banks, individual vocabulary entries, and assessment items are not counted
as separate sections. Each main teaching section contributes equally. The overall
percentage is computed from all sections, not from an average of unit percentages.

## Word edition

The end of every main section has a native checkbox content control. Tick it in a
compatible editable Word client and save the document. The file carries its own
section manifest, identifiers and checkbox states; no external database is needed.
The front and unit percentages are explicitly labelled snapshots. Ordinary Word
checkboxes do not execute this project's Python code or update those counters on
every click. There are no macros or instructions to weaken Office security.

Refresh a saved personal document into a new file:

```bash
uv run --locked python tools/guide_progress.py inspect /path/to/My_Guide.docx
uv run --locked python tools/guide_progress.py refresh /path/to/My_Guide.docx \
  --out /path/to/My_Guide_Refreshed.docx
```

Inspection recomputes the counts from the actual checkbox controls, rather than
trusting printed percentages. Missing or duplicate controls are errors, not zero
progress. An existing personal document is not overwritten by this operation.

## Interactive complete-file edition

**Legacy (P9).** This HTML reader (`tools/guide_progress_reader.py`) is no longer part
of the build: the default guide is now the offline `Study_Guide.html` from
`aion course build <slug>`. The reader stays only for its importers (`guide_progress`,
`release_bundle`, `personalize_listening_reader`). The portable study-pack does not
ship it, so there `guide_progress.py inspect <file>.html` stops with a message.

The optional HTML edition contains every rendered page and the complete extracted
text, not just a tracker or links to other documents. Its sidebar checkboxes update
unit and overall percentages immediately. It has no server, CDN, analytics or
local-storage dependency. Source text and the progress record are embedded data.

Use **Save my copy** before closing the tab or uploading the file to an AI tutor.
It requests a new downloaded HTML containing the current checkmarks and complete
course. A browser cannot promise that a requested download was written; keep the
actual downloaded file. The previous file is not overwritten. Refreshing an
unsaved tab can lose changes; the interface warns about unsaved work.

**Export progress record** creates a compact JSON alternative. Import accepts
only a matching course/version and requires confirmation before replacing the
current in-tab state. Reset changes only the current personal copy after confirmation.

```bash
uv run --locked python tools/guide_progress_reader.py /path/to/Study_Guide.docx \
  --pdf /path/to/checked-render/Study_Guide.pdf --out /path/to/My_Study_Guide.html
uv run --locked python tools/guide_progress.py inspect /path/to/My_Study_Guide.html
```

The PDF must have an adjacent successful, hash-matching render report. The page
images preserve the document design; the Word original remains the editable
high-resolution version. Choose either complete-file format for everyday use.

## Carrying progress to a changed course

```bash
uv run --locked python tools/guide_progress.py carry /path/to/Old_Personal.docx \
  --new-guide /path/to/New_Edition.docx --out /path/to/New_Personal.docx
```

Unchanged sections retain their self-report. Changed teaching is flagged for review
and starts unchecked. New sections start unchecked. Removed or superseded records
are retained as archived history rather than silently discarded. Course identity
must match; a different course is not an implicit migration destination.

Rebuilding a generator-owned output refuses to reset a file that already contains
personal progress. Use a fresh output directory, retain the personal copy, and carry
its state explicitly. Shared release exports reject personal checked/archived states.

## AI and trust boundary

A saved checkbox is a statement by the person editing the file, not authenticated
proof that learning occurred. Summaries can be stale or edited. Recompute counts
from the manifest and actual saved checkbox states. If a file parser omits content
controls, use the explicit inspector or a saved JSON record instead of guessing.
Uploaded HTML is inspected as text and JSON, never executed to recover progress.
An upload does not authorize network calls or learner-workspace writes. Existing
confirmation and assessment requirements still govern tutor reports and mastery.

Automated tests cover structural persistence, count arithmetic, new-copy refresh,
missing controls, and overwrite protection. Office-client interaction and final
rendered-page review must be reported separately; a successful XML test is not a
claim that every Word version supports identical checkbox behavior.
