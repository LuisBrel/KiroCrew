# How to import a document and save an exact passage

**Documents & review** keeps three things apart: importing a document (its text becomes available), reading a page, and saving an exact passage with your own interpretation. Only that last step records that you inspected the material. It takes about 10 minutes and needs no model, network or KiroCrew account. Files are parsed locally.

## Goal

Import a document you are authorized to use, read a page, and save a passage that matches the page text exactly, together with what you think it means.

## Before you start

- You have the right to use the document. You will record that permission when you import it.
- A source record exists for it. In **Evidence**, under **Record an inspected source**, fill in **Source title** and **Source URL** and choose **Save**. The importer attaches every document to a source.
- The file is UTF-8 text (`.txt`), Markdown (`.md`) or PDF (`.pdf`), no larger than 8 MB. The host may set a lower limit.
- PDF needs the optional parser pinned in `requirements/documents.txt` (pypdf 5.9.0), installed into the interpreter that runs the app through a reviewed process. Text and Markdown need nothing extra.
- No job is active in the project. Saving a passage is refused while work is running.

## Steps

### Import

1. Open **Documents & review**. Under **Import authorized material**, choose the **Bibliographic source**.
2. Select the file in **UTF-8 text, Markdown, or PDF (up to 8 MB; host limits may be lower)**.
3. Under **Permission, license and acquisition provenance**, say why you may use it and where it came from (at least 10 characters).
4. Choose **Import locally**. The document appears under **Document versions** with its page count, "available, not verified", and its SHA-256.

### Read a page

1. Under **Document versions**, choose **Read and select a passage**.
2. Pick a **Page**. A text or Markdown file is one page; a PDF has one page per PDF page.

### Save an exact passage

1. Copy the passage from the page text into **Exact passage copied from this page**. It must match character for character, including spaces and line breaks.
2. Leave **Starting character offset (leave blank to locate a unique exact match)** empty if the passage occurs once on the page.
3. If it occurs more than once, enter its starting offset: the number of characters before it on that page, counting from 0. Characters are counted as whole characters, so an emoji or a maths symbol counts as one.
4. Under **Your interpretation, scope, and uncertainty**, write what the passage shows, its conditions, and what it does not establish (at least 10 characters).
5. Choose **Save exact passage and reading record**.

## What you should see

- The passage under **Recorded passages**, with its ID, the quotation, "Page N, characters start–end", and your interpretation.
- The linked source changes to access `provided_material`, with that passage and its location.
- Saving a passage raises the project's scope revision. Learning gates after checkpoint 1 and any pending approvals become stale, so plan runs after you finish quoting.
- Importing the same bytes for the same source again returns the existing version; a changed file becomes a new version.

## Common errors and fixes

- **Select an authorized document no larger than 8 MB.** -- No file is selected, or it is too large. Choose a smaller file or an extract.
- **Supported: UTF-8 .txt/.md and optional PDF text extraction.** -- Convert the file to text, Markdown or PDF.
- **PDF text extraction requires the optional reviewed pypdf dependency. Text import still works.** -- Install the pinned parser for the app's interpreter, or import a text version.
- **The isolated extraction worker cannot import the reviewed optional pypdf dependency.** -- The parser is installed somewhere the isolated worker cannot see. Install it for the interpreter that runs the app.
- **Text extraction failed or exceeded limits. Review the original document; images/scans are not OCR processed.** -- The file is scanned, encrypted, over 300 pages, over one million characters, or not valid UTF-8. Use a text-based or smaller version.
- **The exact passage is not on this page.** -- Recopy from the page shown, or pick the right **Page**.
- **The passage occurs more than once. Specify its starting character offset.** -- Enter the offset as in step 3.
- **Quote does not match the selected character offsets exactly.** -- The offset is wrong. Clear it if the passage is unique, or recount.
- **Restore the archived project first.** -- Restore it in **Data & recovery**.
- **Pause or cancel active work first.** -- Wait for the running job, or pause or cancel it in **Research runs**.

## Where to go next

- Screen the source and review claim support: [SCREENING_CLAIM_SUPPORT.md](SCREENING_CLAIM_SUPPORT.md).
- Find sources first: [CROSSREF_LOOKUP.md](CROSSREF_LOOKUP.md).
- Use approved document pages in a campaign: [CAMPAIGNS_SYNTHESIS.md](CAMPAIGNS_SYNTHESIS.md).
- What the importer does not do: [../KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md) and [../GUI_GUIDE.md](../GUI_GUIDE.md).

<!-- Verified against: ui/extensions.mjs:1,24-27,63-80,107,116; ui/app.mjs:248,510; backend/api.py:124-139,187-194; backend/documents.py:9-30; backend/evidence.py:42-86; backend/admission.py:31-35; tools/document_worker.py:18-56; requirements/documents.txt (Research Studio 0.5.1) -->
