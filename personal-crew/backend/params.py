"""Parameter forms: friendly editors that write the same files the skills read.

YAML edits keep the file's comments and layout: only the lines of the edited key
are rewritten. After every edit the new text is parsed again and compared with
the old parse, and the save is refused unless the ONLY difference is the
intended value. Nothing here can loosen a posting-safety limit: that block is
read-only and is read from the files autopost.py itself uses.
"""
from __future__ import annotations

import copy
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from .core import PanelError, encode_text, resolve_inside, clean_rel, sha256_bytes, unified_diff

INTERESTS = "skills/briefing/config/interests.yaml"
VOICE = "data/linkedin/voice-profile.md"
VOICE_TEMPLATE = "vendor-skills/ego-browser/references/linkedin/templates/voice-profile.md"
VOICE_CAP = 64 * 1024
LANG_RE = r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$"
TOPIC_NAME_RE = re.compile(r"^[a-z0-9_]{2,40}$")
_CTRL = re.compile(r"[\x00-\x1f\x7f]")

YT_FIELDS = [
    {"key": "enabled", "path": ("feeds", "youtube", "enabled"), "label": "Read YouTube channels", "type": "bool"},
    {"key": "transcripts", "path": ("feeds", "youtube", "transcripts"), "label": "Read transcripts", "type": "bool",
     "help": "Needs yt-dlp on PATH. Without it videos are listed without takeaways."},
    {"key": "transcript_limit", "path": ("feeds", "youtube", "transcript_limit"), "label": "Transcripts per channel per brief", "type": "int", "min": 0, "max": 20},
    {"key": "max_items", "path": ("feeds", "youtube", "max_items"), "label": "Videos per brief", "type": "int", "min": 1, "max": 50},
    {"key": "transcript_langs", "path": ("feeds", "youtube", "transcript_langs"), "label": "Transcript languages, in order", "type": "list",
     "pattern": LANG_RE, "pattern_msg": "Use a short language code such as en, es or pt-BR.", "max_items": 5, "min_items": 1, "max_len": 12,
     "help": "Captions are tried in this order."},
]
RANK_FIELDS = [
    {"key": "top_n", "path": ("ranking", "top_n"), "label": "Stories per brief", "type": "int", "min": 5, "max": 50},
    {"key": "freshness_hours", "path": ("ranking", "freshness_hours"), "label": "Freshness window (hours)", "type": "int", "min": 6, "max": 336},
    {"key": "cosine_threshold", "path": ("ranking", "dedupe", "cosine_threshold"), "label": "Duplicate similarity threshold", "type": "float",
     "min": 0.5, "max": 0.99, "step": "0.01", "help": "Two stories at least this similar count as one."},
]
MAX_TOPICS, MAX_KEYWORDS, MAX_MUTED, MAX_TERM = 30, 40, 50, 60


# ------------------------------------------------------------ yaml surgery
def _get(tree, path):
    cur = tree
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            raise KeyError(".".join(path))
        cur = cur[k]
    return cur


def _set(tree, path, value):
    cur = tree
    for k in path[:-1]:
        cur = cur[k]
    cur[path[-1]] = value


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _meaningful(line: str) -> bool:
    s = line.strip()
    return bool(s) and not s.startswith("#")


def _block_end(lines, idx) -> int:
    """End (exclusive) of the block owned by the key on line ``idx``.

    A block is every following line indented deeper, plus ``- `` items at the
    same indent (YAML allows a list there). Trailing blank and comment lines are
    left to whatever follows, so the next key's comments are never rewritten.
    """
    base = _indent(lines[idx])
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        ln = lines[j]
        if not _meaningful(ln):
            continue
        ind = _indent(ln)
        if ind < base or (ind == base and not ln.lstrip().startswith("- ")):
            end = j
            break
    while end - 1 > idx and not _meaningful(lines[end - 1]):
        end -= 1
    return end


def _find_key(lines, path):
    """(line of the last key of ``path``, end of its block). Raises KeyError."""
    start, end, idx = 0, len(lines), None
    for key in path:
        pat = re.compile(r"^\s*" + re.escape(key) + r":(\s|$)")
        child, idx = None, None
        for i in range(start, end):
            ln = lines[i]
            if not _meaningful(ln):
                continue
            ind = _indent(ln)
            if child is None:
                child = ind
            if ind == child and pat.match(ln):
                idx = i
                break
        if idx is None:
            raise KeyError(".".join(path))
        start, end = idx + 1, _block_end(lines, idx)
    return idx, end


def _scalar(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    return json.dumps(v, ensure_ascii=False)


def _comment_of(line: str) -> str:
    m = re.search(r"\s+#.*$", line)
    if not m:
        return ""
    before = line[: m.start()]
    return m.group(0) if before.count('"') % 2 == 0 and before.count("'") % 2 == 0 else ""


def yaml_replace(text: str, path, value) -> str:
    lines = text.split("\n")
    i, end = _find_key(lines, path)
    head = lines[i]
    ind = _indent(head)
    key = path[-1]
    comment = _comment_of(head)
    if value == []:
        new = [" " * ind + f"{key}: []" + comment]
    elif isinstance(value, list) and all(not isinstance(x, (dict, list)) for x in value):
        # keep a block list block-shaped, a flow list flow-shaped
        rest = head.split(":", 1)[1].strip()
        if rest and not rest.startswith("#"):
            new = [" " * ind + f"{key}: [" + ", ".join(_scalar(x) for x in value) + "]" + comment]
        else:
            item_ind = next((_indent(l) for l in lines[i + 1:end] if _meaningful(l)), ind + 2)
            new = [" " * ind + f"{key}:" + comment] + [" " * item_ind + "- " + _scalar(x) for x in value]
    elif isinstance(value, list):
        new = [" " * ind + f"{key}:" + comment] + _dump_list_of_maps(value, ind + 2)
    else:
        new = [" " * ind + f"{key}: " + _scalar(value) + comment]
        end = i + 1 if not any(_meaningful(l) and _indent(l) > ind for l in lines[i + 1:end]) else end
    return "\n".join(lines[:i] + new + lines[end:])


def _dump_list_of_maps(items, ind):
    out = []
    for it in items:
        first = True
        for k, v in it.items():
            pre = " " * ind + ("- " if first else "  ")
            first = False
            if isinstance(v, list):
                out.append(pre + f"{k}:")
                out += [" " * (ind + 4) + "- " + _scalar(x) for x in v]
            else:
                out.append(pre + f"{k}: " + _scalar(v))
    return out


def apply_edits(text: str, edits: list[tuple[tuple, object]]) -> str:
    """Apply (path, value) edits and prove the parse changed exactly as intended."""
    before = yaml.safe_load(text)
    expected = copy.deepcopy(before)
    out = text
    for path, value in edits:
        if _get(expected, path) == value:
            continue
        _set(expected, path, value)
        out = yaml_replace(out, path, value)
    try:
        after = yaml.safe_load(out)
    except yaml.YAMLError as exc:
        raise PanelError("internal", f"The edit did not produce valid YAML ({exc}); nothing was saved.", 500) from None
    if after != expected:
        raise PanelError("internal", "The edit would change more than the fields you set; nothing was saved.", 500)
    return out


# ------------------------------------------------------------ validation
def _num(v, f):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
        raise PanelError("bad_value", f"{f['label']}: enter a number.")
    if f["type"] == "int":
        if isinstance(v, float) and not v.is_integer():
            raise PanelError("bad_value", f"{f['label']}: enter a whole number.")
        v = int(v)
    if not f["min"] <= v <= f["max"]:
        raise PanelError("bad_value", f"{f['label']}: must be from {f['min']} to {f['max']}.")
    return v


def _term(v, label, maxlen=MAX_TERM, pattern=None):
    if not isinstance(v, str):
        raise PanelError("bad_value", f"{label}: each entry must be text.")
    v = v.strip()
    if not v or len(v) > maxlen or _CTRL.search(v):
        raise PanelError("bad_value", f"{label}: '{v[:20]}' must be 1–{maxlen} characters with no control characters.")
    if pattern and not re.match(pattern, v):
        raise PanelError("bad_value", f"{label}: '{v}' is not a valid value.")
    return v


def _terms(lst, label, max_items, min_items=0, pattern=None, maxlen=MAX_TERM):
    if not isinstance(lst, list):
        raise PanelError("bad_value", f"{label}: expected a list.")
    out, seen = [], set()
    for x in lst:
        t = _term(x, label, maxlen, pattern)
        if t.lower() in seen:
            raise PanelError("bad_value", f"{label}: '{t}' is listed twice.")
        seen.add(t.lower())
        out.append(t)
    if not min_items <= len(out) <= max_items:
        raise PanelError("bad_value", f"{label}: between {min_items} and {max_items} entries.")
    return out


def clean_field(f, v):
    if f["type"] == "bool":
        if not isinstance(v, bool):
            raise PanelError("bad_value", f"{f['label']}: must be on or off.")
        return v
    if f["type"] in ("int", "float"):
        return _num(v, f)
    if f["type"] == "list":
        return _terms(v, f["label"], f["max_items"], f.get("min_items", 0), f.get("pattern"), f.get("max_len", MAX_TERM))
    raise PanelError("bad_value", "Unknown field type.")


def clean_topics(value) -> tuple[list[dict], list[str]]:
    if not isinstance(value, dict) or set(value) - {"topics", "muted_terms"}:
        raise PanelError("bad_value", "Expected topics and muted_terms.")
    topics = value.get("topics")
    if not isinstance(topics, list) or not 1 <= len(topics) <= MAX_TOPICS:
        raise PanelError("bad_value", f"Keep between 1 and {MAX_TOPICS} topics.")
    out, names = [], set()
    for i, t in enumerate(topics, 1):
        if not isinstance(t, dict) or set(t) - {"name", "weight", "keywords"}:
            raise PanelError("bad_value", f"Topic {i}: expected a name, a weight and keywords.")
        name = t.get("name")
        if not isinstance(name, str) or not TOPIC_NAME_RE.match(name.strip()):
            raise PanelError("bad_value", f"Topic {i}: the name must be 2–40 lowercase letters, digits or underscores.")
        name = name.strip()
        if name in names:
            raise PanelError("bad_value", f"Topic '{name}' is listed twice.")
        names.add(name)
        w = _num(t.get("weight"), {"label": f"Topic '{name}' weight", "type": "float", "min": 0.0, "max": 1.0})
        kws = _terms(t.get("keywords"), f"Topic '{name}' keywords", MAX_KEYWORDS, 1)
        out.append({"name": name, "weight": float(w), "keywords": kws})
    muted = _terms(value.get("muted_terms", []), "Muted terms", MAX_MUTED)
    return out, muted


# ------------------------------------------------------------ the model
class Params:
    def __init__(self, root: Path, journal, skills_validate):
        self.root = root
        self.journal = journal
        self.skills_validate = skills_validate

    def _read(self, rel):
        p = resolve_inside(self.root, clean_rel(rel))
        try:
            b = p.read_bytes()
        except FileNotFoundError:
            return p, None, None
        return p, b.decode("utf-8"), sha256_bytes(b)

    def groups(self) -> dict:
        groups = []
        path, text, sha = self._read(INTERESTS)
        tree, err = None, None
        if text is None:
            err = f"{INTERESTS} was not found."
        else:
            try:
                tree = yaml.safe_load(text)
            except yaml.YAMLError as exc:
                err = f"{INTERESTS} does not parse: {exc}"
            else:
                if not isinstance(tree, dict):
                    err = f"{INTERESTS} is empty or is not a set of keys."

        def grp(gid, title, fields, help_=None):
            g = {"id": gid, "title": title, "file": INTERESTS, "base_sha": sha, "help": help_}
            if err:
                return {**g, "error": err}
            val, fl = {}, []
            for f in fields:
                pub = {k: v for k, v in f.items() if k != "path"}
                try:
                    val[f["key"]] = _get(tree, f["path"])
                except KeyError:
                    pub = {**pub, "readonly": True, "reason": "Not in the file yet; add it in Skills first.", "display": "—"}
                fl.append(pub)
            return {**g, "value": val, "fields": fl}

        groups.append(grp("briefing.youtube", "YouTube in the brief", YT_FIELDS))
        rank = grp("briefing.ranking", "Ranking and duplicates", RANK_FIELDS)
        if not err:
            rank["fields"].append({"key": "history_window", "label": "Already-shown window", "type": "info", "readonly": True,
                                   "display": "7 days", "reason": "Set in code (engine/brief/history.py WINDOW_DAYS); changing it needs a reviewed change."})
        groups.append(rank)
        t = {"id": "briefing.topics", "title": "Topics", "file": INTERESTS, "base_sha": sha,
             "constraints": {"max_topics": MAX_TOPICS, "max_keywords": MAX_KEYWORDS, "max_muted": MAX_MUTED, "max_term_len": MAX_TERM}}
        if err:
            t["error"] = err
        else:
            t["value"] = {"topics": [{"name": x.get("name"), "weight": x.get("weight"), "keywords": list(x.get("keywords") or [])}
                                     for x in (tree.get("topics") or []) if isinstance(x, dict)],
                          "muted_terms": list(tree.get("muted_terms") or [])}
        groups.append(t)
        groups.append({"id": "briefing.channels", "title": "YouTube channels", "kind": "link", "target": "sources", "action": "Open Briefing › Sources",
                       "file": "data/briefing/youtube-channels.json", "help": "Add, remove or switch off the channels the brief reads."})
        vp, vtext, vsha = self._read(VOICE)
        groups.append({"id": "linkedin.voice", "title": "LinkedIn voice profile", "kind": "markdown", "file": VOICE, "base_sha": vsha,
                       "exists": vtext is not None, "value": {"text": vtext or ""},
                       "template": VOICE_TEMPLATE if (self.root / VOICE_TEMPLATE).is_file() else None,
                       "help": "Read by the LinkedIn desk at the start of every mode. Markdown, at most 64 KB."})
        return {"groups": groups}

    # -------------------------------------------------------------- edits
    def _plan(self, gid, value):
        """(rel, old_text_or_None, new_text, base_sha_now)."""
        if gid in ("briefing.youtube", "briefing.ranking", "briefing.topics"):
            path, text, sha = self._read(INTERESTS)
            if text is None:
                raise PanelError("not_found", f"{INTERESTS} was not found.", 404)
            try:
                tree = yaml.safe_load(text)
            except yaml.YAMLError as exc:
                raise PanelError("invalid", f"{INTERESTS} does not parse: {exc}", 422) from None
            if not isinstance(tree, dict):
                raise PanelError("invalid", f"{INTERESTS} is empty or is not a set of keys.", 422)
            if gid == "briefing.topics":
                topics, muted = clean_topics(value)
                edits = [(("topics",), topics), (("muted_terms",), muted)]
            else:
                fields = YT_FIELDS if gid == "briefing.youtube" else RANK_FIELDS
                if not isinstance(value, dict):
                    raise PanelError("bad_value", "Expected a set of fields.")
                unknown = set(value) - {f["key"] for f in fields} - {"history_window"}
                if unknown:
                    raise PanelError("bad_value", "Unknown fields: " + ", ".join(sorted(unknown)))
                edits = []
                for f in fields:
                    if f["key"] in value:
                        try:
                            _get(tree, f["path"])
                        except KeyError:
                            raise PanelError("bad_value", f"{f['label']} is not in the file yet.") from None
                        edits.append((f["path"], clean_field(f, value[f["key"]])))
            # keep the existing number type: an int stays an int
            fixed = []
            for p, v in edits:
                old = _get(tree, p)
                if isinstance(old, int) and not isinstance(old, bool) and isinstance(v, float) and v.is_integer():
                    v = int(v)
                if isinstance(old, float) and isinstance(v, int) and not isinstance(v, bool):
                    v = float(v)
                fixed.append((p, v))
            return INTERESTS, text, apply_edits(text, fixed), sha
        if gid == "linkedin.voice":
            path, text, sha = self._read(VOICE)
            if not isinstance(value, dict):
                raise PanelError("bad_value", "Expected the profile text.")
            if value.get("from_template"):
                if text is not None:
                    raise PanelError("exists", "The voice profile already exists.", 409)
                tp, ttext, _ = self._read(VOICE_TEMPLATE)
                if ttext is None:
                    raise PanelError("not_found", "The voice-profile template was not found.", 404)
                return VOICE, None, ttext, None
            new = encode_text(value.get("text")).decode("utf-8")
            if text is None:
                raise PanelError("not_found", "Create the voice profile from its template first.", 404)
            return VOICE, text, new, sha
        raise PanelError("bad_id", "Unknown parameter group.", 404)

    def _checks(self, rel, old, new):
        if rel == INTERESTS:
            return self.skills_validate(rel, old, new)
        size = len(new.encode("utf-8"))
        checks = [{"ok": size <= VOICE_CAP, "label": f"Size {size} B within {VOICE_CAP} B"}, {"ok": bool(new.strip()), "label": "Not empty"}]
        errors = [c["label"] for c in checks if not c["ok"]]
        return checks, errors, []

    def preview(self, gid, value, base_sha) -> dict:
        rel, old, new, cur = self._plan(gid, value)
        checks, errors, warnings = self._checks(rel, old, new)
        if base_sha != cur:
            errors.insert(0, "The file changed since you opened the form. Reload, then make your change again.")
        return {"path": rel, "changed": new != old, "diff": unified_diff(old or "", new, rel), "checks": checks,
                "errors": errors, "warnings": warnings, "size": len(new.encode("utf-8")),
                "cap": VOICE_CAP if rel == VOICE else None}

    def save(self, gid, value, base_sha) -> dict:
        rel, old, new, cur = self._plan(gid, value)
        _, errors, _ = self._checks(rel, old, new)
        if errors:
            raise PanelError("invalid", "Not saved: " + " ".join(errors), 422)
        if new == old:
            raise PanelError("unchanged", "Nothing changed.", 409)
        path = resolve_inside(self.root, clean_rel(rel))
        rec = self.journal.write_file(rel, path, new.encode("utf-8"), expect_sha=base_sha, op="create" if old is None else "save")
        return {"ok": True, "sha": rec["new_sha"], "record": rec["id"]}


# ------------------------------------------------------------ posting safety (read-only)
_CONST = {
    "max_window": (r"MAX_WINDOW\s*=\s*timedelta\(minutes=\d+\),\s*timedelta\(hours=(\d+)\)", "Longest ON window", "{} h"),
    "default_max": (r"DEFAULT_WINDOW,\s*DEFAULT_MAX,\s*HARD_MAX\s*=\s*\"[^\"]+\",\s*(\d+),\s*\d+", "Default actions per day", "{}"),
    "hard_max": (r"DEFAULT_WINDOW,\s*DEFAULT_MAX,\s*HARD_MAX\s*=\s*\"[^\"]+\",\s*\d+,\s*(\d+)", "Hard cap per day (any setting)", "{}"),
    "per_post": (r"PER_ACTION_DAILY\s*=\s*\{\"linkedin\.post\":\s*(\d+)\}", "LinkedIn posts per 24 h", "{}"),
    "min_gap": (r"MIN_GAP\s*=\s*timedelta\(seconds=(\d+)\)", "Minimum gap between submissions", "{} s"),
    "open_limit": (r"OPEN_LIMIT\s*=\s*timedelta\(minutes=(\d+)\)", "A click must be read back within", "{} min"),
}


def posting_safety(root: Path, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    tool = root / "vendor-skills" / "ego-browser" / "tools" / "autopost.py"
    tiers = root / "vendor-skills" / "ego-browser" / "tools" / "sites" / "tiers.json"
    caps = []
    try:
        src = tool.read_text(encoding="utf-8")
    except OSError:
        src = ""
    for _, (pat, label, fmt) in _CONST.items():
        m = re.search(pat, src)
        caps.append({"label": label, "value": fmt.format(m.group(1)) if m else "see autopost.py"})
    try:
        eligible = json.loads(tiers.read_text(encoding="utf-8")).get("autopost_eligible") or {}
        eligible = {str(k): str(v) for k, v in eligible.items()} if isinstance(eligible, dict) else {}
    except (OSError, ValueError):
        eligible = {}
    return {"switch": switch_state(root, now), "caps": caps, "eligible": eligible,
            "files": ["vendor-skills/ego-browser/tools/autopost.py", "vendor-skills/ego-browser/tools/sites/tiers.json", "data/ego-browser/autopost.json"]}


def switch_state(root: Path, now: datetime) -> dict:
    """Read-only view of data/ego-browser/autopost.json. Anything but a complete,
    unexpired ON record shows as OFF (the same rule autopost.py read_state uses)."""
    p = root / "data" / "ego-browser" / "autopost.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"on": False, "note": "No switch file: OFF by default."}
    except (OSError, ValueError):
        return {"on": False, "note": "The switch file is unreadable, so autopost treats it as OFF."}
    if not isinstance(data, dict) or data.get("enabled") is not True:
        return {"on": False, "note": "Switched off" + (": " + str(data.get("off_reason")) if isinstance(data, dict) and data.get("off_reason") else ".")}
    try:
        on_at = datetime.fromisoformat(str(data["on_at"]).replace("Z", "+00:00"))
        exp = datetime.fromisoformat(str(data["expires_at"]).replace("Z", "+00:00"))
        ok = (data.get("set_by") == "autopost.py on" and on_at.tzinfo and exp.tzinfo and on_at < exp <= on_at + timedelta(hours=24)
              and on_at <= now + timedelta(minutes=5) and isinstance(data.get("actions"), list))
    except (KeyError, ValueError, TypeError):
        ok = False
    if not ok:
        return {"on": False, "note": "The switch file is not a complete ON record, so autopost treats it as OFF."}
    if now >= exp:
        return {"on": False, "note": "Expired " + exp.strftime("%Y-%m-%d %H:%M UTC") + "."}
    return {"on": True, "expires_at": exp.strftime("%Y-%m-%dT%H:%M:%SZ"), "actions": [str(a) for a in data["actions"]],
            "max_per_day": data.get("max_per_day"), "note": "Run autopost.py status for the authoritative answer."}
