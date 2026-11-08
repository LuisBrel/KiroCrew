"""End-of-session pack (R16 H4): flashcards and a short quiz from one tutor conversation.

``build(hub, course, body)`` answers a preview; ``save(course, body)`` writes what the
learner kept to that course's practice deck (``practice.save_pack_set``). Deterministic
and offline: no model is called. The pack draws on three sources, in this order:

* covered -- what the conversation touched: the open section, guide sections whose
  title words or defined terms appear in the turns, and terms the tutor defined in bold
  (``**Term**: meaning``) in its own replies;
* mistake -- recorded wrong results: practice cards whose latest review was a miss, and
  the Learning Protocol's fail/partial attempts (this session's first), mapped to the
  guide item or the topic's practice scope, plus a "what went wrong" card when the
  attempt has tutor feedback;
* weak -- B1's weak-areas assessment (``tutor_engine.assess_course``, a pure read):
  repeated misses first, then the topic's practice scope.

Targets: 6..10 flashcards and 3..5 questions; covered fills first, then a share for
mistakes and weak areas, then whatever is left. Anything the deck already holds for that
kind (same card or the same prompt) is left out. An empty conversation answers
``state: empty`` with a plain sentence and no items.
"""
from __future__ import annotations

import hashlib
import re

import practice
import tutor_engine
from course_catalog import COURSE_TITLES

BUILD_FIELDS = ("session_id", "slot", "section_id", "section_title", "turns")
SAVE_FIELDS = ("session_id", "slot", "section_id", "cards", "questions")
CARDS = (6, 10)
QUESTIONS = (3, 5)
# How many of each kind the covered material may take before mistakes and weak areas get a turn.
SHARES = {"flashcards": {"covered": 6, "mistake": 3, "weak": 2}, "quiz": {"covered": 3, "mistake": 1, "weak": 1}}
MAX_TURNS = 200
MAX_TURN_CHARS = 8000
MAX_TOTAL_CHARS = 100_000
MAX_COVERED_SECTIONS = 4
SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
SLOT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$")
SECTION_RE = re.compile(r"^s-[A-Za-z0-9-]{1,40}$")
TERM_ORIGINS = ("definition", "vocabulary", "glossary", "session")
BOLD_DEF = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?\*\*([^*\n]{2,80})\*\*\s*(?::|\s[-\u2013\u2014]\s|[-\u2013\u2014])\s*(.{8,400})$")
OPERATIONAL = re.compile(
    r"(?:\bscript[ _-]?id\b|\bjob[ _-]?id\b|\bcs-[0-9a-f]{8,}\b|\bcg-[0-9a-f]{8,}\b|"
    r"\bnothing was rendered\b|\bfind it in the library\b|\bcreated 20\d{2}-\d{2}-\d{2}\b|"
    r"\bcandidate(?:\s+video|\s+artifact|\s+review|-requires-watching)\b|\bcontent studio\b)",
    re.IGNORECASE,
)
WORD = re.compile(r"[^\W_]+", re.UNICODE)
STOP = frozenset("""
a an and are as at be by for from how in into is it its of on or that the their this to was what when where which
who why with without your you we our not but can does do than then there these those also more most such only
und der die das ein eine mit von zu im in den dem des ist sind auf fur für oder nicht wie was
""".split())
EMPTY = "Nothing to pack yet. Ask the tutor about this section first, then end the session."
NOTHING = "This conversation did not touch anything that can be turned into cards yet."
ALREADY = "Everything from this session is already in your practice deck."


# ----------------------------------------------------------------- input

def _turns(value):
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > MAX_TURNS:
        raise ValueError(f"turns must be a list of at most {MAX_TURNS} entries")
    out, total = [], 0
    for turn in value:
        if not isinstance(turn, dict) or set(turn) - {"role", "text"}:
            raise ValueError("Each turn is {role, text}")
        role, text = turn.get("role"), turn.get("text")
        if role not in ("user", "assistant") or not isinstance(text, str) or len(text) > MAX_TURN_CHARS:
            raise ValueError(f"Each turn needs role user or assistant and text of at most {MAX_TURN_CHARS} characters")
        total += len(text)
        if total > MAX_TOTAL_CHARS:
            raise ValueError("The conversation is too long to pack in one go")
        if text.strip():
            out.append({"role": role, "text": text})
    return out


def _optional(body, key, pattern, cap=None):
    value = body.get(key)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or (pattern is not None and not pattern.fullmatch(value)) or (cap and len(value) > cap):
        raise ValueError(f"Invalid {key}")
    return value


def _identity(body):
    return {"session_id": _optional(body, "session_id", SESSION_RE), "slot": _optional(body, "slot", SLOT_RE),
            "section_id": _optional(body, "section_id", SECTION_RE)}


# ------------------------------------------------------------ text match

def words(text):
    return [w for w in WORD.findall(str(text or "").lower())]


def content_words(text):
    return {w for w in words(text) if len(w) >= 4 and w not in STOP}


def _phrase_in(phrase, haystack):
    tokens = words(phrase)
    if not tokens or (len(tokens) == 1 and len(tokens[0]) < 4):
        return False
    return f" {' '.join(tokens)} " in haystack


def _strip_md(text):
    return re.sub(r"[*_`]+", "", text).strip()


def operational_text(text):
    """True for a tool/status line that is not teachable card content."""
    value = _strip_md(str(text or ""))
    return bool(OPERATIONAL.search(value))


def conversation_terms(turns, course):
    """Bold definitions the tutor wrote in its replies, as flashcard candidates."""
    out, seen = [], set()
    for turn in turns:
        if turn["role"] != "assistant":
            continue
        for line in turn["text"].splitlines():
            m = BOLD_DEF.match(line)
            if not m:
                continue
            term, meaning = _strip_md(m.group(1)), _strip_md(m.group(2))
            key = practice.norm_prompt(term)
            if not term or not meaning or key in seen or operational_text(term) or operational_text(meaning):
                continue
            seen.add(key)
            digest = hashlib.sha256(f"{course}|{key}".encode("utf-8")).hexdigest()[:16]
            out.append({"item_id": f"session:{digest}", "origin": "session", "prompt": term[:practice.MAX_PROMPT],
                        "answer": meaning[:practice.MAX_ANSWER]})
    return out


# ------------------------------------------------------------- sources

def _sections(index):
    for unit in index["units"]:
        for section in unit["sections"]:
            yield unit, section


def covered(index, turns, section_id):
    """[(unit, section, score)] the conversation touched, best first, at most 4."""
    if index is None or index.get("state") != "ready":
        return []
    text = " " + " ".join(words(" ".join(t["text"] for t in turns))) + " "
    present = set(text.split())
    rows = []
    for position, (unit, section) in enumerate(_sections(index)):
        title = content_words(section["title"])
        title_score = len(title & present) / len(title) if title else 0.0
        hits = sum(1 for item in section["cards"] if item.get("origin") in TERM_ORIGINS and _phrase_in(item["prompt"], text))
        explicit = section["id"] == section_id
        if explicit or title_score >= 0.5 or hits:
            rows.append((0 if explicit else 1, -(title_score + hits), position, unit, section))
    rows.sort(key=lambda r: r[:3])
    return [(unit, section, -score) for _, score, _, unit, section in rows[:MAX_COVERED_SECTIONS]]


def _relevance(item, text, present):
    phrase = 1 if _phrase_in(item["prompt"], text) else 0
    overlap = len(content_words(item["prompt"] + " " + item.get("answer", "")) & present)
    return (-phrase, -overlap)


def _as_question(item):
    """A guide term card asked as an open question (same atom, so the same card)."""
    if item.get("origin") in TERM_ORIGINS:
        return {**item, "prompt": f"What does \u201c{item['prompt']}\u201d mean?"}
    return item


def _covered_items(index, turns, section_id, course):
    text = " " + " ".join(words(" ".join(t["text"] for t in turns))) + " "
    present = set(text.split())
    rows = covered(index, turns, section_id)
    cards, quiz, term_quiz = [], [], []
    # A term the tutor defined that the guide also defines is the guide's card: its vetted
    # answer, and the schedule the learner already has for that atom.
    guide_terms = {practice.norm_prompt(i["prompt"]): i for i in _guide_items(index).values()
                   if i.get("origin") in TERM_ORIGINS}
    for term in conversation_terms(turns, course):
        term = guide_terms.get(practice.norm_prompt(term["prompt"]), term)
        cards.append((term, "From this conversation"))
        term_quiz.append((_as_question(term), "From this conversation"))
    for _, section, _ in rows:
        why = f"You worked on {section['title'] or 'this section'}"
        ranked = sorted(enumerate(section["cards"]), key=lambda p: (_relevance(p[1], text, present), p[0]))
        cards += [(item, why) for _, item in ranked]
        quiz += [(item, why) for item in section["quiz"]]
    quiz += term_quiz  # the guide's own questions first, then the conversation's terms as questions
    seen_units = []
    for unit, section, _ in rows:
        if unit["id"] in seen_units:
            continue
        seen_units.append(unit["id"])
        why = f"Checks the unit {unit['title'] or ''}".strip()
        quiz += [(item, why) for item in unit["quiz"]]
        cards += [(item, why) for item in unit["cards"] if _phrase_in(item["prompt"], text)]
    return cards, quiz, [{"id": s["id"], "title": s["title"]} for _, s, _ in rows]


def _guide_items(index):
    """{item_id: item} over the whole guide."""
    if index is None or index.get("state") != "ready":
        return {}
    out = {}
    for unit in index["units"]:
        for section in unit["sections"]:
            for item in section["quiz"] + section["cards"]:
                out.setdefault(item["item_id"], item)
        for item in unit["quiz"] + unit["cards"]:
            out.setdefault(item["item_id"], item)
    for item in index["course_quiz"] + index["course_cards"]:
        out.setdefault(item["item_id"], item)
    return out


def _scope_pool(index, scope, kind):
    if not scope or index is None or index.get("state") != "ready":
        return []
    try:
        return practice.scope_items(index, scope, kind)[0]
    except ValueError:
        return []


def _resume(hub, course):
    if hub is None or not hasattr(hub, "resume"):
        return None
    try:
        data = hub.resume(course)
    except Exception:  # an uninitialised course has no attempts: a state, not an error
        return None
    return data if isinstance(data, dict) else None


def _topic_titles(data):
    topics = (data or {}).get("course", {}).get("topics") if isinstance((data or {}).get("course"), dict) else None
    return {t["id"]: t.get("title") or t["id"] for t in topics or [] if isinstance(t, dict) and isinstance(t.get("id"), str)}


def _mistake_items(index, course, data, session_id):
    """(cards, quiz, status): recorded wrong results, newest and this session's first."""
    by_id = _guide_items(index)
    cards, quiz = [], []
    # 1. Practice cards whose latest review was a miss (not yet fixed by a later pass).
    latest = {}
    try:
        events = practice.card_events(course)
    except ValueError:
        events = []
    for event in events:
        latest[event["card_id"]] = event
    saved = {}
    try:
        for pset in practice._read_sets(course)["sets"].values():
            for item in pset.get("items", []):
                saved.setdefault(item.get("card_id"), item)
    except ValueError:
        pass
    misses = sorted((e for e in latest.values() if int(e.get("grade", 5)) < 3),
                    key=lambda e: e.get("reviewed_at") or "", reverse=True)
    for event in misses:
        item = by_id.get(event.get("item_id")) or saved.get(event["card_id"])
        if not item or not item.get("item_id"):
            continue
        when = (event.get("reviewed_at") or "")[:10]
        why = f"You missed this{(' on ' + when) if when else ''}"
        cards.append((item, why))
        quiz.append((_as_question(item), why))
    # 2. Learning Protocol attempts graded fail or partial.
    status = "unavailable" if data is None else "ok"
    progress = (data or {}).get("progress") if isinstance((data or {}).get("progress"), dict) else {}
    attempts = [a for a in progress.get("attempts", []) if isinstance(a, dict) and a.get("result") in ("fail", "partial")] \
        if isinstance(progress.get("attempts"), list) else []
    attempts = sorted(attempts, key=lambda a: a.get("created_at") or "", reverse=True)
    attempts.sort(key=lambda a: 0 if session_id and a.get("session_id") == session_id else 1)  # stable
    titles = _topic_titles(data)
    for attempt in attempts:
        topic = attempt.get("topic_id")
        title = titles.get(topic) or "this topic"
        why = "A mistake from this session" if session_id and attempt.get("session_id") == session_id \
            else f"A mistake you made on {title}"
        direct = by_id.get(attempt.get("item_id")) or by_id.get(attempt.get("artifact_id"))
        if direct:
            cards.append((direct, why))
            quiz.append((_as_question(direct), why))
        scope = practice.scope_for_topic(index, topic) if topic else None
        quiz += [(item, why) for item in _scope_pool(index, scope, "quiz")[:2]]
        feedback, said = attempt.get("feedback"), attempt.get("learner_output")
        aid = attempt.get("id")
        if isinstance(feedback, str) and feedback.strip() and isinstance(aid, str) and practice.PACK_ITEM_RE.fullmatch(f"attempt:{aid}"):
            prompt = f"What went wrong in your answer on \u201c{title}\u201d?"
            if isinstance(said, str) and said.strip():
                prompt += f"\nYou wrote: {said.strip()[:300]}"
            cards.append(({"item_id": f"attempt:{aid}", "origin": "attempt", "prompt": prompt[:practice.MAX_PROMPT],
                           "answer": feedback.strip()[:practice.MAX_ANSWER], **({"topic_id": topic} if topic else {})}, why))
    return cards, quiz, status


def _weak_items(hub, index, course, now):
    """(cards, quiz, status) from B1's assessment, weakest topic first."""
    if hub is None:
        return [], [], "unavailable"
    try:
        cfg, _ = tutor_engine.load_config()
        block = tutor_engine.assess_course(hub, course, cfg, practice.as_datetime(now))
    except Exception:  # the pack still works from the conversation alone
        return [], [], "unavailable"
    by_id = _guide_items(index)
    cards, quiz = [], []
    for row in block.get("topics", []):
        if row.get("label") not in ("weak", "watch"):
            continue
        why = f"A weak area: {row.get('title') or 'this topic'}"
        for item_id in (row.get("signals") or {}).get("repeat_misses", []):
            item = by_id.get(item_id)
            if item:
                cards.append((item, why))
                quiz.append((_as_question(item), why))
        scope = row.get("practice_scope")
        cards += [(item, why) for item in _scope_pool(index, scope, "flashcards")]
        quiz += [(item, why) for item in _scope_pool(index, scope, "quiz")]
    return cards, quiz, "ok"


# -------------------------------------------------------------- choose

PUBLIC = ("item_id", "prompt", "answer", "hint", "type", "choices", "correct", "topic_id", "artifact_id")


def _public(item, reason, why, course):
    out = {k: item[k] for k in PUBLIC if item.get(k) is not None}
    out.update(origin=reason, why=why, card_id=practice.card_id_for(course, item["item_id"]))
    return out


def choose(pools, kind, deck, course):
    """Pick up to the kind's maximum: each source's share in order, then fill from what is left."""
    low, high = CARDS if kind == "flashcards" else QUESTIONS
    shares = SHARES[kind]
    taken, keys, skipped = [], set(), 0
    queues = {reason: list(pools[reason]) for reason in shares}

    def take(reason, limit):
        nonlocal skipped
        added = 0
        queue = queues[reason]
        while queue and added < limit and len(taken) < high:
            item, why = queue.pop(0)
            if not item.get("item_id") or not str(item.get("prompt") or "").strip() or not str(item.get("answer") or "").strip():
                continue
            card = practice.card_id_for(course, item["item_id"])
            prompt = practice.norm_prompt(item["prompt"])
            if card in keys or prompt in keys:
                continue
            keys.update((card, prompt))
            if card in deck["cards"] or prompt in deck["prompts"]:
                skipped += 1
                continue
            taken.append(_public(item, reason, why, course))
            added += 1

    for reason, share in shares.items():
        take(reason, share)
    for reason in shares:
        take(reason, high)
    return taken, skipped, low


# --------------------------------------------------------------- public

def build(hub, course, body, *, package=None, root=None, now=None) -> dict:
    """A preview pack for one conversation; writes nothing."""
    practice.check_course(course)
    body = body or {}
    ident = _identity(body)
    if body.get("section_title") is not None and (not isinstance(body["section_title"], str) or len(body["section_title"]) > 300):
        raise ValueError("Invalid section_title")
    turns = _turns(body.get("turns"))
    moment = practice.as_datetime(now)
    base = {"course_id": course, "course_title": COURSE_TITLES.get(course, course), **ident,
            "date": moment.date().isoformat(), "cards": [], "questions": [], "covered_sections": [],
            "counts": {"cards": 0, "questions": 0, "covered": 0, "mistake": 0, "weak": 0}, "skipped": 0}
    if not turns:
        return {**base, "state": "empty", "reason": "no-conversation", "message": EMPTY}
    try:
        index = practice.guide(course, package=package, root=root)
    except (ValueError, OSError):
        index = None
    data = _resume(hub, course)
    covered_cards, covered_quiz, sections = _covered_items(index, turns, ident["section_id"], course)
    mistake_cards, mistake_quiz, attempts_state = _mistake_items(index, course, data, ident["session_id"])
    weak_cards, weak_quiz, weak_state = _weak_items(hub, index, course, moment)
    deck = practice.deck_index(course)
    cards, skip_c, _ = choose({"covered": covered_cards, "mistake": mistake_cards, "weak": weak_cards},
                              "flashcards", deck["flashcards"], course)
    questions, skip_q, _ = choose({"covered": covered_quiz, "mistake": mistake_quiz, "weak": weak_quiz},
                                  "quiz", deck["quiz"], course)
    counts = {"cards": len(cards), "questions": len(questions)}
    for reason in ("covered", "mistake", "weak"):
        counts[reason] = sum(1 for i in cards + questions if i["origin"] == reason)
    result = {**base, "cards": cards, "questions": questions, "covered_sections": sections, "counts": counts,
              "skipped": skip_c + skip_q,
              "sources": {"guide": (index or {}).get("state", "not-available"), "attempts": attempts_state,
                          "weak_areas": weak_state}}
    if not cards and not questions:
        reason = "already-in-deck" if result["skipped"] else "nothing-found"
        return {**result, "state": "empty", "reason": reason, "message": ALREADY if result["skipped"] else NOTHING}
    return {**result, "state": "ready", "reason": None,
            "message": f"{len(cards)} flashcards and {len(questions)} questions from this session."}


def save(course, body, *, now=None, package=None, root=None) -> dict:
    """Save what the learner kept: one flashcard set and one quiz set, with provenance."""
    practice.check_course(course)
    body = body or {}
    ident = _identity(body)
    cards, questions = body.get("cards"), body.get("questions")
    if not isinstance(cards, list) or not isinstance(questions, list):
        raise ValueError("cards and questions must be lists")
    if not cards and not questions:
        raise ValueError("Nothing to save: every card and question was removed.")
    moment = practice.as_datetime(now)
    scope = f"section:{ident['section_id']}" if ident["section_id"] else "course"
    reasons = {}
    for item in cards + questions:
        if isinstance(item, dict) and item.get("origin") in practice.PACK_ORIGINS:
            reasons[item["origin"]] = reasons.get(item["origin"], 0) + 1
    provenance = {"session_id": ident["session_id"], "slot": ident["slot"], "date": moment.date().isoformat(),
                  "saved_at": practice.iso(moment), "reasons": reasons}
    strip = lambda rows: [{k: v for k, v in r.items() if k not in ("why", "card_id")} if isinstance(r, dict) else r
                          for r in rows]
    out = {"course_id": course, "scope": scope, "provenance": provenance, "flashcards": None, "quiz": None, "skipped": 0}
    statuses = []
    for kind, rows in (("flashcards", cards), ("quiz", questions)):
        if not rows:
            continue
        saved = practice.save_pack_set(course, scope, kind, strip(rows), provenance=provenance, now=moment)
        out[kind] = saved["set"]
        out["skipped"] += saved["skipped"]
        statuses.append(saved["status"])
    out["status"] = "saved" if "saved" in statuses else ("already-saved" if "already-saved" in statuses else "nothing-new")
    out["sets"] = [s for s in (out["flashcards"], out["quiz"]) if s]
    out["counts"] = {"cards": out["flashcards"]["count"] if out["flashcards"] else 0,
                     "questions": out["quiz"]["count"] if out["quiz"] else 0}
    return out
