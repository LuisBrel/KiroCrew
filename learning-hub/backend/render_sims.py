"""Server-side validation & inert host rendering for ``lh-sim`` interactive simulators.

Validates strictly against a fixed allowlist of built-in offline DOM/SVG engines
with hard bounds and emits an inert ``<section class="lh-sim-host" data-sim-spec="...">``
host element (zero ``<script>`` tags, zero arbitrary formula strings).
"""
from __future__ import annotations

import html
import json
import math
import re

SIM_LANG = "lh-sim"
MAX_SIMS = 1
MAX_SIM_JSON = 12000
SIM_IDS = (
    "bayes-explorer",
    "conv2d-stepper",
    "series-ratio-plot",
    "sql-join-explorer",
    "function-shift-explorer",
    "scope-frame-stepper",
)
_SERIES_PRESETS = ("geometric", "harmonic", "p_series", "alternating", "factorial_ratio")
_JOIN_TYPES = ("INNER", "LEFT", "RIGHT", "FULL", "CROSS")
_FUNC_PRESETS = ("quadratic", "linear", "sqrt_shift")
_FRAME_SCOPES = ("local", "enclosing", "global", "class", "instance")


def _num(v, lo: float, hi: float) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    if v < lo or v > hi:
        return None
    return float(v)


def _str(v, limit: int, *, allow_empty: bool = False) -> str | None:
    if not isinstance(v, str):
        return "" if allow_empty and v is None else None
    s = v.strip()
    if not s and not allow_empty:
        return None
    if len(s) > limit:
        return None
    return s


def _unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def _validate_matrix(mat, min_n: int, max_n: int, lo: float, hi: float) -> list[list[float]] | None:
    if not isinstance(mat, list) or not (min_n <= len(mat) <= max_n):
        return None
    width = None
    out = []
    for row in mat:
        if not isinstance(row, list) or not (min_n <= len(row) <= max_n):
            return None
        if width is None:
            width = len(row)
        elif len(row) != width:
            return None
        clean_row = []
        for cell in row:
            val = _num(cell, lo, hi)
            if val is None:
                return None
            clean_row.append(val)
        out.append(clean_row)
    return out


def _validate_rows(rows) -> list[dict] | None:
    if not isinstance(rows, list) or not (1 <= len(rows) <= 6):
        return None
    out = []
    for r in rows:
        if not isinstance(r, dict) or not (1 <= len(r) <= 4):
            return None
        clean = {}
        for k, v in r.items():
            ks = _str(k, 24)
            if not ks:
                return None
            if isinstance(v, bool) or v is None:
                clean[ks] = None if v is None else str(v)
            elif isinstance(v, (int, float)) and math.isfinite(v):
                clean[ks] = v
            else:
                vs = _str(str(v), 24, allow_empty=True)
                if vs is None:
                    return None
                clean[ks] = vs
        out.append(clean)
    return out


def _validate_frames(frames) -> list[dict] | None:
    if not isinstance(frames, list) or not (1 <= len(frames) <= 8):
        return None
    out = []
    for f in frames:
        if not isinstance(f, dict) or set(f) - {"label", "scope", "vars", "note"}:
            return None
        label = _str(f.get("label"), 48)
        scope = str(f.get("scope", "local")).strip().lower()
        if not label or scope not in _FRAME_SCOPES:
            return None
        raw_vars = f.get("vars", {})
        if not isinstance(raw_vars, dict) or len(raw_vars) > 6:
            return None
        clean_vars = {}
        for vk, vv in raw_vars.items():
            ks = _str(vk, 24)
            if not ks:
                return None
            if vv is None or isinstance(vv, bool):
                clean_vars[ks] = "None" if vv is None else str(vv)
            elif isinstance(vv, (int, float)) and math.isfinite(vv):
                clean_vars[ks] = vv
            else:
                vs = _str(str(vv), 48, allow_empty=True)
                if vs is None:
                    return None
                clean_vars[ks] = vs
        note = _str(f.get("note", ""), 180, allow_empty=True)
        if note is None:
            return None
        row = {"label": label, "scope": scope, "vars": clean_vars}
        if note:
            row["note"] = note
        out.append(row)
    return out


def _normalize_sim_raw(raw: dict) -> dict | None:
    """Normalize harmless LLM alias keys for allowlisted simulators while keeping strict bounds."""
    allowed_aliases = {
        "version", "sim_id", "kind", "type", "id", "title", "caption", "description",
        "worksheet_seed", "params",
        # Flat/SQL alias keys seen in live tutor replies
        "left", "right", "left_rows", "right_rows", "join_type", "join_key",
        "left_key", "right_key", "modes", "filter", "threshold",
        "preset", "r", "p", "n_terms", "prior", "sensitivity",
        "false_positive_rate", "population", "input", "kernel", "stride", "padding",
        "a", "h", "frames", "steps", "code",
    }
    if set(raw) - allowed_aliases:
        return None
    norm = dict(raw)
    if "version" not in norm:
        norm["version"] = 1
    if "sim_id" not in norm:
        for k in ("kind", "type", "id"):
            if k in norm and isinstance(norm[k], str) and norm[k] in SIM_IDS:
                norm["sim_id"] = norm.pop(k)
                break
    for k in ("kind", "type", "id"):
        norm.pop(k, None)
    if "caption" not in norm and isinstance(norm.get("description"), str):
        norm["caption"] = norm.pop("description")[:220]
    else:
        norm.pop("description", None)

    sim_id = norm.get("sim_id")
    if sim_id not in SIM_IDS:
        return None
    params = dict(norm["params"]) if isinstance(norm.get("params"), dict) else {}

    if sim_id == "sql-join-explorer":
        left = norm.pop("left", None)
        right = norm.pop("right", None)
        if "left_rows" not in params:
            if isinstance(left, dict) and isinstance(left.get("rows"), list):
                params["left_rows"] = left["rows"]
            elif isinstance(left, list):
                params["left_rows"] = left
            elif "left_rows" in norm:
                params["left_rows"] = norm.pop("left_rows")
        if "right_rows" not in params:
            if isinstance(right, dict) and isinstance(right.get("rows"), list):
                params["right_rows"] = right["rows"]
            elif isinstance(right, list):
                params["right_rows"] = right
            elif "right_rows" in norm:
                params["right_rows"] = norm.pop("right_rows")
        jk = norm.pop("join_key", None)
        if isinstance(jk, dict):
            if "left_key" not in params and isinstance(jk.get("left"), str):
                params["left_key"] = jk["left"]
            if "right_key" not in params and isinstance(jk.get("right"), str):
                params["right_key"] = jk["right"]
        for k in ("left_key", "right_key", "join_type"):
            if k in norm and k not in params:
                params[k] = norm.pop(k)
        modes = norm.pop("modes", None)
        if "join_type" not in params and isinstance(modes, list) and modes:
            params["join_type"] = str(modes[0]).upper()
        norm.pop("filter", None)
    else:
        for k in ("preset", "r", "p", "n_terms", "prior", "sensitivity",
                  "false_positive_rate", "population", "input", "kernel",
                  "stride", "padding", "a", "h", "frames", "code"):
            if k in norm and k not in params:
                params[k] = norm.pop(k)
        if "steps" in norm and "frames" not in params and isinstance(norm["steps"], list):
            params["frames"] = norm.pop("steps")

    # Clean up remaining SQL aliases for non-SQL sims or leftover metadata
    for k in ("left", "right", "left_rows", "right_rows", "join_type", "join_key",
              "left_key", "right_key", "modes", "filter", "threshold",
              "frames", "steps", "code"):
        norm.pop(k, None)
    norm["params"] = params
    if not isinstance(norm.get("title"), str) or len(norm["title"].strip()) < 3:
        norm["title"] = sim_id.replace("-", " ").title()
    return norm


def parse_sim(body: str) -> dict | None:
    """Validate one ``lh-sim`` JSON body or return None."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_SIM_JSON:
        return None
    text = body.strip()
    try:
        raw = json.loads(text, object_pairs_hook=_unique_pairs)
    except (ValueError, TypeError):
        # Recover a single missing trailing brace produced by deeply nested LLM JSON
        if text.startswith("{") and text.count("{") - text.count("}") == 1:
            try:
                raw = json.loads(text + "}", object_pairs_hook=_unique_pairs)
            except (ValueError, TypeError):
                return None
        else:
            return None
    if not isinstance(raw, dict):
        return None
    raw = _normalize_sim_raw(raw)
    if not isinstance(raw, dict):
        return None
    if set(raw) - {"version", "sim_id", "title", "caption", "worksheet_seed", "params"}:
        return None
    if raw.get("version") != 1:
        return None
    sim_id = raw.get("sim_id")
    if sim_id not in SIM_IDS:
        return None
    title = _str(raw.get("title"), 96)
    if not title or len(title) < 3:
        return None
    caption = _str(raw.get("caption"), 220, allow_empty=True)
    if caption is None:
        return None
    params = raw.get("params")
    if not isinstance(params, dict):
        return None

    clean_params = {}
    if sim_id == "bayes-explorer":
        prior = _num(params.get("prior", 0.01), 0.0001, 0.9999)
        sens = _num(params.get("sensitivity", 0.9), 0.01, 1.0)
        fpr = _num(params.get("false_positive_rate", 0.1), 0.0001, 0.99)
        pop = params.get("population", 1000)
        if prior is None or sens is None or fpr is None or type(pop) is not int or not (100 <= pop <= 100000):
            return None
        clean_params = {"prior": prior, "sensitivity": sens, "false_positive_rate": fpr, "population": pop}

    elif sim_id == "conv2d-stepper":
        inp = _validate_matrix(params.get("input"), 3, 7, -255, 255)
        ker = _validate_matrix(params.get("kernel"), 2, 3, -10, 10)
        stride = params.get("stride", 1)
        pad = params.get("padding", 0)
        if inp is None or ker is None or stride not in (1, 2) or pad not in (0, 1):
            return None
        clean_params = {"input": inp, "kernel": ker, "stride": stride, "padding": pad}

    elif sim_id == "series-ratio-plot":
        preset = params.get("preset", "geometric")
        r = _num(params.get("r", 0.5), -1.95, 1.95)
        p = _num(params.get("p", 2.0), 0.25, 4.0)
        n_terms = params.get("n_terms", 16)
        if preset not in _SERIES_PRESETS or r is None or p is None or type(n_terms) is not int or not (5 <= n_terms <= 40):
            return None
        clean_params = {"preset": preset, "r": r, "p": p, "n_terms": n_terms}

    elif sim_id == "sql-join-explorer":
        jtype = str(params.get("join_type", "INNER")).upper()
        left_rows = _validate_rows(params.get("left_rows"))
        right_rows = _validate_rows(params.get("right_rows"))
        lkey = _str(params.get("left_key", "id"), 24)
        rkey = _str(params.get("right_key", "id"), 24)
        if jtype not in _JOIN_TYPES or left_rows is None or right_rows is None or not lkey or not rkey:
            return None
        clean_params = {"join_type": jtype, "left_rows": left_rows, "right_rows": right_rows,
                        "left_key": lkey, "right_key": rkey}

    elif sim_id == "function-shift-explorer":
        preset = params.get("preset", "quadratic")
        a = _num(params.get("a", 1.0), -4.0, 4.0)
        h_val = _num(params.get("h", 1.5), -3.0, 3.0)
        if preset not in _FUNC_PRESETS or a is None or h_val is None:
            return None
        clean_params = {"preset": preset, "a": a, "h": h_val}

    elif sim_id == "scope-frame-stepper":
        frames = _validate_frames(params.get("frames"))
        code = _str(params.get("code", ""), 600, allow_empty=True)
        if frames is None or code is None:
            return None
        clean_params = {"frames": frames}
        if code:
            clean_params["code"] = code

    spec = {"version": 1, "sim_id": sim_id, "title": title, "params": clean_params}
    if caption:
        spec["caption"] = caption
    if "worksheet_seed" in raw:
        ws = raw["worksheet_seed"]
        if not isinstance(ws, dict) or set(ws) - {"language", "code"}:
            return None
        lang = ws.get("language")
        code = _str(ws.get("code"), 2000)
        if lang not in ("python", "sql") or not code:
            return None
        spec["worksheet_seed"] = {"language": lang, "code": code}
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


def sim_html(body: str) -> str:
    """Render a validated ``lh-sim`` spec as an inert host or an escaped error box."""
    spec = parse_sim(body)
    if spec is None:
        return (
            '<section class="lh-sim lh-sim-error" data-part="sim-error">'
            '<p class="lh-truncated" role="note">Interactive simulator block could not be shown.</p>'
            f'<pre class="md-code" data-lang="lh-sim"><code>{html.escape(str(body or ""), quote=False)}</code></pre>'
            '</section>'
        )
    encoded = _safe_json_attr(spec)
    title = html.escape(spec["title"], quote=False)
    return (
        f'<section class="lh-sim lh-sim-host" data-part="sim-host" data-sim-spec="{encoded}">'
        f'<p class="lh-sim-fallback">{title}</p>'
        '</section>'
    )
