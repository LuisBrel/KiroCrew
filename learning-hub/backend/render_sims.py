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
MAX_SIMS = 2
MAX_SIM_JSON = 12000
SIM_IDS = (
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
_JOIN_TYPES = ("INNER", "LEFT", "RIGHT", "FULL", "CROSS")
_FUNC_PRESETS = ("quadratic", "linear", "sqrt_shift")
_FRAME_SCOPES = ("local", "enclosing", "global", "class", "instance")
_HTML_OR_URL = re.compile(r"(?:<|https?://|javascript:|vbscript:|data:)", re.I)
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,31}$")
_SAFE_CLAUSE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,24}$")


def _num(v, lo: float, hi: float) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    if v < lo or v > hi:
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


def _validate_mro_classes(raw_classes) -> list[dict] | None:
    if not isinstance(raw_classes, list) or not (2 <= len(raw_classes) <= 7):
        return None
    clean: list[dict] = []
    by_name: dict[str, dict] = {}
    for cls in raw_classes:
        if not isinstance(cls, dict) or set(cls) - {"name", "bases", "methods"}:
            return None
        name = cls.get("name")
        if not isinstance(name, str) or not _IDENT_RE.fullmatch(name.strip()):
            return None
        name = name.strip()
        if name in by_name:
            return None
        bases_raw = cls.get("bases", [])
        if not isinstance(bases_raw, list) or len(bases_raw) > 3:
            return None
        bases: list[str] = []
        for b in bases_raw:
            if not isinstance(b, str) or not _IDENT_RE.fullmatch(b.strip()):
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
            if not isinstance(m, str) or not _IDENT_RE.fullmatch(m.strip()):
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
    legacy_flat = {
        "left", "right", "left_rows", "right_rows", "join_type", "join_key",
        "left_key", "right_key", "modes", "filter", "threshold",
        "preset", "r", "p", "n_terms", "prior", "sensitivity",
        "false_positive_rate", "population", "input", "kernel", "stride", "padding",
        "a", "h", "frames", "steps", "code",
    }
    norm = dict(raw)
    norm.setdefault("version", 1)
    for key in ("id", "sim", "widget", "kind", "type"):
        alias = norm.pop(key, None)
        if alias in SIM_IDS:
            norm.setdefault("sim_id", alias)
    sim_id = norm.get("sim_id")
    if sim_id not in SIM_IDS:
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
    flat = {key: norm.pop(key) for key in raw if key in norm and key not in metadata}
    for key, value in flat.items():
        if key not in legacy_flat:
            if containers or type(value) not in (str, int, float, bool, type(None)):
                return None
            params[key] = value

    if sim_id == "sql-join-explorer":
        left = flat.get("left")
        right = flat.get("right")
        if "left_rows" not in params:
            if isinstance(left, dict) and isinstance(left.get("rows"), list):
                params["left_rows"] = left["rows"]
            elif isinstance(left, list):
                params["left_rows"] = left
            elif "left_rows" in flat:
                params["left_rows"] = flat["left_rows"]
        if "right_rows" not in params:
            if isinstance(right, dict) and isinstance(right.get("rows"), list):
                params["right_rows"] = right["rows"]
            elif isinstance(right, list):
                params["right_rows"] = right
            elif "right_rows" in flat:
                params["right_rows"] = flat["right_rows"]
        jk = flat.get("join_key")
        if isinstance(jk, dict):
            if "left_key" not in params and isinstance(jk.get("left"), str):
                params["left_key"] = jk["left"]
            if "right_key" not in params and isinstance(jk.get("right"), str):
                params["right_key"] = jk["right"]
        for k in ("left_key", "right_key", "join_type"):
            if k in flat:
                params.setdefault(k, flat[k])
        if "join" in params:
            params.setdefault("join_type", params.pop("join"))
        modes = flat.get("modes")
        if "join_type" not in params and isinstance(modes, list) and modes:
            params["join_type"] = str(modes[0]).upper()
    else:
        for k in ("preset", "r", "p", "n_terms", "prior", "sensitivity",
                  "false_positive_rate", "population", "input", "kernel",
                  "stride", "padding", "a", "h", "frames", "code"):
            if k in flat:
                params.setdefault(k, flat[k])
        if isinstance(flat.get("steps"), list):
            params.setdefault("frames", flat["steps"])
        if sim_id == "series-ratio-plot" and "n" in params:
            params.setdefault("n_terms", params.pop("n"))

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
        preset = params.get("preset", "quadratic")
        a = _num(params.get("a", 1.0), -4.0, 4.0)
        h_val = _num(params.get("h", 1.5), -3.0, 3.0)
        if preset not in _FUNC_PRESETS or a is None or h_val is None:
            return None
        clean_params = {"preset": preset, "a": a, "h": h_val}

    elif sim_id == "scope-frame-stepper":
        frames = _validate_frames(params.get("frames"))
        code = _str(params.get("code", ""), 600, allow_empty=True, check_safe=False)
        if frames is None or code is None:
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
        slots = params.get("slots")
        if not isinstance(slots, dict) or set(slots) - {"vorfeld", "verb1", "mittelfeld", "verb2"}:
            return None
        vorfeld = _str(slots.get("vorfeld", "Heute"), 40)
        verb1 = _str(slots.get("verb1", "lerne"), 40, allow_empty=(smode == "nebensatz"))
        verb2 = _str(slots.get("verb2", ""), 40, allow_empty=True)
        raw_mf = slots.get("mittelfeld", [])
        if vorfeld is None or verb1 is None or verb2 is None or not isinstance(raw_mf, list) or not (1 <= len(raw_mf) <= 6):
            return None
        mf = []
        for item in raw_mf:
            tok = _str(item, 40)
            if tok is None:
                return None
            mf.append(tok)
        clean_params = {
            "sentence_mode": smode,
            "connector": conn or "weil",
            "case_focus": cfocus,
            "slots": {"vorfeld": vorfeld, "verb1": verb1, "mittelfeld": mf, "verb2": verb2},
        }

    elif sim_id == "spanish-contrast-lab":
        if set(params) - {"focus"}:
            return None
        focus = str(params.get("focus", "ser_estar")).strip().lower()
        if focus not in ("ser_estar", "por_para", "past_aspect", "mood_subjunctive"):
            return None
        clean_params = {"focus": focus}

    elif sim_id == "search-mdp-stepper":
        smode = str(params.get("mode", "search")).strip().lower()
        if smode == "search":
            if set(params) - {"mode", "algorithm", "grid", "start", "goal"}:
                return None
            algo = str(params.get("algorithm", "astar")).strip().lower()
            grid_raw = params.get("grid", [[0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 0, 0]])
            if algo not in ("bfs", "dfs", "ucs", "greedy", "astar") or not isinstance(grid_raw, list) or not (2 <= len(grid_raw) <= 6):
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
            clean_params = {"mode": "search", "algorithm": algo, "grid": grid, "start": list(start), "goal": list(goal)}
        elif smode == "mdp":
            if set(params) - {"mode", "rows", "cols", "gamma", "step_reward", "terminals"}:
                return None
            rows_n = params.get("rows", 3)
            cols_n = params.get("cols", 4)
            gamma = _num(params.get("gamma", 0.9), 0.1, 0.99)
            step_r = _num(params.get("step_reward", -0.04), -2.0, 0.0)
            terms_raw = params.get("terminals", [{"r": 0, "c": 3, "reward": 1.0}, {"r": 1, "c": 3, "reward": -1.0}])
            if (type(rows_n) is not int or not (2 <= rows_n <= 4) or type(cols_n) is not int or not (2 <= cols_n <= 4)
                    or gamma is None or step_r is None or not isinstance(terms_raw, list) or len(terms_raw) > 4):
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

    elif sim_id == "cloud-sla-architecture-sim":
        preset = str(params.get("preset", "availability")).strip().lower()
        if preset == "availability":
            if set(params) - {"preset", "tiers"}:
                return None
            tiers_raw = params.get("tiers", [{"name": "API Gateway", "sla": 0.999, "replicas": 2}])
            if not isinstance(tiers_raw, list) or not (1 <= len(tiers_raw) <= 4):
                return None
            tiers = []
            for t in tiers_raw:
                if not isinstance(t, dict) or set(t) - {"name", "sla", "replicas"}:
                    return None
                tname = _str(t.get("name"), 32)
                sla = _num(t.get("sla", 0.999), 0.9, 0.99999)
                reps = t.get("replicas", 1)
                if tname is None or sla is None or type(reps) is not int or not (1 <= reps <= 6):
                    return None
                tiers.append({"name": tname, "sla": sla, "replicas": reps})
            clean_params = {"preset": "availability", "tiers": tiers}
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
        claim = _str(params.get("claim"), 180)
        warrant = _str(params.get("warrant"), 180)
        rebuttal = _str(params.get("rebuttal"), 180)
        ev_raw = params.get("evidence")
        if claim is None or warrant is None or rebuttal is None or not isinstance(ev_raw, list) or not (1 <= len(ev_raw) <= 5):
            return None
        ev = []
        for idx, item in enumerate(ev_raw):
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
        preset = str(params.get("preset", "four-ears")).strip().lower()
        if preset == "four-ears":
            if set(params) - {"preset", "utterance", "ears", "reframe"}:
                return None
            utt = _str(params.get("utterance"), 180)
            ears_raw = params.get("ears")
            if utt is None or not isinstance(ears_raw, dict) or set(ears_raw) != {"factual", "self_revelation", "relationship", "appeal"}:
                return None
            ears = {}
            for ek in ("factual", "self_revelation", "relationship", "appeal"):
                ev_str = _str(ears_raw.get(ek), 140)
                if ev_str is None:
                    return None
                ears[ek] = ev_str
            clean_params = {"preset": "four-ears", "utterance": utt, "ears": ears}
            if "reframe" in params:
                ref = _str(params["reframe"], 180)
                if ref is None:
                    return None
                clean_params["reframe"] = ref
        elif preset == "negotiation":
            if set(params) - {"preset", "buyer_max", "seller_min", "buyer_batna", "seller_batna", "unit", "anchor"}:
                return None
            bmax = _num(params.get("buyer_max"), -1e6, 1e6)
            smin = _num(params.get("seller_min"), -1e6, 1e6)
            bbat = _num(params.get("buyer_batna"), -1e6, 1e6)
            sbat = _num(params.get("seller_batna"), -1e6, 1e6)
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
        if set(params) - {"classes", "target_class", "method_name"}:
            return None
        classes = _validate_mro_classes(params.get("classes"))
        if classes is None:
            return None
        names = {c["name"] for c in classes}
        target_cls = _str(params.get("target_class"), 32)
        mname = _str(params.get("method_name", "run"), 32)
        if target_cls not in names or not mname or not _IDENT_RE.fullmatch(mname):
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
