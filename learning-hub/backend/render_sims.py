"""Server-side validation & inert host rendering for ``lh-sim`` interactive simulators.

Validates strictly against a fixed allowlist of built-in offline DOM/SVG engines
with hard bounds and emits an inert ``<section class="lh-sim-host" data-sim-spec="...">``
host element (zero ``<script>`` tags, zero arbitrary formula strings).
"""
from __future__ import annotations

from fractions import Fraction
import html
import json
import keyword
import math
import re

SIM_LANG = "lh-sim"
MAX_SIMS = 2
MAX_SIM_JSON = 12000
SIM_IDS = (
    "sequence-tolerance",
    "absolute-distance-line",
    "bayes-explorer",
    "conv2d-stepper",
    "series-ratio-plot",
    "sql-join-explorer",
    "function-shift-explorer",
    "scope-frame-stepper",
    "german-syntax-builder",
    "spanish-contrast-lab",
    "search-mdp-stepper",
    "cloud-sla-architecture-sim",
    "argument-evidence-mapper",
    "comm-framework-studio",
    "mro-dispatch-stepper",
    "distribution-ci-explorer",
)
_SERIES_PRESETS = ("geometric", "harmonic", "p_series", "alternating", "factorial_ratio")
_CONV_KERNELS = {
    "blur": [[1 / 9] * 3] * 3,
    "edge": [[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]],
    "sharpen": [[0, -1, 0], [-1, 5, -1], [0, -1, 0]],
    "sobel_x": [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]],
}
_CONFIDENCE_ALPHA = {0.90: 0.10, 0.95: 0.05, 0.99: 0.01}
_JOIN_TYPES = ("INNER", "LEFT", "RIGHT", "FULL", "CROSS")
_FUNC_PRESETS = ("quadratic", "linear", "sqrt_shift")
_FRAME_SCOPES = ("local", "enclosing", "global", "class", "instance")
_SPANISH_FOCUS_ALIASES = {
    "preterite_imperfect": "past_aspect",
    "indefinido_imperfecto": "past_aspect",
    "imperfecto_indefinido": "past_aspect",
    "indicative_subjunctive": "mood_subjunctive",
    "indicativo_subjuntivo": "mood_subjunctive",
}
_SEARCH_ALGOS = ("bfs", "dfs", "ucs", "greedy", "astar")
_COMM_FRAMEWORKS = ("scqa", "star", "prep", "pyramid", "nvc")
_COMM_MODEL_ALIASES = {
    "4-ears": "four-ears",
    "4 ears": "four-ears",
    "four ears": "four-ears",
    "pyramid principle": "pyramid",
    "nonviolent communication": "nvc",
}
_HTML_OR_URL = re.compile(r"(?:<|https?://|javascript:|vbscript:|data:)", re.I)
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,31}$")
_TWO_LINE_SIM = re.compile(r"sim_id:[ \t]*([a-z0-9-]{1,64})\r?\nparams:[ \t]*(\{[^\r\n]*\})")
_FLAT_PARAMS = {
    "sequence-tolerance": {"preset", "epsilon", "practice"},
    "absolute-distance-line": {"center", "radius", "relation"},
    "bayes-explorer": {"prior", "sensitivity", "false_positive_rate", "population"},
    "conv2d-stepper": {"input", "kernel", "stride", "padding"},
    "series-ratio-plot": {"preset", "r", "p", "n", "n_terms"},
    "sql-join-explorer": {"left", "right", "left_rows", "right_rows", "join", "join_type",
                          "join_key", "left_key", "right_key", "modes"},
    "function-shift-explorer": {"preset", "a", "h"},
    "scope-frame-stepper": {"frames", "steps", "step", "code"},
    "german-syntax-builder": {"sentence_mode", "connector", "clause", "slots", "case_focus"},
    "spanish-contrast-lab": {"focus", "pair", "scene", "task"},
    "search-mdp-stepper": {"mode", "algorithm", "algo", "step", "grid", "start", "goal",
                           "rows", "cols", "gamma", "step_reward", "terminals"},
    "cloud-sla-architecture-sim": {"preset", "mode", "topology", "tiers", "services", "replicas",
                                   "rps", "node_capacity", "nodes", "unit_cost"},
    "argument-evidence-mapper": {"claim", "evidence", "warrant", "rebuttal", "counterargument", "lenses"},
    "comm-framework-studio": {"preset", "model", "framework", "utterance", "ears", "reframe",
                              "buyer_max", "seller_min", "buyer_batna", "seller_batna", "unit", "anchor"},
    "mro-dispatch-stepper": {"classes", "target_class", "cls", "method_name", "method", "step"},
    "distribution-ci-explorer": {"preset", "mean", "sd", "n", "alpha", "confidence", "ci", "tails", "null_mean"},
}


def _num(v, lo: float, hi: float) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if not lo <= v <= hi:
        return None
    return float(v)


def _str(v, limit: int, *, allow_empty: bool = False, check_safe: bool = True) -> str | None:
    if not isinstance(v, str):
        return "" if allow_empty and v is None else None
    s = v.strip()
    if not s and not allow_empty:
        return None
    if len(s) > limit:
        return None
    if check_safe and s and _HTML_OR_URL.search(s):
        return None
    return s


def _c3_merge(seqs: list[list[str]]) -> list[str] | None:
    """Compute C3 linearization merge; return None if inconsistent (diamond/cycle conflict)."""
    out: list[str] = []
    work = [list(s) for s in seqs if s]
    while work:
        cand = None
        for seq in work:
            head = seq[0]
            if not any(head in other[1:] for other in work):
                cand = head
                break
        if cand is None:
            return None
        out.append(cand)
        work = [[x for x in seq if x != cand] for seq in work]
        work = [seq for seq in work if seq]
    return out


def _python_name(value) -> bool:
    return (isinstance(value, str) and bool(_IDENT_RE.fullmatch(value.strip()))
            and not keyword.iskeyword(value.strip()) and value.strip() != "__debug__")


def _validate_mro_classes(raw_classes) -> list[dict] | None:
    if not isinstance(raw_classes, list) or not (2 <= len(raw_classes) <= 7):
        return None
    clean: list[dict] = []
    by_name: dict[str, dict] = {}
    for cls in raw_classes:
        if not isinstance(cls, dict) or set(cls) - {"name", "bases", "methods"}:
            return None
        name = cls.get("name")
        if not _python_name(name):
            return None
        name = name.strip()
        if name in by_name:
            return None
        bases_raw = cls.get("bases", [])
        if not isinstance(bases_raw, list) or len(bases_raw) > 3:
            return None
        bases: list[str] = []
        for b in bases_raw:
            if not _python_name(b):
                return None
            bn = b.strip()
            if bn == name or bn in bases:
                return None
            bases.append(bn)
        methods_raw = cls.get("methods", [])
        if not isinstance(methods_raw, list) or len(methods_raw) > 6:
            return None
        methods: list[str] = []
        for m in methods_raw:
            if not _python_name(m):
                return None
            methods.append(m.strip())
        row = {"name": name, "bases": bases, "methods": methods}
        clean.append(row)
        by_name[name] = row

    # Validate all base references exist in the class table and check for cycles / C3 consistency.
    for row in clean:
        for b in row["bases"]:
            if b not in by_name:
                return None

    mro_cache: dict[str, list[str]] = {}
    visiting: set[str] = set()

    def _resolve(cname: str) -> list[str] | None:
        if cname in mro_cache:
            return mro_cache[cname]
        if cname in visiting:
            return None
        visiting.add(cname)
        bases = by_name[cname]["bases"]
        if not bases:
            res = [cname]
        else:
            parent_mros = []
            for b in bases:
                pm = _resolve(b)
                if pm is None:
                    visiting.discard(cname)
                    return None
                parent_mros.append(pm)
            merged = _c3_merge(parent_mros + [list(bases)])
            if merged is None:
                visiting.discard(cname)
                return None
            res = [cname] + merged
        visiting.discard(cname)
        mro_cache[cname] = res
        return res

    for row in clean:
        if _resolve(row["name"]) is None:
            return None
    return clean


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
    norm = dict(raw)
    norm.setdefault("version", 1)
    for key in ("id", "sim", "widget", "kind", "type"):
        alias = norm.pop(key, None)
        if alias in SIM_IDS:
            norm.setdefault("sim_id", alias)
    sim_id = norm.get("sim_id")
    if not isinstance(sim_id, str) or sim_id not in SIM_IDS:
        return None

    description = norm.pop("description", None)
    if isinstance(description, str):
        norm.setdefault("caption", description[:220])
    for key in ("predict", "prompt"):
        prompt = norm.pop(key, None)
        if isinstance(prompt, str) and prompt.strip():
            norm.setdefault("predict_prompt", prompt)

    containers = [norm.pop(key) for key in ("params", "state", "config") if key in norm]
    if containers and not isinstance(containers[0], dict):
        return None
    params = dict(containers[0]) if containers else {}
    metadata = {"version", "sim_id", "title", "caption", "worksheet_seed", "predict_prompt"}
    for key in norm.keys() - metadata:
        value = norm.pop(key)
        if key in {"filter", "threshold"}:
            # Older tutor replies included these display hints, which have no controls.
            continue
        if key not in _FLAT_PARAMS[sim_id] and (containers or type(value) not in (str, int, float, bool, type(None))):
            return None
        params.setdefault(key, value)

    if sim_id == "sql-join-explorer":
        for side in ("left", "right"):
            if side in params:
                table = params.pop(side)
                params.setdefault(f"{side}_rows", table.get("rows") if isinstance(table, dict) else table)
        jk = params.pop("join_key", None)
        if isinstance(jk, dict):
            for side in ("left", "right"):
                if side in jk:
                    params.setdefault(f"{side}_key", jk[side])
        if "join" in params:
            params.setdefault("join_type", params.pop("join"))
        modes = params.pop("modes", None)
        if isinstance(modes, list) and modes:
            params.setdefault("join_type", modes[0])
    elif sim_id == "series-ratio-plot" and "n" in params:
        params.setdefault("n_terms", params.pop("n"))
    elif sim_id == "scope-frame-stepper" and "steps" in params:
        params.setdefault("frames", params.pop("steps"))
    elif sim_id == "mro-dispatch-stepper":
        for alias, key in (("cls", "target_class"), ("method", "method_name")):
            if alias in params:
                params.setdefault(key, params.pop(alias))
    elif sim_id == "german-syntax-builder" and "clause" in params:
        clause = _str(params.pop("clause"), 24)
        if clause is None:
            return None
        mode = clause.lower()
        if mode in ("hauptsatz", "nebensatz"):
            params.setdefault("sentence_mode", mode)
        else:
            params.setdefault("sentence_mode", "nebensatz")
            params.setdefault("connector", clause)
    elif sim_id == "spanish-contrast-lab" and "pair" in params:
        params.setdefault("focus", params.pop("pair"))
    elif sim_id == "search-mdp-stepper":
        if "algo" in params:
            params.setdefault("algorithm", params.pop("algo"))
    elif sim_id == "cloud-sla-architecture-sim":
        for alias, key in (("services", "tiers"), ("mode", "topology")):
            if alias in params:
                params.setdefault(key, params.pop(alias))
        if {"rps", "node_capacity", "nodes", "unit_cost"} & params.keys():
            params.setdefault("preset", "scaling")
        if "replicas" in params:
            replicas = params.pop("replicas")
            if str(params.get("preset", "availability")).strip().lower() == "scaling":
                params.setdefault("nodes", replicas)
            else:
                params.setdefault("tiers", [{"name": "API Gateway", "replicas": replicas}])
    elif sim_id == "argument-evidence-mapper" and "counterargument" in params:
        params.setdefault("rebuttal", params.pop("counterargument"))
    elif sim_id == "comm-framework-studio":
        if "model" in params:
            params["framework"] = params.pop("model")
    elif sim_id == "distribution-ci-explorer":
        if "ci" in params:
            params.setdefault("confidence", params.pop("ci"))
        if "confidence" in params:
            confidence = _num(params.pop("confidence"), 0.0, 1.0)
            params.setdefault("alpha", _CONFIDENCE_ALPHA.get(confidence))

    norm["params"] = params
    if not isinstance(norm.get("title"), str) or len(norm["title"].strip()) < 3:
        norm["title"] = sim_id.replace("-", " ").title()
    return norm


def parse_sim(body: str) -> dict | None:
    """Validate one ``lh-sim`` body, including the exact two-line JSON-params shorthand."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_SIM_JSON:
        return None
    text = body.strip()
    try:
        raw = json.loads(text, object_pairs_hook=_unique_pairs)
    except RecursionError:
        return None
    except ValueError:
        # Recover a single missing trailing brace produced by deeply nested LLM JSON
        if text.startswith("{") and text.count("{") - text.count("}") == 1:
            try:
                raw = json.loads(text + "}", object_pairs_hook=_unique_pairs)
            except (ValueError, RecursionError):
                return None
        else:
            shorthand = _TWO_LINE_SIM.fullmatch(text)
            if not shorthand or shorthand[1] not in _FLAT_PARAMS:
                return None
            try:
                params = json.loads(shorthand[2], object_pairs_hook=_unique_pairs)
            except (ValueError, RecursionError):
                return None
            if type(params) is not dict or params.keys() - _FLAT_PARAMS[shorthand[1]]:
                return None
            raw = {"sim_id": shorthand[1], "params": params}
    if not isinstance(raw, dict):
        return None
    raw = _normalize_sim_raw(raw)
    if not isinstance(raw, dict):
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
    predict_prompt = _str(raw.get("predict_prompt"), 220, allow_empty=True)
    if caption is None or predict_prompt is None:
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
        inp = _validate_matrix(params.get("input", [[10, 10, 0, 0]] * 4), 3, 7, -255, 255)
        kernel = params.get("kernel", [[1, 0, -1]] * 3)
        if isinstance(kernel, str):
            kernel = _CONV_KERNELS.get(kernel.strip().lower())
        ker = _validate_matrix(kernel, 2, 3, -10, 10)
        stride = params.get("stride", 1)
        pad = params.get("padding", 0)
        if (inp is None or ker is None or type(stride) is not int or stride not in (1, 2)
                or type(pad) is not int or pad not in (0, 1)):
            return None
        clean_params = {"input": inp, "kernel": ker, "stride": stride, "padding": pad}

    elif sim_id == "sequence-tolerance":
        preset = params.get("preset", "reciprocal")
        if "practice" in params:
            practice = params["practice"]
            if ("epsilon" in params or preset not in ("reciprocal", "alternating_reciprocal")
                    or not isinstance(practice, dict) or set(practice) != {"scale", "count", "bands"}):
                return None
            scale, count, bands = (practice[key] for key in ("scale", "count", "bands"))
            if (type(scale) is not int or not 1 <= scale <= 20 or type(count) is not int or not 3 <= count <= 20
                    or not isinstance(bands, list) or not 1 <= len(bands) <= 5):
                return None
            for band in bands:
                if (not isinstance(band, list) or len(band) != 2 or any(type(x) is not int for x in band)
                        or not 1 <= band[0] <= band[1] <= 100 or scale * band[1] // band[0] >= 1000):
                    return None
            if len({Fraction(*band) for band in bands}) != len(bands):
                return None
            clean_params = {"preset": preset, "practice": practice}
        else:
            epsilon = _num(params.get("epsilon", 0.1), 0.01, 1)
            if (preset not in ("reciprocal", "alternating_reciprocal", "alternating") or epsilon is None
                    or abs(epsilon * 100 - round(epsilon * 100)) > 1e-8):
                return None
            clean_params = {"preset": preset, "epsilon": epsilon}

    elif sim_id == "absolute-distance-line":
        center = _num(params.get("center"), -1000, 1000)
        radius = _num(params.get("radius"), 0, 1000)
        relation = params.get("relation")
        if center is None or radius is None or relation not in ("le", "lt", "ge", "gt"):
            return None
        clean_params = {"center": center, "radius": radius, "relation": relation}

    elif sim_id == "series-ratio-plot":
        preset = params.get("preset", "geometric")
        r = _num(params.get("r", 0.5), -2.0, 2.0)
        p = _num(params.get("p", 2.0), 0.25, 4.0)
        n_terms = params.get("n_terms", 16)
        if preset not in _SERIES_PRESETS or r is None or p is None or type(n_terms) is not int or not (1 <= n_terms <= 40):
            return None
        clean_params = {"preset": preset, "r": r, "p": p, "n_terms": n_terms}

    elif sim_id == "sql-join-explorer":
        jtype = str(params.get("join_type", "INNER")).strip().upper()
        lkey = _str(params.get("left_key", "id"), 24)
        rkey = _str(params.get("right_key", "id"), 24)
        if jtype not in _JOIN_TYPES or not lkey or not rkey:
            return None
        clean_params = {"join_type": jtype, "left_key": lkey, "right_key": rkey}
        # With neither table supplied, the client uses its built-in example rows.
        if "left_rows" in params or "right_rows" in params:
            left_rows = _validate_rows(params.get("left_rows"))
            right_rows = _validate_rows(params.get("right_rows"))
            if left_rows is None or right_rows is None:
                return None
            clean_params.update(left_rows=left_rows, right_rows=right_rows)

    elif sim_id == "function-shift-explorer":
        if set(params) - _FLAT_PARAMS[sim_id]:
            return None
        preset = params.get("preset", "quadratic")
        a = _num(params.get("a", 1.0), -4.0, 4.0)
        h_val = _num(params.get("h", 1.5), -3.0, 3.0)
        if preset not in _FUNC_PRESETS or a is None or h_val is None:
            return None
        clean_params = {"preset": preset, "a": a, "h": h_val}

    elif sim_id == "scope-frame-stepper":
        frames = _validate_frames(params.get("frames", [
            {"label": "Module", "scope": "global", "vars": {"x": 10}, "note": "The module binds x to 10."},
            {"label": "Function call", "scope": "local", "vars": {"x": 20}, "note": "The local x shadows the module binding."},
        ]))
        code = _str(params.get("code", ""), 600, allow_empty=True, check_safe=False)
        if frames is None or code is None:
            return None
        # The widget starts at the first frame. Accept a bounded step hint from tutor replies.
        if "step" in params and (type(params["step"]) is not int or not 0 <= params["step"] <= len(frames)):
            return None
        clean_params = {"frames": frames}
        if code:
            clean_params["code"] = code

    elif sim_id == "german-syntax-builder":
        if set(params) - {"sentence_mode", "connector", "slots", "case_focus"}:
            return None
        smode = str(params.get("sentence_mode", "hauptsatz")).strip().lower()
        if smode not in ("hauptsatz", "nebensatz"):
            return None
        conn = _str(params.get("connector", "weil"), 24, allow_empty=True)
        cfocus = str(params.get("case_focus", "akk")).strip().lower()
        if conn is None or cfocus not in ("nom", "akk", "dat", "gen"):
            return None
        slots = params.get("slots", {"vorfeld": "Ich", "verb1": "lerne", "mittelfeld": ["heute", "Deutsch"]})
        if not isinstance(slots, dict) or set(slots) - {"vorfeld", "verb1", "mittelfeld", "verb2"}:
            return None
        vorfeld = _str(slots.get("vorfeld"), 40)
        verb1 = _str(slots.get("verb1"), 40, allow_empty=(smode == "nebensatz"))
        verb2 = _str(slots.get("verb2", ""), 40, allow_empty=True)
        raw_mf = slots.get("mittelfeld", [])
        if vorfeld is None or verb1 is None or verb2 is None or not isinstance(raw_mf, list) or len(raw_mf) > 6:
            return None
        mf = []
        for item in raw_mf:
            tok = _str(item, 40)
            if tok is None:
                return None
            mf.append(tok)
        connector = conn or "weil"
        # Older subordinate layouts put the finite verb in the last slot.
        if not verb1 and (not verb2 or (vorfeld.casefold() == connector.casefold() and not mf)):
            return None
        clean_params = {
            "sentence_mode": smode,
            "connector": connector,
            "slots": {"vorfeld": vorfeld, "verb1": verb1, "mittelfeld": mf, "verb2": verb2},
        }
        if "case_focus" in params or "slots" not in params:
            clean_params["case_focus"] = cfocus

    elif sim_id == "spanish-contrast-lab":
        if set(params) - {"focus", "scene", "task"}:
            return None
        focus = _str(params.get("focus", "ser_estar"), 24)
        if focus is None:
            return None
        focus = focus.lower().replace("-", "_")
        focus = _SPANISH_FOCUS_ALIASES.get(focus, focus)
        if focus not in ("ser_estar", "por_para", "past_aspect", "mood_subjunctive", "saber_conocer"):
            return None
        clean_params = {"focus": focus}
        if "scene" in params:
            scene = _str(params["scene"], 280)
            if scene is None or focus != "past_aspect":
                return None
            clean_params["scene"] = scene
        if "task" in params and ("scene" not in clean_params or params["task"] != "classificar_fondo_cambio"):
            return None

    elif sim_id == "search-mdp-stepper":
        algo = None
        if "algorithm" in params:
            algo = str(params.pop("algorithm")).strip().lower()
            algo = {"a_star": "astar", "a*": "astar", "value_iteration": "mdp"}.get(algo, algo)
            if algo not in (*_SEARCH_ALGOS, "mdp"):
                return None
        # An explicit graph algorithm takes precedence over an incidental gamma hint.
        mdp_fields = {"rows", "cols", "gamma", "step_reward", "terminals"}
        default_mode = "mdp" if algo == "mdp" or (algo is None and mdp_fields & params.keys()) else "search"
        smode = str(params.get("mode", default_mode)).strip().lower()
        has_step = "step" in params
        step = params.pop("step", 6 if smode == "mdp" else 0)
        gamma = _num(params.pop("gamma", 0.9), 0.1, 0.99)
        if gamma is None or type(step) is not int or not 0 <= step <= (20 if smode == "mdp" else 36):
            return None
        if smode == "search":
            if algo == "mdp" or set(params) - {"mode", "grid", "start", "goal"}:
                return None
            grid_raw = params.get("grid", [[0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 0, 0]])
            if not isinstance(grid_raw, list) or not (2 <= len(grid_raw) <= 6):
                return None
            cols = len(grid_raw[0]) if isinstance(grid_raw[0], list) else 0
            if not (2 <= cols <= 6):
                return None
            grid = []
            for row in grid_raw:
                if not isinstance(row, list) or len(row) != cols or any(type(c) is not int or c not in (0, 1) for c in row):
                    return None
                grid.append(list(row))
            start = params.get("start", [0, 0])
            goal = params.get("goal", [len(grid) - 1, cols - 1])
            for pt in (start, goal):
                if (not isinstance(pt, list) or len(pt) != 2 or type(pt[0]) is not int or type(pt[1]) is not int
                        or not (0 <= pt[0] < len(grid)) or not (0 <= pt[1] < cols) or grid[pt[0]][pt[1]] != 0):
                    return None
            clean_params = {"mode": "search", "algorithm": algo or "astar", "grid": grid, "start": list(start), "goal": list(goal)}
        elif smode == "mdp":
            if algo not in (None, "mdp") or set(params) - ({"mode"} | mdp_fields):
                return None
            rows_n = params.get("rows", 3)
            cols_n = params.get("cols", 4)
            step_r = _num(params.get("step_reward", -0.04), -2.0, 0.0)
            if (type(rows_n) is not int or not (2 <= rows_n <= 4) or type(cols_n) is not int or not (2 <= cols_n <= 4)
                    or step_r is None):
                return None
            terms_raw = params.get("terminals", [
                {"r": 0, "c": cols_n - 1, "reward": 1.0}, {"r": 1, "c": cols_n - 1, "reward": -1.0},
            ])
            if not isinstance(terms_raw, list) or len(terms_raw) > 4:
                return None
            terms = []
            for t in terms_raw:
                if not isinstance(t, dict) or set(t) != {"r", "c", "reward"}:
                    return None
                tr, tc, rew = t.get("r"), t.get("c"), _num(t.get("reward"), -10.0, 10.0)
                if type(tr) is not int or type(tc) is not int or rew is None or not (0 <= tr < rows_n) or not (0 <= tc < cols_n):
                    return None
                terms.append({"r": tr, "c": tc, "reward": rew})
            clean_params = {"mode": "mdp", "rows": rows_n, "cols": cols_n, "gamma": gamma, "step_reward": step_r, "terminals": terms}
        else:
            return None
        if has_step:
            clean_params["step"] = step

    elif sim_id == "cloud-sla-architecture-sim":
        preset = str(params.get("preset", "availability")).strip().lower()
        if preset == "availability":
            if set(params) - {"preset", "tiers", "topology"}:
                return None
            topology = _str(params.get("topology", "series"), 8)
            if topology is None:
                return None
            topology = topology.lower()
            if topology == "serial":
                topology = "series"
            if topology not in ("series", "parallel", "hybrid"):
                return None
            tiers_raw = params.get("tiers", [{"name": "API Gateway", "sla": 0.999, "replicas": 2}])
            if not isinstance(tiers_raw, list) or not (1 <= len(tiers_raw) <= 8):
                return None
            tiers = []
            for i, t in enumerate(tiers_raw, start=1):
                if type(t) in (int, float):
                    percent = _num(t, 90, 99.999)
                    t = {"name": f"Tier {i}", "sla": round(percent / 100, 15) if percent is not None else t}
                if not isinstance(t, dict) or set(t) - {"name", "sla", "replicas"}:
                    return None
                tname = _str(t.get("name"), 32)
                sla = _num(t.get("sla", 0.999), 0.9, 0.99999)
                reps = t.get("replicas", 1)
                if tname is None or sla is None or type(reps) is not int or not (1 <= reps <= 6):
                    return None
                tiers.append({"name": tname, "sla": sla, "replicas": reps})
            clean_params = {"preset": "availability", "tiers": tiers}
            if "topology" in params:
                clean_params["topology"] = topology
        elif preset == "scaling":
            if set(params) - {"preset", "rps", "node_capacity", "nodes", "unit_cost"}:
                return None
            rps = _num(params.get("rps", 1200), 10, 10000)
            cap = _num(params.get("node_capacity", 400), 10, 2000)
            nodes = params.get("nodes", 4)
            ucost = _num(params.get("unit_cost", 40), 1, 500)
            if rps is None or cap is None or type(nodes) is not int or not (1 <= nodes <= 16) or ucost is None:
                return None
            clean_params = {"preset": "scaling", "rps": rps, "node_capacity": cap, "nodes": nodes, "unit_cost": ucost}
        else:
            return None

    elif sim_id == "argument-evidence-mapper":
        if set(params) - {"claim", "evidence", "warrant", "rebuttal", "lenses"}:
            return None
        claim = _str(params.get("claim", "State a claim to test."), 180)
        warrant = _str(params.get("warrant", "Explain how the evidence supports the claim."), 180)
        rebuttal = _str(params.get("rebuttal", "Identify a counterexample or limit."), 180)
        ev_raw = params.get("evidence", [
            {"text": "Identify a piece of evidence that can be checked.", "strength": 1, "source_type": "Placeholder"},
        ])
        if claim is None or warrant is None or rebuttal is None or not isinstance(ev_raw, list) or not (1 <= len(ev_raw) <= 5):
            return None
        ev = []
        for idx, item in enumerate(ev_raw):
            if isinstance(item, str):
                item = {"text": item}
            if not isinstance(item, dict) or set(item) - {"id", "text", "strength", "source_type"}:
                return None
            eid = _str(item.get("id", f"e{idx + 1}"), 24)
            etxt = _str(item.get("text"), 140)
            stype = _str(item.get("source_type", "empirical"), 32)
            strength = item.get("strength", 3)
            if eid is None or etxt is None or stype is None or type(strength) is not int or not (1 <= strength <= 5):
                return None
            ev.append({"id": eid, "text": etxt, "strength": strength, "source_type": stype})
        clean_params = {"claim": claim, "evidence": ev, "warrant": warrant, "rebuttal": rebuttal}
        if "lenses" in params:
            lenses_raw = params["lenses"]
            if not isinstance(lenses_raw, list) or not (1 <= len(lenses_raw) <= 4):
                return None
            lenses = []
            for l in lenses_raw:
                if not isinstance(l, dict) or set(l) - {"name", "note"}:
                    return None
                lname, lnote = _str(l.get("name"), 24), _str(l.get("note"), 140)
                if lname is None or lnote is None:
                    return None
                lenses.append({"name": lname, "note": lnote})
            clean_params["lenses"] = lenses

    elif sim_id == "comm-framework-studio":
        framework = None
        if "framework" in params:
            model = _str(params.pop("framework"), 32)
            if model is None:
                return None
            model = model.lower()
            model = _COMM_MODEL_ALIASES.get(model, model)
            if model in _COMM_FRAMEWORKS:
                framework = model
            params.setdefault("preset", "four-ears" if framework else model)
        preset = str(params.get("preset", "four-ears")).strip().lower()
        if preset == "four-ears":
            if set(params) - {"preset", "utterance", "ears", "reframe"}:
                return None
            utt = _str(params.get("utterance", "The report is due today."), 180)
            ears_raw = params.get("ears", {
                "factual": "What information does the speaker state?",
                "self_revelation": "What might the speaker reveal about themselves?",
                "relationship": "How might the listener interpret the speaker's tone?",
                "appeal": "What action might the speaker be asking for?",
            })
            if utt is None or not isinstance(ears_raw, dict) or set(ears_raw) != {"factual", "self_revelation", "relationship", "appeal"}:
                return None
            ears = {}
            for ek in ("factual", "self_revelation", "relationship", "appeal"):
                ev_str = _str(ears_raw.get(ek), 140)
                if ev_str is None:
                    return None
                ears[ek] = ev_str
            clean_params = {"preset": "four-ears", "utterance": utt, "ears": ears}
            if framework:
                clean_params["framework"] = framework
            if "reframe" in params:
                ref = _str(params["reframe"], 180)
                if ref is None:
                    return None
                clean_params["reframe"] = ref
        elif preset == "negotiation":
            if set(params) - {"preset", "buyer_max", "seller_min", "buyer_batna", "seller_batna", "unit", "anchor"}:
                return None
            bmax = _num(params.get("buyer_max", 120), -1e6, 1e6)
            smin = _num(params.get("seller_min", 90), -1e6, 1e6)
            bbat = _num(params.get("buyer_batna", 130), -1e6, 1e6)
            sbat = _num(params.get("seller_batna", 85), -1e6, 1e6)
            unit = _str(params.get("unit", "k EUR"), 12)
            if None in (bmax, smin, bbat, sbat, unit):
                return None
            clean_params = {"preset": "negotiation", "buyer_max": bmax, "seller_min": smin,
                            "buyer_batna": bbat, "seller_batna": sbat, "unit": unit}
            if "anchor" in params:
                anc = _num(params["anchor"], -1e6, 1e6)
                if anc is None:
                    return None
                clean_params["anchor"] = anc
        else:
            return None

    elif sim_id == "mro-dispatch-stepper":
        if set(params) - {"classes", "target_class", "method_name", "step"}:
            return None
        classes = _validate_mro_classes(params.get("classes", [
            {"name": "D", "bases": ["B", "C"]},
            {"name": "B", "bases": ["A"], "methods": ["run"]},
            {"name": "C", "bases": ["A"], "methods": ["run"]},
            {"name": "A", "methods": ["run"]},
        ]))
        if classes is None:
            return None
        step = params.get("step", 0)
        if type(step) is not int or not 0 <= step <= len(classes):
            return None
        names = {c["name"] for c in classes}
        target_cls = _str(params.get("target_class", classes[0]["name"]), 32)
        mname = _str(params.get("method_name", "run"), 32)
        if target_cls not in names or not _python_name(mname):
            return None
        clean_params = {"classes": classes, "target_class": target_cls, "method_name": mname}

    elif sim_id == "distribution-ci-explorer":
        if set(params) - {"preset", "mean", "sd", "n", "alpha", "tails", "null_mean"}:
            return None
        preset = str(params.get("preset", "normal_ci")).strip().lower()
        mean = _num(params.get("mean", 0.0), -1e6, 1e6)
        sd = _num(params.get("sd", 1.0), 1e-6, 1e6)
        n_val = params.get("n", 30)
        alpha = _num(params.get("alpha", 0.05), 0.005, 0.25)
        tails = str(params.get("tails", "two")).strip().lower()
        if (preset not in ("normal_ci", "t_test", "z_test") or mean is None or sd is None
                or type(n_val) is not int or not (2 <= n_val <= 1000)
                or alpha not in (0.1, 0.05, 0.01) or tails not in ("two", "left", "right")):
            return None
        clean_params = {"preset": preset, "mean": mean, "sd": sd, "n": n_val, "alpha": alpha, "tails": tails}
        if "null_mean" in params:
            nm = _num(params["null_mean"], -1e6, 1e6)
            if nm is None:
                return None
            clean_params["null_mean"] = nm

    spec = {"version": 1, "sim_id": sim_id, "title": title, "params": clean_params}
    if caption:
        spec["caption"] = caption
    if predict_prompt:
        spec["predict_prompt"] = predict_prompt
    if "worksheet_seed" in raw:
        ws = raw["worksheet_seed"]
        if not isinstance(ws, dict) or set(ws) - {"language", "code"}:
            return None
        lang = ws.get("language")
        code = _str(ws.get("code"), 2000, check_safe=False)
        if lang not in ("python", "sql", "scratchpad") or not code:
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
    return sim_fallback_html(body) if spec is None else sim_host_html(spec)


def teaching_example(sim_id: str) -> str:
    """Give the tutor one accepted shape for the selected offline explorer."""
    params = {}
    if sim_id == "absolute-distance-line":
        params = {"center": 0, "radius": 1, "relation": "lt"}
    elif sim_id == "sql-join-explorer":
        params = {"join_type": "LEFT", "left_rows": [{"id": 1}, {"id": 2}], "right_rows": [{"id": 1}]}
    elif sim_id == "german-syntax-builder":
        params = {"sentence_mode": "hauptsatz", "connector": "weil",
                  "slots": {"vorfeld": "Mara", "verb1": "kann", "mittelfeld": ["heute"], "verb2": "schwimmen"}}
    elif sim_id == "spanish-contrast-lab":
        params = {"focus": "past_aspect", "scene": "Mientras Ivo cocinaba, llegó el tren."}
    spec = parse_sim(json.dumps({"sim_id": sim_id, "params": params}))
    if spec is None:
        return ""
    body = {key: spec[key] for key in ("sim_id", "title", "params")}
    return "```lh-sim\n" + json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "\n```"


def language_teaching_requirements(sim_id: str) -> str:
    if sim_id == "german-syntax-builder":
        return ("Use the actual main clause for slots: vorfeld is the first constituent, verb1 is the finite verb, "
                "mittelfeld holds the other constituents and verb2 holds any nonfinite ending. Put the connector "
                "only in connector. If asked to change a main clause to a subordinate one, initialize hauptsatz "
                "so the Nebensatz control performs that change.")
    if sim_id == "spanish-contrast-lab":
        return ("For a supplied past-aspect scene, use focus past_aspect and copy the supplied sentence into scene. "
                "Leave out scene for other contrasts. When the learner asks to reveal the rule with the control, "
                "leave the rule and classification out of the surrounding answer until reveal.")
    return ""


def sim_fallback_html(body: str) -> str:
    return (
        '<section class="lh-sim lh-sim-error" data-part="sim-error" data-lh-fallback="true">'
        '<p class="lh-truncated" role="note">Interactive simulator block could not be shown.</p>'
        '<details><summary>Details</summary>'
        f'<pre class="md-code" data-lang="lh-sim"><code>{html.escape(str(body or ""), quote=False)}</code></pre>'
        '</details></section>'
    )


def sim_host_html(spec: dict) -> str:
    encoded = _safe_json_attr(spec)
    title = html.escape(spec["title"], quote=False)
    return (
        f'<section class="lh-sim lh-sim-host" data-part="sim-host" data-sim-spec="{encoded}">'
        f'<p class="lh-sim-fallback">{title}</p>'
        '</section>'
    )
