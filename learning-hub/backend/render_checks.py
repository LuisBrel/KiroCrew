"""Server-side validation & inert host rendering for ``lh-check`` inline checks.

Emits an HTML-escaped ``data-check-spec`` JSON attribute on a ``<section>``
host (zero ``<script>`` tags and zero ``<input type="text">`` in server markup)
so it satisfies ``render_bridge.safe_fragment`` and ``render-client.mjs``.
"""
from __future__ import annotations

import hashlib
import html
import json
import re

CHECK_LANG = "lh-check"
MAX_CHECKS = 2
MAX_CHECK_JSON = 4096
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$")
_KINDS = ("mcq", "numeric", "cloze")
_INVISIBLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")
_BLANK_RE = re.compile(r"\{\{blank\}\}")
_UNDERSCORE_BLANK_RE = re.compile(r"(?<!_)_{3,4}(?!_)")
_JSON_STRING = re.compile(r'"(?:[^"\\]|\\[\s\S])*"')
_BAD_JSON_ESCAPE = re.compile(r"""(?<!\\)\\(?!['"\\/bfnrtu])""")
_CHOICE_FIELDS = ("options", "choices")
_ANSWER_FIELDS = ("correct_index", "correctIndex", "answer_index", "answer", "correct")
_NUMERIC_ANSWERS = ("expected", "answer", "value")
_CLOZE_ANSWERS = ("blanks", "answer", "expected")
_KIND_ALIASES = {
    "multiple_choice": "mcq",
    "blank": "cloze",
    "fill": "cloze",
    "fill_in_blank": "cloze",
    "fill-in-the-blank": "cloze",
}


def _clean(value, limit: int, *, allow_empty: bool = False) -> str | None:
    if not isinstance(value, str):
        return "" if allow_empty and value is None else None
    text = _INVISIBLE.sub("", value).strip()
    if not text and not allow_empty:
        return None
    if len(text) > limit:
        return None
    return text


def _unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def _has_blank(value) -> bool:
    return isinstance(value, str) and bool(_BLANK_RE.search(value) or _UNDERSCORE_BLANK_RE.search(value))


def _normalize_check_raw(raw: dict) -> dict | None:
    """Normalize harmless LLM schema aliases while preserving strict grading invariants."""
    alias_keys = {
        "version", "id", "kind", "type", "course_id", "unit_id", "concept_tag",
        "prompt", "question", "text", "sentence", "hint", "mcq", "numeric", "cloze", "feedback",
        *_CHOICE_FIELDS, *_ANSWER_FIELDS,
        "expected", "value", "tolerance", "unit", "template", "blanks", "case_sensitive",
        "explanation",
    }
    if set(raw) - alias_keys:
        return None
    norm = dict(raw)
    if "version" not in norm:
        norm["version"] = 1
    for pk in ("question", "text", "sentence"):
        val = norm.pop(pk, None)
        if "prompt" not in norm and isinstance(val, str) and val.strip():
            norm["prompt"] = val
    check_type = norm.pop("type", None)
    if "kind" not in norm:
        if isinstance(check_type, str):
            norm["kind"] = check_type
        elif "mcq" in norm or (any(k in norm for k in _CHOICE_FIELDS) and any(k in norm for k in _ANSWER_FIELDS)):
            norm["kind"] = "mcq"
        elif "numeric" in norm:
            norm["kind"] = "numeric"
        elif "cloze" in norm or (
            any(k in norm for k in _CLOZE_ANSWERS)
            and any(_has_blank(norm.get(k)) for k in ("template", "prompt"))
        ):
            norm["kind"] = "cloze"
        elif "expected" in norm or "value" in norm:
            norm["kind"] = "numeric"

    kind = norm.get("kind")
    if not isinstance(kind, str):
        return None
    kind = norm["kind"] = _KIND_ALIASES.get(kind, kind)
    prompt = norm.get("prompt")
    seed = prompt
    if kind == "mcq" and "mcq" not in norm and any(k in norm for k in _CHOICE_FIELDS):
        options = next(norm[k] for k in _CHOICE_FIELDS if k in norm)
        idx = next((norm[k] for k in _ANSWER_FIELDS if k in norm), None)
        norm["mcq"] = {"options": options, "correct_index": idx}
    elif kind == "numeric":
        numeric = norm.get("numeric", {})
        if not isinstance(numeric, dict):
            return None
        numeric = dict(numeric)
        for field in _NUMERIC_ANSWERS:
            if field in numeric:
                numeric.setdefault("expected", numeric[field])
            elif field in norm:
                numeric.setdefault("expected", norm[field])
        for field in ("answer", "value"):
            numeric.pop(field, None)
        numeric.setdefault("tolerance", norm.get("tolerance", 0.05))
        if "unit" in norm:
            numeric.setdefault("unit", norm["unit"])
        norm["numeric"] = numeric
    elif kind == "cloze":
        cloze = norm.get("cloze", {})
        if not isinstance(cloze, dict):
            return None
        cloze = dict(cloze)
        if "template" in norm:
            cloze.setdefault("template", norm["template"])
        else:
            for candidate in (prompt, raw.get("question")):
                if _has_blank(candidate):
                    cloze.setdefault("template", candidate)
                    break
        template = cloze.get("template")
        if isinstance(template, str) and not _BLANK_RE.search(template):
            cloze["template"] = _UNDERSCORE_BLANK_RE.sub("{{blank}}", template)
        for field in _CLOZE_ANSWERS:
            if field in cloze:
                cloze.setdefault("blanks", cloze[field])
            elif field in norm:
                cloze.setdefault("blanks", norm[field])
        for field in ("answer", "expected"):
            cloze.pop(field, None)
        blanks = cloze.get("blanks")
        if isinstance(blanks, str):
            blanks = [blanks]
        if isinstance(blanks, list):
            cloze["blanks"] = [{"accepted": [blank]} if isinstance(blank, str) else blank for blank in blanks]
        if "case_sensitive" in norm:
            cloze.setdefault("case_sensitive", norm["case_sensitive"])
        if not isinstance(prompt, str) or not prompt.strip() or _UNDERSCORE_BLANK_RE.fullmatch(prompt.strip()):
            norm["prompt"] = "Fill in the blank:"
        norm["cloze"] = cloze
        seed = cloze.get("template")

    if "id" not in norm and isinstance(seed, str) and seed.strip():
        norm["id"] = "chk-" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:10]

    exp = norm.pop("explanation", None)
    if "feedback" not in norm and isinstance(exp, str) and exp.strip():
        msg = exp.strip()[:320]
        norm["feedback"] = {"correct": msg, "incorrect": msg}
    elif "feedback" not in norm and kind in _KINDS:
        # Synthesize minimal static feedback only when valid graded options/blanks exist
        norm["feedback"] = {"correct": "Correct!", "incorrect": "Not quite — check the core rule and try again."}
    elif isinstance(norm.get("feedback"), dict):
        fb = dict(norm["feedback"])
        if not fb.get("correct") and isinstance(exp, str) and exp.strip():
            fb["correct"] = exp.strip()[:320]
        if not fb.get("incorrect") and isinstance(exp, str) and exp.strip():
            fb["incorrect"] = exp.strip()[:320]
        norm["feedback"] = fb

    # Clean up remaining alias keys if not consumed above
    for k in (*_CHOICE_FIELDS, *_ANSWER_FIELDS, "expected", "value", "tolerance", "unit", "template", "blanks", "case_sensitive"):
        norm.pop(k, None)
    return norm


def parse_check(body: str) -> dict | None:
    """Validate one ``lh-check`` JSON body or return None."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_CHECK_JSON:
        return None
    try:
        raw = json.loads(body, object_pairs_hook=_unique_pairs)
    except json.JSONDecodeError:
        repaired = _JSON_STRING.sub(lambda match: _BAD_JSON_ESCAPE.sub(lambda _: "\\\\", match[0]), body)
        if repaired == body:
            return None
        try:
            raw = json.loads(repaired, object_pairs_hook=_unique_pairs)
        except (ValueError, RecursionError):
            return None
    except (ValueError, RecursionError):
        return None
    if not isinstance(raw, dict):
        return None
    raw = _normalize_check_raw(raw)
    if not isinstance(raw, dict):
        return None
    allowed_top = {"version", "id", "kind", "course_id", "unit_id", "concept_tag",
                   "prompt", "hint", "mcq", "numeric", "cloze", "feedback"}
    if set(raw) - allowed_top:
        return None
    if raw.get("version") != 1:
        return None
    cid = raw.get("id")
    if not isinstance(cid, str) or not SAFE_ID.fullmatch(cid):
        return None
    kind = raw.get("kind")
    if kind not in _KINDS:
        return None
    prompt = _clean(raw.get("prompt"), 500)
    if not prompt or len(prompt) < 4:
        return None
    hint = _clean(raw.get("hint"), 240, allow_empty=True)
    if hint is None:
        return None

    fb_raw = raw.get("feedback")
    if not isinstance(fb_raw, dict) or set(fb_raw) - {"correct", "incorrect", "misconception_label"}:
        return None
    fb_ok = _clean(fb_raw.get("correct"), 320)
    fb_bad = _clean(fb_raw.get("incorrect"), 320)
    fb_label = _clean(fb_raw.get("misconception_label"), 80, allow_empty=True)
    if not fb_ok or not fb_bad or fb_label is None:
        return None

    spec = {
        "version": 1,
        "id": cid,
        "kind": kind,
        "prompt": prompt,
        "feedback": {"correct": fb_ok, "incorrect": fb_bad, **({"misconception_label": fb_label} if fb_label else {})},
    }
    if hint:
        spec["hint"] = hint
    for meta_key in ("course_id", "unit_id", "concept_tag"):
        if meta_key in raw:
            val = _clean(raw[meta_key], 64)
            if not val:
                return None
            spec[meta_key] = val

    if kind == "mcq":
        m = raw.get("mcq")
        if not isinstance(m, dict) or set(m) - {"options", "correct_index"}:
            return None
        opts = m.get("options")
        idx = m.get("correct_index")
        labels = sorted(opts) if isinstance(opts, dict) else None
        if labels is not None:
            opts = [opts[label] for label in labels]
        if not isinstance(opts, list) or not (2 <= len(opts) <= 5):
            return None
        clean_opts = [_clean(o, 180) for o in opts]
        if any(o is None for o in clean_opts):
            return None
        if labels is not None and isinstance(idx, str):
            answer = _clean(idx, 180)
            if answer is None:
                return None
            if re.fullmatch(r"[A-Za-z]", answer) and answer.upper() in labels:
                idx = labels.index(answer.upper())
            elif clean_opts.count(answer) == 1:
                idx = clean_opts.index(answer)
        if type(idx) is not int or not (0 <= idx < len(clean_opts)):
            return None
        spec["mcq"] = {"options": clean_opts, "correct_index": idx}

    elif kind == "numeric":
        n = raw.get("numeric")
        if not isinstance(n, dict) or set(n) - {"expected", "tolerance", "unit"}:
            return None
        exp = n.get("expected")
        tol = n.get("tolerance")
        if type(exp) not in (int, float) or not -1e9 <= exp <= 1e9:
            return None
        if type(tol) not in (int, float) or not 0 <= tol <= 1e6:
            return None
        unit = _clean(n.get("unit"), 24, allow_empty=True)
        if unit is None:
            return None
        spec["numeric"] = {"expected": float(exp), "tolerance": float(tol), **({"unit": unit} if unit else {})}

    elif kind == "cloze":
        c = raw.get("cloze")
        if not isinstance(c, dict) or set(c) - {"template", "case_sensitive", "blanks"}:
            return None
        tpl = _clean(c.get("template"), 400)
        blanks = c.get("blanks")
        cs = c.get("case_sensitive", False)
        if not tpl or len(tpl) < 3 or type(cs) is not bool:
            return None
        if not isinstance(blanks, list) or not (1 <= len(blanks) <= 4):
            return None
        if len(_BLANK_RE.findall(tpl)) != len(blanks):
            return None
        clean_blanks = []
        for b in blanks:
            if not isinstance(b, dict) or set(b) - {"accepted", "placeholder"}:
                return None
            acc = b.get("accepted")
            if not isinstance(acc, list) or not (1 <= len(acc) <= 6):
                return None
            clean_acc = [_clean(a, 64) for a in acc]
            if any(a is None for a in clean_acc):
                return None
            ph = _clean(b.get("placeholder"), 32, allow_empty=True)
            if ph is None:
                return None
            clean_blanks.append({"accepted": clean_acc, **({"placeholder": ph} if ph else {})})
        spec["cloze"] = {"template": tpl, "case_sensitive": cs, "blanks": clean_blanks}

    return spec


def _safe_json_attr(spec: dict) -> str:
    """Encode JSON so string values never trigger HTML/attribute sanitizers (<, >, =, :, (, ))."""
    raw = json.dumps(spec, ensure_ascii=True)
    def _esc(m: re.Match) -> str:
        s = m.group(0)
        for ch, rep in (("<", r"\u003c"), (">", r"\u003e"), ("=", r"\u003d"), (":", r"\u003a"), ("(", r"\u0028"), (")", r"\u0029")):
            s = s.replace(ch, rep)
        return s
    return html.escape(re.sub(r'"(?:\\.|[^"\\])*"', _esc, raw), quote=True)


def check_html(body: str) -> str:
    """Render a validated ``lh-check`` spec as an inert host or a brief error note."""
    spec = parse_check(body)
    if spec is None:
        return (
            '<section class="lh-check lh-check-error" data-part="check-error" data-lh-fallback="true">'
            '<p class="lh-truncated" role="note">Quick check unavailable — ask the tutor to retry.</p>'
            '</section>'
        )
    encoded = _safe_json_attr(spec)
    title = html.escape(spec["prompt"], quote=False)
    return (
        f'<section class="lh-check lh-check-host" data-part="check-host" data-check-spec="{encoded}">'
        f'<p class="lh-check-fallback">{title}</p>'
        '</section>'
    )
