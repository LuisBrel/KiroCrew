# Product requirements — FieldBrief V1
Status: proposed; market gate M0 not yet passed. Sources for market context: M01–M07. Requirements below are our product design, not competitor claims.

## Buyer and job
A solo property-maintenance professional finishes a small repair and needs to tell the landlord/property manager what was observed, what was done and what remains. Today’s alternative may be a messaging thread or a paid reporting app. We must improve the end-to-end job, not only caption writing.

## Core journey
Create job → describe site using a user-entered label → add observations → capture/import several photos into each observation → mark before/work/after → reorder → review report → export/share → back up local project.

## In scope
| ID | Requirement | Acceptance |
|---|---|---|
| P01 | Job basics: title, optional client/site label, job date | Required text validated; no forced location or contacts access |
| P02 | Observations: plain text, reusable phrases, status | Edit, duplicate and reorder without changing identity |
| P03 | Multiple images per observation | Batch import; cancellation; failed imports isolated and explained |
| P04 | Before/work/after grouping | Explicit user choice; no AI guesses, fake times or lost original |
| P05 | Predictable PDF | Sequential item numbers; readable notes; no clipping; repeatable snapshot |
| P06 | Sharing | Native preview/share to Files/Mail; cancellation does not mark delivered |
| P07 | Local persistence | Survives termination/relaunch; no silent resets on error |
| P08 | Backup/restore | Versioned self-contained archive; preview; non-destructive import; quotas/path checks |
| P09 | Paid unlock | StoreKit-verified non-consumable; restore/revocation handled; existing data accessible |
| P10 | Settings/help | Data deletion, backup, storage view, policy, support and purchase restore |
| P11 | Accessibility/localization | VoiceOver tasks, Dynamic Type, non-color cues, locale-safe dates and layout |
| P12 | Archive/search | Distinguish archive from delete; find by title/client/site; free limit counts active jobs |

## Explicitly excluded
AI-generated facts, remote inference, online account, team/cloud sync, certified inspections, building-regulation advice, e-signature validity claims, real-time client portal, quoting/invoicing/tax calculation, worker scheduling, automatic GPS, video, broad camera-roll scanning, subscriptions, Mac-native app, Android, external payment buttons for digital unlocks.

## Nonfunctional test targets (engineering targets, not promises)
Typical 30-photo job imports without an out-of-memory crash. A 100-photo fixture has a documented bounded-memory export path. Interruption leaves a valid prior or new saved state, never a half-written current store. First usable offline screen requires no network. Report preview must show all user-approved text or an explicit overflow/error. Backup restoration produces equivalent core records and matching asset checksums.

## Monetization boundary
Three active jobs free; unlimited active jobs plus customization in Pro. Archive/deletion can change the local limit; do not introduce hidden device tracking to enforce it. Reading, ordinary export, backup and deletion of existing data are never gated. Local-first gating is not tamper-proof and does not need to be.

## Owner questions to resolve before release
Name/seller/territory; whether iPad support passes the full test matrix; precise feature split; privacy policy contact and retention claims; selected report language and date conventions; update/support commitment. Default choices do not authorize contracts or publication.
