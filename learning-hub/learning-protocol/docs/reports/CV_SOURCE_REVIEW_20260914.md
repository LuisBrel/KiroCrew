# Computer Vision source review — 2026-09-14

Status: targeted source review across all five units; **not full factual certification**. Reviewed by Codex tutor_boundary, comparing existing authored content with supplied IU book 001-2024-1018. PDF page numbers count the cover; printed page = PDF page minus two. Original copyrighted PDFs remain ignored. No new external research was performed.

## Coverage and concrete change

All 16 guide section numbers/titles match the supplied contents (PDF page 5): Unit 1 has 3 sections; Unit 2 has 3; Unit 3 has 3; Unit 4 has 4; Unit 5 has 3. This checks route coverage, not every claim.

Fixed `/units/1/sections/2/summary`: the previous wording grouped mode with rank/order-based choices. The book distinguishes mode by frequency (PDF 42, printed 40) and rank selection by sorted position (PDF 44, printed 42). The summary now makes that distinction explicitly. A five-value counterexample is [1,1,2,3,4]: mode=1, median=2. Existing detailed explanation already made this distinction. All IDs preserved. Retained two short source passages and added claim `CV-MODE-VS-RANK-20260914`; no unrelated reviews upgraded.

## Source comparison by unit

| Unit | Selected supplied passages inspected | Findings and limits |
|---|---|---|
| 1: Vision Fundamentals | PDF16–24: retina/rods/cones; pinhole/lens; aperture, exposure, focal length; Bayer, ADC, RGB | Guide separates optical acquisition, transduction and interpretation; low-light/peripheral rods vs daylight colour/detail cones is consistent with PDF16. Aperture/shutter/gain are separated instead of treating gain as collecting more photons. Bayer two green sites and missing-component estimation are explained; RGB spatial/channel axes correct the book’s ambiguous dimension wording. |
| 2: Image Filtering | PDF32,38,42,44: course case; Fourier representation; mode and rank | Guide has all three section routes; mode/rank summary corrected as above. Fourier’s alternate spatial/frequency representation agrees in scope. Numerical DFT, padding and shift invariance need their existing separate technical checks, not blind copying of the book. |
| 3: Low-Level Vision | PDF49,52,58: blobs, derivatives, edge operators, corners introduction | Blob, edge and corner distinctions are present. Guide intentionally distinguishes Canny from zero-crossing methods; supplied text has misleading zero-crossing language. Existing Source_Reconciliation.md records this; this pass does not newly certify all derivative operators or invariance claims. |
| 4: High-Level Vision | PDF69,76,82,86: deep learning, classification, segmentation, detection | Guide distinguishes CNN as ANN, class vs pixel prediction, semantic vs instance labels. It does not repeat the book’s misleading ANN/CNN opposition or its DeepLabv3/v3+ conflation. These are existing declared corrections, not newly independently verified architecture claims. |
| 5: Video | PDF91,93,95: video axis, apparent flow, tracking identity, action-section vicinity | Time-axis and apparent-motion distinction agree with supplied descriptions. Guide separates observations, predictions and identities; action-label/intent caution remains visible. All three routes exist. Full action-recognition methods and evaluation examples remain outside this passage sample. |

## Original learner priorities

Human vision notes, rods/cones scenarios, pinhole/lens use cases, f-number, focal-length/FOV, acquisition tradeoffs, CCD/CMOS architecture, Bayer/demosaicing, sensor chain and H×W×C arithmetic are present in sections1.1–1.3. Source PDF19 expresses aperture diameter f/8; PDF20 connects long focal length to narrow view; PDF22 gives the 1R:2G:1B arrangement; PDF24 describes ADC and numeric RGB. Guide correctly qualifies 0–255 as eight-bit and separates raw mosaic sites from completed RGB channels.

Thin-lens exam procedures are an existing verified expansion using OpenStax evidence, not a formula directly recovered from the selected supplied camera pages. Source wording on focal length, generic sensor circuitry and shape is not a universal engineering definition. Likewise, CCD/CMOS performance must remain sensor-specific. No unsupported statement that one always has better quality/speed was added.

The learner’s “pp8/page10” referred to an older generated guide, whose page breaks change when rebuilt. Stable section and example IDs, not those old output page numbers, are used for traceability.

## Remaining review work (explicit)

- Every worked/practice/exam answer and explanatory analogy has not been semantically checked in this pass.
- Unit1: full optical sign conventions, FOV approximation conditions, sensor-specific readout exceptions, colour reconstruction artefacts and every bit-packing case need complete field reviews.
- Unit2: every convolution/correlation orientation, kernel normalization, DFT example and boundary condition requires its own evidence/oracle binding.
- Unit3: scale-normalized Hessian/LoG/DoG formulas, derivative signs, FAST arc variants, Harris/Shi–Tomasi and morphology examples need complete reviews.
- Unit4: all model architecture/version statements, training/evaluation assumptions, detection and segmentation comparisons need full primary-source checks.
- Unit5: flow assumptions, tracking assignment/occlusion cases, action model taxonomy and temporal evaluation examples need complete reviews.
- Supplementary slide decks and other supplied PDFs were inventoried, not fully reviewed here. No assertion that every illustration or source detail is reproduced.

Grounding audit after correction: valid, partial_review, publication_ready=false; 1538 teaching fields, 26 with complete recorded field review, 1512 remaining. These are structural inventory counts, not a percentage of factual truth. A useful exam study draft can still be delivered with this status disclosed; it must not be advertised as completely certified.

## Extended course-wide semantic pass

After the source sample, every section explanation, formula card, worked example, and practice/recall answer with its explanation/example was read for internal consistency. This is a semantic and arithmetic review, distinct from complete primary-source verification. All 28 worked examples were inspected; 27 numerical examples were independently recalculated in `output/cv-review/worked-example-oracle.json` (all pass), and the remaining action-order example was checked conceptually.

Additional fixes: split the combined aperture/FOV formula card into separate questions with sensor width a and full angle theta explicitly defined; state distant-focus/rectilinear conditions on the FOV card itself. Expanded CV-CLEAR-THIN-LENS-WORKED to show common denominators, reciprocal, substitution, numerator and denominator arithmetic, then an exact substitution check on separate lines.

| Section | Worked examples | Practice/recall answers | Semantic review focus |
|---|---:|---:|---|
| 1.1 The Human Visual System | 1 | 7 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 1.2 Pinhole and Lens Cameras | 4 | 9 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 1.3 Image Sensors | 2 | 11 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 2.1 Linear Shift Invariant Systems, Convolutions, and the Point Spread Function | 1 | 5 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 2.2 Fourier Transform and Spatial Frequency | 1 | 5 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 2.3 Common Image Filters | 1 | 5 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 3.1 Blobs | 1 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 3.2 Edges and Lines | 3 | 4 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 3.3 Corners and Points of Interest | 2 | 4 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 4.1 Deep Learning | 2 | 4 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 4.2 Image Classification | 1 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 4.3 Semantic Segmentation | 2 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 4.4 Object Recognition | 1 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 5.1 Fundamentals of Video Data, Motion, and Optical Flow | 2 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 5.2 Object Tracking | 2 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |
| 5.3 Action Recognition | 2 | 3 | Explained assumptions, formula/result consistency, example meaning and common confusions checked. |

No further numerical contradiction was found in this declared scope. Short answer keys still use compact arithmetic; the fully worked optics solution gives the exam-sheet expansion. Unit self-tests, global assessment, visual content, glossary, external architecture references and all implicit claims are not promoted by this pass. The earlier remaining-source-review list still applies, even where internal arithmetic now passed.

Final post-expansion grounding audit: valid partial_review, no errors; 1560 teaching fields, 26 completely recorded field reviews, 1534 unreviewed. The FOV card and split lens steps increase the field inventory without pretending to increase source certification. Receipt: `output/cv-review/grounding-final.json`.
