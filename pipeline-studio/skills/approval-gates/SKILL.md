---
name: approval-gates
description: The nine Luis gates of Pipeline Studio (G1-G9): what each covers, who prepares it, and how a gate is asked and recorded. Use whenever work reaches a decision only Luis can make.
---

# Approval gates

Nine decisions belong to Luis. Every studio agent names a gate by its exact label.
The director raises each gate; no agent passes one, and silence or an earlier broad
yes is never approval.

| Gate | Label | What it covers | Prepared by | Reversible |
|---|---|---|---|---|
| G1 | G1 Greenlight | the idea and treatment | studio-showrunner | yes |
| G2 | G2 Script lock | the locked script; for history and documentary only after the fact-check ledger signs off | studio-writer, studio-researcher | yes |
| G3 | G3 Look and character lock | style frames and reference sheets | studio-art-director, studio-character-designer | yes |
| G4 | G4 Paid call | any paid cloud call, one approval per call, with its quote | studio-generation-operator | no: money is spent |
| G5 | G5 Mac model install | any model download or install on the Mac Studio; never on the PC | studio-generation-operator, studio-sound | yes, but costs disk and time |
| G6 | G6 Final cut | the whole cut watched and listened to by Luis | studio-editor, studio-continuity-qa | yes |
| G7 | G7 Publish | upload, the altered-or-synthetic content answer and the schedule | studio-channel-manager, studio-packaging, studio-rights-provenance | no: public |
| G8 | G8 Likeness or voice clone | any real person's likeness or a cloned voice | studio-rights-provenance, studio-character-designer, studio-voice | yes until published |
| G9 | G9 Music or licensed asset | music or any licensed third-party asset | studio-sound, studio-rights-provenance | yes until published |

No gate: research, drafts, boards, shot specs, internal review, and local Mac runs of a
saved validated draft inside a greenlit project.

## How a gate is asked

1. The preparing role stops, writes its hand-off with `gates_checked` naming the label,
   and reports `work_report status=question`.
2. The director asks Luis one yes-or-no question: the label, what is decided, the
   evidence (files, quote, licence text, preview), and whether it can be undone.
3. The director records the answer in its ledger with the date. A no ends that path;
   pick another, never work around it.
4. G4: the quote and the approval are per call. A cloud cap Luis may set later does not
   remove the per-call question until he says so.
