"""F1 learner view: turn an unchanged ``study_package.json`` into the learner-facing guide model.

``learner_view(contract, *, course_type) -> View``::

    View  = {meta, front:[Block], units:[Unit], back:[Unit], glossary:[Block], appendix:[Block],
             excluded:{rule: count}, excluded_reasons:{rule: reason}}
    Unit  = {id, title, title_atom, number, number_atom, priority, blocks:[Block],
             sections:[Section], end:[Block]}
    Section = {id, number, number_atom, title, title_atom, priority, blocks:[Block], unit_id}
    Block = {atom, kind, text?, data?}

Every learner-facing string of the contract becomes an **atom** whose id is its JSON pointer
(RFC 6901), for example ``/units/0/sections/2/traps/1/avoid``.  Each atom is rendered in one of
three checkable ways: *direct* (an element carries ``data-atom``), *ref* (a repeated text points
at its first occurrence) or *hoisted* (one note covers a field that is identical in every entry
of a list).  ``atoms(view)`` lists every atom id; ``tools/guide_coverage.py`` proves each one
reaches the HTML.  Machine fields (hashes, pointers, ids, layout tags) are the only text that is
left out, and only through the reviewed ``EXCLUDED_FIELDS`` allowlist, which is counted.
Governance, evidence, provenance and AI-tutor text moves to the collapsed appendix and stays
coverage-checked.  Stdlib only.
"""

from __future__ import annotations

import json
import hashlib
import re
from collections import Counter, defaultdict

__all__ = [
    "learner_view", "atoms", "atom_texts", "iter_blocks", "classify", "exclusion_rule",
    "fix_stale", "EXCLUDED_FIELDS", "field_pattern", "pointer", "norm_key",
]

# ---------------------------------------------------------------- pointers

def _esc(seg) -> str:
    return str(seg).replace("~", "~0").replace("/", "~1")


def pointer(parts) -> str:
    """JSON pointer for a tuple of path segments (ints are list indices)."""
    return "".join("/" + _esc(p) for p in parts)


def split_pointer(ptr: str) -> tuple:
    out = []
    for seg in ptr.split("/")[1:]:
        seg = seg.replace("~1", "/").replace("~0", "~")
        out.append(int(seg) if seg.isdigit() else seg)
    return tuple(out)


def field_pattern(ptr: str) -> str:
    """``/units/0/sections/2/traps/1/avoid`` -> ``units[].sections[].traps[].avoid``."""
    out = ""
    for seg in split_pointer(ptr):
        if isinstance(seg, int):
            out += "[]"
        else:
            out += ("." if out else "") + seg
    return out or "(root)"


def _key(parts) -> str:
    for seg in reversed(parts):
        if isinstance(seg, str):
            return seg
    return ""


def _parent_key(parts) -> str:
    seen = False
    for seg in reversed(parts):
        if isinstance(seg, str):
            if seen:
                return seg
            seen = True
    return ""


# ---------------------------------------------------------------- reviewed allowlist

EXCLUDED_FIELDS = {
    "identifier": "Machine id (id, *_id, review_of, spelling_alias_of, claim_ids); used for anchors, never shown as text.",
    "hash": "Content hash (any *sha256 / hash field).",
    "pointer": "JSON pointer into the contract (grounding targets).",
    "version tag": "Schema/format version (schema_version, version, content_profile, scene_revision).",
    "layout hint": "Rendering hint consumed by the renderer (kind, format, teaching_mode, placement, emphasis role).",
    "spec reference": "Diagram-internal references between named objects (links from/to).",
    "learner state": "Default progress state (default_learning_status); progress lives in the app.",
    "normalized copy": "Normalised duplicate of a shown field (normalized_lemma, lexical_form_type).",
    "lexical id list": "lexical_inventory: lists of lexicon ids only.",
    "render setting": "meta document/layout/language/proofing settings consumed by the renderer.",
    "speech setting": "Text-to-speech voice name for listening studios.",
    "lesson route metadata": "Validated app navigation for a specialist lesson. The independent guide shows the authored connection.",
}

_ID_KEYS = {"id", "base_lexical_id", "review_of", "spelling_alias_of", "verification_id",
            "claim_ids", "phase_id", "source_id"}
_VERSION_KEYS = {"schema_version", "version", "content_profile", "scene_revision"}
_LAYOUT_KEYS = {"kind", "format", "teaching_mode"}
_META_SETTINGS = {"document_layout", "document_theme", "reading_design", "teaching_design",
                  "visual_design", "lexical_layout", "lexical_policy", "lexical_requirements",
                  "math_format", "coverage_policy", "priority_review_batch", "proofing_language",
                  "language", "target_language", "excluded_sources"}


def exclusion_rule(parts) -> str | None:
    """Name of the ``EXCLUDED_FIELDS`` rule that drops this leaf, or None when it is content."""
    parts = tuple(parts)
    key, parent = _key(parts), _parent_key(parts)
    strs = [p for p in parts if isinstance(p, str)]
    if strs and strs[0] == "lexical_inventory":
        return "lexical id list"
    if strs[:3] == ["units", "sections", "specialist_companion"]:
        return "lesson route metadata"
    if key in _ID_KEYS or (key.endswith("_id") and key != "id"):
        return "identifier"
    if "sha256" in key or key == "hash":
        return "hash"
    if key == "pointer":
        return "pointer"
    if key in _VERSION_KEYS or strs == ["unit0", "schema"]:
        return "version tag"
    if key in _LAYOUT_KEYS or "placement" in strs or (key == "role" and parent == "emphasis"):
        return "layout hint"
    if key in ("from", "to") and parent == "links":
        return "spec reference"
    if key == "default_learning_status":
        return "learner state"
    if key in ("normalized_lemma", "lexical_form_type"):
        return "normalized copy"
    if len(strs) == 2 and strs[0] == "meta" and key in _META_SETTINGS:
        return "render setting"
    if key == "voice" and strs and strs[0] == "listening_studios":
        return "speech setting"
    return None


# Whole subtrees that are governance / evidence / provenance / AI-tutor text.
_APPENDIX_SUBTREES = {"dictionary_evidence", "lexical_review", "spelling_source",
                      "teaching_note_provenance", "generated_scaffold_replacements", "grounding",
                      "ai_use_policy", "source_manifest", "coverage_requirements",
                      "listening_policy", "source_refs", "missing_required_metadata"}
# Leaf keys that are governance / evidence text wherever they occur.
_APPENDIX_LEAVES = {"provenance", "explanation_provenance", "morphology_provenance",
                    "verification", "verified_with", "source_correction", "rights",
                    "form_relation", "voice_activity", "tutor_prompt", "ai_policy", "purpose",
                    "environment", "basis", "basis_type", "review_boundary"}
_APPENDIX_PAIRS = {("dictionary_forms", "number_scope"), ("dictionary_forms", "comparison_scope"),
                   ("steps", "source")}


def classify(parts) -> str:
    """``excluded:<rule>`` | ``appendix`` | ``flow`` for one leaf path."""
    rule = exclusion_rule(parts)
    if rule:
        return "excluded:" + rule
    strs = [p for p in parts if isinstance(p, str)]
    key, parent = _key(parts), _parent_key(parts)
    if any(s in _APPENDIX_SUBTREES for s in strs) or key in _APPENDIX_LEAVES:
        return "appendix"
    if (parent, key) in _APPENDIX_PAIRS:
        return "appendix"
    if "lexical_completion" in strs and "fields" in strs and key == "source":
        return "appendix"
    return "flow"



# ---------------------------------------------------------------- stale prose

# The legacy DOCX pipeline produced separate companion documents that no longer exist. These
# deterministic rewrites point the prose at the parts of this one guide instead. guide_coverage
# re-applies fix_stale() to the contract text, so a rewrite can never hide other changes.
_STALE_RULES = [
    ("three-documents", re.compile(r"Three documents are generated from this one contract\."),
     "Everything is in this one guide."),
    ("three-documents", re.compile(r"Use the three documents together\."),
     "Use the parts of this guide together."),
    ("revision-companion", re.compile(r"\b(?:the\s+)?revision[ _]companion\b", re.I),
     "the recall questions in each lesson"),
    ("assessment-companion", re.compile(r"\b(?:the\s+)?assessment[ _]companion\b", re.I),
     "the Exam preparation part of this guide"),
    ("worked-examples-workbook", re.compile(r"\b(?:the\s+)?worked[ _]examples workbook\b", re.I),
     "the worked examples in each lesson"),
    ("workbook", re.compile(r"\bin the workbook\b"), "in each lesson"),
    ("study-guide", re.compile(r"\bthe Study[ _]Guide\b"), "this guide"),
    ("study-guide", re.compile(r"\bThe Study[ _]Guide\b"), "This guide"),
]


def fix_stale(text: str) -> tuple[str, list[str]]:
    """Rewrite references to the retired companion documents; returns (text, rule ids)."""
    hits = []
    for rule, rx, repl in _STALE_RULES:
        def sub(m, repl=repl):
            out = repl
            if m.group(0)[:1].isupper() and out[:1].islower():
                out = out[:1].upper() + out[1:]
            return out
        new = rx.sub(sub, text)
        if new != text:
            hits.append(rule)
            text = new
    return text, hits


def norm_key(text: str) -> str:
    """Identity used for de-duplication: whitespace-collapsed exact text."""
    return " ".join(str(text).split())


# Math spans as the renderer and the coverage gate both read them: $$..$$, \[..\], \(..\), $..$.
MATH_SPAN = re.compile(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]|\\\((.+?)\\\)|(?<!\\)\$(?!\s)((?:[^$\\\n]|\\.){1,400}?)(?<!\s)(?<!\\)\$", re.S)
# Text that is written as Markdown: **bold** (not x**3), `code`, list/heading/quote lines, a table
# separator row, or a [link](url). Everything else is plain text (so "0.1*0+0.3*1" stays as written).
MARKDOWN_HINT = re.compile(
    r"\*\*(?:[^\s*\d]|\d+\.\s)[^*\n]{0,300}?\*\*"
    r"|`"
    r"|^\s{0,3}(?:#{1,6}\s|[-*+]\s+\S|\d+[.)]\s+\S|>\s)"
    r"|^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$"
    r"|\[[^\]\n]+\]\((?:https?://|#)[^)\s]+\)", re.M)


def attr_id(ptr: str) -> str:
    """Encode one atom id for a space-separated HTML attribute list."""
    return ptr.replace("%", "%25").replace(" ", "%20").replace("\t", "%09").replace("\n", "%0A")


def parse_attr_id(token: str) -> str:
    return token.replace("%0A", "\n").replace("%09", "\t").replace("%20", " ").replace("%25", "%")


# ---------------------------------------------------------------- labels

LABELS = {
    "summary": "In short", "intuition": "Intuition", "explanation": "Explanation",
    "why_it_matters": "Why it matters", "recognition": "How to recognise it",
    "method_selection": "Choosing the method", "considerations": "Keep in mind",
    "how_to_guides": "How-to recipes", "alternative_methods": "Alternative methods & when to use",
    "exam_phrasing_guide": "How Easy / Medium / Hard exam questions look & what they ask",
    "when_to_use": "When to use", "when_not_to_use": "When NOT to use",
    "real_world_example": "Real-world example", "exam_clues": "Exam clues",
    "exam_phrasing": "Exam question phrasing", "exam_phrasings": "Exam question phrasings",
    "hidden_element_type": "Hidden element", "exam_sheet": "On the exam sheet",
    "catch_and_fix": "Catch & fix", "example_links": "Practice examples",
    "spoken": "Read as", "common_trap": "Watch out",
    "vs_other": "Compared to standard",
    "sample_phrasing": "Sample phrasing", "what_they_ask": "What they ask",
    "expected_steps": "Expected steps",
    "connections": "Connections", "key_points": "Key points", "exam_notes": "Exam signal",
    "priority_rationale": "Why it is a priority", "cando": "Can-do goals",
    "definitions": "Definitions", "symbol_reference": "Course-Book Symbols & Notation",
    "formulas": "Formulas", "procedure": "Procedure",
    "comparisons": "Comparisons", "paradigms": "Forms", "vocabulary": "Vocabulary",
    "vocabulary_core": "Core vocabulary", "dialogues": "Dialogues", "pronunciation": "Pronunciation",
    "worked_examples": "Worked examples", "traps": "Watch out", "misconceptions": "Misconceptions",
    "execution_labs": "Run it", "learning_studios": "Studio", "implementation_labs": "Build it",
    "practice_problems": "Try it", "recall_questions": "Recall", "knowledge_gate": "Knowledge gate",
    "projects": "Projects", "objectives": "In this unit", "unit_self_test": "Unit self-test",
    "visuals": "Diagrams", "hint": "Hint", "answer": "Answer", "answer_explanation": "Why",
    "answer_example": "Example", "common_mistake": "Common mistake", "exam_tip": "Exam tip",
    "exam_plan": "Exam plan", "knowns": "Knowns", "result_summary": "Result",
    "revealing_phrases": "Revealing phrases", "hidden_cues": "Hidden cues", "difficulty": "Difficulty",
    "type": "Type", "meaning": "Meaning", "example": "Example", "example_translation": "Translation",
    "pos": "Word class", "gender": "Gender", "plural": "Plural", "principal_parts": "Principal parts",
    "auxiliary": "Auxiliary", "government": "Government", "notes": "Note", "level": "Level",
    "partizip_ii": "Partizip II", "present_3sg": "Present (3rd sg.)", "preterite_3sg": "Preterite (3rd sg.)",
    "genitive_singular": "Genitive sg.", "inflection_class": "Inflection", "comparative": "Comparative",
    "superlative": "Superlative", "article": "Article", "reflexivity": "Reflexivity",
    "separability": "Separability", "verb_role": "Verb role", "sense_note": "Sense",
    "number_scope": "Number", "comparison_scope": "Comparison", "value": "Value",
    "how_to_use": "How to use this guide", "diagnostic": "Check your starting point",
    "study_system": "How to study", "program_roadmap": "Programme roadmap",
    "assessment": "Exam preparation", "listening_studios": "Listening practice",
    "lexical_prerequisites": "Words you need first", "reference_sections": "Reference",
    "glossary": "Glossary", "voice_activity": "Voice activity", "tutor_prompt": "Tutor prompt",
    "source_refs": "Sources", "transcript": "Transcript", "gist": "Listen for",
    "practice_exam": "Practice exam", "confused_pairs": "Often confused", "rubric": "Rubric",
    "checklist": "Checklist", "rapid_recall": "Rapid recall", "signals": "Exam signals",
    "where_marks_are": "Where the marks are", "task_types": "Task types",
    "question_styles": "Question styles", "overview": "Overview",
}


def label(key) -> str:
    if isinstance(key, int):
        return f"#{key + 1}"
    return LABELS.get(key) or str(key).replace("_", " ").strip().capitalize()


# ---------------------------------------------------------------- blocks

def B(atom, kind, text=None, **data) -> dict:
    block = {"atom": atom, "kind": kind}
    if text is not None:
        block["text"] = text
    if data:
        block["data"] = data
    return block


def _is_block(v) -> bool:
    return isinstance(v, dict) and "kind" in v and "atom" in v


def child_blocks(block: dict):
    """Direct child blocks of a block, in render order (``data.spec`` is raw contract data)."""
    def walk(v):
        if _is_block(v):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield from walk(x)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k != "spec":
                    yield from walk(x)
    for k, v in (block.get("data") or {}).items():
        if k != "spec":
            yield from walk(v)


def _walk_blocks(blocks):
    for b in blocks:
        yield b
        yield from _walk_blocks(list(child_blocks(b)))


def iter_blocks(view: dict):
    """Every block of the view in render order (front, units, back, glossary, appendix)."""
    yield from _walk_blocks(view.get("front", []))
    for part in list(view.get("units", [])) + list(view.get("back", [])):
        yield from _walk_blocks(part.get("blocks", []))
        for sec in part.get("sections", []):
            yield from _walk_blocks(sec.get("blocks", []))
        yield from _walk_blocks(part.get("end", []))
    yield from _walk_blocks(view.get("glossary", []))
    yield from _walk_blocks(view.get("appendix", []))


def atom_entries(view: dict):
    """(atom id, expected text, mode) for every atom, mode in direct | ref | hoisted."""
    for part in list(view.get("units", [])) + list(view.get("back", [])):
        for owner in [part] + list(part.get("sections", [])):
            for k in ("title", "number"):
                if owner.get(k + "_atom"):
                    yield owner[k + "_atom"], owner.get(k) or "", "direct"
    for b in iter_blocks(view):
        data = b.get("data") or {}
        mode = "ref" if b["kind"] == "ref" else "direct"
        if b.get("atom"):
            yield b["atom"], b.get("text", ""), mode
        for extra in data.get("also", ()):
            yield extra, b.get("text", ""), mode
        for cid in data.get("covers", ()):
            yield cid, b.get("text", ""), "hoisted"


def atoms(view: dict) -> list[str]:
    """F1: every atom id of the view (title atoms, blocks, merged, ref and hoisted atoms)."""
    return [a for a, _, _ in atom_entries(view)]


def atom_texts(view: dict) -> dict:
    """{atom id: expected text}."""
    return {a: t for a, t, _ in atom_entries(view)}



# ---------------------------------------------------------------- builder: core

DEDUPE_MIN = 40          # repeated texts at least this long become refs to their first use
HOIST_MIN = 3            # a list field identical in >= this many entries is shown once
_NO_DEDUPE = {"code", "math", "question", "title", "subhead", "caption", "th", "tag", "head"}
_QUESTION_KEYS = ("question", "problem")
_ANSWERISH = {"answer", "hint", "answer_explanation", "answer_example", "common_mistake",
              "options", "correct", "model_answer", "solution", "reason", "evidence"}
_HEAD_KEYS = ("term", "title", "name", "lemma", "phase", "criterion", "symbol", "de", "a",
              "label", "speaker")
_CONTAINER_WORDS = {"dictionary_forms", "lexical_details", "lexical_completion", "fields", "forms"}


def _flatten(v, rel=()):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from _flatten(x, rel + (k,))
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _flatten(x, rel + (i,))
    else:
        yield rel, v


def _rel_label(rel) -> str:
    keys = [s for s in rel if isinstance(s, str) and s not in _CONTAINER_WORDS]
    idx = [s for s in rel if isinstance(s, int)]
    if not keys:
        return label(idx[-1]) if idx else ""
    key = keys[-1]
    if key in ("value", "text", "past", "present") and len(keys) > 1:
        base = label(keys[-2])
        return base if key in ("value", "text") else f"{base} ({key})"
    out = label(key)
    if idx and key in ("title", "url", "label", "detail", "revision"):
        out = f"{label(keys[-2]) if len(keys) > 1 else ''} {idx[-1] + 1} {out.lower()}".strip()
    return out


def _is_qa(d) -> bool:
    return isinstance(d, dict) and any(isinstance(d.get(k), str) for k in _QUESTION_KEYS) \
        and any(k in d for k in _ANSWERISH)


class _Builder:
    def __init__(self, contract: dict):
        self.c = contract
        self.app = defaultdict(list)       # bucket -> [(context label, [Block])]
        self.ctx = []                      # breadcrumb for appendix entries

    # ---- leaves
    def atom(self, value, parts, kind="text", lab=None, role=None, **extra):
        """Block for one learner text leaf, or None (non-text, empty, excluded or appendix)."""
        if not isinstance(value, str) or not value.strip() or exclusion_rule(parts):
            return None
        if classify(parts) == "appendix":
            self.to_appendix(self.auto(value, parts, lab, zone="appendix"), parts)
            return None
        return self.make(value, parts, kind, lab, role, **extra)

    def make(self, value, parts, kind="text", lab=None, role=None, **extra):
        text, rules = (value, []) if kind == "code" else fix_stale(value)
        data = {k: v for k, v in (("label", lab), ("role", role)) if v}
        if rules:
            data["stale_fix"] = rules
        data.update({k: v for k, v in extra.items() if v is not None})
        return B(pointer(parts), kind, text, **data)

    # ---- appendix routing
    def to_appendix(self, blocks, parts):
        blocks = [b for b in blocks if b]
        if not blocks:
            return
        strs = [p for p in parts if isinstance(p, str)]
        key = _key(parts)
        if key in ("voice_activity", "tutor_prompt", "ai_policy") or (strs and strs[0] == "ai_use_policy"):
            bucket = "tutor"
        elif "source_refs" in strs:
            bucket = "sources"
        elif strs and strs[0] in ("meta", "coverage_requirements", "source_manifest", "listening_policy"):
            bucket = "about"
        elif strs and strs[0] == "grounding":
            bucket = "grounding"
        else:
            bucket = "provenance"
        where = " › ".join(self.ctx) or "Whole course"
        self.app[bucket].append((where, blocks))

    # ---- generic, total walk
    def child(self, value, parts, lab=None, zone="flow"):
        """Blocks for any value under ``parts``; appendix subtrees are routed, exclusions skipped."""
        cls = classify(parts)
        if cls.startswith("excluded:"):
            return []
        if zone == "flow" and cls == "appendix":
            self.to_appendix(self.auto(value, parts, lab, zone="appendix"), parts)
            return []
        return self.auto(value, parts, lab, zone)

    def auto(self, v, parts, lab=None, zone="flow"):
        if not isinstance(v, (dict, list)):
            if not isinstance(v, str) or not v.strip() or exclusion_rule(parts):
                return []
            return [self.make(v, parts, "kv" if lab else "text", lab)]
        if isinstance(v, list):
            if not v:
                return []
            if all(not isinstance(x, (dict, list)) for x in v):
                items = [self.make(x, parts + (i,), "item") for i, x in enumerate(v)
                         if isinstance(x, str) and x.strip() and not exclusion_rule(parts + (i,))]
                return [B(None, "list", label=lab, items=items)] if items else []
            if all(isinstance(x, dict) for x in v):
                if all(_is_qa(x) for x in v):
                    qs = [self.qa(x, parts + (i,), zone) for i, x in enumerate(v)]
                    return [B(None, "group", title=lab, children=qs)]
                return [b for b in [self.records(v, parts, lab, zone)] if b]
            kids = [b for i, x in enumerate(v) for b in self.child(x, parts + (i,), None, zone)]
            return [B(None, "group", title=lab, children=kids)] if kids else []
        if _is_qa(v):
            return [self.qa(v, parts, zone)]
        kids = [b for k, x in v.items() for b in self.child(x, parts + (k,), label(k), zone)]
        return [B(None, "group", title=lab, children=kids)] if kids else []

    # ---- list of entries: cards with constants hoisted and repeats merged
    def records(self, items, parts, lab, zone="flow"):
        by_rel = defaultdict(list)
        rows = []
        for i, item in enumerate(items):
            leaves = []
            for rel, val in _flatten(item):
                p = parts + (i,) + rel
                if not isinstance(val, str) or not val.strip() or exclusion_rule(p):
                    continue
                z = "appendix" if zone == "appendix" or classify(p) == "appendix" else "flow"
                leaves.append((z, rel, val))
                by_rel[(z, rel)].append((i, val))
            rows.append(leaves)
        hoisted = {}
        if len(items) >= HOIST_MIN:
            same = {}
            for (z, rel), vals in by_rel.items():
                if len(vals) >= HOIST_MIN and len({norm_key(t) for _, t in vals}) == 1:
                    covers = [pointer(parts + (i,) + rel) for i, _ in vals]
                    pat = pointer(parts) + "/*" + pointer(rel)
                    key = (z, norm_key(vals[0][1]))
                    if key in same:      # the same constant under two field names: one note
                        d = same[key]["data"]
                        d["pattern"] += " " + pat
                        d["covers"] += covers
                        d["count"] += len(vals)
                        hoisted[(z, rel)] = None
                        continue
                    text = fix_stale(vals[0][1])[0]
                    same[key] = hoisted[(z, rel)] = B(None, "hoisted", text, label=_rel_label(rel),
                                                      pattern=pat, covers=covers, count=len(vals), of=len(items))
        flat = all(all(len(rel) == 1 for _, rel, _ in r) for r in rows) and \
            len({rel for r in rows for _, rel, _ in r}) <= 5
        out = {"flow": [], "appendix": []}
        for i, leaves in enumerate(rows):
            head = next((rel for hk in _HEAD_KEYS for z0, rel, _ in leaves
                         if z0 == "flow" and rel == (hk,)), None)
            leaves = sorted(leaves, key=lambda t: t[1] != head)
            for z in ("flow", "appendix"):
                facts, seen = [], {}
                for zz, rel, val in leaves:
                    if zz != z or (z, rel) in hoisted:
                        continue
                    key = norm_key(val)
                    if key in seen:
                        seen[key]["data"].setdefault("also", []).append(pointer(parts + (i,) + rel))
                        continue
                    kind = "head" if (z == "flow" and rel == head) else "fact"
                    extra = {}
                    if kind == "fact" and rel == ("formula",) and "$" not in val and "\\" in val:
                        kind = "math"
                        extra["inline"] = True
                        extra["am"] = True
                    blk = self.make(val, parts + (i,) + rel, kind, _rel_label(rel), col=pointer(rel), **extra)
                    seen[key] = blk
                    facts.append(blk)
                if facts:
                    out[z].append(B(None, "record", facts=facts, row=i, anchor=pointer(parts + (i,))))
        title = lab or label(_key(parts))
        flow_h = [b for (z, _), b in hoisted.items() if z == "flow" and b]
        app_h = [b for (z, _), b in hoisted.items() if z == "appendix" and b]
        if out["appendix"] or app_h:
            self.to_appendix([B(None, "records", title=title, hoisted=app_h,
                                rows=out["appendix"], layout="table", base=pointer(parts))], parts)
        if not out["flow"] and not flow_h:
            return None
        return B(None, "records", title=title, hoisted=flow_h, rows=out["flow"],
                 layout="table" if flat else "cards", base=pointer(parts))

    # ---- leaf in a zone (appendix content is never re-routed)
    def leaf(self, v, parts, zone="flow", kind="text", lab=None, role=None, **extra):
        if zone == "appendix":
            if isinstance(v, str) and v.strip() and not exclusion_rule(parts):
                return self.make(v, parts, kind, lab, role, **extra)
            return None
        return self.atom(v, parts, kind, lab, role, **extra)

    def rest(self, d, parts, used, zone="flow"):
        return [b for k, x in d.items() if k not in used for b in self.child(x, parts + (k,), label(k), zone)]

    # ---- question with hint and answer directly under it
    def qa(self, d, parts, zone="flow", skip=()):
        qk = next(k for k in _QUESTION_KEYS if isinstance(d.get(k), str))
        used = {qk, "id", "explanation_required"} | set(skip)
        q = self.leaf(d[qk], parts + (qk,), zone, "question")
        tags = []
        for k in ("difficulty", "type", "level"):
            if k in d:
                used.add(k)
                tags.append(self.leaf(d[k], parts + (k,), zone, "tag", label(k)))
        choices = []
        if isinstance(d.get("options"), list):
            used.add("options")
            choices = [self.leaf(o, parts + ("options", i), zone, "choice")
                       for i, o in enumerate(d["options"])]
        correct = d.get("correct") if isinstance(d.get("correct"), int) else None
        used.add("correct")
        hint = []
        if "hint" in d and "hint" not in skip:
            used.add("hint")
            hint = self.child(d["hint"], parts + ("hint",), "Hint", zone)
        answer = []
        for k in ("answer", "model_answer", "solution", "answer_explanation", "answer_example",
                  "common_mistake", "reason", "evidence", "explanation"):
            if k in d:
                used.add(k)
                answer += self.child(d[k], parts + (k,), None if k == "answer" else label(k), zone)
        more = self.rest(d, parts, used, zone)
        qid = d.get("id") if isinstance(d.get("id"), str) else None
        return B(None, "qa", question=q, tags=[t for t in tags if t], choices=[c for c in choices if c],
                 correct=correct, hint=hint, answer=answer, more=more, qid=qid)

    def qa_list(self, v, parts, lab, zone="flow"):
        """Questions keep their own hint and answer in <details> right under them (repeats become refs)."""
        if not isinstance(v, list):
            return self.child(v, parts, lab, zone)
        kids = []
        for i, x in enumerate(v):
            if _is_qa(x):
                kids.append(self.qa(x, parts + (i,), zone))
            else:
                kids += self.child(x, parts + (i,), None, zone)
        return [B(None, "practice", title=lab, children=kids)] if kids else []

    # ---- watch out / misconceptions
    def pairs(self, v, parts, a_key, b_key, lab):
        if not isinstance(v, list):
            return [B(None, "caution", title=lab, items=self.child(v, parts, None))] if v else []
        items = []
        for i, x in enumerate(v):
            p = parts + (i,)
            if isinstance(x, dict):
                items.append(B(None, "pair", first=self.atom(x.get(a_key), p + (a_key,), role="mistake"),
                               second=self.atom(x.get(b_key), p + (b_key,), role="fix"),
                               rest=self.rest(x, p, {a_key, b_key})))
            else:
                items += self.child(x, p, None)
        return [B(None, "caution", title=lab, items=items)] if items else []

    def definitions(self, v, parts, lab):
        if not isinstance(v, list):
            return self.child(v, parts, lab)
        items = []
        for i, x in enumerate(v):
            p = parts + (i,)
            if isinstance(x, dict) and ("term" in x or "definition" in x):
                items.append(B(None, "def", term=self.atom(x.get("term"), p + ("term",), "term"),
                               definition=self.atom(x.get("definition"), p + ("definition",)),
                               rest=self.rest(x, p, {"term", "definition"})))
            elif isinstance(x, list) and x and all(not isinstance(y, (dict, list)) for y in x):
                items.append(B(None, "def", term=self.atom(x[0], p + (0,), "term"),
                               definition=self.atom(x[1], p + (1,)) if len(x) > 1 else None,
                               rest=[b for j in range(2, len(x)) for b in self.child(x[j], p + (j,))]))
            else:
                items += self.child(x, p, None)
        return [B(None, "deflist", title=lab, items=items)] if items else []

    # ---- tables
    def table(self, t, parts, lab):
        if not isinstance(t, dict) or not isinstance(t.get("rows"), list):
            return self.child(t, parts, lab)
        title = self.atom(t.get("title"), parts + ("title",), "caption")
        heads = t.get("headers") if isinstance(t.get("headers"), list) else []
        headers = [self.atom(h, parts + ("headers", i), "th") or (str(h) if h is not None else "")
                   for i, h in enumerate(heads)]
        rows = []
        for r, row in enumerate(t["rows"]):
            if isinstance(row, list):
                rows.append([[b for b in self.cell(c, parts + ("rows", r, ci))] for ci, c in enumerate(row)])
            else:
                rows.append([self.child(row, parts + ("rows", r))])
        after = self.rest(t, parts, {"title", "headers", "rows"})
        return [B(None, "table", title=title or lab, headers=headers, rows=rows, after=after)]

    def cell(self, c, parts):
        if isinstance(c, (dict, list)):
            return self.child(c, parts)
        if isinstance(c, str):
            b = self.atom(c, parts, "td")
            return [b] if b else []
        return [B(None, "plain", "" if c is None else str(c))]

    def procedure(self, v, parts, lab):
        if not (isinstance(v, list) and all(isinstance(x, dict) for x in v)):
            return self.child(v, parts, lab)
        rows, after = [], []
        for i, x in enumerate(v):
            p = parts + (i,)
            rows.append([self.cell(x.get("step"), p + ("step",)) if "step" in x else [B(None, "plain", str(i + 1))],
                         self.cell(x.get("action"), p + ("action",)) if "action" in x else [],
                         self.cell(x.get("write"), p + ("write",)) if "write" in x else []])
            after += self.rest(x, p, {"step", "action", "write"})
        return [B(None, "table", title=lab, headers=["Step", "What you do", "What you write"],
                  rows=rows, after=after, role="steps")]

    # ---- formulas
    def formula(self, f, parts):
        if not isinstance(f, dict):
            return self.child(f, parts)
        used = {"name", "expression", "meaning", "symbols", "when_to_use", "when_not_to_use",
                "real_world_example", "exam_clues", "answer_example", "answer_explanation",
                "common_mistake", "explanation_required"}
        name = self.atom(f.get("name"), parts + ("name",), "subhead")
        expr = self.atom(f.get("expression"), parts + ("expression",), "math")
        meaning = self.atom(f.get("meaning"), parts + ("meaning",))
        symbols = []
        if isinstance(f.get("symbols"), list):
            symbols = [b for b in [self.records(f["symbols"], parts + ("symbols",), "Symbols")] if b]
            for rec in symbols:      # B3 hook: a symbol (and its domain) is LaTeX, so it renders and is gated as math
                for row in (rec.get("data") or {}).get("rows", []):
                    for fact in row["data"]["facts"]:
                        c = (fact.get("data") or {}).get("col")
                        if (c == "/symbol" and fact["kind"] == "head") or (c == "/domain" and fact["kind"] == "fact"):
                            fact["kind"] = "math"
                        elif c == "/unit" and fact["kind"] == "fact" and "$" not in fact.get("text", "") and ("\\" in fact.get("text", "") or "^" in fact.get("text", "")):
                            fact["kind"] = "math"
                            fact.setdefault("data", {})["inline"] = True
        extras = [b for k in ("when_to_use", "when_not_to_use", "real_world_example", "exam_clues")
                  if k in f for b in self.child(f[k], parts + (k,), label(k))]
        check = [b for k in ("answer_example", "answer_explanation", "common_mistake") if k in f
                 for b in self.child(f[k], parts + (k,), label(k))]
        return [B(None, "formula", name=name, expression=expr, meaning=meaning, symbols=symbols,
                  extras=extras, check=check, more=self.rest(f, parts, used))]


    # ---- explanation, optionally through its titled reading chunks
    def explanation(self, d, parts, used):
        used.update({"explanation", "reading_views"})
        exp = d.get("explanation")
        rv = d.get("reading_views") if isinstance(d.get("reading_views"), dict) else None
        chunks = rv.get("explanation") if rv else None
        out = []
        joined = " ".join(c.get("text", "") for c in chunks if isinstance(c, dict)) \
            if isinstance(chunks, list) else None
        if isinstance(exp, str) and joined is not None and norm_key(joined) == norm_key(exp) \
                and classify(parts + ("explanation",)) == "flow":
            rvp = parts + ("reading_views", "explanation")
            items = []
            for i, c in enumerate(chunks):
                cp = rvp + (i,)
                ems = []
                for j, e in enumerate(c.get("emphasis") or []):
                    if isinstance(e, dict):
                        ems.append(self.atom(e.get("text"), cp + ("emphasis", j, "text"), "em",
                                             role=e.get("role") if isinstance(e.get("role"), str) else None))
                note = []
                if isinstance(c.get("note"), dict):
                    n = c["note"]
                    note = [B(None, "note", title=self.atom(n.get("label"), cp + ("note", "label"), "subhead"),
                              children=[x for x in [self.atom(n.get("text"), cp + ("note", "text"))] if x]
                              + self.rest(n, cp + ("note",), {"label", "text"}))]
                items.append(B(None, "chunk", title=self.atom(c.get("title"), cp + ("title",), "subhead"),
                               body=self.atom(c.get("text"), cp + ("text",)),
                               emphasis=[e for e in ems if e], note=note,
                               rest=self.rest(c, cp, {"title", "text", "emphasis", "note"})))
            texts = [x["data"]["body"]["atom"] for x in items if x["data"].get("body")]
            cover = self.make(exp, parts + ("explanation",), "ref", refs=texts, hidden=True)
            out.append(B(None, "reading", chunks=items, cover=cover))
            out += self.rest(rv, parts + ("reading_views",), {"explanation"})
        else:
            if "explanation" in d:
                out += self.child(exp, parts + ("explanation",), None)
            if "reading_views" in d:
                out += self.child(d["reading_views"], parts + ("reading_views",), "Reading notes")
        return out

    # ---- worked examples: try first, then reveal the step table
    def worked(self, w, parts):
        if not isinstance(w, dict):
            return self.child(w, parts)
        qkey = "question" if isinstance(w.get("question"), str) and w["question"].strip() else ("problem" if "problem" in w else "question")
        used = {"title", "difficulty", "hidden_element_type", qkey, "exam_phrasing", "exam_phrasings",
                "steps", "answer", "result_summary", "knowns", "exam_plan", "revealing_phrases",
                "hidden_cues", "exam_tip", "execution_scope"}
        tags = []
        if w.get("difficulty") is not None:
            t = self.atom(w.get("difficulty"), parts + ("difficulty",), "tag", "Difficulty")
            if t:
                tags.append(t)
        if w.get("hidden_element_type") is not None:
            ht = self.atom(w.get("hidden_element_type"), parts + ("hidden_element_type",), "tag", "Hidden element")
            if ht:
                tags.append(ht)
        phrasing = [b for k in ("exam_phrasing", "exam_phrasings") if k in w
                    for b in self.child(w[k], parts + (k,), label(k))]
        setup = [b for k in ("knowns", "revealing_phrases", "hidden_cues", "exam_plan") if k in w
                 for b in self.child(w[k], parts + (k,), label(k))]
        steps = []
        raw_steps = list(enumerate(w.get("steps") or []))
        if raw_steps and all(isinstance(s, dict) and not isinstance(s.get("step"), bool)
                             and isinstance(s.get("step"), (str, int))
                             and str(s["step"]).strip().isascii()
                             and str(s["step"]).strip().isdigit() for _, s in raw_steps):
            raw_steps.sort(key=lambda pair: int(str(pair[1]["step"]).strip()))
        for i, s in raw_steps:
            p = parts + ("steps", i)
            if isinstance(s, dict):
                fmt = s.get("format") if s.get("format") in ("math", "code") else "text"
                wk = "work" if isinstance(s.get("work"), str) and s["work"].strip() else ("write" if isinstance(s.get("write"), str) and s["write"].strip() else "work")
                rk = "reason" if isinstance(s.get("reason"), str) and s["reason"].strip() else ("action" if isinstance(s.get("action"), str) and s["action"].strip() else None)
                steps.append([self.cell_kind(s.get(wk), p + (wk,), fmt),
                              self.cell(s.get(rk), p + (rk,)) if rk else [],
                              self.rest(s, p, {wk, rk, "format"} - {None})])
            else:
                steps.append([self.cell(s, p), [], []])
        reveal = [b for k in ("answer", "result_summary") if k in w
                  for b in self.child(w[k], parts + (k,), label(k))]
        after = [b for k in ("exam_tip", "execution_scope") if k in w
                 for b in self.child(w[k], parts + (k,), label(k))]
        diff_s = str(w.get("difficulty") or "").lower()
        tricky = ("tricky" in diff_s) or ("hidden" in diff_s) or bool(w.get("hidden_element_type") or w.get("hidden_cues"))
        return [B(None, "worked", title=self.atom(w.get("title"), parts + ("title",), "subhead"),
                  tags=tags, tricky=tricky, phrasing=phrasing,
                  question=self.atom(w.get(qkey), parts + (qkey,), "question"),
                  setup=setup, steps=steps, reveal=reveal, after=after, more=self.rest(w, parts, used))]

    def howto(self, g, parts):
        """Render one how-to recipe cleanly without duplicating headings or cramped record grids."""
        if not isinstance(g, dict):
            return self.child(g, parts)
        used = {"title", "when_to_use", "considerations", "steps", "exam_sheet", "catch_and_fix", "example_links"}
        title = self.atom(g.get("title"), parts + ("title",), "subhead")
        when = self.child(g["when_to_use"], parts + ("when_to_use",), label("when_to_use")) if "when_to_use" in g else []
        cons = self.child(g["considerations"], parts + ("considerations",), label("considerations")) if "considerations" in g else []
        steps = []
        raw_steps = g.get("steps")
        if isinstance(raw_steps, list):
            sp = parts + ("steps",)
            for i, st in enumerate(raw_steps):
                if isinstance(st, dict):
                    sused = {"title", "action", "why"}
                    stitle = self.atom(st.get("title"), sp + (i, "title"), "subhead") if "title" in st else None
                    saction = self.child(st.get("action"), sp + (i, "action"), None) if "action" in st else []
                    swhy = self.child(st.get("why"), sp + (i, "why"), None) if "why" in st else []
                    smore = self.rest(st, sp + (i,), sused)
                    steps.append({"title": stitle, "action": saction, "why": swhy, "more": smore})
                else:
                    steps.append({"body": self.child(st, sp + (i,), None)})
        elif "steps" in g:
            cons = cons + self.child(raw_steps, parts + ("steps",), label("steps"))
        exam_sheet = self.child(g["exam_sheet"], parts + ("exam_sheet",), label("exam_sheet")) if "exam_sheet" in g else []
        catch_fix = self.child(g["catch_and_fix"], parts + ("catch_and_fix",), label("catch_and_fix")) if "catch_and_fix" in g else []
        links = self.child(g["example_links"], parts + ("example_links",), label("example_links")) if "example_links" in g else []
        return [B(None, "howto", title=title, when=when, considerations=cons, steps=steps,
                  exam_sheet=exam_sheet, catch_and_fix=catch_fix, links=links,
                  more=self.rest(g, parts, used))]

    def symref(self, items, parts, lab):
        """Render Course-Book Symbols & Notation rows with math glyph, spoken form, meaning, and trap."""
        if not isinstance(items, list):
            return self.child(items, parts, lab)
        rows = []
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            p = parts + (i,)
            used = {"symbol", "spoken", "meaning", "where_seen", "common_trap", "category"}
            sym_val = it.get("symbol")
            rows.append({
                "sym": self.atom(sym_val, p + ("symbol",), "math", inline=True) if sym_val else None,
                "spoken": self.atom(it.get("spoken"), p + ("spoken",), "text") if it.get("spoken") else None,
                "category": self.atom(it.get("category"), p + ("category",), "tag") if it.get("category") else None,
                "meaning": self.atom(it.get("meaning"), p + ("meaning",), "text") if it.get("meaning") else None,
                "where_seen": self.atom(it.get("where_seen"), p + ("where_seen",), "text") if it.get("where_seen") else None,
                "common_trap": self.atom(it.get("common_trap"), p + ("common_trap",), "text") if it.get("common_trap") else None,
                "more": self.rest(it, p, used),
            })
        return [B(None, "symref", title=lab, rows=rows)] if rows else []

    def cell_kind(self, v, parts, kind):
        if isinstance(v, str):
            b = self.atom(v, parts, kind if kind != "text" else "td")
            return [b] if b else []
        return self.cell(v, parts)

    # ---- authored diagrams (no auto-derived maps)
    _VIS_META = {"title", "alt_text", "caption", "question", "answer", "answer_explanation",
                 "answer_example", "common_mistake", "explanation_required", "purpose", "source_refs",
                 "id", "kind", "placement", "scene_revision"}

    def visual(self, v, parts):
        if not isinstance(v, dict):
            return self.child(v, parts)
        textalt = self.rest(v, parts, self._VIS_META)
        qa = None
        if isinstance(v.get("question"), str):
            sub = {k: v[k] for k in ("question", "answer", "answer_explanation", "answer_example",
                                     "common_mistake") if k in v}
            sub.setdefault("answer", "")
            qa = self.qa(sub, parts) if any(k in sub for k in _ANSWERISH) else None
        else:
            textalt += [b for k in ("answer", "answer_explanation", "answer_example", "common_mistake")
                        if k in v for b in self.child(v[k], parts + (k,), label(k))]
        for k in ("purpose", "source_refs"):
            if k in v:
                self.child(v[k], parts + (k,), label(k))
        return [B(None, "visual", spec=v, vid=v.get("id") if isinstance(v.get("id"), str) else None,
                  title=self.atom(v.get("title"), parts + ("title",), "caption"),
                  alt=self.atom(v.get("alt_text"), parts + ("alt_text",), "alt"),
                  caption=self.atom(v.get("caption"), parts + ("caption",), "figcap"),
                  textalt=textalt, qa=qa)]

    def visuals(self, v, parts, lab):
        if not isinstance(v, list):
            return self.visual(v, parts)
        return [b for i, x in enumerate(v) for b in self.visual(x, parts + (i,))]

    # ---- dialogues
    def dialogue(self, d, parts):
        if not isinstance(d, dict):
            return self.child(d, parts)
        turns = []
        for i, t in enumerate(d.get("turns") or []):
            p = parts + ("turns", i)
            if isinstance(t, dict):
                turns.append(B(None, "turn", speaker=self.atom(t.get("speaker"), p + ("speaker",), "tag"),
                               line=self.atom(t.get("line"), p + ("line",), "line"),
                               translation=self.atom(t.get("translation"), p + ("translation",), "translation"),
                               rest=self.rest(t, p, {"speaker", "line", "translation"})))
            else:
                turns += self.child(t, p)
        return [B(None, "dialogue", title=self.atom(d.get("title"), parts + ("title",), "subhead"),
                  context=self.atom(d.get("context"), parts + ("context",)), turns=turns,
                  more=self.rest(d, parts, {"title", "context", "turns"}))]

    # ---- labs and studios (predict -> run -> compare)
    def lab(self, d, parts, lab_kind):
        if not isinstance(d, dict):
            return self.child(d, parts)
        used = {"title", "code", "prediction", "expected_stdout", "reason", "execution_reason",
                "modify", "modify_answer", "source_filename", "run_command"}
        body = self.explanation(d, parts, used)
        code = []
        if isinstance(d.get("code"), str):
            fname = d.get("source_filename") if isinstance(d.get("source_filename"), str) else None
            code = [x for x in [self.atom(d["code"], parts + ("code",), "code", fname, lang="python")] if x]
            code += [x for x in [self.atom(fname, parts + ("source_filename",), "tag", "File"),
                                 self.atom(d.get("run_command"), parts + ("run_command",), "code", "Run", lang="shell")] if x]
        else:
            code = [x for x in [self.atom(d.get("run_command"), parts + ("run_command",), "code", "Run", lang="shell")] if x]
        checks = []
        if "prediction" in d:
            ans = [x for x in [self.atom(d.get("expected_stdout"), parts + ("expected_stdout",), "code", "Expected output", lang="text")] if x]
            for k in ("reason", "execution_reason"):
                if k in d:
                    ans += self.child(d[k], parts + (k,), "Why")
            checks.append(B(None, "qa", question=self.atom(d["prediction"], parts + ("prediction",), "question"),
                            tags=[], choices=[], correct=None, hint=[], answer=ans, more=[], qid=None))
        else:
            for k in ("expected_stdout", "reason", "execution_reason"):
                if k in d:
                    checks += self.child(d[k], parts + (k,), label(k))
        if "modify" in d:
            checks.append(B(None, "qa", question=self.atom(d["modify"], parts + ("modify",), "question"),
                            tags=[], choices=[], correct=None, hint=[],
                            answer=self.child(d.get("modify_answer"), parts + ("modify_answer",), "Answer"),
                            more=[], qid=None))
        elif "modify_answer" in d:
            checks += self.child(d["modify_answer"], parts + ("modify_answer",), "Answer")
        more = [b for k, x in d.items() if k not in used for b in self.field(k, x, parts + (k,))]
        return [B(None, "lab", title=self.atom(d.get("title"), parts + ("title",), "subhead"),
                  lab_kind=lab_kind, body=body, code=code, checks=checks, more=more)]


    # ---- dispatch one named field of a lesson-like dict
    def field(self, key, v, parts):
        lab = label(key)
        if key in ("traps",):
            return self.pairs(v, parts, "mistake", "avoid", lab)
        if key == "misconceptions":
            if isinstance(v, str):
                return [B(None, "caution", title=lab, items=self.child(v, parts))]
            return self.pairs(v, parts, "misconception", "correction", lab)
        if key == "definitions":
            return self.definitions(v, parts, lab)
        if key == "symbol_reference" and isinstance(v, list):
            return self.symref(v, parts, lab)
        if key == "procedure":
            return self.procedure(v, parts, lab)
        if key in ("comparisons", "paradigms"):
            if isinstance(v, list):
                return [b for i, t in enumerate(v) for b in self.table(t, parts + (i,), lab)]
            return self.table(v, parts, lab)
        if key == "formulas" and isinstance(v, list):
            kids = [b for i, f in enumerate(v) for b in self.formula(f, parts + (i,))]
            return [B(None, "group", title=lab, children=kids, role="formulas")] if kids else []
        if key == "worked_examples" and isinstance(v, list):
            kids = [b for i, w in enumerate(v) for b in self.worked(w, parts + (i,))]
            return [B(None, "group", title=lab, children=kids, role="worked")] if kids else []
        if key == "visuals":
            return self.visuals(v, parts, lab)
        if key == "dialogues" and isinstance(v, list):
            kids = [b for i, d in enumerate(v) for b in self.dialogue(d, parts + (i,))]
            return [B(None, "group", title=lab, children=kids)] if kids else []
        if key in ("execution_labs", "learning_studios", "implementation_labs") and isinstance(v, list):
            kids = [b for i, d in enumerate(v) for b in self.lab(d, parts + (i,), key)]
            return [B(None, "group", title=lab, children=kids, role="labs")] if kids else []
        if key in ("exercises", "practice_problems", "recall_questions", "unit_self_test", "practice", "questions",
                   "practice_exam", "diagnostic"):
            return self.qa_list(v, parts, lab)
        if key in ("worked_examples",):
            return self.child(v, parts, lab)
        if key == "how_to_guides" and isinstance(v, list):
            kids = [b for i, g in enumerate(v) for b in self.howto(g, parts + (i,))]
            return [B(None, "group", title=lab, children=kids, role="howto")] if kids else []
        if key in ("how_to_guides", "alternative_methods", "exam_phrasing_guide"):
            role = {"how_to_guides": "howto", "alternative_methods": "alternatives",
                    "exam_phrasing_guide": "exam-phrasing"}[key]
            kids = self.child(v, parts, None)
            while len(kids) == 1 and kids[0].get("kind") in ("group", "records"):
                if kids[0].get("kind") == "group":
                    kids = (kids[0].get("data") or {}).get("children") or kids
                else:
                    break
            return [B(None, "group", title=lab, children=kids, role=role)] if kids else []
        if key == "notes":
            kids = self.child(v, parts, None)
            return [B(None, "group", title=lab, children=kids, role="notes")] if kids else []
        if key == "transcript":
            kids = self.child(v, parts, None)
            return [B(None, "group", title=lab, children=kids, collapsed=True)] if kids else []
        return self.child(v, parts, lab)

    _SECTION_ORDER = ("summary", "intuition", "explanation", "why_it_matters", "recognition",
                      "method_selection", "considerations", "connections", "cando", "definitions",
                      "symbol_reference", "visuals", "formulas", "procedure", "how_to_guides", "alternative_methods",
                      "comparisons", "notes", "exam_phrasing_guide", "paradigms", "vocabulary",
                      "vocabulary_core", "dialogues", "pronunciation", "worked_examples", "traps",
                      "misconceptions", "execution_labs", "learning_studios", "implementation_labs",
                      "practice_problems", "recall_questions", "knowledge_gate", "projects")

    def focus(self, d, parts, prio_key, keys):
        prio = self.atom(d.get(prio_key), parts + (prio_key,), "priority") if prio_key in d else None
        kids = [b for k in keys if k in d for b in self.field(k, d[k], parts + (k,))]
        if not prio and not kids:
            return []
        return [B(None, "focus", priority=prio, children=kids)]

    def lesson(self, s, parts, ctx_label):
        """Blocks of one lesson-like dict (unit section or reference lesson)."""
        self.ctx.append(ctx_label)
        used = {"number", "title", "priority", "priority_rationale", "key_points", "exam_notes"}
        blocks = self.focus(s, parts, "priority", ("priority_rationale", "key_points", "exam_notes"))
        for k in self._SECTION_ORDER:
            if k in used:
                continue
            if k == "explanation":
                if "explanation" in s or "reading_views" in s:
                    blocks += self.explanation(s, parts, used)
                continue
            if k not in s:
                continue
            used.add(k)
            blocks += self.field(k, s[k], parts + (k,))
        for k, x in s.items():
            if k not in used:
                blocks += self.field(k, x, parts + (k,))
        self.ctx.pop()
        return blocks

    # ---- units
    def unit(self, u, ui):
        parts = ("units", ui)
        num = u.get("number")
        self.ctx.append(f"Unit {num}" if num is not None else f"Unit {ui + 1}")
        unit = {"id": f"u{ui + 1}", "number": num if isinstance(num, str) else (str(num) if num is not None else None),
                "number_atom": pointer(parts + ("number",)) if isinstance(num, str) and num.strip() else None,
                "title": u.get("title") if isinstance(u.get("title"), str) else "",
                "title_atom": pointer(parts + ("title",)) if isinstance(u.get("title"), str) and u["title"].strip() else None,
                "priority": u.get("exam_priority") if isinstance(u.get("exam_priority"), str) else None,
                "kind": "unit", "ptr": pointer(parts)}
        level = u.get("level")
        if isinstance(level, str) and re.fullmatch(r"[ABC][12]", level):
            unit["level"] = level
        used = {"number", "title", "sections", "unit_self_test", "exam_priority", "priority_rationale"}
        blocks = self.focus(u, parts, "exam_priority", ("priority_rationale",))
        for k in ("summary", "objectives", "visuals"):
            if k in u:
                used.add(k)
                blocks += self.field(k, u[k], parts + (k,))
        blocks += [b for k, x in u.items() if k not in used for b in self.field(k, x, parts + (k,))]
        unit["blocks"] = blocks
        unit["sections"] = [self.section(s, parts + ("sections", si), unit["id"], si)
                            for si, s in enumerate(u.get("sections") if isinstance(u.get("sections"), list) else []) if isinstance(s, dict)]
        unit["end"] = self.field("unit_self_test", u["unit_self_test"], parts + ("unit_self_test",)) \
            if "unit_self_test" in u else []
        self.ctx.pop()
        return unit

    def section(self, s, parts, unit_id, si):
        num, title = s.get("number"), s.get("title")
        section = {"id": s["id"].strip() if unit_id == "unit-0-foundations" and isinstance(s.get("id"), str) and s["id"].strip() else None, "unit_id": unit_id,
                **({"_foundation_fingerprint": foundation_fingerprint(s)} if unit_id == "unit-0-foundations" else {}),
                "number": num if isinstance(num, str) else (str(num) if num is not None else None),
                "number_atom": pointer(parts + ("number",)) if isinstance(num, str) and num.strip() else None,
                "title": title if isinstance(title, str) else "",
                "title_atom": pointer(parts + ("title",)) if isinstance(title, str) and title.strip() else None,
                "priority": s.get("priority") if isinstance(s.get("priority"), str) else None,
                "blocks": self.lesson(s, parts, f"{num or ''} {title or ''}".strip()),
                "ptr": pointer(parts)}
        companion = s.get("specialist_companion")
        if isinstance(companion, dict) and companion.get("course_id") == "german-c1":
            target_unit, target_section = companion.get("unit_id"), companion.get("section_id")
            if (isinstance(target_unit, str) and re.fullmatch(r"u[1-9]\d*", target_unit)
                    and isinstance(target_section, str) and re.fullmatch(r"s-\d+(?:-\d+)+", target_section)):
                section["specialist_companion"] = {"course_id": "german-c1", "unit_id": target_unit,
                                                   "section_id": target_section}
                label = companion.get("title")
                if isinstance(label, str) and label.strip():
                    section["specialist_companion"]["title"] = label.strip()
        return section

    # ---- front matter (kept short; optional material is collapsed)
    _META_FRONT = ("course_code", "institution", "assessment_type", "course_type")

    def front(self):
        c, out = self.c, []
        meta = c.get("meta") if isinstance(c.get("meta"), dict) else {}
        tags = [b for k in self._META_FRONT if k in meta
                for b in [self.atom(meta[k], ("meta", k), "tag", label(k))] if b]
        if isinstance(meta.get("lexical_levels"), list):
            tags += [b for i, x in enumerate(meta["lexical_levels"])
                     for b in [self.atom(x, ("meta", "lexical_levels", i), "tag", "Level")] if b]
        out.append(B(None, "masthead", title=self.atom(meta.get("course_name"), ("meta", "course_name"), "title"),
                     tags=tags, target=self.atom(meta.get("target"), ("meta", "target"), "text", "For")))
        shown = set(self._META_FRONT) | {"course_name", "lexical_levels", "target"}
        for k, x in meta.items():
            if k not in shown and not exclusion_rule(("meta", k)):
                self.to_appendix(self.auto(x, ("meta", k), label(k), zone="appendix"), ("meta", k))
        if "how_to_use" in c:
            out += [B(None, "group", title=label("how_to_use"), role="howto",
                      children=self.child(c["how_to_use"], ("how_to_use",)))]
        if "orientation_visual" in c:
            out += self.visual(c["orientation_visual"], ("orientation_visual",))
        for k in ("diagnostic", "program_roadmap", "study_system"):
            if k in c:
                kids = self.field(k, c[k], (k,))
                if kids:
                    out.append(B(None, "group", title=label(k), children=kids, collapsed=True))
        return out

    # ---- back matter: reference, listening, prerequisites, exam preparation
    def back(self, skip):
        c, parts_out = self.c, []
        for ri, r in enumerate(c.get("reference_sections") or []):
            if not isinstance(r, dict):
                continue
            rp = ("reference_sections", ri)
            self.ctx.append(r.get("title") if isinstance(r.get("title"), str) else f"Reference {ri + 1}")
            part = self._part(f"r{ri + 1}", "reference", r.get("title"), rp + ("title",), ptr=pointer(rp))
            part["blocks"] = [b for k, x in r.items() if k not in ("title", "lessons", "lexicon")
                              for b in self.field(k, x, rp + (k,))]
            for li, les in enumerate(r.get("lessons") or []):
                lp = rp + ("lessons", li)
                if isinstance(les, dict):
                    sec = self.section(les, lp, part["id"], li)
                    part["sections"].append(sec)
            if "lexicon" in r:
                part["sections"].append({"id": None, "unit_id": part["id"], "number": None, "number_atom": None,
                                         "title": "Lexicon", "title_atom": None, "priority": None,
                                         "blocks": self.child(r["lexicon"], rp + ("lexicon",), "Lexicon"),
                                         "ptr": pointer(rp + ("lexicon",))})
            self.ctx.pop()
            parts_out.append(part)
        if isinstance(c.get("listening_studios"), list):
            part = self._part("listening", "listening", None, None, label("listening_studios"),
                              ptr=pointer(("listening_studios",)))
            self.ctx.append(part["title"])
            for si, s in enumerate(c["listening_studios"]):
                if isinstance(s, dict):
                    part["sections"].append(self.section(s, ("listening_studios", si), part["id"], si))
            self.ctx.pop()
            parts_out.append(part)
        for k in ("lexical_prerequisites", "assessment"):
            if k in c:
                part = self._part(k.replace("_", "-"), k, None, None, label(k), ptr=pointer((k,)))
                self.ctx.append(part["title"])
                part["blocks"] = self.lesson(c[k], (k,), part["title"]) if isinstance(c[k], dict) \
                    else self.field(k, c[k], (k,))
                self.ctx.pop()
                parts_out.append(part)
        for k, x in c.items():
            if k in skip or classify((k,)) != "flow":
                if k not in skip:
                    self.child(x, (k,), label(k))
                continue
            part = self._part(f"x-{k}", "more", None, None, label(k), ptr=pointer((k,)))
            part["blocks"] = self.field(k, x, (k,))
            parts_out.append(part)
        return parts_out

    @staticmethod
    def _part(pid, kind, title, title_parts, fallback="", ptr=None):
        ok = isinstance(title, str) and title.strip()
        return {"id": pid, "kind": kind, "number": None, "number_atom": None,
                "title": title if ok else fallback, "title_atom": pointer(title_parts) if ok else None,
                "priority": None, "blocks": [], "sections": [], "end": [], "ptr": ptr}

    def glossary(self):
        g = self.c.get("glossary")
        if not isinstance(g, list):
            return self.child(g, ("glossary",), "Glossary") if g else []
        out = []
        for i, x in enumerate(g):
            p = ("glossary", i)
            if isinstance(x, dict):
                out.append(B(None, "gloss", term=self.atom(x.get("term"), p + ("term",), "term"),
                             definition=self.atom(x.get("definition"), p + ("definition",)),
                             unit=self.atom(x.get("unit"), p + ("unit",), "tag", "Unit"),
                             rest=self.rest(x, p, {"term", "definition", "unit"})))
            elif isinstance(x, list) and x:
                out.append(B(None, "gloss", term=self.atom(x[0], p + (0,), "term"),
                             definition=self.atom(x[1], p + (1,)) if len(x) > 1 else None, unit=None,
                             rest=[b for j in range(2, len(x)) for b in self.child(x[j], p + (j,))]))
            else:
                out += self.child(x, p)
        return out

    _BUCKETS = (("about", "About this guide"), ("tutor", "For your AI tutor"),
                ("provenance", "Provenance and review notes"), ("sources", "Sources by lesson"),
                ("grounding", "Evidence for checked claims"))

    def appendix(self):
        out = []
        for key, title in self._BUCKETS:
            groups, last = [], None
            for where, blocks in self.app.get(key, []):
                if last is not None and last["data"]["title"] == where:
                    last["data"]["children"].extend(blocks)
                else:
                    last = B(None, "group", title=where, children=list(blocks))
                    groups.append(last)
            if groups:
                out.append(B(None, "appendix-part", title=title, children=groups, bucket=key))
        return out



# ---------------------------------------------------------------- assembly

_HANDLED = {"meta", "how_to_use", "orientation_visual", "program_roadmap", "diagnostic",
            "study_system", "units", "glossary", "reference_sections", "listening_studios",
            "lexical_prerequisites", "assessment"}


_FORMULA_MARK = re.compile(r"[=\\^]|_\{")


def _snippet_words(text: str) -> list:
    """Whitespace-separated words, the words of one $..$ span joined back into one."""
    spans = [m.span() for m in MATH_SPAN.finditer(text)]
    words = []
    for m in re.finditer(r"\S+", text):
        s, e = m.span()
        if words and any(a < words[-1][1] and b > s for a, b in spans):
            words[-1] = (words[-1][0], e)
        else:
            words.append((s, e))
    return [text[s:e] for s, e in words]


def _is_formula(word: str) -> bool:
    return bool(MATH_SPAN.search(word)) or ("://" not in word and bool(_FORMULA_MARK.search(word)))


def _short(text: str, limit: int = 22) -> str:
    """The opening of ``text`` for a cross-reference snippet: whole words up to ``limit`` characters,
    then `` …``. A $..$ span counts as one word, so it is never split. A first word longer than ``limit``
    is cut there with ``…``, except a formula (a $..$ span, or a word with ``=``, ``\\``, ``^`` or ``_{``
    that is not a URL), which is kept whole so the guide can still draw it as math. (R24 A1: such a
    first word used to leave only the ellipsis.)"""
    out = ""
    for w in _snippet_words(text):
        if not out:
            if len(w) > limit and not _is_formula(w):
                return w[:limit] + "…"
            out = w
        elif len(out) + 1 + len(w) > limit:
            return out + " …"
        else:
            out = f"{out} {w}"
    return out


def _located(view):
    """(block, where) in render order; ``where`` names the lesson a reader would go to."""
    for b in _walk_blocks(view.get("front", [])):
        yield b, "the introduction"
    for part in list(view.get("units", [])) + list(view.get("back", [])):
        name = f"Unit {part['number']}" if part.get("kind") == "unit" and part.get("number") else (part.get("title") or "")
        for b in _walk_blocks(part.get("blocks", [])):
            yield b, name
        for sec in part.get("sections", []):
            for b in _walk_blocks(sec.get("blocks", [])):
                yield b, sec.get("number") or sec.get("title") or name
        for b in _walk_blocks(part.get("end", [])):
            yield b, f"{name} self-test"
    for b in _walk_blocks(view.get("glossary", [])):
        yield b, "the glossary"
    for b in _walk_blocks(view.get("appendix", [])):
        yield b, "the appendix"


def _assign_ids(view):
    syllabus_units = [u for u in view["units"] if u.get("id") != "unit-0-foundations"]
    lessons = [s for u in syllabus_units for s in u["sections"]]
    nums = [s["number"] for s in lessons]
    unique = all(nums) and len(set(nums)) == len(nums)
    for ui, u in enumerate(syllabus_units):
        for si, s in enumerate(u["sections"]):
            s["id"] = "s-" + re.sub(r"[^0-9A-Za-z]+", "-", s["number"]).strip("-") if unique \
                else f"s-u{ui + 1}-{si + 1}"
    syllabus_ids = {s["id"] for u in syllabus_units for s in u["sections"] if s.get("id")}
    for u in view["units"]:
        if u.get("id") == "unit-0-foundations":
            for s, sid in zip(u["sections"], foundation_section_ids(u["sections"], syllabus_ids)):
                raw = s.get("id")
                s["id"] = sid
                s["id_origin"] = "authored" if sid == raw else "generated"
    for p in view["back"]:
        for si, s in enumerate(p["sections"]):
            s["id"] = f"{p['id']}-s{si + 1}"


def foundation_identity(section):
    title = section.get("title") if isinstance(section.get("title"), str) else ""
    number = section.get("number")
    return (title.strip(), str(number).strip() if number is not None else "")


def foundation_fingerprint(section):
    payload = {k: v for k, v in section.items() if k != "id"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def foundation_section_id(section, used=(), disambiguate=False):
    """Stable anonymous identity based on the visible title and number, not position."""
    identity = list(foundation_identity(section))
    if disambiguate:
        identity.append(section.get("_foundation_fingerprint") or foundation_fingerprint(section))
    identity = json.dumps(identity, ensure_ascii=False)
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    base = "s-u0-" + digest[:24]
    sid, suffix = base, 0
    while sid in used:
        suffix += 1
        sid = f"{base}-{suffix}"
    return sid


def foundation_section_ids(sections, reserved=()):
    """Reserve unique authored IDs before allocating IDs for anonymous topics."""
    pattern = r"(?:s-[A-Za-z0-9-]{1,40}|(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK)0\.[0-9]{1,2}(?:\.[a-z0-9_-]{1,20})?)"
    raw_ids = [s["id"].strip() if isinstance(s.get("id"), str) else "" for s in sections]
    counts = Counter(raw_ids)
    used = set(reserved)
    authored = {raw for raw in raw_ids if re.fullmatch(pattern, raw) and counts[raw] == 1 and raw not in used}
    used.update(authored)
    identities = Counter(foundation_identity(section) for section in sections)
    ids = []
    for section, raw in zip(sections, raw_ids):
        sid = raw if raw in authored else foundation_section_id(section, used, identities[foundation_identity(section)] > 1)
        used.add(sid)
        ids.append(sid)
    return ids


def _dedupe(view):
    """Repeated long texts become refs to their first rendered use (render order)."""
    first = {}
    seen_qa = {}
    protected = {r for b in iter_blocks(view) if b["kind"] == "ref"
                 for r in (b.get("data") or {}).get("refs", ())}
    for b, where in _located(view):
        if b["kind"] == "qa":          # a question repeated with the same hint and answer is one question
            d = b["data"]
            q = d.get("question")
            sig = tuple(norm_key(x.get("text", "")) for x in [q] + d.get("hint", []) + d.get("answer", []) if x)
            if q and q.get("atom") and q["kind"] == "question":
                if sig in seen_qa and q["atom"] not in protected:
                    canon, cwhere = seen_qa[sig]
                    qd = q.setdefault("data", {})
                    qd.update(orig_kind="question", refs=[canon], short=_short(norm_key(q.get("text", ""))),
                              where="above" if cwhere == where else cwhere)
                    q["kind"] = "ref"
                else:
                    seen_qa.setdefault(sig, (q["atom"], where))
            continue
        if not b.get("atom") or b["kind"] in _NO_DEDUPE or b["kind"] == "ref" or b["atom"] in protected:
            continue
        key = norm_key(b.get("text", ""))
        if len(key) < DEDUPE_MIN:
            continue
        if key in first:
            data = b.setdefault("data", {})
            data["orig_kind"] = b["kind"]
            data["refs"] = [first[key][0]]
            data["where"] = "above" if first[key][1] == where else first[key][1]
            data["short"] = _short(key)
            b["kind"] = "ref"
        else:
            first[key] = (b["atom"], where)


def _has_visual(blocks) -> bool:
    return any(b["kind"] == "visual" for b in _walk_blocks(blocks))


def shape(ptr: str) -> str:
    """Pointer with every list index replaced by ``*``."""
    return "/".join("*" if s.isdigit() else s for s in ptr.split("/"))


def _place(where: str) -> str:
    last = where.split(" › ")[-1]
    m = re.match(r"\s*(\d+(?:\.\d+)*)\b", last)
    return m.group(1) if m else _short(last, 28)


def _prune_val(v, drop):
    if _is_block(v):
        return _prune(v, drop)
    if isinstance(v, list):
        return [y for y in (_prune_val(x, drop) for x in v) if y is not None]
    if isinstance(v, dict):
        return {k: (x if k == "spec" else _prune_val(x, drop)) for k, x in v.items()}
    return v


def _prune(b, drop):
    if id(b) in drop:
        return None
    data = b.get("data")
    if data:
        for k in list(data):
            if k != "spec":
                data[k] = _prune_val(data[k], drop)
        empty = {"record": "facts", "group": "children", "appendix-part": "children"}.get(b["kind"])
        if empty and not data.get(empty):
            return None
        if b["kind"] == "records" and not data.get("rows") and not data.get("hoisted"):
            return None
    return b


def _hoist_appendix(view):
    """Appendix text repeated in several lists becomes one note naming every place it applies."""
    groups = defaultdict(list)          # (shape, text) -> [(block, ids, place, part)]
    for part in view.get("appendix", []):
        for grp in (part.get("data") or {}).get("children", []):
            place = _place((grp.get("data") or {}).get("title") or "")
            for b in _walk_blocks([grp]):
                data = b.get("data") or {}
                if b["kind"] == "hoisted":
                    ids = list(data.get("covers", ()))
                elif b.get("atom") and b["kind"] not in ("code", "ref") and not data.get("also"):
                    ids = [b["atom"]]
                else:
                    continue
                if ids:
                    groups[(shape(ids[0]), norm_key(b.get("text", "")))].append((b, ids, place, part))
    drop, notes = set(), defaultdict(list)
    for (shp, _), units in groups.items():
        ids = [i for _, us, _, _ in units for i in us]
        if len(units) < 2 or len(ids) < HOIST_MIN or len({shape(i) for i in ids}) != 1:
            continue
        places = list(dict.fromkeys(p for _, _, p, _ in units))
        first = units[0][0]
        notes[id(units[0][3])].append(B(None, "hoisted", first.get("text", ""),
                                        label=_rel_label(split_pointer(shp.replace("*", "0"))),
                                        pattern=shp, covers=ids, count=len(ids), of=None, where=places))
        drop.update(id(b) for b, _, _, _ in units)
    if not drop:
        return
    kept = []
    for part in view["appendix"]:
        extra = notes.get(id(part), [])
        part = _prune(part, drop) or B(None, "appendix-part", title=(part.get("data") or {}).get("title"),
                                       children=[], bucket=(part.get("data") or {}).get("bucket"))
        if extra:
            part["data"]["children"].insert(0, B(None, "group", title="Repeated across the course", children=extra))
        if part["data"].get("children"):
            kept.append(part)
    view["appendix"] = kept


def _excluded_counts(contract):
    counts = Counter()
    for rel, val in _flatten(contract):
        if not isinstance(val, str):
            counts["(non-text value)"] += 1
        elif not val.strip():
            counts["(empty text)"] += 1
        else:
            rule = exclusion_rule(rel)
            if rule:
                counts[rule] += 1
    return dict(sorted(counts.items()))


def learner_view(contract: dict, *, course_type: str | None = None) -> dict:
    """F1: build the learner view of a contract (the contract itself is never modified)."""
    if not isinstance(contract, dict):
        raise TypeError("contract must be a JSON object")
    contract = json.loads(json.dumps(contract))  # private copy; builders never mutate input
    meta = contract.get("meta") if isinstance(contract.get("meta"), dict) else {}
    ctype = course_type or (meta.get("course_type") if isinstance(meta.get("course_type"), str) else "") or "general"
    bld = _Builder(contract)
    front = bld.front()
    units = [bld.unit(u, ui) for ui, u in enumerate(contract.get("units") if isinstance(contract.get("units"), list) else []) if isinstance(u, dict)]
    inline = contract.get("unit0")
    if isinstance(inline, dict) and isinstance(inline.get("topics"), list) and inline["topics"]:
        raw_title = inline.get("unit_title")
        unit = {"id": "unit-0-foundations", "number": "0", "number_atom": None,
                "title": raw_title if isinstance(raw_title, str) and raw_title.strip() else "Unit 0 · Foundations",
                "title_atom": pointer(("unit0", "unit_title")) if isinstance(inline.get("unit_title"), str) and inline["unit_title"].strip() else None,
                "priority": None, "kind": "unit", "ptr": pointer(("unit0",)), "blocks": [], "end": []}
        for key, value in inline.items():
            if key not in {"topics", "unit_title", "unit_id", "course_id", "schema", "schema_version"}:
                unit["blocks"].extend(bld.field(key, value, ("unit0", key)))
        unit["sections"] = [bld.section(topic, ("unit0", "topics", i), unit["id"], i)
                            for i, topic in enumerate(inline["topics"]) if isinstance(topic, dict)]
        units.insert(0, unit)
    back = bld.back(_HANDLED | {"unit0"} if isinstance(inline, dict) and isinstance(inline.get("topics"), list) and inline["topics"] else _HANDLED)
    glossary = bld.glossary()
    view = {
        "meta": {"title": meta.get("course_name") if isinstance(meta.get("course_name"), str) else "Study guide",
                 "course_type": ctype,
                 "language": meta.get("language") if isinstance(meta.get("language"), str) else "en",
                 "course_code": meta.get("course_code") if isinstance(meta.get("course_code"), str) else None},
        "front": front, "units": units, "back": back, "glossary": glossary,
        "appendix": bld.appendix(),
        "excluded": _excluded_counts(contract),
        "excluded_reasons": dict(EXCLUDED_FIELDS, **{
            "(non-text value)": "Numbers, booleans and null (diagram data, answer index, flags); used by the renderer, not text.",
            "(empty text)": "Empty or whitespace-only strings."}),
    }
    _assign_ids(view)
    _hoist_appendix(view)
    _dedupe(view)
    view["meta"]["visuals_missing"] = [
        {"id": s["id"], "number": s["number"], "title": s["title"]}
        for u in units for s in u["sections"] if not _has_visual(s["blocks"])]
    view["meta"]["stale_fixed"] = [b["atom"] for b in iter_blocks(view)
                                   if b.get("atom") and (b.get("data") or {}).get("stale_fix")]
    view["meta"]["atoms"] = len(atoms(view))
    return view
