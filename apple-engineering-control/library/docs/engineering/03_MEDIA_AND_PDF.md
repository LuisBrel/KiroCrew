# Media and PDF pipeline
Sources: A32, A33. The report artifact under `examples/` is an illustrative Python-generated target, not output from a completed iOS renderer.

## Import/capture
Use the system PhotosPicker for explicitly selected images; it does not require unrestricted camera-roll access. Request camera permission only for an implemented in-app camera and only when the user taps it. No microphone, GPS or contacts permission is needed for V1. Import originals to managed storage with bounded concurrency, inspect decoded dimensions to limit decompression abuse and preserve EXIF orientation in the display transform.

Keep original media distinct from export derivatives. Default external derivatives strip GPS metadata; inform the user about any retained metadata or visible addresses/faces. Do not alter photographs to invent evidence. A future annotation layer stores vector overlays separately from originals, with an undo history.

## PDF contract
Create an immutable validated `ReportSnapshot` from a saved job. Require the user to address missing assets; do not silently mark a report complete. Use vector text plus bounded-resolution image derivatives, a content rectangle, page header/footer, and stable section order. Before/after images should fit together where possible; otherwise label the continued observation explicitly.

Measure all text with the chosen fonts and actual available width. Split long paragraphs into measured lines; split large observations into continued blocks before calling the portable page packer. A block taller than a page is an error, not permission to clip it. Support Unicode through a real text-layout/font fallback strategy. Repeated export of the same snapshot and options should produce equivalent content/page structure; binary byte-for-byte identity is not required if PDF metadata timestamps differ.

Use `UIGraphicsPDFRenderer` or another justified native renderer on iOS; the macOS adapter can use AppKit/PDFKit where applicable. Do not render one enormous SwiftUI screenshot and call it a paginated document. Atomic export to a temporary file followed by preview/share avoids presenting partial output. Delete only generated temporary copies after their safe lifecycle, never originals.

## Golden fixtures
Empty job (blocked), one item, paired photos, many photos, long title/address, 20k-character note, RTL, emoji and non-Latin text, rotated image, unusually tall/narrow image, missing asset, 100-photo job, cancelled export. Check text extraction, counts, page boundaries, image orientation, page numbers and visual screenshots. Test printing/sharing to at least Files and Mail on real devices.

## Integrity language
Use “job report,” “recorded by,” and “user-entered job date.” Do not claim “court-proof,” “certified inspection,” “verified time/location,” “work completed” or a customer signature unless the relevant facts were explicitly recorded and the legal/technical basis has been reviewed.
