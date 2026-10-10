#!/usr/bin/env python3
"""lint_post.py - Gate 3 of the linkedin skill: the deterministic post linter.

Contract
--------
This script mechanically enforces what can be checked without judgment: the ban
lists and formatting mechanics in ``references/linkedin/voice.md`` (sections 4a, 4b, 4c,
and 5). It is one half of the quality system. The other half -- the judgment
audit, scoring rubric, and AI-tell pass -- lives in
``references/linkedin/quality-gate.md`` and cannot be automated. Both are required;
neither substitutes for the other.

    python tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt

Exit codes
    0   no ERROR findings (WARN findings allowed, unless --strict)
    1   at least one ERROR finding (or any WARN under --strict)
    2   usage or IO error (missing path, unreadable file, path is a directory,
        unknown rule id passed to --explain)

Per references/linkedin/desk.md Gate 3: ERROR findings are blocking. WARN findings require a
one-line justification recorded in the brief, or a fix.

Source of truth
    references/linkedin/voice.md is authoritative for every banned string in this file.
    If the two disagree, voice.md wins and this file must be updated.

Deliberate deviation from a literal reading of voice.md section 4b
    voice.md bans its whole word list in body text. This linter splits that
    list in two, because a single list produces false positives that teach a
    writer to fight the tool:
      SLOP001 (ERROR) unambiguous hype and AI-tell vocabulary. No legitimate
              use in this voice.
      SLOP002 (WARN)  words voice.md bans *in a specific role* -- intensifiers
              ("very", "massive"), vague nouns ("space", "ecosystem"), filler
              adjectives ("crucial"). These have honest literal uses ("disk
              space", "financial leverage"), so the linter flags and the human
              decides.
    Everything in voice.md section 4b appears in one list or the other.

Lint the FORMATTED text (tools/linkedin/format_post.py output), not the source
draft: format_post turns **bold** / *italic* / lists / headings into what LinkedIn
shows, and this file judges that.

No network access. No file writes. Standard library only. Python 3.8+.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_post  # noqa: E402  one source for fonts, the styling budget and UTF-16 counting

# Keep output safe on consoles with a narrow default codepage (Windows cp1252).
for _stream in ("stdout", "stderr"):
    _s = getattr(sys, _stream, None)
    if _s is not None and hasattr(_s, "reconfigure"):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # pragma: no cover - very old/odd streams
            pass


# ===========================================================================
# CONSTANTS PORTED FROM references/linkedin/voice.md
# ---------------------------------------------------------------------------
# Edit voice.md first, then mirror the change here. voice.md is the source of
# truth for every string in this block.
# ===========================================================================

# --- voice.md section 4a: banned openers -----------------------------------
# Entries are (pattern, label) and are matched case-INSENSITIVELY, or
# (pattern, label, CASE_SENSITIVE) when the capitalization itself is the tell.
CASE_SENSITIVE = "case-sensitive"

BANNED_OPENERS = [
    (r"in today'?s\s+(rapidly\s+)?(evolving|changing)", "'In today's rapidly evolving...'"),
    (r"in the ever[- ]changing", "'In the ever-changing world of...'"),
    (r"let that sink in", "'Let that sink in.'"),
    (r"let me be blunt", "'Let me be blunt.'"),
    (r"let'?s be honest", "'Let's be honest.'"),
    (r"here'?s the thing", "'Here's the thing:'"),
    (r"here'?s what nobody", "'Here's what nobody tells you:'"),
    (r"i'?ll be honest", "'I'll be honest -'"),
    (r"hot take\b", "'Hot take:'"),
    (r"unpopular opinion", "'Unpopular opinion:'"),
    # voice.md 4a bans the news-flash opener "BREAKING". A bare /breaking\b/
    # also matches "breaking change", "breaking news out of", "record-breaking"
    # and "breaking the cache", which are ordinary technical English and the
    # single most likely false positive in the whole opener list. Require the
    # news-flash shape: all caps, or a following colon/dash, or standalone.
    (r"\bBREAKING\b", "'BREAKING' / news-flash opener", CASE_SENSITIVE),
    (r"\bbreaking\s*[:—-]\s*\S", "'Breaking:' news-flash opener"),
    (r"^\W*breaking\s*$", "'Breaking' as a standalone opener line"),
    (r"^\W*(thread|a thread)\b", "'Thread:' opener"),
    (r"^\W*psa\b", "'PSA:'"),
    (r"everyone is talking about|everyone'?s talking about", "'Everyone is talking about X. But...'"),
    (r"changed everything|changes everything", "'X just changed everything.'"),
    (r"\bis dead\b", "'X is dead.'"),
    (r"most people get (this|it) wrong", "'Most people get this wrong.'"),
    (r"^stop \w+ing\b.*\bstart \w+ing\b", "'Stop doing X. Start doing Y.'"),
    (r"^[A-Za-z]+\.$", "single-word-plus-period opener ('Wild.' 'Brutal.' 'Finally.')"),
]

# --- voice.md section 4a, used ANYWHERE in the post (ERROR) ---------------
# Section 4a is written as a list of banned *openers*, but these clichés are
# equally dead in paragraph four -- and a weak model that moves "Let that sink
# in." to the end has not fixed anything. Checked over the whole post.
BANNED_CLICHES_ANYWHERE = [
    "let that sink in", "let me be blunt", "let's be honest",
    "let us be honest", "here's the thing", "here is the thing",
    "here's what nobody", "here is what nobody", "hot take",
    "unpopular opinion", "most people get this wrong",
    "most people get it wrong", "everyone is talking about",
    "everyone's talking about", "everyone is hyping", "everyone's hyping",
    "nobody is talking about", "nobody's talking about",
    "no one is talking about", "changes everything",
    "changed everything", "changing everything",
    "let that marinate", "read that again",
]

# --- voice.md section 4d: banned claim shapes (ERROR) ---------------------
# Unsourced authority. The post must trace claims to a ledger row
# (references/linkedin/research-protocol.md); these phrasings assert a source instead
# of citing one.
BANNED_CLAIM_SHAPES = [
    (r"\bstudies show\b", "'studies show' - cite the study or drop the claim"),
    (r"\bstudies have shown\b", "'studies have shown' - cite the study"),
    (r"\bresearch (?:shows|indicates|suggests|proves)\b",
     "'research shows' - name the paper"),
    (r"\bexperts (?:say|agree|believe)\b",
     "'experts say' - name who, or drop it"),
    (r"\bsources say\b", "'sources say' - implies access you do not have"),
    (r"\bit'?s (?:well )?known that\b", "'it's known that' - by whom, from where"),
    (r"\beveryone knows\b", "'everyone knows' - assertion in place of a source"),
    (r"\bdata (?:shows|proves)\b", "'data shows' - which data, from where"),
    (r"\bthe data is clear\b", "'the data is clear' - state the data instead"),
    (r"\bsurveys show\b", "'surveys show' - name the survey"),
    (r"\bstatistics show\b", "'statistics show' - name the source"),
    (r"\bword on the street\b", "rumour presented as reporting"),
    (r"\brumor has it\b|\brumour has it\b", "rumour presented as reporting"),
]

# --- vacuity and throat-clearing (WARN) ----------------------------------
# voice.md section 3 ("no throat-clearing") and Law 3 (a tradeoff needs an
# owner). These phrases are where a post goes to avoid taking a position.
VACUITY = [
    "it depends on your use case", "it really depends", "it all depends",
    "no one-size-fits-all", "there's no one-size-fits-all",
    "both approaches have their place", "both have their place",
    "the key is to", "the key is", "time will tell",
    "only time will tell", "at the end of the day",
    "as many of you know", "as we all know", "it's worth noting that",
    "it is worth noting that", "needless to say", "let's dive in",
    "let us dive in", "worth exploring", "worth a read", "food for thought",
    "the possibilities are endless", "watch this space",
]

# --- voice.md section 4b, part 1: unambiguous hype (ERROR) -----------------
BANNED_WORDS_ERROR = [
    "game-changer", "game changer", "game-changing", "game changing",
    "revolutionary", "groundbreaking", "paradigm shift", "seismic",
    "unprecedented", "mind-blowing", "mind blowing", "jaw-dropping",
    "staggering", "bonkers", "insane", "mind-bending",
    "delve", "delve into", "dive deep", "deep dive", "unpack",
    "unlock", "unleash", "supercharge", "turbocharge",
    "harness the power", "utilize", "utilizing",
    "robust", "seamless", "seamlessly",
    "cutting-edge", "cutting edge", "bleeding-edge", "bleeding edge",
    "next-level", "next level",
    "elevate", "empower", "empowering",
    "tapestry", "symphony", "testament to",
    "plays a crucial role", "plays a vital role", "plays a pivotal role",
    "pivotal", "no-brainer", "no brainer",
    "low-hanging fruit", "move the needle", "circle back", "double-click on",
    "at the end of the day", "needless to say", "it goes without saying",
    "the bottom line is", "make no mistake", "buckle up", "here we go",
    "let that marinate", "chef's kiss", "this is the way",
    "sleeping on", "slept on", "goated", "nailed it",
    "crushing it", "killing it", "absolute unit",
    "the future is here", "welcome to the future",
]

# --- voice.md section 4b, part 2: context-dependent (WARN) -----------------
# voice.md bans these in a specific role (intensifier / filler / vague noun).
# Literal uses exist, so the human adjudicates.
BANNED_WORDS_WARN = [
    "absolutely", "truly", "deeply", "incredibly", "extremely", "very",
    "really", "literally", "massive", "huge", "crazy",
    "leverage", "leveraging", "transform", "transformative",
    "state-of-the-art", "journey", "landscape", "ecosystem", "realm",
    "crucial", "vital", "a must", "stands as", "serves as",
    "the space", "this space", "the ai space", "cooked",
]

# --- voice.md section 4c: banned structural patterns ----------------------
BANNED_STRUCTURES = [
    # The two halves usually sit in separate sentences, so the gap may contain
    # a period. Non-greedy and length-capped to keep it local.
    (r"\bit'?s not about\b[^\n]{1,80}?\bit'?s about\b",
     "\"It's not about X. It's about Y.\""),
    (r"\bit is not about\b[^\n]{1,80}?\bit is about\b",
     "\"It is not about X. It is about Y.\""),
    (r"\b(\w+)\s+(?:isn'?t|is not)\s+just\b[^.\n]{1,80}\bit'?s\b",
     "\"X isn't just Y - it's Z.\""),
    (r"(?:^|(?<=[.!?]\s))Not\s+[^.\n]{1,60}\.\s+Not\s+[^.\n]{1,60}\.\s+Just\s+",
     "triple-negation flourish (\"Not X. Not Y. Just Z.\")"),
    (r"\brepost if\b", "\"Repost if you agree.\""),
    (r"\btag someone\b", "\"Tag someone who needs this.\""),
    # Fake-dialogue framing (voice.md 4c): an unnamed authority figure asks a
    # question so the author can deliver a rehearsed answer.
    (r"\ba (?:CTO|CEO|VP|founder|client|recruiter|friend|colleague|manager|"
     r"director|engineer)\b[^.\n]{0,40}\b(?:asked|said|told|messaged|emailed)\b",
     "fake-dialogue framing (\"A CTO asked me last week: ...\")"),
    (r"\bthe room went (?:silent|quiet)\b",
     "the room-went-silent trope"),
    (r"\bi said (?:one word|nothing|two words)\b",
     "rehearsed-anecdote beat (\"I said one word.\")"),
    (r"\b(?:he|she|they) went (?:silent|quiet)\b",
     "the went-silent trope"),
    (r"\bon one hand\b[^\n]{0,200}?\bon the other hand\b",
     "on-one-hand/on-the-other symmetry with no position (Law 3)"),
]

# --- engagement bait (voice.md section 4c / Law 6) -------------------------
ENGAGEMENT_BAIT = [
    # "Thoughts?" is bait wherever it appears in this format, not only as a
    # standalone line, so the pattern is deliberately unanchored.
    (r"\bthoughts\s*\?", "'Thoughts?'"),
    (r"\bagree\s*\?", "'Agree?'"),
    (r"\bam i right\b", "'Am I right?'"),
    (r"\bcomment\s+[\"']?[A-Za-z]+[\"']?\s+(?:below|and i'?ll|for)\b", "comment-a-keyword bait"),
    (r"\bdm me for\b", "'DM me for'"),
    (r"\blink in bio\b", "'link in bio'"),
    (r"\bfollow me for\b", "'Follow me for...'"),
    (r"\bp\.?s\.?\s+follow\b", "'P.S. follow me'"),
    (r"\bdouble tap\b", "'double tap'"),
    (r"\bsmash that\b", "'smash that ...'"),
    (r"\bwho'?s with me\b", "'Who's with me?'"),
    (r"\blike and share\b", "'like and share'"),
]

# Real acronyms that may legitimately appear in all caps. Tokens containing a
# digit (P99, H100, INT8, FP16, GPT4) are always allowed and are not listed.
ACRONYM_ALLOWLIST = {
    "API", "APIS", "ASIC", "ASR", "ARXIV", "AWS", "BERT", "BF", "BLEU", "CLI",
    "CPU", "CPUS", "CUDA", "CNN", "DPA", "DPO", "EULA", "EOL", "FAQ", "FLOP",
    "FLOPS", "FPGA", "FSDP", "GDPR", "GGUF", "GPU", "GPUS", "HBM", "HELM",
    "HPC", "HTML", "HTTP", "HTTPS", "IEEE", "IOPS", "JAX", "JSON", "LLAMA",
    "LLM", "LLMS", "LORA", "LSTM", "MLOPS", "MMLU", "MOE", "NCCL", "NLP",
    "NOTE", "NPU", "NUMA", "NVLINK", "OCR", "ONNX", "OPENAI", "PCIE",
    # Conventionally-uppercase repository filenames, not shouting.
    "LICENSE", "NOTICE", "CHANGELOG", "CONTRIBUTING", "CITATION", "MANIFEST",
    "PFLOPS", "QLORA", "QPS", "RAG", "README", "RLHF", "ROCM", "RPS", "SDK",
    "SDKS", "SFT", "SLA", "SLO", "SOTA", "SSD", "TFLOPS", "TODO", "TOS",
    "TPS", "TPU", "TTFT", "TTS", "URL", "URLS", "VLLM", "VRAM", "YAML",
    "ZERO", "SGLANG", "TRITON", "GSM", "MATH", "SWE", "IFEVAL", "ARC",
    "HELLASWAG", "TRUTHFULQA", "MTEB", "CIFAR", "IMAGENET", "COCO", "RLVR",
    "GRPO", "PPO", "SIMD", "AVX", "AMD", "ARM", "RISC", "SRAM", "DRAM",
    "PYTORCH", "TENSORFLOW", "SLURM", "KUBERNETES",
}

HEDGES = [
    "might", "could", "perhaps", "arguably", "it seems", "sort of",
    "somewhat", "i think", "possibly", "maybe", "presumably",
]

TRANSITIONS = [
    "furthermore", "moreover", "in conclusion", "that being said",
    "with that said", "needless to say", "to summarize", "in summary",
    "first and foremost", "last but not least",
]

RELATIVE_DATES = [
    "last week", "this week", "next week", "yesterday", "recently",
    "just dropped", "just launched", "just released", "today", "tomorrow",
    "a few days ago", "the other day",
]

RHETORICAL_QUESTIONS = [
    r"so what does this mean\s*\?",
    r"why does this matter\s*\?",
    r"the result\s*\?",
    r"what does that mean\s*\?",
    r"sound familiar\s*\?",
    r"what'?s the catch\s*\?",
    r"the kicker\s*\?",
]

BASELINE_WORDS = ("vs", "versus", "compared", "comparison", "baseline",
                  "from", "than", "against", "up from", "down from",
                  "relative to", "over", "more for", "less for",
                  "instead of", "where it was", "was ")

# Emoji code point ranges. Chosen to include pictographs and to EXCLUDE
# ordinary typography: curly quotes (U+2018-201D), en/em dash (U+2013/2014),
# the degree sign (U+00B0), text arrows (U+2190-21FF), geometric shapes used
# as bullets (U+25A0-25FF), (c)/(R)/TM, and accented Latin letters.
EMOJI_RANGES = (
    (0x1F000, 0x1FAFF),   # pictographs, emoticons, transport, supplemental,
                          # regional indicators, enclosed letters used as emoji
    (0x2600, 0x27BF),     # misc symbols + dingbats (includes checkmarks, stars)
    (0x2B05, 0x2B07),     # arrow block used as emoji
    (0x2B1B, 0x2B1C),
    (0x2B50, 0x2B50),
    (0x2B55, 0x2B55),
    (0x203C, 0x203C),     # double exclamation
    (0x2049, 0x2049),     # interrobang
    (0x2934, 0x2935),
    (0x3030, 0x3030),
    (0x303D, 0x303D),
    (0x3297, 0x3299),
    (0xFE0F, 0xFE0F),     # variation selector-16 (emoji presentation)
)
SKIN_TONES = (0x1F3FB, 0x1F3FF)
ZWJ = "‍"
VS16 = "️"

INVISIBLES = {
    "​": "zero-width space",
    "‌": "zero-width non-joiner",
    "‍": "zero-width joiner",
    "﻿": "zero-width no-break space",
    "­": "soft hyphen",
    "⁠": "word joiner",
    "᠎": "Mongolian vowel separator",
    " ": "non-breaking space",
}

# Thresholds. These mirror references/linkedin/desk.md and references/linkedin/voice.md section 5.
LEN_MIN = 900
LEN_MAX = 1600
LEN_HARD_CAP = 3000
FOLD_CHARS = 200
HOOK_MAX = 220
MAX_HASHTAGS = 3
MAX_EMOJI = 1
MAX_LIST_ITEMS = 5
MAX_PARA_CHARS = 400
MAX_PARA_LINES = 4
AVG_SENTENCE_WORDS = 22
MAX_SENTENCE_WORDS = 40
MAX_HEDGES = 4
MAX_FIRST_PERSON = 6
MAX_EMDASH = 1
MAX_TRICOLON_LISTS = 1
STAIRCASE_RATIO = 0.60
STAIRCASE_RUN = 5


# ===========================================================================
# RULE REGISTRY
# ===========================================================================

ERROR = "ERROR"
WARN = "WARN"
INFO = "INFO"


def _make_output_safe():
    """Never crash while printing a finding.

    A Windows console defaults to cp1252, so echoing a flagged emoji or a smart
    quote raises UnicodeEncodeError and the script dies while reporting the very
    character it found. `errors="replace"` keeps the report readable and the exit
    code meaningful. No-op on a UTF-8 console.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except (ValueError, OSError):
            pass


_make_output_safe()


class Rule:
    def __init__(self, rule_id, severity, description, fix, rationale):
        self.id = rule_id
        self.severity = severity
        self.description = description
        self.fix = fix
        self.rationale = rationale


def _r(*args):
    rule = Rule(*args)
    RULES[rule.id] = rule
    return rule


RULES = {}

# Formatting / mechanics
_r("FMT001", ERROR, "Markdown syntax in the post body",
   "Run tools/linkedin/format_post.py on the source draft and lint its output; "
   "it converts **bold**, *italic*, lists and # headings. Other markup: delete it.",
   "LinkedIn's composer is a plain-text field. '**bold**', '## heading', "
   "'[text](url)' and backticks appear as those characters to every reader. "
   "See references/linkedin/voice.md section 5.")
_r("FMT002", ERROR, "Two or more consecutive blank lines",
   "Collapse to a single blank line between paragraphs.",
   "Multiple blank lines are the visual signature of a bot-formatted post and "
   "LinkedIn collapses them inconsistently across clients.")
_r("FMT003", ERROR, "More than %d hashtags" % MAX_HASHTAGS,
   "Keep 0-3 specific hashtags on their own line at the end.",
   "Hashtag walls read as reach-farming and suppress credibility with a "
   "technical audience. voice.md section 5.")
_r("FMT004", ERROR, "Post exceeds LinkedIn's %d character hard limit" % LEN_HARD_CAP,
   "Cut to under %d characters. Target %d-%d." % (LEN_HARD_CAP, LEN_MIN, LEN_MAX),
   "LinkedIn refuses to publish longer text; the composer silently truncates "
   "on some clients.")
_r("FMT005", ERROR, "Emoji misuse: more than %d emoji, an emoji in the hook, "
   "or an emoji used as a list marker" % MAX_EMOJI,
   "Remove the emoji. Default for this voice is zero.",
   "Emoji bullets are the loudest AI/engagement-farming tell on LinkedIn, and "
   "an emoji above the fold sets a tone the post cannot recover from. "
   "voice.md section 5.")
_r("FMT006", ERROR, "Unicode styling outside the allow-list or past the use-sparingly budget",
   "Only sans-serif bold, italic and bold-italic from format_post.py, at most %d runs and "
   "%d letters, never on a hashtag, mention or link."
   % (format_post.STYLE_BUDGET_RUNS, format_post.STYLE_BUDGET_CHARS),
   "Screen readers read each styled letter by its Unicode name, search does not match "
   "it, and rare alphabets render as boxes on some phones (formatting.md section 5).")
_r("FMT007", ERROR, "Invisible or layout-hack character",
   "Delete it. Use a normal space and a normal blank line.",
   "Zero-width and non-breaking characters are used to defeat formatting "
   "limits; they corrupt copy-paste and accessibility.")
_r("FMT008", ERROR, "Unfilled template placeholder left in the draft",
   "Replace the placeholder with the real value, or delete the line.",
   "A published '[NUMBER]' is unrecoverable. The draft file is what gets "
   "pasted verbatim.")
_r("FMT009", WARN, "Paragraph longer than %d lines or %d characters"
   % (MAX_PARA_LINES, MAX_PARA_CHARS),
   "Split it. 2-4 lines per paragraph.",
   "Long blocks are skipped on mobile, where most of the audience reads.")
_r("FMT010", WARN, "List with more than %d items" % MAX_LIST_ITEMS,
   "Cut to 5 items, or make it a carousel instead of a post.",
   "Past five items a reader stops reading and starts scanning; the post "
   "stops making an argument.")
_r("FMT011", WARN, "URL in the post body",
   "Move the link to the first comment and say so in the post.",
   "LinkedIn suppresses distribution on posts with outbound links. "
   "references/linkedin/post-anatomy.md covers the first-comment convention. Keep the "
   "link deliberately if the user accepts the reach cost.")

# Length / fold / hook
_r("LEN001", WARN, "Post outside the %d-%d character working range" % (LEN_MIN, LEN_MAX),
   "Under %d usually means the checkable specific is missing; over %d means "
   "two posts." % (LEN_MIN, LEN_MAX),
   "The working range is where a technical reader finishes the post and still "
   "gets a verifiable fact.")
_r("HOOK001", WARN, "Hook longer than %d characters" % HOOK_MAX,
   "Keep the fact in paragraph 1; move elaboration to paragraph 2.",
   "The fold cuts near %d characters on mobile. A hook that does not fit is "
   "read as a fragment." % FOLD_CHARS)
_r("HOOK002", WARN, "The fold falls mid-sentence",
   "End a sentence before character %d." % FOLD_CHARS,
   "A reader who never taps 'see more' should still have learned the fact.")
_r("HOOK003", ERROR, "Banned opener (voice.md section 4a)",
   "Open on the finding itself - a number, a quote, a clause.",
   "These openers are exhausted on LinkedIn and mark the post as generic "
   "within one line. voice.md section 6 gives replacements.")

# Slop / voice
_r("SLOP001", ERROR, "Banned hype or AI-tell vocabulary (voice.md section 4b)",
   "Replace with a measurement or a specific verb.",
   "This vocabulary is what the voice exists to avoid. 'Collapses' beats "
   "'significantly reduces'; a number beats both.")
_r("SLOP002", WARN, "Word voice.md bans in an intensifier/filler role "
   "(voice.md section 4b)",
   "If it is doing literal work ('disk space'), keep it and note why. If it "
   "is an intensifier, delete it.",
   "voice.md bans these in a role, not absolutely, so the call is the "
   "writer's. Deleting an intensifier almost always strengthens the sentence.")
_r("SLOP003", ERROR, "Banned structural pattern (voice.md section 4c)",
   "Rewrite the sentence to state the finding plainly.",
   "These constructions are rhetorical furniture. They signal a template, not "
   "a thought.")
_r("SLOP004", ERROR, "Engagement bait",
   "End with something to do, test, watch, or discount (Law 6).",
   "Bait trades the one asset this desk has - credibility with practitioners "
   "- for reactions from people who did not read the post.")
_r("SLOP012", ERROR, "Dead LinkedIn cliche anywhere in the post "
   "(voice.md section 4a)",
   "Delete the phrase. State the finding instead.",
   "voice.md section 4a lists these as banned openers, but they are equally "
   "exhausted in paragraph four. Moving 'Let that sink in.' to the end is not "
   "a fix, so the check covers the whole post.")
_r("CLAIM001", ERROR, "Unsourced-authority claim shape (voice.md section 4d)",
   "Name the source, or drop the claim. Every number needs a ledger row.",
   "'Studies show' and 'experts say' assert a source instead of citing one. "
   "references/linkedin/research-protocol.md requires each claim to trace to a Tier "
   "0/1 URL; these phrasings exist to avoid that.")
_r("SUB008", WARN, "Vacuity: the post avoids taking a position",
   "State which option you would pick and under what condition.",
   "Law 3 requires a tradeoff with an owner. 'It depends on your use case' is "
   "the shape a post takes when the research did not reach a conclusion.")
_r("SLOP005", WARN, "ALL-CAPS word used for emphasis",
   "Lowercase it. Add the acronym to the allowlist if it is a real acronym.",
   "LinkedIn has no bold, and caps is the wrong substitute. voice.md "
   "section 4c.")
_r("SLOP006", WARN, "More than %d em-dash reveal(s)" % MAX_EMDASH,
   "Keep at most one. Use a period for the others.",
   "The repeated em-dash drumroll is the single loudest AI tell in this "
   "format. voice.md section 4c.")
_r("SLOP007", WARN, "Rule-of-three list used more than %d time(s)" % MAX_TRICOLON_LISTS,
   "Keep one triple per post at most.",
   "'Faster, cheaper, smarter' is rhythm standing in for evidence. "
   "Heuristic: three comma-joined single words. May fire on legitimate lists.")
_r("SLOP008", WARN, "Tricolon of one-word sentences",
   "Merge into one sentence that says which metric moved and by how much.",
   "'Faster. Cheaper. Smarter.' carries no information. voice.md section 4c.")
_r("SLOP009", WARN, "Staircase formatting (one sentence per line)",
   "Group related sentences into paragraphs of 2-4 lines.",
   "The staircase is the default shape of engagement-farmed LinkedIn posts. "
   "voice.md section 5.")
_r("SLOP010", WARN, "Transition that announces structure",
   "Delete it. The next sentence still follows.",
   "'Furthermore' and 'In conclusion' are essay scaffolding, and a strong "
   "marker of generated prose.")
_r("SLOP011", WARN, "Rhetorical question used as structure",
   "Answer the question instead of asking it.",
   "'So what does this mean?' is filler that costs a line above the fold.")

# Substance proxies
_r("SUB001", WARN, "No digit anywhere in the post",
   "Add the number, price, latency, version, or line reference from the brief.",
   "A proxy, not proof: Law 1 requires one checkable specific, and in this "
   "beat that is almost always a number. A post with no digit usually means "
   "the research did not reach the draft.")
_r("SUB002", WARN, "Quantified claim without a stated baseline",
   "State what it is measured against: '3x faster than X at batch 1'.",
   "'10x faster' with no baseline is unverifiable, and voice.md section 4d "
   "bans round-number authority.")
_r("SUB003", WARN, "Relative date that will not survive the week",
   "Use an absolute date ('2026-07-14' or 'July 2026').",
   "Posts outlive their week and get read from search months later. Law 5.")
_r("SUB004", WARN, "Hedge density above %d" % MAX_HEDGES,
   "Keep the hedges that mark real uncertainty; cut the rest.",
   "Law 5 wants calibration, not mush. Hedging everything claims nothing.")
_r("SUB005", WARN, "First person used more than %d times" % MAX_FIRST_PERSON,
   "Cut to the instances that carry evidence ('I ran it', 'I was wrong').",
   "Unearned first person turns an analysis into a personal-brand post.")
_r("SUB006", WARN, "Same sentence-opening word 3 or more times",
   "Vary the openings. 'This... This... This...' reads as generated.",
   "Uniform sentence openings are a strong AI tell and flatten rhythm.")
_r("SUB007", WARN, "Sentence length: average above %d words or a sentence "
   "above %d words" % (AVG_SENTENCE_WORDS, MAX_SENTENCE_WORDS),
   "Split the long sentences. Vary length deliberately.",
   "Short-after-long is the only emphasis tool available in plain text. "
   "voice.md section 3.")


# ===========================================================================
# TEXT MODEL
# ===========================================================================

class Finding:
    __slots__ = ("rule_id", "severity", "line", "col", "message", "fix")

    def __init__(self, rule_id, line, col, message):
        rule = RULES[rule_id]
        self.rule_id = rule_id
        self.severity = rule.severity
        self.line = line
        self.col = col
        self.message = message
        self.fix = rule.fix

    def as_dict(self):
        return {
            "rule": self.rule_id,
            "severity": self.severity,
            "line": self.line,
            "col": self.col,
            "message": self.message,
            "fix": self.fix,
        }


_ABBREVIATIONS = [
    "vs.", "e.g.", "i.e.", "etc.", "approx.", "Fig.", "fig.", "No.", "no.",
    "Dr.", "Mr.", "Ms.", "Mrs.", "Prof.", "St.", "Inc.", "Ltd.", "Co.",
    "U.S.", "U.K.", "E.U.", "a.m.", "p.m.", "Sec.", "sec.", "App.", "app.",
]


class Post:
    """Parsed view of a draft: raw text, lines, paragraphs, sentences."""

    def __init__(self, text):
        # Strip a BOM if present; it is a file artifact, not authored content.
        if text.startswith("﻿"):
            text = text[1:]
        # Normalize line endings so line numbers and paragraph splits are
        # stable across Windows and POSIX drafts.
        self.text = text.replace("\r\n", "\n").replace("\r", "\n")
        self.lines = self.text.split("\n")
        self.paragraphs = self._paragraphs()
        self.sentences = self._sentences()

    # -- offsets ----------------------------------------------------------
    def pos(self, offset):
        """Return 1-indexed (line, col) for a character offset."""
        prefix = self.text[:offset]
        line = prefix.count("\n") + 1
        last_nl = prefix.rfind("\n")
        col = offset - last_nl if last_nl >= 0 else offset + 1
        return line, col

    # -- structure --------------------------------------------------------
    def _paragraphs(self):
        """List of (offset, text) for blank-line-separated blocks."""
        out = []
        offset = 0
        for block in re.split(r"\n[ \t]*\n", self.text):
            stripped = block.strip()
            if stripped:
                start = self.text.find(stripped, offset)
                if start < 0:
                    start = offset
                out.append((start, stripped))
                offset = start + len(stripped)
            else:
                offset += len(block) + 2
        return out

    def _sentences(self):
        """List of (offset, text). Decimals and abbreviations are masked so
        they do not create false sentence boundaries."""
        masked = re.sub(r"(\d)\.(\d)", "\\1\x00\\2", self.text)
        for abbr in _ABBREVIATIONS:
            masked = masked.replace(abbr, abbr.replace(".", "\x00"))
        out = []
        start = 0
        for match in re.finditer(r"[.!?]+(?=\s|$)", masked):
            end = match.end()
            chunk = self.text[start:end]
            if chunk.strip():
                lead = len(chunk) - len(chunk.lstrip())
                out.append((start + lead, chunk.strip()))
            start = end
        tail = self.text[start:]
        if tail.strip():
            lead = len(tail) - len(tail.lstrip())
            out.append((start + lead, tail.strip()))
        return out

    # -- derived stats ----------------------------------------------------
    @property
    def hook(self):
        return self.paragraphs[0][1] if self.paragraphs else ""

    def fold_preview(self):
        return self.text[:FOLD_CHARS]

    def word_count(self):
        return len(self.text.split())

    def emoji_spans(self):
        """List of (offset, cluster) for emoji, joining ZWJ/VS16/skin-tone
        sequences into a single cluster."""
        spans = []
        i = 0
        text = self.text
        n = len(text)
        while i < n:
            if _is_emoji_char(text[i]):
                start = i
                i += 1
                while i < n:
                    cp = ord(text[i])
                    if (text[i] in (ZWJ, VS16)
                            or SKIN_TONES[0] <= cp <= SKIN_TONES[1]):
                        i += 1
                    elif (i > start and text[i - 1] == ZWJ
                          and _is_emoji_char(text[i])):
                        i += 1
                    else:
                        break
                spans.append((start, text[start:i]))
            else:
                i += 1
        return spans

    def hashtags(self):
        return [(m.start(), m.group(0))
                for m in re.finditer(r"(?:(?<=\s)|^)#[A-Za-z][\w]*", self.text)]


def _in_ranges(cp, ranges):
    for low, high in ranges:
        if low <= cp <= high:
            return True
    return False


def _is_emoji_char(ch):
    cp = ord(ch)
    if ch in (ZWJ, VS16):
        return False
    return _in_ranges(cp, EMOJI_RANGES)


# ===========================================================================
# CHECKS
# ===========================================================================

def _add(findings, post, rule_id, offset, message):
    line, col = post.pos(offset)
    findings.append(Finding(rule_id, line, col, message))


# --- markdown -------------------------------------------------------------
_MD_PATTERNS = [
    (r"\*\*(?=\S)[^*\n]{1,300}?(?<=\S)\*\*", "bold (**text**)"),
    (r"__(?=\S)[^_\n]{1,300}?(?<=\S)__", "bold (__text__)"),
    (r"(?<![\w*])\*(?=\S)[^*\n]{1,300}?(?<=\S)\*(?![\w*])", "italic (*text*)"),
    (r"(?<![\w_/])_(?=\S)[^_\n]{1,300}?(?<=\S)_(?![\w_/])", "italic (_text_)"),
    (r"(?m)^#{1,6}[ \t]+\S", "ATX heading"),
    (r"!\[[^\]\n]*\]\([^)\n]{1,400}\)", "image"),
    (r"\[[^\]\n]{1,200}\]\([^)\n]{1,400}\)", "link ([text](url))"),
    (r"\[[^\]\n]{1,120}\]\[[^\]\n]{0,120}\]", "reference link"),
    (r"(?m)^[ \t]*```", "fenced code block"),
    (r"`[^`\n]{1,300}`", "inline code (backticks)"),
    (r"(?m)^[ \t]*>[ \t]", "blockquote"),
    (r"(?m)^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$", "horizontal rule"),
    (r"</?[a-zA-Z][a-zA-Z0-9]{0,20}(?:\s[^<>\n]{0,200})?/?>", "HTML tag"),
]


def check_markdown(post, findings):
    for pattern, label in _MD_PATTERNS:
        for m in re.finditer(pattern, post.text):
            snippet = m.group(0).replace("\n", " ")[:40]
            _add(findings, post, "FMT001", m.start(),
                 "markdown %s renders literally on LinkedIn: %r" % (label, snippet))


# --- openers --------------------------------------------------------------
def check_opener(post, findings):
    if not post.paragraphs:
        return
    first_line = ""
    offset = 0
    for i, line in enumerate(post.lines):
        if line.strip():
            first_line = line.strip()
            offset = sum(len(l) + 1 for l in post.lines[:i])
            break
    if not first_line:
        return
    for entry in BANNED_OPENERS:
        pattern, label = entry[0], entry[1]
        flags = 0 if len(entry) > 2 and entry[2] == CASE_SENSITIVE else re.IGNORECASE
        if re.search(pattern, first_line, flags):
            _add(findings, post, "HOOK003", offset,
                 "banned opener: %s" % label)
            return


# --- word lists -----------------------------------------------------------
def _phrase_regex(phrases):
    parts = []
    for p in sorted(phrases, key=len, reverse=True):
        escaped = re.escape(p).replace(r"\ ", r"[ \t]+").replace(r"\-", r"[-\s]")
        parts.append(escaped)
    return re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % "|".join(parts),
                      re.IGNORECASE)


_ERROR_WORD_RE = _phrase_regex(BANNED_WORDS_ERROR)
_WARN_WORD_RE = _phrase_regex(BANNED_WORDS_WARN)


def check_banned_words(post, findings):
    for m in _ERROR_WORD_RE.finditer(post.text):
        _add(findings, post, "SLOP001", m.start(),
             "banned hype word/phrase: %r" % m.group(0))
    for m in _WARN_WORD_RE.finditer(post.text):
        _add(findings, post, "SLOP002", m.start(),
             "voice.md bans %r in an intensifier/filler role" % m.group(0))


_CLICHE_RE = _phrase_regex(BANNED_CLICHES_ANYWHERE)
_VACUITY_RE = _phrase_regex(VACUITY)


def check_cliches(post, findings):
    """voice.md 4a phrases, checked over the whole post, not just line 1."""
    for m in _CLICHE_RE.finditer(post.text):
        _add(findings, post, "SLOP012", m.start(),
             "dead LinkedIn cliche: %r" % m.group(0))


def check_claim_shapes(post, findings):
    for pattern, label in BANNED_CLAIM_SHAPES:
        for m in re.finditer(pattern, post.text, re.IGNORECASE):
            _add(findings, post, "CLAIM001", m.start(),
                 "unsourced authority: %s" % label)


def check_vacuity(post, findings):
    for m in _VACUITY_RE.finditer(post.text):
        _add(findings, post, "SUB008", m.start(),
             "vacuous phrase: %r" % m.group(0))


def check_structures(post, findings):
    for pattern, label in BANNED_STRUCTURES:
        for m in re.finditer(pattern, post.text, re.IGNORECASE):
            _add(findings, post, "SLOP003", m.start(),
                 "banned structural pattern: %s" % label)


def check_bait(post, findings):
    for pattern, label in ENGAGEMENT_BAIT:
        for m in re.finditer(pattern, post.text, re.IGNORECASE):
            _add(findings, post, "SLOP004", m.start(),
                 "engagement bait: %s" % label)


def check_allcaps(post, findings):
    for m in re.finditer(r"\b[A-Z]{4,}(?:'S|s)?\b", post.text):
        token = m.group(0).rstrip("s").rstrip("'S").upper()
        if token in ACRONYM_ALLOWLIST or m.group(0).upper() in ACRONYM_ALLOWLIST:
            continue
        if any(ch.isdigit() for ch in m.group(0)):
            continue
        _add(findings, post, "SLOP005", m.start(),
             "ALL-CAPS emphasis: %r" % m.group(0))


# --- formatting -----------------------------------------------------------
def check_blank_lines(post, findings):
    for m in re.finditer(r"\n[ \t]*\n(?:[ \t]*\n)+", post.text):
        _add(findings, post, "FMT002", m.start(),
             "%d consecutive blank lines" % m.group(0).count("\n"))


def check_hashtags(post, findings):
    tags = post.hashtags()
    if len(tags) > MAX_HASHTAGS:
        offset = tags[MAX_HASHTAGS][0]
        _add(findings, post, "FMT003", offset,
             "%d hashtags found, maximum is %d" % (len(tags), MAX_HASHTAGS))


def check_length(post, findings):
    # LinkedIn's counter counts UTF-16 units: a styled letter or most emoji cost 2.
    n = format_post.utf16_len(post.text)
    if n > LEN_HARD_CAP:
        _add(findings, post, "FMT004", LEN_HARD_CAP,
             "%d UTF-16 units exceeds LinkedIn's %d limit by %d"
             % (n, LEN_HARD_CAP, n - LEN_HARD_CAP))
    elif n < LEN_MIN or n > LEN_MAX:
        _add(findings, post, "LEN001", 0,
             "%d characters is outside the %d-%d working range"
             % (n, LEN_MIN, LEN_MAX))


def check_emoji(post, findings):
    spans = post.emoji_spans()
    if not spans:
        return
    if len(spans) > MAX_EMOJI:
        _add(findings, post, "FMT005", spans[MAX_EMOJI][0],
             "%d emoji found, maximum is %d" % (len(spans), MAX_EMOJI))
    for offset, cluster in spans:
        if offset < FOLD_CHARS:
            _add(findings, post, "FMT005", offset,
                 "emoji %r inside the first %d characters (the hook)"
                 % (cluster, FOLD_CHARS))
        line_start = post.text.rfind("\n", 0, offset) + 1
        if not post.text[line_start:offset].strip():
            _add(findings, post, "FMT005", offset,
                 "emoji %r used as a list marker / line prefix" % cluster)


def check_style_abuse(post, findings):
    for message in format_post.disallowed_fonts(post.text):
        _add(findings, post, "FMT006", 0, message)
    report = format_post.styling_report(post.text)
    if (report["runs"] > format_post.STYLE_BUDGET_RUNS
            or report["chars"] > format_post.STYLE_BUDGET_CHARS):
        _add(findings, post, "FMT006", 0,
             "%d styled runs and %d styled letters; use sparingly: at most %d and %d"
             % (report["runs"], report["chars"], format_post.STYLE_BUDGET_RUNS,
                format_post.STYLE_BUDGET_CHARS))
    for token in report["in_tokens"]:
        _add(findings, post, "FMT006", post.text.find(token),
             "styled letters inside %r: not searchable or clickable" % token)


def check_invisibles(post, findings):
    text = post.text
    for i, ch in enumerate(text):
        if ch not in INVISIBLES:
            continue
        # A ZWJ between two emoji is part of an emoji sequence, not a hack.
        if ch == ZWJ:
            prev_ok = i > 0 and _is_emoji_char(text[i - 1])
            next_ok = i + 1 < len(text) and _is_emoji_char(text[i + 1])
            if prev_ok and next_ok:
                continue
        _add(findings, post, "FMT007", i,
             "invisible character U+%04X (%s)" % (ord(ch), INVISIBLES[ch]))


_PLACEHOLDER_PATTERNS = [
    r"\[[A-Z][A-Z0-9_ ]{2,60}\]",
    r"\[[^\]\n]{0,80}\b(?:TODO|TK|XXX|insert|INSERT|lorem ipsum)\b[^\]\n]{0,80}\]",
    r"<(?:insert|INSERT)[^>\n]{0,60}>",
    r"\b(?:TODO|XXX)\b",
    r"\blorem ipsum\b",
]


def check_placeholders(post, findings):
    for pattern in _PLACEHOLDER_PATTERNS:
        for m in re.finditer(pattern, post.text):
            _add(findings, post, "FMT008", m.start(),
                 "unfilled placeholder: %r" % m.group(0)[:40])


def check_paragraph_shape(post, findings):
    for offset, para in post.paragraphs:
        lines = para.count("\n") + 1
        if lines > MAX_PARA_LINES:
            _add(findings, post, "FMT009", offset,
                 "paragraph is %d lines (max %d)" % (lines, MAX_PARA_LINES))
        elif len(para) > MAX_PARA_CHARS:
            _add(findings, post, "FMT009", offset,
                 "paragraph is %d characters (max %d)"
                 % (len(para), MAX_PARA_CHARS))


_LIST_MARKER = re.compile(r"^[ \t]*(?:[-*•▪–]|\d{1,2}[.)])[ \t]+\S")


def check_lists(post, findings):
    run = 0
    run_start_line = 0
    offset = 0
    for idx, line in enumerate(post.lines):
        if _LIST_MARKER.match(line):
            if run == 0:
                run_start_line = idx
            run += 1
        else:
            if run > MAX_LIST_ITEMS:
                start = sum(len(l) + 1 for l in post.lines[:run_start_line])
                _add(findings, post, "FMT010", start,
                     "list has %d items (max %d)" % (run, MAX_LIST_ITEMS))
            run = 0
        offset += len(line) + 1
    if run > MAX_LIST_ITEMS:
        start = sum(len(l) + 1 for l in post.lines[:run_start_line])
        _add(findings, post, "FMT010", start,
             "list has %d items (max %d)" % (run, MAX_LIST_ITEMS))


def check_urls(post, findings):
    for m in re.finditer(r"(?:https?://|(?<![\w.])www\.)\S{2,}", post.text):
        _add(findings, post, "FMT011", m.start(),
             "URL in body: %r - LinkedIn suppresses reach on link posts"
             % m.group(0)[:50])


# --- hook / fold ----------------------------------------------------------
def check_hook(post, findings):
    hook = post.hook
    if not hook:
        return
    if len(hook) > HOOK_MAX:
        _add(findings, post, "HOOK001", post.paragraphs[0][0],
             "hook is %d characters; it will not fit above the ~%d-char fold"
             % (len(hook), FOLD_CHARS))
    # The fold is only a problem when NOTHING completes above it. A post whose
    # hook ends at char 124 is correct even though the fold then cuts into
    # paragraph 2 -- the reader already got a whole thought. Fire only when no
    # sentence boundary exists in the visible window.
    if len(post.text) > FOLD_CHARS:
        window = post.text[:FOLD_CHARS]
        if not re.search(r"[.!?][\"')]?(?:\s|$)", window):
            _add(findings, post, "HOOK002", FOLD_CHARS,
                 "no sentence completes above the fold; the reader sees only "
                 "a fragment: %r" % window[-40:])


# --- substance ------------------------------------------------------------
def check_digits(post, findings):
    if not re.search(r"\d", post.text):
        _add(findings, post, "SUB001", 0,
             "no digit in the post - Law 1 wants one checkable specific")


_COMPARATIVE = re.compile(
    r"\b(?:faster|slower|cheaper|better|worse|higher|lower|more|less|"
    r"improvement|improves?|improved|gain|reduction|reduces?|reduced|"
    r"increase[sd]?|decrease[sd]?|speedup|speed-up|drop|jump|boost)\b",
    re.IGNORECASE)


# "2.4x your naive estimate" / "3x the previous build" state the baseline
# inline, immediately after the multiplier.
_INLINE_BASELINE = re.compile(
    r"\b\d+(?:\.\d+)?\s?x\s+(?:the|your|our|its|their|my|his|her|that|this|"
    r"a|an|last|previous|prior)\b", re.IGNORECASE)


def check_baseline(post, findings):
    """Flag comparative quantified claims with no baseline in reach.

    A bare measurement ("retrieval accuracy is 41% past 32k") is a fact and
    needs no baseline. A *comparison* ("3x faster", "41% better") is
    unverifiable without one -- voice.md section 4d bans round-number
    authority. An 'x' multiplier is always comparative; a percentage only when
    a comparative word shares the sentence.

    The baseline counts as stated if it appears in the same sentence, inline
    after the multiplier, or in the immediately preceding sentence -- writers
    routinely give the two figures in one sentence and the ratio in the next,
    which is good prose, not a missing baseline.
    """
    sentences = post.sentences
    for idx, (offset, sentence) in enumerate(sentences):
        window = sentence
        if idx > 0:
            window = sentences[idx - 1][1] + " " + sentence
        low = window.lower()
        if any(w in low for w in BASELINE_WORDS):
            continue
        if _INLINE_BASELINE.search(sentence):
            continue
        # Two compared quantities plus the ratio ARE the baseline: the writer
        # gave both figures and then named the ratio between them. Dates are
        # stripped first -- "2026-07-20" is not a quantity.
        undated = re.sub(r"\b\d{4}-\d{2}-\d{2}\b|\b(?:19|20)\d{2}\b", " ", window)
        figures = set(re.findall(r"\d+(?:[.,]\d+)?", undated))
        if len(figures) >= 3:
            continue
        m = re.search(r"\b\d+(?:\.\d+)?\s?x\b", sentence)
        if not m:
            pct = re.search(r"\b\d+(?:\.\d+)?\s?%", sentence)
            if pct and _COMPARATIVE.search(sentence):
                m = pct
        if not m:
            continue
        _add(findings, post, "SUB002", offset + m.start(),
             "comparative claim %r has no stated baseline nearby" % m.group(0))


def check_relative_dates(post, findings):
    for phrase in RELATIVE_DATES:
        for m in re.finditer(r"(?<![\w-])%s(?![\w-])" % re.escape(phrase),
                             post.text, re.IGNORECASE):
            _add(findings, post, "SUB003", m.start(),
                 "relative date %r - use an absolute date" % m.group(0))


def check_hedges(post, findings):
    hits = []
    for phrase in HEDGES:
        for m in re.finditer(r"(?<![\w-])%s(?![\w-])" % re.escape(phrase),
                             post.text, re.IGNORECASE):
            hits.append(m.start())
    if len(hits) > MAX_HEDGES:
        hits.sort()
        _add(findings, post, "SUB004", hits[MAX_HEDGES],
             "%d hedges (max %d) - calibration, not mush"
             % (len(hits), MAX_HEDGES))


def check_first_person(post, findings):
    hits = [m.start() for m in re.finditer(r"\bI\b", post.text)]
    if len(hits) > MAX_FIRST_PERSON:
        _add(findings, post, "SUB005", hits[MAX_FIRST_PERSON],
             "'I' appears %d times (max %d)" % (len(hits), MAX_FIRST_PERSON))


# Openings that signal the tell when repeated. "The" and "A" are ordinary
# English sentence starts and are excluded deliberately -- flagging them
# produces a warning on almost every well-written post, which teaches the
# writer to ignore the linter.
_TELL_OPENINGS = {
    "this", "that", "these", "those", "it", "there", "they", "we", "i",
    "but", "and", "so", "also", "however", "what", "why", "when",
}


def check_sentence_openings(post, findings):
    counts = {}
    for offset, sentence in post.sentences:
        m = re.match(r"[\"'(]*([A-Za-z']+)", sentence)
        if not m:
            continue
        word = m.group(1).lower()
        if word not in _TELL_OPENINGS:
            continue
        counts.setdefault(word, []).append(offset)
    for word, offsets in counts.items():
        if len(offsets) >= 3:
            _add(findings, post, "SUB006", offsets[2],
                 "%d sentences start with %r" % (len(offsets), word))


def check_sentence_length(post, findings):
    if not post.sentences:
        return
    lengths = [(off, len(s.split())) for off, s in post.sentences]
    avg = sum(n for _, n in lengths) / float(len(lengths))
    if avg > AVG_SENTENCE_WORDS:
        _add(findings, post, "SUB007", 0,
             "average sentence is %.1f words (max %d)" % (avg, AVG_SENTENCE_WORDS))
    for offset, n in lengths:
        if n > MAX_SENTENCE_WORDS:
            _add(findings, post, "SUB007", offset,
                 "sentence is %d words (max %d)" % (n, MAX_SENTENCE_WORDS))


# --- rhythm ---------------------------------------------------------------
def check_emdash(post, findings):
    hits = [m.start() for m in re.finditer(r"—|(?<=\s)--(?=\s)", post.text)]
    if len(hits) > MAX_EMDASH:
        _add(findings, post, "SLOP006", hits[MAX_EMDASH],
             "%d em-dash reveals (max %d)" % (len(hits), MAX_EMDASH))


def check_tricolon_list(post, findings):
    hits = [m.start() for m in re.finditer(
        r"\b([a-z]{4,}), ([a-z]{4,}),? and ([a-z]{4,})\b", post.text)]
    if len(hits) > MAX_TRICOLON_LISTS:
        _add(findings, post, "SLOP007", hits[MAX_TRICOLON_LISTS],
             "%d rule-of-three lists (max %d)" % (len(hits), MAX_TRICOLON_LISTS))


def check_tricolon_fragments(post, findings):
    for m in re.finditer(
            r"(?:^|(?<=[.!?]\s)|(?<=\n))([A-Z][a-z]+)\.\s+([A-Z][a-z]+)\.\s+([A-Z][a-z]+)\.",
            post.text):
        _add(findings, post, "SLOP008", m.start(),
             "tricolon of one-word sentences: %r" % m.group(0).replace("\n", " "))


def check_staircase(post, findings):
    paras = post.paragraphs
    if len(paras) < 3:
        return
    single = 0
    run = 0
    worst_run = 0
    run_offset = 0
    worst_offset = paras[0][0]
    for offset, para in paras:
        n_sentences = len([s for s in re.split(r"(?<=[.!?])\s+", para) if s.strip()])
        one_line = "\n" not in para
        if n_sentences <= 1:
            single += 1
        if n_sentences <= 1 and one_line:
            if run == 0:
                run_offset = offset
            run += 1
            if run > worst_run:
                worst_run = run
                worst_offset = run_offset
        else:
            run = 0
    ratio = single / float(len(paras))
    if ratio > STAIRCASE_RATIO:
        _add(findings, post, "SLOP009", paras[0][0],
             "%d of %d paragraphs are a single sentence (%.0f%%)"
             % (single, len(paras), ratio * 100))
    elif worst_run >= STAIRCASE_RUN:
        _add(findings, post, "SLOP009", worst_offset,
             "%d consecutive single-line paragraphs" % worst_run)


def check_transitions(post, findings):
    for phrase in TRANSITIONS:
        for m in re.finditer(r"(?<![\w-])%s(?![\w-])" % re.escape(phrase),
                             post.text, re.IGNORECASE):
            _add(findings, post, "SLOP010", m.start(),
                 "structural signpost: %r" % m.group(0))


def check_rhetorical(post, findings):
    for pattern in RHETORICAL_QUESTIONS:
        for m in re.finditer(pattern, post.text, re.IGNORECASE):
            _add(findings, post, "SLOP011", m.start(),
                 "rhetorical question as structure: %r" % m.group(0))


CHECKS = [
    check_markdown, check_opener, check_banned_words, check_structures,
    check_cliches, check_claim_shapes, check_vacuity,
    check_bait, check_allcaps, check_blank_lines, check_hashtags,
    check_length, check_emoji, check_style_abuse, check_invisibles,
    check_placeholders, check_paragraph_shape, check_lists, check_urls,
    check_hook, check_digits, check_baseline, check_relative_dates,
    check_hedges, check_first_person, check_sentence_openings,
    check_sentence_length, check_emdash, check_tricolon_list,
    check_tricolon_fragments, check_staircase, check_transitions,
    check_rhetorical,
]


def lint(text):
    """Return (post, findings) sorted by position."""
    post = Post(text)
    findings = []
    for check in CHECKS:
        check(post, findings)
    findings.sort(key=lambda f: (f.line, f.col, f.rule_id))
    return post, findings


# ===========================================================================
# REPORTING
# ===========================================================================

class Colors:
    def __init__(self, enabled):
        self.error = "\033[31m" if enabled else ""
        self.warn = "\033[33m" if enabled else ""
        self.dim = "\033[2m" if enabled else ""
        self.bold = "\033[1m" if enabled else ""
        self.off = "\033[0m" if enabled else ""


def stats(post, findings):
    lengths = [len(s.split()) for _, s in post.sentences]
    return {
        "chars": len(post.text),
        "words": post.word_count(),
        "lines": len(post.lines),
        "paragraphs": len(post.paragraphs),
        "sentences": len(post.sentences),
        "avg_sentence_words": round(sum(lengths) / float(len(lengths)), 1) if lengths else 0.0,
        "longest_sentence_words": max(lengths) if lengths else 0,
        "emoji": len(post.emoji_spans()),
        "hashtags": len(post.hashtags()),
        "errors": sum(1 for f in findings if f.severity == ERROR),
        "warns": sum(1 for f in findings if f.severity == WARN),
        "fold_chars": FOLD_CHARS,
        "fold_preview": post.fold_preview(),
        "folded": len(post.text) > FOLD_CHARS,
    }


def render_text(path, post, findings, opts, colors):
    out = []
    st = stats(post, findings)
    header = "%s%s%s" % (colors.bold, path, colors.off)
    out.append(header)

    shown = [f for f in findings
             if not (opts.quiet and f.severity != ERROR)]
    if shown:
        for f in shown:
            tint = colors.error if f.severity == ERROR else colors.warn
            out.append("  %s%-5s%s %-7s %d:%-3d %s  |  fix: %s"
                       % (tint, f.severity, colors.off, f.rule_id,
                          f.line, f.col, f.message, f.fix))
    else:
        out.append("  no findings")

    if not opts.quiet:
        per_rule = {}
        for f in findings:
            per_rule[f.rule_id] = per_rule.get(f.rule_id, 0) + 1
        out.append("")
        out.append("  %s--- fold preview (first %d chars) ---%s"
                   % (colors.dim, FOLD_CHARS, colors.off))
        for line in st["fold_preview"].split("\n"):
            out.append("  | %s" % line)
        out.append("  %s--- %s ---%s"
                   % (colors.dim,
                      "see more" if st["folded"] else "end of post (no fold)",
                      colors.off))
        out.append("")
        out.append("  INFO  chars=%d words=%d lines=%d paragraphs=%d sentences=%d"
                   % (st["chars"], st["words"], st["lines"],
                      st["paragraphs"], st["sentences"]))
        out.append("  INFO  avg_sentence=%.1fw longest_sentence=%dw emoji=%d hashtags=%d"
                   % (st["avg_sentence_words"], st["longest_sentence_words"],
                      st["emoji"], st["hashtags"]))
        if per_rule:
            counts = " ".join("%s=%d" % (k, v) for k, v in sorted(per_rule.items()))
            out.append("  INFO  by_rule  %s" % counts)

    verdict = "FAIL" if st["errors"] else ("PASS (with warnings)" if st["warns"] else "PASS")
    tint = colors.error if st["errors"] else (colors.warn if st["warns"] else "")
    out.append("  %sSUMMARY  %d ERROR, %d WARN  ->  %s%s"
               % (tint, st["errors"], st["warns"], verdict, colors.off))
    return "\n".join(out)


def render_json(path, post, findings):
    return {
        "file": path,
        "stats": stats(post, findings),
        "findings": [f.as_dict() for f in findings],
    }


# ===========================================================================
# CLI
# ===========================================================================

def read_source(path):
    """Return text or raise SystemExit(2) with a clear message."""
    if os.path.isdir(path):
        sys.stderr.write("lint_post.py: %s is a directory, not a draft file\n" % path)
        raise SystemExit(2)
    if not os.path.exists(path):
        sys.stderr.write("lint_post.py: no such file: %s\n" % path)
        raise SystemExit(2)
    try:
        with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:
        sys.stderr.write("lint_post.py: cannot read %s: %s\n" % (path, exc))
        raise SystemExit(2)


def cmd_list_rules():
    print("%-8s %-8s %s" % ("RULE", "SEVERITY", "DESCRIPTION"))
    print("-" * 100)
    for rule_id in sorted(RULES):
        rule = RULES[rule_id]
        print("%-8s %-8s %s" % (rule.id, rule.severity, rule.description))
    print("")
    print("%d rules. Use --explain <RULE_ID> for the rationale and fix." % len(RULES))
    return 0


def cmd_explain(rule_id):
    key = rule_id.strip().upper()
    if key not in RULES:
        sys.stderr.write("lint_post.py: unknown rule id %r\n" % rule_id)
        near = [r for r in sorted(RULES) if r.startswith(key[:3])]
        if near:
            sys.stderr.write("  did you mean: %s\n" % ", ".join(near))
        sys.stderr.write("  run --list-rules for all %d rules\n" % len(RULES))
        return 2
    rule = RULES[key]
    print("%s  [%s]" % (rule.id, rule.severity))
    print("")
    print("WHAT      %s" % rule.description)
    print("FIX       %s" % rule.fix)
    print("")
    print("WHY       %s" % rule.rationale)
    return 0


def build_parser():
    p = argparse.ArgumentParser(
        prog="lint_post.py",
        description="Gate 3 of linkedin: lint a LinkedIn draft against "
                    "references/linkedin/voice.md.",
        epilog="Exit 0 = no ERROR findings. Exit 1 = blocking findings. "
               "Exit 2 = usage/IO error.")
    p.add_argument("paths", nargs="*", metavar="DRAFT",
                   help="draft file(s), e.g. ../../data/linkedin/drafts/my-slug.txt")
    p.add_argument("--stdin", action="store_true",
                   help="read the post from stdin instead of a path")
    p.add_argument("--json", action="store_true", dest="as_json",
                   help="machine-readable report on stdout")
    p.add_argument("--quiet", action="store_true",
                   help="show ERROR findings only, no stats block")
    p.add_argument("--strict", action="store_true",
                   help="treat WARN findings as blocking (exit 1)")
    p.add_argument("--no-color", action="store_true", help="disable ANSI color")
    p.add_argument("--list-rules", action="store_true",
                   help="print the rule registry and exit")
    p.add_argument("--explain", metavar="RULE_ID",
                   help="print one rule's rationale and fix, then exit")
    p.add_argument("--self-test", action="store_true",
                   help="run the embedded fixture suite and exit")
    return p


def main(argv=None):
    opts = build_parser().parse_args(argv)

    if opts.list_rules:
        return cmd_list_rules()
    if opts.explain:
        return cmd_explain(opts.explain)
    if opts.self_test:
        return run_self_test()

    sources = []
    if opts.stdin:
        sources.append(("<stdin>", sys.stdin.read()))
    for path in opts.paths:
        sources.append((path, read_source(path)))

    if not sources:
        sys.stderr.write("lint_post.py: no draft given. "
                         "Pass a path or --stdin. See --help.\n")
        return 2

    colors = Colors(enabled=not opts.no_color
                    and not opts.as_json
                    and hasattr(sys.stdout, "isatty")
                    and sys.stdout.isatty())

    reports = []
    blocking = False
    for path, text in sources:
        post, findings = lint(text)
        st = stats(post, findings)
        if st["errors"] or (opts.strict and st["warns"]):
            blocking = True
        if opts.as_json:
            reports.append(render_json(path, post, findings))
        else:
            reports.append(render_text(path, post, findings, opts, colors))

    if opts.as_json:
        print(json.dumps({"reports": reports,
                          "strict": bool(opts.strict),
                          "blocking": blocking},
                         indent=2, ensure_ascii=False))
    else:
        print("\n\n".join(reports))

    return 1 if blocking else 0


# ===========================================================================
# SELF TEST
# ===========================================================================

# A clean reference post used by several fixtures. Kept in The Second Look
# voice so the suite proves the linter accepts good writing, not just that it
# rejects bad writing.
CLEAN_POST = (
    "The new open-weights release ships a 128k context window, and the model "
    "card puts retrieval accuracy at 41% past 32k tokens.\n"
    "\n"
    "That figure is in the appendix, not the announcement. The headline number "
    "is the context length, which is the easy half of the claim. Every long "
    "context model has to answer the second half, and this one publishes it.\n"
    "\n"
    "Reading the eval_harness.py config explains the gap: retrieval is scored "
    "on a single needle per document, inserted at a uniform random depth. "
    "Production traffic asks for several facts at once, so 41% is an upper "
    "bound on what a support-ticket workload sees.\n"
    "\n"
    "Cost moves the same way. Uncached input is priced at $0.55 per million "
    "tokens vs $0.11 for the cached path.\n"
    "\n"
    "The generous reading is fair: publishing a weak retrieval number at all "
    "is more transparency than the two nearest comparables offer, and 41% on a "
    "hard split beats a marketing page with no split. I would still size the "
    "context window at 32k for anything user-facing, because that is where the "
    "published curve stops being flat.\n"
    "\n"
    "If you are evaluating it, run your own document mix through the harness "
    "before trusting either number. It took about ten minutes on 2026-07-20.\n"
    "\n"
    "#LLMInference"
)

SLOP_POST = (
    "\U0001f6a8 This changes everything for AI agents.\n"
    "\n"
    "**The new framework is a total game-changer.**\n"
    "\n"
    "## Why it matters\n"
    "\n"
    "✅ Faster\n"
    "❌ No more bottlenecks\n"
    "\U0001f525 INSANE performance\n"
    "\n"
    "It's not about the model. It's about the workflow.\n"
    "\n"
    "This is truly revolutionary and will absolutely transform the space.\n"
    "\n"
    "10x faster. Thoughts? \U0001f447\n"
    "\n"
    "#AI #Tech #Innovation #Future #Agents #ML #LLM #Startups"
)


def _fixtures():
    """(name, text, must_fire, must_not_fire) - rule ids."""
    long_filler = ("The measured throughput is 1,240 tokens per second at batch "
                   "4, which the vendor page reports as 3,000 at batch 64. ")
    cases = []

    cases.append(("clean reference post", CLEAN_POST, [],
                  ["FMT001", "FMT002", "FMT003", "FMT004", "FMT005", "FMT006",
                   "FMT007", "FMT008", "HOOK003", "SLOP001", "SLOP003",
                   "SLOP004", "SLOP005", "SUB001", "LEN001"]))

    cases.append(("maximal slop post", SLOP_POST,
                  ["FMT001", "FMT003", "FMT005", "HOOK003", "SLOP001",
                   "SLOP003", "SLOP004"], []))

    # --- false-positive guards ------------------------------------------
    cases.append(("snake_case identifiers are not markdown italics",
                  "The flag is cost_per_million and the file is eval_harness.py. "
                  "Latency held at 120 ms across 3 runs on 2026-07-20.",
                  [], ["FMT001"]))

    cases.append(("uppercase repo filenames are not shouting",
                  "The LICENSE file changed in v2: clause 2 caps commercial use "
                  "at 700 million MAU, and the CHANGELOG does not mention it as "
                  "of 2026-07-20.",
                  [], ["SLOP005"]))

    cases.append(("acronym-heavy post is not shouting",
                  "The GPU serves 240 QPS at P99 of 180 ms. HBM bandwidth, not "
                  "FLOPS, is the limit for this LLM on 2026-07-20. The SDK ships "
                  "a CLI and a JSON schema, and the MMLU split is unchanged.",
                  [], ["SLOP005"]))

    cases.append(("one legitimate em dash is allowed",
                  "Uncached input costs $0.55 per million tokens — about 5x "
                  "the cached path, measured against the same prompt mix on "
                  "2026-07-20.",
                  [], ["SLOP006"]))

    cases.append(("baseline stated, so no SUB002",
                  "Throughput reached 1,240 tokens per second at batch 4, which "
                  "is 3.2x faster than the 385 vs the previous release measured "
                  "on the same host on 2026-07-20.",
                  [], ["SUB002"]))

    cases.append(("typography is not emoji",
                  "The vendor’s page says “72°C sustained” "
                  "and lists 2026-07-01–2026-07-20 as the window. Café "
                  "latency held at 12 ms vs 30 ms before.",
                  [], ["FMT005", "FMT006", "FMT007"]))

    # --- must-fire cases -------------------------------------------------
    cases.append(("emoji at position ~50 fires FMT005",
                  "The model card reports 41% retrieval accuracy past 32k, "
                  "which is \U0001f525 lower than the announcement implies, "
                  "measured vs the 8k split on 2026-07-20.",
                  ["FMT005"], []))

    cases.append(("exactly 3 hashtags is fine",
                  "Uncached input is priced at $0.55 per million tokens, up from "
                  "$0.11 on the cached path as of 2026-07-20.\n\n"
                  "#LLMInference #Evals #Pricing",
                  [], ["FMT003"]))

    cases.append(("4 hashtags fires FMT003",
                  "Uncached input is priced at $0.55 per million tokens, up from "
                  "$0.11 on the cached path as of 2026-07-20.\n\n"
                  "#LLMInference #Evals #Pricing #Agents",
                  ["FMT003"], []))

    # Built by padding to an exact length so the boundary is tested precisely.
    boundary_base = "Measured on 2026-07-20 vs the prior release. " + long_filler * 40
    assert len(boundary_base) > 3001, "boundary fixture filler is too short"
    cases.append(("3000 chars is at the boundary, not over",
                  boundary_base[:3000], [], ["FMT004"]))
    cases.append(("3001 chars fires FMT004",
                  boundary_base[:3001], ["FMT004"], []))

    cases.append(("double blank line fires FMT002",
                  "The price is $0.55 per million input tokens vs $0.11 cached.\n"
                  "\n"
                  "\n"
                  "Measured on 2026-07-20 against the same prompt mix.",
                  ["FMT002"], []))

    cases.append(("staircase fires SLOP009",
                  "The number is 41%.\n\nThat is lower than the claim.\n\n"
                  "It is in the appendix.\n\nNobody quotes it.\n\n"
                  "The gap is real.\n\nMeasured 2026-07-20.",
                  ["SLOP009"], []))

    cases.append(("no digit fires SUB001",
                  "The model card reports a retrieval score in the appendix "
                  "rather than the announcement, and the gap between the two is "
                  "the whole story for anyone sizing a context window.",
                  ["SUB001"], []))

    cases.append(("banned opener fires HOOK003",
                  "Here's the thing: uncached input is priced at $0.55 per "
                  "million tokens vs $0.11 cached, measured on 2026-07-20.",
                  ["HOOK003"], []))

    cases.append(("placeholder fires FMT008",
                  "Retrieval accuracy is [NUMBER] past 32k tokens vs the 8k "
                  "split, measured on 2026-07-20.",
                  ["FMT008"], []))

    cases.append(("zero-width character fires FMT007",
                  "Uncached input is $0.55​ per million tokens vs $0.11 "
                  "cached, measured on 2026-07-20.",
                  ["FMT007"], []))

    cases.append(("one sans-serif bold phrase from format_post passes",
                  "\U0001d5e7\U0001d5f5\U0001d5f2 price is $0.55 per million input tokens vs "
                  "$0.11 cached, measured on 2026-07-20.",
                  [], ["FMT006"]))
    cases.append(("styled hashtag fires FMT006",
                  "The price is $0.55 per million input tokens vs $0.11 cached, "
                  "measured on 2026-07-20.\n\n#\U0001d5d4\U0001d5dc",
                  ["FMT006"], []))
    cases.append(("four styled runs fire FMT006",
                  "\U0001d5ee one \U0001d5ef two \U0001d5f0 three \U0001d5f1 four: $0.55 "
                  "vs $0.11 measured on 2026-07-20.",
                  ["FMT006"], []))
    cases.append(("styled letters cost 2 UTF-16 units: 2,995 code points fire FMT004",
                  boundary_base[:2985] + "\U0001d5ee" * 10,
                  ["FMT004"], []))
    cases.append(("fake bold fires FMT006",
                  "\U0001d413he price is $0.55 per million input tokens vs "
                  "$0.11 cached, measured on 2026-07-20.",
                  ["FMT006"], []))

    cases.append(("six-item list fires FMT010",
                  "Six things changed in the 2026-07-20 release vs the prior "
                  "build:\n\n- one\n- two\n- three\n- four\n- five\n- six\n\n"
                  "The first is the only one that moves latency.",
                  ["FMT010"], []))

    cases.append(("body URL fires FMT011",
                  "The model card is at https://example.com/model-card and puts "
                  "retrieval at 41% past 32k vs the 8k split on 2026-07-20.",
                  ["FMT011"], []))

    cases.append(("tricolon fragments fire SLOP008",
                  "Throughput moved from 385 to 1,240 tokens per second vs the "
                  "prior build on 2026-07-20.\n\nFaster. Cheaper. Simpler.\n\n"
                  "The published curve stops being flat at 32k.",
                  ["SLOP008"], []))

    # --- noise-control guards (see check_baseline / check_hook /
    #     check_sentence_openings for why these must NOT fire) ------------
    cases.append(("a bare measured percentage needs no baseline",
                  "The model card puts retrieval accuracy at 41% past 32k "
                  "tokens, and that figure sits in the appendix.",
                  [], ["SUB002"]))

    cases.append(("a comparative percentage without a baseline fires SUB002",
                  "The model card claims retrieval accuracy is 41% better past "
                  "32k tokens, and that figure sits in the appendix.",
                  ["SUB002"], []))

    cases.append(("a bare 'x' multiplier without a baseline fires SUB002",
                  "The model card says the cached path runs 5x on the same "
                  "prompt mix, measured 2026-07-20.",
                  ["SUB002"], []))

    cases.append(("a baseline in the previous sentence satisfies SUB002",
                  "Uncached input is $0.55 per million tokens and the cached "
                  "path is $0.11. The launch post leads with the 5x gap.",
                  [], ["SUB002"]))

    cases.append(("an inline baseline after the multiplier satisfies SUB002",
                  "Price the agent workload at 2.4x your naive token estimate "
                  "until you have measured retries yourself on 2026-07-20.",
                  [], ["SUB002"]))

    cases.append(("fold cutting into paragraph 2 is fine if the hook completed",
                  "Uncached input is priced at $0.55 per million tokens.\n\n"
                  + "The pricing page puts the cached path at $0.11, which is "
                    "the number the invoice uses, and the gap only appears on "
                    "repeated-prefix traffic measured on 2026-07-20. " * 3,
                  [], ["HOOK002"]))

    cases.append(("no sentence completing above the fold fires HOOK002",
                  "Uncached input priced at $0.55 per million tokens against a "
                  "cached path of $0.11 on repeated-prefix traffic measured "
                  "across the same prompt mix on 2026-07-20 with batch held at "
                  "4 and no other change to the harness, which matters because",
                  ["HOOK002"], []))

    cases.append(("'The' repeated as a sentence opening is not a tell",
                  "The price is $0.55 per million tokens vs $0.11 cached. "
                  "The gap only appears on repeated prefixes. The harness "
                  "config is one file, checked on 2026-07-20.",
                  [], ["SUB006"]))

    cases.append(("'This' repeated three times fires SUB006",
                  "This is priced at $0.55 per million tokens vs $0.11. "
                  "This only appears on repeated prefixes. This was checked "
                  "on 2026-07-20.",
                  ["SUB006"], []))

    # --- section 4a clichés fire anywhere, not just line 1 ---------------
    cases.append(("a cliche in paragraph three still fires SLOP012",
                  "Uncached input is $0.55 per million tokens vs $0.11 "
                  "cached.\n\nThe gap only appears on shared prefixes.\n\n"
                  "Let that sink in.",
                  ["SLOP012"], []))

    cases.append(("'nobody is talking about' fires SLOP012 mid-post",
                  "The price is $0.55 per million tokens vs $0.11 cached.\n\n"
                  "Nobody is talking about the 5-minute cache TTL, measured "
                  "2026-07-20.",
                  ["SLOP012"], []))

    # --- section 4d claim shapes ----------------------------------------
    cases.append(("'studies show' fires CLAIM001",
                  "Studies show 87% of agent projects fail before reaching "
                  "production, up from 70% in the prior year.",
                  ["CLAIM001"], []))

    cases.append(("'experts say' fires CLAIM001",
                  "Experts say the retry multiplier is 2.4x the naive "
                  "estimate, measured on 2026-07-20.",
                  ["CLAIM001"], []))

    cases.append(("citing a named source does NOT fire CLAIM001",
                  "The vendor's own survey, table 3, puts median retries at "
                  "2.4 per task vs 1.1 in the prior release on 2026-07-20.",
                  [], ["CLAIM001"]))

    # --- vacuity ---------------------------------------------------------
    cases.append(("'it depends on your use case' fires SUB008",
                  "Retrieval costs $0.004 per call vs $0.07 for long context. "
                  "Both approaches have their place; it depends on your use "
                  "case.",
                  ["SUB008"], []))

    # --- fake dialogue ---------------------------------------------------
    cases.append(("fake-dialogue framing fires SLOP003",
                  "A CTO asked me on 2026-07-20: how do we start with agents? "
                  "I priced the retry path at 1.3x the naive estimate first.",
                  ["SLOP003"], []))

    cases.append(("on-one-hand symmetry fires SLOP003",
                  "On one hand, long context is simpler at $0.07 per call. "
                  "On the other hand, retrieval costs $0.004.",
                  ["SLOP003"], []))

    cases.append(("empty file produces no crash", "", [], ["FMT001"]))
    cases.append(("whitespace-only file produces no crash", "   \n\n  \n",
                  [], ["FMT001"]))
    cases.append(("CRLF draft behaves like LF",
                  "Uncached input is $0.55 per million tokens vs $0.11.\r\n"
                  "\r\n"
                  "Measured on 2026-07-20 against the same prompt mix.\r\n",
                  [], ["FMT002", "FMT007"]))
    cases.append(("BOM is stripped, not flagged",
                  "﻿Uncached input is $0.55 per million tokens vs $0.11 "
                  "cached, measured on 2026-07-20.",
                  [], ["FMT007"]))
    return cases


def run_self_test():
    passed = failed = 0
    for name, text, must_fire, must_not in _fixtures():
        post, findings = lint(text)
        fired = set(f.rule_id for f in findings)
        problems = []
        for rule_id in must_fire:
            if rule_id not in fired:
                problems.append("expected %s to fire" % rule_id)
        for rule_id in must_not:
            if rule_id in fired:
                offenders = [f for f in findings if f.rule_id == rule_id]
                problems.append("false positive %s: %s"
                                % (rule_id, offenders[0].message))
        if problems:
            failed += 1
            print("FAIL  %s" % name)
            for p in problems:
                print("        %s" % p)
        else:
            passed += 1
            print("PASS  %s" % name)

    # Structural invariants.
    checks = [
        ("every rule id is registered with a known severity",
         all(RULES[r].severity in (ERROR, WARN) for r in RULES)),
        ("every rule has a fix hint and rationale",
         all(RULES[r].fix and RULES[r].rationale for r in RULES)),
        ("clean reference post has zero ERROR findings",
         not any(f.severity == ERROR for f in lint(CLEAN_POST)[1])),
        ("slop post has at least six ERROR findings",
         sum(1 for f in lint(SLOP_POST)[1] if f.severity == ERROR) >= 6),
        ("clean reference post sits in the working length range",
         LEN_MIN <= len(CLEAN_POST) <= LEN_MAX),
    ]
    for label, ok in checks:
        if ok:
            passed += 1
            print("PASS  %s" % label)
        else:
            failed += 1
            print("FAIL  %s" % label)

    print("")
    print("cases: %d passed, %d failed" % (passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
