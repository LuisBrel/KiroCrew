"""Luis's source switches: ``<app>/data/briefing/source-overrides.json``.

A shared contract with the dashboard panel that edits it. The schema lives in
``references/source-overrides.schema.json`` and the fixture in
``tests/fixtures/source-overrides.json``; both sides validate against them.

    {"schema": 1,
     "toggles": {"<registry id>": true | false},
     "added": [{"id": "luis-<slug>", "name": "...", "category": "<registry category>",
                "kind": "rss" | "atom" | "github_releases" | "web",
                "url": "https://...", "enabled": true, "added_at": "<ISO>"}]}

Merge rules (``apply_overrides``). They run in memory on every brief run; the
registry and ``interests.yaml`` on disk are never changed, so the registry
drift test never sees a user source:

* a toggle names an existing registry id. An unknown id, a value that is not
  true or false, and turning ON an ``unavailable`` source are ignored with a
  warning. YouTube ids are ignored with a warning too: channels live in
  ``youtube-channels.json``;
* a toggle switches what the run fetches: a feed in ``feeds.rss``, a repo in
  ``feeds.github_releases.repos``, a subreddit, a whole block (``hackernews``,
  ``arxiv``, ``github-trending``, ``hf-models``) or a registry collector. A
  collector turned on is still not fetched until its live capture exists;
* an added source must be public https, carry an id ``luis-<slug>``, use a
  registry category other than ``youtube``, and not repeat the URL of any
  registry source or earlier added source (a GitHub repo counts once, as a feed
  or as a page). At most ``MAX_ADDED``. A bad entry is skipped with a warning;
  the rest of the file still applies;
* added sources are read by the same fetchers (rss/atom: the RSS loop;
  github_releases: the releases loop; web: the ``lab_news`` collector, keeping
  links under the page's own path) and counted by the same 3-failure health rule;
* a missing file, unreadable JSON or a wrong top-level shape means registry
  defaults plus a warning, never a crash. The brief never writes this file;
  only the panel does (``write_atomic`` / ``add_source``).
"""

from __future__ import annotations

import copy
import ipaddress
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from engine.brief.youtube_channels import is_iso, write_json_atomic

SCHEMA_VERSION = 1
MAX_ADDED = 200
ADDED_ID_RE = re.compile(r"^luis-[a-z0-9-]{3,60}$")
TOGGLE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
KINDS = ("rss", "atom", "github_releases", "web")
NAME_MAX = 120
URL_MAX = 2048
WEB_MAX_ITEMS = 5
_TOP = ("schema", "toggles", "added")
_FIELDS = ("id", "name", "category", "kind", "url", "enabled", "added_at")
# Registry ids that switch a whole feeds block on or off.
BLOCKS = {"hackernews": "hackernews", "arxiv": "arxiv", "github-trending": "github_trending",
          "hf-models": "huggingface"}
# Registry category -> the item category the ranker and the renderer use
# (same values as interests.yaml and the registry collectors).
ITEM_CATEGORY = {
    "ai_labs": "ai", "ai_news": "ai", "research": "research", "github_trending": "github",
    "github_releases": "releases", "huggingface": "ai", "community": "ai", "newsletters": "newsletters",
    "benchmarks": "ai", "tech": "engineering", "security": "security", "world": "world",
    "economy": "economy", "health": "health", "local": "local",
}
LEAD_CATEGORIES = ("community",)  # tier 3: leads only, never cited (R12-B-D4)
_GH_REPO_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/releases(?:\.atom)?)?/?$")
_REDDIT_RE = re.compile(r"^https://(?:www\.)?reddit\.com/r/([A-Za-z0-9_]+)/")
_PRIVATE_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")


# ------------------------------------------------------------------ small helpers
def _safe(value: object, limit: int = 64) -> str:
    """A user-supplied string made safe to put inside a warning code."""
    return re.sub(r"[^A-Za-z0-9._@/-]", "_", str(value))[:limit] or "_"


def norm_url(url: str) -> str:
    """Host without ``www.`` plus path without a trailing slash, case-folded."""
    parts = urlsplit((url or "").strip())
    return f"{(parts.hostname or '').casefold().removeprefix('www.')}{parts.path.rstrip('/').casefold()}"


def github_repo(url: str) -> str | None:
    """``owner/repo`` for a GitHub repo page or its releases feed, else None."""
    match = _GH_REPO_RE.match((url or "").strip())
    return f"{match.group(1)}/{match.group(2)}" if match else None


def dup_key(url: str) -> str:
    """What two sources must not share: the repo for GitHub, else the normalised URL."""
    repo = github_repo(url)
    return f"github:{repo.casefold()}" if repo else norm_url(url)


def url_problem(url: object) -> str | None:
    """Why ``url`` may not be fetched as a user-added source, or None when it may."""
    if not isinstance(url, str) or not url.strip() or len(url) > URL_MAX:
        return "url_missing_or_too_long"
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").casefold()
    except ValueError:
        return "url_unparseable"
    if parts.scheme != "https":
        return "not_https"
    if parts.username or parts.password:
        return "credentials_in_url"
    if host == "localhost" or host.endswith(_PRIVATE_SUFFIXES):
        return "private_host"
    if not host or "." not in host:
        return "no_public_host"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        return "private_address"
    if host == "youtube.com" or host.endswith(".youtube.com") or host == "youtu.be":
        return "youtube_uses_channel_file"
    return None


def web_link_pattern(url: str) -> str:
    """Article links a ``web`` source keeps: same host, under the page's own path.

    ``https://x.org/blog`` keeps ``/blog/<anything>``; a site root keeps paths of
    two or more segments, which skips one-segment links such as ``/about``.
    """
    path = urlsplit(url).path.rstrip("/")
    if path:
        return "^" + re.escape(path) + r"/[^?#]*[^/?#]"
    return r"^/[^?#]+/[^/?#]+"


# ------------------------------------------------------------------ reading
def _shape_problem(doc: Any) -> str | None:
    if not isinstance(doc, dict):
        return "not_an_object"
    if set(doc) - set(_TOP):
        return "unknown_top_level_keys"
    schema = doc.get("schema")
    if type(schema) is not int or schema != SCHEMA_VERSION:
        return "schema_version"
    if not isinstance(doc.get("toggles"), dict):
        return "toggles_not_an_object"
    if not isinstance(doc.get("added"), list):
        return "added_not_a_list"
    return None


def load(path: Path | None) -> tuple[dict[str, Any] | None, list[str]]:
    """(document or None, warnings). Read-only, never raises for a bad file.

    ``path`` None means no overrides at all (offline callers and tests) and
    gives no warning. None as the document means "registry defaults".
    """
    if path is None:
        return None, []
    path = Path(path)
    if not path.exists():
        return None, ["source_overrides_missing:using_registry_defaults"]
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, [f"source_overrides_invalid:{type(exc).__name__}:using_registry_defaults"]
    problem = _shape_problem(doc)
    if problem:
        return None, [f"source_overrides_invalid:{problem}:using_registry_defaults"]
    return doc, []


def entry_problem(entry: Any, categories: set[str]) -> str | None:
    """Why one added entry is unusable on its own (duplicates are checked separately)."""
    if not isinstance(entry, dict):
        return "not_an_object"
    missing = [f for f in _FIELDS if f not in entry]
    if missing:
        return "missing_" + "_".join(missing)
    if set(entry) - set(_FIELDS):
        return "unknown_keys"
    if not (isinstance(entry["id"], str) and ADDED_ID_RE.match(entry["id"])):
        return "bad_id"
    name = entry["name"]
    if not (isinstance(name, str) and name.strip() and len(name) <= NAME_MAX):
        return "bad_name"
    if entry["category"] not in categories or entry["category"] == "youtube":
        return "bad_category"
    if entry["kind"] not in KINDS:
        return "bad_kind"
    problem = url_problem(entry["url"])
    if problem:
        return problem
    if entry["kind"] == "github_releases":
        if not github_repo(entry["url"]):
            return "not_a_github_repo_url"
        if entry["category"] != "github_releases":
            return "github_releases_needs_its_category"
    if not isinstance(entry["enabled"], bool):
        return "enabled_not_boolean"
    if not is_iso(entry["added_at"]):
        return "added_at_not_iso"
    return None


def _registry_sources(registry: dict[str, Any]) -> list[dict[str, Any]]:
    return [s for s in registry.get("sources") or [] if isinstance(s, dict) and s.get("id")]


def check_added(doc: dict[str, Any] | None, registry: dict[str, Any]) -> list[tuple[dict, str | None]]:
    """Every added entry with its problem (None = usable), in file order.

    Duplicates: the first entry holding an id or a URL keeps it; a disabled
    entry still holds its URL. Entries past ``MAX_ADDED`` get ``over_limit``.
    """
    if not doc:
        return []
    sources = _registry_sources(registry)
    categories = set(registry.get("categories") or {})
    registry_ids = {str(s["id"]) for s in sources}
    owner: dict[str, str] = {}
    for source in sources:
        if isinstance(source.get("url"), str):
            owner.setdefault(dup_key(source["url"]), str(source["id"]))
    seen_ids: set[str] = set()
    out: list[tuple[dict, str | None]] = []
    for index, entry in enumerate(doc.get("added") or []):
        problem = "over_limit" if index >= MAX_ADDED else entry_problem(entry, categories)
        if problem is None and (entry["id"] in seen_ids or entry["id"] in registry_ids):
            problem = "duplicate_id"
        if problem is None:
            key = dup_key(entry["url"])
            if key in owner:
                problem = f"duplicate_of:{_safe(owner[key])}"
            else:
                owner[key] = entry["id"]
                seen_ids.add(entry["id"])
        out.append((entry if isinstance(entry, dict) else {}, problem))
    return out


def _added_label(entry: dict, index: int) -> str:
    value = entry.get("id")
    return _safe(value) if isinstance(value, str) and value else f"added[{index}]"


# ------------------------------------------------------------------ merging
def feed_target(source: dict[str, Any]) -> tuple[str, str | None]:
    """How the live run reads a registry source: (kind of switch, its reference)."""
    url = str(source.get("url") or "")
    if source.get("collector"):
        return "collector", None
    if source.get("category") == "youtube":
        return "youtube", None
    if source.get("id") in BLOCKS:
        return "block", BLOCKS[str(source["id"])]
    if source.get("category") == "github_releases" and github_repo(url):
        return "repo", github_repo(url)
    reddit = _REDDIT_RE.match(url)
    if reddit:
        return "subreddit", reddit.group(1)
    if source.get("fetch") in ("rss", "atom"):
        return "rss", url
    return "none", None


def _list_block(feeds: dict[str, Any], block: str, key: str) -> tuple[dict | None, list | None]:
    current = feeds.get(block)
    if current is None:
        current = {"enabled": False, key: []}
        feeds[block] = current
    if not isinstance(current, dict):
        return None, None
    values = current.get(key)
    if not isinstance(values, list):
        values = []
        current[key] = values
    return current, values


def _switch_list(feeds, block, key, value, on, sid, warnings) -> None:
    current, values = _list_block(feeds, block, key)
    if current is None:
        return
    present = [v for v in values if isinstance(v, str) and v.casefold() == value.casefold()]
    if not on:
        values[:] = [v for v in values if v not in present]
        return
    if not present:
        values.append(value)
    if current.get("enabled") is not True:
        if len(values) == 1:          # the block had nothing else in it: switch it on for this one
            current["enabled"] = True
        else:
            warnings.append(f"source_override_block_off:{sid}:feeds.{block}")


def _switch(feeds: dict, source: dict, target: str, ref: str | None, on: bool, warnings: list[str]) -> None:
    sid = str(source["id"])
    if target == "collector":
        source["status"] = "enabled" if on else "off"
    elif target == "block":
        block = feeds.get(ref)
        if isinstance(block, dict):
            block["enabled"] = on
        else:
            feeds[ref] = {"enabled": on}
    elif target == "repo":
        _switch_list(feeds, "github_releases", "repos", ref, on, sid, warnings)
    elif target == "subreddit":
        _switch_list(feeds, "reddit", "subreddits", ref, on, sid, warnings)
    elif target == "rss":
        rss = feeds.get("rss")
        if not isinstance(rss, list):
            rss = []
            feeds["rss"] = rss
        key = norm_url(ref or "")
        present = any(isinstance(f, dict) and norm_url(str(f.get("url") or "")) == key for f in rss)
        if not on:
            rss[:] = [f for f in rss if not (isinstance(f, dict) and norm_url(str(f.get("url") or "")) == key)]
        elif not present:
            rss.append({"url": ref, "label": str(source.get("name") or sid),
                        "category": ITEM_CATEGORY.get(str(source.get("category")), "other")})


def _add(feeds: dict, registry: dict, entry: dict, warnings: list[str]) -> None:
    kind, sid = entry["kind"], entry["id"]
    lead = entry["category"] in LEAD_CATEGORIES
    category = ITEM_CATEGORY.get(entry["category"], "other")
    if kind in ("rss", "atom"):
        rss = feeds.get("rss")
        if not isinstance(rss, list):
            rss = []
            feeds["rss"] = rss
        rss.append({"url": entry["url"], "label": entry["name"], "category": category,
                    "id": sid, "lead": lead})
    elif kind == "github_releases":
        _switch_list(feeds, "github_releases", "repos", github_repo(entry["url"]) or "", True, sid, warnings)
    else:  # web: one GET of the page, links under its path, through the lab_news collector
        registry.setdefault("sources", []).append({
            "id": sid, "name": entry["name"], "category": entry["category"], "collector": "lab_news",
            "url": entry["url"], "link_pattern": web_link_pattern(entry["url"]), "max_items": WEB_MAX_ITEMS,
            "status": "enabled", "user_added": True, "lead": lead, "item_category": category,
        })


def apply_overrides(raw: dict[str, Any], registry: dict[str, Any],
                    doc: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """(effective interests, effective registry, warnings). Inputs are not changed."""
    raw_eff = copy.deepcopy(raw) if isinstance(raw, dict) else {}
    reg_eff = copy.deepcopy(registry) if isinstance(registry, dict) else {}
    warnings: list[str] = []
    if not doc:
        return raw_eff, reg_eff, warnings
    feeds = raw_eff.get("feeds")
    if not isinstance(feeds, dict):
        feeds = {}
        raw_eff["feeds"] = feeds
    by_id = {str(s["id"]): s for s in _registry_sources(reg_eff)}
    for sid, on in sorted((doc.get("toggles") or {}).items(), key=lambda kv: str(kv[0])):
        source = by_id.get(sid) if isinstance(sid, str) else None
        if source is None:
            warnings.append(f"source_override_unknown_id:{_safe(sid)}")
            continue
        if not isinstance(on, bool):
            warnings.append(f"source_override_not_boolean:{sid}")
            continue
        target, ref = feed_target(source)
        if target == "youtube":
            warnings.append(f"source_override_ignored:{sid}:youtube_uses_channel_file")
            continue
        if on and source.get("status") == "unavailable":
            warnings.append(f"source_override_refused:{sid}:unavailable")
            continue
        if target == "none":
            if on:
                warnings.append(f"source_override_not_fetchable:{sid}:{_safe(source.get('status'))}")
            continue
        _switch(feeds, source, target, ref, on, warnings)
    over = 0
    for index, (entry, problem) in enumerate(check_added(doc, registry)):
        if problem == "over_limit":
            over += 1
        elif problem:
            warnings.append(f"source_added_ignored:{_added_label(entry, index)}:{problem}")
        elif entry["enabled"] is True:
            _add(feeds, reg_eff, entry, warnings)
    if over:
        warnings.append(f"source_added_over_limit:{over}_ignored:max_{MAX_ADDED}")
    return raw_eff, reg_eff, warnings


def effective_config(interests_path: Path, registry_path: Path,
                     overrides_path: Path | None) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Read interests.yaml, the registry and the overrides file, and merge. Read-only."""
    def _yaml(path: Path) -> dict[str, Any]:
        try:
            data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            return {}
        return data if isinstance(data, dict) else {}

    doc, warnings = load(overrides_path)
    raw, registry, more = apply_overrides(_yaml(interests_path), _yaml(registry_path), doc)
    return raw, registry, warnings + more


def tag_feed_items(items: list, feed: dict[str, Any]) -> list:
    """Provenance for items from an added rss/atom source; ``lead`` routes them to Leads."""
    if not feed.get("id"):
        return items
    for item in items:
        raw = dict(item.raw or {})
        raw.update({"registry_id": str(feed["id"]), "user_added": True, "lead": bool(feed.get("lead")),
                    "feed_label": str(feed.get("label") or feed["id"])})
        item.raw = raw
    return items


# ------------------------------------------------------------------ for the panel
def describe_sources(registry: dict[str, Any], doc: dict[str, Any] | None) -> list[dict[str, Any]]:
    """One row per source for the panel: what it is, whether it can be switched, and its state."""
    from engine.brief.fetchers.collectors import has_live_fixture

    toggles = (doc or {}).get("toggles") or {}
    rows: list[dict[str, Any]] = []
    for source in _registry_sources(registry):
        sid, status = str(source["id"]), str(source.get("status") or "")
        target, _ = feed_target(source)
        default = status == "enabled"
        override = toggles.get(sid) if isinstance(toggles.get(sid), bool) else None
        if target == "youtube":
            can, note = False, "youtube: switched on the YouTube channels page"
        elif status == "unavailable":
            can, note = False, "unavailable: cannot be turned on"
        elif target == "none":
            can, note = False, f"{status}: no fetcher, read by hand"
        else:
            can, note = True, ""
        on = override if can and override is not None else default
        if can and on and target == "collector" and not has_live_fixture(source):
            note = "on, but not fetched until its live capture exists (runbook R13-F.4)"
        rows.append({"id": sid, "name": str(source.get("name") or sid), "category": source.get("category"),
                     "origin": "registry", "status": status, "default": default, "override": override,
                     "on": on, "can_toggle": can, "note": note})
    for entry, problem in check_added(doc, registry):
        rows.append({"id": entry.get("id"), "name": entry.get("name"), "category": entry.get("category"),
                     "origin": "luis", "status": "added", "kind": entry.get("kind"), "url": entry.get("url"),
                     "default": None, "override": None,
                     "on": problem is None and entry.get("enabled") is True,
                     "can_toggle": problem is None, "note": problem or ""})
    return rows


def validate(doc: Any, registry: dict[str, Any]) -> list[str]:
    """Every reason ``doc`` may not be written, in order. Empty means valid.

    Stricter than ``load``: the panel writes only whole, valid files.
    """
    problem = _shape_problem(doc)
    if problem:
        return [problem]
    problems = [f"toggles[{_safe(k)}]: bad id" for k in doc["toggles"]
                if not (isinstance(k, str) and TOGGLE_ID_RE.match(k))]
    problems += [f"toggles[{_safe(k)}]: not true or false" for k, v in doc["toggles"].items()
                 if not isinstance(v, bool)]
    problems += [f"added[{i}] {_added_label(e, i)}: {p}"
                 for i, (e, p) in enumerate(check_added(doc, registry)) if p]
    return problems


def write_atomic(path: Path, doc: dict[str, Any], registry: dict[str, Any]) -> None:
    """Write the whole document or nothing (temp file, then rename). Refuses an invalid one."""
    problems = validate(doc, registry)
    if problems:
        raise ValueError("refusing to write an invalid overrides file: " + "; ".join(problems[:3]))
    write_json_atomic(path, doc)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).casefold()).strip("-")


def entry_from_proposal(row: dict[str, Any], *, category: str, taken: set[str],
                        now: datetime | None = None) -> tuple[dict[str, Any] | None, str]:
    """An ``added`` entry from a Discover proposal row, or (None, reason).

    Accepting a proposal on the panel is Luis's yes (R13 addendum); this only
    shapes the entry. Discover's own CLI ``add`` still needs ``--approved``.
    """
    url = str(row.get("feed_url") or row.get("url") or "").strip()
    fetch = str(row.get("fetch") or "")
    repo = github_repo(url)
    if fetch in ("rss", "atom") and repo:
        kind, url = "github_releases", f"https://github.com/{repo}"
    elif fetch in ("rss", "atom"):
        kind = fetch
    elif fetch == "page":
        kind = "web"
    else:
        return None, f"no_fetcher_for:{_safe(fetch) or 'unknown'}"
    problem = url_problem(url)
    if problem:
        return None, problem
    name = str(row.get("name") or urlsplit(url).hostname or "").strip()[:NAME_MAX]
    base = _slug(name)[:60].strip("-")
    if len(base) < 3:
        base = _slug(urlsplit(url).hostname or "")[:60].strip("-")
    if len(base) < 3:
        base = "source"
    candidate, n = f"luis-{base}", 2
    while candidate in taken:
        suffix = f"-{n}"
        candidate, n = f"luis-{base[:60 - len(suffix)].rstrip('-')}{suffix}", n + 1
    stamp = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
    entry = {"id": candidate, "name": name or candidate, "category": category, "kind": kind, "url": url,
             "enabled": True, "added_at": stamp}
    return entry, ""


def add_source(path: Path, entry: dict[str, Any], registry: dict[str, Any]) -> tuple[bool, str]:
    """Append one entry to the overrides file atomically. (False, reason) when refused.

    A missing file starts empty; a malformed file is refused, never overwritten
    (it is the user's data).
    """
    path = Path(path)
    if path.exists():
        doc, warnings = load(path)
        if doc is None:
            return False, warnings[0] if warnings else "unreadable"
    else:
        doc = {"schema": SCHEMA_VERSION, "toggles": {}, "added": []}
    trial = {**doc, "added": [*doc["added"], entry]}
    problem = check_added(trial, registry)[-1][1]
    if problem:
        return False, problem
    try:
        write_atomic(path, trial, registry)
    except (OSError, ValueError) as exc:
        return False, f"not_written:{type(exc).__name__}"
    return True, ""
