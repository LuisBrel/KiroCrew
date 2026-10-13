# How Learning Hub asks for teaching audio (two-voice podcast, single-voice narration)

Why this file exists: on 2026-10-13 the owner listened to two generated pieces and said what was
wrong with them, in these words --

1. the two-host podcast had come out as an argument about whether the subject was hard to learn
   ("convince me it is not heavy maths"), which teaches nothing;
2. the tones were "not vivid, energetic enough for the podcast to teach stuff";
3. the single-voice explainer explained *in the air* -- it should use the course's own material for
   the topic, or a real source, rather than a model's recollection.

All three were fair. This file records what changed, the evidence behind it, and -- just as
importantly -- what in it is a craft decision rather than a measured result.

## What changed, and where

- **`backend/content/styles.py` -> `KIND_RULES` / `kind_rules(kind)`.** Every brief of a kind now
  carries that kind's own writing rules. They are not a choice a learner makes and not a style chip:
  `create_resources.tutor_request` puts them in the sentence the tutor receives, so they cannot be
  forgotten, skipped, or clicked away. A kind with no rules of its own gets an empty string and its
  sentence is exactly what it always was.
- **The `two-hosts` chip is no longer a debate.** It used to ask for two hosts who "disagree at the
  start and settle it by the end", which is what produced complaint 1. It now asks them to push back
  on each other about the *idea*, to agree wherever the course is unambiguous, and never to argue
  about whether the subject is worth learning. Its label and blurb were rewritten to match.
- **Tone has a mechanism now, not only words.** `backend/content/scripts.py` accepted `pause` on a
  podcast turn but not `delivery`, even though `narration.line_hints` already returned both and
  `podcast.py` already passed them through to the narration backend. A turn can now carry a delivery
  preset (`"calm"`, `"warm"`, `"lively"`), so the tutor can give the two voices somewhere to go; the
  narration kind already worked this way per scene.
- `docs/ANIMATION.md` is the sibling of this file: it records the *visual* side of the same principle,
  that the app composites what it authored and does not pretend a model's invention is exact.

## The rules as implemented

**Two-voice podcast** (`KIND_RULES["podcast"]`): a teaching conversation, not a debate and not a
pitch; host A is the **Learner Stand-In** who asks the authentic beginner's question and says the
common **wrong model** out loud, and never argues about whether the subject is worth learning; host B
explains in turns of two to four sentences; a two-line roadmap naming **the one question** the
episode answers; **one idea per segment**, under about two minutes, each signposted; the order *name
it -> why it matters -> define it plainly -> worked example -> notation*; at least one wrong model
broken by a specific **counterexample** with the reason the right version is true; at least one
**aloud check** where A says the idea back before moving on; a delivery preset where the mood changes
and a pause after every question and before every reveal; second person, concrete verbs, one vivid
line per segment; a closing takeaway and one question for the listener to answer out loud. Forbidden:
`"convince me"`, `"why this is not hard"`, hype words, or apologising for the subject being difficult.

**Single-voice narration** (`KIND_RULES["narration"]`): ground every sentence in the course sources --
first list the sources as three to six bullets naming the guide section and the claim it contributes,
then write only from that list; trace every definition, notation, number and claim back to it; name
the source aloud at least once per scene; never invent, and never claim the course says something it
does not; where the course is silent, say so plainly and label added material as outside the course;
**no internet**, so no citing what cannot be seen; one idea per scene under about two minutes, each
signposted and closed with one sentence of summary; second person, concrete verbs, one vivid line per
scene; end with a question the listener answers out loud, not a thank-you.

## What the evidence actually supports

The rules are not taste dressed up as science, and they are not all science either. Each carries its
own standing:

- **The questioner must be a stand-in for a learner, not a sceptic.** Students learned more from
  dialogue videos than from monologue videos, and the advantage was carried by their own constructive
  and interactive behaviour rather than by the pleasantness of two voices; the learning happened in
  *conflict episodes*, where a plausible error is made and corrected
  ([Chi, Kang & Yaghmourian 2017](https://doi.org/10.1080/10508406.2016.1204546), on the
  [ICAP framework](https://doi.org/10.1080/00461520.2014.965823)). *Evidence, measured on video.*
- **A naive question is a feature, not a gimmick.** Experts predict what a novice needs badly -- the
  curse of expertise ([Fisher & Keil 2016](https://doi.org/10.1111/cogs.12280)) -- so a host who asks
  the beginner's question is doing work the expert host cannot do from memory. *Evidence.*
- **Saying it back aloud is where the illusion of understanding breaks.** People over-estimate their
  own grasp until they must explain out loud ([Rozenblit & Keil 2002](https://doi.org/10.1207/s15516709cog2605_1)),
  and self-explanation and elaborative interrogation are among the higher-utility techniques
  ([Dunlosky et al. 2013](https://doi.org/10.1177/1529100612453266)). *Evidence.*
- **The closing question is retrieval practice**, the highest-utility technique in the same review,
  and the reason the ending is a question rather than thanks
  ([Roediger & Karpicke 2006](https://pubmed.ncbi.nlm.nih.gov/26151629/)). *Evidence.*
- **Worked example before the rule, for a beginner.** The worked-example effect holds for novices and
  reverses for experts ([Bokosmaty, Sweller & Kalyuga 2015](https://doi.org/10.3102/0002831214549450)),
  which is why the concept order puts the example before the notation. *Evidence.*
- **A roadmap and signposts are not decoration**: advance organisers help meaningful learning
  ([Ausubel 1960](https://www.researchgate.net/publication/220040523)) and signalling and segmenting
  both have small positive effects, roughly 0.38 and 0.32-0.36 across meta-analyses. *Evidence, small
  effects -- trust the direction, not the size.*
- **Energy has a ceiling.** Adding interesting but irrelevant material ("seductive detail") *reduces*
  learning, so the forbidden-hype list is a learning rule and not a matter of taste; this is the
  coherence principle in the same multimedia literature that supports the rest of this section.
  *Evidence as a principle; the word list is our own.*
- **Vividness is a craft synthesis.** Teacher expressiveness and immediacy do matter, but **no source
  found here measured narration-style vividness for audio specifically**: second person, concrete
  verbs and one contrast or surprise per segment are a reasoned craft decision built on that evidence,
  not a trial result. *Opinion, anchored to evidence.*
- **"Dialogue beats monologue" was demonstrated for video**, with observers; extending it to a
  two-voice podcast is a strong and reasonable inference, not a measurement. *Inference.*

## What NotebookLM does, and where a lesson must differ

Google's own documentation describes Audio Overview as a two-host "deep dive" conversation **generated
from the sources you gave it**, with banter, four formats (Deep Dive, Brief, Critique, Debate), a
length choice, and an interactive mode -- and it states plainly that the output can be inaccurate and
can glitch ([Help](https://support.google.com/notebooklm/answer/16212820),
[launch note](https://blog.google/innovation-and-ai/products/notebooklm-audio-overviews/)). Its appeal
is real: two voices making a dense source sound conversational. Its limit is that it is a *summary* of
material the listener has already supplied.

A lesson has to do three things a summary need not: **name the source** in-voice, **work one example
to the end** rather than gesturing at the idea, and **make the listener produce something** (the
aloud check, the closing question). That is where our rules deliberately part company with it. The
commonly repeated details of its internal structure and its ten-to-twenty-minute length are **not**
documented by Google, so nothing here rests on them.

## What the rules changed, in a blind A/B (2026-10-14)

The obvious way to check a prompt change is to try it. One writer — the course tutor's own system
prompt, taken verbatim from `agents/math-analysis.json` — was handed the app's **old** podcast brief and
its **new** one, for the same topic ("Series: Definition and Convergence", section `s-1-2`), the same
length choice, and the same course material, with no commentary about which was which and no permission
to prefer either. Both scripts were then validated by the app's own `scripts.podcast()` and rendered
through the app's own path (the live engine, Serena and Ryan). Both takes are kept for listening in
`~/Desktop/lh-walkthrough/76-two-host-OLD-brief.*` and `76-two-host-NEW-brief.*`.

| what was asked for | old brief | new brief |
| --- | --- | --- |
| a delivery preset on any turn | **0 of 14** | **12 of 16** |
| a pause on any turn | **0 of 14** | **5 of 16** |
| a roadmap naming the one question | no | **yes** |
| an aloud check ("say it back") | no | **yes** ("Let me say it back: …") |
| closes with a question to answer out loud | no | **yes** |
| a counterexample for the wrong model | yes (the harmonic series) | **yes** ("its terms do shrink to zero, yet its partial sums grow past every bound") |
| a forbidden framing ("convince me", "not hard", hype) | none | none |
| spoken length | 4:22 | 5:54 |

Two honest readings of that table:

- **The rules arrive.** The same writer, given only the new brief, produced the roadmap, the aloud
  check, the closing question and per-turn delivery and pauses; the old brief produced none of them.
  Neither brief produced a forbidden framing, so the "convince me it is not heavy maths" the owner heard
  was the model's own invention rather than something the old brief asked for — which is exactly why the
  new one names it as forbidden instead of leaving it to chance.
- **One rule was only half-followed, and the rule was tightened because of it.** The brief said "A
  states it" of the wrong model; the writer put the naive *question* in A's mouth and let B name the
  wrong model ("it is the most common wrong model"). A model that only asks a question has not stated
  one, so the rule now says **A has to SAY the wrong thing in A's own words before B answers it** and
  gives examples of the shape. That is the whole point of testing a prompt against a real model.

What this does **not** prove: it is one sample from one writer, and it is not the app's tutor — the
tutor also carries tools, the resume state and the learner's own history. The app's own generated prose
still needs one real tutor turn to be seen (the owner's credits, not spent unasked).

### The same test for the single voice (2026-10-14)

The narration brief was put through the identical A/B: the tutor's system prompt verbatim, the old brief
(0.13.10) and the new one, the same section, both validated and rendered (`~/Desktop/lh-walkthrough/77-*`).
The result is **subtler than the podcast's, and for a good reason**.

| what was asked for | old brief | new brief |
| --- | --- | --- |
| a delivery preset per scene / a pause per scene | 6 of 6 / 6 of 6 | 6 of 6 / 6 of 6 (the old brief asked for these too) |
| names its sources aloud | **none** | **"Your guide, section 1.2, Series: Definition and Convergence", plus the two textbooks the guide cites (×4)** |
| says where the course is silent | once | not needed: it stayed inside the guide |
| a signpost per scene | yes | yes |
| closes with a question to answer out loud | **no** | **yes** |
| concrete numbers (the guide's own `1 + 1/4 + 1/16 = 4/3`) | no | **yes** |

**Why this one is less dramatic, which is itself the finding: the course tutor's own system prompt
(`agents/math-analysis.json`) already demands grounding** — "Use search_course_sources/read_course_source
for evidence", "never invent page citations". So the narration rules mostly *restate* a duty the agent
prompt already carried, and the old brief's script partly honoured it. The podcast rules added things no
system prompt had: the two-host shape, the Learner Stand-In, the forbidden framings, per-turn delivery —
which is why that A/B moved so much more. The lesson for the next prompt change: **put in the brief only
what the agent prompt does not already say**, or the brief grows without changing the output.

Two honest caveats about both A/Bs: the briefs I built for the test differ by one more thing than the
rules — the old one carries an explicit length line ("Length: 5 to 6 scenes, about 80 to 110 words each")
that the new one I assembled did not, so the word counts are not a controlled comparison (the structural
markers are: no length line asks for a source list, a signpost or a closing question). And my first pass
at the markers said the old script named its sources and the new one did not — the regex looked for "the
guide"/"the course" and the new script says "Your guide, section 1.2" and names two textbooks by title.
The table above is the corrected reading, made by reading both scripts.

## What the installed engines can actually do with a preset (measured 2026-10-14)

The rules above ask for a delivery preset per turn and a pause after every question. Whether that
reaches the learner is the *engine's* business, so it was measured: one fixed four-turn exchange,
rendered twice (every turn `calm`, then every turn `lively`), through the app's own podcast path, on
each engine this machine has, with every take probed for duration, words per second, levels, per-turn
SHA-256 and median pitch. Thirty-nine renders.

| engine | two hosts on this machine? | the preset changed… | identical repeats differ by |
| --- | --- | --- | --- |
| `qwen3-tts-local` (the configured one) | yes, 9 speakers | a **re-drawn performance**, not a tempo: per-turn durations moved either way (one turn 7.12 s → 4.56 s), and the preset sentence really does arrive per turn | **2.3×** on one turn across three identical runs (7.52 / 17.04 / 7.92 s) |
| `kokoro-mlx-local` | yes, but both usable voices are ~199 Hz apart by **0.0 semitones** | genuinely, as a knob: `speed` 0.95 → 1.1 is −9…−10 % per turn, and the sweep 0.70 / 1.00 / 1.30 is exactly proportional | to the millisecond (identical durations and sizes) |
| `chatterbox-mlx-local` | **no** as installed (one reference clip per language, so the app refuses "the same voice") | nothing: **`speed` is inert** — 0.70 / 1.00 / 1.30 gave identical durations, sizes and pitch, and the installed port's own documentation says it ignores it | identical |
| `higgs-mlx-local`, `voxcpm2-mlx-local` | **no** as installed (same one-clip reason) | with a measurement fixture, mixed and unstable | ±0.3–3.4 s per turn |
| `dia-mlx-local` (one pass) | yes, but not separately measurable (one mixed stream) | nothing: the preset sits inside its own noise, which is why the manifest now says turn delivery is not applied | 1.46 s spread on identical requests |

Two conclusions the app should act on, and one it should not:

- **The app is not the problem.** The preset sentence reaches `qwen3-tts-local` per turn (it is in the
  worker's own request file), and every turn's audio differs between runs. The engine **re-draws the
  performance** instead of changing tempo, which is why "the tones were not vivid enough" is partly an
  engine property rather than a prompt defect. A blunt, explicit job-level instruction *is* followed
  (fast 26.88 s vs slow 39.68 s for the same lines, 1.48×), so prose works when it is unmistakable.
- **Pace is a Kokoro-only promise on this machine**, and Kokoro's two usable voices are the same
  family at the same pitch — so a two-host episode on Kokoro would give the learner two hosts who
  sound alike. Nothing installed both varies pace per turn *and* keeps two distinct hosts. Which of
  those matters more is the owner's call, not the app's: hence no default was changed.
- Not acted on: Chatterbox's inert `speed` **is** acted on — the popup no longer offers a knob the
  engine ignores (the worker still receives it, so a port that starts honouring it needs no change
  here). And the one-pass Dia route now says in its manifest that per-turn presets and pauses are not
  applied, instead of dropping them silently.

## The honest position on "search the internet"

The owner's third question -- shouldn't the explainer use the course, or search? -- has two answers,
and the app takes the first now and leaves the second to a decision:

1. **The course itself is the source, and it is right there.** Every course ships a built study guide
   with its own sections, examples and notation, and the app already reads it. A script that traces
   its claims back to named sections is grounded, checkable and offline, which matters because this
   runs on the learner's own machine. A generation step that cannot see the source must never cite
   one, so "no internet" is written into the narration rules.
2. **Live browsing inside a generation is not the app's business.** An offline-first study app that
   silently fetched the web mid-render would be unauditable: no provenance, no review, and a citation
   the learner cannot check. The legitimate routes are the tutor's own tools (the learner asks a
   question in chat and the tutor uses what it has) and a *build-time* fetch whose provenance is
   recorded with the artifact -- which is what the app's own publication path already does for
   courses. That is the owner's call, not a default.

## What this file does not claim

- The rules raise the floor on what a tutor writes; they do not guarantee a good lesson. Every output
  stays a candidate until the learner listens to it.
- Effect sizes vary widely across the meta-analyses cited here, and the audio-specific claims are the
  weakest of the set. The rules are written to be *defensible*, not to promise a measured gain.
- **The one-pass Dia dialogue path ignores per-turn delivery.** It renders the whole exchange as one
  generation from its text, so a turn's delivery preset reaches the ordinary turn-taking path only.
  The manifest already says the Dia route is one generation with no measured turn times; this is the
  same limitation seen from the delivery side.
- Nothing here changes what the *engines* can do: a preset is only worth writing if the engine that
  reads it is the one installed for that course.
