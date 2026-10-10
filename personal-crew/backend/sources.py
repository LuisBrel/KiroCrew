"""Briefing source switches and the sources Luis adds: data/briefing/source-overrides.json.

Contract shared with the briefing loader (worker F, round 13 scope add, 2026-10-02):
schema ``skills/briefing/references/source-overrides.schema.json``, fixture
``skills/briefing/tests/fixtures/source-overrides.json``, loader
``skills/briefing/scripts/engine/brief/source_overrides.py``.

  {"schema": 1,
   "toggles": {"<registry id>": true | false},
   "added": [{"id": "luis-<slug>", "name": "…", "category": "<registry category>",
              "kind": "rss" | "atom" | "github_releases" | "web",
              "url": "https://…", "enabled": true, "added_at": "<ISO>"}]}

Written here, read there. The rules below mirror the loader's ``validate()`` (a test
checks both accept and refuse the same documents):

* a switch names an EXISTING registry id; an ``unavailable`` source cannot be turned
  on; YouTube sources are switched in youtube-channels.json; a source the brief has
  no fetcher for is not switchable (it would change nothing)
* an added source is public https (no credentials, local names or private IPs, no
  YouTube), has an id ``luis-<slug>``, a registry category other than youtube, and
  does not repeat a registry or added address (a GitHub repo counts once, as a page
  or as its releases feed); a github_releases source is filed under github_releases
* at most 200 added; a switch equal to the registry default is dropped, so the file
  holds only Luis's changes
* atomic writes; a whole-file problem is shown as registry defaults plus a warning and
  the file is never overwritten; a bad entry is shown as skipped, as the brief does
* no network: nothing here fetches a URL
"""
from __future__ import annotations

import ipaddress
import json
import re
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .core import PanelError, atomic_write, json_schema_problems, lock_for, plan, sha256_bytes

SCHEMA = 1
REL = "data/briefing/source-overrides.json"
SCHEMA_REL = "skills/briefing/references/source-overrides.schema.json"
REGISTRY_REL = "skills/briefing/config/source-registry.yaml"
PROPOSALS_REL = "data/briefing/proposals"
ADDED_MAX = 200
NAME_MAX = 120
URL_MAX = 2048
KINDS = ("rss", "atom", "github_releases", "web")
FIELDS = ("id", "name", "category", "kind", "url", "enabled", "added_at")
ID_RE = re.compile(r"^luis-[a-z0-9-]{3,60}$")
TOGGLE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
# Same pattern as the loader: a repo page, its .git, /releases or /releases.atom.
GH_REPO_RE = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/releases(?:\.atom)?)?/?$")
PRIVATE_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")
BLOCKS = {"hackernews", "arxiv", "github-trending", "hf-models"}
_REDDIT_RE = re.compile(r"^https://(?:www\.)?reddit\.com/r/([A-Za-z0-9_]+)/")
_CTRL = re.compile(r"[\x00-\x1f\x7f]")
_FEED = re.compile(r"(\.xml|\.rss|/feed/?|/rss/?|feeds?\.)", re.I)
_ATOM = re.compile(r"(\.atom|/atom/?)(\?|$)", re.I)
# Discover's fetch values -> the kinds an added source may have.
FETCH_TO_KIND = {"rss": "rss", "atom": "atom", "page": "web"}
LOCKED_REASONS = {
    "unavailable": "Unavailable: the source no longer publishes a readable feed, so it cannot be turned on.",
    "youtube": "YouTube channels are switched under YouTube channels above.",
    "no_fetcher": "Read by hand: the brief has no fetcher for it, so a switch would change nothing.",
}
URL_REASONS = {
    "url_missing_or_too_long": f"Paste the source's address (https://…, at most {URL_MAX} characters).",
    "url_unparseable": "That is not a web address.",
    "not_https": "Only https:// addresses are accepted.",
    "credentials_in_url": "Paste the plain address, without a user name or password.",
    "private_host": "Use a public web address, not a local or internal name.",
    "no_public_host": "Use a public web address.",
    "private_address": "Use a public web address, not a private or loopback IP.",
    "youtube_uses_channel_file": "YouTube channels go in the YouTube channels list above.",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso(value) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def norm_url(url: str) -> str:
    """Host + path, case-folded, no www., no trailing slash (the loader's and Discover's rule)."""
    try:
        parts = urllib.parse.urlsplit((url or "").strip())
    except ValueError:
        return ""
    return f"{(parts.hostname or '').casefold().removeprefix('www.')}{parts.path.rstrip('/').casefold()}"


def github_repo(url: str) -> str | None:
    m = GH_REPO_RE.match((url or "").strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


def dup_key(url: str) -> str:
    """What two sources must not share: the repo for GitHub (page or releases feed), else the URL."""
    repo = github_repo(url)
    return f"github:{repo.casefold()}" if repo else norm_url(url)


def _host(url: str) -> str:
    try:
        return (urllib.parse.urlsplit(url).hostname or "").casefold()
    except ValueError:
        return ""


def is_youtube(url: str) -> bool:
    h = _host(url)
    return h == "youtube.com" or h.endswith(".youtube.com") or h == "youtu.be"


def url_problem(url) -> str | None:
    """Why ``url`` may not be read as an added source (the loader's url_problem), or None."""
    if not isinstance(url, str) or not url.strip() or len(url) > URL_MAX:
        return "url_missing_or_too_long"
    try:
        parts = urllib.parse.urlsplit(url.strip())
        host = (parts.hostname or "").casefold()
    except ValueError:
        return "url_unparseable"
    if parts.scheme != "https":
        return "not_https"
    if parts.username or parts.password:
        return "credentials_in_url"
    if host == "localhost" or host.endswith(PRIVATE_SUFFIXES):
        return "private_host"
    if not host or "." not in host:
        return "no_public_host"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        return "private_address"
    if is_youtube(url):
        return "youtube_uses_channel_file"
    return None


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").casefold()).strip("-")


def infer_kind(url: str) -> str:
    if github_repo(url):
        return "github_releases"
    if _ATOM.search(url):
        return "atom"
    if _FEED.search(url):
        return "rss"
    return "web"


def feed_target(src: dict) -> str:
    """How the brief reads a registry source (mirrors the loader's feed_target)."""
    url = str(src.get("url") or "")
    if src.get("collector"):
        return "collector"
    if src.get("category") == "youtube":
        return "youtube"
    if src.get("id") in BLOCKS:
        return "block"
    if src.get("category") == "github_releases" and github_repo(url):
        return "repo"
    if _REDDIT_RE.match(url):
        return "subreddit"
    if src.get("fetch") in ("rss", "atom"):
        return "rss"
    return "none"


def clean_url(raw, kind: str) -> str:
    """A public https URL for ``kind``; refuses everything else with a plain reason."""
    if not isinstance(raw, str) or not raw.strip():
        raise PanelError("bad_url", "Paste the source's address (https://…).")
    s = raw.strip()
    if re.search(r"\s", s) or _CTRL.search(s):
        raise PanelError("bad_url", "An address has no spaces.")
    problem = url_problem(s)
    if problem == "youtube_uses_channel_file":
        raise PanelError("youtube", URL_REASONS[problem])
    if problem:
        raise PanelError("bad_url", URL_REASONS[problem])
    u = urllib.parse.urlsplit(s)
    try:
        port = u.port
    except ValueError:
        raise PanelError("bad_url", "That is not a web address.") from None
    if port:
        raise PanelError("bad_url", "Paste the plain address, without a port.")
    if kind == "github_releases":
        repo = github_repo(s)
        if not repo:
            raise PanelError("bad_url", "GitHub releases need https://github.com/<owner>/<repo> (or …/releases).")
        return f"https://github.com/{repo}"
    return urllib.parse.urlunsplit(("https", u.netloc, u.path, u.query, ""))


def clean_name(raw, fallback: str) -> str:
    if raw is None or raw == "":
        return fallback[:NAME_MAX]
    if not isinstance(raw, str):
        raise PanelError("bad_name", "The name must be text.")
    name = _CTRL.sub("", raw).strip()
    if len(name) > NAME_MAX:
        raise PanelError("bad_name", f"The name is at most {NAME_MAX} characters.")
    return name or fallback[:NAME_MAX]


def shape_problem(doc) -> str | None:
    """A whole-file problem: the brief then uses the registry defaults."""
    if not isinstance(doc, dict):
        return "not an object"
    if set(doc) - {"schema", "toggles", "added"}:
        return "unknown top-level keys"
    if type(doc.get("schema")) is not int or doc["schema"] != SCHEMA:
        return f"schema must be {SCHEMA}"
    if not isinstance(doc.get("toggles"), dict):
        return "'toggles' must be an object"
    if not isinstance(doc.get("added"), list):
        return "'added' must be a list"
    return None


def entry_problem(e, categories) -> str | None:
    """Why one added entry is unusable on its own (duplicates are checked in check_added)."""
    if not isinstance(e, dict):
        return "not an object"
    missing = [f for f in FIELDS if f not in e]
    if missing:
        return "missing " + ", ".join(missing)
    if set(e) - set(FIELDS):
        return "unknown keys"
    if not (isinstance(e["id"], str) and ID_RE.match(e["id"])):
        return "id must be luis-<3-60 of a-z 0-9 ->"
    if not (isinstance(e["name"], str) and e["name"].strip() and len(e["name"]) <= NAME_MAX):
        return "bad name"
    if e["category"] not in categories or e["category"] == "youtube":
        return "not a registry category"
    if e["kind"] not in KINDS:
        return "kind must be one of " + ", ".join(KINDS)
    problem = url_problem(e["url"])
    if problem:
        return URL_REASONS[problem]
    if e["kind"] == "github_releases":
        if not github_repo(e["url"]):
            return "GitHub releases need a https://github.com/<owner>/<repo> address"
        if e["category"] != "github_releases":
            return "GitHub releases belong in the github_releases category"
    if not isinstance(e["enabled"], bool):
        return "enabled must be true or false"
    if not _iso(e["added_at"]):
        return "added_at is not an ISO timestamp"
    return None


def check_added(doc, reg: dict) -> list[tuple[dict, str | None]]:
    """Every added entry with its problem (None = usable), in file order (the loader's rule)."""
    sources = [s for s in reg.get("sources") or [] if isinstance(s, dict) and s.get("id")]
    categories = set(reg.get("categories") or {})
    reg_ids = {str(s["id"]) for s in sources}
    owner: dict[str, str] = {}
    for s in sources:
        if isinstance(s.get("url"), str):
            owner.setdefault(dup_key(s["url"]), str(s["id"]))
    seen: set[str] = set()
    out = []
    for i, e in enumerate((doc or {}).get("added") or []):
        problem = "over the limit of 200" if i >= ADDED_MAX else entry_problem(e, categories)
        if problem is None and (e["id"] in seen or e["id"] in reg_ids):
            problem = "duplicate id"
        if problem is None:
            k = dup_key(e["url"])
            if k in owner:
                problem = f"same address as '{owner[k]}'"
            else:
                owner[k] = e["id"]
                seen.add(e["id"])
        out.append((e if isinstance(e, dict) else {}, problem))
    return out


def validate_doc(doc, reg: dict) -> list[str]:
    """Every reason ``doc`` may not be written ([] = valid). Mirrors the loader's validate()."""
    shape = shape_problem(doc)
    if shape:
        return [shape]
    errs = [f"switch '{k}': bad id" for k in doc["toggles"] if not (isinstance(k, str) and TOGGLE_ID_RE.match(k))]
    errs += [f"switch '{k}': not true or false" for k, v in doc["toggles"].items() if not isinstance(v, bool)]
    errs += [f"added source {i + 1} ({e.get('id') or '?'}): {p}" for i, (e, p) in enumerate(check_added(doc, reg)) if p]
    return errs


def empty_doc() -> dict:
    return {"schema": SCHEMA, "toggles": {}, "added": []}


class Sources:
    def __init__(self, root: Path):
        self.root = root
        self.path = root / REL
        self.registry_path = root / REGISTRY_REL

    # ------------------------------------------------------------------ registry
    def registry(self) -> dict:
        try:
            reg = yaml.safe_load(self.registry_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            reg = None
        if not isinstance(reg, dict) or not isinstance(reg.get("sources"), list):
            raise PanelError("no_registry", f"{REGISTRY_REL} was not found or does not parse.", 404)
        return reg

    @staticmethod
    def _by_id(reg: dict) -> dict[str, dict]:
        return {str(s["id"]): s for s in reg["sources"] if isinstance(s, dict) and s.get("id")}

    @staticmethod
    def locked(src: dict) -> str | None:
        target = feed_target(src)
        if target == "youtube":
            return "youtube"
        if src.get("status") == "unavailable":
            return "unavailable"
        if target == "none":
            return "no_fetcher"
        return None

    # ------------------------------------------------------------------ io
    def _load(self) -> tuple[dict | None, str | None]:
        """(doc, problem). Missing file: the empty document. Whole-file problem: (None, why)."""
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return empty_doc(), None
        if len(raw) > 512_000:
            return None, "the file is too large"
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            return None, f"it is not valid JSON ({exc})"
        shape = shape_problem(doc)
        return (None, shape) if shape else (doc, None)

    def _encode(self, doc: dict, reg: dict) -> bytes:
        errs = validate_doc(doc, reg) + (json_schema_problems(self.root, SCHEMA_REL, doc) or [])
        if errs:
            raise PanelError("invalid", "Not saved: " + "; ".join(errs[:5]) +
                             ". Fix or remove that entry first (the brief skips it until then).", 422)
        return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    def _change(self, fn, dry: bool):
        """Load, apply ``fn(doc, registry)``, validate the WHOLE result, then write (or diff when dry)."""
        with lock_for(self.path):
            before = self.path.read_bytes() if self.path.is_file() else None
            doc, problem = self._load()
            if doc is None:
                raise PanelError("malformed", f"{REL} could not be used ({problem}). Nothing was changed; the brief "
                                 "uses the registry defaults until you fix or delete the file.", 409)
            reg = self.registry()
            fn(doc, reg)
            data = self._encode(doc, reg)
            if dry:
                return plan(REL, before, data)
            atomic_write(self.root, self.path, data)
        return self.view()

    def sha(self) -> str | None:
        try:
            return sha256_bytes(self.path.read_bytes())
        except FileNotFoundError:
            return None

    # ------------------------------------------------------------------ view
    def view(self) -> dict:
        """What the brief will read: the registry, your switches, your added sources, and warnings."""
        reg = self.registry()
        with lock_for(self.path):
            doc, problem = self._load()
        warnings = []
        if doc is None:
            warnings.append(f"{REL} could not be used ({problem}). The registry defaults are shown and used; "
                            "fix the file or delete it to start again. The page will not overwrite it.")
            doc = empty_doc()
        by_id = self._by_id(reg)
        toggles = doc["toggles"]
        rows = []
        for sid, s in by_id.items():
            default_on = s.get("status") == "enabled"
            lock = self.locked(s)
            t = toggles.get(sid) if isinstance(toggles.get(sid), bool) else None
            on = t if (t is not None and lock is None) else default_on
            if lock == "unavailable":
                on = False
            note = "Fetched only once its live capture exists." if (on and feed_target(s) == "collector") else None
            rows.append({"id": sid, "name": str(s.get("name") or sid), "category": s.get("category"),
                         "fetch": s.get("fetch"), "url": s.get("url"), "status": s.get("status"),
                         "default_on": default_on, "toggle": t if lock is None else None, "on": on,
                         "locked": lock, "reason": LOCKED_REASONS.get(lock or ""), "note": note})
        for sid, v in toggles.items():
            s = by_id.get(sid)
            if not isinstance(v, bool):
                warnings.append(f"The switch for '{sid}' is ignored: it is not true or false.")
            elif s is None:
                warnings.append(f"The switch for '{sid}' is ignored: that source is no longer in the registry.")
            elif self.locked(s) == "unavailable" and v:
                warnings.append(f"'{sid}' is switched on but is unavailable, so it stays off.")
            elif self.locked(s) == "youtube":
                warnings.append(f"The switch for '{sid}' is ignored: YouTube channels are switched in the channel list.")
            elif self.locked(s) == "no_fetcher":
                warnings.append(f"The switch for '{sid}' changes nothing: the brief has no fetcher for it.")
        added = []
        for e, prob in check_added(doc, reg):
            if prob:
                warnings.append(f"Your source '{e.get('name') or e.get('id') or '?'}' is skipped by the brief: {prob}.")
            added.append({**{k: e.get(k) for k in FIELDS}, "on": prob is None and e.get("enabled") is True, "problem": prob})
        cats = dict(reg.get("categories") or {})
        return {"path": REL, "schema_file": SCHEMA_REL if (self.root / SCHEMA_REL).is_file() else None,
                "categories": cats, "addable_categories": [k for k in cats if k != "youtube"],
                "kinds": list(KINDS), "sources": rows, "added": added, "limit": ADDED_MAX,
                "warnings": warnings, "malformed": problem is not None,
                "counts": {"on": sum(r["on"] for r in rows) + sum(1 for e in added if e["on"]),
                           "registry": len(rows), "added": len(added),
                           "changed": sum(1 for r in rows if r["toggle"] is not None)}}

    # ------------------------------------------------------------------ edits
    def set_toggle(self, sid, on, dry: bool = False):
        if not isinstance(on, bool):
            raise PanelError("bad_value", "on must be true or false.")
        if not isinstance(sid, str) or not TOGGLE_ID_RE.match(sid):
            raise PanelError("bad_id", "Unknown source.")

        def go(doc, reg):
            s = self._by_id(reg).get(sid)
            if s is None:
                if ID_RE.match(sid):
                    raise PanelError("not_registry", "That is a source you added; use its own switch.", 409)
                raise PanelError("not_found", f"'{sid}' is not in the registry.", 404)
            lock = self.locked(s)
            if lock == "youtube" or lock == "no_fetcher" or (lock == "unavailable" and on):
                raise PanelError(lock, LOCKED_REASONS[lock], 409)
            if on == (s.get("status") == "enabled"):
                doc["toggles"].pop(sid, None)      # back to the registry default
            else:
                doc["toggles"][sid] = on
        return self._change(go, dry)

    def add(self, name, url, category, kind=None, dry: bool = False):
        if kind in (None, ""):
            kind = infer_kind(url if isinstance(url, str) else "")
        if kind not in KINDS:
            raise PanelError("bad_kind", "Choose RSS, Atom, GitHub releases or Web page.")
        clean = clean_url(url, kind)
        label = clean_name(name, github_repo(clean) or _host(clean).removeprefix("www."))
        if kind == "github_releases":
            category = "github_releases"         # the only category the brief accepts for a repo
        if not isinstance(category, str) or not category:
            raise PanelError("bad_category", "Choose a category.")

        def go(doc, reg):
            cats = reg.get("categories") or {}
            if category == "youtube":
                raise PanelError("youtube", URL_REASONS["youtube_uses_channel_file"], 409)
            if category not in cats:
                raise PanelError("bad_category", "Choose one of the registry's categories.")
            if len(doc["added"]) >= ADDED_MAX:
                raise PanelError("limit", f"You already added {ADDED_MAX} sources, the limit. Remove one first.", 409)
            key = dup_key(clean)
            for s in reg["sources"]:
                if isinstance(s, dict) and isinstance(s.get("url"), str) and dup_key(s["url"]) == key:
                    raise PanelError("duplicate", f"That address is already in the registry as '{s.get('id')}'.", 409)
            for e in doc["added"]:
                if isinstance(e, dict) and isinstance(e.get("url"), str) and dup_key(e["url"]) == key:
                    raise PanelError("duplicate", f"You already added that address as '{e.get('name')}'.", 409)
            taken = set(self._by_id(reg)) | {e.get("id") for e in doc["added"] if isinstance(e, dict)}
            base = slug(label)[:55].strip("-")
            if len(base) < 3:
                base = slug(_host(clean).removeprefix("www."))[:55].strip("-")
            if len(base) < 3:
                base = "source"
            sid, n = "luis-" + base, 2
            while sid in taken:
                sid = f"luis-{base[:52].strip('-')}-{n}"
                n += 1
            doc["added"].append({"id": sid, "name": label, "category": category, "kind": kind, "url": clean,
                                 "enabled": True, "added_at": now_iso()})
        return self._change(go, dry)

    def _find_added(self, doc, sid) -> int:
        if not isinstance(sid, str) or not ID_RE.match(sid):
            raise PanelError("bad_id", "Only sources you added can be changed here; registry sources are switched off.")
        for i, e in enumerate(doc["added"]):
            if isinstance(e, dict) and e.get("id") == sid:
                return i
        raise PanelError("not_found", "That source is not in your added list.", 404)

    def remove(self, sid, dry: bool = False):
        return self._change(lambda doc, _reg: doc["added"].pop(self._find_added(doc, sid)), dry)

    def set_added_enabled(self, sid, on, dry: bool = False):
        if not isinstance(on, bool):
            raise PanelError("bad_value", "on must be true or false.")

        def go(doc, _reg):
            doc["added"][self._find_added(doc, sid)]["enabled"] = on
        return self._change(go, dry)

    # ------------------------------------------------------------------ discover
    def proposals(self) -> list[dict]:
        """Discover-mode proposals saved by discover_sources.py (read-only)."""
        d = self.root / PROPOSALS_REL
        if not d.is_dir() or d.is_symlink():
            return []
        out = []
        for f in sorted(d.iterdir())[:50]:
            if not f.is_file() or f.is_symlink() or not re.match(r"^[a-z0-9][a-z0-9-]{0,80}\.json$", f.name):
                continue
            try:
                if f.stat().st_size > 512_000:
                    continue
                data = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                out.append({"file": f.name, "topic": f.name, "error": "not valid JSON", "rows": []})
                continue
            if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
                continue
            rows = []
            for r in data["rows"][:100]:
                if not isinstance(r, dict) or not isinstance(r.get("url"), str):
                    continue
                reasons = [str(x)[:200] for x in (r.get("reasons") or []) if isinstance(x, (str, int, float))][:8]
                rows.append({"name": str(r.get("name") or r["url"])[:NAME_MAX], "url": r["url"][:URL_MAX],
                             "fetch": str(r.get("fetch") or ""), "score": r.get("score") if isinstance(r.get("score"), int) else None,
                             "propose": r.get("propose") is True, "reasons": reasons,
                             "excluded": next((x for x in reasons if x.startswith("excluded")), None)})
            out.append({"file": f.name, "topic": str(data.get("topic") or f.stem)[:200],
                        "scored_on": str(data.get("scored_on") or "")[:20], "rows": rows})
        return out

    def proposal_row(self, file, url) -> dict:
        if not isinstance(file, str) or not re.match(r"^[a-z0-9][a-z0-9-]{0,80}\.json$", file):
            raise PanelError("bad_file", "Unknown proposal.")
        for p in self.proposals():
            if p["file"] == file:
                for r in p["rows"]:
                    if isinstance(url, str) and norm_url(r["url"]) == norm_url(url):
                        return r
                raise PanelError("not_found", "That address is not in the proposal.", 404)
        raise PanelError("not_found", "That proposal is not there any more.", 404)
