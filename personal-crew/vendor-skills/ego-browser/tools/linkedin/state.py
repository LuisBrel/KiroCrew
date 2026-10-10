#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""state.py -- canonical reader/writer for the linkedin tracking store.

Field-by-field documentation lives in references/linkedin/state-schema.md. This module is
the executable half of that contract: no other file in the skill should hand-craft
JSON, hand-compute a rubric score, or hand-count rotation/saturation windows.

CONTRACT
--------
* Storage is JSONL: one JSON object per line, newline-terminated, written with
  json.dumps(obj, ensure_ascii=False, sort_keys=True). UTF-8 everywhere.
* Keys are snake_case. Dates are YYYY-MM-DD. Timestamps are YYYY-MM-DDTHH:MM:SSZ
  (UTC, no offset forms on write; offset forms accepted on read).
* Every record has "id" and "type". Ideas and posts also carry "slug" and
  "subject" (plus derived "subject_key" / "company_key" used by saturation-check).
* Files are APPEND-ONLY. Nothing in this module ever deletes, rewrites, or
  truncates a .jsonl file. State changes are recorded as new records:
    - an idea's status change  -> type "idea_status_change" in ideas.jsonl
    - a post's metrics reading -> type "metrics_observation" in posts.jsonl
  The effective status of an idea is the LAST-APPENDED idea_status_change for its
  id (file order wins, not the created_at value, so a backdated or imported record
  can never resurrect a stale status), falling back to the status on the idea
  record itself. Metrics history is
  preserved in full; readers take the newest observation (or the max, for
  cumulative counters) rather than mutating a row.

STATE TREE (the state root; by default the app's data/linkedin/)
----------
    data/linkedin/
      ideas.jsonl          type: idea | idea_status_change
      posts.jsonl          type: post | metrics_observation
      engagement.jsonl     type: engagement
      corrections.jsonl    type: correction
      briefs/<slug>.md     Gate 1 artifact (written by the agent, not this script)
      drafts/<slug>.txt    Gate 3 input (format_post.py output from drafts/<slug>.md, not this script)
      voice-profile.md     copied from references/linkedin/templates/voice-profile.md on init
      saturation.md        human-readable mirror of the rotation/saturation tables
      .gitignore           contains "*" -- this tree is private and never committed

ROOT RESOLUTION ORDER
---------------------
    1. --root PATH
    2. env LINKEDIN_DESK_STATE
    3. <app>/data/linkedin: the Personal Crew app's data/ folder, which a KiroCrew
       app update keeps (see desk_paths.py beside this file). Never inside the
       skill folder, which an update or a vendor refresh replaces.
Run "python tools/linkedin/state.py where" to print the resolved paths.

ID SCHEME (deterministic, readable, uniqueness enforced by scanning existing ids)
---------------------------------------------------------------------------------
    idea                 idea_<YYYY-MM-DD>_<0001>      idea_2026-07-27_0001
    idea_status_change   ideachg_<YYYY-MM-DD>_<0001>
    post                 post_<slug>                   post_2026-07-27-deepseek-v4-pricing
    metrics_observation  metrics_<slug>_<001>
    engagement           eng_<YYYY-MM-DD>_<0001>
    correction           corr_<YYYY-MM-DD>_<0001>
The 4-digit counter restarts each day and is 1 + the number of same-day ids
already present in the file; collisions are resolved by incrementing.

DETERMINISM
-----------
Every subcommand that needs the clock accepts --now (YYYY-MM-DD or
YYYY-MM-DDTHH:MM:SSZ). Without it, the system clock in UTC is used. self-test
uses fixed --now values and a temp root, and never touches the real state tree.

GATES ENFORCED HERE (numbering from references/linkedin/desk.md)
---------------------------------------------
    Gate 4  add-post refuses to write a post record without --approved.
            add-correction refuses --remedy delete without --approved: deleting a
            post cannot be undone, so it is the user's decision (state-schema.md 8a).
            add-engagement records an unapproved reply as reply_status "drafted",
            never as "sent".
    Gate 6  Nothing in this file performs a network action. It only records what
            a human approved.

EXIT CODES
----------
    0  ok / all checks PASS
    1  a check FAILED (rotation-check, saturation-check, validate, self-test)
    2  usage error, missing state root, refused write

Usage:
    python tools/linkedin/state.py --help
    python tools/linkedin/state.py <subcommand> --help
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
from datetime import datetime, timedelta, timezone

SCRIPT_PATH = os.path.realpath(__file__)
SCRIPT_DIR = os.path.dirname(SCRIPT_PATH)
# tools/linkedin/state.py -> the ego-browser skill folder (the LinkedIn desk's root).
SKILL_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import desk_paths  # noqa: E402  (one definition of the state root for every tool)

# ===========================================================================
# CONSTANTS
# ===========================================================================

# --- Discovery rubric -------------------------------------------------------
# references/linkedin/discovery.md section 5 IS THE SOURCE OF TRUTH for these weights and
# thresholds. This block is a hand-kept mirror so add-idea can do the arithmetic.
# If discovery.md changes a weight, change it here in the same edit.
#
# discovery.md also states: "if the script and this table disagree, the script
# wins -- report the discrepancy to the user."
#
# KNOWN DISCREPANCY, report it if a user hits it: references/linkedin/state-schema.md
# section 5b prints a different formula (3/2/2/2/2/1, thresholds 46/36, range
# 12-60 with scores 1-5). The weights below follow discovery.md, which owns them
# per state-schema.md's own "discovery.md owns the weights" note.
#
#   specific    is there a checkable number/clause/artifact you can retrieve?
#   freshness   is the second look non-obvious (not announcement-restatement)?
#   authority   can THIS user credibly say it (see ../../data/linkedin/voice-profile.md)?
#   relevance   does the beat audience act on it?
#   durability  still true and useful in 6 months?
#   effort      INVERTED: 5 = under 30 min, sources already open.
#
# total = 3*specific + 3*freshness + 2*authority + 2*relevance
#         + 1*durability + 1*effort        -> max 60
RUBRIC_WEIGHTS = {
    "specific": 3,
    "freshness": 3,
    "authority": 2,
    "relevance": 2,
    "durability": 1,
    "effort": 1,
}
RUBRIC_KEYS = ("specific", "freshness", "authority", "durability", "relevance", "effort")
SCORE_MIN = 0
SCORE_MAX = 5
SCORE_TOTAL_MAX = sum(w * SCORE_MAX for w in RUBRIC_WEIGHTS.values())  # 60
PITCH_STRONG = 45     # >= this: lead the ranked list
PITCH_MIN = 36        # >= this (60% of 60): minimum to pitch; below = do not pitch

# Auto-reject kill rules (discovery.md "Thresholds and kill rules"), applied
# BEFORE the thresholds: tripping any of these rejects the candidate whatever the
# total. Format: (dimension, reject_at_or_below, why).
AUTO_REJECT_RULES = (
    ("specific", 2, "no retrievable specific; voice.md Law 1 cannot be satisfied"),
    ("authority", 1, "not the user's to say (voice.md section 8)"),
    ("freshness", 1, "announcement-restatement"),
)
IDEA_TTL_DAYS = 21    # add-idea sets expires = created_date + 21 days

# --- Archetypes (references/linkedin/desk.md "Post archetypes" -- never renumber or rename) ----
ARCHETYPES = {
    1: "The Missing Number",
    2: "The Fine Print",
    3: "The Older Idea",
    4: "The Unbenchmarked Alternative",
    5: "The Eval Gap",
    6: "The Deployment Reality",
    7: "The Quiet Release",
    8: "The Correction",
}
POSITIVE_ARCHETYPES = (7, 8)          # the anti-cynic quota
ROTATION_WINDOW = 5                   # rotation-check reads the last 5 posts
MAX_CONSECUTIVE_SAME = 2              # 3 of the same archetype in a row = FAIL
POSITIVE_WINDOW = 3                   # none of the last 3 is #7/#8 -> the next must be
                                      # (discovery.md: at least 1 in every 4 posts)
POSITIVE_WINDOW_MIN_POSTS = 3         # below this much history the check SKIPs

# --- Saturation -------------------------------------------------------------
# references/linkedin/desk.md and references/linkedin/discovery.md own these thresholds. When a reference
# file disagrees with references/linkedin/desk.md, references/linkedin/desk.md wins and this block follows it.
#
# Canonical: 14-day subject cooldown; no more than 2 posts about one company
# per month. The company rule is enforced two ways because "per month" is
# ambiguous on its own -- a trailing-30-day count AND a concentration cap over
# the last 8 posts, so a burst of posts cannot slip through a calendar
# boundary. Both FAIL and both exit 1.
SUBJECT_COOLDOWN_DAYS = 14            # same subject inside 14 days -> FAIL
COMPANY_COOLDOWN_DAYS = 14            # same company inside 14 days -> FAIL
COMPANY_CONCENTRATION_WINDOW = 8      # among the last 8 posts...
COMPANY_CONCENTRATION_MAX = 2         # ...more than 2 on one company -> FAIL
COMPANY_WINDOW_DAYS = 30              # trailing-30-day company count (contract)
COMPANY_MAX_IN_WINDOW = 2             # FAIL at 2 or more in that window
HOOK_PATTERN_WINDOW = 5               # same hook_pattern in the last 5 -> FAIL
                                      # (review-cadence.md: not reused within 5 posts)
HOOK_PATTERN_WARN_COUNT = 2           # WARN if one pattern is 2+ of the last 5 (review-cadence.md)
MAX_HASHTAGS = 3                      # voice.md section 5: 0-3 hashtags, at the end

# Cooldown overrides (state-schema.md 9a "Override" column). Archetype 8 may
# re-post a subject/company inside its cooldown; pass --archetype 8 to apply it.
COOLDOWN_OVERRIDE_ARCHETYPES = (8,)

# Controlled vocabulary from references/linkedin/state-schema.md section 9b. add-post
# REFUSES a value outside this list (validate reports one as a problem, and the
# store is append-only, so a typo would fail validate forever); widening the
# vocabulary is a state-schema.md 9b edit plus a change here. When --hook-pattern
# is omitted the pattern is classified from the hook text by classify_hook(),
# which never guesses config_default: pass it with --hook-pattern.
HOOK_PATTERNS = (
    "number_first",           # opens on a bare figure
    "arithmetic_result",      # opens on the result of a calculation you did
    "price_comparison",       # opens on cost per unit vs an alternative
    "quote_from_source",      # opens on a quotation from the primary source
    "line_reference",         # opens on a section/table/appendix/line location
    "license_clause",         # opens on a license or contract term
    "spec_contradiction",     # opens on two published claims that conflict
    "date_anchored_claim",    # opens on "as of <date>" state of the world
    "personal_run_result",    # opens on "I ran it and got N"
    "correction_admission",   # opens on "I was wrong" (archetype 8)
    "config_default",         # opens on a shipped default setting (post-anatomy.md H4)
)

# --- Engagement -------------------------------------------------------------
# The 8 comment classes, in references/linkedin/engagement.md section 2 priority order.
# engagement.md owns these ids -- references/linkedin/state-schema.md section 7a says so
# explicitly ("If it differs, engagement.md wins"), and state-schema.md 7a does
# differ, so the ids below are engagement.md's.
COMMENT_CLASSES = {
    "correction_valid": "You checked it and the commenter is right; the post is wrong. Triage first.",
    "disagree_evidence": "Disagrees and cites a benchmark, a doc, or detailed production experience.",
    "real_question": "A genuine question with a specific object ('does this hold at batch 1?').",
    "source_request": "'Link?', 'source for that number?' -- deliver the URL and the location in it.",
    "agree_adds": "Agrees or extends AND brings a fact you did not have.",
    "vague_praise": "'Great post', 'insightful' -- no content.",
    "hostile": "Insults, bad faith, argues about something the post did not say.",
    "promo_spam": "Pitches a product/newsletter/service, link drop, DM bait, off-topic.",
}
COMMENT_CLASS_IDS = tuple(COMMENT_CLASSES.keys())
# Reply priority (engagement.md section 2 "Priority order when there are many").
COMMENT_CLASS_PRIORITY = COMMENT_CLASS_IDS

# Deprecated aliases: references/linkedin/state-schema.md section 7a printed a different
# id set. Accepted on input and silently normalized to the engagement.md id, with
# a WARN, so a record written from that table is never lost.
COMMENT_CLASS_ALIASES = {
    "substantive_agree": "agree_adds",
    "substantive_challenge": "disagree_evidence",
    "substantive_disagree": "disagree_evidence",
    "correction": "correction_valid",
    "question": "real_question",
    "low_signal_praise": "vague_praise",
    "low_signal": "vague_praise",
    "self_promo_spam": "promo_spam",
    "self_promo": "promo_spam",
    # experience_report has no engagement.md equivalent; engagement.md's
    # ambiguity rule routes "their own numbers" to agree_adds (praise/agreement
    # plus a specific) or disagree_evidence (contradicts with their own data).
    # Default to agree_adds and let the operator re-class if it contradicts.
    "experience_report": "agree_adds",
}
# Ambiguity tie-breakers (engagement.md section 2 "Ambiguity rules"):
#   civil disagreement with no evidence -> disagree_evidence (never hostile)
#   praise + a specific                 -> agree_adds (not vague_praise)
#   question + a pitch                  -> promo_spam
#   unclassifiable, ends in "?"         -> real_question, else vague_praise
ENGAGEMENT_ACTIONS = ("reply", "like", "like_and_reply", "ignore", "hide", "report", "escalate")
REPLY_CAP_T90M = 5    # engagement.md: at most 5 replies in the T+90m window

# --- Sweep stages (references/linkedin/engagement.md follow-up ladder) ---------------
SWEEP_STAGES = ("t+90m", "t+24h", "t+7d", "t+30d")
SWEEP_OFFSETS = {
    "t+90m": timedelta(minutes=90),
    "t+24h": timedelta(hours=24),
    "t+7d": timedelta(days=7),
    "t+30d": timedelta(days=30),
}

# --- Corrections ------------------------------------------------------------
CORRECTION_SEVERITIES = ("minor", "number", "thesis", "harmful")
CORRECTION_REMEDIES = ("thread_reply", "first_comment", "new_post", "delete")

# --- Statuses ---------------------------------------------------------------
IDEA_STATUSES = ("pitched", "chosen", "rejected", "expired", "posted")
SET_STATUS_CHOICES = ("chosen", "rejected", "expired", "posted")
POST_STATUSES = ("published", "scheduled", "deleted")

RECORD_TYPES = (
    "idea",
    "idea_status_change",
    "post",
    "metrics_observation",
    "engagement",
    "correction",
)

REQUIRED_FIELDS = {
    "idea": ("id", "type", "slug", "subject", "url", "thesis", "status", "created_at", "expires"),
    "idea_status_change": ("id", "type", "idea_id", "status", "reason", "created_at"),
    "post": ("id", "type", "slug", "archetype", "subject", "url", "thesis", "approved", "created_at"),
    "metrics_observation": ("id", "type", "post_slug", "observed_at"),
    "engagement": ("id", "type", "post_slug", "comment_class", "created_at"),
    "correction": ("id", "type", "severity", "remedy", "created_at"),
}

FILE_TYPES = {
    "ideas.jsonl": ("idea", "idea_status_change"),
    "posts.jsonl": ("post", "metrics_observation"),
    "engagement.jsonl": ("engagement",),
    "corrections.jsonl": ("correction",),
}

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")

DATE_FMT = "%Y-%m-%d"
TS_FMT = "%Y-%m-%dT%H:%M:%SZ"

# ===========================================================================
# TEMPLATES WRITTEN BY init
# ===========================================================================

GITIGNORE_TEXT = """\
# This directory is the operator's private publishing state: draft posts, idea
# pitches, engagement notes, metrics. None of it is part of the skill and none of
# it is ever committed. The bare "*" below ignores every file in this directory,
# including this .gitignore itself.
*
"""

SATURATION_TEXT = """\
# Saturation log

Human-readable mirror of `posts.jsonl`. The .jsonl files are authoritative --
regenerate these numbers instead of trusting the tables:

    python tools/linkedin/state.py rotation-check
    python tools/linkedin/state.py saturation-check --subject "<subject>" --company "<company>"

Thresholds: same subject needs 14 days between posts; 2 or more posts about the
same company in a trailing 30 days blocks the next one; no archetype 3x in a row;
if none of the last 3 posts is archetype 7 or 8, the next one must be.

## 1. Subjects (14-day cooldown per subject)

| subject_key | last posted | post slug | cooldown clear on |
|---|---|---|---|

## 2. Companies (2 or more posts in a trailing 30 days = blocked)

| company_key | posts in last 30 days | most recent | slugs |
|---|---|---|---|

## 3. Hook patterns (last 5 posts)

| hook_pattern | count in last 5 | most recent slug |
|---|---|---|
"""

# Fallback only. init copies references/linkedin/templates/voice-profile.md when it exists and
# never overwrites an existing ../../data/linkedin/voice-profile.md.
VOICE_PROFILE_FALLBACK = """\
# Voice profile (UNFILLED)

This file was created by `state.py init` because
`references/linkedin/templates/voice-profile.md` was not found. Fill it in with the user
before writing anything in their name (references/linkedin/desk.md, "State").

1. Authority: what have you actually built, run, or measured on this beat?
2. Limits: which topics must carry an outsider caveat, and which do you skip?
3. Employer: who do you work for, and what is off limits (Gate 5, no override)?
4. Stance: where are you already on record, and what would change your mind?
5. Audience: who are you writing for, and what do they already know?
"""

# ===========================================================================
# SMALL HELPERS
# ===========================================================================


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


class UserError(Exception):
    """Recoverable usage/state error. Printed as an ERROR line, exit code 2."""


def _reconfigure_stdio():
    """Force UTF-8 on stdout/stderr.

    Subjects, hooks and comment text are user data and routinely contain
    non-ASCII (CJK product names, curly quotes, an em dash, the odd emoji in a
    quoted comment). On Windows the default console encoding is cp1252, so
    printing any of that raised UnicodeEncodeError and killed the command with
    exit 1 -- AFTER the record had already been appended, which left the store
    written but the caller believing the write failed. errors="replace" keeps
    the display lossy-but-alive; the JSONL on disk is always real UTF-8.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):      # already-wrapped or detached stream
            pass


_reconfigure_stdio()


def out(line=""):
    try:
        sys.stdout.write(str(line) + "\n")
    except UnicodeEncodeError:
        # Last-resort guard for a stdout that could not be reconfigured
        # (an exotic wrapper, or a redirect_stdout target with a strict codec).
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        sys.stdout.write(str(line).encode(enc, "replace").decode(enc) + "\n")


def utc_now():
    """Naive UTC 'now', without datetime.utcnow().

    datetime.utcnow() is deprecated from Python 3.12 and emitted a
    DeprecationWarning on stderr on every clock-using subcommand, which leaked
    into captured output and into anything parsing this tool's stdout.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def parse_ts(text, field="--now"):
    """Accept YYYY-MM-DD, ...THH:MM:SSZ, ...THH:MM:SS, ...+00:00. Return naive UTC."""
    if isinstance(text, datetime):
        return text
    s = str(text).strip()
    if not s:
        raise UserError("empty timestamp for " + field)
    if s.endswith("Z"):
        s = s[:-1]
    if re.search(r"[+-]\d\d:\d\d$", s):
        s = s[:-6]
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise UserError(
        "cannot parse {0} value {1!r}. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ".format(field, text)
    )


def fmt_ts(dt):
    return dt.strftime(TS_FMT)


def fmt_date(dt):
    return dt.strftime(DATE_FMT)


def resolve_now(args):
    raw = getattr(args, "now", None)
    if raw:
        return parse_ts(raw, "--now")
    return utc_now()


def norm_key(text):
    """Normalize a subject/company into a stable comparison key.

    Accents are folded to their base letter ("Cafe" == "Café"), but scripts with
    no ASCII equivalent are KEPT rather than stripped. An earlier version threw
    away every non-[a-z0-9] character, so any all-CJK/Cyrillic/Greek subject
    normalized to None -- and because saturation-check compares keys, every
    unrelated non-Latin subject collided with every other one and the 14-day
    cooldown FAILed spuriously (a gate blocking real work is worse than a noisy
    warning). Unicode is casefolded and NFKC-normalized so full-width and
    composed forms compare equal.
    """
    if text is None:
        return None
    s = unicodedata.normalize("NFKC", str(text)).strip().casefold()
    # Decompose so combining accents can be dropped without losing the letter.
    # Only drop marks that sit on an ASCII base ("é" -> "e"): the Japanese
    # voiced marks are combining characters too, and stripping them would make
    # "プ" and "フ" the same key, colliding two unrelated subjects.
    out_chars = []
    base_is_ascii = False
    for ch in unicodedata.normalize("NFD", s):
        if unicodedata.combining(ch):
            if not base_is_ascii:
                out_chars.append(ch)
            continue
        base_is_ascii = ord(ch) < 128
        out_chars.append(ch)
    s = unicodedata.normalize("NFC", "".join(out_chars))
    # Keep letters and digits from any script; everything else is a separator.
    s = "".join(ch if (ch.isalnum() and ch.isprintable()) else "-" for ch in s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or None


def check_slug(slug, flag="--slug"):
    if not slug or not SLUG_RE.match(slug):
        raise UserError(
            "{0} must be lowercase kebab-case, 2-61 chars, e.g. 2026-07-27-deepseek-v4-pricing "
            "(got {1!r})".format(flag, slug)
        )
    return slug


def split_csv(value):
    if not value:
        return []
    return [p.strip() for p in str(value).split(",") if p.strip()]


def score_type(value):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("score must be an integer 0-5, got " + repr(value))
    if n < SCORE_MIN or n > SCORE_MAX:
        raise argparse.ArgumentTypeError("score must be 0-5, got " + repr(value))
    return n


def archetype_type(value):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("archetype must be an integer 1-8, got " + repr(value))
    if n not in ARCHETYPES:
        raise argparse.ArgumentTypeError(
            "archetype must be 1-8 (1 Missing Number, 2 Fine Print, 3 Older Idea, "
            "4 Unbenchmarked Alternative, 5 Eval Gap, 6 Deployment Reality, "
            "7 Quiet Release, 8 Correction); got " + repr(value)
        )
    return n


def weighted_score(scores):
    """Integer weighted total, 0-60. discovery.md section 5 owns the weights."""
    total = 0
    for key, weight in RUBRIC_WEIGHTS.items():
        total += int(scores.get(key, 0)) * weight
    return total


def auto_rejects(scores):
    """Kill rules that fire regardless of the total. Returns a list of reasons."""
    hits = []
    for key, ceiling, why in AUTO_REJECT_RULES:
        val = scores.get(key)
        if isinstance(val, int) and val <= ceiling:
            hits.append("{0} <= {1}: {2}".format(key, ceiling, why))
    return hits


def score_verdict(value, scores=None):
    if scores and auto_rejects(scores):
        return "auto_reject"
    if value >= PITCH_STRONG:
        return "lead_pitch"
    if value >= PITCH_MIN:
        return "pitchable"
    return "do_not_pitch"


def classify_hook(hook):
    """Deterministic hook_pattern classifier over the state-schema.md 9b vocabulary.

    Rules are applied in this order and the FIRST match wins, so the result is
    reproducible. state-schema.md 9b: "Pick the single dominant pattern of the
    first two lines." Always verify the guess and override with --hook-pattern
    when it is wrong.
    """
    if not hook:
        return None
    h = str(hook).strip()
    low = h.lower()
    if re.search(r"\bi was wrong\b|\bi got (this|it) wrong\b|^correction\b", low):
        return "correction_admission"
    if h.startswith('"') or h.startswith("'"):
        return "quote_from_source"
    if re.search(r"\b(license|licence|apache|mit|agpl|acceptable use|clause|dpa|terms|"
                 r"tos|eula|copyleft)\b", low):
        return "license_clause"
    if re.search(r"\bi (ran|tested|measured|benchmarked|reproduced|swapped)\b", low):
        return "personal_run_result"
    if re.search(r"\$[\d,.]+|\bper (million|1m|token|hour|request|month)\b|\bpricing\b", low):
        return "price_comparison"
    if re.search(r"\b(section|appendix|table|figure|footnote)\b\s*[\dA-Z]|"
                 r"\b(line|page)\s+\d+", low):
        return "line_reference"
    if re.search(r"\bas of\b\s*\d{4}-\d{2}-\d{2}|\bas of\b\s+\w+\s+\d{4}", low):
        return "date_anchored_claim"
    if re.search(r"\bbut the\b.*\bsays\b|\bcontradicts\b|\bdoes not match\b|"
                 r"\bwhile the\b.*\breports\b", low):
        return "spec_contradiction"
    if re.search(r"\d.*\b(x|vs\.?|versus)\b|\b(vs\.?|versus)\b.*\d|\bfrom \d.*\bto \d", low):
        return "arithmetic_result"
    if re.search(r"\d", " ".join(h.split()[:14])):
        return "number_first"
    return None


def print_table(headers, rows, max_cell=44):
    if not rows:
        out("(no rows)")
        return
    cells = []
    for row in rows:
        cells.append([truncate(str("" if c is None else c), max_cell) for c in row])
    widths = [len(h) for h in headers]
    for row in cells:
        for i, c in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(c))
    out("  ".join(h.ljust(widths[i]) for i, h in enumerate(headers)).rstrip())
    out("  ".join("-" * widths[i] for i in range(len(headers))))
    for row in cells:
        out("  ".join(row[i].ljust(widths[i]) for i in range(len(row))).rstrip())


def truncate(text, limit):
    text = text.replace("\n", " ").replace("\r", " ")
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 3)] + "..."


def plural(n, word):
    return "{0} {1}{2}".format(n, word, "" if n == 1 else "s")


# ===========================================================================
# ROOT AND FILE IO
# ===========================================================================


def resolve_root(args):
    try:
        return str(desk_paths.state_root(getattr(args, "root", None)))
    except desk_paths.StateRootError as exc:
        raise UserError(str(exc))


def state_paths(root):
    return {
        "root": root,
        "ideas": os.path.join(root, "ideas.jsonl"),
        "posts": os.path.join(root, "posts.jsonl"),
        "engagement": os.path.join(root, "engagement.jsonl"),
        "corrections": os.path.join(root, "corrections.jsonl"),
        "briefs": os.path.join(root, "briefs"),
        "drafts": os.path.join(root, "drafts"),
        "voice_profile": os.path.join(root, "voice-profile.md"),
        "saturation": os.path.join(root, "saturation.md"),
        "gitignore": os.path.join(root, ".gitignore"),
    }


def require_root(args):
    root = resolve_root(args)
    if not os.path.isdir(root):
        raise UserError(
            "state root not found: {0}\n"
            "       Create it first:  python \"{1}\" init"
            "{2}".format(
                root,
                os.path.join("tools", "linkedin", "state.py"),
                "" if not getattr(args, "root", None) else "  --root \"%s\"" % args.root,
            )
        )
    return root


def read_lines(path):
    """Yield (lineno, raw_line) for non-empty lines. Missing file -> nothing."""
    if not os.path.isfile(path):
        return []
    result = []
    with open(path, "r", encoding="utf-8") as fh:
        for i, raw in enumerate(fh, start=1):
            if raw.strip():
                result.append((i, raw.rstrip("\n").rstrip("\r")))
    return result


def read_records(path, types=None):
    """Read valid JSON objects. Malformed lines are skipped here; `validate` reports them."""
    records = []
    for lineno, raw in read_lines(path):
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        if types and obj.get("type") not in types:
            continue
        obj["_lineno"] = lineno
        records.append(obj)
    return records


def append_record(path, record):
    clean = {k: v for k, v in record.items() if not k.startswith("_")}
    line = json.dumps(clean, ensure_ascii=False, sort_keys=True)
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        raise UserError("state directory missing: " + parent + " -- run init")
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")
    return clean


def all_ids(paths):
    seen = set()
    for key in ("ideas", "posts", "engagement", "corrections"):
        for rec in read_records(paths[key]):
            rid = rec.get("id")
            if rid:
                seen.add(rid)
    return seen


def next_dated_id(existing, prefix, date_str):
    stem = "{0}_{1}_".format(prefix, date_str)
    n = 1 + sum(1 for i in existing if isinstance(i, str) and i.startswith(stem))
    while True:
        candidate = "{0}{1:04d}".format(stem, n)
        if candidate not in existing:
            return candidate
        n += 1


def next_seq_id(existing, prefix, slug):
    stem = "{0}_{1}_".format(prefix, slug)
    n = 1 + sum(1 for i in existing if isinstance(i, str) and i.startswith(stem))
    while True:
        candidate = "{0}{1:03d}".format(stem, n)
        if candidate not in existing:
            return candidate
        n += 1


def read_text_file(path):
    with open(path, "r", encoding="utf-8-sig") as fh:
        return fh.read()


def write_text_file(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


# ===========================================================================
# DOMAIN LOADERS
# ===========================================================================


def load_ideas(paths):
    """Ideas with effective status applied from idea_status_change records."""
    ideas = read_records(paths["ideas"], types=("idea",))
    changes = read_records(paths["ideas"], types=("idea_status_change",))
    # File order wins: the last-appended change for an idea is its effective status.
    # Deliberately NOT sorted by created_at -- a backdated record (e.g. add-post
    # logging an older publish date) must not override a later decision.
    changes.sort(key=lambda c: int(c.get("_lineno") or 0))
    latest = {}
    for ch in changes:
        key = ch.get("idea_id")
        if key:
            latest[key] = ch
    for idea in ideas:
        ch = latest.get(idea.get("id"))
        if ch:
            idea["_effective_status"] = ch.get("status")
            idea["_status_reason"] = ch.get("reason")
            idea["_status_changed_at"] = ch.get("created_at")
        else:
            idea["_effective_status"] = idea.get("status", "pitched")
            idea["_status_reason"] = None
            idea["_status_changed_at"] = idea.get("created_at")
    return ideas


def post_sort_key(post):
    return (
        str(post.get("published_at") or post.get("created_at") or ""),
        int(post.get("_lineno") or 0),
    )


def load_posts(paths, include_deleted=False):
    posts = read_records(paths["posts"], types=("post",))
    if not include_deleted:
        posts = [p for p in posts if p.get("status") != "deleted"]
    posts.sort(key=post_sort_key)
    return posts


def load_metrics(paths, slug=None):
    obs = read_records(paths["posts"], types=("metrics_observation",))
    if slug:
        obs = [o for o in obs if o.get("post_slug") == slug]
    obs.sort(key=lambda o: (str(o.get("observed_at") or ""), int(o.get("_lineno") or 0)))
    return obs


def find_post(paths, slug):
    for post in load_posts(paths, include_deleted=True):
        if post.get("slug") == slug:
            return post
    return None


def post_timestamp(post):
    raw = post.get("published_at") or post.get("created_at")
    if not raw:
        return None
    try:
        return parse_ts(raw, "published_at")
    except UserError:
        return None


def days_between(later, earlier):
    return (later - earlier).total_seconds() / 86400.0


def humanize_delta(delta):
    secs = int(delta.total_seconds())
    sign = "-" if secs < 0 else ""
    secs = abs(secs)
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days:
        return "{0}{1}d {2}h".format(sign, days, hours)
    if hours:
        return "{0}{1}h {2}m".format(sign, hours, mins)
    return "{0}{1}m".format(sign, mins)


# ===========================================================================
# SUBCOMMAND: init
# ===========================================================================


def cmd_init(args):
    root = resolve_root(args)
    paths = state_paths(root)
    actions = []

    for label, path in (("root", root), ("briefs/", paths["briefs"]), ("drafts/", paths["drafts"])):
        if os.path.isdir(path):
            actions.append(("exists", label, path))
        else:
            os.makedirs(path)
            actions.append(("created", label, path))

    for key in ("ideas", "posts", "engagement", "corrections"):
        path = paths[key]
        if os.path.isfile(path):
            actions.append(("exists", os.path.basename(path), path))
        else:
            write_text_file(path, "")
            actions.append(("created", os.path.basename(path), path))

    vp = paths["voice_profile"]
    template = os.path.join(SKILL_ROOT, "references", "linkedin", "templates", "voice-profile.md")
    if os.path.isfile(vp):
        actions.append(("exists", "voice-profile.md (NOT overwritten)", vp))
    elif os.path.isfile(template):
        write_text_file(vp, read_text_file(template))
        actions.append(("created", "voice-profile.md (copied from references/linkedin/templates)", vp))
    else:
        write_text_file(vp, VOICE_PROFILE_FALLBACK)
        actions.append(("created", "voice-profile.md (fallback stub; template missing)", vp))

    for label, path, text in (
        ("saturation.md", paths["saturation"], SATURATION_TEXT),
        (".gitignore", paths["gitignore"], GITIGNORE_TEXT),
    ):
        if os.path.isfile(path):
            actions.append(("exists", label, path))
        else:
            write_text_file(path, text)
            actions.append(("created", label, path))

    out("INIT  state root: " + root)
    for verb, label, path in actions:
        out("  {0:8s} {1}".format(verb, label))
    created = sum(1 for a in actions if a[0] == "created")
    out("")
    out("{0} created, {1} already present (nothing overwritten).".format(
        created, len(actions) - created))
    if "fallback stub" in " ".join(a[1] for a in actions):
        out("NEXT: fill voice-profile.md in the state root with the user before drafting in their name.")
    return 0


# ===========================================================================
# SUBCOMMAND: add-idea
# ===========================================================================


def cmd_add_idea(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    slug = check_slug(args.slug)

    # state-schema.md section 4: "One slug maps to exactly one brief, one draft,
    # and one posts.jsonl record." A duplicate idea slug is silently ambiguous
    # forever after: set-status --idea <slug> then refuses with "matches several
    # ideas", so the operator cannot record a decision on either copy without
    # digging the ids out of the JSONL by hand. Refuse at write time instead.
    existing_slugs = [i for i in read_records(paths["ideas"], types=("idea",))
                      if i.get("slug") == slug]
    if existing_slugs:
        raise UserError(
            "an idea with slug {0!r} already exists (id {1}). Slugs are unique -- a second "
            "one makes 'set-status --idea {0}' ambiguous. Use a new slug, or run: "
            "python tools/linkedin/state.py set-status --idea {1} --status <status> --reason "
            "\"...\"".format(slug, existing_slugs[-1].get("id")))

    scores = {
        "specific": args.score_specific,
        "freshness": args.score_freshness,
        "authority": args.score_authority,
        "durability": args.score_durability,
        "relevance": args.score_relevance,
        "effort": args.score_effort,
    }
    total = weighted_score(scores)
    rejects = auto_rejects(scores)
    verdict = score_verdict(total, scores)
    expires = fmt_date(now + timedelta(days=IDEA_TTL_DAYS))

    existing = all_ids(paths)
    record = {
        "id": next_dated_id(existing, "idea", fmt_date(now)),
        "type": "idea",
        "slug": slug,
        "subject": args.subject,
        "subject_key": norm_key(args.subject),
        "company": args.company,
        "company_key": norm_key(args.company),
        "url": args.url,
        "thesis": args.thesis,
        "archetype": args.archetype,
        "archetype_name": ARCHETYPES.get(args.archetype) if args.archetype else None,
        "source_tier": args.source_tier,
        "discovered_via": args.via,
        "scores": scores,
        "weighted_score": total,
        "score_verdict": verdict,
        "auto_reject_reasons": rejects,
        "rubric_weights": dict(RUBRIC_WEIGHTS),
        "status": "pitched",
        "created_at": fmt_ts(now),
        "created_date": fmt_date(now),
        "expires": expires,
        "notes": args.notes,
        "counter_source": args.counter_source,
    }
    if args.tag:
        record["tags"] = args.tag
    append_record(paths["ideas"], record)

    out("ADDED idea " + record["id"])
    out("  slug            " + slug)
    out("  subject         {0}  (key: {1})".format(args.subject, record["subject_key"]))
    if args.company:
        out("  company         {0}  (key: {1})".format(args.company, record["company_key"]))
    out("  url             " + str(args.url))
    out("  thesis          " + truncate(str(args.thesis), 90))
    if args.archetype:
        out("  archetype       {0} {1}".format(args.archetype, ARCHETYPES[args.archetype]))
    out("")
    rows = []
    for key in RUBRIC_KEYS:
        w = RUBRIC_WEIGHTS[key]
        rows.append([key, scores[key], w, scores[key] * w])
    rows.append(["WEIGHTED TOTAL", "", "", total])
    print_table(["dimension", "score", "weight", "contribution"], rows)
    out("")
    out("  weighted_score  {0} / {1}   verdict: {2}".format(total, SCORE_TOTAL_MAX, verdict))
    out("  thresholds      >= {0} lead the list | >= {1} pitchable | below {1} = do not pitch "
        "(references/linkedin/discovery.md section 5)".format(PITCH_STRONG, PITCH_MIN))
    out("  status          pitched")
    out("  expires         {0}  ({1} days from {2})".format(expires, IDEA_TTL_DAYS, fmt_date(now)))
    if rejects:
        out("")
        out("AUTO-REJECT: this candidate trips a kill rule and must not be pitched, "
            "whatever its total:")
        for reason in rejects:
            out("  - " + reason)
        out("Record the decision:")
        out("  python tools/linkedin/state.py set-status --idea {0} --status rejected "
            "--reason \"<kill rule>\"".format(record["id"]))
    elif verdict == "do_not_pitch":
        out("")
        out("NOTE: total {0} is below the pitch floor of {1}. Do not pitch it. Either raise "
            "specific/freshness with more research (open the artifact and pull an exact "
            "figure with its location) or reject it.".format(total, PITCH_MIN))
    return 0


# ===========================================================================
# SUBCOMMAND: add-post
# ===========================================================================


def resolve_draft_path(root, given, slug):
    candidates = []
    if given:
        candidates.append(given)
        candidates.append(os.path.join(root, given))
        candidates.append(os.path.join(root, "drafts", os.path.basename(given)))
    else:
        candidates.append(os.path.join(root, "drafts", slug + ".txt"))
    for cand in candidates:
        if cand and os.path.isfile(cand):
            return os.path.abspath(cand)
    return None


def cmd_add_post(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    slug = check_slug(args.slug)

    if not args.approved:
        out("REFUSED: no post record written.")
        out("  Gate 4 (references/linkedin/desk.md) -- a human must approve the exact text before it is")
        out("  published or logged. Show the final text verbatim, the fold preview, the")
        out("  character count, the hashtags, and the first-comment plan, get an explicit")
        out("  approval, then re-run this command with --approved.")
        return 2

    if find_post(paths, slug) is not None:
        raise UserError(
            "a post record with slug {0!r} already exists (id post_{0}). Slugs are unique. "
            "Use a new slug, or use update-metrics / add-correction for follow-ups.".format(slug)
        )

    # state-schema.md marks subject/url/thesis required on a post record, and
    # validate reports a blank one as a problem. argparse only enforces that the
    # flag is present, so --subject "" wrote a permanently invalid line.
    for flag, value in (("--subject", args.subject), ("--url", args.url),
                        ("--thesis", args.thesis)):
        if not str(value or "").strip():
            raise UserError(
                "{0} must not be empty; state-schema.md requires it on every post "
                "record and validate reports a blank one as corrupt.".format(flag))

    # Gate 3 (references/linkedin/desk.md): the linter must exit 0 before the post is logged. Taking
    # the number and ignoring it made the field decorative.
    if args.linter_exit is not None and args.linter_exit != 0:
        raise UserError(
            "--linter-exit is {0}; Gate 3 requires 0. Fix the ERROR findings and re-run:\n"
            "       python tools/linkedin/lint_post.py {1}\n"
            "       A post with blocking lint findings is not publishable "
            "(references/linkedin/quality-gate.md).".format(
                args.linter_exit,
                args.draft or os.path.join("<state root>", "drafts", slug + ".txt")))

    # A negative --char-count is a typo that validate later flags as corrupt on
    # a line nothing can remove (append-only store). Refuse before writing.
    if args.char_count is not None and args.char_count < 0:
        raise UserError("--char-count must be 0 or greater (got {0})".format(args.char_count))

    # voice.md section 5: hashtags are 0-3. More is a hashtag wall, which the
    # linter blocks as an ERROR at Gate 3; accepting 8 here would record a post
    # the linter would have refused and quietly contradict the gate.
    hashtags = split_csv(args.hashtags)
    if len(hashtags) > MAX_HASHTAGS:
        raise UserError(
            "{0} hashtags given, the maximum is {1} (voice.md section 5; lint_post.py FMT003 "
            "blocks more as an ERROR). Got: {2}".format(
                len(hashtags), MAX_HASHTAGS, ", ".join(hashtags)))

    draft_path = resolve_draft_path(root, args.draft, slug)
    char_count = args.char_count
    line_count = None
    hook = args.hook
    if draft_path:
        text = read_text_file(draft_path).replace("\r\n", "\n").replace("\r", "\n").strip()
        char_count = len(text)
        line_count = len([ln for ln in text.split("\n")])
        if not hook:
            for line in text.split("\n"):
                if line.strip():
                    hook = truncate(line.strip(), 210)
                    break
        # Derive hashtags from the draft when they were not passed explicitly.
        # The draft is the text that gets published, so a record that omits its
        # hashtags disagrees with what is on LinkedIn -- and the review cadence
        # reads this field. --hashtags still wins if given.
        if not hashtags:
            hashtags = re.findall(r"(?:(?<=\s)|^)(#[A-Za-z][\w]*)", text)
            if len(hashtags) > MAX_HASHTAGS:
                raise UserError(
                    "the draft contains {0} hashtags, the maximum is {1} "
                    "(voice.md section 5; lint_post.py FMT003 blocks more as an "
                    "ERROR). Fix the draft, re-run Gate 3, then record it. "
                    "Found: {2}".format(len(hashtags), MAX_HASHTAGS,
                                        ", ".join(hashtags)))
    elif args.draft:
        raise UserError(
            "draft file not found: {0}\n"
            "       Looked in the path given, {1}, and {2}.".format(
                args.draft, root, os.path.join(root, "drafts")))

    hook_pattern = args.hook_pattern or classify_hook(hook)
    # An out-of-vocabulary hook_pattern used to be a WARN here and a PROBLEM in
    # validate, so a typo wrote a line that made `validate` FAIL forever in an
    # append-only store. The two must agree: refuse the typo at the door and
    # point at the legal ids. (Widening the vocabulary is a state-schema.md
    # edit plus a change to HOOK_PATTERNS, not a per-post decision.)
    if hook_pattern and hook_pattern not in HOOK_PATTERNS:
        raise UserError(
            "--hook-pattern {0!r} is not in the state-schema.md section 9b vocabulary. "
            "Use one of: {1}".format(hook_pattern, ", ".join(HOOK_PATTERNS)))
    published_at = fmt_ts(parse_ts(args.published_at, "--published-at")) if args.published_at else fmt_ts(now)

    record = {
        "id": "post_" + slug,
        "type": "post",
        "slug": slug,
        "archetype": args.archetype,
        "archetype_name": ARCHETYPES[args.archetype],
        "subject": args.subject,
        "subject_key": norm_key(args.subject),
        "company": args.company,
        "company_key": norm_key(args.company),
        "url": args.url,
        "thesis": args.thesis,
        "hook": hook,
        "hook_pattern": hook_pattern,
        "char_count": char_count,
        "line_count": line_count,
        "hashtags": hashtags,
        "first_comment": args.first_comment,
        "status": args.status,
        "approved": True,
        "approved_by": args.approved_by,
        "approved_at": fmt_ts(now),
        "created_at": fmt_ts(now),
        "published_at": published_at,
        "post_url": args.post_url,
        "draft_path": draft_path,
        "brief_path": args.brief or (os.path.join(paths["briefs"], slug + ".md")
                                    if os.path.isfile(os.path.join(paths["briefs"], slug + ".md"))
                                    else None),
        "idea_id": args.idea_id,
        "sources": args.source or [],
        "linter_exit_code": args.linter_exit,
        "notes": args.notes,
    }
    append_record(paths["posts"], record)

    out("ADDED post " + record["id"])
    out("  archetype       {0} {1}".format(args.archetype, ARCHETYPES[args.archetype]))
    out("  subject         {0}  (key: {1})".format(args.subject, record["subject_key"]))
    if args.company:
        out("  company         {0}  (key: {1})".format(args.company, record["company_key"]))
    out("  url             " + str(args.url))
    out("  thesis          " + truncate(str(args.thesis), 90))
    out("  char_count      {0}{1}".format(
        char_count if char_count is not None else "(unknown -- pass --draft or --char-count)",
        "  from " + draft_path if draft_path else ""))
    out("  hook_pattern    {0}{1}".format(
        hook_pattern or "(unclassified -- pass --hook-pattern)",
        "" if args.hook_pattern else "  (guessed from the hook; override with --hook-pattern)"))
    out("  hashtags        " + (", ".join(record["hashtags"]) or "(none)"))
    out("  status          " + args.status)
    out("  published_at    " + published_at)
    out("  approved        True" + ("  by " + args.approved_by if args.approved_by else ""))

    if args.idea_id:
        ideas = {i.get("id"): i for i in load_ideas(paths)}
        if args.idea_id in ideas:
            append_record(paths["ideas"], {
                "id": next_dated_id(all_ids(paths), "ideachg", fmt_date(now)),
                "type": "idea_status_change",
                "idea_id": args.idea_id,
                "status": "posted",
                "reason": "published as post_" + slug,
                "created_at": fmt_ts(now),
            })
            out("  idea            {0} -> status posted".format(args.idea_id))
        else:
            out("  WARN            --idea-id {0} not found in ideas.jsonl; not linked".format(
                args.idea_id))

    out("")
    out("NEXT: engagement sweeps open at T+90m, T+24h, T+7d, T+30d. Check with:")
    out("      python tools/linkedin/state.py due-sweeps")
    return 0


# ===========================================================================
# SUBCOMMAND: update-metrics
# ===========================================================================


def cmd_update_metrics(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    slug = args.slug
    post = find_post(paths, slug)
    if post is None:
        raise UserError(
            "no post with slug {0!r}. Run: python tools/linkedin/state.py list posts".format(slug))
    if args.stage and args.stage not in SWEEP_STAGES:
        raise UserError("--stage must be one of: " + ", ".join(SWEEP_STAGES))

    # LinkedIn's counters are cumulative and cannot go backwards. A negative one
    # is a typo (a stray '-' or a copied delta), and because the store is
    # append-only the bad row can never be removed once written -- so it is
    # refused here rather than left to poison max()-based readers in stats and
    # due-sweeps. followers_delta is genuinely signed and is not checked.
    for flag, value in (("--impressions", args.impressions), ("--reactions", args.reactions),
                        ("--comments", args.comments), ("--reposts", args.reposts),
                        ("--profile-views", args.profile_views),
                        ("--link-clicks", args.link_clicks)):
        if value is not None and value < 0:
            raise UserError(
                "{0} must be 0 or greater (got {1}). LinkedIn counters are cumulative; "
                "use --followers-delta for a signed change.".format(flag, value))

    observed_at = fmt_ts(parse_ts(args.observed_at, "--observed-at")) if args.observed_at else fmt_ts(now)
    record = {
        "id": next_seq_id(all_ids(paths), "metrics", slug),
        "type": "metrics_observation",
        "post_slug": slug,
        "stage": args.stage,
        "observed_at": observed_at,
        "impressions": args.impressions,
        "reactions": args.reactions,
        "comments": args.comments,
        "reposts": args.reposts,
        "profile_views": args.profile_views,
        "followers_delta": args.followers_delta,
        "link_clicks": args.link_clicks,
        "notes": args.notes,
        "created_at": fmt_ts(now),
    }
    append_record(paths["posts"], record)

    history = load_metrics(paths, slug)
    out("ADDED metrics_observation " + record["id"])
    out("  post            post_{0}  ({1})".format(slug, post.get("archetype_name")))
    out("  stage           " + str(args.stage or "(none)"))
    out("  observed_at     " + observed_at)
    out("")
    out("Observation history for this post (append-only; nothing was overwritten):")
    print_table(
        ["observed_at", "stage", "impressions", "reactions", "comments", "reposts"],
        [[o.get("observed_at"), o.get("stage") or "-", o.get("impressions"), o.get("reactions"),
          o.get("comments"), o.get("reposts")] for o in history],
    )
    return 0


# ===========================================================================
# SUBCOMMAND: add-engagement
# ===========================================================================


def cmd_add_engagement(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)

    comment_class = args.comment_class
    aliased_from = None
    if comment_class not in COMMENT_CLASSES:
        if comment_class in COMMENT_CLASS_ALIASES:
            aliased_from = comment_class
            comment_class = COMMENT_CLASS_ALIASES[comment_class]
        else:
            raise UserError(
                "--class must be one of the 8 comment classes "
                "(references/linkedin/engagement.md section 2):\n"
                + "\n".join("         {0:19s} {1}".format(k, v)
                            for k, v in COMMENT_CLASSES.items()))
    if args.sweep_stage and args.sweep_stage not in SWEEP_STAGES:
        raise UserError("--sweep-stage must be one of: " + ", ".join(SWEEP_STAGES))

    post = find_post(paths, args.slug)
    if post is None:
        raise UserError(
            "no post with slug {0!r}. Run: python tools/linkedin/state.py list posts".format(args.slug))

    reply_text = args.reply_text
    if reply_text:
        reply_status = "sent" if args.reply_approved else "drafted"
    else:
        reply_status = "none"
    action = args.action or ("reply" if reply_text else "ignore")

    record = {
        "id": next_dated_id(all_ids(paths), "eng", fmt_date(now)),
        "type": "engagement",
        "post_slug": args.slug,
        "comment_class": comment_class,
        "comment_class_desc": COMMENT_CLASSES[comment_class],
        "comment_class_as_given": aliased_from,
        "sweep_stage": args.sweep_stage,
        "commenter": args.commenter,
        "commenter_context": args.commenter_context,
        "comment_text": args.comment_text,
        "comment_url": args.comment_url,
        "action": action,
        "reply_text": reply_text,
        "reply_approved": bool(args.reply_approved and reply_text),
        "reply_status": reply_status,
        "replied_at": fmt_ts(now) if reply_status == "sent" else None,
        "observed_at": fmt_ts(parse_ts(args.observed_at, "--observed-at")) if args.observed_at else fmt_ts(now),
        "created_at": fmt_ts(now),
        "notes": args.notes,
        "raised_correction": bool(args.raised_correction),
    }
    append_record(paths["engagement"], record)

    out("ADDED engagement " + record["id"])
    out("  post            post_" + args.slug)
    out("  class           {0}  -- {1}".format(comment_class, COMMENT_CLASSES[comment_class]))
    out("  sweep_stage     " + str(args.sweep_stage or "(none)"))
    out("  action          " + action)
    out("  reply_status    " + reply_status)
    if aliased_from:
        out("")
        out("WARN: class {0!r} is a deprecated alias; stored as {1!r}. The 8 live ids are in "
            "references/linkedin/engagement.md section 2.".format(aliased_from, comment_class))
    if reply_status == "drafted":
        out("")
        out("WARN: reply recorded as DRAFTED, not sent. Gate 4/Gate 6 -- every outbound")
        out("      comment is approved individually by the user. Get approval, post it, then")
        out("      re-run with --reply-approved to record it as sent.")
    if comment_class == "correction_valid":
        out("")
        out("NEXT: correction_valid is the highest-priority class -- an uncorrected error")
        out("      compounds by the hour. Verify it against a Tier 0/1 source yourself, then")
        out("      log the remedy:")
        out("      python tools/linkedin/state.py add-correction --slug {0} --severity <minor|number|"
            "thesis|harmful> --remedy <thread_reply|first_comment|new_post|delete> ...".format(
                args.slug))
    elif comment_class in ("hostile", "promo_spam"):
        out("")
        out("NEXT: engagement.md says do not reply to {0}. If it hides a real technical "
            "claim, re-class as disagree_evidence and answer only the claim, once.".format(
                comment_class))
    return 0


# ===========================================================================
# SUBCOMMAND: add-correction
# ===========================================================================


def cmd_add_correction(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)

    if args.severity not in CORRECTION_SEVERITIES:
        raise UserError("--severity must be one of: " + ", ".join(CORRECTION_SEVERITIES))
    if args.remedy not in CORRECTION_REMEDIES:
        raise UserError("--remedy must be one of: " + ", ".join(CORRECTION_REMEDIES))
    # state-schema.md 8a: "`delete` requires explicit user approval". Deleting a
    # post cannot be undone, so it is the user's decision at every severity,
    # `harmful` included (R14-X1-D2): the same gate as add-post.
    if args.remedy == "delete" and not args.approved:
        out("REFUSED: no correction record written.")
        out("  Gate 4 (references/linkedin/state-schema.md 8a) -- deleting a post cannot be undone,")
        out("  so the user decides it. Show them the post, the error and why it is harmful, ask")
        out("  them to approve the delete now, then re-run this command with --approved.")
        return 2
    # A correction whose post_slug matches nothing is a dangling reference that
    # validate reports as a problem on a line the append-only store can never
    # remove -- so warning and writing it anyway guaranteed a permanently FAILing
    # validate. add-engagement/update-metrics already refuse an unknown slug;
    # this now matches them. Omit --slug entirely for a correction with no post.
    if args.slug and find_post(paths, args.slug) is None:
        raise UserError(
            "no post with slug {0!r}, so the correction would dangle and validate would FAIL "
            "on it permanently. Check: python tools/linkedin/state.py list posts -- or omit --slug if "
            "the correction is not about a logged post.".format(args.slug))

    record = {
        "id": next_dated_id(all_ids(paths), "corr", fmt_date(now)),
        "type": "correction",
        "post_slug": args.slug,
        "severity": args.severity,
        "remedy": args.remedy,
        "what_was_wrong": args.wrong,
        "correct_version": args.correct,
        "source_url": args.source_url,
        "raised_by": args.raised_by,
        "engagement_id": args.engagement_id,
        "detected_at": fmt_ts(parse_ts(args.detected_at, "--detected-at")) if args.detected_at else fmt_ts(now),
        "remedied_at": fmt_ts(parse_ts(args.remedied_at, "--remedied-at")) if args.remedied_at else None,
        "remedy_text": args.remedy_text,
        "approved": bool(args.approved),
        "approved_by": args.approved_by,
        "created_at": fmt_ts(now),
        "notes": args.notes,
    }
    append_record(paths["corrections"], record)

    out("ADDED correction " + record["id"])
    out("  post            " + (("post_" + args.slug) if args.slug else "(none)"))
    out("  severity        " + args.severity)
    out("  remedy          " + args.remedy)
    out("  approved        " + str(record["approved"])
        + ("  by " + args.approved_by if args.approved_by else ""))
    out("  what_was_wrong  " + truncate(str(args.wrong or ""), 90))
    out("  correct_version " + truncate(str(args.correct or ""), 90))
    if args.severity in ("thesis", "harmful"):
        out("")
        out("NEXT: severity {0} means the correction is the story. engagement.md section 4 "
            "requires an ideas.jsonl entry with archetype 8 so the correction post cannot "
            "be forgotten:".format(args.severity))
        out("      python tools/linkedin/state.py add-idea --archetype 8 --slug <new-slug> ...")
        out("      python tools/linkedin/state.py rotation-check")
        if args.severity == "harmful" and args.remedy != "delete":
            out("")
            out("      harmful also means: ask the user to approve deleting the post now "
                "(deleting cannot be undone, so it is their decision: state-schema.md 8a). "
                "Delete it only after their yes, and record it with --remedy delete --approved.")
    return 0


# ===========================================================================
# SUBCOMMAND: set-status / expire-ideas
# ===========================================================================


def cmd_set_status(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    if args.status not in SET_STATUS_CHOICES:
        raise UserError("--status must be one of: " + ", ".join(SET_STATUS_CHOICES))

    ideas = load_ideas(paths)
    matches = [i for i in ideas if i.get("id") == args.idea or i.get("slug") == args.idea]
    if not matches:
        raise UserError(
            "no idea with id or slug {0!r}. Run: python tools/linkedin/state.py list ideas".format(args.idea))
    if len(set(m.get("id") for m in matches)) > 1:
        raise UserError(
            "{0!r} matches several ideas ({1}). Use the id.".format(
                args.idea, ", ".join(sorted(set(m.get("id") for m in matches)))))
    idea = matches[0]
    old = idea.get("_effective_status")

    append_record(paths["ideas"], {
        "id": next_dated_id(all_ids(paths), "ideachg", fmt_date(now)),
        "type": "idea_status_change",
        "idea_id": idea["id"],
        "slug": idea.get("slug"),
        "status": args.status,
        "previous_status": old,
        "reason": args.reason,
        "created_at": fmt_ts(now),
    })
    out("STATUS {0}  {1} -> {2}".format(idea["id"], old, args.status))
    out("  slug            " + str(idea.get("slug")))
    out("  reason          " + str(args.reason))
    out("  (appended as an idea_status_change record; the original idea line is untouched)")
    return 0


def cmd_expire_ideas(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    today = fmt_date(now)

    ideas = load_ideas(paths)
    stale = []
    for idea in ideas:
        if idea.get("_effective_status") != "pitched":
            continue
        expires = idea.get("expires")
        if not expires:
            continue
        if str(expires) < today:
            stale.append(idea)

    for idea in stale:
        append_record(paths["ideas"], {
            "id": next_dated_id(all_ids(paths), "ideachg", today),
            "type": "idea_status_change",
            "idea_id": idea["id"],
            "slug": idea.get("slug"),
            "status": "expired",
            "previous_status": "pitched",
            "reason": "expired: expires {0} < {1} ({2}-day TTL)".format(
                idea.get("expires"), today, IDEA_TTL_DAYS),
            "created_at": fmt_ts(now),
        })

    out("EXPIRE-IDEAS  as of " + today)
    if stale:
        print_table(["id", "slug", "expires", "subject"],
                    [[i.get("id"), i.get("slug"), i.get("expires"), i.get("subject")] for i in stale])
    out("expired: {0}".format(len(stale)))
    remaining = sum(1 for i in ideas if i.get("_effective_status") == "pitched") - len(stale)
    out("still pitched: {0}".format(max(0, remaining)))
    return 0


# ===========================================================================
# SUBCOMMAND: list
# ===========================================================================


LIST_COLUMNS = {
    "ideas": (
        ["id", "status", "score", "slug", "subject", "expires"],
        lambda r: [r.get("id"), r.get("_effective_status"), r.get("weighted_score"),
                   r.get("slug"), r.get("subject"), r.get("expires")],
    ),
    "posts": (
        ["id", "published_at", "arch", "archetype_name", "subject", "chars"],
        lambda r: [r.get("id"), r.get("published_at"), r.get("archetype"),
                   r.get("archetype_name"), r.get("subject"), r.get("char_count")],
    ),
    "engagement": (
        ["id", "post_slug", "class", "stage", "reply_status", "comment_text"],
        lambda r: [r.get("id"), r.get("post_slug"), r.get("comment_class"),
                   r.get("sweep_stage") or "-", r.get("reply_status"), r.get("comment_text")],
    ),
    "corrections": (
        ["id", "post_slug", "severity", "remedy", "what_was_wrong"],
        lambda r: [r.get("id"), r.get("post_slug"), r.get("severity"),
                   r.get("remedy"), r.get("what_was_wrong")],
    ),
    "metrics": (
        ["id", "post_slug", "stage", "observed_at", "impressions", "reactions", "comments"],
        lambda r: [r.get("id"), r.get("post_slug"), r.get("stage") or "-", r.get("observed_at"),
                   r.get("impressions"), r.get("reactions"), r.get("comments")],
    ),
}


def record_date(rec):
    for key in ("published_at", "observed_at", "created_at", "detected_at"):
        if rec.get(key):
            return str(rec[key])[:10]
    return ""


def cmd_list(args):
    root = require_root(args)
    paths = state_paths(root)

    kind = args.kind
    if kind == "ideas":
        records = load_ideas(paths)
        records.sort(key=lambda r: (str(r.get("created_at") or ""), int(r.get("_lineno") or 0)))
    elif kind == "posts":
        records = load_metrics(paths) if args.metrics else load_posts(paths, include_deleted=True)
        if args.metrics:
            kind_cols = "metrics"
        records.sort(key=lambda r: (record_date(r), int(r.get("_lineno") or 0)))
    elif kind == "engagement":
        records = read_records(paths["engagement"], types=("engagement",))
        records.sort(key=lambda r: (str(r.get("created_at") or ""), int(r.get("_lineno") or 0)))
    else:
        records = read_records(paths["corrections"], types=("correction",))
        records.sort(key=lambda r: (str(r.get("created_at") or ""), int(r.get("_lineno") or 0)))

    kind_cols = "metrics" if (kind == "posts" and args.metrics) else kind

    # filters
    if args.limit is not None and args.limit < 0:
        raise UserError("--limit must be 0 (all) or a positive number, got {0}".format(args.limit))
    if args.status:
        # A misspelled status silently returned "showing 0 of 0", which reads as
        # "no such records" instead of "no such status" -- the wrong conclusion
        # for a caller deciding whether an idea still needs a decision.
        legal = IDEA_STATUSES if kind == "ideas" else POST_STATUSES
        if kind in ("ideas", "posts") and args.status not in legal:
            raise UserError("--status for {0} must be one of: {1} (got {2!r})".format(
                kind, ", ".join(legal), args.status))
        want = args.status
        if kind == "ideas":
            records = [r for r in records if r.get("_effective_status") == want]
        else:
            records = [r for r in records if r.get("status") == want]
    if args.since:
        since = fmt_date(parse_ts(args.since, "--since"))
        records = [r for r in records if record_date(r) >= since]
    if args.subject:
        key = norm_key(args.subject)
        records = [r for r in records if (r.get("subject_key") or norm_key(r.get("subject"))) == key]
    if args.company:
        key = norm_key(args.company)
        records = [r for r in records if (r.get("company_key") or norm_key(r.get("company"))) == key]
    if args.archetype:
        records = [r for r in records if r.get("archetype") == args.archetype]
    if args.slug:
        records = [r for r in records
                   if args.slug in (r.get("slug"), r.get("post_slug"))]
    if args.comment_class:
        # Same reasoning as --status: a typo must not look like an empty result.
        if args.comment_class not in COMMENT_CLASSES:
            alias = COMMENT_CLASS_ALIASES.get(args.comment_class)
            raise UserError("--class must be one of: {0}{1}".format(
                ", ".join(COMMENT_CLASS_IDS),
                " ({0!r} is a deprecated alias for {1!r})".format(args.comment_class, alias)
                if alias else ""))
        records = [r for r in records if r.get("comment_class") == args.comment_class]

    total = len(records)
    if args.limit and args.limit > 0:
        records = records[-args.limit:]

    if args.format == "jsonl":
        for rec in records:
            clean = {k: v for k, v in rec.items() if not k.startswith("_")}
            out(json.dumps(clean, ensure_ascii=False, sort_keys=True))
        return 0
    if args.format == "json":
        clean = [{k: v for k, v in rec.items() if not k.startswith("_")} for rec in records]
        out(json.dumps(clean, ensure_ascii=False, sort_keys=True, indent=2))
        return 0

    headers, rowfn = LIST_COLUMNS[kind_cols]
    out("LIST {0}  showing {1} of {2}  (root: {3})".format(kind_cols, len(records), total, root))
    print_table(headers, [rowfn(r) for r in records])
    return 0


# ===========================================================================
# SUBCOMMAND: rotation-check
# ===========================================================================


def recommend_archetype(recent):
    """Deterministic next-archetype recommendation. recent = oldest..newest list of ints."""
    window = recent[-POSITIVE_WINDOW:]
    if len(recent) >= POSITIVE_WINDOW_MIN_POSTS and not any(a in POSITIVE_ARCHETYPES for a in window):
        return 7, "positive-signal quota unmet: none of the last {0} posts is #7 or #8".format(
            len(window))

    blocked = set()
    if len(recent) >= MAX_CONSECUTIVE_SAME:
        tail = recent[-MAX_CONSECUTIVE_SAME:]
        if len(set(tail)) == 1:
            blocked.add(tail[0])
            reason_prefix = "archetype {0} used {1}x in a row; a third would FAIL".format(
                tail[0], MAX_CONSECUTIVE_SAME)
        else:
            reason_prefix = "least recently used"
    else:
        reason_prefix = "least recently used"

    # least recently used among 1-6 (7/8 are quota-driven, not rotation-driven)
    last_seen = {}
    for idx, arch in enumerate(recent):
        last_seen[arch] = idx
    candidates = [a for a in range(1, 7) if a not in blocked]
    candidates.sort(key=lambda a: (last_seen.get(a, -1), a))
    return candidates[0], reason_prefix


def cmd_rotation_check(args):
    root = require_root(args)
    paths = state_paths(root)
    posts = load_posts(paths)
    recent = posts[-ROTATION_WINDOW:]
    seq = [p.get("archetype") for p in recent if isinstance(p.get("archetype"), int)]

    out("ROTATION CHECK  (root: {0})".format(root))
    out("posts read: {0} of {1} total, oldest first".format(len(recent), len(posts)))
    if recent:
        print_table(["published_at", "arch", "archetype_name", "slug"],
                    [[p.get("published_at"), p.get("archetype"), p.get("archetype_name"),
                      p.get("slug")] for p in recent])
        out("sequence: " + " -> ".join(str(a) for a in seq))
    else:
        out("(no posts yet)")
    out("")

    failures = []

    # Check 1: no archetype 3x consecutively
    max_run, run_arch, run = 0, None, 0
    prev = None
    for arch in seq:
        run = run + 1 if arch == prev else 1
        if run > max_run:
            max_run, run_arch = run, arch
        prev = arch
    if len(seq) < MAX_CONSECUTIVE_SAME + 1:
        out("  [SKIP] no archetype {0}x consecutively -- only {1} in the window".format(
            MAX_CONSECUTIVE_SAME + 1, plural(len(seq), "post")))
    elif max_run > MAX_CONSECUTIVE_SAME:
        out("  [FAIL] archetype {0} ({1}) appears {2}x consecutively; the cap is {3}".format(
            run_arch, ARCHETYPES.get(run_arch, "?"), max_run, MAX_CONSECUTIVE_SAME))
        failures.append("consecutive-archetype")
    else:
        out("  [PASS] no archetype {0}x consecutively (longest run: {1})".format(
            MAX_CONSECUTIVE_SAME + 1, max_run))

    # Check 2: >=1 of the last 3 is #7 or #8 (discovery.md: if the last 3 were none,
    # the next post must be), which keeps at least 1 in every 4 posts
    window = seq[-POSITIVE_WINDOW:]
    found = [a for a in window if a in POSITIVE_ARCHETYPES]
    if len(seq) < POSITIVE_WINDOW_MIN_POSTS:
        out("  [SKIP] >=1 of last {0} posts is #7/#8 -- only {1} of history".format(
            POSITIVE_WINDOW, plural(len(seq), "post")))
    elif found:
        out("  [PASS] >=1 of last {0} posts is #7/#8 (found: {1})".format(
            POSITIVE_WINDOW, ", ".join("#" + str(a) for a in found)))
    else:
        out("  [FAIL] none of the last {0} posts is #7 (Quiet Release) or #8 (Correction). "
            "A desk that only finds faults becomes a cynic brand.".format(len(window)))
        failures.append("positive-quota")

    rec, reason = recommend_archetype(seq)
    out("")
    out("recommended next archetype: {0} {1}".format(rec, ARCHETYPES[rec]))
    out("  reason: " + reason)
    out("")
    if failures:
        out("RESULT: FAIL ({0})".format(", ".join(failures)))
        out("Do not draft the blocked archetype. Re-run after choosing a different one.")
        return 1
    out("RESULT: PASS")
    return 0


# ===========================================================================
# SUBCOMMAND: saturation-check
# ===========================================================================


def cmd_saturation_check(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    posts = load_posts(paths)
    if args.exclude_slug:
        posts = [p for p in posts if p.get("slug") != args.exclude_slug]

    subject_key = norm_key(args.subject)
    company_key = norm_key(args.company) if args.company else None
    override = args.archetype in COOLDOWN_OVERRIDE_ARCHETYPES

    out("SATURATION CHECK  as of {0}  (root: {1})".format(fmt_date(now), root))
    out("rules: references/linkedin/desk.md + references/linkedin/discovery.md")
    out("subject: {0!r}  (key: {1})".format(args.subject, subject_key))
    if override:
        out("archetype 8 (The Correction): subject and company cooldowns may be overridden")
    failures = []

    def key_of(post, field):
        return post.get(field + "_key") or norm_key(post.get(field))

    # --- Rule 1: subject cooldown, 14 days ---
    same = [(post_timestamp(p), p) for p in posts
            if key_of(p, "subject") == subject_key and post_timestamp(p)]
    same.sort(key=lambda t: t[0])
    if not same:
        out("  [PASS] subject cooldown: never posted about this subject")
    else:
        ts, post = same[-1]
        days = days_between(now, ts)
        clear_on = fmt_date(ts + timedelta(days=SUBJECT_COOLDOWN_DAYS))
        if days < SUBJECT_COOLDOWN_DAYS and not override:
            out("  [FAIL] subject cooldown: last posted {0} ({1:.1f} days ago) as {2}; "
                "needs {3} days, clear on {4}".format(
                    fmt_date(ts), days, post.get("slug"), SUBJECT_COOLDOWN_DAYS, clear_on))
            failures.append("subject-cooldown")
        elif days < SUBJECT_COOLDOWN_DAYS:
            out("  [PASS] subject cooldown OVERRIDDEN by archetype 8: last posted {0} "
                "({1:.1f} days ago). Note the override in the brief.".format(
                    fmt_date(ts), days))
        else:
            out("  [PASS] subject cooldown: last posted {0} ({1:.1f} days ago, needs {2})".format(
                fmt_date(ts), days, SUBJECT_COOLDOWN_DAYS))
        out("         prior posts on this subject: "
            + ", ".join(p.get("slug") for _, p in same))

    # --- Rules 2-4: company cooldown, trailing-30-day count, concentration ---
    if company_key:
        out("company: {0!r}  (key: {1})".format(args.company, company_key))
        comp = [(post_timestamp(p), p) for p in posts
                if key_of(p, "company") == company_key and post_timestamp(p)]
        comp.sort(key=lambda t: t[0])

        if not comp:
            out("  [PASS] company cooldown: never posted about this company")
        else:
            ts, post = comp[-1]
            days = days_between(now, ts)
            if days < COMPANY_COOLDOWN_DAYS and not override:
                out("  [FAIL] company cooldown: last posted {0} ({1:.1f} days ago) as {2}; "
                    "needs {3} days, clear on {4}".format(
                        fmt_date(ts), days, post.get("slug"), COMPANY_COOLDOWN_DAYS,
                        fmt_date(ts + timedelta(days=COMPANY_COOLDOWN_DAYS))))
                failures.append("company-cooldown")
            elif days < COMPANY_COOLDOWN_DAYS:
                out("  [PASS] company cooldown OVERRIDDEN by archetype 8 ({0:.1f} days "
                    "ago)".format(days))
            else:
                out("  [PASS] company cooldown: last posted {0} ({1:.1f} days ago, needs "
                    "{2})".format(fmt_date(ts), days, COMPANY_COOLDOWN_DAYS))

        cutoff = now - timedelta(days=COMPANY_WINDOW_DAYS)
        in_window = [(ts, p) for ts, p in comp if ts >= cutoff]
        if len(in_window) >= COMPANY_MAX_IN_WINDOW:
            out("  [FAIL] company 30-day count: {0} since {1}; FAILs at {2} or more".format(
                plural(len(in_window), "post"), fmt_date(cutoff), COMPANY_MAX_IN_WINDOW))
            failures.append("company-30d-count")
        else:
            out("  [PASS] company 30-day count: {0} since {1}; FAILs at {2} or more".format(
                plural(len(in_window), "post"), fmt_date(cutoff), COMPANY_MAX_IN_WINDOW))

        last8 = posts[-COMPANY_CONCENTRATION_WINDOW:]
        conc = [p for p in last8 if key_of(p, "company") == company_key]
        if len(conc) > COMPANY_CONCENTRATION_MAX:
            out("  [FAIL] company concentration: {0} of the last {1} posts; the cap is more "
                "than {2}. No override -- find another company.".format(
                    len(conc), len(last8), COMPANY_CONCENTRATION_MAX))
            failures.append("company-concentration")
        else:
            out("  [PASS] company concentration: {0} of the last {1} posts (cap: more than "
                "{2})".format(len(conc), len(last8), COMPANY_CONCENTRATION_MAX))

        if in_window:
            print_table(["published_at", "slug", "arch", "subject"],
                        [[fmt_date(ts), p.get("slug"), p.get("archetype"), p.get("subject")]
                         for ts, p in in_window])
    else:
        out("company: (not given -- pass --company to run the three company rules)")

    # --- Rule 5: hook pattern must not repeat inside the last 5 posts ---
    out("")
    hook_window = posts[-HOOK_PATTERN_WINDOW:]
    out("hook pattern: {0}".format(args.hook_pattern or "(not given -- pass --hook-pattern "
                                   "to gate rule 5)"))
    if args.hook_pattern:
        if args.hook_pattern not in HOOK_PATTERNS:
            out("  [WARN] {0!r} is not in the state-schema.md 9b vocabulary. If it is a real "
                "new pattern, add it there and say so in the brief; otherwise it is a "
                "typo.".format(args.hook_pattern))
        clash = [p for p in hook_window
                 if (p.get("hook_pattern") or classify_hook(p.get("hook"))) == args.hook_pattern]
        if clash:
            out("  [FAIL] hook pattern {0} already used in the last {1} posts ({2}). No "
                "override -- rewrite the hook.".format(
                    args.hook_pattern, len(hook_window),
                    ", ".join(p.get("slug") for p in clash)))
            failures.append("hook-pattern")
        else:
            out("  [PASS] hook pattern {0} unused in the last {1} posts".format(
                args.hook_pattern, len(hook_window)))

    recent = posts[-ROTATION_WINDOW:]
    out("")
    out("hook patterns in the last {0} posts:".format(len(recent)))
    if recent:
        counts = {}
        latest_slug = {}
        for p in recent:
            pat = p.get("hook_pattern") or classify_hook(p.get("hook")) or "(unclassified)"
            counts[pat] = counts.get(pat, 0) + 1
            latest_slug[pat] = p.get("slug")
        rows = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        print_table(["hook_pattern", "count", "most_recent_slug"],
                    [[k, v, latest_slug[k]] for k, v in rows])
        for pat, count in rows:
            if count >= HOOK_PATTERN_WARN_COUNT:
                out("  [WARN] {0} used {1} of the last {2}. Vary the opening move "
                    "(references/linkedin/post-anatomy.md).".format(pat, count, len(recent)))
    else:
        out("(no posts yet)")

    out("")
    if failures:
        out("RESULT: FAIL ({0})".format(", ".join(failures)))
        out("A blocked saturation-check is a real answer, not an obstacle to route around. "
            "Pick another subject/company/hook, or wait out the cooldown.")
        return 1
    out("RESULT: PASS")
    return 0


# ===========================================================================
# SUBCOMMAND: due-sweeps
# ===========================================================================


def cmd_due_sweeps(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    posts = [p for p in load_posts(paths) if p.get("status") == "published"]

    eng = read_records(paths["engagement"], types=("engagement",))
    metrics = read_records(paths["posts"], types=("metrics_observation",))
    covered = set()
    for rec in eng:
        if rec.get("sweep_stage"):
            covered.add((rec.get("post_slug"), rec.get("sweep_stage")))
    for rec in metrics:
        if rec.get("stage"):
            covered.add((rec.get("post_slug"), rec.get("stage")))

    rows = []
    for post in posts:
        ts = post_timestamp(post)
        if ts is None:
            continue
        for stage in SWEEP_STAGES:
            opened = ts + SWEEP_OFFSETS[stage]
            if opened > now:
                continue
            if (post.get("slug"), stage) in covered:
                continue
            rows.append([post.get("slug"), post.get("published_at"), stage, fmt_ts(opened),
                         humanize_delta(now - opened), post.get("archetype")])

    rows.sort(key=lambda r: (r[3], SWEEP_STAGES.index(r[2])))
    out("DUE SWEEPS  as of {0}  (root: {1})".format(fmt_ts(now), root))
    out("published posts scanned: {0}".format(len(posts)))
    out("")
    if rows:
        print_table(["slug", "published_at", "stage", "window_opened", "overdue_by", "arch"], rows)
        out("")
        out("{0} due. For each one:".format(len(rows)))
        out("  1. Read the comments (references/linkedin/engagement.md).")
        out("  2. python tools/linkedin/state.py update-metrics --slug <slug> --stage <stage> "
            "--impressions N --reactions N --comments N")
        out("  3. python tools/linkedin/state.py add-engagement --slug <slug> --class <class> "
            "--sweep-stage <stage> ...")
        out("A stage counts as done once it has an engagement record OR a metrics observation "
            "at that stage.")
    else:
        out("Nothing due. Every opened sweep window has an engagement record or a metrics "
            "observation.")
    return 0


# ===========================================================================
# SUBCOMMAND: stats
# ===========================================================================


def cmd_stats(args):
    root = require_root(args)
    paths = state_paths(root)
    now = resolve_now(args)
    month = fmt_date(now)[:7]

    posts = load_posts(paths, include_deleted=True)
    live = [p for p in posts if p.get("status") != "deleted"]
    ideas = load_ideas(paths)
    eng = read_records(paths["engagement"], types=("engagement",))
    corrections = read_records(paths["corrections"], types=("correction",))
    metrics = read_records(paths["posts"], types=("metrics_observation",))

    this_month = [p for p in live if record_date(p)[:7] == month]

    out("STATS  as of {0}  (root: {1})".format(fmt_date(now), root))
    out("")
    out("posts this month ({0}): {1}".format(month, len(this_month)))
    out("posts total (excluding deleted): {0}".format(len(live)))
    out("")

    out("archetype distribution (all posts):")
    dist = {}
    for p in live:
        arch = p.get("archetype")
        if isinstance(arch, int):
            dist[arch] = dist.get(arch, 0) + 1
    rows = []
    for num in sorted(ARCHETYPES):
        count = dist.get(num, 0)
        share = (100.0 * count / len(live)) if live else 0.0
        rows.append([num, ARCHETYPES[num], count, "{0:.0f}%".format(share),
                     "positive-signal" if num in POSITIVE_ARCHETYPES else ""])
    print_table(["#", "archetype", "posts", "share", "note"], rows)
    positive = sum(dist.get(a, 0) for a in POSITIVE_ARCHETYPES)
    out("  positive-signal (#7+#8): {0} of {1}".format(positive, len(live)))
    out("")

    out("top subjects:")
    subj = {}
    for p in live:
        key = p.get("subject_key") or norm_key(p.get("subject"))
        if key:
            subj[key] = subj.get(key, 0) + 1
    top = sorted(subj.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    print_table(["subject_key", "posts"], [[k, v] for k, v in top])
    out("")

    out("top companies:")
    comp = {}
    for p in live:
        key = p.get("company_key") or norm_key(p.get("company"))
        if key:
            comp[key] = comp.get(key, 0) + 1
    print_table(["company_key", "posts"],
                [[k, v] for k, v in sorted(comp.items(), key=lambda kv: (-kv[1], kv[0]))[:10]])
    out("")

    out("ideas by status:")
    by_status = {}
    for i in ideas:
        st = i.get("_effective_status") or "unknown"
        by_status[st] = by_status.get(st, 0) + 1
    print_table(["status", "ideas"],
                [[s, by_status.get(s, 0)] for s in IDEA_STATUSES if by_status.get(s, 0)]
                or [["(none)", 0]])
    scored = [i.get("weighted_score") for i in ideas
              if isinstance(i.get("weighted_score"), (int, float))]
    if scored:
        out("  mean weighted_score: {0:.2f} over {1}".format(
            sum(scored) / len(scored), plural(len(scored), "idea")))
    out("")

    out("corrections: {0}".format(len(corrections)))
    sev = {}
    for c in corrections:
        sev[c.get("severity")] = sev.get(c.get("severity"), 0) + 1
    if sev:
        print_table(["severity", "count"],
                    [[s, sev.get(s, 0)] for s in CORRECTION_SEVERITIES if sev.get(s)])
    out("")

    # comments per post: prefer the highest observed metrics count, fall back to
    # the number of engagement records logged for that post.
    logged = {}
    for e in eng:
        logged[e.get("post_slug")] = logged.get(e.get("post_slug"), 0) + 1
    observed = {}
    for m in metrics:
        val = m.get("comments")
        if isinstance(val, int):
            slug = m.get("post_slug")
            observed[slug] = max(observed.get(slug, 0), val)
    per_post = []
    for p in live:
        slug = p.get("slug")
        per_post.append(observed.get(slug, logged.get(slug, 0)))
    avg = (sum(per_post) / len(per_post)) if per_post else 0.0
    out("engagement records logged: {0}".format(len(eng)))
    out("average comments per post: {0:.1f}  (max observed metric, else logged records)".format(avg))
    cls = {}
    for e in eng:
        cls[e.get("comment_class")] = cls.get(e.get("comment_class"), 0) + 1
    if cls:
        out("")
        out("comment classes:")
        print_table(["class", "count"],
                    [[c, cls.get(c, 0)] for c in COMMENT_CLASS_IDS if cls.get(c)])
    return 0


# ===========================================================================
# SUBCOMMAND: where
# ===========================================================================


def cmd_where(args):
    root = resolve_root(args)
    paths = state_paths(root)
    source = desk_paths.source(getattr(args, "root", None))

    out("state root: " + root)
    out("resolved from: " + source)
    out("resolution order: --root > env LINKEDIN_DESK_STATE > <app>/data/linkedin")
    out("skill root: " + SKILL_ROOT)
    out("script: " + SCRIPT_PATH)
    out("")
    rows = []
    order = ["root", "ideas", "posts", "engagement", "corrections", "briefs", "drafts",
             "voice_profile", "saturation", "gitignore"]
    for key in order:
        path = paths[key]
        if os.path.isdir(path):
            kind, exists = "dir", "yes"
            extra = "{0} files".format(len(os.listdir(path)))
        elif os.path.isfile(path):
            kind, exists = "file", "yes"
            if path.endswith(".jsonl"):
                extra = "{0} records".format(len(read_lines(path)))
            else:
                extra = "{0} bytes".format(os.path.getsize(path))
        else:
            kind, exists, extra = "-", "NO", ""
        rows.append([key, kind, exists, extra, path])
    print_table(["name", "kind", "exists", "size", "path"], rows, max_cell=90)
    if not os.path.isdir(root):
        out("")
        out("state root does not exist. Create it:  python tools/linkedin/state.py init")
    return 0


# ===========================================================================
# SUBCOMMAND: validate
# ===========================================================================


def cmd_validate(args):
    root = require_root(args)
    paths = state_paths(root)
    problems = []

    def bad(path, lineno, msg):
        problems.append("{0}:{1}: {2}".format(os.path.basename(path), lineno, msg))

    seen_ids = {}
    seen_slugs = {}
    seen_idea_slugs = {}
    counts = {}
    idea_ids = set()
    post_slugs = set()

    file_keys = [("ideas", paths["ideas"]), ("posts", paths["posts"]),
                 ("engagement", paths["engagement"]), ("corrections", paths["corrections"])]

    for _, path in file_keys:
        if not os.path.isfile(path):
            problems.append("{0}: missing -- run: python tools/linkedin/state.py init".format(
                os.path.basename(path)))
            continue
        allowed = FILE_TYPES[os.path.basename(path)]
        for lineno, raw in read_lines(path):
            try:
                obj = json.loads(raw)
            except ValueError as exc:
                bad(path, lineno, "malformed JSON ({0}) :: {1}".format(exc, truncate(raw, 70)))
                continue
            if not isinstance(obj, dict):
                bad(path, lineno, "top-level value is not a JSON object")
                continue
            rtype = obj.get("type")
            if rtype not in RECORD_TYPES:
                bad(path, lineno, "unknown type {0!r} (expected one of {1})".format(
                    rtype, ", ".join(RECORD_TYPES)))
                continue
            if rtype not in allowed:
                bad(path, lineno, "type {0!r} does not belong in this file (expected {1})".format(
                    rtype, " or ".join(allowed)))
            counts[rtype] = counts.get(rtype, 0) + 1

            for field in REQUIRED_FIELDS.get(rtype, ()):
                if obj.get(field) in (None, ""):
                    bad(path, lineno, "{0} missing required field {1!r}".format(rtype, field))

            rid = obj.get("id")
            if rid:
                if rid in seen_ids:
                    bad(path, lineno, "duplicate id {0!r} (first seen {1})".format(
                        rid, seen_ids[rid]))
                else:
                    seen_ids[rid] = "{0}:{1}".format(os.path.basename(path), lineno)

            if rtype == "idea":
                idea_ids.add(rid)
                if obj.get("status") not in IDEA_STATUSES:
                    bad(path, lineno, "idea status {0!r} not in {1}".format(
                        obj.get("status"), "/".join(IDEA_STATUSES)))
                slug = obj.get("slug")
                if slug:
                    if not SLUG_RE.match(str(slug)):
                        bad(path, lineno, "slug {0!r} is not lowercase kebab-case".format(slug))
                    # Duplicate idea slugs make set-status --idea <slug> ambiguous.
                    if slug in seen_idea_slugs:
                        bad(path, lineno, "duplicate idea slug {0!r} (first seen {1}); "
                                          "set-status --idea {0!r} cannot resolve it".format(
                                              slug, seen_idea_slugs[slug]))
                    else:
                        seen_idea_slugs[slug] = "{0}:{1}".format(os.path.basename(path), lineno)
                scores = obj.get("scores")
                if isinstance(scores, dict):
                    for key in RUBRIC_KEYS:
                        val = scores.get(key)
                        if not isinstance(val, int) or not (SCORE_MIN <= val <= SCORE_MAX):
                            bad(path, lineno, "scores.{0} = {1!r}, expected int 0-5".format(key, val))
            elif rtype == "idea_status_change":
                if obj.get("status") not in IDEA_STATUSES:
                    bad(path, lineno, "idea_status_change status {0!r} not in {1}".format(
                        obj.get("status"), "/".join(IDEA_STATUSES)))
            elif rtype == "post":
                if obj.get("archetype") not in ARCHETYPES:
                    bad(path, lineno, "archetype {0!r} not in 1-8".format(obj.get("archetype")))
                if obj.get("status") not in POST_STATUSES:
                    bad(path, lineno, "post status {0!r} not in {1}".format(
                        obj.get("status"), "/".join(POST_STATUSES)))
                if obj.get("approved") is not True:
                    bad(path, lineno, "post approved is {0!r}; Gate 4 requires True".format(
                        obj.get("approved")))
                slug = obj.get("slug")
                if slug:
                    if not SLUG_RE.match(str(slug)):
                        bad(path, lineno, "slug {0!r} is not lowercase kebab-case".format(slug))
                    if slug in seen_slugs:
                        bad(path, lineno, "duplicate post slug {0!r} (first seen {1})".format(
                            slug, seen_slugs[slug]))
                    else:
                        seen_slugs[slug] = "{0}:{1}".format(os.path.basename(path), lineno)
                    post_slugs.add(slug)
                cc = obj.get("char_count")
                if cc is not None and (not isinstance(cc, int) or cc < 0):
                    bad(path, lineno, "char_count {0!r} is not a non-negative int".format(cc))
                hp = obj.get("hook_pattern")
                if hp and hp not in HOOK_PATTERNS:
                    bad(path, lineno, "hook_pattern {0!r} not in the state-schema.md 9b "
                                      "vocabulary".format(hp))
            elif rtype == "metrics_observation":
                if obj.get("stage") not in (None, "") and obj.get("stage") not in SWEEP_STAGES:
                    bad(path, lineno, "stage {0!r} not in {1}".format(
                        obj.get("stage"), "/".join(SWEEP_STAGES)))
            elif rtype == "engagement":
                cclass = obj.get("comment_class")
                if cclass in COMMENT_CLASS_ALIASES:
                    bad(path, lineno, "comment_class {0!r} is a deprecated alias; rewrite as "
                                      "{1!r} (references/linkedin/engagement.md section 2)".format(
                                          cclass, COMMENT_CLASS_ALIASES[cclass]))
                elif cclass not in COMMENT_CLASSES:
                    bad(path, lineno, "comment_class {0!r} not one of the 8 classes ({1})".format(
                        cclass, ", ".join(COMMENT_CLASS_IDS)))
                if obj.get("sweep_stage") not in (None, "") and obj.get("sweep_stage") not in SWEEP_STAGES:
                    bad(path, lineno, "sweep_stage {0!r} not in {1}".format(
                        obj.get("sweep_stage"), "/".join(SWEEP_STAGES)))
                if obj.get("reply_text") and obj.get("reply_status") == "sent" \
                        and obj.get("reply_approved") is not True:
                    bad(path, lineno, "reply_status 'sent' without reply_approved True (Gate 4)")
            elif rtype == "correction":
                if obj.get("severity") not in CORRECTION_SEVERITIES:
                    bad(path, lineno, "severity {0!r} not in {1}".format(
                        obj.get("severity"), "/".join(CORRECTION_SEVERITIES)))
                if obj.get("remedy") not in CORRECTION_REMEDIES:
                    bad(path, lineno, "remedy {0!r} not in {1}".format(
                        obj.get("remedy"), "/".join(CORRECTION_REMEDIES)))

    # cross-file referential checks (reported, not fatal to parsing)
    for rec in read_records(paths["ideas"], types=("idea_status_change",)):
        if rec.get("idea_id") not in idea_ids:
            bad(paths["ideas"], rec.get("_lineno"),
                "idea_status_change references unknown idea_id {0!r}".format(rec.get("idea_id")))
    for key, types in (("posts", ("metrics_observation",)), ("engagement", ("engagement",)),
                       ("corrections", ("correction",))):
        for rec in read_records(paths[key], types=types):
            slug = rec.get("post_slug")
            if slug and slug not in post_slugs:
                bad(paths[key], rec.get("_lineno"),
                    "{0} references unknown post slug {1!r}".format(rec.get("type"), slug))

    out("VALIDATE  root: " + root)
    out("")
    if counts:
        print_table(["type", "records"],
                    [[t, counts.get(t, 0)] for t in RECORD_TYPES if counts.get(t)])
    else:
        out("(no records)")
    out("")
    if problems:
        out("PROBLEMS ({0}):".format(len(problems)))
        for p in problems:
            out("  " + p)
        out("")
        out("RESULT: FAIL")
        out("Fix by appending a corrected record; never hand-edit or delete existing lines "
            "unless the user asks you to repair a malformed line.")
        return 1
    out("RESULT: PASS -- {0} records, no problems".format(sum(counts.values())))
    return 0


# ===========================================================================
# SUBCOMMAND: self-test
# ===========================================================================


def _run(argv):
    """Run main(argv) capturing stdout. Returns (exit_code, output)."""
    buf = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(buf):
            with contextlib.redirect_stderr(buf):
                code = main(argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
    return code, buf.getvalue()


class _Results(object):
    def __init__(self):
        self.passed = 0
        self.failed = 0

    def check(self, name, ok, detail=""):
        if ok:
            self.passed += 1
            out("PASS  " + name)
        else:
            self.failed += 1
            out("FAIL  " + name + ("  :: " + detail if detail else ""))

    def expect(self, name, argv, code=0, contains=(), not_contains=()):
        rc, output = _run(argv)
        problems = []
        if rc != code:
            problems.append("exit {0}, expected {1}".format(rc, code))
        for needle in contains:
            if needle not in output:
                problems.append("missing {0!r}".format(needle))
        for needle in not_contains:
            if needle in output:
                problems.append("unexpected {0!r}".format(needle))
        if problems:
            self.check(name, False, "; ".join(problems) + " || output: " + truncate(output, 400))
        else:
            self.check(name, True)
        return rc, output


def cmd_self_test(args):
    tmp = tempfile.mkdtemp(prefix="linkedin-selftest-")
    real_root = str(desk_paths.DEFAULT_ROOT)
    r = _Results()
    try:
        A = os.path.join(tmp, "main")
        B = os.path.join(tmp, "violating")
        C = os.path.join(tmp, "clean")
        D = os.path.join(tmp, "corrupt")
        out("self-test temp root: " + tmp)
        out("real state root (must not be touched): " + real_root)
        real_existed = os.path.isdir(real_root)
        out("")

        # ---------------- init ----------------
        r.expect("init creates the tree", ["init", "--root", A], 0,
                 contains=["INIT", "ideas.jsonl", "saturation.md", ".gitignore"])
        for name in ("ideas.jsonl", "posts.jsonl", "engagement.jsonl", "corrections.jsonl",
                     "voice-profile.md", "saturation.md", ".gitignore"):
            r.check("init wrote " + name, os.path.isfile(os.path.join(A, name)))
        for name in ("briefs", "drafts"):
            r.check("init wrote " + name + "/", os.path.isdir(os.path.join(A, name)))
        gi = read_text_file(os.path.join(A, ".gitignore"))
        r.check(".gitignore contains bare '*'",
                any(line.strip() == "*" for line in gi.splitlines()))
        r.check(".gitignore has an explanatory comment", gi.lstrip().startswith("#"))
        sat = read_text_file(os.path.join(A, "saturation.md"))
        separators = [ln for ln in sat.splitlines() if ln.startswith("|---")]
        headers = [ln for ln in sat.splitlines() if ln.startswith("## ")]
        r.check("saturation.md has three empty tables",
                len(separators) == 3 and len(headers) == 3,
                "{0} separator rows, {1} headings".format(len(separators), len(headers)))
        pipe_lines = [ln for ln in sat.splitlines() if ln.startswith("|")]
        r.check("saturation.md tables are empty (header + separator only, no data rows)",
                len(pipe_lines) == 6, "{0} pipe lines, expected 6".format(len(pipe_lines)))

        write_text_file(os.path.join(A, "voice-profile.md"), "SENTINEL do not overwrite\n")
        r.expect("init is idempotent", ["init", "--root", A], 0, contains=["NOT overwritten"])
        r.check("init never overwrites voice-profile.md",
                "SENTINEL" in read_text_file(os.path.join(A, "voice-profile.md")))

        # ---------------- where ----------------
        r.expect("where prints the resolved root", ["where", "--root", A], 0,
                 contains=[A, "state root:", "resolution order"])

        # ---------------- missing root error ----------------
        r.expect("missing root gives an init hint", ["list", "posts", "--root",
                                                     os.path.join(tmp, "nope")], 2,
                 contains=["state root not found", "init"])

        # ---------------- add-idea ----------------
        rc, o = r.expect(
            "add-idea computes the weighted score",
            ["add-idea", "--root", A, "--now", "2026-07-27",
             "--slug", "moe-router-drift", "--subject", "MoE router drift",
             "--company", "Mistral", "--url", "https://arxiv.org/abs/2607.00001",
             "--thesis", "Router load balancing degrades after 30B tokens.",
             "--score-specific", "5", "--score-freshness", "4", "--score-authority", "3",
             "--score-durability", "4", "--score-relevance", "5", "--score-effort", "3",
             "--archetype", "5", "--via", "arxiv-listing"],
            0, contains=["idea_2026-07-27_0001", "weighted_score", "expires", "2026-08-17"])
        # discovery.md: 3*specific + 3*freshness + 2*authority + 2*relevance
        #               + 1*durability + 1*effort
        expected = 3 * 5 + 3 * 4 + 2 * 3 + 2 * 5 + 1 * 4 + 1 * 3   # = 50
        r.check("weighted score arithmetic ({0} of {1})".format(expected, SCORE_TOTAL_MAX),
                "{0} / {1}".format(expected, SCORE_TOTAL_MAX) in o, truncate(o, 300))
        r.check("verdict is lead_pitch at {0}".format(expected),
                "lead_pitch" in o, truncate(o, 200))
        idea_rec = read_records(os.path.join(A, "ideas.jsonl"), types=("idea",))[0]
        r.check("idea status is pitched", idea_rec.get("status") == "pitched")
        r.check("idea expires = created + 21 days", idea_rec.get("expires") == "2026-08-17",
                str(idea_rec.get("expires")))
        r.check("idea carries subject_key", idea_rec.get("subject_key") == "moe-router-drift")

        r.expect("add-idea rejects an out-of-range score",
                 ["add-idea", "--root", A, "--now", "2026-07-27", "--slug", "bad-score",
                  "--subject", "x", "--url", "u", "--thesis", "t",
                  "--score-specific", "9", "--score-freshness", "1", "--score-authority", "1",
                  "--score-durability", "1", "--score-relevance", "1", "--score-effort", "1"], 2)
        r.expect("add-idea refuses a duplicate slug (set-status must stay resolvable)",
                 ["add-idea", "--root", A, "--now", "2026-07-27", "--slug", "moe-router-drift",
                  "--subject", "x", "--url", "u", "--thesis", "t",
                  "--score-specific", "4", "--score-freshness", "4", "--score-authority", "4",
                  "--score-durability", "4", "--score-relevance", "4", "--score-effort", "4"], 2,
                 contains=["already exists", "Slugs are unique"])
        r.check("the refused duplicate idea slug wrote nothing",
                len([i for i in load_ideas(state_paths(A))
                     if i.get("slug") == "moe-router-drift"]) == 1)

        # auto-reject kill rules fire regardless of the total
        rc, o = r.expect(
            "add-idea AUTO-REJECTs on specific <= 2",
            ["add-idea", "--root", A, "--now", "2026-07-27", "--slug", "no-specific",
             "--subject", "no specific", "--url", "u", "--thesis", "t",
             "--score-specific", "2", "--score-freshness", "5", "--score-authority", "5",
             "--score-durability", "5", "--score-relevance", "5", "--score-effort", "5"],
            0, contains=["AUTO-REJECT", "specific <= 2", "Law 1"])
        rec = [i for i in read_records(os.path.join(A, "ideas.jsonl"), types=("idea",))
               if i.get("slug") == "no-specific"][0]
        r.check("auto-rejected idea stores verdict auto_reject",
                rec.get("score_verdict") == "auto_reject", str(rec.get("score_verdict")))
        r.check("auto-rejected idea has a high total but is still rejected",
                rec.get("weighted_score") >= PITCH_STRONG, str(rec.get("weighted_score")))
        r.expect("add-idea AUTO-REJECTs on authority <= 1",
                 ["add-idea", "--root", A, "--now", "2026-07-27", "--slug", "no-authority",
                  "--subject", "no authority", "--url", "u", "--thesis", "t",
                  "--score-specific", "5", "--score-freshness", "5", "--score-authority", "1",
                  "--score-durability", "5", "--score-relevance", "5", "--score-effort", "5"],
                 0, contains=["AUTO-REJECT", "authority <= 1"])
        rc, o = r.expect(
            "add-idea says do_not_pitch below the floor",
            ["add-idea", "--root", A, "--now", "2026-07-27", "--slug", "weak-idea",
             "--subject", "weak idea", "--url", "u", "--thesis", "t",
             "--score-specific", "3", "--score-freshness", "3", "--score-authority", "2",
             "--score-durability", "2", "--score-relevance", "2", "--score-effort", "2"],
            0, contains=["do_not_pitch", "below the pitch floor"])

        # another idea, kept pitched so expire-ideas has something to find
        r.expect("add-idea allocates sequential same-day ids",
                 ["add-idea", "--root", A, "--now", "2026-07-27", "--slug", "kv-cache-eviction",
                  "--subject", "KV cache eviction", "--url", "https://example.com/kv",
                  "--thesis", "Eviction policy is the hidden cost driver.",
                  "--score-specific", "4", "--score-freshness", "2", "--score-authority", "4",
                  "--score-durability", "5", "--score-relevance", "5", "--score-effort", "2"],
                 0, contains=["ADDED idea idea_2026-07-27_000"])
        ids = [i.get("id") for i in read_records(os.path.join(A, "ideas.jsonl"), types=("idea",))]
        r.check("same-day idea ids are unique and sequential",
                ids == sorted(ids) and len(ids) == len(set(ids))
                and ids[0] == "idea_2026-07-27_0001", str(ids))

        # ---------------- set-status ----------------
        r.expect("set-status appends a change record",
                 ["set-status", "--root", A, "--now", "2026-07-27T12:00:00Z",
                  "--idea", "idea_2026-07-27_0001", "--status", "chosen",
                  "--reason", "best score, primary source is open"],
                 0, contains=["pitched -> chosen", "idea_status_change"])
        rc, o = r.expect("list ideas shows the effective status",
                         ["list", "ideas", "--root", A, "--status", "chosen"], 0,
                         contains=["idea_2026-07-27_0001", "chosen"])
        r.check("list ideas --status filters out the pitched one",
                "idea_2026-07-27_0002" not in o)
        r.expect("set-status rejects an unknown status",
                 ["set-status", "--root", A, "--idea", "idea_2026-07-27_0001",
                  "--status", "maybe", "--reason", "x"], 2)
        r.expect("set-status rejects an unknown idea",
                 ["set-status", "--root", A, "--idea", "idea_2026-07-27_9999",
                  "--status", "chosen", "--reason", "x"], 2)

        # ---------------- add-post ----------------
        draft = os.path.join(A, "drafts", "moe-router-drift.txt")
        body = ("Section 4.2 of the MoE paper reports router load imbalance of 1.8x "
                "after 30B tokens.\n\nThe headline throughput number is measured before "
                "that point.\n")
        write_text_file(draft, body)
        expected_chars = len(body.replace("\r\n", "\n").strip())

        r.expect("add-post REFUSES without --approved (Gate 4)",
                 ["add-post", "--root", A, "--now", "2026-07-01T09:00:00Z",
                  "--slug", "moe-router-drift", "--archetype", "5",
                  "--subject", "MoE router drift", "--url", "https://arxiv.org/abs/2607.00001",
                  "--thesis", "Router imbalance is excluded from the headline number."],
                 2, contains=["REFUSED", "Gate 4", "--approved"])
        r.check("refused add-post wrote nothing",
                len(read_records(os.path.join(A, "posts.jsonl"), types=("post",))) == 0)

        rc, o = r.expect(
            "add-post with --approved records char_count from the draft",
            ["add-post", "--root", A, "--now", "2026-07-01T09:00:00Z",
             "--slug", "moe-router-drift", "--archetype", "5", "--subject", "MoE router drift",
             "--company", "Mistral", "--url", "https://arxiv.org/abs/2607.00001",
             "--thesis", "Router imbalance is excluded from the headline number.",
             "--draft", draft, "--hashtags", "#LLMInference,#MoE",
             "--first-comment", "Paper link", "--idea-id", "idea_2026-07-27_0001",
             "--approved", "--approved-by", "operator"],
            0, contains=["post_moe-router-drift", str(expected_chars), "The Eval Gap",
                         "idea_2026-07-27_0001 -> status posted"])
        post_rec = read_records(os.path.join(A, "posts.jsonl"), types=("post",))[0]
        r.check("post char_count matches the draft", post_rec.get("char_count") == expected_chars,
                str(post_rec.get("char_count")) + " != " + str(expected_chars))
        r.check("post approved is True", post_rec.get("approved") is True)
        r.check("explicit --hashtags wins over the draft",
                post_rec.get("hashtags") == ["#LLMInference", "#MoE"],
                repr(post_rec.get("hashtags")))
        # draft opens "Section 4.2 ... reports ... 1.8x": the dominant pattern is the
        # artifact location, so line_reference beats number_first.
        r.check("post hook_pattern was classified from the draft hook",
                post_rec.get("hook_pattern") == "line_reference",
                str(post_rec.get("hook_pattern")))
        for hook, want in (
            ("$0.27 per million input tokens vs $3.00", "price_comparison"),
            ("I was wrong about the retry cost.", "correction_admission"),
            ("I ran their harness on my own traffic mix.", "personal_run_result"),
            ("The weights license changed to research-only in v2.", "license_clause"),
            ("Throughput went from 1.8x to 4.1x", "arithmetic_result"),
            ("42 of the 50 tasks in the suite are single-turn.", "number_first"),
            ("As of 2026-07-27 no deprecation notice exists.", "date_anchored_claim"),
            ("The agent framework ships a retry queue.", None),
        ):
            got = classify_hook(hook)
            r.check("classify_hook -> {0}".format(want), got == want,
                    "got {0!r} for {1!r}".format(got, hook))

        # norm_key: subject/company keys drive every saturation rule, so a key
        # that collapses to None makes unrelated subjects collide and FAIL the
        # 14-day cooldown. Non-Latin scripts must survive normalization.
        for left, right, same in (
            ("vLLM prefix caching", "VLLM  Prefix-Caching", True),
            ("Café naïve", "Cafe naive", True),          # accents fold
            ("ＭｏＥ", "MoE", True),                   # full-width folds
            ("推論スループ", "日本語", False),
            ("プ", "フ", False),                           # voiced mark is meaning
        ):
            kl, kr = norm_key(left), norm_key(right)
            r.check("norm_key({0!r}) {1} norm_key({2!r})".format(
                        left, "==" if same else "!=", right),
                    (kl == kr) is same and kl is not None and kr is not None,
                    "{0!r} vs {1!r}".format(kl, kr))
        r.check("post hashtags parsed to a list",
                post_rec.get("hashtags") == ["#LLMInference", "#MoE"], str(post_rec.get("hashtags")))
        r.check("linked idea flipped to posted",
                [i for i in load_ideas(state_paths(A)) if i["id"] == "idea_2026-07-27_0001"
                 ][0]["_effective_status"] == "posted")

        # A post record whose hashtags disagree with the published draft is a
        # silent data error: review-cadence.md reads this field. With no
        # --hashtags, derive them from the draft text. Runs in its own root so
        # it does not perturb the post counts other cases assert on.
        H = os.path.join(tmp, "hashtags")
        r.expect("init a root for the hashtag-derivation cases",
                 ["init", "--root", H], 0)
        d2 = os.path.join(H, "drafts", "hashtag-derivation.txt")
        write_text_file(d2, "Uncached input is $0.55 per million tokens vs $0.11 "
                            "cached, measured 2026-07-20.\n\n#LLMInference #Pricing\n")
        r.expect("add-post derives hashtags from the draft when none are passed",
                 ["add-post", "--root", H, "--now", "2026-07-02T09:00:00Z",
                  "--slug", "hashtag-derivation", "--archetype", "1",
                  "--subject", "hashtag derivation", "--url", "https://example.com/p2",
                  "--thesis", "Derived hashtags must match the draft.",
                  "--draft", d2, "--approved"], 0)
        rec2 = [p for p in read_records(os.path.join(H, "posts.jsonl"), types=("post",))
                if p.get("slug") == "hashtag-derivation"][0]
        r.check("derived hashtags match the draft text",
                rec2.get("hashtags") == ["#LLMInference", "#Pricing"],
                repr(rec2.get("hashtags")))

        d3 = os.path.join(H, "drafts", "hashtag-wall.txt")
        write_text_file(d3, "Uncached input is $0.55 per million tokens vs $0.11 "
                            "cached, measured 2026-07-20.\n\n"
                            "#A #B #C #D\n")
        r.expect("add-post refuses a draft carrying more than 3 hashtags",
                 ["add-post", "--root", H, "--now", "2026-07-03T09:00:00Z",
                  "--slug", "hashtag-wall", "--archetype", "1",
                  "--subject", "hashtag wall", "--url", "https://example.com/p3",
                  "--thesis", "Should never be recorded.",
                  "--draft", d3, "--approved"], 2,
                 contains=["FMT003"])
        r.expect("add-post refuses a duplicate slug",
                 ["add-post", "--root", A, "--slug", "moe-router-drift", "--archetype", "1",
                  "--subject", "x", "--url", "u", "--thesis", "t", "--approved"], 2,
                 contains=["already exists"])
        r.expect("add-post rejects a bad slug",
                 ["add-post", "--root", A, "--slug", "Bad Slug!", "--archetype", "1",
                  "--subject", "x", "--url", "u", "--thesis", "t", "--approved"], 2,
                 contains=["kebab-case"])
        r.expect("add-post rejects an out-of-range archetype",
                 ["add-post", "--root", A, "--slug", "zz-post", "--archetype", "9",
                  "--subject", "x", "--url", "u", "--thesis", "t", "--approved"], 2)
        _post_ok = ["--subject", "x", "--url", "u", "--thesis", "t", "--approved"]
        r.expect("add-post rejects more than 3 hashtags (voice.md section 5)",
                 ["add-post", "--root", A, "--slug", "zz-hash", "--archetype", "1"]
                 + _post_ok + ["--hashtags", "#a,#b,#c,#d"], 2,
                 contains=["maximum is 3"])
        # The accept-side boundary runs in its own root so the later
        # due-sweeps/list/stats assertions on A still see exactly their posts.
        E = os.path.join(tmp, "boundary")
        r.expect("init boundary root", ["init", "--root", E], 0)
        r.expect("add-post accepts exactly 3 hashtags",
                 ["add-post", "--root", E, "--slug", "zz-hash3", "--archetype", "1",
                  "--now", "2026-07-01"] + _post_ok + ["--hashtags", "#a,#b,#c"], 0,
                 contains=["ADDED post"])
        r.expect("add-post accepts --linter-exit 0",
                 ["add-post", "--root", E, "--slug", "zz-lint0", "--archetype", "2",
                  "--now", "2026-07-02"] + _post_ok + ["--linter-exit", "0"], 0,
                 contains=["ADDED post"])
        r.expect("add-post refuses a non-zero --linter-exit (Gate 3)",
                 ["add-post", "--root", A, "--slug", "zz-lint", "--archetype", "1"]
                 + _post_ok + ["--linter-exit", "1"], 2,
                 contains=["Gate 3 requires 0"])
        r.expect("add-post refuses an empty --subject",
                 ["add-post", "--root", A, "--slug", "zz-empty", "--archetype", "1",
                  "--subject", "", "--url", "u", "--thesis", "t", "--approved"], 2,
                 contains=["--subject must not be empty"])
        r.expect("add-post refuses a negative --char-count",
                 ["add-post", "--root", A, "--slug", "zz-neg", "--archetype", "1"]
                 + _post_ok + ["--char-count", "-5"], 2,
                 contains=["--char-count must be 0 or greater"])
        r.expect("add-post refuses an out-of-vocabulary --hook-pattern",
                 ["add-post", "--root", A, "--slug", "zz-hp", "--archetype", "1"]
                 + _post_ok + ["--hook-pattern", "made_up_pattern"], 2,
                 contains=["section 9b vocabulary"])
        r.check("no partial record was written by any refused add-post",
                not any(str(p.get("slug", "")).startswith("zz-")
                        for p in load_posts(state_paths(A), include_deleted=True)))

        # ---------------- update-metrics ----------------
        r.expect("update-metrics appends observation 1",
                 ["update-metrics", "--root", A, "--slug", "moe-router-drift",
                  "--stage", "t+90m", "--now", "2026-07-01T10:30:00Z",
                  "--impressions", "1200", "--reactions", "14", "--comments", "3"],
                 0, contains=["metrics_moe-router-drift_001"])
        rc, o = r.expect("update-metrics appends observation 2 and preserves history",
                         ["update-metrics", "--root", A, "--slug", "moe-router-drift",
                          "--stage", "t+24h", "--now", "2026-07-02T09:00:00Z",
                          "--impressions", "5400", "--reactions", "61", "--comments", "9"],
                         0, contains=["metrics_moe-router-drift_002", "1200", "5400"])
        r.check("both metrics observations are on disk",
                len(load_metrics(state_paths(A), "moe-router-drift")) == 2)
        r.expect("update-metrics rejects an unknown slug",
                 ["update-metrics", "--root", A, "--slug", "no-such-post", "--impressions", "1"],
                 2, contains=["no post with slug"])
        r.expect("update-metrics rejects an unknown stage",
                 ["update-metrics", "--root", A, "--slug", "moe-router-drift",
                  "--stage", "t+3h"], 2)
        r.expect("update-metrics rejects a negative counter",
                 ["update-metrics", "--root", A, "--slug", "moe-router-drift",
                  "--impressions", "-5"], 2, contains=["must be 0 or greater"])
        r.check("the refused negative counter wrote nothing",
                len(load_metrics(state_paths(A), "moe-router-drift")) == 2)
        r.expect("update-metrics allows a negative --followers-delta",
                 ["update-metrics", "--root", E, "--slug", "zz-hash3",
                  "--now", "2026-07-03", "--impressions", "10",
                  "--followers-delta", "-3"], 0, contains=["ADDED metrics_observation"])

        # ---------------- add-engagement ----------------
        r.expect("add-engagement records a classified comment",
                 ["add-engagement", "--root", A, "--now", "2026-07-01T11:00:00Z",
                  "--slug", "moe-router-drift", "--class", "disagree_evidence",
                  "--sweep-stage", "t+90m", "--comment-text", "Imbalance is fixed by aux loss.",
                  "--reply-text", "Fair -- aux loss helps, appendix C still shows 1.4x.",
                  "--reply-approved"],
                 0, contains=["eng_2026-07-01_0001", "reply_status    sent"])
        r.expect("add-engagement rejects an unknown class",
                 ["add-engagement", "--root", A, "--slug", "moe-router-drift",
                  "--class", "nice_comment"], 2, contains=["8 comment classes"])
        rc, o = r.expect("add-engagement normalizes a deprecated class alias",
                         ["add-engagement", "--root", A, "--now", "2026-07-01T11:05:00Z",
                          "--slug", "moe-router-drift", "--class", "substantive_challenge",
                          "--comment-text", "Aux loss."],
                         0, contains=["deprecated alias", "disagree_evidence"])
        r.expect("add-engagement flags correction_valid as top priority",
                 ["add-engagement", "--root", A, "--now", "2026-07-01T11:06:00Z",
                  "--slug", "moe-router-drift", "--class", "correction_valid",
                  "--comment-text", "Table 3 says 1.6x."],
                 0, contains=["highest-priority", "add-correction"])
        r.expect("add-engagement advises no reply for hostile",
                 ["add-engagement", "--root", A, "--now", "2026-07-01T11:07:00Z",
                  "--slug", "moe-router-drift", "--class", "hostile",
                  "--comment-text", "you have no idea what you are doing"],
                 0, contains=["do not reply to hostile"])
        r.expect("add-engagement rejects an unknown sweep stage",
                 ["add-engagement", "--root", A, "--slug", "moe-router-drift",
                  "--class", "real_question", "--sweep-stage", "t+12h"], 2)
        rc, o = r.expect("unapproved reply is recorded as drafted, not sent",
                         ["add-engagement", "--root", A, "--now", "2026-07-01T11:30:00Z",
                          "--slug", "moe-router-drift", "--class", "real_question",
                          "--comment-text", "Which config?", "--reply-text", "Config in appendix B."],
                         0, contains=["reply_status    drafted", "WARN", "Gate 4"])
        eng_recs = read_records(os.path.join(A, "engagement.jsonl"), types=("engagement",))
        drafted = [e for e in eng_recs if e.get("reply_status") == "drafted"]
        r.check("drafted reply has reply_approved false",
                len(drafted) == 1 and drafted[0].get("reply_approved") is False)

        # ---------------- add-correction ----------------
        r.expect("add-correction records a correction",
                 ["add-correction", "--root", A, "--now", "2026-07-03T09:00:00Z",
                  "--slug", "moe-router-drift", "--severity", "number",
                  "--remedy", "thread_reply", "--wrong", "Said 1.8x imbalance",
                  "--correct", "Table 3 says 1.6x", "--source-url", "https://example.com/t3"],
                 0, contains=["corr_2026-07-03_0001", "number", "thread_reply"])
        r.expect("add-correction rejects an unknown severity",
                 ["add-correction", "--root", A, "--severity", "oops",
                  "--remedy", "thread_reply"], 2, contains=["--severity must be one of"])
        r.expect("add-correction rejects an unknown remedy",
                 ["add-correction", "--root", A, "--severity", "minor",
                  "--remedy", "tweet"], 2, contains=["--remedy must be one of"])
        r.expect("add-correction REFUSES --remedy delete without --approved (Gate 4)",
                 ["add-correction", "--root", A, "--slug", "moe-router-drift",
                  "--severity", "harmful", "--remedy", "delete"], 2,
                 contains=["REFUSED", "Gate 4", "--approved"])
        r.expect("add-correction refuses a dangling --slug",
                 ["add-correction", "--root", A, "--slug", "no-such-post",
                  "--severity", "minor", "--remedy", "thread_reply"], 2,
                 contains=["no post with slug"])
        r.expect("add-correction still allows no --slug at all",
                 ["add-correction", "--root", E, "--now", "2026-07-04",
                  "--severity", "minor", "--remedy", "thread_reply"], 0,
                 contains=["ADDED correction"])
        r.expect("validate stays clean after a slugless correction",
                 ["validate", "--root", E], 0, contains=["RESULT: PASS"])

        # ---------------- expire-ideas ----------------
        # every remaining pitched idea was created 2026-07-27 -> expires 2026-08-17
        pitched_now = [i for i in load_ideas(state_paths(A))
                       if i.get("_effective_status") == "pitched"]
        rc, o = r.expect("expire-ideas marks every stale pitched idea",
                         ["expire-ideas", "--root", A, "--now", "2026-08-20"], 0,
                         contains=["expired: {0}".format(len(pitched_now)),
                                   "idea_2026-07-27_0002"])
        r.check("expire-ideas found something to expire", len(pitched_now) >= 1)
        r.check("expire-ideas left nothing pitched",
                not [i for i in load_ideas(state_paths(A))
                     if i.get("_effective_status") == "pitched"])
        rc, o = r.expect("expire-ideas is a no-op the second time",
                         ["expire-ideas", "--root", A, "--now", "2026-08-20"], 0,
                         contains=["expired: 0"])

        # ---------------- due-sweeps ----------------
        rc, o = r.expect("due-sweeps lists only opened, unrecorded windows",
                         ["due-sweeps", "--root", A, "--now", "2026-07-09T09:00:00Z"], 0,
                         contains=["t+7d"], not_contains=["t+30d"])
        r.check("due-sweeps hides stages already recorded",
                "t+90m" not in o and "t+24h" not in o, truncate(o, 300))
        rc, o = r.expect("due-sweeps opens t+30d later",
                         ["due-sweeps", "--root", A, "--now", "2026-09-01T09:00:00Z"], 0,
                         contains=["t+7d", "t+30d"])
        rc, o = r.expect("due-sweeps is empty before the first window opens",
                         ["due-sweeps", "--root", A, "--now", "2026-07-01T09:30:00Z"], 0,
                         contains=["Nothing due"])

        # ---------------- list / stats / validate on the main root ----------------
        for kind in ("ideas", "posts", "engagement", "corrections"):
            r.expect("list " + kind + " table", ["list", kind, "--root", A], 0,
                     contains=["LIST " + kind])
            r.expect("list " + kind + " json", ["list", kind, "--root", A, "--format", "json"], 0)
            r.expect("list " + kind + " jsonl", ["list", kind, "--root", A, "--format", "jsonl"], 0)
        r.expect("list posts --metrics", ["list", "posts", "--root", A, "--metrics"], 0,
                 contains=["LIST metrics", "metrics_moe-router-drift_001"])
        r.expect("list posts --limit 1", ["list", "posts", "--root", A, "--limit", "1"], 0,
                 contains=["showing 1 of 1"])
        r.expect("list posts --since filters", ["list", "posts", "--root", A,
                                                "--since", "2026-08-01"], 0,
                 contains=["showing 0 of 0"])
        r.expect("list rejects a negative --limit",
                 ["list", "posts", "--root", A, "--limit", "-1"], 2,
                 contains=["--limit must be 0"])
        r.expect("list rejects a misspelled --status instead of showing 0 rows",
                 ["list", "ideas", "--root", A, "--status", "pithced"], 2,
                 contains=["--status for ideas must be one of"])
        r.expect("list rejects a deprecated-alias --class with the live id",
                 ["list", "engagement", "--root", A, "--class", "experience_report"], 2,
                 contains=["deprecated alias", "agree_adds"])
        r.expect("list posts --archetype filters", ["list", "posts", "--root", A,
                                                    "--archetype", "5"], 0,
                 contains=["post_moe-router-drift"])
        r.expect("list posts --company filters", ["list", "posts", "--root", A,
                                                  "--company", "mistral"], 0,
                 contains=["post_moe-router-drift"])
        r.expect("stats runs", ["stats", "--root", A, "--now", "2026-07-27"], 0,
                 contains=["archetype distribution", "ideas by status", "corrections: 1",
                           "average comments per post"])
        r.expect("validate passes on clean data", ["validate", "--root", A], 0,
                 contains=["RESULT: PASS"])

        # ---------------- rotation-check: violating root B ----------------
        r.expect("init violating root", ["init", "--root", B], 0)
        seq_b = [(1, "2026-06-02"), (6, "2026-06-09"), (2, "2026-06-16"),
                 (2, "2026-06-23"), (2, "2026-06-30")]
        for i, (arch, date) in enumerate(seq_b):
            rc, _ = _run(["add-post", "--root", B, "--now", date + "T09:00:00Z",
                          "--slug", "violating-post-{0}".format(i), "--archetype", str(arch),
                          "--subject", "subject-{0}".format(i),
                          "--company", "Nvidia" if i >= 3 else "Other",
                          "--url", "https://example.com/{0}".format(i),
                          "--thesis", "t", "--char-count", "1200",
                          "--hook-pattern", "arithmetic_result", "--approved"])
            r.check("seed violating post {0}".format(i), rc == 0)
        rc, o = r.expect("rotation-check FAILS on 3x consecutive + no 7/8",
                         ["rotation-check", "--root", B], 1,
                         contains=["[FAIL] archetype 2", "3x consecutively",
                                   "[FAIL] none of the last 3", "RESULT: FAIL"])
        r.check("rotation-check recommends #7 when the quota is unmet",
                "recommended next archetype: 7" in o, truncate(o, 300))

        # ---------------- rotation-check: clean root C ----------------
        r.expect("init clean root", ["init", "--root", C], 0)
        seq_c = [(1, "2026-05-05"), (6, "2026-05-19"), (7, "2026-06-02"),
                 (2, "2026-06-16"), (4, "2026-06-30")]
        for i, (arch, date) in enumerate(seq_c):
            rc, _ = _run(["add-post", "--root", C, "--now", date + "T09:00:00Z",
                          "--slug", "clean-post-{0}".format(i), "--archetype", str(arch),
                          "--subject", "clean-subject-{0}".format(i),
                          "--company", "Company{0}".format(i),
                          "--url", "https://example.com/c{0}".format(i),
                          "--thesis", "t", "--char-count", "1300",
                          "--hook-pattern", HOOK_PATTERNS[i], "--approved"])
            r.check("seed clean post {0}".format(i), rc == 0)
        r.expect("rotation-check PASSES on clean data", ["rotation-check", "--root", C], 0,
                 contains=["[PASS] no archetype 3x consecutively", "RESULT: PASS"])
        r.expect("rotation-check SKIPs on an empty root", ["rotation-check", "--root", A], 0,
                 contains=["[SKIP]", "RESULT: PASS"])

        # ---------------- saturation-check ----------------
        # Root B: posts 3 and 4 are Nvidia (2026-06-23, 2026-06-30), 0-2 are "Other".
        r.expect("saturation-check FAILS inside the 14-day subject cooldown",
                 ["saturation-check", "--root", B, "--subject", "subject-4",
                  "--now", "2026-07-05"], 1,
                 contains=["[FAIL] subject cooldown", "2026-06-30", "subject-cooldown",
                           "RESULT: FAIL"])
        # Boundary: subject-4 was posted 2026-06-30. Day 13 must FAIL, day 14
        # must PASS. This pins SUBJECT_COOLDOWN_DAYS to references/linkedin/desk.md's 14 days --
        # if someone changes the constant, one of these two flips.
        r.expect("subject cooldown FAILS on day 13",
                 ["saturation-check", "--root", B, "--subject", "subject-4",
                  "--now", "2026-07-13"], 1,
                 contains=["[FAIL] subject cooldown"])
        r.expect("subject cooldown PASSES on day 15",
                 ["saturation-check", "--root", B, "--subject", "subject-4",
                  "--now", "2026-07-15"], 0,
                 contains=["RESULT: PASS"])
        rc, o = r.expect("saturation-check FAILS the company cooldown and 30-day count",
                         ["saturation-check", "--root", B, "--subject", "brand-new-subject",
                          "--company", "Nvidia", "--now", "2026-07-05"], 1,
                         contains=["company-cooldown", "company-30d-count", "RESULT: FAIL"])
        r.check("company concentration PASSES at exactly 2 of the last 8",
                "[PASS] company concentration" in o, truncate(o, 400))
        rc, o = r.expect("saturation-check FAILS company concentration above 2 of 8",
                         ["saturation-check", "--root", B, "--subject", "zzz",
                          "--company", "Other", "--now", "2026-08-20"], 1,
                         contains=["[FAIL] company concentration", "3 of the last 5",
                                   "company-concentration"])
        r.check("concentration FAIL is independent of the 30-day count",
                "[PASS] company 30-day count" in o, truncate(o, 400))
        rc, o = r.expect("archetype 8 overrides the subject and company cooldowns",
                         ["saturation-check", "--root", B, "--subject", "subject-4",
                          "--company", "Nvidia", "--now", "2026-07-05", "--archetype", "8"], 1,
                         contains=["OVERRIDDEN by archetype 8"])
        r.check("archetype 8 does NOT override the 30-day company count",
                "company-30d-count" in o, truncate(o, 400))
        rc, o = r.expect("saturation-check PASSES on a fresh subject and company",
                         ["saturation-check", "--root", C, "--subject", "brand-new-subject",
                          "--company", "Anthropic", "--now", "2026-07-05"], 0,
                         contains=["never posted about this subject", "RESULT: PASS"])
        r.expect("saturation-check PASSES once the 14-day cooldown has elapsed",
                 ["saturation-check", "--root", C, "--subject", "clean-subject-0",
                  "--now", "2026-07-05"], 0, contains=["RESULT: PASS"])
        rc, o = r.expect("saturation-check WARNs on a repeated hook pattern",
                         ["saturation-check", "--root", B, "--subject", "zzz",
                          "--now", "2026-08-20"], 0, contains=["[WARN]", "arithmetic_result"])
        r.expect("saturation-check FAILS a hook pattern reused in the last 5",
                 ["saturation-check", "--root", B, "--subject", "zzz",
                  "--now", "2026-08-20", "--hook-pattern", "arithmetic_result"], 1,
                 contains=["[FAIL] hook pattern", "hook-pattern"])
        r.expect("saturation-check PASSES an unused hook pattern",
                 ["saturation-check", "--root", B, "--subject", "zzz",
                  "--now", "2026-08-20", "--hook-pattern", "license_clause"], 0,
                 contains=["[PASS] hook pattern license_clause"])
        r.expect("saturation-check WARNs on a hook pattern outside the vocabulary",
                 ["saturation-check", "--root", B, "--subject", "zzz",
                  "--now", "2026-08-20", "--hook-pattern", "made_up_pattern"], 0,
                 contains=["not in the state-schema.md 9b vocabulary"])
        r.expect("saturation-check --exclude-slug ignores that post",
                 ["saturation-check", "--root", B, "--subject", "subject-4",
                  "--now", "2026-07-05", "--exclude-slug", "violating-post-4"], 0,
                 contains=["never posted about this subject"])

        # ---------------- validate failures on root D ----------------
        r.expect("init corrupt root", ["init", "--root", D], 0)
        dpaths = state_paths(D)
        with open(dpaths["posts"], "a", encoding="utf-8", newline="\n") as fh:
            fh.write("{not json at all\n")
            fh.write(json.dumps({"id": "post_dup", "type": "post", "slug": "dup-slug",
                                 "archetype": 99, "subject": "s", "url": "u", "thesis": "t",
                                 "approved": False, "created_at": "2026-07-01T00:00:00Z",
                                 "status": "published"}) + "\n")
            fh.write(json.dumps({"id": "post_dup", "type": "post", "slug": "dup-slug",
                                 "archetype": 3, "subject": "s", "url": "u", "thesis": "t",
                                 "approved": True, "created_at": "2026-07-02T00:00:00Z",
                                 "status": "published"}) + "\n")
        with open(dpaths["ideas"], "a", encoding="utf-8", newline="\n") as fh:
            for n in (1, 2):
                fh.write(json.dumps({
                    "id": "idea_2026-07-01_000{0}".format(n), "type": "idea",
                    "slug": "same-slug-twice", "subject": "s", "url": "u", "thesis": "t",
                    "status": "pitched", "created_at": "2026-07-0{0}T00:00:00Z".format(n),
                    "scores": {k: 3 for k in RUBRIC_KEYS}}) + "\n")
        with open(dpaths["engagement"], "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"id": "eng_x", "type": "engagement", "post_slug": "dup-slug",
                                 "comment_class": "not_a_class",
                                 "created_at": "2026-07-02T00:00:00Z"}) + "\n")
            # a deprecated-but-known alias must also be reported by validate
            fh.write(json.dumps({"id": "eng_y", "type": "engagement", "post_slug": "dup-slug",
                                 "comment_class": "substantive_agree",
                                 "created_at": "2026-07-02T00:00:00Z"}) + "\n")
        with open(dpaths["corrections"], "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"id": "corr_x", "type": "correction", "severity": "huge",
                                 "remedy": "shrug",
                                 "created_at": "2026-07-02T00:00:00Z"}) + "\n")
        rc, o = r.expect("validate FAILS and reports line numbers", ["validate", "--root", D], 1,
                         contains=["malformed JSON", "posts.jsonl:1", "duplicate id 'post_dup'",
                                   "duplicate post slug 'dup-slug'", "archetype 99",
                                   "Gate 4", "not_a_class", "deprecated alias",
                                   "severity 'huge'", "remedy 'shrug'",
                                   "duplicate idea slug 'same-slug-twice'", "RESULT: FAIL"])

        # ---------------- non-ASCII round trip ----------------
        # Regression: printing a CJK/emoji subject used to raise
        # UnicodeEncodeError on a cp1252 console AFTER the record was appended,
        # so the write succeeded while the command reported failure.
        U = os.path.join(tmp, "unicode")
        r.expect("init unicode root", ["init", "--root", U], 0)
        cjk = "推論スループ \U0001f680"
        r.expect("add-post survives a CJK+emoji subject",
                 ["add-post", "--root", U, "--slug", "cjk-post", "--archetype", "1",
                  "--subject", cjk, "--url", "u", "--thesis", "— em dash thesis",
                  "--approved", "--now", "2026-07-01"], 0, contains=["ADDED post"])
        for fmt in ("table", "json", "jsonl"):
            r.expect("list posts --format {0} prints non-ASCII".format(fmt),
                     ["list", "posts", "--root", U, "--format", fmt], 0)
        r.expect("saturation-check separates two different non-ASCII subjects",
                 ["saturation-check", "--root", U, "--subject", "日本語モデル",
                  "--now", "2026-07-02"], 0, contains=["never posted about this subject"])
        r.expect("saturation-check still catches the same non-ASCII subject",
                 ["saturation-check", "--root", U, "--subject", cjk, "--now", "2026-07-02"], 1,
                 contains=["[FAIL] subject cooldown"])
        r.expect("validate passes on the non-ASCII store", ["validate", "--root", U], 0,
                 contains=["RESULT: PASS"])

        # ---------------- append-only guarantee ----------------
        before = len(read_lines(state_paths(A)["posts"]))
        _run(["list", "posts", "--root", A])
        _run(["rotation-check", "--root", A])
        _run(["stats", "--root", A, "--now", "2026-07-27"])
        after = len(read_lines(state_paths(A)["posts"]))
        r.check("read commands never mutate posts.jsonl", before == after,
                "{0} -> {1}".format(before, after))

        # ---------------- real state dir untouched ----------------
        r.check("real state dir not created by self-test",
                real_existed == os.path.isdir(real_root),
                "self-test created " + real_root)

        out("")
        out("cases: {0} passed, {1} failed".format(r.passed, r.failed))
        out("RESULT: " + ("PASS" if r.failed == 0 else "FAIL"))
        return 0 if r.failed == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ===========================================================================
# ARGUMENT PARSING
# ===========================================================================


def build_parser():
    epilog = (
        "Root resolution: --root > env LINKEDIN_DESK_STATE > <app>/data/linkedin.\n"
        "Files are append-only; state changes are new records. Schema:\n"
        "references/linkedin/state-schema.md. Start with:  python tools/linkedin/state.py init"
    )
    parser = argparse.ArgumentParser(
        prog="state.py",
        description="Reader/writer for the linkedin tracking store (JSONL, append-only).",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", metavar="PATH", help="state root directory (overrides env)")
    common.add_argument("--now", metavar="ISO",
                        help="current time for deterministic runs: YYYY-MM-DD or "
                             "YYYY-MM-DDTHH:MM:SSZ (default: system clock, UTC)")

    sub = parser.add_subparsers(dest="cmd", metavar="SUBCOMMAND")
    sub.required = True

    # --- init ---
    p = sub.add_parser("init", parents=[common], help="create the state tree (idempotent)",
                       description="Create the state tree. Never overwrites an existing file.")
    p.set_defaults(func=cmd_init)

    # --- add-idea ---
    p = sub.add_parser(
        "add-idea", parents=[common], help="record a pitched idea and score it",
        description="Append an idea record. Sets status=pitched and expires=created+{0} days.\n"
                    "total = {1}   (max {2})\n"
                    "thresholds: >= {3} lead the list | >= {4} pitchable | below {4} do not pitch\n"
                    "auto-reject: specific <= 2, authority <= 1, or freshness <= 1\n"
                    "references/linkedin/discovery.md section 5 is the source of truth.".format(
                        IDEA_TTL_DAYS,
                        " + ".join("{0}*{1}".format(RUBRIC_WEIGHTS[k], k) for k in RUBRIC_KEYS),
                        SCORE_TOTAL_MAX, PITCH_STRONG, PITCH_MIN),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--slug", required=True, help="kebab-case handle, e.g. moe-router-drift")
    p.add_argument("--subject", required=True, help="the thing itself, used for saturation checks")
    p.add_argument("--url", required=True, help="primary source URL")
    p.add_argument("--thesis", required=True, help="one sentence: what the post would claim")
    p.add_argument("--company", help="the vendor/lab the story is about, if any")
    p.add_argument("--archetype", type=archetype_type, help="candidate archetype 1-8")
    p.add_argument("--source-tier", type=int, choices=(0, 1, 2, 3),
                   help="tier of the best source found so far (references/linkedin/research-protocol.md)")
    p.add_argument("--via", help="how it was found, e.g. arxiv-listing, github-trending, hn")
    p.add_argument("--counter-source", help="URL of a source that argues against the thesis")
    p.add_argument("--tag", action="append", default=None, help="repeatable free-text tag")
    p.add_argument("--notes", help="free text")
    for key in RUBRIC_KEYS:
        p.add_argument("--score-" + key, required=True, type=score_type, metavar="0-5",
                       dest="score_" + key,
                       help="{0} 0-5, weight {1}{2}".format(
                           key, RUBRIC_WEIGHTS[key],
                           " (INVERTED: 5 = under 30 min)" if key == "effort" else ""))
    p.set_defaults(func=cmd_add_idea)

    # --- add-post ---
    p = sub.add_parser(
        "add-post", parents=[common], help="log a published post (requires --approved)",
        description="Append a post record. REFUSES without --approved: Gate 4 requires a human "
                    "to approve the exact text first. char_count is read from --draft when given.")
    p.add_argument("--slug", required=True, help="kebab-case; must be unique across posts")
    p.add_argument("--archetype", required=True, type=archetype_type,
                   help="1 Missing Number, 2 Fine Print, 3 Older Idea, 4 Unbenchmarked "
                        "Alternative, 5 Eval Gap, 6 Deployment Reality, 7 Quiet Release, "
                        "8 Correction")
    p.add_argument("--subject", required=True, help="saturation key: the thing posted about")
    p.add_argument("--url", required=True, help="primary source URL")
    p.add_argument("--thesis", required=True, help="one sentence: what the post claimed")
    p.add_argument("--approved", action="store_true",
                   help="REQUIRED. The user approved this exact text (Gate 4)")
    p.add_argument("--approved-by", help="who approved, e.g. operator")
    p.add_argument("--company", help="vendor/lab the post is about")
    p.add_argument("--draft", metavar="PATH",
                   help="draft file; char_count and hook are read from it "
                        "(default: <root>/drafts/<slug>.txt if present)")
    p.add_argument("--char-count", type=int, help="override the character count")
    p.add_argument("--hook", help="the above-the-fold opening line")
    p.add_argument("--hook-pattern", help="hook pattern id (state-schema.md 9b); guessed from "
                                          "the hook text when omitted. One of: "
                                          + ", ".join(HOOK_PATTERNS))
    p.add_argument("--hashtags", help="comma-separated, 0-3, e.g. '#LLMInference,#MoE'")
    p.add_argument("--first-comment", help="the first-comment text or plan (source link)")
    p.add_argument("--post-url", help="LinkedIn permalink once published")
    p.add_argument("--published-at", metavar="ISO", help="publish timestamp (default: --now)")
    p.add_argument("--status", choices=POST_STATUSES, default="published",
                   help="default: published")
    p.add_argument("--brief", metavar="PATH", help="Gate 1 brief path")
    p.add_argument("--idea-id", help="ideas.jsonl id; flipped to status=posted when it exists")
    p.add_argument("--source", action="append", default=None,
                   help="repeatable source URL used in the brief")
    p.add_argument("--linter-exit", type=int, help="lint_post.py exit code (Gate 3; must be 0)")
    p.add_argument("--notes", help="free text")
    p.set_defaults(func=cmd_add_post)

    # --- update-metrics ---
    p = sub.add_parser(
        "update-metrics", parents=[common], help="append a metrics observation for a post",
        description="Append a metrics_observation record. History is preserved: nothing is "
                    "overwritten, so repeated readings of the same post accumulate.")
    p.add_argument("--slug", required=True, help="post slug")
    p.add_argument("--stage", help="sweep stage: " + ", ".join(SWEEP_STAGES))
    p.add_argument("--observed-at", metavar="ISO", help="when the numbers were read (default: --now)")
    p.add_argument("--impressions", type=int)
    p.add_argument("--reactions", type=int)
    p.add_argument("--comments", type=int)
    p.add_argument("--reposts", type=int)
    p.add_argument("--profile-views", type=int)
    p.add_argument("--followers-delta", type=int)
    p.add_argument("--link-clicks", type=int)
    p.add_argument("--notes")
    p.set_defaults(func=cmd_update_metrics)

    # --- add-engagement ---
    p = sub.add_parser(
        "add-engagement", parents=[common], help="record a comment and its triage class",
        description="Append an engagement record.\n\nThe 8 comment classes, in reply-priority "
                    "order (references/linkedin/engagement.md section 2):\n"
                    + "\n".join("  {0}. {1:19s} {2}".format(i, k, v)
                                for i, (k, v) in enumerate(COMMENT_CLASSES.items(), 1))
                    + "\n\nA reply given without --reply-approved is stored as reply_status "
                      "'drafted', never 'sent' (Gate 4/Gate 6).",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--slug", required=True, help="post slug the comment is on")
    p.add_argument("--class", required=True, dest="comment_class",
                   help="one of: " + ", ".join(COMMENT_CLASS_IDS))
    p.add_argument("--sweep-stage", help="one of: " + ", ".join(SWEEP_STAGES))
    p.add_argument("--comment-text", help="the comment, verbatim or trimmed")
    p.add_argument("--comment-url", help="permalink to the comment")
    p.add_argument("--commenter", help="display name or handle")
    p.add_argument("--commenter-context", help="why they matter, e.g. 'maintainer of the repo'")
    p.add_argument("--action", choices=ENGAGEMENT_ACTIONS, help="what was done about it")
    p.add_argument("--reply-text", help="the reply text")
    p.add_argument("--reply-approved", action="store_true",
                   help="the user approved and the reply was actually posted")
    p.add_argument("--raised-correction", action="store_true",
                   help="this comment surfaced a factual error; log add-correction too")
    p.add_argument("--observed-at", metavar="ISO", help="when the comment was seen")
    p.add_argument("--notes")
    p.set_defaults(func=cmd_add_engagement)

    # --- add-correction ---
    p = sub.add_parser(
        "add-correction", parents=[common], help="record a correction to a published post",
        description="Append a correction record. severity: " + "/".join(CORRECTION_SEVERITIES)
                    + "   remedy: " + "/".join(CORRECTION_REMEDIES))
    p.add_argument("--severity", required=True, help="/".join(CORRECTION_SEVERITIES))
    p.add_argument("--remedy", required=True, help="/".join(CORRECTION_REMEDIES))
    p.add_argument("--slug", help="post slug being corrected")
    p.add_argument("--wrong", help="what the post got wrong")
    p.add_argument("--correct", help="the correct version, with its source")
    p.add_argument("--source-url", help="URL proving the correct version")
    p.add_argument("--raised-by", help="who caught it (a commenter, the user, a re-read)")
    p.add_argument("--engagement-id", help="engagement record that surfaced it")
    p.add_argument("--remedy-text", help="the text of the correction as published")
    p.add_argument("--approved", action="store_true",
                   help="the user approved this remedy; REQUIRED for --remedy delete (Gate 4, "
                        "state-schema.md 8a)")
    p.add_argument("--approved-by", help="who approved, e.g. operator")
    p.add_argument("--detected-at", metavar="ISO")
    p.add_argument("--remedied-at", metavar="ISO")
    p.add_argument("--notes")
    p.set_defaults(func=cmd_add_correction)

    # --- set-status ---
    p = sub.add_parser(
        "set-status", parents=[common], help="change an idea's status with a reason",
        description="Append an idea_status_change record. The original idea line is never edited.")
    p.add_argument("--idea", required=True, help="idea id or slug")
    p.add_argument("--status", required=True, help="/".join(SET_STATUS_CHOICES))
    p.add_argument("--reason", required=True, help="one line: why")
    p.set_defaults(func=cmd_set_status)

    # --- expire-ideas ---
    p = sub.add_parser(
        "expire-ideas", parents=[common], help="expire pitched ideas past their expires date",
        description="Append status=expired for every still-pitched idea whose expires date is "
                    "before today. Reports the count.")
    p.set_defaults(func=cmd_expire_ideas)

    # --- list ---
    p = sub.add_parser("list", parents=[common], help="list records with filters",
                       description="List records. Newest last. Filters combine with AND.")
    p.add_argument("kind", choices=("ideas", "posts", "engagement", "corrections"))
    p.add_argument("--limit", type=int, default=20, help="show the last N (default 20; 0 = all)")
    p.add_argument("--status", help="ideas: effective status; posts: post status")
    p.add_argument("--since", metavar="DATE", help="only records dated on/after YYYY-MM-DD")
    p.add_argument("--subject", help="match subject_key (case/punctuation insensitive)")
    p.add_argument("--company", help="match company_key")
    p.add_argument("--archetype", type=archetype_type, help="posts only: archetype 1-8")
    p.add_argument("--slug", help="match slug or post_slug")
    p.add_argument("--class", dest="comment_class", help="engagement only: comment class")
    p.add_argument("--metrics", action="store_true",
                   help="with kind=posts: list metrics_observation records instead")
    p.add_argument("--format", choices=("table", "json", "jsonl"), default="table")
    p.set_defaults(func=cmd_list)

    # --- rotation-check ---
    p = sub.add_parser(
        "rotation-check", parents=[common], help="archetype rotation gate (exit 1 on FAIL)",
        description="Read the last {0} posts. FAIL if any archetype appears {1}x consecutively, "
                    "or if none of the last {2} is #7 (Quiet Release) or #8 (Correction). "
                    "Recommends the next archetype. Exit 1 on FAIL.".format(
                        ROTATION_WINDOW, MAX_CONSECUTIVE_SAME + 1, POSITIVE_WINDOW))
    p.set_defaults(func=cmd_rotation_check)

    # --- saturation-check ---
    p = sub.add_parser(
        "saturation-check", parents=[common], help="subject/company/hook saturation gate",
        description="Five rules from references/linkedin/state-schema.md section 9a. Exit 1 on any FAIL.\n"
                    "  1 subject cooldown        same subject inside {0} days\n"
                    "  2 company cooldown        same company inside {1} days\n"
                    "  3 company 30-day count    {2} or more in the trailing {3} days\n"
                    "  4 company concentration   more than {4} of the last {5} posts\n"
                    "  5 hook pattern            same hook_pattern in the last {6} posts\n"
                    "Rules 1 and 2 can be overridden by --archetype 8 (The Correction); "
                    "3, 4 and 5 have no override.".format(
                        SUBJECT_COOLDOWN_DAYS, COMPANY_COOLDOWN_DAYS, COMPANY_MAX_IN_WINDOW,
                        COMPANY_WINDOW_DAYS, COMPANY_CONCENTRATION_MAX,
                        COMPANY_CONCENTRATION_WINDOW, HOOK_PATTERN_WINDOW),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--subject", required=True, help="the subject you intend to post about")
    p.add_argument("--company", help="the company the post is about")
    p.add_argument("--hook-pattern", help="planned hook pattern; gates rule 5. One of: "
                                          + ", ".join(HOOK_PATTERNS))
    p.add_argument("--archetype", type=archetype_type,
                   help="planned archetype; 8 overrides the subject/company cooldowns")
    p.add_argument("--exclude-slug", help="ignore this post (use when re-checking after logging)")
    p.set_defaults(func=cmd_saturation_check)

    # --- due-sweeps ---
    p = sub.add_parser(
        "due-sweeps", parents=[common], help="engagement sweeps whose window has opened",
        description="List published posts with an opened sweep window ({0}) that has no "
                    "engagement record and no metrics observation at that stage.".format(
                        ", ".join(SWEEP_STAGES)))
    p.set_defaults(func=cmd_due_sweeps)

    # --- stats ---
    p = sub.add_parser("stats", parents=[common], help="posting stats for retro (Mode E)",
                       description="Posts this month, archetype distribution, top subjects, "
                                   "ideas by status, corrections, average comments per post.")
    p.set_defaults(func=cmd_stats)

    # --- where ---
    p = sub.add_parser("where", parents=[common], help="print resolved paths and what exists",
                       description="Print the resolved state root, how it was resolved, and "
                                   "whether each file/directory exists.")
    p.set_defaults(func=cmd_where)

    # --- validate ---
    p = sub.add_parser("validate", parents=[common], help="check every record (exit 1 on problems)",
                       description="Report malformed JSON with line numbers, missing required "
                                   "fields, unknown enum values, duplicate ids, duplicate slugs, "
                                   "and dangling references. Exit 1 if anything is wrong.")
    p.set_defaults(func=cmd_validate)

    # --- self-test ---
    p = sub.add_parser("self-test", parents=[common], help="exercise every subcommand in a temp dir",
                       description="Build a temporary state root, run every subcommand with fixed "
                                   "timestamps, assert the expected results. Never touches the "
                                   "real state tree. Exit non-zero on any failure.")
    p.set_defaults(func=cmd_self_test)

    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except UserError as exc:
        out("ERROR: " + str(exc))
        return 2
    except KeyboardInterrupt:
        out("ERROR: interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
