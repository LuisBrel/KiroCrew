"""Lint a Unit 0 document, or all unit0-*.json files in a setup directory.

Course factory checks opt in with a `unit0: {"topics": [...]}` block in the
study package or by passing `unit0_path` to run_gates or scorecard. The
standalone CLI checks any Unit 0 file it is given, including legacy files.
"""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree

TIERS = ("everyday", "academic", "domain")
FORWARD_JARGON = re.compile(
    r"\b(?:field\s+(?:axioms?|properties)|(?:real|university(?:-level)?)\s+analysis|taylor\s+series|bounds[-\s]+checking|bytecode|"
    r"cpython\s+vm|pyodide|three[-\s]+valued\s+logic|schwas?|pro[-\s]+drop|hypervisors?)\b",
    re.I,
)
INLINE = re.compile(r"(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$(?!\$)|"
                    r"\\\([^\n]*?\\\)|(?P<ticks>`+)[^`\n]+(?P=ticks)(?!`)")
SENTENCE_END = re.compile(r"""[.!?](?:['"”’)]*)(?=\s|$)|\n\s*\n""")
WORDS = re.compile(r"\b[^\W_]+\b")
SQL_TYPING = re.compile(
    r"\b(?:(?:not|never|isn't|aren't)\s+(?:a\s+)?|unlike\s+(?:a\s+)?)?"
    r"(?:strongly|statically|rigidly)[- ]typed\b", re.I
)
SQL_SCOPE = re.compile(r"\b(?:strict\s+tables?|type affinity|dynamically typed|dynamic typing)\b", re.I)
V2 = re.compile(r"\b(?:V2|verb[- ]second|(?:finite\s+)?verb\s+(?:always\s+)?"
                r"(?:goes|comes|is|stands|appears)\s+(?:in\s+)?(?:the\s+)?(?:second|position two))\b", re.I)
V2_SCOPE = re.compile(r"\b(?:declaratives?|main clauses? (?:of|in) statements?)\b", re.I)
PORT = re.compile(r"\blisten(?:ing|s)?\s+on\s+(?:a\s+|the\s+)?port\b", re.I)
PORT_SCOPE = re.compile(r"\b(?:workers?|serverless|functions?|batch jobs?)\b", re.I)
PORT_DISTINCTION = re.compile(r"\b(?:unlike|while|whereas|but|without|instead|may not|need not|"
                              r"(?:do|does) not|(?:don't|doesn't)|offered by a platform)\b", re.I)
HTTP_SCOPE = re.compile(r"\b(?:web (?:apps?|services?|servers?)|HTTP (?:services?|servers?|endpoints?)|"
                        r"API servers?)\b", re.I)


def _items(value):
    return value if isinstance(value, list) else [value] if value is not None else []


def _text_leaves(value):
    if isinstance(value, str) and value.strip():
        yield value.strip()
    elif isinstance(value, dict):
        for key, child in value.items():
            if key not in {"id", "type", "tier", "difficulty", "stage"}:
                yield from _text_leaves(child)
    elif isinstance(value, list):
        for item in value:
            yield from _text_leaves(item)


def _opening(text: str) -> str:
    # Mask punctuation inside inline notation so it cannot give an early sentence break.
    masked = INLINE.sub(lambda match: "x" * len(match[0]), text)
    ends = list(SENTENCE_END.finditer(masked))
    return text[:ends[1].end()] if len(ends) >= 2 else text


def _grams(value):
    words = WORDS.findall(" ".join(_text_leaves(value)).casefold())
    return set(zip(words, words[1:], words[2:], words[3:]))


def _is_svg(markup) -> bool:
    if not isinstance(markup, str) or re.search(r"<!\s*(?:DOCTYPE|ENTITY)|<\?", markup, re.I):
        return False
    try:
        root = ElementTree.fromstring(markup)
    except (ElementTree.ParseError, ValueError):
        return False
    if root.tag not in {"svg", "{http://www.w3.org/2000/svg}svg"}:
        return False
    drawable = False
    for node in root.iter():
        tag = node.tag.rsplit("}", 1)[-1].lower()
        if tag in {"script", "foreignobject", "iframe", "image", "use", "a", "set", "embed", "object",
                   "video", "audio", "link", "style"} or tag.startswith("animate"):
            return False
        for name, value in node.attrib.items():
            attr = name.rsplit("}", 1)[-1].lower()
            if attr.startswith("on") or attr in {"href", "src"} or re.search(r"(?i)url\((?!\s*#)", value):
                return False
        drawable |= tag in {"path", "line", "polyline", "polygon", "rect", "circle", "ellipse", "text"}
    return drawable


def _has_visual(topic) -> bool:
    from tools.guide_html import svg

    for visual in [*_items(topic.get("visuals")), *_items(topic.get("diagrams")), *_items(topic.get("visual_spec"))]:
        if isinstance(visual, dict) and not visual.get("kind"):
            visual = visual.get("svg")
        if isinstance(visual, dict):
            try:
                if re.match(r"\s*<svg\b", svg.render(visual)):
                    return True
            except svg.UnsupportedVisual:
                continue
        elif _is_svg(visual):
            return True
    return False


def _factual_fixes(topic, course):
    context = f"{course} {topic.get('title', '')}".lower()
    for field in ("plain_english_hook", "summary", "intuitive_explanation", "learning_objectives",
                  "key_points", "considerations",
                  "definitions", "formulas", "procedure", "how_to_guides", "recognition_signals",
                  "tiered_examples", "worked_examples", "notes", "deep_formal_note"):
        for text in _text_leaves(topic.get(field)):
            for claim in SENTENCE_END.split(text):
                if "sql" in context or re.search(r"\bSQLite\b", claim, re.I):
                    typing = SQL_TYPING.search(claim)
                    if (typing and not re.match(r"(?:not|never|isn't|aren't|unlike)\b", typing[0], re.I)
                            and not SQL_SCOPE.search(text) and not re.search(r"\b(?:postgresql|postgres)\b", claim, re.I)):
                        yield field, "qualify SQLite typing with its default type affinity and the STRICT table exception"
                if ("german" in context or re.search(r"\bGerman\b", claim, re.I)) and V2.search(claim):
                    if not V2_SCOPE.search(text):
                        yield field, "scope German V2 to declarative main clauses"
                if ("cloud" in context or re.search(r"\b(?:cloud|workloads?)\b", claim, re.I)) and PORT.search(claim):
                    scoped = PORT_SCOPE.search(text) and PORT_DISTINCTION.search(text)
                    if not scoped and not HTTP_SCOPE.search(claim):
                        yield field, "scope port listening to HTTP services and distinguish worker or serverless workloads"


def _lint(document, source: str) -> list[str]:
    fixes = []

    def fix(code, where, action):
        fixes.append(f"FIX {code} {source}{where} -> {action}")

    topics = document.get("topics") if isinstance(document, dict) else None
    if not isinstance(topics, list) or not topics:
        fix("SCH01", "", "provide a non-empty topics array")
        return fixes
    positions = {}
    for index, topic in enumerate(topics):
        tid = topic.get("id") if isinstance(topic, dict) else None
        if not isinstance(tid, str) or not tid.strip() or tid in positions:
            fix("SCH01", f".topics[{index}]", "give the topic a unique non-empty id")
        else:
            positions[tid] = index

    examples = []
    for index, topic in enumerate(topics):
        if not isinstance(topic, dict):
            continue
        loc = f".topics[{index}] ({topic.get('id') or '?'})"
        hook = topic.get("plain_english_hook")
        field = "plain_english_hook" if isinstance(hook, str) and hook.strip() else "summary"
        text = topic.get(field)
        if not isinstance(text, str) or not WORDS.search(INLINE.sub("", text)):
            fix("SCH01", loc, "write a plain_english_hook or a clear summary")
        intuition = topic.get("intuitive_explanation")
        if not isinstance(intuition, str) or not intuition.strip():
            fix("SCH01", loc, "add intuitive_explanation")
        requirements = {
            "worked_examples": (("steps", "solution"),),
            "watch_out": (("mistake",), ("fix",)),
            "exercises": (("prompt", "question", "problem"), ("answer", "solution")),
        }
        for required, groups in requirements.items():
            value = topic.get(required)
            if not isinstance(value, list) or not value or any(
                not isinstance(item, dict) or any(
                    not any(any(_text_leaves(item.get(key))) for key in group) for group in groups
                ) for item in value
            ):
                fix("SCH01", loc, f"add substantive {required} entries")
        tiers = topic.get("tiered_examples")
        tiers = tiers if isinstance(tiers, dict) else {}
        missing = [tier for tier in TIERS if not any(
            any(_text_leaves({k: v for k, v in example.items() if k not in {"title", "label"}}
                             if isinstance(example, dict) else example))
            for example in _items(tiers.get(tier)))]
        if missing:
            fix("EXM01", loc, f"add tiered_examples for {', '.join(missing)}")
        for tier in TIERS:
            for example in _items(tiers.get(tier)):
                if grams := _grams(example):
                    examples.append((index, loc, tier, grams))

        audience = str(
            topic.get("audience_tier")
            or document.get("audience_tier")
            or ("b2_ready" if "german-c1" in source.lower() else (topic.get("stage") or document.get("stage") or "true_zero"))
        ).strip().lower().replace("-", "_")
        is_beginner = audience in {"true_zero", "beginner"} or str(topic.get("layer") or "").upper() == "L0"
        if is_beginner:
            opening = _opening(" ".join(t.strip() for t in (text, intuition) if isinstance(t, str) and t.strip()))
            jargon = sorted({match[0].lower() for match in FORWARD_JARGON.finditer(opening)})
            if jargon:
                fix("JRG01", loc, f"move forward jargon out of the opening: {', '.join(jargon)}")
            tokens = len(list(INLINE.finditer(opening)))
            if tokens > 2:
                fix("JRG02", loc, f"reduce inline LaTeX or code in the first two sentences ({tokens}; max 2)")

        prereqs = topic.get("prereq_ids", [])
        if not isinstance(prereqs, list):
            fix("DAG01", loc, "provide prereq_ids as a list of topic ids")
        else:
            for prereq in prereqs:
                if not isinstance(prereq, str) or prereq not in positions:
                    fix("DAG01", loc, f"replace unknown prerequisite {prereq!r} with an existing topic id")
                elif positions[prereq] >= index:
                    fix("DAG02", loc, f"move prerequisite {prereq} earlier or remove the dependency")
        if not _has_visual(topic):
            fix("VIS01", loc, "add a valid SVG diagram or a drawable visual_spec")
        for field, action in dict.fromkeys(_factual_fixes(topic, document.get("course_id") or source)):
            fix("FAC01", loc, f"in {field}, {action}")

    flagged = set()
    for (a, loc_a, tier_a, grams_a), (b, loc_b, tier_b, grams_b) in combinations(examples, 2):
        key = (a, tier_a, b, tier_b)
        if a != b and key not in flagged:
            similarity = len(grams_a & grams_b) / len(grams_a | grams_b)
            if similarity >= 0.65:
                fix("EXM02", loc_b, f"rewrite the {tier_b} example ({similarity:.0%} 4-gram similarity to "
                    f"the {tier_a} example in {loc_a.lstrip('.')})")
                flagged.add(key)
    return fixes


def lint_unit0_file(path) -> list[str]:
    """Return printable FIX lines for one file, including read and JSON errors."""
    path = Path(path)
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"FIX SCH01 {path.name} -> provide readable Unit 0 JSON ({type(exc).__name__})"]
    return gate_pedagogy(document, source=path.name)


def gate_pedagogy(contract=None, *, source="study_package.json", unit0_path=None) -> list[str]:
    """Lint a Unit 0 document, a course's inline Unit 0 block, or an explicit file."""
    if unit0_path is not None:
        return lint_unit0_file(unit0_path)
    if isinstance(contract, (str, Path)):
        return lint_unit0_file(contract)
    if isinstance(contract, dict) and "unit0" in contract:
        unit0 = contract["unit0"]
        if isinstance(unit0, dict) and "course_id" not in unit0:
            meta = contract.get("meta")
            if isinstance(meta, dict):
                unit0 = {**unit0, "course_id": meta.get("course_id") or meta.get("slug")}
        return _lint(unit0, f"{source}.unit0")
    return _lint(contract, source)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Unit 0 JSON file or setup directory")
    path = parser.parse_args(argv).path
    files = sorted(path.glob("unit0-*.json")) if path.is_dir() else [path]
    fixes = [fix for file in files for fix in lint_unit0_file(file)]
    if not files:
        fixes = ["FIX SCH01 setup -> provide at least one unit0-*.json file"]
    if fixes:
        print("\n".join(fixes))
    print(f"PEDAGOGY {'FAILED' if fixes else 'OK'} ({len(files)} files, {len(fixes)} fixes)")
    return int(bool(fixes))


if __name__ == "__main__":
    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    raise SystemExit(main())
