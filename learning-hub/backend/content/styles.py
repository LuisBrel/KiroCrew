"""The pre-generation choices a learner makes before the tutor writes anything.

Two read-only tables and nothing else: they shape the *brief* the tutor is given, so there is no
setting to store and no second source of truth to drift. ``api.settings()`` publishes both, exactly
the way it publishes ``delivery_presets``, so the GUI can only offer what this module knows.

``STYLE_PRESETS`` is the one place a named writing style is defined. Each entry carries the sentence
the tutor is given, and that sentence is a *method*, not a mood: it says what to do to the
explanation (put a concrete case first, stop and ask, work one example then fade) rather than
claiming that a learner "is" a kind of learner. ``principle`` names the evidence behind the wording
so a later edit can be checked against the research instead of against taste.

WHAT MUST NEVER APPEAR IN A BRIEF: the visual/auditory/kinaesthetic "learning styles" and the
meshing hypothesis (no supporting evidence -- Pashler et al. 2008), the "learning pyramid"/Dale's
cone percentages (fabricated), left-brain/right-brain learners, the goldfish attention span, the
Mozart effect, and background music or binaural beats (extraneous audio contradicts the coherence
principle). The style is matched to the material, never to a supposed learner type, and
``tests/test_content_styles.py`` refuses these terms so the rule cannot rot.

``LENGTHS`` is the one place "how long should this be" is defined, in counts the pipeline will
actually produce plus the spoken minutes those counts buy. Two honest rules travel with it: a short
listen repeated on another day beats one long listen (spacing), and a long track should be split by
a question rather than merely extended (segmenting; mind wandering rises within a sitting).
"""
from __future__ import annotations

#: A careful read-aloud pace, not a radio pace; used to turn a word budget into minutes.
WORDS_PER_MINUTE = 145

#: Per-kind counts per length. A narration scene or a podcast turn is one worker call and one cue,
#: so these numbers are also what the pipeline produces. The upper bounds stay well inside the
#: validators (narration 1-50 scenes, podcast 2-80 turns, slides 1-30).
LENGTHS = {
    "short": {
        "label": "Short",
        "blurb": "One idea, one picture, one question. Two minutes or so.",
        "narration": {"scenes": (3, 4), "words_per_scene": (60, 80)},
        "podcast": {"turns": (8, 10), "words_per_turn": (25, 40)},
        "slides": {"slides": (3, 4), "words_per_slide": (30, 50)},
        "note": "Builds recognition of one idea; it cannot teach a procedure or shift a belief.",
    },
    "medium": {
        "label": "Medium",
        "blurb": "A worked pass: the idea, an example, a check. Three to five minutes.",
        "narration": {"scenes": (5, 6), "words_per_scene": (80, 110)},
        "podcast": {"turns": (12, 16), "words_per_turn": (30, 50)},
        "slides": {"slides": (5, 8), "words_per_slide": (30, 60)},
        "note": "Enough for a procedure with the first steps faded, or one misconception repaired.",
    },
    "long": {
        "label": "Long",
        "blurb": "Two or three linked ideas and a comparison. Five to eight minutes.",
        "narration": {"scenes": (7, 8), "words_per_scene": (110, 140)},
        "podcast": {"turns": (18, 20), "words_per_turn": (40, 60)},
        "slides": {"slides": (9, 16), "words_per_slide": (30, 70)},
        "note": "Still one sitting: split it with a question rather than making it longer, and repeat "
                "it on another day if you want it to last.",
    },
}

#: Which table a create kind reads for its counts; the deck kinds have no spoken length.
LENGTH_KIND = {"narration": "narration", "podcast": "podcast", "video": "slides"}

#: The script kind the tutor actually writes for each create kind, which is what the interface
#: knows a maker by (a "video" creation is a "slides" script).
SCRIPT_OF_KIND = {"narration": "narration", "podcast": "podcast", "video": "slides"}


def length_keys():
    return tuple(LENGTHS)


#: The count unit and the per-unit word budget for each table a length speaks in.
_UNITS = {"narration": ("scenes", "words_per_scene"), "podcast": ("turns", "words_per_turn"),
          "slides": ("slides", "words_per_slide")}


def minutes_for(kind, key):
    """The spoken minutes a length buys for *kind* as ``(low, high)``, or ``()`` when it says nothing.

    Derived from the word budget rather than asserted, and shared with ``length_line`` below, so the
    estimate the picker SHOWS and the sentence the tutor is GIVEN can never disagree about the same
    choice -- the failure mode when an interface rounds its own copy of a number.
    """
    table = LENGTH_KIND.get(kind)
    row = LENGTHS.get(key)
    if not table or not row:
        return ()
    unit, per = _UNITS[table]
    low, high = row[table][unit]
    words_low, words_high = row[table][per]
    return (round(words_low * low / WORDS_PER_MINUTE, 1),
            round(words_high * high / WORDS_PER_MINUTE, 1))


def length_view():
    """The table the GUI renders: what each length means, the counts it produces, and -- crucially --
    the finished sentence per kind, so the interface composes the brief by picking a string from here
    rather than by re-stating this module's wording in JavaScript."""
    return {key: {"label": row["label"], "blurb": row["blurb"], "note": row["note"],
                  "kinds": {kind: {name: list(pair) for name, pair in counts.items()}
                            for kind, counts in row.items() if kind in LENGTH_KIND.values()},
                  # The minutes, keyed by the SCRIPT kind the interface works in, so a chip can say
                  # "about 3-5 minutes" from the server's own numbers rather than computing its own.
                  "minutes": {SCRIPT_OF_KIND[kind]: list(m)
                              for kind in LENGTH_KIND if (m := minutes_for(kind, key))},
                  "sentences": {SCRIPT_OF_KIND[kind]: length_line(kind, key)
                                for kind, table in LENGTH_KIND.items() if table in row}}
            for key, row in LENGTHS.items()}


def length_line(kind, key):
    """The sentence that turns a length into counts the tutor can follow, or '' for no opinion.

    Ranges are written the way a person would say them, and the minutes are derived from the word
    budget rather than asserted, so the brief cannot promise a length the script cannot deliver.
    """
    table = LENGTH_KIND.get(kind)
    row = LENGTHS.get(key)
    if not table or not row:
        return ""
    counts = row[table]
    unit, per = _UNITS[table]
    low, high = counts[unit]
    words_low, words_high = counts[per]
    minutes = minutes_for(kind, key)
    return (f"Length: {low} to {high} {unit}, about {words_low} to {words_high} words each -- roughly "
            f"{minutes[0]} to {minutes[1]} minutes spoken. {row['note']} ")


#: The named writing styles. ``brief`` is the sentence the tutor receives when the style is chosen;
#: ``ask`` is the shorter clause the "explain it differently" variant has always used, kept verbatim
#: so an existing link reads exactly as it did; ``principle`` names the evidence behind the wording.
#: The seven with ``"variants": True`` are the ids ``variants.link`` accepts.
STYLE_PRESETS = {
    "analogy": {
        "label": "With an analogy",
        "blurb": "A familiar picture before each new term",
        "ask": "using an everyday analogy",
        "brief": "Open each segment with one everyday picture before you name the idea: say what it "
                 "is like in plain words, then give the technical term in the same breath, and say "
                 "where the comparison stops working. Use a different picture each time; never "
                 "reuse one analogy for two ideas.",
        "principle": "Concreteness fading (Fyfe, McNeil, Son & Goldstone 2014) with the analogy's "
                     "limits made explicit (Gentner).",
        "variants": True,
    },
    "simpler": {
        "label": "In simpler words",
        "blurb": "The same idea in the plainest words that stay true",
        "ask": "in simpler words, as if I were meeting it for the first time",
        "brief": "Say it in the simplest words that are still correct, as if the listener were "
                 "meeting it for the first time: no term before it is needed, and every term that "
                 "must be used is defined in the same breath. Never drop a condition that makes the "
                 "idea true -- simplify the language, not the meaning.",
        "principle": "Reduce extraneous processing while keeping the essential processing "
                     "(Mayer & Moreno 2003).",
        "variants": True,
    },
    "step-by-step": {
        "label": "Step by step",
        "blurb": "One small step at a time, in the order you would do it",
        "ask": "step by step, one small step at a time",
        "brief": "Give one small step at a time, in the order a person would actually do it, and "
                 "say why each step is allowed before taking the next. Never merge two steps into "
                 "one sentence, and say which step the listener is on.",
        "principle": "Segmenting (Mayer) and explicit guidance before independent practice "
                     "(Rosenshine 2012).",
        "variants": True,
    },
    "visual": {
        "label": "As a picture",
        "blurb": "You picture it while you hear it",
        "ask": "as a picture or diagram I can see in my head",
        "brief": "For every idea you name, say what the listener should picture and where it sits "
                 "in that picture, using position and direction words such as left, above, inside, "
                 "flowing into. Keep one simple image per segment, and keep the words and the "
                 "picture describing the same thing at the same moment.",
        "principle": "Dual coding (Paivio & Csapo 1973) and spatial contiguity (Mayer's multimedia "
                     "principles).",
        "variants": True,
    },
    "story": {
        "label": "As a story",
        "blurb": "One running story to hang the ideas on",
        "ask": "as a short story",
        "brief": "Tell it as one continuous story with a person, a problem and what happens next. "
                 "Keep the technical words but attach each one to something the character does. Do "
                 "not stop the story to define terms; let the character use them.",
        "principle": "Narrative chaining improves ordered recall (Bower & Clark 1969), provided the "
                     "narrative does not add load that does not serve the idea (coherence).",
        "variants": True,
    },
    "socratic": {
        "label": "With questions",
        "blurb": "Teaches by asking, one question at a time",
        "ask": "by asking me questions that lead me to the idea",
        "brief": "Teach by asking: put one question at a time, then give the answer as if the "
                 "listener had replied. Let each question follow from the last answer, and make the "
                 "final question the one that matters most.",
        "principle": "Questioning that works at the edge of what the learner knows (Rosenshine "
                     "2012) and elaboration through being questioned (Chi).",
        "variants": True,
    },
    "exam-style": {
        "label": "As an exam answer",
        "blurb": "Answers written the way marks are earned",
        "ask": "as a model exam answer with the key points marked",
        "brief": "Write it in exam conditions: state the question, then the answer as a strong "
                 "candidate would write it, then the reason it earns the mark. Cover the same idea "
                 "twice in different forms, and say which form examiners reward.",
        "principle": "Practice testing and interleaving (Roediger & Karpicke 2006; desirable "
                     "difficulties).",
        "variants": True,
    },
    # ---- styles offered before generating that are not "explain it differently" variants ----
    "natural": {
        "label": "Natural",
        "blurb": "Plain, warm exposition: one idea at a time",
        "brief": "Explain it plainly and warmly, one idea at a time, in the order a learner needs "
                 "them rather than the order the source lists them. Say clearly when one idea ends "
                 "before the next begins.",
        "principle": "Segmenting and coherence: learner-paced steps, and nothing in the audio that "
                     "does not serve the idea (Mayer & Moreno 2003).",
    },
    "one-idea": {
        "label": "One idea at a time",
        "blurb": "Short segments, one idea each, no second term yet",
        "brief": "Give one idea per segment and stop there. Keep each segment to a few short "
                 "sentences and never introduce a second new term before the first has been used "
                 "once in plain words.",
        "principle": "Segmenting: learner-paced small steps beat one continuous stream (Mayer; "
                     "Mayer & Moreno 2003).",
    },
    "flag-what-matters": {
        "label": "Flag what matters",
        "blurb": "Says what to keep and what can wait",
        "brief": "Say plainly which one or two things matter most here and why, repeat the key term "
                 "unchanged at the start and the end of the segment, and say what can safely be "
                 "ignored for now.",
        "principle": "Signalling and coherence (Mayer's multimedia principles).",
    },
    "worked-example": {
        "label": "Show me, then I try",
        "blurb": "One full worked example, then you finish it",
        "brief": "For each new method, first walk through one complete worked example out loud, "
                 "saying every step and why it is taken. Then give a very similar example and stop "
                 "just before the last step so the listener finishes it. Only after that describe a "
                 "fresh problem the listener could try alone.",
        "principle": "The worked-example effect with faded practice (Sweller & Cooper 1985; "
                     "Rosenshine 2012).",
    },
    "self-explanation": {
        "label": "Say it back to me",
        "blurb": "Leaves beats for you to explain it yourself",
        "brief": "After each idea, ask the listener to say in their own words why that is true, and "
                 "leave a short silence for the answer. Then give one sentence of a model answer "
                 "and move on. Never answer your own question immediately.",
        "principle": "Self-explanation improves understanding beyond reading alone (Bisra et al. "
                     "2018).",
    },
    "ask-first": {
        "label": "Ask before you tell",
        "blurb": "A question first, then the answer",
        "brief": "Before explaining anything, ask one short question the listener probably cannot "
                 "answer yet, pause, then give the answer. At the end of each segment ask one "
                 "question about what was just said before moving on.",
        "principle": "Retrieval practice produces more durable retention than restudying (Roediger "
                     "& Karpicke 2006).",
    },
    "misconception": {
        "label": "Fix what I've got wrong",
        "blurb": "Names the common mistake, then repairs it",
        "brief": "Begin with the wrong idea a beginner usually holds, stated fairly and in its "
                 "strongest form. Say clearly why it fails, using a case where it gives the wrong "
                 "answer. Then give the correct idea and name what changed.",
        "principle": "Refutation text: naming the misconception before the correction works "
                     "(Schroeder & Kucera 2022, g = 0.41).",
    },
    "two-hosts": {
        "label": "Two hosts push back on each other",
        "blurb": "Two hosts test each idea against a challenge and settle it",
        # The disagreement is about the idea and only where the course leaves room for it: an argument
        # the sources do not support is worse than no argument, and an argument about whether the
        # subject is worth learning is the framing that produced "convince me it is not heavy maths".
        "brief": "Write the two hosts pushing back on each other on purpose: Host A states the common "
                 "view or the tempting shortcut, Host B answers with what the course actually says, and "
                 "each replies to the other's last point instead of reading a script. Keep the "
                 "disagreement about the idea, never about whether the subject is worth learning, and "
                 "let them agree wherever the course is unambiguous. End with what both now agree on "
                 "and what is still open.",
        "principle": "Argumentation and learning by teaching: being questioned and corrected "
                     "demands retrieval and repair (Chi; Chase et al. 2009).",
    },
    "radio-feature": {
        "label": "Radio feature",
        "blurb": "A concise audio story with a question, one worked idea and a callback",
        "brief": "Write a concise radio feature, not an unbounded conversation. Open with one concrete "
                 "listener situation and the single question this episode answers. Use no greeting, "
                 "small talk, self-introduction or apology. Develop exactly one central idea through "
                 "one explanation, one worked or concrete example, one misconception tested aloud, and "
                 "one transfer question. Let the second host interrupt only to expose a real confusion "
                 "or ask for the missing reason. Cut repeated definitions, restated roadmaps and a "
                 "second full recap. Close by resolving the opening situation in one sentence, stating "
                 "one takeaway, and asking one question the listener can answer aloud.",
        "principle": "Segmenting and signalling reduce extraneous processing; retrieval and "
                     "self-explanation make the listen active (Mayer; Dunlosky et al. 2013).",
    },
}

#: How many styles one brief may carry. Three complementary methods (say concrete-first, segment,
#: then check) compose; more than three stops being a method and becomes a wish list, and the tutor
#: has to hold all of it in mind while writing. Refused with a labelled error, never truncated
#: silently.
MAX_STYLES = 3

#: What a brief gets when the learner has not chosen, and the length it gets for the same reason.
#: Analogy (concrete before abstract) is the app's own long-standing advice and the one method that
#: helps an unseen idea land in audio; a learner can add to it or clear it in the panel.
DEFAULT_LENGTH = "medium"
#: Nothing is picked for the learner. The three always-on methods are already in every brief, and a
#: chip shown as chosen would claim a choice they never made (and cannot remove). "analogy" used to
#: sit here -- it is baseline now, so pre-selecting it only ever produced a duplicate.
DEFAULT_STYLES = ()


#: The style ids ``variants.link`` accepts -- the seven the tutor engine already proposes.
VARIANT_KEYS = tuple(key for key, row in STYLE_PRESETS.items() if row.get("variants"))


#: What the picker OFFERS, in the table's own order. Everything else in ``STYLE_PRESETS`` stays
#: reachable, so cutting a row from here removes a *choice* and never a method: the seven rows carrying
#: ``variants`` are ids an existing "explain it differently" link already names, and ``ALWAYS_ON``
#: travels in every brief without being chosen at all. The list is short on purpose -- fifteen chips
#: asked a learner to design their own lesson before they had seen one, and several taught the same
#: thing under two names (step-by-step and one-idea-at-a-time are both segmenting).
PICKER = ("simpler", "visual", "story", "worked-example", "self-explanation", "ask-first", "two-hosts",
          "radio-feature")

#: The methods every brief already carries, so nobody has to choose them and nobody can omit them.
#: Three is the ceiling: an always-on sentence lengthens every brief and can fight the style beside it.
#: These three earn it because each is the best-replicated rule in its family -- segmenting (Rey et al.
#: 2019), signalling the key point (Schneider et al. 2018) and one concrete analogy for the hardest
#: idea (Alfieri et al. 2013) -- and because they contradict neither each other nor any chip below.
ALWAYS_ON = ("one-idea", "flag-what-matters", "analogy")


def style_kinds(key):
    """Which kinds a style can be used for: a two-host method is podcast-only, everything else speaks."""
    return ["podcast"] if key in ("two-hosts", "radio-feature") else ["narration", "podcast"]


#: How a script of each kind has to be written, in the words the tutor is given. These are not
#: choices: every brief of that kind carries them, because they are the difference between teaching
#: audio and a conversation that only sounds like teaching. Researched 2026-10-13; the evidence, and
#: what is inference rather than evidence, is recorded in docs/MEDIA_WRITING_RULES.md.
#:
#: Two complaints put them here. The two-host episode came out as an argument about whether the
#: subject was hard to learn -- "convince me it is not heavy maths" -- which teaches nothing, so the
#: questioner is now a stand-in for a beginner rather than a sceptic, and that framing is named as
#: forbidden. And both kinds were too flat to listen to: the vividness rules (second person, concrete
#: verbs, one contrast or surprise per segment) plus a delivery preset per turn are what give the
#: voices somewhere to go, now that a podcast turn can carry one.
KIND_RULES = {
    "podcast": (
        "Write it as a teaching conversation, not a debate and not a pitch. Host A is the Learner "
        "Stand-In: A asks the authentic question a beginner really has and says the common wrong model "
        "out loud, and never argues about whether the subject is worth learning; Host B explains, in "
        "turns of two to four sentences. Keep one central question and no more than three teaching "
        "beats; omit greetings, host introductions, repeated section headings and repeated summaries. "
        "Open with a two-line roadmap that names the one question this "
        "episode answers. One idea per segment, each segment under about two minutes, with a signpost "
        "sentence as each one starts. Introduce every idea in this order: name it, say why it matters, "
        "define it plainly, walk one worked example, and only then give the notation. Include at least "
        "one wrong model, and A has to SAY the wrong thing in A's own words before B answers it -- "
        '"so the sum must settle", "that is the same thing surely" -- because a host who only asks a '
        "naive question has not stated one; B then takes it seriously, breaks it with a specific "
        "counterexample, and gives the reason the right version is true. Include at least one aloud check where A says "
        "the idea back in their own words before you move on. Give turns a delivery preset where the "
        'mood changes -- "delivery": "lively" on the turns that build, "calm" where the idea needs care '
        '-- and a pause in seconds from 0 to 3 after a question or before a reveal ("pause": 0.8); one '
        "temperature for the whole episode is the thing to avoid. Speak in the second person, use "
        "concrete verbs, and put one vivid line in every segment -- a contrast, a concrete number, or a "
        "surprise. Close with one line of takeaway and one question for the listener to answer out "
        'loud. Never: "convince me", "why this is not hard", hype words (insane, mind-blowing, '
        "game-changing, unlock), or an apology for the subject being difficult."
    ),
    "narration": (
        "Ground every sentence in my course sources. First list the sources you will use -- three to "
        "six short bullets naming the guide section and the claim it contributes -- and then write only "
        "from that list: every definition, notation, number and claim must trace back to it. Name the "
        "source aloud at least once per scene, and never invent a definition, a number, or a claim that "
        "the course says something it does not. Where the course does not cover a part, say so plainly "
        "and label anything you add as outside the course; you have no internet, so never cite a source "
        "you cannot see. One idea per scene, each scene under about two minutes, each opening with a "
        "signpost and closing with one sentence of summary. Speak in the second person with concrete "
        "verbs, and put one vivid line in every scene -- a contrast, a concrete number, or a surprise. "
        "End with one question the listener should answer out loud, not with a thank-you."
    ),
}


def kind_rules(kind):
    """The sentences every brief of *kind* carries: how that kind of script has to be written."""
    return KIND_RULES.get(kind, "")


def always_lines(kind="narration"):
    """The sentences EVERY brief carries without being asked, or '' when none applies to *kind*.

    Deliberately not part of ``style_lines``: that one answers "what did the learner choose" and pins
    an unknown choice to '', so folding the baseline into it would make ``style_line("nonsense")``
    non-empty and quietly change what that function means. This answers a different question -- "what
    is always true of this brief" -- and the two can never be mistaken for each other.
    """
    keys = [key for key in ALWAYS_ON if key in STYLE_PRESETS and kind in style_kinds(key)]
    if not keys:
        return ""
    return "Always: " + " ".join(STYLE_PRESETS[key]["brief"] for key in keys) + " "


def style_view():
    """The table the GUI renders: what a learner picks, the one-line reason to pick it, and the same
    method sentence the tutor would be given -- published so the interface never restates the
    wording, and so a learner can read what a style actually asks for before choosing it."""
    return {key: {"label": row["label"], "blurb": row["blurb"], "brief": row["brief"],
                  "ask": row.get("ask"), "variants": bool(row.get("variants")),
                  "kinds": style_kinds(key),
                  # `picker` is what the Customize row offers; `always` is what every brief already
                  # carries without being chosen. A row may be neither: it stays in the table only
                  # because an existing "explain it differently" link already names it.
                  "picker": key in PICKER, "always": key in ALWAYS_ON}
            for key, row in STYLE_PRESETS.items()}


def style_line(key, kind="narration"):
    """The sentence a chosen style contributes to the tutor's brief, or '' when none was chosen."""
    return style_lines([key], kind)


def style_keys_for(kind):
    """The style ids that make sense for a *kind*, in the table's own order."""
    return tuple(key for key, row in STYLE_PRESETS.items()
                 if kind in style_kinds(key))


def style_lines(keys, kind="narration"):
    """The sentence(s) a set of chosen styles contributes to the brief, or '' when none applies.

    Several methods may be chosen at once, and they are written in the table's own order rather than
    the order they were clicked, so the same set always produces the same brief. A style written for
    two hosts is dropped for a single voice, and duplicates are counted once.
    """
    wanted = []
    for key in keys or ():
        # An always-on method is already in the brief (``always_lines``), so choosing it asks for
        # nothing new: keeping it here would say the same sentence twice. It stays a valid choice --
        # the record still stores it, and an old link still names it -- it is simply not repeated.
        if (key in STYLE_PRESETS and key in style_keys_for(kind) and key not in wanted
                and key not in ALWAYS_ON):
            wanted.append(key)
    chosen = [key for key in STYLE_PRESETS if key in wanted]
    if not chosen:
        return ""
    label = "Style" if len(chosen) == 1 else "Styles"
    return f"{label}: " + " ".join(STYLE_PRESETS[key]["brief"] for key in chosen) + " "


def defaults_view():
    """What the panel starts from, published so the interface has no opinion of its own: the default
    length, the default styles, the cap, the table's own order (so a brief reads the same however the
    chips were clicked) and the label a combined set is given."""
    return {"length": DEFAULT_LENGTH, "styles": [key for key in DEFAULT_STYLES if key in STYLE_PRESETS],
            "max_styles": MAX_STYLES, "order": list(STYLE_PRESETS),
            "label_one": "Style", "label_many": "Styles"}
