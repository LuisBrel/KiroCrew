# Complete offline guide navigation

The `offline-links-v2` reading profile preserves the internal link annotations
from the exact checked PDF: contents, answer/correction, return-to-question,
glossary-entry and other reference links. Click the visible printed link or
focus its transparent overlay and press Enter. Navigation uses the target page
and vertical location; it does not guess a destination from repeated text.

`reader_links.py` reads the PDF annotation rectangle and normalizes it against
the visible page dimensions. The same page surface owns the rendered image and
link overlays, so links stay aligned when zoomed or resized. The supported
compiler profile is unrotated; an unsupported rotation fails explicitly.
The source API contract is PyMuPDF `Page.get_links()`:
https://pymupdf.readthedocs.io/en/latest/page.html#description-of-get-links-entries

The data inventory is bounded, validated and hash-bound. Missing, duplicate,
changed or malformed link records are rejected by saved-file inspection.
Only explicit HTTP(S) annotations can become external links. Local-file,
application-launch, script URLs, credentials and ambiguous URLs are not activated.
Plain source text that is not a PDF hyperlink is not silently rewritten into one.
External destinations open only on an explicit click, in a separate tab without
an opener/referrer. An offline build performs no external link-status requests.

## Save and restore

Save my copy retains all rendered pages, text, link records, checkmarks and zoom.
The saved copy reconstructs its overlays when reopened. Completion remains a
self-report, not a demonstrated mastery score or an authorization to alter an
AI tutor's tools or learner workspace. Inspect uploaded HTML as data; never run
an arbitrary uploaded guide to extract its saved progress.

## Acceptance

`check_progress_saved_copy.py` now executes real answer-to-answer-key and
return-to-question clicks, a contents/reference jump, keyboard activation,
desktop/mobile and 150% zoom alignment checks, then downloads and reopens a
saved copy and repeats navigation. It also checks all existing progress and
text-preservation behavior. Actual browser receipts are bound to the complete
HTML hash. A v2 guide cannot use an old browser receipt to pass release checks.
Unit tests separately cover real PDF geometry, blocked destinations, malformed
records, stale inventories and explicit unsupported input failures.

The portable study-pack adapter receives the identical navigation module,
reader templates and saved-state parser through the existing sync command.
These checks certify the tested navigation behavior, not link availability on
the public web, every possible PDF producer, factual truth or learner competence.
See the exact delivery report for the reviewed files and counts.
