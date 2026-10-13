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
