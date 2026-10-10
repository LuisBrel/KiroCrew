#!/usr/bin/env python3
"""Brief assembler support, section registry, and linter. briefing Gates 1-3.

Three jobs.

1. Hold the section registry, so adding a capability to a brief is a config
   change rather than a code change. This is what makes the skill scale to
   whatever the user wants in a brief later.

2. Enforce the length budget and the format. A brief that grows without bound
   stops being read, and the word budget is the only thing that forces the
   ranking decision. This is arithmetic, so it is a script, not a judgment.

3. Remember what has already been shown. `seen.jsonl` is why yesterday's news
   is not today's brief — the single most common way a briefing loses trust.

Usage
    python brief.py init
    python brief.py list-sections [--brief morning]
    python brief.py add-section --id funding --title "Funding" --provider industry \\
        --briefs morning --max-items 2 --weight 4
    python brief.py disable-section --id funding
    python brief.py plan --brief morning
    python brief.py lint state/briefs/2026-07-28-morning.md
    python brief.py mark-seen --key "arxiv:2607.12345" --title "..." --brief morning
    python brief.py seen-check --key "arxiv:2607.12345"
    python brief.py feedback --section research --signal less --note "too many papers"
    python brief.py review --days 7
    python brief.py validate
    python brief.py self-test

Exit codes
    0  success / brief is within budget
    1  a gate failed / validation found problems
    2  usage error
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import shutil
import sys
import tempfile

from _shared.source_verification import (
    ISO_DATE_RE as ISO_DATE,
    age_days,
    parse_iso_date,
)

# --------------------------------------------------------------------------
# Budgets. SKILL.md owns these numbers. When a reference file disagrees with
# SKILL.md, SKILL.md wins and this block follows it.
# --------------------------------------------------------------------------

WORD_BUDGET = {"morning": 400, "afternoon": 200, "night": 350}
SLOTS = ("morning", "afternoon", "night")
MIN_SIGNAL = 3                  # an item scoring under this does not appear
MAX_SIGNAL = 6
SEEN_WINDOW_DAYS = 30           # how long an item stays "already shown"
MAX_ITEMS_PER_SECTION = 8       # a section longer than this is a newsletter
STALE_HOURS = {"morning": 24, "afternoon": 8, "night": 16}

PROVIDERS = (
    "research",        # arXiv, Hugging Face papers, OpenReview
    "releases",        # GitHub trending/releases, model cards, changelogs
    "industry",        # vendor pricing, launches, policy, funding
    "mail",            # inbox delta (email adapters)
    "calendar",        # today's meetings and prep
    "tasks",           # task tracker / Taskei / local todos
    "repos",           # local git activity, open branches, unfinished work
    "learning",        # a queued paper/talk/chapter, spaced repetition
    "health-habits",   # sleep, movement, whatever the user tracks
    "custom-prompt",   # a user-written question run against the source set
    "manual",          # text the user maintains themselves
)

FILES = {"seen": "seen.jsonl", "feedback": "feedback.jsonl", "runs": "runs.jsonl"}
CONFIG = "config.json"
PROFILE = "profile.md"
BRIEFS_DIR = "briefs"
# The skill's own state/ folder, found from this file -- never the caller's cwd.
# Run from the app root, a bare "state" landed in personal-crew/state/, which
# .gitignore does not cover (it ignores skills/*/state/ and data/).
DEFAULT_STATE_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state")

ISO_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")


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
    pass


_NOW_OVERRIDE = None


def now():
    if _NOW_OVERRIDE is not None:
        return _NOW_OVERRIDE
    return datetime.datetime.now().replace(microsecond=0)


def stamp():
    return now().strftime("%Y-%m-%dT%H:%M:%S")


def today():
    return now().strftime("%Y-%m-%d")


def parse_date(text, field="date"):
    if parse_iso_date(text) is None:
        raise UserError("%s must be an ISO date like 2026-07-28, got %r" % (field, text))
    return parse_iso_date(text)


# --------------------------------------------------------------------------
# Lint rules
# --------------------------------------------------------------------------

RULES = {
    "LEN001": ("ERROR", "over the word budget",
               "Morning 400 words, afternoon 200, night 350. Over budget means "
               "CUT ITEMS, never shorten the analysis on the items that survive: "
               "three items with consequences beat nine headlines. The budget is "
               "what forces the ranking decision, which is the actual work."),
    "LEN002": ("WARN", "suspiciously short",
               "Under a third of the budget usually means the sources were not "
               "reached, not that the day is quiet. Say which providers returned "
               "nothing rather than shipping a thin brief silently."),
    "SIG001": ("ERROR", "item states an event with no consequence",
               "Gate 2. \"X released Y\" is not an item. \"X released Y; it "
               "changes the cost math for Z if you are doing W\" is. An item that "
               "cannot carry a consequence gets cut, not softened."),
    "SIG002": ("WARN", "item has no source",
               "Gate 1. Every factual item carries a source and an as-of date. "
               "An unsourced claim in a brief is trusted by default and read "
               "fast, which is the worst combination."),
    "SIG003": ("WARN", "undated time-sensitive claim",
               "\"recently\", \"this week\", \"just announced\", \"currently\". A "
               "brief is read tomorrow too. Use an ISO date."),
    "SLOP001": ("ERROR", "greeting or sign-off",
                "\"Good morning!\", \"Hope you have a great day\", \"Let me know "
                "if you want more detail\". A brief is not a letter. Start with "
                "the first section, end with the last item."),
    "SLOP002": ("ERROR", "hype or filler vocabulary",
                "\"exciting\", \"game-changer\", \"must-read\", \"huge\", "
                "\"breakthrough\", \"revolutionary\". If it mattered, the number "
                "says so. references/formatting.md."),
    "SLOP003": ("WARN", "hedge with no information",
                "\"could potentially\", \"may or may not\", \"it remains to be "
                "seen\", \"time will tell\". Either the uncertainty is specific "
                "and worth stating, or the item does not belong."),
    "FMT001": ("ERROR", "emoji",
               "No emoji in a brief. references/formatting.md."),
    "FMT002": ("WARN", "nested bullets beyond one level",
               "A brief is scanned in 90 seconds. One level. If something needs "
               "a hierarchy, it needs its own section or its own document."),
    "FMT003": ("WARN", "more than one emphasis per section",
               "If everything is bold, nothing is. One emphasis per section, at "
               "most."),
    "FMT004": ("WARN", "non-ISO date format",
               "07/28 is ambiguous and 28 July sorts wrong. ISO everywhere."),
    "FMT005": ("WARN", "three or more consecutive blank lines",
               "Stray vertical space is the signature of text assembled from "
               "fragments."),
    "FMT006": ("WARN", "horizontal rule between every section",
               "Section headers already separate sections. Rules everywhere add "
               "noise and length."),
    "FMT007": ("WARN", "trailing whitespace"),
    "SEC001": ("WARN", "empty section left in",
               "An empty section is information only if you say why it is empty. "
               "Otherwise drop the header entirely and note the gap at the end."),
    "SEC002": ("WARN", "section not in the registry",
               "Every section in a brief comes from state/config.json, so that "
               "composition is reproducible and the user can turn it off."),
    "SEC003": ("WARN", "sections out of registry order",
               "Order is set by weight in the registry, so the brief reads the "
               "same way every day and the eye learns where to look."),
    "SEC004": ("WARN", "section has more items than its max_items",
               "The per-section cap is what stops one noisy provider crowding "
               "out the rest."),
    "DUP001": ("ERROR", "item already shown in a previous brief",
               "Gate 1. state/seen.jsonl records what has been shown. A repeat "
               "is silently dropped unless the item genuinely changed, in which "
               "case say what changed."),
    "STATE001": ("WARN", "no gap note despite a missing provider",
                 "If a provider returned nothing, say so at the end. Silent "
                 "degradation reads as \"nothing happened\", which is a "
                 "different and false claim."),
}


# --------------------------------------------------------------------------
# Default registry
# --------------------------------------------------------------------------

def default_sections():
    """The starting registry. Deliberately small — a brief grows by request."""
    return [
        {"id": "priorities", "title": "First thing today", "provider": "tasks",
         "briefs": ["morning"], "max_items": 3, "weight": 10, "enabled": True,
         "params": {}},
        {"id": "calendar", "title": "Today", "provider": "calendar",
         "briefs": ["morning", "afternoon"], "max_items": 3, "weight": 9,
         "enabled": True, "params": {"include_prep": True}},
        {"id": "mail", "title": "Needs a reply", "provider": "mail",
         "briefs": ["morning", "afternoon"], "max_items": 2, "weight": 8,
         "enabled": True, "params": {"buckets": ["reply-now"]}},
        {"id": "research", "title": "Research worth your time", "provider": "research",
         "briefs": ["morning"], "max_items": 3, "weight": 7, "enabled": True,
         "params": {"topics": ["inference", "agents", "evals", "robotics"],
                    "min_signal": MIN_SIGNAL}},
        {"id": "releases", "title": "Shipped", "provider": "releases",
         "briefs": ["morning"], "max_items": 3, "weight": 6, "enabled": True,
         "params": {"sources": ["github-trending", "hf-models", "changelogs"]}},
        {"id": "industry", "title": "Industry", "provider": "industry",
         "briefs": ["morning"], "max_items": 2, "weight": 5, "enabled": True,
         "params": {}},
        # The afternoon brief is 200 words, which is about 10 items. Its section
        # caps are deliberately tight for that reason — `validate` fails a
        # registry that promises more items than the budget can render.
        {"id": "changed", "title": "What changed since this morning",
         "provider": "custom-prompt", "briefs": ["afternoon"], "max_items": 3,
         "weight": 8, "enabled": True,
         "params": {"question": "What changed today that alters the morning plan?"}},
        {"id": "drop", "title": "Drop or reschedule", "provider": "tasks",
         "briefs": ["afternoon"], "max_items": 2, "weight": 6, "enabled": True,
         "params": {}},
        {"id": "shipped-today", "title": "What actually happened",
         "provider": "repos", "briefs": ["night"], "max_items": 5, "weight": 9,
         "enabled": True, "params": {"include_commits": True}},
        {"id": "loose-ends", "title": "Loose ends", "provider": "tasks",
         "briefs": ["night"], "max_items": 3, "weight": 7, "enabled": True,
         "params": {}},
        {"id": "tomorrow", "title": "Tomorrow's one priority",
         "provider": "calendar", "briefs": ["night"], "max_items": 2, "weight": 6,
         "enabled": True, "params": {}},
        {"id": "stop-thinking", "title": "Stop thinking about",
         "provider": "custom-prompt", "briefs": ["night"], "max_items": 2,
         "weight": 3, "enabled": True,
         "params": {"question": "What is resolved or out of the user's hands?"}},
    ]


PROFILE_STUB = """\
# Brief profile

Read at the start of every brief. A brief tuned to nobody is a newsletter, and
the user already has too many of those.

## Who
role:              <what they do, so relevance can be judged>
timezone:          <IANA name, e.g. Europe/Lisbon>
working hours:     <e.g. 09:00-18:00>

## Interests, most important first
1. <e.g. LLM inference cost and latency>
2. <e.g. agent evaluation>
3. <e.g. robotics manipulation>

## Current projects
- <name>: <what it is, what would count as news for it>

## Noise — never show these
- <e.g. funding rounds under $50M>
- <e.g. anything that is only a blog post about a blog post>

## Depth
default:           <headline | one-line consequence | short paragraph>
technical level:   <assume expert | explain terms>
"""


# --------------------------------------------------------------------------
# Store
# --------------------------------------------------------------------------

class Store(object):
    def __init__(self, root):
        self.root = os.path.abspath(root)

    def path(self, *p):
        return os.path.join(self.root, *p)

    def exists(self):
        return os.path.isfile(self.path(CONFIG))

    def require(self):
        if not self.exists():
            raise UserError("no state store at %s. Run `python brief.py init` first."
                            % self.root)

    def init(self):
        created = []
        for d in (self.root, self.path(BRIEFS_DIR)):
            if not os.path.isdir(d):
                os.makedirs(d)
                created.append((os.path.relpath(d, self.root) or ".") + "/")
        if not os.path.isfile(self.path(CONFIG)):
            self.save_config({
                "version": 1,
                "created_at": stamp(),
                "word_budget": dict(WORD_BUDGET),
                "sections": default_sections(),
            })
            created.append(CONFIG)
        for name in FILES.values():
            p = self.path(name)
            if not os.path.exists(p):
                with open(p, "a", encoding="utf-8"):
                    pass
                created.append(name)
        if not os.path.isfile(self.path(PROFILE)):
            with io.open(self.path(PROFILE), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(PROFILE_STUB)
            created.append(PROFILE)
        return created

    def load_config(self):
        p = self.path(CONFIG)
        if not os.path.isfile(p):
            raise UserError("no %s. Run `brief.py init`." % p)
        with io.open(p, "r", encoding="utf-8") as fh:
            try:
                return json.load(fh)
            except ValueError as exc:
                raise UserError("%s is not valid JSON: %s" % (p, exc))

    def save_config(self, cfg):
        with io.open(self.path(CONFIG), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(cfg, indent=2, sort_keys=True, ensure_ascii=False) + "\n")

    def append(self, key, record):
        with io.open(self.path(FILES[key]), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
        return record

    def read(self, key):
        p = self.path(FILES[key])
        if not os.path.exists(p):
            return []
        out = []
        with io.open(p, "r", encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    out.append({"_corrupt": True, "_line": i, "_raw": line[:120]})
        return out


def validate_section(s, existing_ids=()):
    problems = []
    sid = s.get("id", "")
    if not re.match(r"^[a-z][a-z0-9-]{0,30}$", sid):
        problems.append("id %r must be lowercase-with-hyphens" % sid)
    if sid in existing_ids:
        problems.append("id %r already exists" % sid)
    if not s.get("title"):
        problems.append("%s: no title" % sid)
    if s.get("provider") not in PROVIDERS:
        problems.append("%s: provider %r is not one of: %s"
                        % (sid, s.get("provider"), ", ".join(PROVIDERS)))
    briefs = s.get("briefs") or []
    if not briefs:
        problems.append("%s: no briefs listed (one or more of %s)" % (sid, ", ".join(SLOTS)))
    for b in briefs:
        if b not in SLOTS:
            problems.append("%s: %r is not a brief slot" % (sid, b))
    mi = s.get("max_items")
    if not isinstance(mi, int) or mi < 1 or mi > MAX_ITEMS_PER_SECTION:
        problems.append("%s: max_items must be 1..%d, got %r"
                        % (sid, MAX_ITEMS_PER_SECTION, mi))
    w = s.get("weight")
    if not isinstance(w, int) or w < 0 or w > 10:
        problems.append("%s: weight must be 0..10, got %r" % (sid, w))
    if s.get("provider") == "custom-prompt" and not (s.get("params") or {}).get("question"):
        problems.append("%s: a custom-prompt section needs params.question" % sid)
    return problems


# --------------------------------------------------------------------------
# Lint patterns
# --------------------------------------------------------------------------

GREETINGS = [
    r"^\s*(?:good (?:morning|afternoon|evening)|hi\b|hello\b|hey\b|morning!)",
    r"\bhope (?:you|your) [^.!?\n]{0,30}(?:great|good|well|productive)",
    r"\bhave a (?:great|good|productive|lovely) (?:day|evening|one)\b",
    r"\blet me know if you (?:want|need|would like)\b",
    r"\bthat'?s (?:it|all) for (?:today|now)\b",
    r"\bhappy (?:monday|tuesday|wednesday|thursday|friday|reading)\b",
    r"^\s*(?:cheers|best|regards|thanks)[,.!]?\s*$",
]

HYPE = [
    r"\bexcit(?:ed|ing)\b", r"\bgame[- ]chang(?:er|ing)\b", r"\bmust[- ]read\b",
    r"\bhuge\b", r"\bbreakthrough\b", r"\brevolutionar(?:y|ise|ize)\b",
    r"\bincredible\b", r"\bamazing\b", r"\bstunning\b", r"\bmind[- ]blowing\b",
    r"\bgroundbreaking\b", r"\bwild\b", r"\binsane\b", r"\bcrushing it\b",
    r"\bthe future of\b", r"\bchanges everything\b", r"\bnobody is talking about\b",
    r"\bgoing viral\b", r"\btake note\b", r"\bworth watching closely\b",
]

EMPTY_HEDGES = [
    r"\bcould potentially\b", r"\bmay or may not\b",
    r"\bit remains to be seen\b", r"\btime will tell\b",
    r"\bonly time will tell\b", r"\bwe'?ll see\b",
    r"\binteresting to see (?:where|how) this goes\b",
    r"\bworth keeping an eye on\b(?![^.\n]{0,40}(?:because|since|if))",
]

UNDATED = [
    r"\brecently\b", r"\bthis week\b", r"\blast week\b", r"\bthis month\b",
    r"\byesterday\b(?![^.\n]{0,20}\d)", r"\bjust (?:announced|released|shipped|landed)\b",
    r"\bcurrently\b", r"\bnow (?:available|shipping|live)\b", r"\bin recent days\b",
    r"\ba few days ago\b", r"\bthe other day\b",
]

BAD_DATE = re.compile(
    r"(?<![\d-])(?:0?[1-9]|1[0-2])/(?:0?[1-9]|[12]\d|3[01])(?:/\d{2,4})?(?![\d-])"
    r"|\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\b"
    r"|\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\b")

CONSEQUENCE_MARKERS = [
    r"\bwhich means\b", r"\bso (?:you|we|it|that)\b", r"\bif you\b",
    r"\bmatters? (?:because|if)\b", r"\bchanges? the\b", r"\bimplication\b",
    r"\bconsequence\b", r"\baffects?\b", r"\bfor (?:you|us|your)\b",
    r"\bbut\b", r"\bhowever\b", r"\bthough\b", r"\bunless\b",
    r"\bworth (?:reading|trying|testing) (?:because|if)\b",
    r"\bcheaper\b", r"\bfaster\b", r"\bslower\b", r"\bmore expensive\b",
    r"\bblocked\b", r"\bdue\b", r"\bneeds?\b", r"\brequires?\b",
    r"\bno action\b", r"\byour \w+ (?:will|now|no longer)\b",
    r"\bdrops?\b", r"\braises?\b", r"\bbreaks?\b", r"\breplaces?\b",
    r"\bonly (?:blocker|thing|way|option)\b", r"\bbefore the\b", r"\bahead of\b",
    r"\bso that\b", r"\bin order to\b", r"\botherwise\b", r"\binstead\b",
    r"→", r"->",
]

SOURCE_MARKERS = [
    r"https?://", r"\((?:arxiv|github|hf|huggingface|openreview|blog|docs)[^)]*\)",
    r"\b(?:arxiv|github\.com|huggingface\.co|openreview)\b",
    r"\[(?:source|src|link|ref)\]", r"\bvia \w+", r"\bper \w+'s\b",
    r"\bchecked \d{4}-\d{2}-\d{2}\b", r"\bas of \d{4}-\d{2}-\d{2}\b",
]

# Sections whose items are internal state, not external claims — an inbox count
# or a calendar entry has no URL and does not need one.
LOCAL_PROVIDERS = {"mail", "calendar", "tasks", "repos", "health-habits", "manual"}

# Title words that identify a local section when no registry is loaded, so
# `lint --no-config` does not demand a URL for "16:30 1:1, no prep needed".
_LOCAL_TITLE_HINTS = (
    "reply", "replies", "inbox", "mail", "email", "today", "calendar", "meeting",
    "schedule", "agenda", "task", "todo", "priority", "priorities", "first thing",
    "loose end", "tomorrow", "shipped today", "what actually happened", "drop",
    "reschedule", "stop thinking", "habit", "sleep", "note",
)
_EXTERNAL_TITLE_HINTS = (
    "research", "paper", "release", "shipped", "industry", "news", "trending",
    "model", "funding", "silicon", "chip", "learning", "reading",
)


_SCHEDULE_ITEM = re.compile(
    r"^\s*(?:[-*•]|\d+[.)])?\s*"
    r"(?:\d{1,2}:\d{2}(?:\s*[-–—]\s*\d{1,2}:\d{2})?|all[- ]day)\b")


def _is_schedule_item(body):
    """A calendar-style item that leads with a time is self-justifying."""
    return bool(_SCHEDULE_ITEM.match(body or ""))


def _guess_provider(title):
    """Best-effort provider from a section title, for registry-less linting."""
    low = (title or "").lower()
    for hint in _EXTERNAL_TITLE_HINTS:
        if hint in low:
            return "industry"
    for hint in _LOCAL_TITLE_HINTS:
        if hint in low:
            return "manual"
    return ""

EMOJI_RANGES = [(0x1F300, 0x1FAFF), (0x1F000, 0x1F2FF), (0x2600, 0x27BF),
                (0xFE0F, 0xFE0F), (0x1F1E6, 0x1F1FF)]

GAP_MARKERS = [r"\bunavailable\b", r"\bno (?:mail|calendar|task|repo) access\b",
               r"\bnot reached\b", r"\bnothing from\b", r"\bskipped\b",
               r"\bno access this session\b", r"\bprovider .* failed\b",
               r"\bgap\b", r"\bcould not reach\b"]


def _safe(text):
    """Make text printable on a legacy console.

    A Windows console defaults to cp1252, so printing a flagged emoji raises
    UnicodeEncodeError and the linter dies while reporting the very character it
    found. Replacing unencodable characters with their code point keeps the
    finding useful and the exit code meaningful.
    """
    if text is None:
        return ""
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(enc)
        return text
    except (UnicodeEncodeError, LookupError):
        return "".join(
            ch if _encodable(ch, enc) else "<U+%04X>" % ord(ch) for ch in text)


def _encodable(ch, enc):
    try:
        ch.encode(enc)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


class Finding(object):
    __slots__ = ("rule", "severity", "line", "message", "excerpt")

    def __init__(self, rule, line, message="", excerpt=""):
        self.rule = rule
        self.severity = RULES[rule][0]
        self.line = line
        self.message = _safe(RULES[rule][1] + (" - " + message if message else ""))
        self.excerpt = _safe((excerpt or "").strip()[:80])

    def key(self):
        return (0 if self.severity == "ERROR" else 1, self.line, self.rule)


class Brief(object):
    """A parsed brief markdown file."""

    def __init__(self, text, path="<stdin>"):
        self.path = path
        self.text = text.replace("\r\n", "\n").replace("\r", "\n")
        self.lines = self.text.split("\n")
        self.slot = self._detect_slot()
        self.sections = self._parse_sections()

    def _detect_slot(self):
        base = os.path.basename(self.path).lower()
        for slot in SLOTS:
            if slot in base:
                return slot
        head = "\n".join(self.lines[:6]).lower()
        for slot in SLOTS:
            if slot in head:
                return slot
        return ""

    def _parse_sections(self):
        """[(line_no, title, [(line_no, item_text)])].

        An item is a bullet plus any indented continuation lines that follow it,
        joined into one string. Treating each physical line as its own item was a
        real bug: a wrapped item carries its source and its consequence on the
        second line, so every multi-line item looked unsourced and pointless.
        """
        out = []
        current = None          # (line_no, title, items)
        pending = None          # (line_no, [text parts]) for the open item

        def close_item():
            if pending and current is not None:
                current[2].append((pending[0], " ".join(pending[1]).strip()))

        for i, line in enumerate(self.lines, 1):
            stripped = line.strip()
            is_item = bool(re.match(r"^\s*(?:[-*•]|\d+[.)])\s+\S", line))
            is_heading = bool(re.match(r"^#{1,6}\s+\S", stripped))
            indented_continuation = bool(
                pending and stripped and re.match(r"^\s{2,}\S", line)
                and not is_item and not is_heading)
            looks_like_header = (
                not is_item and stripped and not stripped.startswith(">")
                and not re.match(r"^-{3,}$|^={3,}$", stripped)
                and len(stripped) <= 60
                and not stripped.endswith((".", "!", "?"))
                and not re.match(r"^\s*[a-z]", stripped)
            )

            if indented_continuation:
                pending[1].append(stripped)
                continue
            if is_heading or looks_like_header:
                close_item()
                pending = None
                if current:
                    out.append(current)
                title = re.sub(r"^#{1,6}\s+", "", stripped)
                title = re.sub(r"\s*\(\d+\)\s*$", "", title)
                current = (i, title, [])
            elif is_item:
                close_item()
                if current is None:
                    current = (i, "(untitled)", [])
                pending = (i, [stripped])
            elif not stripped:
                close_item()
                pending = None
        close_item()
        if current:
            out.append(current)
        return out

    @property
    def body_words(self):
        # Count what the user reads: item and prose text, not headers or rules.
        words = 0
        for line in self.lines:
            s = line.strip()
            if not s or re.match(r"^(?:#{1,6}\s|-{3,}$|={3,}$|\|)", s):
                continue
            words += len(re.findall(r"\b[\w'/-]+\b", s))
        return words


def lint_brief(brief, config=None, seen_keys=None):
    findings = []
    text = brief.text
    seen_keys = seen_keys or {}
    registry = {}
    order = []
    if config:
        for s in config.get("sections", []):
            registry[s["id"]] = s
            if brief.slot in (s.get("briefs") or []) and s.get("enabled", True):
                order.append(s)
        order.sort(key=lambda s: (-s.get("weight", 0), s["id"]))

    def add(rule, line, msg="", exc=""):
        findings.append(Finding(rule, line, msg, exc))

    # --- length ---------------------------------------------------------
    budget = (config or {}).get("word_budget", WORD_BUDGET).get(brief.slot)
    words = brief.body_words
    if budget:
        if words > budget:
            add("LEN001", 1, "%d words, budget %d — cut %d words of items"
                % (words, budget, words - budget))
        elif words < budget // 3:
            add("LEN002", 1, "%d words against a %d budget" % (words, budget))
    elif not brief.slot:
        add("LEN002", 1, "cannot tell which brief this is; name the file "
                         "<date>-<morning|afternoon|night>.md")

    # --- slop -----------------------------------------------------------
    for pat in GREETINGS:
        for m in re.finditer(pat, text, re.IGNORECASE | re.MULTILINE):
            add("SLOP001", text.count("\n", 0, m.start()) + 1, "", m.group(0))
    for pat in HYPE:
        for m in re.finditer(pat, text, re.IGNORECASE):
            add("SLOP002", text.count("\n", 0, m.start()) + 1, "", m.group(0))
    for pat in EMPTY_HEDGES:
        for m in re.finditer(pat, text, re.IGNORECASE):
            add("SLOP003", text.count("\n", 0, m.start()) + 1, "", m.group(0))

    # --- formatting -----------------------------------------------------
    for i, ch in enumerate(text):
        cp = ord(ch)
        if any(lo <= cp <= hi for lo, hi in EMOJI_RANGES):
            add("FMT001", text.count("\n", 0, i) + 1, "U+%04X" % cp, ch)
    for i, line in enumerate(brief.lines, 1):
        # Only an indented BULLET is a nested list. An indented plain line is a
        # wrapped continuation of the item above, which is normal and correct.
        m = re.match(r"^(\s+)(?:[-*•]|\d+[.)])\s+\S", line)
        if m and len(m.group(1)) >= 2:
            add("FMT002", i, "indent %d" % len(m.group(1)), line.strip())
        if line != line.rstrip():
            add("FMT007", i, "", line.rstrip()[-30:])
    for m in BAD_DATE.finditer(text):
        add("FMT004", text.count("\n", 0, m.start()) + 1, m.group(0), m.group(0))
    for m in re.finditer(r"\n[ \t]*\n[ \t]*\n[ \t]*\n", text):
        add("FMT005", text.count("\n", 0, m.start()) + 1)
    # A rule or two is a deliberate divider. A rule between every section is
    # noise that also eats the word budget's worth of screen.
    rules_count = len(re.findall(r"^\s*-{3,}\s*$", text, re.MULTILINE))
    if rules_count >= 2 and len(brief.sections) and \
            rules_count >= len(brief.sections) - 2:
        m = re.search(r"^\s*-{3,}\s*$", text, re.MULTILINE)
        add("FMT006", text.count("\n", 0, m.start()) + 1,
            "%d rules for %d sections" % (rules_count, len(brief.sections)))

    # --- per section ----------------------------------------------------
    seen_titles = []
    for line_no, title, items in brief.sections:
        norm = re.sub(r"[^a-z0-9]+", "", title.lower())
        if not items:
            body_after = "\n".join(brief.lines[line_no:line_no + 3]).strip()
            if not body_after or re.match(r"^(?:#{1,6}|\S+\s*$)", body_after):
                add("SEC001", line_no, "%r has no items" % title)
        emphasis = len(re.findall(r"\*\*[^*\n]+\*\*", " ".join(t for _, t in items)))
        if emphasis > 1:
            add("FMT003", line_no, "%d bold spans in %r" % (emphasis, title))

        section = None
        if registry:
            for s in registry.values():
                if re.sub(r"[^a-z0-9]+", "", s["title"].lower()) == norm or \
                        re.sub(r"[^a-z0-9]+", "", s["id"].lower()) == norm:
                    section = s
                    break
            if section is None and items:
                add("SEC002", line_no, "%r is not in config.json" % title)
            if section:
                seen_titles.append(section["id"])
                if len(items) > section.get("max_items", MAX_ITEMS_PER_SECTION):
                    add("SEC004", line_no, "%d items, max_items is %d"
                        % (len(items), section["max_items"]))

        # Without a registry the provider is unknown, so the source requirement
        # cannot be applied honestly — a calendar entry has no URL and never
        # will. Guess from the section title, and when that fails, skip SIG002
        # rather than flooding a linted brief with findings it cannot fix.
        provider = (section or {}).get("provider") or _guess_provider(title)
        for item_line, body in items:
            if len(re.findall(r"\b\w+\b", body)) < 3:
                continue
            # A schedule entry IS its own consequence: "14:00 release review"
            # tells the reader what to do with it. Demanding a "which means"
            # clause on every calendar line would fire on every real brief,
            # and a rule that always fires gets ignored.
            if not _is_schedule_item(body) and \
                    not any(re.search(p, body, re.IGNORECASE)
                            for p in CONSEQUENCE_MARKERS):
                add("SIG001", item_line, "", body)
            if provider and provider not in LOCAL_PROVIDERS:
                if not any(re.search(p, body, re.IGNORECASE) for p in SOURCE_MARKERS):
                    add("SIG002", item_line, "", body)
            for pat in UNDATED:
                m = re.search(pat, body, re.IGNORECASE)
                if m:
                    add("SIG003", item_line, m.group(0), body)
                    break
            # DUP001 — already shown
            for key, rec in seen_keys.items():
                if key and key.lower() in body.lower():
                    add("DUP001", item_line,
                        "%s was shown in the %s brief on %s"
                        % (key, rec.get("brief", "?"), rec.get("date", "?")), body)

    if registry and len(seen_titles) > 1:
        expected = [s["id"] for s in order if s["id"] in seen_titles]
        if seen_titles != expected:
            add("SEC003", 1, "got %s, registry order is %s"
                % (" > ".join(seen_titles), " > ".join(expected)))

    # --- gap note -------------------------------------------------------
    if registry and brief.slot:
        expected_ids = set(s["id"] for s in order)
        present = set(seen_titles)
        missing = expected_ids - present
        if missing and not any(re.search(p, text, re.IGNORECASE) for p in GAP_MARKERS):
            add("STATE001", 1, "missing section(s) %s with no gap note"
                % ", ".join(sorted(missing)))

    out, dedup = [], set()
    for f in sorted(findings, key=lambda f: f.key()):
        k = (f.rule, f.line, f.excerpt)
        if k in dedup:
            continue
        dedup.add(k)
        out.append(f)
    return out


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def cmd_init(store, args):
    created = store.init()
    print("state store: %s" % store.root)
    print("created: %s" % (", ".join(created) if created else "(nothing new)"))
    cfg = store.load_config()
    print()
    print("%d sections registered:" % len(cfg["sections"]))
    for slot in SLOTS:
        ids = [s["id"] for s in cfg["sections"]
               if slot in s["briefs"] and s.get("enabled", True)]
        print("  %-10s %d words max  %s" % (slot, cfg["word_budget"][slot], ", ".join(ids)))
    print()
    print("Next: fill %s (five questions in assets/templates/profile.md)."
          % store.path(PROFILE))
    return 0


def cmd_list_sections(store, args):
    store.require()
    cfg = store.load_config()
    rows = cfg["sections"]
    if args.brief:
        if args.brief not in SLOTS:
            raise UserError("--brief must be one of: %s" % ", ".join(SLOTS))
        rows = [s for s in rows if args.brief in s["briefs"]]
    rows.sort(key=lambda s: (-s.get("weight", 0), s["id"]))
    if not rows:
        print("no sections")
        return 0
    print("%-16s %-28s %-14s %-3s %-2s %s"
          % ("id", "title", "provider", "max", "w", "briefs"))
    for s in rows:
        print("%-16s %-28s %-14s %-3d %-2d %s%s"
              % (s["id"], s["title"][:28], s["provider"], s["max_items"],
                 s["weight"], ",".join(s["briefs"]),
                 "" if s.get("enabled", True) else "  DISABLED"))
    return 0


def cmd_add_section(store, args):
    store.require()
    cfg = store.load_config()
    briefs = [b.strip() for b in (args.briefs or "").split(",") if b.strip()]
    params = {}
    if args.params:
        try:
            params = json.loads(args.params)
        except ValueError as exc:
            raise UserError("--params must be a JSON object: %s" % exc)
    if args.question:
        params["question"] = args.question
    section = {
        "id": args.id, "title": args.title, "provider": args.provider,
        "briefs": briefs, "max_items": args.max_items, "weight": args.weight,
        "enabled": True, "params": params,
    }
    problems = validate_section(section, [s["id"] for s in cfg["sections"]])
    if problems:
        for p in problems:
            sys.stderr.write("error: %s\n" % p)
        return 2
    cfg["sections"].append(section)
    store.save_config(cfg)
    print("added section %r to: %s" % (args.id, ", ".join(briefs)))
    # Every addition displaces something. Saying so is the mechanism that keeps
    # a brief from growing without bound.
    for slot in briefs:
        peers = [s for s in cfg["sections"]
                 if slot in s["briefs"] and s.get("enabled", True)]
        total = sum(s["max_items"] for s in peers)
        print("  %s now has %d sections, up to %d items, budget %d words"
              % (slot, len(peers), total, cfg["word_budget"][slot]))
        if total > cfg["word_budget"][slot] // 20:
            print("     that is more items than the word budget fits. Lower a "
                  "max_items or disable a section.")
    return 0


def cmd_disable_section(store, args):
    store.require()
    cfg = store.load_config()
    for s in cfg["sections"]:
        if s["id"] == args.id:
            s["enabled"] = not args.enable if hasattr(args, "enable") else False
            s["enabled"] = bool(args.enable)
            store.save_config(cfg)
            print("%s is now %s" % (args.id, "enabled" if s["enabled"] else "disabled"))
            return 0
    raise UserError("no section %r. `list-sections` to see them." % args.id)


def cmd_plan(store, args):
    """What to assemble, in what order, with what caps and agent budget."""
    store.require()
    cfg = store.load_config()
    slot = args.brief
    if slot not in SLOTS:
        raise UserError("--brief must be one of: %s" % ", ".join(SLOTS))
    sections = [s for s in cfg["sections"]
                if slot in s["briefs"] and s.get("enabled", True)]
    sections.sort(key=lambda s: (-s["weight"], s["id"]))
    if not sections:
        print("no enabled sections for the %s brief" % slot)
        return 0

    families = {}
    for s in sections:
        families.setdefault(s["provider"], []).append(s["id"])

    print("%s brief — %s" % (slot.title(), today()))
    print("word budget: %d   sections: %d   max items: %d"
          % (cfg["word_budget"][slot], len(sections),
             sum(s["max_items"] for s in sections)))
    print()
    print("Order (by weight):")
    for s in sections:
        print("  %2d  %-16s %-28s %-14s max %d"
              % (s["weight"], s["id"], s["title"][:28], s["provider"], s["max_items"]))
        if s["params"]:
            print("      params: %s" % json.dumps(s["params"], sort_keys=True)[:88])
    print()
    # The fan-out plan is printed so it does not have to be re-derived, and so
    # the concurrency cap is stated rather than assumed.
    print("Fan-out: %d provider families -> %d agent(s), max 5 concurrent."
          % (len(families), min(len(families), 5)))
    for prov, ids in sorted(families.items()):
        print("  %-14s -> %s" % (prov, ", ".join(ids)))
    print()
    print("Each agent returns JSON only, no narration:")
    print('  {"items":[{"title","url","consequence","as_of","signal"}]}')
    print("  consequence <= 240 chars and must name a concrete effect, not an")
    print("  adjective. signal is 0-%d; drop anything under %d (Gate 2)."
          % (MAX_SIGNAL, MIN_SIGNAL))
    print("  Large output goes to a file; return the path plus a one-line summary.")
    print()
    print("Then, in the orchestrator only: score, dedup against seen.jsonl, rank,")
    print("cut to budget, render. Never delegate the final cut — only the")
    print("orchestrator has the profile and the history.")
    stale = STALE_HOURS[slot]
    print()
    print("Freshness window: %dh. Anything older is dropped, not padded." % stale)
    return 0


def cmd_lint(store, args):
    path = args.path
    if not os.path.isfile(path):
        raise UserError("no such file: %s" % path)
    with io.open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    config = None
    if store.exists() and not args.no_config:
        config = store.load_config()
    seen = {}
    if store.exists() and not args.no_seen:
        for rec in store.read("seen"):
            if rec.get("_corrupt"):
                continue
            try:
                age = age_days(today(), rec.get("date", today()))
                if age is None or age > SEEN_WINDOW_DAYS:
                    continue
            except UserError:
                continue
            if rec.get("key"):
                seen[rec["key"]] = rec

    brief = Brief(text, path)
    findings = lint_brief(brief, config, seen)
    errors = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARN"]

    budget = (config or {}).get("word_budget", WORD_BUDGET).get(brief.slot, 0)
    print(path)
    print("  slot: %s   words: %d%s   sections: %d"
          % (brief.slot or "(unknown)", brief.body_words,
             " / %d" % budget if budget else "", len(brief.sections)))
    print()
    for f in findings:
        print("  %-5s %-9s %4d  %s" % (f.severity, f.rule, f.line, f.message))
        if f.excerpt:
            print("        %s" % f.excerpt)
    if not findings:
        print("  no findings")
    print()
    print("  %d ERROR, %d WARN" % (len(errors), len(warns)))
    if findings:
        print("  --explain <RULE_ID> for the rationale.")
    if errors:
        return 1
    if warns and not args.warn_ok:
        return 1
    return 0


def cmd_mark_seen(store, args):
    store.require()
    rec = {
        "key": args.key,
        "title": (args.title or "")[:200],
        "brief": args.brief or "",
        "date": args.date or today(),
        "at": stamp(),
        "section": args.section or "",
    }
    parse_date(rec["date"], "--date")
    if args.brief and args.brief not in SLOTS:
        raise UserError("--brief must be one of: %s" % ", ".join(SLOTS))
    store.append("seen", rec)
    print("marked seen: %s" % args.key)
    return 0


def cmd_seen_check(store, args):
    store.require()
    hits = []
    for rec in store.read("seen"):
        if rec.get("_corrupt"):
            continue
        if rec.get("key") == args.key:
            hits.append(rec)
    if not hits:
        print("not seen: %s" % args.key)
        return 0
    hits.sort(key=lambda r: r.get("date", ""))
    last = hits[-1]
    age = age_days(today(), last["date"])
    print("SEEN: %s" % args.key)
    print("  last shown %s (%d days ago) in the %s brief"
          % (last["date"], age, last.get("brief") or "?"))
    if age > SEEN_WINDOW_DAYS:
        print("  outside the %d-day window; showing it again is fine if it changed."
              % SEEN_WINDOW_DAYS)
        return 0
    print("  do not show it again unless it genuinely changed — and then say what.")
    return 1


def cmd_feedback(store, args):
    store.require()
    cfg = store.load_config()
    ids = [s["id"] for s in cfg["sections"]]
    if args.section not in ids:
        raise UserError("no section %r. Known: %s" % (args.section, ", ".join(ids)))
    if args.signal not in ("more", "less", "off", "good"):
        raise UserError("--signal must be more, less, off, or good")
    store.append("feedback", {
        "at": stamp(), "section": args.section, "signal": args.signal,
        "note": (args.note or "")[:300],
    })
    # Feedback that only lands in a conversation is feedback that gets ignored
    # tomorrow. Apply it to the registry now.
    applied = ""
    for s in cfg["sections"]:
        if s["id"] != args.section:
            continue
        if args.signal == "off":
            s["enabled"] = False
            applied = "disabled"
        elif args.signal == "less":
            s["max_items"] = max(1, s["max_items"] - 1)
            s["weight"] = max(0, s["weight"] - 1)
            applied = "max_items=%d weight=%d" % (s["max_items"], s["weight"])
        elif args.signal == "more":
            s["max_items"] = min(MAX_ITEMS_PER_SECTION, s["max_items"] + 1)
            s["weight"] = min(10, s["weight"] + 1)
            applied = "max_items=%d weight=%d" % (s["max_items"], s["weight"])
    store.save_config(cfg)
    print("recorded: %s -> %s" % (args.section, args.signal))
    if applied:
        print("  applied to config.json: %s" % applied)
    return 0


def cmd_review(store, args):
    store.require()
    days = args.days or 7
    cutoff = now() - datetime.timedelta(days=days)
    seen = [r for r in store.read("seen") if not r.get("_corrupt")]
    recent = []
    for r in seen:
        try:
            if parse_date(r.get("date", today())) >= cutoff.date():
                recent.append(r)
        except UserError:
            continue
    fb = [r for r in store.read("feedback") if not r.get("_corrupt")]
    runs = [r for r in store.read("runs") if not r.get("_corrupt")]

    print("Review — last %d days (since %s)" % (days, cutoff.strftime("%Y-%m-%d")))
    print()
    print("items shown: %d" % len(recent))
    by_section = {}
    for r in recent:
        by_section[r.get("section") or "(unset)"] = \
            by_section.get(r.get("section") or "(unset)", 0) + 1
    for sid in sorted(by_section, key=lambda k: -by_section[k]):
        print("  %-18s %d" % (sid, by_section[sid]))
    if fb:
        print()
        print("feedback:")
        for r in fb[-8:]:
            print("  %s  %-16s %-5s %s" % (r["at"][:10], r["section"], r["signal"],
                                           r.get("note", "")[:40]))
    if runs:
        print()
        print("briefs produced: %d" % len(runs))
    print()
    print("Questions to answer, from references/review.md:")
    for q in ("Which section produced something you acted on?",
              "Which section did you skip every day? (turn it off)",
              "What did you learn elsewhere that the brief should have caught?",
              "Was the length right?"):
        print("  - %s" % q)
    return 0


def cmd_validate(store, args):
    store.require()
    problems = []
    cfg = store.load_config()
    if cfg.get("version") != 1:
        problems.append("config version %r is not 1" % cfg.get("version"))
    ids = []
    for s in cfg.get("sections", []):
        problems.extend(validate_section(s, ids))
        ids.append(s.get("id"))
    for slot in SLOTS:
        if slot not in cfg.get("word_budget", {}):
            problems.append("word_budget is missing %r" % slot)
    for slot in SLOTS:
        enabled = [s for s in cfg.get("sections", [])
                   if slot in (s.get("briefs") or []) and s.get("enabled", True)]
        if not enabled:
            problems.append("the %s brief has no enabled sections" % slot)
        total = sum(s.get("max_items", 0) for s in enabled)
        budget = cfg.get("word_budget", {}).get(slot, 0)
        if budget and total > budget // 20:
            problems.append(
                "the %s brief allows %d items but the %d-word budget fits about "
                "%d — lower a max_items or disable a section"
                % (slot, total, budget, budget // 20))
    for key in FILES:
        for r in store.read(key):
            if r.get("_corrupt"):
                problems.append("%s line %d is not valid JSON: %s"
                                % (FILES[key], r["_line"], r["_raw"]))
                continue
            for field in ("at",):
                if field in r and not ISO_STAMP.match(str(r[field])):
                    problems.append("%s: %s is not an ISO timestamp: %r"
                                    % (FILES[key], field, r[field]))
            if "date" in r and not ISO_DATE.match(str(r["date"])):
                problems.append("%s: date is not an ISO date: %r" % (FILES[key], r["date"]))
    # An unfilled profile is a NOTE, not a problem: `init` creates the stub, so
    # making it fail validation would mean a fresh store never validates.
    if os.path.isfile(store.path(PROFILE)):
        with io.open(store.path(PROFILE), "r", encoding="utf-8") as fh:
            if re.search(r"<[^>\n]{2,40}>", fh.read()):
                print("NOTE: %s still has unfilled <slots>. Briefs will be tuned "
                      "to nobody until it is filled." % PROFILE)
    if problems:
        print("%d problem(s):" % len(problems))
        for p in problems:
            print("  %s" % p)
        return 1
    print("state is valid: %d sections, %d slots" % (len(cfg["sections"]), len(SLOTS)))
    return 0


def cmd_explain(args):
    key = args.rule.strip().upper()
    if key not in RULES:
        sys.stderr.write("unknown rule %r. Known: %s\n"
                         % (args.rule, ", ".join(sorted(RULES))))
        return 2
    sev, msg = RULES[key][0], RULES[key][1]
    why = RULES[key][2] if len(RULES[key]) > 2 else ""
    print("%s  [%s]" % (key, sev))
    print("  %s" % msg)
    if why:
        print()
        line = ""
        for w in why.split():
            if len(line) + len(w) + 1 > 74:
                print("  %s" % line)
                line = w
            else:
                line = (line + " " + w).strip()
        if line:
            print("  %s" % line)
    return 0


def cmd_list_rules(args):
    print("%d lint rules" % len(RULES))
    for key in sorted(RULES):
        print("  %-9s %-5s %s" % (key, RULES[key][0], RULES[key][1]))
    return 0


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

CLEAN_BRIEF = """\
Morning brief 2026-07-28  (Europe/Lisbon)

First thing today
- Finish the retry-budget change before the 14:00 review; it is the only
  blocker on the release branch.

Today
- 14:00-15:00 release review. Prep: the P99 numbers from 2026-07-27.
- 16:30 1:1. No prep needed.

Needs a reply
- Dana is blocked on the deploy window; she needs a yes or no today.
- Raj asked for the alarm-mute confirmation, due 2026-07-29.

Research worth your time
- Speculative decoding with a 1B drafter reports 2.1x throughput on 70B
  serving, but only above batch 8 — below that it loses to plain batching,
  so it does not help interactive traffic (arxiv.org/abs/2607.11111,
  as of 2026-07-27).

Shipped
- vLLM 0.9.4 changes the default KV cache block size from 16 to 32, which
  raises memory use about 8% on short-context workloads unless you set it
  back (github.com/vllm-project/vllm/releases, as of 2026-07-27).

Industry
- A provider dropped its long-context price 40% but capped throughput at
  20 requests a minute, so the cheaper tier costs more per hour of real
  work for batch jobs (as of 2026-07-27, provider pricing page).
"""

SLOP_BRIEF = """\
# Good morning! Here's your brief \U0001F680

## Research

- Exciting new paper on speculative decoding!
- **Huge** breakthrough in agent evals that **changes everything**
    - nested detail that should not be here
- This is a must-read, recently released

## AI News

- Company X released a new model
- Company Y announced a partnership
- Company Z raised funding

---

## Random Section Not In Config

- It remains to be seen where this goes
- Something happened on 07/28

---

Hope you have a great day! Let me know if you want more detail.
"""


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def _run(store, argv):
    out, err = io.StringIO(), io.StringIO()
    real_out, real_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        code = main(["--root", store.root] + argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
    finally:
        sys.stdout, sys.stderr = real_out, real_err
    return code, out.getvalue(), err.getvalue()


def self_test():
    global _NOW_OVERRIDE
    tmp = tempfile.mkdtemp(prefix="brief-test-")
    passed = failed = 0

    def check(name, cond, detail=""):
        nonlocal passed, failed
        if cond:
            passed += 1
        else:
            failed += 1
            print("FAIL  %s%s" % (name, ": " + detail if detail else ""))

    def rules_of(text, path="2026-07-28-morning.md", config=None, seen=None):
        return set(f.rule for f in lint_brief(Brief(text, path), config, seen))

    def fires(name, rule, text, **kw):
        got = rules_of(text, **kw)
        check(name, rule in got, "fired %s" % sorted(got))

    def quiet(name, rule, text, **kw):
        got = rules_of(text, **kw)
        check(name, rule not in got, "wrongly fired %s" % rule)

    try:
        _NOW_OVERRIDE = datetime.datetime(2026, 7, 28, 9, 0, 0)
        S = Store(os.path.join(tmp, "s"))

        # --- init -------------------------------------------------------
        code, out, err = _run(S, ["init"])
        check("init exits 0", code == 0, out + err)
        check("init writes config.json", os.path.isfile(S.path(CONFIG)))
        check("init writes profile.md", os.path.isfile(S.path(PROFILE)))
        check("init creates briefs/", os.path.isdir(S.path(BRIEFS_DIR)))
        cfg = S.load_config()
        check("default registry is non-empty", len(cfg["sections"]) >= 10,
              str(len(cfg["sections"])))
        check("every slot has enabled sections",
              all(any(slot in s["briefs"] and s["enabled"] for s in cfg["sections"])
                  for slot in SLOTS))
        check("default registry validates",
              not [p for s in cfg["sections"] for p in validate_section(s)],
              str([p for s in cfg["sections"] for p in validate_section(s)][:3]))
        code, out, _ = _run(S, ["init"])
        check("init is idempotent", code == 0 and "nothing new" in out, out)

        B = Store(os.path.join(tmp, "nope"))
        code, _, err = _run(B, ["list-sections"])
        check("commands refuse without init", code == 2 and "no state store" in err, err)

        # --- registry ---------------------------------------------------
        code, out, _ = _run(S, ["list-sections"])
        check("list-sections exits 0", code == 0, out)
        check("list-sections shows research", "research" in out, out)
        code, out, _ = _run(S, ["list-sections", "--brief", "night"])
        check("brief filter works", "loose-ends" in out and "research" not in out, out)
        code, _, _ = _run(S, ["list-sections", "--brief", "midnight"])
        check("bad slot rejected", code == 2)

        code, out, err = _run(S, ["add-section", "--id", "chips", "--title",
                                  "Silicon", "--provider", "industry", "--briefs",
                                  "morning", "--max-items", "2", "--weight", "4"])
        check("add-section exits 0", code == 0, out + err)
        check("add-section reports the displacement cost", "now has" in out, out)
        check("section persisted",
              any(s["id"] == "chips" for s in S.load_config()["sections"]))
        code, _, err = _run(S, ["add-section", "--id", "chips", "--title", "X",
                                "--provider", "industry", "--briefs", "morning",
                                "--max-items", "2", "--weight", "4"])
        check("duplicate id rejected", code == 2 and "already exists" in err, err)
        code, _, err = _run(S, ["add-section", "--id", "bad", "--title", "X",
                                "--provider", "telepathy", "--briefs", "morning",
                                "--max-items", "2", "--weight", "4"])
        check("unknown provider rejected", code == 2, err)
        code, _, err = _run(S, ["add-section", "--id", "bad2", "--title", "X",
                                "--provider", "industry", "--briefs", "someday",
                                "--max-items", "2", "--weight", "4"])
        check("unknown slot rejected", code == 2, err)
        code, _, err = _run(S, ["add-section", "--id", "bad3", "--title", "X",
                                "--provider", "industry", "--briefs", "morning",
                                "--max-items", "99", "--weight", "4"])
        check("max_items out of range rejected", code == 2, err)
        code, _, err = _run(S, ["add-section", "--id", "bad4", "--title", "X",
                                "--provider", "custom-prompt", "--briefs", "morning",
                                "--max-items", "2", "--weight", "4"])
        check("custom-prompt without a question rejected", code == 2, err)
        code, out, _ = _run(S, ["add-section", "--id", "q", "--title", "Q",
                                "--provider", "custom-prompt", "--briefs", "night",
                                "--max-items", "1", "--weight", "2",
                                "--question", "What is unresolved?"])
        check("custom-prompt with a question accepted", code == 0, out)
        code, out, _ = _run(S, ["disable-section", "--id", "chips"])
        check("disable-section exits 0", code == 0, out)
        check("disable persisted",
              not [s for s in S.load_config()["sections"]
                   if s["id"] == "chips" and s["enabled"]])
        code, out, _ = _run(S, ["disable-section", "--id", "chips", "--enable"])
        check("re-enable works", code == 0 and "enabled" in out, out)
        code, _, err = _run(S, ["disable-section", "--id", "ghost"])
        check("disabling a missing section errors", code == 2, err)

        # --- plan -------------------------------------------------------
        code, out, _ = _run(S, ["plan", "--brief", "morning"])
        check("plan exits 0", code == 0, out)
        check("plan states the word budget", "word budget: 400" in out, out)
        check("plan states the fan-out cap", "max 5 concurrent" in out, out)
        check("plan gives the return schema", "consequence" in out, out)
        check("plan forbids delegating the final cut",
              "Never delegate the final cut" in out, out)
        code, out, _ = _run(S, ["plan", "--brief", "night"])
        check("night plan differs", "Night brief" in out, out)
        code, _, _ = _run(S, ["plan", "--brief", "lunch"])
        check("plan rejects a bad slot", code == 2)

        # --- linter: the clean fixture ----------------------------------
        findings = lint_brief(Brief(CLEAN_BRIEF, "2026-07-28-morning.md"))
        check("clean fixture has no findings without a registry", not findings,
              "; ".join("%s:%d %s" % (f.rule, f.line, f.message[:50])
                        for f in findings))

        # --- linter: slop -----------------------------------------------
        slop = rules_of(SLOP_BRIEF)
        for rule in ("SLOP001", "SLOP002", "SLOP003", "FMT001", "FMT002",
                     "FMT004", "FMT006", "SIG001", "SIG002", "SIG003"):
            check("slop fixture trips %s" % rule, rule in slop, str(sorted(slop)))

        fires("greeting", "SLOP001", "Morning\n\nGood morning!\n\n- a thing\n")
        fires("sign-off", "SLOP001",
              "Notes\n\n- x is slower, so batch it (example.com, as of 2026-07-27)\n"
              "\nHope you have a great day!\n")
        fires("hype word", "SLOP002",
              "Notes\n\n- exciting release, which means nothing (example.com)\n")
        quiet("no hype in the clean fixture", "SLOP002", CLEAN_BRIEF)
        fires("empty hedge", "SLOP003",
              "Notes\n\n- it remains to be seen, which means we wait (example.com)\n")
        quiet("specific uncertainty is fine", "SLOP003",
              "Notes\n\n- worth keeping an eye on because the quota resets "
              "2026-08-01 (example.com)\n")

        # --- linter: formatting -----------------------------------------
        fires("emoji", "FMT001", "Notes \U0001F680\n\n- a, which means b (example.com)\n")
        fires("nested bullet", "FMT002",
              "Notes\n\n- a, which means b (example.com)\n    - nested\n")
        fires("double emphasis", "FMT003",
              "Notes\n\n- **a** and **b**, which means c (example.com)\n")
        quiet("single emphasis is fine", "FMT003",
              "Notes\n\n- **a** which means c (example.com)\n")
        fires("US date", "FMT004", "Notes\n\n- due 07/28, so act (example.com)\n")
        fires("long-form date", "FMT004",
              "Notes\n\n- due 28 July, so act (example.com)\n")
        quiet("ISO date is fine", "FMT004",
              "Notes\n\n- due 2026-07-28, so act (example.com)\n")
        fires("blank line run", "FMT005",
              "Notes\n\n- a, which means b (example.com)\n\n\n\nMore\n\n- c, so d (x.com)\n")
        fires("rules everywhere", "FMT006",
              "A\n\n- a, so b (x.com)\n\n---\n\nB\n\n- c, so d (x.com)\n\n---\n\n"
              "C\n\n- e, so f (x.com)\n\n---\n")
        fires("trailing whitespace", "FMT007",
              "Notes\n\n- a, which means b (example.com)   \n")

        # --- linter: signal ---------------------------------------------
        fires("event with no consequence", "SIG001",
              "Notes\n\n- Company X released a new model (example.com)\n")
        quiet("consequence present", "SIG001",
              "Notes\n\n- Company X released Y, which means inference cost drops "
              "30% for batch work (example.com, as of 2026-07-27)\n")
        # SIG002 only applies to sections whose provider makes external claims;
        # "Notes" has no provider hint, so use an external-sounding title.
        fires("no source", "SIG002",
              "Industry\n\n- The price dropped 40%, so batch jobs get cheaper\n")
        quiet("source present", "SIG002",
              "Industry\n\n- The price dropped 40%, so batch jobs get cheaper "
              "(https://example.com/pricing)\n")
        quiet("an unclassifiable section is not asked for a URL", "SIG002",
              "Notes\n\n- The price dropped 40%, so batch jobs get cheaper\n")
        fires("undated claim", "SIG003",
              "Notes\n\n- recently the price dropped, so batch is cheaper (x.com)\n")
        quiet("dated claim is fine", "SIG003",
              "Notes\n\n- on 2026-07-27 the price dropped, so batch is cheaper (x.com)\n")

        # Local providers do not need a URL — an inbox count has none.
        cfg2 = {"version": 1, "word_budget": dict(WORD_BUDGET), "sections": [
            {"id": "mail", "title": "Needs a reply", "provider": "mail",
             "briefs": ["morning"], "max_items": 5, "weight": 8, "enabled": True,
             "params": {}}]}
        quiet("mail items need no URL", "SIG002",
              "Needs a reply\n\n- Dana is blocked on the deploy window, so answer today\n",
              config=cfg2)
        fires("research items do need a URL", "SIG002",
              "Research worth your time\n\n- A paper claims 2x, which means faster\n",
              config={"version": 1, "word_budget": dict(WORD_BUDGET), "sections": [
                  {"id": "research", "title": "Research worth your time",
                   "provider": "research", "briefs": ["morning"], "max_items": 3,
                   "weight": 7, "enabled": True, "params": {}}]})

        # --- linter: length ---------------------------------------------
        long_text = "Notes\n\n" + "".join(
            "- item %d, which means the cost changes (example.com)\n" % i
            for i in range(80))
        fires("over budget", "LEN001", long_text)
        fires("suspiciously short", "LEN002", "Notes\n\n- a, so b (x.com)\n")
        quiet("clean fixture is inside budget", "LEN001", CLEAN_BRIEF)
        # The budget is per slot, so identical text can pass as a morning brief
        # and fail as an afternoon one. The clean fixture is 182 words, under
        # both, so use text sized between the two budgets (200 < n < 400).
        mid = "Industry\n\n" + "".join(
            "- item %d dropped 30%%, so batch cost falls (example.com, "
            "as of 2026-07-27)\n" % i for i in range(20))
        morning_rules = set(f.rule for f in lint_brief(Brief(mid, "d-morning.md")))
        afternoon_rules = set(f.rule for f in lint_brief(Brief(mid, "d-afternoon.md")))
        check("text inside the morning budget does not fire LEN001",
              "LEN001" not in morning_rules, str(sorted(morning_rules)))
        check("the same text over the afternoon budget fires LEN001",
              "LEN001" in afternoon_rules, str(sorted(afternoon_rules)))
        check("slot detected from the filename",
              Brief("x", "2026-07-28-night.md").slot == "night")
        check("slot detected from the body",
              Brief("Morning brief 2026-07-28\n\n- a\n", "x.md").slot == "morning")

        # --- linter: sections against the registry ----------------------
        cfg3 = S.load_config()
        fires("section not in the registry", "SEC002",
              "Random Section\n\n- a thing, which means b (example.com)\n",
              config=cfg3)
        fires("too many items for max_items", "SEC004",
              "Industry\n" + "".join(
                  "- item %d, which means cost changes (example.com)\n" % i
                  for i in range(5)),
              config=cfg3)
        fires("empty section", "SEC001", "Industry\n\nShipped\n\n- a, so b (x.com)\n",
              config=cfg3)
        fires("missing section with no gap note", "STATE001",
              "Industry\n\n- a, which means b (example.com)\n", config=cfg3)
        quiet("gap note satisfies STATE001",
              "STATE001",
              "Industry\n\n- a, which means b (example.com)\n\n"
              "Gaps: no mail access this session; calendar unavailable.\n",
              config=cfg3)

        # --- linter: dedup ----------------------------------------------
        seen = {"arxiv:2607.11111": {"date": "2026-07-27", "brief": "morning"}}
        fires("repeat item", "DUP001",
              "Research worth your time\n\n- arxiv:2607.11111 claims 2x, which "
              "means faster decode (example.com)\n", seen=seen)
        quiet("a different item is not a repeat", "DUP001",
              "Research worth your time\n\n- arxiv:2607.99999 claims 2x, which "
              "means faster decode (example.com)\n", seen=seen)

        # --- seen tracking ----------------------------------------------
        code, out, _ = _run(S, ["mark-seen", "--key", "arxiv:2607.11111",
                                "--title", "Spec decoding", "--brief", "morning",
                                "--section", "research"])
        check("mark-seen exits 0", code == 0, out)
        code, out, _ = _run(S, ["seen-check", "--key", "arxiv:2607.11111"])
        check("seen-check exits 1 for a seen key", code == 1, out)
        check("seen-check says when it was shown", "morning" in out, out)
        code, out, _ = _run(S, ["seen-check", "--key", "arxiv:0000.00000"])
        check("seen-check exits 0 for an unseen key", code == 0, out)
        code, _, err = _run(S, ["mark-seen", "--key", "x", "--brief", "brunch"])
        check("mark-seen rejects a bad slot", code == 2, err)
        code, _, err = _run(S, ["mark-seen", "--key", "x", "--date", "28/07/2026"])
        check("mark-seen rejects a non-ISO date", code == 2, err)

        # --- feedback applies to the registry ---------------------------
        before = [s for s in S.load_config()["sections"] if s["id"] == "research"][0]
        code, out, _ = _run(S, ["feedback", "--section", "research",
                                "--signal", "less", "--note", "too many papers"])
        check("feedback exits 0", code == 0, out)
        check("feedback says it was applied", "applied to config.json" in out, out)
        after = [s for s in S.load_config()["sections"] if s["id"] == "research"][0]
        check("feedback 'less' lowers max_items",
              after["max_items"] == before["max_items"] - 1,
              "%d -> %d" % (before["max_items"], after["max_items"]))
        code, out, _ = _run(S, ["feedback", "--section", "research", "--signal", "off"])
        check("feedback 'off' disables the section",
              not [s for s in S.load_config()["sections"]
                   if s["id"] == "research" and s["enabled"]], out)
        code, _, err = _run(S, ["feedback", "--section", "ghost", "--signal", "less"])
        check("feedback on an unknown section errors", code == 2, err)
        code, _, err = _run(S, ["feedback", "--section", "mail", "--signal", "maybe"])
        check("feedback rejects an unknown signal", code == 2, err)

        # --- lint CLI ---------------------------------------------------
        clean_path = S.path(BRIEFS_DIR, "2026-07-28-morning.md")
        with io.open(clean_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(CLEAN_BRIEF)
        code, out, _ = _run(S, ["lint", clean_path, "--no-config", "--no-seen"])
        check("lint exits 0 on the clean fixture", code == 0, out)
        slop_path = S.path(BRIEFS_DIR, "2026-07-29-morning.md")
        with io.open(slop_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(SLOP_BRIEF)
        code, out, _ = _run(S, ["lint", slop_path, "--no-config", "--no-seen"])
        check("lint exits 1 on the slop fixture", code == 1, out)
        check("lint prints the word count", "words:" in out, out)
        code, _, err = _run(S, ["lint", S.path("nope.md")])
        check("lint on a missing file exits 2", code == 2, err)

        # --- review / validate ------------------------------------------
        code, out, _ = _run(S, ["review", "--days", "7"])
        check("review exits 0", code == 0, out)
        check("review counts shown items", "items shown:" in out, out)
        V = Store(os.path.join(tmp, "v"))
        _run(V, ["init"])
        code, out, _ = _run(V, ["validate"])
        check("validate passes on a fresh store", code == 0 and "state is valid" in out,
              "exit=%d %s" % (code, out))
        cfgv = V.load_config()
        cfgv["sections"][0]["provider"] = "telepathy"
        V.save_config(cfgv)
        code, out, _ = _run(V, ["validate"])
        check("validate catches a bad provider", code == 1 and "telepathy" in out, out)
        C = Store(os.path.join(tmp, "c"))
        _run(C, ["init"])
        with io.open(C.path("seen.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("{not json\n")
        code, out, _ = _run(C, ["validate"])
        check("validate catches a corrupt line", code == 1 and "not valid JSON" in out, out)
        code, out, _ = _run(C, ["review"])
        check("a corrupt line does not break review", code == 0, out)
        # An over-stuffed brief must be caught by validate, not discovered at
        # render time.
        O = Store(os.path.join(tmp, "o"))
        _run(O, ["init"])
        cfgo = O.load_config()
        for i in range(8):
            cfgo["sections"].append(
                {"id": "extra%d" % i, "title": "Extra %d" % i, "provider": "manual",
                 "briefs": ["afternoon"], "max_items": 8, "weight": 1,
                 "enabled": True, "params": {}})
        O.save_config(cfgo)
        code, out, _ = _run(O, ["validate"])
        check("validate catches an over-stuffed brief",
              code == 1 and "fits about" in out, out)

        # --- explain / list-rules ---------------------------------------
        code, _, _ = _run(S, ["explain", "SIG001"])
        check("explain exits 0", code == 0)
        code, _, _ = _run(S, ["explain", "NOPE001"])
        check("explain rejects an unknown rule", code == 2)
        code, out, _ = _run(S, ["list-rules"])
        check("list-rules exits 0", code == 0, out)
        check("list-rules counts every rule", "%d lint rules" % len(RULES) in out, out)
        check("every rule has an explanation",
              all(len(RULES[k]) > 2 and len(RULES[k][2]) > 40
                  for k in RULES if k != "FMT007"),
              str([k for k in RULES if len(RULES[k]) < 3]))

        # --- robustness -------------------------------------------------
        check("empty text does not crash", lint_brief(Brief("", "x.md")) is not None)
        check("a header-only brief does not crash",
              lint_brief(Brief("Notes\n", "2026-07-28-morning.md")) is not None)
        check("no trailing newline does not crash",
              lint_brief(Brief("Notes\n\n- a, so b (x.com)", "x-morning.md")) is not None)
        check("budgets match SKILL.md",
              WORD_BUDGET == {"morning": 400, "afternoon": 200, "night": 350},
              str(WORD_BUDGET))
        check("there are exactly 11 providers", len(PROVIDERS) == 11, str(len(PROVIDERS)))
        check("there are exactly 3 slots", len(SLOTS) == 3)

    finally:
        _NOW_OVERRIDE = None
        shutil.rmtree(tmp, ignore_errors=True)

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(
        prog="brief.py",
        description="briefing registry, assembly plan, and linter.")
    p.add_argument("--root", default=DEFAULT_STATE_ROOT,
                   help="state store; defaults to this skill's git-ignored state/ folder")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("init", help="create the state store and default registry")

    ls = sub.add_parser("list-sections", help="show the registry")
    ls.add_argument("--brief", help="one of: %s" % ", ".join(SLOTS))

    a = sub.add_parser("add-section", help="register a new section")
    a.add_argument("--id", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--provider", required=True, help="one of: %s" % ", ".join(PROVIDERS))
    a.add_argument("--briefs", required=True, help="comma-separated: %s" % ",".join(SLOTS))
    a.add_argument("--max-items", required=True, type=int)
    a.add_argument("--weight", required=True, type=int, help="0-10, higher is earlier")
    a.add_argument("--params", help="JSON object")
    a.add_argument("--question", help="for a custom-prompt provider")

    d = sub.add_parser("disable-section", help="turn a section off (or on)")
    d.add_argument("--id", required=True)
    d.add_argument("--enable", action="store_true", help="turn it back on")

    pl = sub.add_parser("plan", help="what to assemble, in order, with the fan-out plan")
    pl.add_argument("--brief", required=True, help="one of: %s" % ", ".join(SLOTS))

    li = sub.add_parser("lint", help="check a rendered brief (Gate 3)")
    li.add_argument("path")
    li.add_argument("--warn-ok", action="store_true")
    li.add_argument("--no-config", action="store_true",
                    help="skip registry checks")
    li.add_argument("--no-seen", action="store_true",
                    help="skip the already-shown check")

    ms = sub.add_parser("mark-seen", help="record that an item was shown")
    ms.add_argument("--key", required=True, help="stable id, e.g. arxiv:2607.11111")
    ms.add_argument("--title")
    ms.add_argument("--brief")
    ms.add_argument("--section")
    ms.add_argument("--date")

    sc = sub.add_parser("seen-check", help="has this been shown already?")
    sc.add_argument("--key", required=True)

    fb = sub.add_parser("feedback", help="record and apply feedback on a section")
    fb.add_argument("--section", required=True)
    fb.add_argument("--signal", required=True, help="more | less | off | good")
    fb.add_argument("--note")

    rv = sub.add_parser("review", help="weekly/monthly rollup")
    rv.add_argument("--days", type=int, default=7)

    sub.add_parser("validate", help="check the registry and the logs")
    sub.add_parser("list-rules", help="list the lint rules")
    sub.add_parser("self-test", help="run the embedded test suite")

    e = sub.add_parser("explain", help="a lint rule's rationale")
    e.add_argument("rule")
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 2
    if args.cmd == "self-test":
        return self_test()
    if args.cmd == "explain":
        return cmd_explain(args)
    if args.cmd == "list-rules":
        return cmd_list_rules(args)
    store = Store(args.root)
    table = {
        "init": cmd_init, "list-sections": cmd_list_sections,
        "add-section": cmd_add_section, "disable-section": cmd_disable_section,
        "plan": cmd_plan, "lint": cmd_lint, "mark-seen": cmd_mark_seen,
        "seen-check": cmd_seen_check, "feedback": cmd_feedback,
        "review": cmd_review, "validate": cmd_validate,
    }
    try:
        return table[args.cmd](store, args)
    except UserError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
