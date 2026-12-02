"""One renderer for the GUI (PLAN 5.1 B4, a3 C36).

Tutor replies, notes, ``.md`` sources and study sections all render through the same
Python engines the offline guide uses: A4's ``markdown``/``mathml``/``codefmt`` (F2)
and A3's ``render_section`` (F3). So math is MathML, tables are tables, code is
highlighted, and the guide and the chat can never disagree.

``dispatch_render(hub, method, parts, payload, query)`` serves two routes; C1 wires it
into ``server.dispatch`` (hot spot 5.2):

* ``POST render`` -- ``{text, kind?, lang?, display?, scenario?}`` -> ``{html, engine, truncated, chars}``,
  or ``{items: [{id, text, ...}]}`` -> ``{items: [{id, html, engine, truncated, chars}]}``.
  In markdown, a fenced ``visual`` (or ``lh-visual``) block holding one JSON visual spec is
  drawn by A4's SVG engine, the same one the guide's figures use (R15 G4: tutor diagrams).
  A fenced ``lh-offer`` block holding ``{kind, topic, label}`` is a resource the tutor
  offers (R16 H3): it is lifted out before markdown runs, never shown, validated, and
  returned as ``offers`` (at most three; invalid ones are dropped). The key is absent when
  a reply offers nothing, so the answer keeps its old shape. A fenced ``lh-debate`` block (one
  debate-mode turn, R17 K9) is drawn as position / counter / verdict / "your turn" cards,
  each field through the same markdown engine and ``safe_fragment`` check.
  A fenced ``lh-scenario`` block is an optional finite comparison or staged explanation.
  The Tutor supplies its mode only for a completed reply to an eligible learner request.
* ``GET courses/<id>/study/<section_id>`` -- one study section: the published guide's
  ``learner_view.json`` (F5, written by C3) when it exists, else the course contract
  through A3's ``learner_view``.

Nothing here raises for a missing or broken engine: the answer is escaped text with
``engine: "escaped"``. Bad input raises ``ValueError``; an unknown route, course
section or route raises ``KeyError`` (the server's 404). Stdlib only, offline, and
the Learning Protocol package is imported without writing bytecode.
"""
from __future__ import annotations

import html
from html.parser import HTMLParser
import importlib
import importlib.util
import json
import math
import os
import re
import secrets
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs

from course_catalog import COURSES
import render_checks
import render_sims
import study_wording
import tutor_modes
import tutor_proportion

APP_ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "lh_guide_html"
KINDS = ("markdown", "math", "code", "text")
FIELDS = {"text", "kind", "lang", "display", "scenario"}
MAX_TEXT = 200_000           # one text; longer input is cut AND flagged (a3 C8: never silently)
MAX_ITEMS = 100              # one batch: a transcript poll renders every new row at once
MAX_TOTAL = 600_000          # all texts in one request
MAX_VIEW_BYTES = 64 * 1024 * 1024
MAX_GLOSS_CHARS = 600
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$")
LANG = re.compile(r"^[A-Za-z0-9_+#.-]{1,32}$")
VISUAL_LANGS = ("visual", "lh-visual")  # fenced JSON visual specs in markdown (R15 G4)
MAX_VISUAL_JSON = 20_000
MAX_VISUALS = 12
MAX_MERMAID_CHARS = 6_000
MAX_MERMAID_NODES = 20
OFFER_LANG = "lh-offer"     # one fenced JSON offer {kind, topic, label} a tutor reply may end with (R16 H3)
OFFER_KINDS = ("image", "diagram", "narration", "podcast", "video", "flashcards", "quiz", "explainer")
OFFER_FIELDS = frozenset({"kind", "topic", "label"})
MAX_OFFERS = 3
MAX_OFFER_JSON = 2_000
MAX_OFFER_TOPIC = 160
MAX_OFFER_LABEL = 120
MODE_LANG = "lh-mode"
ACTION_LANG = "lh-action"
MAX_ACTIONS = 4
MAX_DIRECTIVE_JSON = 8_000
ACTION_TABS = tutor_modes.ACTION_TABS
ACTION_MODES = tutor_modes.ACTION_MODES
ACTION_SCOPE = tutor_modes.ACTION_SCOPE
ACTION_DEFAULT_LABELS = tutor_modes.ACTION_DEFAULT_LABELS

# Defence in depth over A4's escape-first engines: a tag that could run script, load a
# resource or post a form makes the fragment fall back to escaped text. Only real tags
# are inspected: escaped prose ("x = 1 if one = 2", "javascript: basics") is text.
_DENY_TAGS = {"script", "style", "link", "iframe", "frame", "frameset", "object", "embed", "applet", "img",
              "image", "picture", "video", "audio", "source", "track", "base", "meta", "form",
              "textarea", "select", "option", "foreignobject", "use", "animate", "animatemotion",
              "animatetransform", "set", "portal", "template", "noscript", "svg:script"}
_SAFE_URL = re.compile(r"^(?:#[A-Za-z0-9_.:-]{1,128}|https?://[^\s\"'<>]{1,2000})$", re.I)
_GLOSS_REF = re.compile(r"href=\"#(g-[A-Za-z0-9-]{1,120})\"")

_LOCK = threading.RLock()
_ENGINES: dict = {}
_VIEWS: dict = {}


# ------------------------------------------------------------------ engines

def protocol_root(explicit=None):
    """The Learning Protocol root B1's practice store resolves (owner config, else bundled)."""
    try:
        import practice  # B1: one resolver for the protocol root and catalog
        return practice.protocol_root(explicit)
    except Exception:  # noqa: BLE001 - B1 absent or broken: the bundled copy only
        if explicit is not None:
            return Path(explicit)
        bundled = APP_ROOT / "learning-protocol"
        return bundled if bundled.is_dir() else None


def _guide_dir(root):
    if root is None:
        return None
    path = Path(root) / "tools" / "guide_html"
    return path if (path / "__init__.py").is_file() else None


def _stamp(directory: Path) -> tuple:
    """Engine cache key: every engine source file's path and mtime. render.py imports
    mathdetect, kinds/* and svg/*, so a fixed file list kept a stale engine after an edit to
    one of them and never saw a new submodule."""
    files = sorted(p for p in directory.rglob("*.py") if p.is_file())
    return (str(directory), *((p.relative_to(directory).as_posix(), p.stat().st_mtime_ns) for p in files))


def _import_package(directory: Path) -> dict:
    """Import guide_html as one private package, without bytecode; absent parts are skipped."""
    for name in [n for n in sys.modules if n == PACKAGE or n.startswith(PACKAGE + ".")]:
        del sys.modules[name]
    root = str(directory.parent.parent)
    added = root not in sys.path
    if added:  # only while importing: mathml's normaliser imports tools.math_literal_guard lazily
        sys.path.insert(0, root)
    try:
        try:
            importlib.import_module("tools.math_literal_guard")
        except Exception:  # noqa: BLE001 - without it LaTeX shows as a code chip, nothing breaks
            pass
        spec = importlib.util.spec_from_file_location(PACKAGE, directory / "__init__.py",
                                                      submodule_search_locations=[str(directory)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[PACKAGE] = module
        spec.loader.exec_module(module)
        out = {}
        for name in ("markdown", "mathml", "mathdetect", "codefmt", "render", "learner_view", "svg"):
            try:
                out[name] = importlib.import_module(f"{PACKAGE}.{name}")
            except Exception:  # noqa: BLE001 - an engine that does not import is simply absent
                continue
        return out
    finally:
        if added and root in sys.path:
            sys.path.remove(root)


def load_engines(root=None) -> dict:
    """F2/F3 modules by name (``markdown, mathml, codefmt, render, learner_view``).

    ``GUIDE_HTML_ENGINES=none`` (A3's switch) disables them all: escaped text everywhere."""
    if os.environ.get("GUIDE_HTML_ENGINES", "").strip().lower() == "none":
        return {}
    directory = _guide_dir(protocol_root(root))
    if directory is None:
        return {}
    key = _stamp(directory)
    with _LOCK:
        if key not in _ENGINES:
            old = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                found = _import_package(directory)
            except Exception:  # noqa: BLE001 - a broken package means "no engines"
                found = {}
            finally:
                sys.dont_write_bytecode = old
            _ENGINES.clear()
            _ENGINES[key] = found
        return dict(_ENGINES[key])



# ------------------------------------------------------------------ text

_STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.I | re.S)
_LOCAL_URL = re.compile(r"url\(\s*#[A-Za-z0-9_.:-]{1,128}\s*\)", re.I)


def _style_ok(css: str) -> bool:
    """A4's SVG stylesheet: every rule scoped to ``.lhv``; nothing that can load or escape."""
    css = _LOCAL_URL.sub("", css)
    if re.search(r"[@<\\]|url\s*\(|expression|behavior", css, re.I):
        return False
    selectors = re.findall(r"([^{}]+)\{[^{}]*\}", css)
    if re.sub(r"[^{}]+\{[^{}]*\}", "", css).strip():
        return False
    return all(part.strip().startswith(".lhv") for sel in selectors for part in sel.split(","))


def safe_fragment(fragment) -> bool:
    """True when an engine fragment can only display: no script, no resource load, no
    form, links only to ``#anchor`` or http(s), the only input a checkbox or search filter,
    and the only stylesheet A4's ``.lhv``-scoped SVG one."""
    if not isinstance(fragment, str):
        return False
    class _FragmentParser(HTMLParser):
        URL_ATTRS = {"href", "xlink:href", "src", "srcset", "action", "formaction", "poster", "background"}

        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.ok = True
            self.style_depth = 0
            self.style_text = []

        def handle_starttag(self, tag, attrs):
            self._tag(tag, attrs, False)

        def handle_startendtag(self, tag, attrs):
            self._tag(tag, attrs, True)

        def _tag(self, tag, attrs, self_closing):
            tag = tag.lower()
            if not re.fullmatch(r"[a-z][a-z0-9:-]*", tag):
                self.ok = False
                return
            if tag in _DENY_TAGS - {"style"}:
                self.ok = False
            names = [name.lower() for name, _ in attrs if name]
            if len(names) != len(set(names)):
                self.ok = False
            values = {name.lower(): value for name, value in attrs if name}
            for name, value in attrs:
                name = (name or "").lower()
                if name.startswith("on") or name in {"srcdoc", "formaction"}:
                    self.ok = False
                if name == "style":
                    declarations = [part.strip().lower() for part in (value or "").split(";") if part.strip()]
                    safe_styles = {
                        "text-align": {"left", "right", "center", "justify"},
                        "max-width": {"100%"},
                        "height": {"auto"},
                    }
                    if tag == "mrow":
                        safe_styles["border"] = {"1px solid"}
                        safe_styles["padding"] = {"0.15em 0.3em", "1px 4px"}
                    if not declarations or any(
                        ":" not in declaration
                        or declaration.split(":", 1)[0].strip() not in safe_styles
                        or declaration.split(":", 1)[1].strip() not in safe_styles[declaration.split(":", 1)[0].strip()]
                        for declaration in declarations
                    ):
                        self.ok = False
                if name in self.URL_ATTRS:
                    decoded = html.unescape(value or "")
                    # Browsers discard ASCII controls/whitespace while parsing schemes.
                    compact = re.sub(r"[\x00-\x20\x7f]", "", decoded).lower()
                    if compact.startswith(("javascript:", "vbscript:", "data:")) or not _SAFE_URL.fullmatch((value or "").strip()):
                        self.ok = False
            if tag == "input" and values.get("type", "").lower() not in {"checkbox", "search"}:
                self.ok = False
            if tag == "button" and values.get("type", "").lower() != "button":
                self.ok = False
            if tag == "style":
                if self_closing or self.style_depth:
                    self.ok = False
                self.style_depth += 1

        def handle_endtag(self, tag):
            tag = tag.lower()
            if not re.fullmatch(r"[a-z][a-z0-9:-]*", tag):
                self.ok = False
            if tag == "style":
                if self.style_depth != 1 or not _style_ok("".join(self.style_text)):
                    self.ok = False
                self.style_depth = 0
                self.style_text = []
            elif tag in _DENY_TAGS - {"style"}:
                self.ok = False

        def handle_data(self, data):
            if self.style_depth:
                self.style_text.append(data)

        def handle_comment(self, data):
            if "--" in data:
                self.ok = False

        def handle_decl(self, decl):
            self.ok = False

        def unknown_decl(self, data):
            self.ok = False

    parser = _FragmentParser()
    try:
        parser.feed(fragment)
        parser.close()
    except Exception:
        return False
    return parser.ok and parser.style_depth == 0


def escaped(text: str, kind: str = "text") -> str:
    """The fallback every caller can show: escaped paragraphs, or one escaped code block."""
    if kind == "code":
        return f'<pre class="md-code"><code>{html.escape(text, quote=True)}</code></pre>'
    paras = [p for p in re.split(r"\n\s*\n", text.replace("\r\n", "\n")) if p.strip()]
    return "".join(f"<p>{html.escape(p.strip(), quote=True).replace(chr(10), '<br>')}</p>" for p in paras)


# ------------------------------------------------------------------ diagrams in markdown (R15 G4)

_VISUAL_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*(?:lh-)?visual(?:[ \t]|$)", re.I | re.M)
# The markdown engine's own fence opener (guide_html/markdown.py ``_FENCE``): any info
# string. The splitters below must see every fence the engine sees, so a ``visual`` or
# ``lh-offer`` line inside ANY code block (``python title=x`` too) stays code (R16 H3).
_FENCE_OPEN = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")


def _fence_language(match: re.Match) -> str:
    info = match.group(3).split(maxsplit=1)
    return info[0].lower() if info else ""


def _fence_end(lines: list, i: int, fence: str) -> int:
    """Index of the line closing the fence opened at ``i``; ``len(lines)`` when unclosed."""
    close = re.compile(r"^ {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$")
    j = i + 1
    while j < len(lines) and not close.match(lines[j]):
        j += 1
    return j


_LEGACY_OPTIONS = re.compile(r"^ {0,3}\[OPTIONS:[ \t]*(.+)\][ \t]*$")


def _legacy_options_markdown(text: str) -> str:
    """Display old tutor option lines as a list. Leave code samples intact."""
    if "[OPTIONS:" not in text:
        return text
    lines = text.split("\n")
    out = []
    i = 0
    while i < len(lines):
        fence = _FENCE_OPEN.match(lines[i])
        if fence:
            end = _fence_end(lines, i, fence.group(2))
            out.extend(lines[i:end + 1])
            i = end + 1
            continue
        match = _LEGACY_OPTIONS.fullmatch(lines[i])
        options = re.split(r"[ \t]+\|[ \t]+", match[1]) if match else []
        if 2 <= len(options) <= 8 and all(option.strip() for option in options):
            out.extend(["", *(f"- {option.strip()}" for option in options), ""])
        else:
            out.append(lines[i])
        i += 1
    return "\n".join(out)


def _split_visuals(text: str):
    """Lift fenced ``visual`` blocks out of markdown: (text with placeholders, [(token, body)]).

    Every other fence is copied through untouched, so a ``visual`` line inside a code block
    stays code. Placeholders are letters and digits only, so the markdown engine keeps them
    as one paragraph each; a per-call nonce means learner or tutor text cannot forge one."""
    lines = text.split("\n")
    out, found, i = [], [], 0
    nonce = secrets.token_hex(6)
    while i < len(lines):
        m = _FENCE_OPEN.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        j = _fence_end(lines, i, m.group(2))
        if _fence_language(m) in VISUAL_LANGS and j < len(lines) and len(found) < MAX_VISUALS:
            token = f"LHVIS{nonce}N{len(found)}"
            found.append((token, "\n".join(lines[i + 1:j])))
            out += ["", token, ""]
        else:
            out += lines[i:j + 1]
        i = j + 1
    return "\n".join(out), found


# ------------------------------------------------------------------ resource offers (R16 H3)

_OFFER_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})[ \t]*lh-offer(?:[ \t]|$)", re.I | re.M)
_DIRECTIVE_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})[ \t]*lh-(?:offer|mode|action)(?:[ \t]|$)", re.I | re.M)
_DANGEROUS_TEXT = re.compile(r"(?:<|https?://|javascript:|vbscript:|data:)", re.I)
# Control, zero-width and bidi-override characters: a label must read as what it says.
_INVISIBLE = re.compile("[\x00-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e"
                        "\u2060-\u2064\u2066-\u2069\ufeff]")
_OFFER_ASK = {"image": "Make an image of {}?", "diagram": "Make a diagram of {}?",
              "narration": "Make a narrated explanation of {}?", "podcast": "Make a podcast on {}?",
              "video": "Make narrated slides for {}?", "flashcards": "Make flashcards on {}?",
              "quiz": "Make a quiz on {}?", "explainer": "Make a step-by-step explainer of {}?"}


def _offer_text(value, limit: int):
    """One line of plain text, 1..limit chars after cleaning; None when it is not that."""
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", _INVISIBLE.sub("", re.sub(r"\s+", " ", value))).strip()
    return text if 0 < len(text) <= limit else None


def default_offer_label(kind: str, topic: str) -> str:
    """The chip question for an offer that names no label, e.g. 'Make a diagram of X?'."""
    ask = _OFFER_ASK[kind]
    room = MAX_OFFER_LABEL - len(ask) + 2
    return ask.format(topic if len(topic) <= room else topic[:room - 1].rstrip() + "\u2026")


def _unique_pairs(items):
    keys = [k for k, _ in items]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate key")
    return dict(items)


def parse_offer(body):
    """One ``lh-offer`` body -> ``{kind, topic, label}``, or None when it is not exactly that:
    one JSON object, no other or repeated keys, a known kind, bounded one-line strings."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_OFFER_JSON:
        return None
    try:
        data = json.loads(body, object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or not set(data) <= OFFER_FIELDS or "kind" not in data or "topic" not in data:
        return None
    kind = data["kind"]
    if not isinstance(kind, str) or kind not in OFFER_KINDS:
        return None
    topic = _offer_text(data["topic"], MAX_OFFER_TOPIC)
    if topic is None:
        return None
    label = _offer_text(data["label"], MAX_OFFER_LABEL) if "label" in data else default_offer_label(kind, topic)
    if label is None:
        return None
    return {"kind": kind, "topic": topic, "label": label}


def parse_mode_directive(body: str):
    """Validate one ``lh-mode`` JSON block strictly; None when invalid or unsafe."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_OFFER_JSON:
        return None
    try:
        data = json.loads(body, object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        return None
    import tutor_modes
    return tutor_modes.validate_mode_directive(data)


def _validate_one_action(raw) -> dict | None:
    return tutor_modes.validate_action_item(raw)


def parse_actions(body: str) -> list[dict]:
    """Validate one ``lh-action`` block (max 4 allowlisted actions); fail closed."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_DIRECTIVE_JSON:
        return []
    try:
        data = json.loads(body, object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        return []
    return tutor_modes.validate_action_list(data, max_items=MAX_ACTIONS)


def split_directives(text: str):
    """Lift top-level ``lh-offer``, ``lh-mode``, and ``lh-action`` fences before markdown."""
    if not isinstance(text, str) or not _DIRECTIVE_FENCE.search(text):
        return text, [], None, []
    lines = text.split("\n")
    out, offers, seen = [], [], set()
    mode_suggestion = None
    actions: list[dict] = []
    i = 0
    while i < len(lines):
        m = _FENCE_OPEN.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        j = _fence_end(lines, i, m.group(2))
        lang = _fence_language(m)
        body = "\n".join(lines[i + 1:j]) if j < len(lines) else ""
        if lang == OFFER_LANG:
            found = parse_offer(body) if j < len(lines) else None
            key = (found["kind"], found["topic"].casefold()) if found else None
            if found and key not in seen and len(offers) < MAX_OFFERS:
                seen.add(key)
                offers.append(found)
            out.append("")
        elif lang == MODE_LANG:
            if mode_suggestion is None and j < len(lines):
                mode_suggestion = parse_mode_directive(body)
            out.append("")
        elif lang == ACTION_LANG:
            if not actions and j < len(lines):
                actions = parse_actions(body)
            out.append("")
        else:
            out += lines[i:j + 1]
        i = j + 1
    return "\n".join(out), offers, mode_suggestion, actions


def split_offers(text: str):
    """Lift every top-level ``lh-offer`` fence out of markdown: (text, [offer])."""
    cleaned, offers, _m, _a = split_directives(text)
    return cleaned, offers


def _normalize_plot_series(series: dict) -> dict:
    result = dict(series)
    if "label" not in result and "name" in result:
        result["label"] = result["name"]
    if "x" not in result and "y" not in result:
        points = result.get("points", result.get("data"))
        if not isinstance(points, list) or not points or any(
                not isinstance(pair, list) or len(pair) != 2 for pair in points):
            raise ValueError("plot points must be x/y pairs")
        x, y = zip(*points)
        result.update(x=list(x), y=list(y))
    return result


def _normalize_visual_graph(spec: dict) -> dict:
    result = dict(spec)
    nodes = spec.get("nodes")
    aliases, ambiguous, ids = {}, set(), set()
    if isinstance(nodes, list):
        result["nodes"] = []
        for i, node in enumerate(nodes):
            if isinstance(node, str):
                node = {"id": f"n{i}", "label": node}
                if spec["kind"] == "architecture":
                    node.update(col=i % 3 + 1, row=i // 3 + 1)
                if node["label"] in aliases:
                    ambiguous.add(node["label"])
                aliases[node["label"]] = node["id"]
            if isinstance(node, dict) and isinstance(node.get("id"), str):
                ids.add(node["id"])
            result["nodes"].append(node)

    def endpoint(value):
        if isinstance(value, str) and value not in ids and value not in ambiguous:
            return aliases.get(value, value)
        return value

    if isinstance(spec.get("edges"), list):
        # Architecture draws from/to edges. The ordered and hub layouts use the node list.
        result["edges"] = [
            {**{k: v for k, v in edge.items() if k not in {"source", "target"}},
             "from": endpoint(edge.get("from", edge.get("source"))),
             "to": endpoint(edge.get("to", edge.get("target")))} if isinstance(edge, dict) else edge
            for edge in spec["edges"]
        ]
    return result


def _normalize_visual_payload(spec: dict) -> dict:
    """Translate tutor shorthand, then let the guide renderer validate the canonical fields."""
    kind = spec.get("kind")
    if kind == "matrix" and "panels" not in spec:
        for key in ("rows", "values", "data"):
            if key in spec:
                return {**spec, "panels": [{"title": spec.get("title", ""), "values": spec[key]}]}
    elif kind == "plot":
        series = spec.get("series") if "series" in spec else [
            {key: spec[key] for key in ("points", "x", "y", "label", "name", "mode") if key in spec}
        ]
        if not isinstance(series, list) or any(not isinstance(item, dict) for item in series):
            raise ValueError("plot series must be objects")
        # The renderer checks sample coordinates. It reads these optional coordinates directly.
        for key, coordinates in (("bands", ("from", "to")), ("guides", ("value",)), ("annotations", ("x", "y"))):
            for item in spec.get(key) or ():
                if isinstance(item, dict) and any(
                        axis in item and not math.isfinite(float(item[axis])) for axis in coordinates):
                    raise ValueError("plot coordinates must be finite")
        return {"x_label": "x", "y_label": "y", **spec,
                "series": [_normalize_plot_series(item) for item in series]}
    elif kind == "contrast" and "nodes" not in spec:
        for left, right in (("left", "right"), ("a", "b"), ("before", "after")):
            if left in spec and right in spec:
                nodes = [spec[left], spec[right]]
                return {**spec, "nodes": [
                    {"label": node.get("label", node.get("title")),
                     "detail": node.get("detail", node.get("text", node.get("description", "")))}
                    if isinstance(node, dict) else node for node in nodes
                ]}
    elif kind in ("flow", "sequence", "concept_map", "mind_map", "architecture"):
        return _normalize_visual_graph(spec)
    elif kind == "timeline" and "events" not in spec:
        for key in ("items", "nodes"):
            if key in spec:
                return {**spec, "events": spec[key]}
    elif kind == "layered_stack" and "columns" not in spec and "cols" in spec:
        return {**spec, "columns": spec["cols"]}
    elif kind == "sentence_lanes" and "rows" not in spec and "lanes" in spec:
        return {**spec, "rows": spec["lanes"]}
    return spec


def _svg_figure(eng: dict, spec: dict, kind: str) -> str:
    drawn = eng["svg"].render(spec)
    if not safe_fragment(drawn):
        raise ValueError("unsafe SVG")
    title = spec.get("title") if isinstance(spec.get("title"), str) else ""
    cap = f"<figcaption>{html.escape(title.strip()[:300], quote=True)}</figcaption>" if title.strip() else ""
    return (f'<figure class="lh-visual" data-kind="{html.escape(kind, quote=True)}">'
            f'<div class="svg">{drawn}</div>{cap}</figure>')


def _visual_html(eng: dict, body: str) -> str:
    """One visual spec as A4's SVG figure, or its JSON shown as code with a plain note."""
    try:
        if len(body) > MAX_VISUAL_JSON:
            raise ValueError("too long")
        spec = json.loads(body)
        if not isinstance(spec, dict) or eng.get("svg") is None:
            raise ValueError("not drawable here")
        spec = _normalize_visual_payload(spec)
        return _svg_figure(eng, spec, spec["kind"])
    except Exception:  # noqa: BLE001 - any failure shows the description, never an error
        return ('<figure class="lh-visual lh-visual-error"><p class="lh-truncated" role="note">This diagram could not '
                'be drawn, so its description is shown instead.</p>'
                f'<pre class="md-code" data-lang="json"><code>{html.escape(body, quote=True)}</code></pre></figure>')


_SCENARIO_MARKER = re.compile(r"(?:`{3,}|~{3,})[ \t]*lh-scenario\b", re.I)
_SCENARIO_UNAVAILABLE = ('<p class="lh-truncated" role="note">'
                         'This interactive example could not be displayed.</p>')


def _scenario_text(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 1_200:
        return None
    lines = value.strip().splitlines()
    if len(lines) > 16:
        return None
    return "\n".join(_offer_text(line, 1_200) or "" for line in lines).strip()


def _scenario_html(eng: dict, body: str, mode: str) -> str:
    """A disclosure of validated plain text and optional existing data-only diagrams."""
    if len(body) > 8_000:
        return _SCENARIO_UNAVAILABLE
    try:
        data = json.loads(body, object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        return _SCENARIO_UNAVAILABLE
    if not isinstance(data, dict) or data.get("mode") != mode:
        return _SCENARIO_UNAVAILABLE
    title = _offer_text(data.get("title"), 100)
    if not title:
        return _SCENARIO_UNAVAILABLE

    def disclosure(label, text, visual, *, opened=False, staged=False, extra=""):
        figure = ""
        if isinstance(visual, dict) and _offer_text(visual.get("alt_text"), 400) and eng.get("svg"):
            try:
                spec = _normalize_visual_payload(visual)
                figure = _svg_figure(eng, spec, spec["kind"])
            except Exception:  # noqa: BLE001 - a failed optional diagram leaves its text usable.
                pass
        opened_attr = " open" if opened else ""
        hidden_attr = " hidden" if staged else ""
        return (f"<details{opened_attr}><summary>{html.escape(label)}</summary>"
                f'<div class="lh-scenario-body"{hidden_attr}><p>{html.escape(text)}</p>{figure}{extra}</div></details>')

    if mode == tutor_proportion.MODE:
        try:
            spec = tutor_proportion.validate(data, _offer_text)
        except ValueError:
            return _SCENARIO_UNAVAILABLE
        config = html.escape(json.dumps(spec, ensure_ascii=False), quote=True)
        content = f'<div data-part="proportion" data-config="{config}"></div>'
    elif mode == "reveal":
        if set(data) - {"mode", "title", "prompt", "text", "visual"}:
            return _SCENARIO_UNAVAILABLE
        prompt = _offer_text(data.get("prompt"), 450)
        text = _scenario_text(data.get("text"))
        if not prompt or not text:
            return _SCENARIO_UNAVAILABLE
        content = f'<p>{html.escape(prompt)}</p>' + disclosure("Reveal explanation", text, data.get("visual"), staged=True)
    elif mode == "compare":
        states = data.get("states")
        if set(data) != {"mode", "title", "states"} or not isinstance(states, list) or not 2 <= len(states) <= 4:
            return _SCENARIO_UNAVAILABLE
        parts, seen = [], set()
        for state in states:
            if not isinstance(state, dict) or set(state) - {"label", "text", "visual", "answer", "swatch"}:
                return _SCENARIO_UNAVAILABLE
            label = _offer_text(state.get("label"), 64)
            text = _scenario_text(state.get("text"))
            if not label or not text or label.casefold() in seen:
                return _SCENARIO_UNAVAILABLE
            seen.add(label.casefold())
            extra = ""
            answer = _scenario_text(state.get("answer"))
            swatch = state.get("swatch")
            if "swatch" in state:
                if not isinstance(swatch, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", swatch):
                    return _SCENARIO_UNAVAILABLE
                extra = ('<svg class="lh-scenario-swatch" viewBox="0 0 120 36" aria-hidden="true" focusable="false">'
                         f'<rect width="120" height="36" rx="4" fill="{swatch}"></rect></svg>')
            if state.get("answer", "") != "":
                if not answer:
                    return _SCENARIO_UNAVAILABLE
                # Hide the figure and associated color along with the answer until the learner opens it.
                extra = disclosure("Reveal answer", answer, state.get("visual"), staged=True, extra=extra)
            parts.append(disclosure(label, text, None if answer else state.get("visual"), opened=not parts, extra=extra))
        content = "".join(parts)
    else:
        return _SCENARIO_UNAVAILABLE
    return (f'<section class="lh-scenario" data-part="scenario" data-mode="{mode}" aria-label="{html.escape(title)}">'
            f'<p class="lh-scenario-title">{html.escape(title)}</p>{content}</section>')


_MERMAID_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})[ \t]*mermaid(?:[ \t]|$)", re.I | re.M)
_MERMAID_ID = r"[A-Za-z0-9_]+"
_MERMAID_SHAPE = r'(\(\([^()]*\)\)|\([^()]*\)|\[[^\[\]]*\]|\{[^{}]*\})'
_MERMAID_FLOW_HEADER = re.compile(r"(?:flowchart|graph)\s+(?:TD|TB|LR|RL)\s*;?")
_MERMAID_FLOW_NODE = re.compile(rf"\s*({_MERMAID_ID}){_MERMAID_SHAPE}?")
_MERMAID_FLOW_EDGE = re.compile(r"\s*-->[ \t]*(?:\|([^|]+)\|)?")
_MERMAID_PARTICIPANT = re.compile(rf"(?:participant|actor)\s+({_MERMAID_ID})(?:\s+as\s+(.+))?")
_MERMAID_MESSAGE = re.compile(rf"({_MERMAID_ID})\s*->>?\s*({_MERMAID_ID})\s*:\s*(.+)")
_MERMAID_MIND_NODE = re.compile(rf"{_MERMAID_ID}{_MERMAID_SHAPE}")
_MERMAID_MIND_TEXT = re.compile(r"[\w][^\[\](){}<>;]*")


def _mermaid_label(shape: str) -> str:
    trim = 2 if shape.startswith("((") else 1
    label = shape[trim:-trim].strip()
    if label.startswith('"') and label.endswith('"'):
        label = label[1:-1].strip()
    if not label:
        raise ValueError("empty Mermaid label")
    return label


def _mermaid_flow(lines: list[str]) -> dict:
    nodes, edges = {}, []
    for line in lines:
        for entry in line.split(";"):
            rest = entry.strip()
            source, edge_label = None, ""
            while rest:
                node = _MERMAID_FLOW_NODE.match(rest)
                if not node:
                    raise ValueError("unsupported Mermaid node")
                ident, shape = node.groups()
                if shape:
                    nodes[ident] = _mermaid_label(shape)
                else:
                    nodes.setdefault(ident, ident)
                if len(nodes) > MAX_MERMAID_NODES or len(edges) >= MAX_MERMAID_NODES**2:
                    raise ValueError("Mermaid graph limit exceeded")
                if source is not None:
                    edges.append((source, ident, edge_label))
                rest = rest[node.end():].strip()
                if not rest:
                    break
                edge = _MERMAID_FLOW_EDGE.match(rest)
                if not edge or not rest[edge.end():].strip():
                    raise ValueError("unsupported Mermaid edge")
                source, edge_label = ident, (edge[1] or "").strip()
                rest = rest[edge.end():]
    if not nodes:
        raise ValueError("empty Mermaid graph")

    outgoing = {ident: [] for ident in nodes}
    incoming = {}
    for source, target, label in edges:
        outgoing[source].append((target, label))
        incoming[target] = label
    starts = nodes.keys() - incoming.keys()
    if len(starts) == 1 and len(edges) == len(nodes) - 1 and all(len(e) <= 1 for e in outgoing.values()):
        ordered, seen = [], set()
        ident = starts.pop()
        while ident not in seen:
            seen.add(ident)
            ordered.append({"id": ident, "label": nodes[ident], "detail": incoming.get(ident, "")})
            if not outgoing[ident]:
                break
            ident = outgoing[ident][0][0]
        if len(ordered) == len(nodes):
            return {"kind": "flow", "title": "Flowchart", "nodes": ordered}

    # The guide's flow renderer draws one path. For a graph, list each node's actual
    # destinations on its card so a branch or join never implies a linear step.
    return {"kind": "concept_map", "title": "Flowchart", "nodes": [
        {"id": ident, "label": label, "detail": "; ".join(
            f"{edge_label} → {nodes[target]}" if edge_label else f"→ {nodes[target]}"
            for target, edge_label in outgoing[ident])}
        for ident, label in nodes.items()
    ]}


def _mermaid_sequence(lines: list[str]) -> dict:
    participants, messages = {}, []
    for raw in lines:
        line = raw.strip()
        actor = _MERMAID_PARTICIPANT.fullmatch(line)
        if actor:
            participants[actor[1]] = actor[2] or actor[1]
        else:
            message = _MERMAID_MESSAGE.fullmatch(line)
            if not message:
                raise ValueError("unsupported Mermaid message")
            source, target, detail = message.groups()
            participants.setdefault(source, source)
            participants.setdefault(target, target)
            messages.append((source, target, detail))
        if max(len(participants), len(messages)) > MAX_MERMAID_NODES:
            raise ValueError("Mermaid sequence limit exceeded")
    return {"kind": "sequence", "title": "Sequence diagram", "nodes": [
        {"label": f"{participants[source]} → {participants[target]}", "detail": detail}
        for source, target, detail in messages
    ]}


def _mermaid_mind_map(lines: list[str]) -> dict:
    if not 2 <= len(lines) <= MAX_MERMAID_NODES:
        raise ValueError("Mermaid mind map needs a root and branches")
    root, branches, stack = "", [], []
    for raw in lines:
        line = raw.expandtabs(4)
        label = line.lstrip(" ")
        indent = len(line) - len(label)
        label = label.rstrip()
        shaped = _MERMAID_MIND_NODE.fullmatch(label)
        if shaped:
            label = _mermaid_label(shaped[1])
        elif not _MERMAID_MIND_TEXT.fullmatch(label) or "::" in label:
            raise ValueError("unsupported Mermaid mind map node")
        if not root:
            root = label
            stack.append((indent, label))
            continue
        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            raise ValueError("Mermaid mind map needs a single root")
        if len(stack) == 1:
            branches.append((label, []))
        else:
            branches[-1][1].append(f"{stack[-1][1]} → {label}")
        stack.append((indent, label))
    return {"kind": "mind_map", "root": root, "title": root, "nodes": [
        {"label": label, "detail": "; ".join(children)} for label, children in branches
    ]}


def _mermaid_html(eng: dict, body: str) -> str | None:
    if len(body) > MAX_MERMAID_CHARS or re.search(r"^\s*%%\{", body, re.M):
        return None
    lines = [line for line in body.split("\n") if line.strip() and not line.lstrip().startswith("%%")]
    if not lines:
        return None
    header = lines[0].strip()
    try:
        if _MERMAID_FLOW_HEADER.fullmatch(header):
            spec = _mermaid_flow(lines[1:])
            kind = "flowchart"
        elif header == "sequenceDiagram":
            spec = _mermaid_sequence(lines[1:])
            kind = "sequence"
        elif header == "mindmap":
            spec = _mermaid_mind_map(lines[1:])
            kind = "mindmap"
        else:
            return None
        return _svg_figure(eng, spec, f"mermaid-{kind}")
    except Exception:  # noqa: BLE001 - leave the original fence for the Markdown engine
        return None


def _markdown_html(eng: dict, text: str) -> str:
    """Markdown through A4's engine, with supported diagram fences drawn as figures."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    visuals, mermaids = [], []
    if _VISUAL_FENCE.search(text):
        text, visuals = _split_visuals(text)
    if _MERMAID_FENCE.search(text):
        text, mermaids = _split_fence_kind(text, "mermaid", MAX_VISUALS, "LHMERMAID",
                                          convert=lambda body: _mermaid_html(eng, body))
    out = eng["markdown"].to_html(text)
    figures = [(token, _visual_html(eng, body)) for token, body in visuals] + mermaids
    for token, figure in figures:
        out = out.replace(f"<p>{token}</p>", figure) if f"<p>{token}</p>" in out else out.replace(token, figure)
    return out


# ------------------------------------------------------------------ debate turns (R17 K9, G2)

DEBATE_LANG = "lh-debate"   # one fenced JSON debate turn (tutor_modes.DEBATE_CONTRACT), drawn as cards
DEBATE_FIELDS = frozenset({"claim", "position", "counter", "your_turn", "verdict"})
DEBATE_RATINGS = {"strong": "Strong reasoning", "partial": "Partly sound", "weak": "Needs work"}
_DEBATE_RATING_ALIASES = {
    "strong": "strong", "solid": "strong", "sound": "strong", "pass": "strong",
    "partial": "partial", "mixed": "partial", "developing": "partial",
    "weak": "weak", "flawed": "weak", "fallacy": "weak", "fail": "weak",
}
MAX_DEBATES = 3
MAX_DEBATE_JSON = 16_000
MAX_DEBATE_CLAIM = 300
MAX_DEBATE_TEXT = 4_000
MAX_DEBATE_TURN = 1_000
_DEBATE_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})[ \t]*lh-debate(?:[ \t]|$)", re.I | re.M)
# _INVISIBLE minus newline and tab: a card's Markdown keeps its paragraphs and lists.
_DEBATE_INVISIBLE = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e"
                               "\u2060-\u2064\u2066-\u2069\ufeff]")


def _debate_text(value, limit: int):
    """One card's Markdown, 1..limit chars after cleaning; None when it is not that."""
    if not isinstance(value, str):
        return None
    text = _DEBATE_INVISIBLE.sub("", value.replace("\r\n", "\n")).strip()
    return text if 0 < len(text) <= limit else None


_JSON_STRING = re.compile(r'"(?:[^"\\]|\\[\s\S])*"')
_DEBATE_MATH = re.compile(r"(?<!\\)\$(?![\s$])[^$]+?(?<![\\\s])\$(?![\d$])")
_LATEX_COMMAND = re.compile(r"\\\\|\\(?!u[0-9a-fA-F]{4})([A-Za-z]{2,})")


def _escape_debate_math(body: str) -> str:
    """Preserve single LaTeX command slashes generated inside JSON string math spans."""
    def escape_command(match):
        return "\\" + match[0] if match[1] else match[0]

    def repair_math(match):
        return _LATEX_COMMAND.sub(escape_command, match[0])

    return _JSON_STRING.sub(lambda m: _DEBATE_MATH.sub(repair_math, m[0]), body)


def _normalize_debate_payload(spec: dict) -> dict:
    verdict = spec.get("verdict")
    if not isinstance(verdict, str):
        return spec
    text = verdict.strip()
    leading_word = re.match(r"[a-z]+\b", text.casefold())
    rating = _DEBATE_RATING_ALIASES.get(leading_word[0], "partial") if leading_word else "partial"
    if not text or text.casefold() in _DEBATE_RATING_ALIASES:
        text = DEBATE_RATINGS[rating]
    return {**spec, "verdict": {"rating": rating, "text": text}}


def parse_debate(body):
    """One ``lh-debate`` body -> ``{position, claim?, counter?, your_turn?, verdict?}``, or None
    for invalid input. A verdict string is normalized to ``{rating: strong|partial|weak, text}``
    before checking the allowed keys and bounded strings."""
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_DEBATE_JSON:
        return None
    try:
        data = json.loads(_escape_debate_math(body), object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict):
        return None
    data = _normalize_debate_payload(data)
    if not set(data) <= DEBATE_FIELDS or "position" not in data:
        return None
    out = {}
    for key, limit in (("position", MAX_DEBATE_TEXT), ("counter", MAX_DEBATE_TEXT), ("your_turn", MAX_DEBATE_TURN)):
        if key in data:
            out[key] = _debate_text(data[key], limit)
            if out[key] is None:
                return None
    if "claim" in data:
        out["claim"] = _offer_text(data["claim"], MAX_DEBATE_CLAIM)
        if out["claim"] is None:
            return None
    if "verdict" in data:
        verdict = data["verdict"]
        if (not isinstance(verdict, dict) or set(verdict) != {"rating", "text"}
                or not isinstance(verdict["rating"], str) or verdict["rating"] not in DEBATE_RATINGS):
            return None
        text = _debate_text(verdict["text"], MAX_DEBATE_TEXT)
        if text is None:
            return None
        out["verdict"] = {"rating": verdict["rating"], "text": text}
    return out


def _split_debates(text: str):
    """Lift fenced ``lh-debate`` blocks out of markdown, as ``_split_visuals`` does for visuals:
    (text with nonce placeholders, [(token, body)]). Other fences are copied through, so an
    ``lh-debate`` line inside a code block stays code; an unclosed block or one past
    ``MAX_DEBATES`` is left to the markdown engine, which shows it as code."""
    lines = text.split("\n")
    out, found, i = [], [], 0
    nonce = secrets.token_hex(6)
    while i < len(lines):
        m = _FENCE_OPEN.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        j = _fence_end(lines, i, m.group(2))
        if _fence_language(m) == DEBATE_LANG and j < len(lines) and len(found) < MAX_DEBATES:
            token = f"LHDEB{nonce}N{len(found)}"
            found.append((token, "\n".join(lines[i + 1:j])))
            out += ["", token, ""]
        else:
            out += lines[i:j + 1]
        i = j + 1
    return "\n".join(out), found


def _debate_field(eng: dict, text: str) -> str:
    """One card's text through the reply's own markdown engine, else escaped."""
    try:
        out = _markdown_html(eng, text)
    except Exception:  # noqa: BLE001 - a field that does not render shows escaped
        out = None
    return out if isinstance(out, str) and safe_fragment(out) else escaped(text)


def _debate_html(eng: dict, body: str) -> str:
    """One debate turn as position / counter cards, then the verdict and the learner's turn;
    an invalid block shows its text escaped as code with a plain note, never as raw JSON."""
    turn = parse_debate(body)
    if turn is None:
        return ('<section class="lh-debate lh-debate-error" data-part="debate-error"><p class="lh-truncated" role="note">'
                'This debate turn could not be laid out as cards, so the tutor\u2019s text is shown as written.</p>'
                f'<pre class="md-code" data-lang="json"><code>{html.escape(body, quote=True)}</code></pre></section>')
    claim = (f'<div class="lh-debate-claim">{_debate_field(eng, turn["claim"])}</div>'
             if "claim" in turn else "")
    cards = ['<article class="lh-debate-card" data-side="position"><h4 class="lh-debate-k">Tutor\u2019s position</h4>'
             f'{claim}<div class="lh-debate-body">{_debate_field(eng, turn["position"])}</div></article>']
    if "counter" in turn:
        cards.append('<article class="lh-debate-card" data-side="counter"><h4 class="lh-debate-k">The other side</h4>'
                     f'<div class="lh-debate-body">{_debate_field(eng, turn["counter"])}</div></article>')
    parts = [f'<div class="lh-debate-sides">{"".join(cards)}</div>']
    if "verdict" in turn:
        rating = turn["verdict"]["rating"]
        parts.append(f'<aside class="lh-debate-verdict" data-part="debate-verdict" data-rating="{rating}">'
                     '<h4 class="lh-debate-k">Verdict on your reasoning</h4>'
                     f'<p class="lh-debate-rating"><span class="lh-badge">{DEBATE_RATINGS[rating]}</span></p>'
                     f'<div class="lh-debate-body">{_debate_field(eng, turn["verdict"]["text"])}</div></aside>')
    if "your_turn" in turn:
        parts.append('<aside class="lh-debate-turn" data-part="debate-turn"><h4 class="lh-debate-k">Your turn</h4>'
                     f'<div class="lh-debate-body">{_debate_field(eng, turn["your_turn"])}</div>'
                     '<p class="lh-debate-hint">Argue back in the message box, with Debate still chosen.</p></aside>')
    return f'<section class="lh-debate" data-part="debate" aria-label="Debate">{"".join(parts)}</section>'


_CHECK_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})[ \t]*lh-check(?:[ \t]|$)", re.I | re.M)


def _split_fence_kind(text: str, lang: str, cap: int, prefix: str, *, convert=None):
    lines = text.split("\n")
    out, found, i = [], [], 0
    nonce = secrets.token_hex(6)
    while i < len(lines):
        m = _FENCE_OPEN.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        j = _fence_end(lines, i, m.group(2))
        replacement = None
        if _fence_language(m) == lang and j < len(lines) and len(found) < cap:
            body = "\n".join(lines[i + 1:j])
            replacement = convert(body) if convert else body
        if replacement is not None:
            token = f"{prefix}{nonce}N{len(found)}"
            found.append((token, replacement))
            out += ["", token, ""]
        else:
            out += lines[i:j + 1]
        i = j + 1
    return "\n".join(out), found


def can_append_simulator(text: str, sim_id: str) -> bool:
    """Keep the simulator limit and avoid duplicates when formatting a local reply."""
    _, blocks = _split_fence_kind(text, render_sims.SIM_LANG, render_sims.MAX_SIMS, "LHSM",
                                  convert=render_sims.parse_sim)
    return len(blocks) < render_sims.MAX_SIMS and all(spec["sim_id"] != sim_id for _, spec in blocks)


def _debate_markdown_html(eng: dict, text: str) -> str:
    """``_markdown_html`` with fenced ``lh-debate`` and ``lh-check`` blocks."""
    has_deb = bool(_DEBATE_FENCE.search(text))
    has_chk = bool(_CHECK_FENCE.search(text))
    if not (has_deb or has_chk):
        return _markdown_html(eng, text)
    stripped = text
    debates, checks = [], []
    if has_deb:
        stripped, debates = _split_debates(stripped)
    if has_chk:
        stripped, checks = _split_fence_kind(stripped, render_checks.CHECK_LANG, render_checks.MAX_CHECKS, "LHCHK")
    out = _markdown_html(eng, stripped)
    for token, body in debates:
        block = _debate_html(eng, body)
        out = out.replace(f"<p>{token}</p>", block) if f"<p>{token}</p>" in out else out.replace(token, block)
    for token, body in checks:
        block = render_checks.check_html(body)
        out = out.replace(f"<p>{token}</p>", block) if f"<p>{token}</p>" in out else out.replace(token, block)
    return out



_TUTOR_FENCE_HTML = re.compile(
    r'<pre class="md-code" data-lang="(lh-offer|lh-mode|lh-action|lh-debate|lh-check|lh-sim|lh-scenario|(?:lh-)?visual)"( data-fence-open="true")?>'
    r'<code class="language-\1">(.*?)</code></pre>', re.I | re.S,
)


def _nested_tutor_fences(eng: dict, content: str, offers: list, directives: dict | None = None,
                         scenario: str | None = None) -> str:
    """Handle remaining tutor fences in Markdown output, including nested ones."""
    seen = {(offer["kind"], offer["topic"].casefold()) for offer in offers}
    visuals = content.count('<figure class="lh-visual"') + content.count('<figure class="lh-visual ')
    debates = content.count('<section class="lh-debate"') + content.count('<section class="lh-debate ')
    checks = content.count('data-part="check-host"') + content.count('data-part="check-error"')
    sims = 0
    scenario_seen = False

    def convert(match):
        nonlocal visuals, debates, checks, sims, scenario_seen
        lang, is_open, escaped_code = match.groups()
        lang = lang.lower()
        body = html.unescape(escaped_code)
        if lang == "lh-scenario":
            if not scenario or is_open or scenario_seen:
                return ""
            scenario_seen = True
            return _scenario_html(eng, body, scenario)
        if lang == OFFER_LANG:
            offer = parse_offer(body) if not is_open else None
            if offer and len(offers) < MAX_OFFERS:
                key = (offer["kind"], offer["topic"].casefold())
                if key not in seen:
                    seen.add(key)
                    offers.append(offer)
            return ""
        if lang == MODE_LANG:
            if not is_open and directives is not None and directives.get("mode_suggestion") is None:
                directives["mode_suggestion"] = parse_mode_directive(body)
            return ""
        if lang == ACTION_LANG:
            if not is_open and directives is not None and not directives.get("actions"):
                directives["actions"] = parse_actions(body)
            return ""
        if not is_open and lang in VISUAL_LANGS and visuals < MAX_VISUALS:
            visuals += 1
            return _visual_html(eng, body)
        if not is_open and lang == DEBATE_LANG and debates < MAX_DEBATES:
            debates += 1
            return _debate_html(eng, body)
        if not is_open and lang == render_checks.CHECK_LANG and checks < render_checks.MAX_CHECKS:
            checks += 1
            return render_checks.check_html(body)
        if not is_open and lang == render_sims.SIM_LANG:
            spec = render_sims.parse_sim(body)
            if spec is None:
                return render_sims.sim_fallback_html(body)
            if sims < render_sims.MAX_SIMS:
                sims += 1
                return render_sims.sim_host_html(spec)
        return match[0]

    return _TUTOR_FENCE_HTML.sub(convert, content)

_AUTO_MATH_MASK = re.compile(
    r"(```[\s\S]*?```|~~~[\s\S]*?~~~"
    r"|`+[^`\n]*`+"
    r"|\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|\\\(.*?\\\)"
    r"|(?<!\\)\$(?!\s)(?:[^$\n\\]|\\[^\n])+?(?<!\s)(?<!\\)\$"
    r"|!?\[[^\]\n]*\]\([^)\n]+\)"
    r"|https?://[^\s<>()]+)",
    re.S,
)
_AUTO_MATH_STRONG = re.compile(
    r"(?<![\\*])\*\*(?![\s*])(?:[^*\r\n]|\*(?!\*)){1,400}(?<![\s\\*])\*\*(?!\*)"
)
_TABLE_PIPE_RE = re.compile(r"(?<!\\)\|")


def _auto_math_masks(text: str) -> list[tuple[int, int]]:
    spans = [mask.span() for mask in _AUTO_MATH_MASK.finditer(text)]
    if "**" not in text:
        return spans
    # Keep offsets and line breaks while treating code, links and explicit math as opaque.
    visible = _AUTO_MATH_MASK.sub(lambda mask: re.sub(r"[^\r\n]", "x", mask[0]), text)
    table_lines: set[int] = set()
    for strong in _AUTO_MATH_STRONG.finditer(visible):
        start, end = strong.span()
        line_start = visible.rfind("\n", 0, start) + 1
        if visible[line_start:start].lstrip().startswith("|"):
            if _TABLE_PIPE_RE.search(visible, start, end):
                continue  # Strong markup cannot span Markdown table cells.
            if line_start not in table_lines:
                # The chunks next to a delimiter can start mid-row. Keep its cell separators
                # outside auto-math even when the remaining chunk does not start with a pipe.
                line_end = visible.find("\n", end)
                spans.extend(pipe.span() for pipe in _TABLE_PIPE_RE.finditer(
                    visible, line_start, len(visible) if line_end < 0 else line_end
                ))
                table_lines.add(line_start)
        spans.extend(((start, start + 2), (end - 2, end)))
    return sorted(spans)


def _prewrap_auto_math(eng: dict, text: str) -> str:
    """Wrap valid bare-ASCII math shorthand (e.g. a_(n+1)-a_n) as \\(...\\) outside code/URLs/math."""
    mdet = eng.get("mathdetect")
    mml = eng.get("mathml")
    if mdet is None or mml is None or not isinstance(text, str) or not text:
        return text
    if not any(ch in text for ch in ("_", "^", "=", "<", ">", "≤", "≥", "≠", "≈", "∈", "→", "∑", "∏", "√", "∫")):
        return text

    parts: list[str] = []
    last = 0
    for start, end in _auto_math_masks(text):
        if start > last:
            parts.append(_auto_math_chunk(mdet, mml, text[last:start]))
        parts.append(text[start:end])
        last = end
    if last < len(text):
        parts.append(_auto_math_chunk(mdet, mml, text[last:]))
    return "".join(parts)


_BARE_SYMBOLIC_RE = re.compile(
    r"(?:(?<!_)[A-Za-z0-9)\]]_(?!_)[({A-Za-z0-9]|[A-Za-z0-9)\]]\^[({\-A-Za-z0-9]"
    r"|[A-Z]\s*=\s*\{|[≤≥≠≈∈∉⊂⊆∞∏∑∫√∀∃∧∨→⇒⇔])"
)


_TABLE_SEP_RE = re.compile(r"^\s*\|?[\s:\-]+\|[\s:\-|]*$")


def _auto_math_chunk_line(mdet, mml, line: str) -> str:
    if not line or not line.strip() or _TABLE_SEP_RE.match(line):
        return line
    if line.lstrip().startswith("|"):
        cells = _TABLE_PIPE_RE.split(line)
        return "|".join(_auto_math_segment(mdet, mml, cell) for cell in cells)
    return _auto_math_segment(mdet, mml, line)


def _auto_math_segment(mdet, mml, text: str) -> str:
    if not text or not text.strip():
        return text
    segs = mdet.merge_math_segments(
        mdet.auto_math_segments(text, split=mdet.split_mixed_text),
        math=("auto",),
        keep=("tex",),
    )
    out: list[str] = []
    for kind, val in segs:
        if kind != "auto" or not _BARE_SYMBOLIC_RE.search(val):
            out.append(val)
            continue
        tex = mdet.plain_tex(val)
        try:
            rendered = mml.latex_to_mathml(tex)
            if isinstance(rendered, str) and rendered.startswith("<math"):
                out.append(f"\\({tex}\\)")
            else:
                out.append(val)
        except Exception:
            out.append(val)
    return "".join(out)


def _auto_math_chunk(mdet, mml, chunk: str) -> str:
    if not chunk or not chunk.strip():
        return chunk
    if "|" not in chunk:
        return _auto_math_segment(mdet, mml, chunk)
    parts = re.split(r"(\r?\n)", chunk)
    return "".join(_auto_math_chunk_line(mdet, mml, p) if i % 2 == 0 else p for i, p in enumerate(parts))


def _engine_html(eng: dict, text: str, kind: str, lang, display: bool, *, auto_math: bool = True):
    if kind == "markdown" and "markdown" in eng:
        body = _prewrap_auto_math(eng, text) if auto_math else text
        return _debate_markdown_html(eng, body), "markdown"
    if kind == "math" and "mathml" in eng:
        math = eng["mathml"].latex_to_mathml(text.strip(), display=display)
        return (f'<div class="md-math">{math}</div>' if display else math), "mathml"
    if kind == "code" and "codefmt" in eng:
        tag = f' data-lang="{html.escape(lang)}"' if lang else ""
        cls = f' class="language-{html.escape(lang)}"' if lang else ""
        return f'<pre class="md-code"{tag}><code{cls}>{eng["codefmt"].highlight(text, lang)}</code></pre>', "codefmt"
    return None, "escaped"


_STEERING_LINE = re.compile(r"(?im)^\s*\[STEERING\b[^\]\n]*\]\s*(?:\n|$)")
_STEERING_MARKER = re.compile(r"\[STEERING\b[^\]\n]*\]", re.I)
_INLINE_DOLLAR_MATH = re.compile(r"(?<!\\)\$\$(?=\S)(.{1,240}?)(?<=\S)\$\$")
_INLINE_BRACKET_MATH = re.compile(r"\\\[(?=\S)(.{1,240}?)(?<=\S)\\\]")
_EXTRA_DISPLAY_DOLLARS = re.compile(r"^( {0,3}\$\$[^$]*\\[A-Za-z]+[^$]*?)\${3,4}([ \t]*)$")


def _strip_steering(text: str) -> str:
    """Remove internal steering directives before any user-visible rendering."""
    text = _STEERING_LINE.sub("", text)
    return _STEERING_MARKER.sub("", text)


def _normalize_inline_math(text: str) -> str:
    """Treat short, same-line math surrounded by prose as inline TeX."""
    text = re.sub(r"\\rule(?:\[[^\]]*\])?\{[^}]*\}\{[^}]*\}", r"\\underline{\\quad}", text)
    lines = text.splitlines(keepends=True)
    bodies = [line.rstrip("\r\n") for line in lines]
    out = []
    fence_end = -1
    for index, (line, body) in enumerate(zip(lines, bodies)):
        ending = line[len(body):]
        if index > fence_end:
            if fence := _FENCE_OPEN.match(body):
                fence_end = _fence_end(bodies, index, fence.group(2))
            else:
                body = _EXTRA_DISPLAY_DOLLARS.sub(r"\g<1>$$\g<2>", body)

        def inline(match):
            before, after = body[:match.start()], body[match.end():]
            if before.strip() and after.strip():
                return r"\(" + match.group(1) + r"\)"
            return match.group(0)

        body = _INLINE_DOLLAR_MATH.sub(inline, body)
        body = _INLINE_BRACKET_MATH.sub(inline, body)
        out.append(body + ending)
    return "".join(out)


def render_text(text, *, kind="markdown", lang=None, display=False, scenario=None, engines=None, auto_math: bool = True) -> dict:
    """One text as an HTML fragment. ``kind``: markdown (default), math (LaTeX), code, text."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    if lang is not None and (not isinstance(lang, str) or not LANG.fullmatch(lang)):
        raise ValueError("lang must be a short language name such as 'python'")
    if not isinstance(display, bool):
        raise ValueError("display must be true or false")
    if scenario is not None and (kind != "markdown" or scenario not in ("compare", "reveal", tutor_proportion.MODE)):
        raise ValueError("Unsupported scenario mode for a Markdown reply")
    truncated = len(text) > MAX_TEXT
    source = text[:MAX_TEXT]
    offers = []
    proportions = []
    directives = {"mode_suggestion": None, "actions": []}
    if kind == "markdown":  # before markdown and before the escaped fallback (R16 H3)
        source = _strip_steering(source)
        source = _normalize_inline_math(source)
        source, offers, mode_suggestion, actions = split_directives(_legacy_options_markdown(source))
        directives = {"mode_suggestion": mode_suggestion, "actions": actions}
        if scenario == tutor_proportion.MODE and not truncated:
            source, proportions = _split_fence_kind(source.replace("\r\n", "\n"), "lh-scenario", 1, "LHPROP")
    eng = load_engines() if engines is None else engines
    out, used = None, "escaped"
    try:
        out, used = _engine_html(eng, source, kind, lang, display, auto_math=auto_math)
        if used == "markdown":
            nested = scenario if not truncated and scenario != tutor_proportion.MODE else None
            out = _nested_tutor_fences(eng, out, offers, directives, nested)
            for token, body in proportions:
                out = out.replace(f"<p>{token}</p>", _scenario_html(eng, body, tutor_proportion.MODE))
    except Exception:  # noqa: BLE001 - any engine failure means escaped text, never an error
        out, used = None, "escaped"
    if out is None or not safe_fragment(out):
        if kind == "markdown" and (proportions or _SCENARIO_MARKER.search(source)):
            out = _SCENARIO_UNAVAILABLE
        else:
            out = escaped(source, "code" if kind == "code" else "text")
        used = "escaped"
    if truncated:
        out += (f'<p class="lh-truncated" role="note">This text is longer than {MAX_TEXT:,} characters, '
                'so only the first part is shown here.</p>')
    result = {"html": out, "engine": used, "truncated": truncated, "chars": len(text)}
    if offers:
        result["offers"] = offers
    if directives.get("mode_suggestion"):
        result["mode_suggestion"] = directives["mode_suggestion"]
    if directives.get("actions"):
        result["actions"] = directives["actions"]
    return result


def _options(item: dict) -> dict:
    extra = set(item) - FIELDS - {"id"}
    if extra:
        raise ValueError(f"Unsupported render field: {sorted(extra)[0]}")
    return {"kind": item.get("kind", "markdown"), "lang": item.get("lang"), "display": item.get("display", False),
            "scenario": item.get("scenario")}


def render_request(payload) -> dict:
    """``POST render``: one ``{text, ...}`` or a batch ``{items: [{id, text, ...}]}``."""
    if not isinstance(payload, dict):
        raise ValueError("The render request must be a JSON object")
    if "items" in payload:
        if set(payload) != {"items"}:
            raise ValueError("A batch render request holds only 'items'")
        items = payload["items"]
        if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
            raise ValueError(f"items must be a list of 1 to {MAX_ITEMS} texts")
        total, seen, out = 0, set(), []
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not SAFE_ID.fullmatch(item["id"]):
                raise ValueError("Every item needs a short id")
            if item["id"] in seen:
                raise ValueError("Item ids must be unique")
            seen.add(item["id"])
            total += len(item.get("text") or "") if isinstance(item.get("text"), str) else 0
            if total > MAX_TOTAL:
                raise ValueError(f"A batch holds at most {MAX_TOTAL:,} characters")
            out.append({"id": item["id"], **render_text(item.get("text"), **_options(item))})
        return {"items": out}
    return render_text(payload.get("text"), **_options(payload))


# ------------------------------------------------------------------ study sections

def _app_data() -> Path:
    import study_timer  # the app data root every other store uses (study_timer.py:97-99)
    return study_timer._app_data()


def _read_view(path: Path):
    key = ("file", str(path), path.stat().st_mtime_ns)
    with _LOCK:
        if key not in _VIEWS:
            if len(_VIEWS) >= 2 * len(COURSES):
                _VIEWS.clear()
            if path.stat().st_size > MAX_VIEW_BYTES:
                raise ValueError(f"{path.name} is larger than expected; refusing to read it")
            _VIEWS[key] = json.loads(path.read_text(encoding="utf-8"))
        return _VIEWS[key]


def _contract_view(course: str, root, eng: dict):
    """A3's learner view of the course contract, found through B1's catalog resolver."""
    lv = eng.get("learner_view")
    if lv is None:
        return None
    try:
        import practice
        path = practice.package_path(course, root)
    except Exception:  # noqa: BLE001 - no resolver means no contract
        path = None
    if path is None or not Path(path).is_file():
        return None
    path = Path(path)
    key = ("contract", str(path), path.stat().st_mtime_ns, id(lv))
    with _LOCK:
        if key not in _VIEWS:
            if len(_VIEWS) >= 2 * len(COURSES):
                _VIEWS.clear()
            if path.stat().st_size > MAX_VIEW_BYTES:
                raise ValueError(f"{path.name} is larger than expected; refusing to read it")
            _VIEWS[key] = lv.learner_view(json.loads(path.read_text(encoding="utf-8")))
        return _VIEWS[key]


def guide_view(course: str, *, root=None, data_root=None, engines=None):
    """(view, source): the published guide (F5) first, else the contract; (None, None)."""
    published = Path(data_root if data_root is not None else _app_data()) / "guides" / course / "learner_view.json"
    if published.is_file():
        view = _read_view(published)
        if isinstance(view, dict) and isinstance(view.get("units"), list):
            import practice
            view = practice.normalize_published_view(view, course)
            if not practice.is_usable_published_view(course, view):
                view = None
            if view is not None:
                return study_wording.apply(view, course), "published"
    eng = load_engines(root) if engines is None else engines
    root = protocol_root(root)
    view = _contract_view(course, root, eng)
    if isinstance(view, dict):
        import practice
        view = study_wording.apply(practice.normalize_published_view(view, course), course)
    return (view, "contract") if isinstance(view, dict) else (None, None)


def _order(view: dict) -> list:
    rows = []
    for unit in view.get("units", []) if isinstance(view.get("units"), list) else []:
        if not isinstance(unit, dict):
            continue
        for s in unit.get("sections") if isinstance(unit.get("sections"), list) else []:
            if isinstance(s, dict) and isinstance(s.get("id"), str):
                rows.append((unit, s))
    return rows


def _matching_definitions(section, pointer, question):
    """The guide definition list has paired term/definition atoms with the same parent."""
    matches = {}
    if not question:
        return matches
    for block in section.get("blocks", []):
        if not isinstance(block, dict) or block.get("kind") != "deflist":
            continue
        items = block.get("data", {}).get("items") if isinstance(block.get("data"), dict) else None
        for item in items if isinstance(items, list) else []:
            data = item.get("data", {}) if isinstance(item, dict) else {}
            if not isinstance(data, dict):
                continue
            term, definition = data.get("term") or {}, data.get("definition") or {}
            if not isinstance(term, dict) or not isinstance(definition, dict):
                continue
            anchor, name = term.get("atom"), term.get("text")
            if not isinstance(anchor, str) or not re.fullmatch(re.escape(pointer) + r"/definitions/\d+/term", anchor):
                continue
            text = definition.get("text")
            if (definition.get("atom") == anchor.removesuffix("term") + "definition"
                    and isinstance(name, str) and 2 <= len(name.strip()) <= 100
                    and isinstance(text, str) and 0 < len(text.strip()) <= 550
                    and re.search(r"(?<!\w)" + re.escape(name.strip()) + r"(?!\w)", question, re.I)):
                matches[name.strip()] = text.strip()
    return {name: matches[name] for name in sorted(matches, key=len, reverse=True)[:2]}


def _matching_correction(section, pointer, question):
    """Retrieve an authored misconception correction when the learner describes it."""
    words = set(re.findall(r"[^\W\d_]{4,}", question.casefold()))
    words -= {"about", "always", "could", "does", "from", "have", "into", "please", "should",
              "that", "their", "them", "there", "these", "this", "what", "when", "where", "which", "with"}
    best_score, best = 1, None
    for block in section.get("blocks", []):
        if not isinstance(block, dict) or block.get("kind") != "caution":
            continue
        data = block.get("data")
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            continue
        for item in data["items"]:
            pair = item.get("data") if isinstance(item, dict) else None
            if not isinstance(pair, dict):
                continue
            premise, fix = pair.get("first"), pair.get("second")
            if not isinstance(premise, dict) or not isinstance(fix, dict):
                continue
            anchor, text, correction = premise.get("atom"), premise.get("text"), fix.get("text")
            if (not isinstance(anchor, str) or not isinstance(text, str) or not isinstance(correction, str)
                    or not re.fullmatch(re.escape(pointer) + r"/misconceptions/\d+/misconception", anchor)
                    or fix.get("atom") != anchor.removesuffix("misconception") + "correction"
                    or not 0 < len(correction.strip()) <= 550):
                continue
            score = len(words.intersection(re.findall(r"[^\W\d_]{4,}", text.casefold())))
            if score > best_score:
                best_score, best = score, correction.strip()
    return best


def teaching_reference(course: str, unit_id: str, section_id: str, *, question="", include_correction=True):
    """Read complete teaching fields for one verified Study location, excluding exercises and answers."""
    if course not in COURSES:
        return {}
    reference = {}
    if unit_id == UNIT0_ID:
        topic = _load_unit0_rich(course=course).get(section_id, {})
        fields = {"summary": topic.get("summary"), "intuition": topic.get("plain_english_hook")}
    else:
        view, _ = guide_view(course)
        matches = [section for unit, section in _order(view or {})
                   if unit.get("id") == unit_id and section["id"] == section_id]
        if len(matches) != 1:
            return {}
        section = matches[0]
        pointer = section.get("ptr")
        if not isinstance(pointer, str) or not re.fullmatch(r"/units/\d+/sections/\d+", pointer):
            return {}
        blocks = {block.get("atom"): block.get("text") for block in section.get("blocks", [])
                  if isinstance(block, dict) and isinstance(block.get("atom"), str)}
        fields = {name: blocks.get(f"{pointer}/{name}") for name in ("summary", "explanation", "intuition")}
        if definitions := _matching_definitions(section, pointer, question):
            reference["definitions"] = definitions
        if include_correction and question and (correction := _matching_correction(section, pointer, question)):
            reference["correction"] = correction
    for name, value in fields.items():
        if isinstance(value, str) and value.strip():
            candidate = {**reference, name: value.strip()}
            if len(json.dumps(candidate, ensure_ascii=False)) <= 2400:
                reference = candidate
    return reference


def _brief(unit, s) -> dict:
    return {"id": s["id"], "title": str(s.get("title") or ""), "unit_id": str(unit.get("id") or "")}


def _glossary(view: dict, fragment: str) -> dict:
    """Definitions for the glossary terms the fragment links to (A3 marks first uses)."""
    wanted = set(_GLOSS_REF.findall(fragment))
    out = {}
    for b in view.get("glossary", []):
        data = b.get("data") if isinstance(b, dict) else None
        gid = data.get("gid") if isinstance(data, dict) else None
        if gid in wanted:
            term = (data.get("term") or {}).get("text") or ""
            definition = (data.get("definition") or {}).get("text") or ""
            out[gid] = {"term": str(term)[:200], "definition": str(definition)[:MAX_GLOSS_CHARS]}
    return out



UNIT0_ID = "unit-0-foundations"
UNIT0_TITLE = "Unit 0 · Math Foundations"
UNIT0_SPEC = {
    "math-analysis": (UNIT0_TITLE, "unit0-math-foundations.json"),
    "statistics": ("Unit 0 · Probability & Math Foundations", "unit0-statistics-foundations.json"),
    "python": ("Unit 0 · Computing, Python & Production AI Foundations", "unit0-python-foundations.json"),
    "sql-databases": ("Unit 0 · Relational & SQLite Foundations", "unit0-sql-foundations.json"),
    "german": ("Unit 0 · German Survival Grammar & Sounds", "unit0-german-foundations.json"),
    "german-c1": ("Unit 0 · B2→C1 Syntactic Bridge & Compression", "unit0-german-c1-foundations.json"),
    "spanish": ("Unit 0 · Spanish Sounds, Stress, Ser/Estar & Core Invariants", "unit0-spanish-foundations.json"),
    "artificial-intelligence": ("Unit 0 · Search, Logic & Probability Foundations for AI", "unit0-ai-foundations.json"),
    "computer-vision": ("Unit 0 · Arrays, Signals & Gradients for Vision", "unit0-cv-foundations.json"),
    "cloud-computing": ("Unit 0 · Linux CLI, HTTP & Containers Foundations", "unit0-cloud-foundations.json"),
    "oop-functional-python": ("Unit 0 · Pre-OOP Python, Tests & Architecture Refresher", "unit0-oop-foundations.json"),
    "communication-business": ("Unit 0 · Communication & Evidence Foundations", "unit0-comm-foundations.json"),
    "interdisciplinary-knowledge": ("Unit 0 · Inquiry, Evidence & Synthesis Foundations", "unit0-interdisciplinary-foundations.json"),
}
UNIT0_PREFIXES = ("P0.", "S0.", "PY0.", "SQL0.", "DEC0.", "DE0.", "ES0.", "AI0.", "CV0.", "CC0.", "OOP0.",
                  "CB0.", "IK0.")
_UNIT0_CACHE = {}
_P0_SUB_ORDER = {"division": 1, "mixed": 2}
_UNIT0_DENSE = re.compile(
    r"\b(?:field\s+(?:axioms?|properties)|(?:real|university(?:-level)?)\s+analysis|taylor\s+series|"
    r"bounds[-\s]+checking|bytecode|cpython\s+vm|pyodide|three[-\s]+valued\s+logic|schwas?|"
    r"pro[-\s]+drop|hypervisors?)\b", re.I
)


def is_unit0_section(course: str, section_id: str) -> bool:
    return course in UNIT0_SPEC and isinstance(section_id, str) and section_id.startswith(UNIT0_PREFIXES)


def _p0_sort_key(topic_id: str) -> tuple[int, int, int, str]:
    """Sort foundation IDs numerically, preserving the named P0.5 follow-ups."""
    m = re.fullmatch(r"(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK)(\d+)\.(\d+)(?:\.([a-z0-9_-]+))?",
                     str(topic_id or "").strip(), re.I)
    if not m:
        return (999, 999, 999, str(topic_id))
    unit_num = int(m.group(1))
    sec_num = int(m.group(2))
    sub = (m.group(3) or "").lower()
    sub_rank = int(sub) + 2 if sub.isdecimal() else _P0_SUB_ORDER.get(sub, 0 if not sub else 50)
    return (unit_num, sec_num, sub_rank, sub)


def _esc_u0(text: object) -> str:
    import html
    return html.escape(str(text or ""), quote=True)


def _load_unit0_rich(root=None, course: str = "math-analysis") -> dict:
    spec = UNIT0_SPEC.get(course)
    if not spec:
        return {}
    base = Path(root) if root else APP_ROOT
    path = base / "setup" / spec[1]
    if not path.is_file():
        return {}
    try:
        st = path.stat()
        key = (course, str(path), st.st_mtime_ns, st.st_size)
        with _LOCK:
            cached = _UNIT0_CACHE.get(key)
            if cached is not None:
                return cached
        data = json.loads(path.read_text(encoding="utf-8"))
        out = {row["id"]: row for row in (data.get("topics") or []) if isinstance(row, dict) and row.get("id")}
        with _LOCK:
            if len(_UNIT0_CACHE) > 16:
                _UNIT0_CACHE.clear()
            _UNIT0_CACHE[key] = out
        return out
    except (OSError, ValueError):
        return {}


def _u0_items(value):
    return value if isinstance(value, list) else [value] if value is not None else []


def _u0_micro_steps(topic):
    prefix = f"{topic.get('id')}."
    for index, step in enumerate(_u0_items(topic.get("micro_steps")), 1):
        if isinstance(step, str):
            step = {"summary": step}
        if isinstance(step, dict):
            sid = step.get("id")
            if not isinstance(sid, str) or not SAFE_ID.fullmatch(sid) or not sid.startswith(prefix):
                sid = f"{prefix}{index}"
            yield sid, step


def _render_unit0_fragment(topic: dict, index: int, total: int, eng=None, *, course="math-analysis") -> str:
    render_mod = (eng or {}).get("render")
    tex_inst = None
    if render_mod is not None and hasattr(render_mod, "Renderer"):
        try:
            tex_inst = render_mod.Renderer({"units": []}, eng)
        except Exception:
            tex_inst = None

    def fmt(val: object) -> str:
        text = str(val or "")
        if tex_inst is not None:
            try:
                return tex_inst.inner({"kind": "plain", "text": text})
            except Exception:
                pass
        return _esc_u0(text)

    def fmt_math(val: object, *, inline: bool = False) -> str:
        text = str(val or "").strip()
        if tex_inst is not None and text:
            try:
                return tex_inst.inner({"kind": "math", "text": text, "data": {"inline": inline}})
            except Exception:
                pass
        return _esc_u0(text)

    def text_blocks(value):
        if isinstance(value, str) and value.strip():
            return f'<p>{fmt(value)}</p>'
        if isinstance(value, list):
            return "".join(text_blocks(item) for item in value)
        if isinstance(value, dict):
            heading = f'<h5>{fmt(value["title"])}</h5>' if value.get("title") else ""
            return heading + "".join(text_blocks(value.get(key)) for key in (
                "text", "summary", "scenario", "question", "example", "explanation", "reasoning", "answer", "code", "sql", "problem", "solution", "steps"
            ))
        return ""

    tid = _esc_u0(topic.get("id", ""))
    title = fmt(topic.get("title", tid))
    summary = str(topic.get("summary") or "").strip()
    hook = str(topic.get("plain_english_hook") or "").strip()
    intuition = str(topic.get("intuitive_explanation") or "").strip()
    formal_summary = summary if (hook and summary != hook) or _UNIT0_DENSE.search(summary) else ""
    opening = hook or (summary if not formal_summary else "")
    if not opening and not intuition:
        opening = "Practise this skill before using it in later lessons."
    key_points = [kp for kp in (topic.get("key_points") or []) if kp]
    considerations = [c for c in _u0_items(topic.get("considerations")) if isinstance(c, str) and c.strip()]
    defs = [d for d in (topic.get("definitions") or []) if isinstance(d, dict)]
    formulas = [f for f in (topic.get("formulas") or []) if isinstance(f, dict)]
    procedure = [st for st in _u0_items(topic.get("procedure")) if isinstance(st, (str, dict)) and st]
    how_to = [g for g in (topic.get("how_to_guides") or []) if isinstance(g, dict)]
    recognition = [r for r in (topic.get("recognition_signals") or []) if isinstance(r, dict)]
    alternatives = [a for a in (topic.get("alternative_methods") or []) if isinstance(a, dict)]
    notes = [n for n in (topic.get("notes") or []) if n]
    exam_guide = topic.get("exam_phrasing_guide") if isinstance(topic.get("exam_phrasing_guide"), dict) else {}
    worked = [w for w in (topic.get("worked_examples") or []) if isinstance(w, dict)]
    mistakes = [m for m in (topic.get("watch_out") or []) if isinstance(m, dict)]
    exercises = [q for q in (topic.get("exercises") or []) if isinstance(q, dict)]

    parts = [
        f'<section class="sec-body" data-topic-id="{tid}" data-course="{_esc_u0(course)}">',
        f'<h3><span class="num title" data-atom="number">{tid}</span> <span class="ttl title" data-atom="title">{title}</span></h3>',
        f'<div class="focus" data-layer="1"><h5>Foundation Bridge ({index + 1} of {total})</h5>',
    ]
    badges = []
    stage = topic.get("stage")
    tier = str(topic.get("tier") or "").lower()
    if stage:
        stage_label = str(stage)
        if re.fullmatch(r"[a-z]+(?:[_-][a-z]+)*", stage_label):
            stage_label = re.sub(r"[_-]+", " ", stage_label).capitalize()
        badges.append(f'<span class="u0-stage-pill">{_esc_u0(stage_label)}</span>')
    if tier in {"essential", "supporting", "enrichment"}:
        badges.append(f'<span class="u0-tier-pill" data-tier="{tier}">{tier.title()}</span>')
    relevance = [f'<span class="u0-relevance-pill">{fmt(unit)}</span>'
                 for unit in _u0_items(topic.get("unit_relevance")) if isinstance(unit, str) and unit.strip()]
    if relevance:
        badges.extend(relevance)
    if badges:
        parts.append(f'<div class="u0-pills">{"".join(badges)}</div>')
    if opening:
        parts.append(f'<p class="u0-hook">{fmt(opening)}</p>')
    prerequisites = [fmt(p) for p in _u0_items(topic.get("prereq_ids")) if isinstance(p, str) and p.strip()]
    if prerequisites:
        parts.append(f'<p><strong>Prerequisites</strong> {", ".join(prerequisites)}</p>')
    objectives = [fmt(o) for o in _u0_items(topic.get("learning_objectives")) if isinstance(o, str) and o.strip()]
    if objectives:
        parts.append('<h5>Learning objectives</h5><ul>' + "".join(f'<li>{o}</li>' for o in objectives) + '</ul>')
    if intuition:
        parts.append(f'<h5>Why it works from scratch</h5><p>{fmt(intuition)}</p>')
    if key_points:
        parts.append('<h5>Key points</h5><ul>' + "".join(f'<li>{fmt(kp)}</li>' for kp in key_points) + '</ul>')
    parts.append('</div>')

    def end_layer(start, number):
        if len(parts) > start:
            parts.insert(start, f'<div class="u0-layer" data-layer="{number}">')
            parts.append('</div>')
        return len(parts)

    layer_start = len(parts)
    dcards = []
    svg_engine = (eng or {}).get("svg")
    for visual in [*_u0_items(topic.get("diagrams")), *_u0_items(topic.get("visual_spec"))]:
        spec = visual if isinstance(visual, dict) else {"svg": visual}
        drawn = spec.get("svg")
        if spec.get("kind") and svg_engine is not None:
            try:
                drawn = svg_engine.render(_normalize_visual_payload(spec))
            except Exception:  # noqa: BLE001 - the written lesson stays available if its visual cannot render
                pass
        caption = spec.get("caption") or spec.get("title")
        if isinstance(drawn, str) and re.match(r"\s*<svg\b", drawn) and safe_fragment(drawn):
            cap = f'<figcaption class="u0-figcap">{fmt(caption)}</figcaption>' if caption else ""
            dcards.append(f'<figure class="u0-figure"><div class="u0-svg-wrap">{drawn}</div>{cap}</figure>')
        elif caption or spec.get("description"):
            dcards.append(f'<p>{fmt(spec.get("description") or caption)}</p>')
    if dcards:
        parts.append(f'<section class="grp role-diagrams"><h4>Visual mental models</h4>{"".join(dcards)}</section>')

    notation = topic.get("notation_guide")
    if isinstance(notation, dict) and not any(key in notation for key in ("latex", "symbol", "term")):
        notation = [{"symbol": symbol, "meaning": meaning} for symbol, meaning in notation.items()]
    notation_rows = []
    for entry in _u0_items(notation):
        if isinstance(entry, dict):
            symbol = fmt_math(entry["latex"], inline=True) if entry.get("latex") else fmt(entry.get("symbol") or entry.get("term"))
            label = f' <span>{fmt(entry["spoken"])}</span>' if entry.get("spoken") else ""
            meaning = fmt(entry.get("meaning") or entry.get("definition") or entry.get("explanation"))
            notation_rows.append(f'<dt>{symbol}{label}</dt><dd>{meaning}</dd>')
    notation_html = f'<dl>{"".join(notation_rows)}</dl>' if notation_rows else text_blocks(notation)
    if notation_html:
        parts.append(f'<section class="grp role-notation"><h4>Notation guide</h4>{notation_html}</section>')

    sym_ref = [sr for sr in (topic.get("symbol_reference") or []) if isinstance(sr, dict)]
    if sym_ref:
        rows_html = []
        for sr in sym_ref:
            tex_or_sym = sr.get("latex") or sr.get("symbol") or ""
            sym_cell = fmt_math(tex_or_sym, inline=True) if tex_or_sym else _esc_u0(sr.get("symbol", ""))
            spoken = _esc_u0(sr.get("spoken", ""))
            meaning = fmt(sr.get("meaning", ""))
            where = fmt(sr.get("where_seen", ""))
            trap = fmt(sr.get("common_trap", ""))
            cat = _esc_u0(sr.get("category", ""))
            rows_html.append(
                f'<tr>'
                f'<td class="symref-sym">{sym_cell}</td>'
                f'<td><span class="symref-spoken">{spoken}</span>{f"<span class=tag>{cat}</span>" if cat else ""}</td>'
                f'<td>{meaning}{f"<div class=symref-where><strong>Where:</strong> {where}</div>" if where else ""}'
                f'{f"<div class=symref-trap><strong>Trap:</strong> {trap}</div>" if trap else ""}</td>'
                f'</tr>'
            )
        parts.append(
            '<section class="grp role-symbols"><details class="u0-fold"><summary>Course-Book Symbols &amp; Notation Bridge</summary>'
            '<p class="lh-small">Read each symbol aloud, check its plain meaning, where it appears in the course book, and common traps.</p>'
            '<div class="scroll"><table class="symref-table"><thead><tr><th>Symbol</th><th>Read aloud / Topic</th><th>Meaning &amp; Trap</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody></table></div></details></section>'
        )

    layer_start = end_layer(layer_start, 2)
    if defs:
        dl = "".join(f'<dt>{fmt(d.get("term"))}</dt><dd>{fmt(d.get("meaning") or d.get("definition"))}</dd>' for d in defs)
        parts.append(f'<section class="defs"><h4>Definitions</h4><dl>{dl}</dl></section>')

    if formulas:
        fcards = []
        for f in formulas:
            syms_html = ""
            if isinstance(f.get("symbols"), list) and f["symbols"]:
                srows = []
                for sym in f["symbols"]:
                    if not isinstance(sym, dict):
                        continue
                    extras_sym = "".join(
                        f'<span class="sf"><b class="k">{_esc_u0(lbl)}</b> <span class="v">{fmt(sym[k])}</span></span>'
                        for k, lbl in (("spoken", "Read as"), ("domain", "Domain"), ("unit", "Unit"), ("common_trap", "Watch out"))
                        if sym.get(k)
                    )
                    srows.append(
                        f'<div class="symrow"><dt><span class="sym">{fmt_math(sym.get("symbol", ""), inline=True)}</span></dt>'
                        f'<dd><span class="sf">{fmt(sym.get("meaning", ""))}</span>{extras_sym}</dd></div>'
                    )
                syms_html = f'<div class="symlegend"><p class="symhead">Symbols</p><dl class="symbols">{"".join(srows)}</dl></div>'
            extra_html = []
            for key, label_txt in (("when_to_use", "When to use"), ("when_not_to_use", "When NOT to use"),
                                   ("real_world_example", "Real-world example"), ("exam_clues", "Exam clues"),
                                   ("answer_example", "Worked check"), ("common_mistake", "Watch out")):
                if f.get(key):
                    extra_html.append(f'<p class="kv fmeaning text"><b class="k">{_esc_u0(label_txt)}</b> <span class="v">{fmt(f[key])}</span></p>')
            extras_wrap = f'<div class="fextras">{"".join(extra_html)}</div>' if extra_html else ''
            fcards.append(
                f'<div class="formula fcard"><h5 class="fname subhead">{fmt(f.get("name", "Formula"))}</h5>'
                f'<div class="expr math">{fmt_math(f.get("expression", ""))}</div>'
                f'<p class="kv fmeaning text"><b class="k">Meaning</b> <span class="v">{fmt(f.get("meaning", ""))}</span></p>'
                f'{syms_html}{extras_wrap}</div>'
            )
        parts.append(f'<section class="grp role-formulas"><h4>Formulas</h4>{"".join(fcards)}</section>')

    if recognition:
        rcards = "".join(
            f'<div class="lst">'
            f'<p><strong>Signal:</strong> {fmt(r.get("clue", ""))}</p>'
            f'<p><strong>Meaning:</strong> {fmt(r.get("meaning", ""))}</p>'
            f'<p><strong>Action:</strong> {fmt(r.get("action", ""))}</p>'
            f'</div>'
            for r in recognition
        )
        parts.append(f'<section class="grp role-recognition"><h4>How to recognize &amp; identify what is asked</h4>{rcards}</section>')

    if considerations or procedure:
        parts.append('<section class="grp role-procedure"><h4>How to apply it</h4>')
        if considerations:
            parts.append('<div class="lh-application-checks"><h5>Before you start</h5><ul>'
                         + "".join(f'<li>{fmt(c)}</li>' for c in considerations) + '</ul></div>')
        if procedure:
            steps = []
            for step in procedure:
                if isinstance(step, str):
                    steps.append(f'<li>{fmt(step)}</li>')
                    continue
                title = step.get("title") or step.get("step")
                heading = f'<strong>{fmt(title)}</strong>' if isinstance(title, str) else ""
                details = "".join(text_blocks(step.get(field)) for field in ("action", "write", "why", "example"))
                if heading or details:
                    steps.append(f'<li>{heading}{details}</li>')
            if steps:
                parts.append('<div class="lh-application-steps"><h5>Steps</h5><ol class="steps">'
                             + "".join(steps) + '</ol></div>')
        parts.append('</section>')

    if how_to:
        gcards = []
        for g in how_to:
            when_h = f'<div class="howto-when"><p class="kv"><b class="k">When to use</b> <span class="v">{fmt(g.get("when_to_use"))}</span></p></div>' if g.get("when_to_use") else ''
            cons = g.get("considerations") or []
            if isinstance(cons, list) and cons:
                cons_h = '<div class="howto-cons"><p class="kv"><b class="k">Before you start</b></p><ul>' + "".join(f'<li>{fmt(c)}</li>' for c in cons) + '</ul></div>'
            elif isinstance(cons, str) and cons.strip():
                cons_h = f'<div class="howto-cons"><p class="kv"><b class="k">Before you start</b> <span class="v">{fmt(cons)}</span></p></div>'
            else:
                cons_h = ''
            steps_li = []
            for st in (g.get("steps") or []):
                if isinstance(st, dict):
                    st_t = f'<strong class="howto-step-title">{fmt(st.get("title"))}</strong>' if st.get("title") else ''
                    st_a = f'<div class="howto-step-act">{fmt(st.get("action"))}</div>' if st.get("action") else ''
                    st_w = f'<div class="howto-step-why">{fmt(st.get("why"))}</div>' if st.get("why") else ''
                    steps_li.append(f'<li>{st_t}{st_a}{st_w}</li>')
                else:
                    steps_li.append(f'<li><div class="howto-step-body">{fmt(st)}</div></li>')
            sheet_h = f'<div class="howto-sheet"><p class="kv"><b class="k">On the exam sheet</b> <span class="v">{fmt(g.get("exam_sheet"))}</span></p></div>' if g.get("exam_sheet") else ''
            fix_h = f'<div class="howto-fix"><p class="kv"><b class="k">Catch &amp; fix</b> <span class="v">{fmt(g.get("catch_and_fix"))}</span></p></div>' if g.get("catch_and_fix") else ''
            gcards.append(
                f'<div class="howto-card"><h5 class="howto-title">{fmt(g.get("title", "How to"))}</h5>'
                f'{when_h}{cons_h}<ol class="howto-steps">{"".join(steps_li)}</ol>{sheet_h}{fix_h}</div>'
            )
        parts.append(f'<section class="grp role-howto"><h4>How-to recipes</h4>{"".join(gcards)}</section>')

    micro_cards = []
    for step_id, step in _u0_micro_steps(topic):
        step_heading = fmt(step.get("title") or step_id)
        body = text_blocks(step.get("plain_english_hook") or step.get("summary"))
        body += "".join(text_blocks(step.get(key)) for key in ("intuitive_explanation", "explanation", "content", "example"))
        actions = step.get("steps")
        if isinstance(actions, list) and actions:
            body += '<ol>' + "".join(f'<li>{fmt(action)}</li>' for action in actions) + '</ol>'
        micro_cards.append(f'<li class="u0-micro-step" id="{_esc_u0(step_id)}"><h5>{step_heading}</h5>{body}</li>')
    if micro_cards:
        parts.append(f'<section class="grp role-micro-steps"><h4>Break it down</h4>'
                     f'<ol class="u0-micro-steps">{"".join(micro_cards)}</ol></section>')

    if alternatives:
        acards = []
        for a in alternatives:
            formula_html = f'<div class="expr math">{fmt_math(a.get("formula", ""))}</div>' if a.get("formula") else ''
            vs_html = f'<p><strong>Compared to standard:</strong> {fmt(a.get("vs_other", ""))}</p>' if a.get("vs_other") else ''
            acards.append(
                f'<div class="lst"><h5 class="subhead">{fmt(a.get("method", "Alternative method"))}</h5>'
                f'{formula_html}'
                f'<p><strong>When to use:</strong> {fmt(a.get("when_to_use", ""))}</p>'
                f'{vs_html}</div>'
            )
        parts.append(f'<section class="grp role-alternatives"><details class="u0-fold"><summary>Alternative methods &amp; when to use ({len(acards)})</summary>{"".join(acards)}</details></section>')

    if notes:
        parts.append(
            '<section class="grp role-notes"><h4>Study notes &amp; mental models</h4><ul>'
            + "".join(f'<li>{fmt(n)}</li>' for n in notes)
            + '</ul></section>'
        )

    if exam_guide:
        ecards = []
        for tier in ("easy", "medium", "hard", "tricky"):
            entry = exam_guide.get(tier)
            if not isinstance(entry, dict):
                continue
            heading_lbl = "Tricky (Hidden Element) exam question" if tier == "tricky" else f"{tier.capitalize()} exam question"
            ecards.append(
                f'<div class="lst"><h5 class="subhead">{_esc_u0(heading_lbl)}</h5>'
                f'<p><strong>Sample phrasing:</strong> {fmt(entry.get("sample_phrasing", ""))}</p>'
                f'<p><strong>What they ask:</strong> {fmt(entry.get("what_they_ask", ""))}</p>'
                f'<p><strong>Expected steps:</strong> {fmt(entry.get("expected_steps", ""))}</p></div>'
            )
        if ecards:
            parts.append(f'<section class="grp role-exam-phrasing"><details class="u0-fold"><summary>How Easy / Medium / Hard / Tricky exam questions look</summary>{"".join(ecards)}</details></section>')

    layer_start = end_layer(layer_start, 3)
    tiered = topic.get("tiered_examples")
    if isinstance(tiered, dict):
        cards = []
        for label in ("Everyday", "Academic", "Domain"):
            body = text_blocks(tiered.get(label.lower()))
            if body:
                cards.append(f'<div class="u0-example"><h5>{label}</h5>{body}</div>')
        if cards:
            parts.append(f'<section class="grp role-tiered-examples"><h4>Examples</h4>'
                         f'<div class="u0-tiered-examples">{"".join(cards)}</div></section>')
    if worked:
        wcards = []
        for ex in worked:
            steps = ex.get("steps") or []
            steps_items = []
            for st in steps:
                if isinstance(st, dict):
                    s_work = fmt_math(st.get("work", "")) if st.get("format") == "math" else fmt(st.get("work", ""))
                    s_why = f'<div class="rwhy"><b class="k">Why</b> {fmt(st.get("reason", ""))}</div>' if st.get("reason") else ''
                    steps_items.append(f'<li class="rstep"><div class="rwork">{s_work}</div>{s_why}</li>')
                else:
                    steps_items.append(f'<li class="rstep">{fmt(st)}</li>')
            steps_li = "".join(steps_items)
            diff_val = str(ex.get("difficulty") or "Foundation")
            hidden_t = ex.get("hidden_element_type")
            is_tricky = ("tricky" in diff_val.lower()) or ("hidden" in diff_val.lower()) or bool(hidden_t or ex.get("hidden_cues"))
            tag_parts = [f'<span class="kv tag"><b class="k">Difficulty</b> <span class="v">{_esc_u0(diff_val)}</span></span>']
            if hidden_t:
                tag_parts.append(f'<span class="kv tag"><b class="k">Hidden element</b> <span class="v">{fmt(hidden_t)}</span></span>')
            phrasing_html = f'<div class="exam-phrasing"><p class="kv"><b class="k">Exam phrasing</b> <span class="v">{fmt(ex.get("exam_phrasing"))}</span></p></div>' if ex.get("exam_phrasing") else ''
            knowns = ex.get("knowns") or []
            knowns_html = f'<div class="lst"><h5>Knowns</h5><ul>{"".join(f"<li class=\"item\">{fmt(k)}</li>" for k in knowns)}</ul></div>' if knowns else ''
            cues = ex.get("hidden_cues") or []
            cues_html = (f'<div class="lst"><h5>Hidden cues</h5><ul>{"".join(f"<li class=\"item\">{fmt(c)}</li>" for c in cues)}</ul></div>'
                         if isinstance(cues, list) and cues else (f'<p><strong>Hidden cues</strong> {fmt(cues)}</p>' if cues else ''))
            rev = ex.get("revealing_phrases") or []
            rev_html = (f'<div class="lst"><h5>Revealing phrases</h5><ul>{"".join(f"<li class=\"item\">{fmt(r)}</li>" for r in rev)}</ul></div>'
                        if isinstance(rev, list) and rev else (f'<p><strong>Revealing phrases</strong> {fmt(rev)}</p>' if rev else ''))
            plan_html = f'<p><strong>Exam plan</strong> {fmt(ex.get("exam_plan"))}</p>' if ex.get("exam_plan") else ''
            ans_html = f'<p><strong>Answer</strong> {fmt(ex.get("answer"))}</p>' if ex.get("answer") else ''
            tip_html = f'<p><strong>Exam tip</strong> {fmt(ex.get("exam_tip"))}</p>' if ex.get("exam_tip") else ''
            cls = "worked is-tricky" if is_tricky else "worked"
            wcards.append(
                f'<div class="{cls}"><h5 class="subhead">{fmt(ex.get("title", "Worked example"))}</h5>'
                f'<p class="tags">{"".join(tag_parts)}</p>'
                f'{phrasing_html}'
                f'<p class="q question">{fmt(ex.get("question", ""))}</p>'
                f'{knowns_html}{rev_html}{cues_html}{plan_html}'
                f'<details class="solution"><summary>Worked solution · {len(steps)} steps</summary><ol class="reveal-steps">{steps_li}</ol>{ans_html}</details>'
                f'{tip_html}</div>'
            )
        parts.append(f'<section class="grp role-worked"><h4>Worked examples</h4>{"".join(wcards)}</section>')

    layer_start = end_layer(layer_start, 4)
    if mistakes:
        tcards = "".join(
            f'<div class="trap"><p class="mistake"><strong>Watch out:</strong> {fmt(m.get("mistake", ""))}</p>'
            f'<p class="fix"><strong>How to fix it:</strong> {fmt(m.get("fix", ""))}</p></div>'
            for m in mistakes
        )
        parts.append(f'<section class="caution trap-cards role-mistake"><h4>Watch out</h4>{tcards}</section>')

    layer_start = end_layer(layer_start, 5)
    if exercises:
        qcards = []
        for idx_q, q in enumerate(exercises, start=1):
            qid = _esc_u0(f"{topic.get('id')}.q{idx_q}")
            qtype = _esc_u0(q.get("type", "foundation"))
            qcards.append(
                f'<div class="qa" data-atom="{tid}" data-topic-id="{tid}">'
                f'<div class="qline"><span class="qid">{qid}</span> <span class="q">{fmt(q.get("question", ""))}</span></div>'
                f'<div class="tags"><span class="tag"><span class="k">Type</span> <span class="v">{qtype}</span></span></div>'
                f'<details class="hint"><summary>Hint</summary><p>{fmt(q.get("hint", ""))}</p></details>'
                f'<details class="answer"><summary>Answer</summary><p>{fmt(q.get("answer", ""))}</p></details>'
                f'</div>'
            )
        parts.append(f'<section class="practice"><h4>Recall</h4>{"".join(qcards)}</section>')

    end_layer(layer_start, 6)
    formal = text_blocks(formal_summary) + text_blocks(topic.get("deep_formal_note"))
    if formal:
        parts.append('<details class="u0-deep-note"><summary>Deep / Formal Reference Note</summary>'
                     f'<div data-layer="7">{formal}</div></details>')
    parts.append('</section>')
    return "\n".join(parts)


def augment_course_view(course: str, view: dict | None, *, root=None, eng=None) -> dict | None:
    """Expose bundled foundations even when a syllabus guide is unavailable."""
    spec = UNIT0_SPEC.get(course)
    if not spec or (view is not None and not isinstance(view, dict)):
        return view
    units = list((view or {}).get("units") or [])
    if any(isinstance(u, dict) and u.get("id") == UNIT0_ID for u in units):
        return view
    unit0_title = spec[0]
    base = Path(root) if root and (Path(root) / "setup").is_dir() else APP_ROOT
    rich = _load_unit0_rich(root=base, course=course)
    if course == "math-analysis":
        cat_path = base / "learning-protocol" / "knowledge" / "learning-hub" / "catalog.json"
        if not cat_path.is_file():
            return view
        try:
            catalog = json.loads(cat_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return view
        rows = catalog.get("courses", []) if isinstance(catalog, dict) else catalog
        course_row = next((c for c in rows if isinstance(c, dict) and c.get("id") == "math-analysis"), {})
        p0_topics = sorted(
            [t for t in (course_row.get("topics") or []) if isinstance(t, dict) and isinstance(t.get("id"), str) and t["id"].startswith("P0.")],
            key=lambda t: _p0_sort_key(t["id"]),
        )
    else:
        p0_topics = sorted(rich.values(), key=lambda t: _p0_sort_key(t.get("id", "")))
    if not p0_topics:
        return view
    sections = []
    for idx, t in enumerate(p0_topics):
        merged = {**t, **rich.get(t["id"], {})}
        aliases = {alias: None for field in ("aliases", "legacy_ids") for alias in _u0_items(merged.get(field))
                   if isinstance(alias, str) and SAFE_ID.fullmatch(alias)}
        for step_id, step in _u0_micro_steps(merged):
            aliases[step_id] = step_id
            for alias in _u0_items(step.get("aliases")):
                if isinstance(alias, str) and SAFE_ID.fullmatch(alias):
                    aliases[alias] = step_id
        sections.append({
            "id": t["id"],
            "topic_id": t["id"],
            "title": f"{t['id']} · {merged.get('title') or t['id']}",
            "priority": "high",
            "_unit0_html": _render_unit0_fragment(merged, idx, len(p0_topics), eng=eng, course=course),
            "_unit0_aliases": aliases,
        })
    return {**(view or {}), "units": [{"id": UNIT0_ID, "number": 0, "title": unit0_title, "sections": sections}, *units]}


def _listening_studios(course, section_id, root):
    if course not in {"german", "german-c1"}:
        return []
    catalog = protocol_root(root) / "knowledge/german-a1-b2/listening-studios.json"
    try:
        data = _read_view(catalog)
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    locations = data.get("study_locations")
    by_section = locations.get(course) if isinstance(locations, dict) else None
    selected = by_section.get(section_id) if isinstance(by_section, dict) else None
    if not isinstance(selected, list) or not isinstance(data.get("studios"), list):
        return []
    studios = {row["id"]: row for row in data["studios"] if isinstance(row, dict)
               and isinstance(row.get("id"), str) and re.fullmatch(r"DE-LISTEN-[A-Z0-9-]{1,60}", row["id"])}
    return [studios[key] for key in selected if isinstance(key, str) and key in studios]


def _specialist_companion(course, section, *, root, data_root, engines):
    companion = section.get("specialist_companion")
    if course != "german" or not isinstance(companion, dict) or companion.get("course_id") != "german-c1":
        return None
    target_view, _ = guide_view("german-c1", root=root, data_root=data_root, engines=engines)
    targets = [(unit, lesson) for unit, lesson in _order(target_view or {})
               if unit.get("id") == companion.get("unit_id") and lesson["id"] == companion.get("section_id")]
    if len(targets) != 1:
        return None
    unit, lesson = targets[0]
    return {"course_id": "german-c1", "unit_id": unit["id"], "section_id": lesson["id"],
            "title": str(lesson.get("title") or "Specialist C1 lesson")}


def study_section(course: str, section_id: str, *, root=None, data_root=None, engines=None) -> dict:
    """``GET courses/<id>/study/<section_id>``: one section as the guide shows it."""
    if course not in COURSES:
        raise KeyError("Unknown course")
    if not isinstance(section_id, str) or not SAFE_ID.fullmatch(section_id):
        raise ValueError("That section id is not valid")
    eng = load_engines(root) if engines is None else engines
    view, source = guide_view(course, root=root, data_root=data_root, engines=eng)
    view = augment_course_view(course, view, root=root, eng=eng)
    if view is None:
        return {"state": "not-available", "course_id": course, "section_id": section_id,
                "detail": "This course's study guide is not published yet."}
    rows = _order(view)
    index = next((i for i, (_, s) in enumerate(rows) if s["id"] == section_id), None)
    anchor = None
    if index is None:
        matches = [(i, s["_unit0_aliases"][section_id]) for i, (_, s) in enumerate(rows)
                   if section_id in s.get("_unit0_aliases", {})]
        if len(matches) == 1:
            index, anchor = matches[0]
    if index is None:
        if source is None:
            return {"state": "not-available", "course_id": course, "section_id": section_id,
                    "detail": "This course's study guide is not published yet."}
        raise KeyError("No such section in this course guide")
    unit_sec = rows[index][1]
    if "_unit0_html" in unit_sec:
        fragment = unit_sec["_unit0_html"]
    else:
        renderer = eng.get("render")
        if renderer is None:
            return {"state": "not-available", "course_id": course, "section_id": section_id,
                    "detail": "The study guide renderer is not installed with this copy of Learning Hub."}
        fragment = renderer.render_section(view, section_id)
    if not safe_fragment(fragment):
        return {"state": "not-available", "course_id": course, "section_id": section_id,
                "detail": "This section could not be shown safely, so it is not displayed."}
    unit, sec = rows[index]
    units = view.get("units", [])
    companion = _specialist_companion(course, sec, root=root, data_root=data_root, engines=eng)
    level = unit.get("level")
    return {
        "state": "ready", "course_id": course, "source": source or "foundations",
        "listening_studios": _listening_studios(course, sec["id"], root),
        "section": {**_brief(unit, sec), "priority": str(sec.get("priority") or ""),
                    "unit_title": str(unit.get("title") or ""), "unit_index": units.index(unit),
                    "index": index, "count": len(rows),
                    **({"level": level} if level in ("A1", "A2", "B1", "B2", "C1", "C2") else {}),
                    **({"specialist_companion": companion} if companion else {})},
        "prev": _brief(*rows[index - 1]) if index > 0 else None,
        "next": _brief(*rows[index + 1]) if index + 1 < len(rows) else None,
        "html": fragment,
        **({"anchor": anchor} if anchor else {}),
        "glossary": _glossary(view, fragment),
    }


# ------------------------------------------------------------------ route

def dispatch_render(hub, method, parts, payload, query):
    """Routes for C1's ``server.dispatch``; ``hub`` is accepted for the dispatcher shape.

    ``parts`` are the decoded path segments (a leading ``api`` is ignored), ``query`` the
    raw query string. Unknown routes raise ``KeyError`` like the server's own."""
    parts = [p for p in parts]
    if parts and parts[0] == "api":
        parts = parts[1:]
    if parts == ["render"] and method == "POST":
        if query:
            raise ValueError("The render route takes no query")
        return render_request(payload)
    if len(parts) >= 6 and parts[0] == "courses" and parts[2] == "study" and parts[4] == "listening":
        recording = len(parts) == 6 and method == "GET"
        save_result = parts[6:] == ["results"] and method == "POST"
        if not (recording or save_result):
            raise KeyError("Unknown listening route")
        if query or (recording and payload):
            raise ValueError("Unexpected listening query or body")
        course, section, studio_id = parts[1], parts[3], parts[5]
        studio = next((row for row in _listening_studios(course, section, None) if row["id"] == studio_id), None)
        if studio is None:
            raise KeyError("Unknown listening exercise for this section")
        if save_result:
            import listening_results

            return listening_results.save(course, section, studio, payload)
        from content_routes import FileReply

        name = studio_id + ".mp3"
        path = APP_ROOT / "ui/app/german-listening" / name
        try:
            handle = path.open("rb")
        except FileNotFoundError:
            raise KeyError("Listening recording unavailable") from None
        return FileReply("audio/mpeg", name, handle=handle, size=os.fstat(handle.fileno()).st_size)
    if len(parts) == 4 and parts[0] == "courses" and parts[2] == "study" and method == "GET":
        if parse_qs(query or ""):
            raise ValueError("The study route takes no query")
        course = parts[1]
        result = study_section(course, parts[3])
        section = result.get("section") or {}
        if section.get("unit_id") == UNIT0_ID:
            from tutor_engine import topic_readiness

            try:
                record = hub.resume(course)
                attempts = (record.get("progress") or {}).get("attempts") or []
                section["readiness"] = topic_readiness(attempts, topic_id=section["id"], course_id=course)
            except Exception:  # advisory telemetry must never interrupt reading
                pass
        return result
    raise KeyError("Unknown route")
