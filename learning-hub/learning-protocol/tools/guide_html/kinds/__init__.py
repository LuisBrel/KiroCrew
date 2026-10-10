"""Block-kind registry (F3) and the course-type views that use it (B3).

``register(kind, fn)`` -- ``fn(block, ctx) -> str`` replaces how one block kind renders. ``ctx`` is
the active renderer: ``ctx.block(b)``, ``ctx.blocks(bs)``, ``ctx.leaf(b, tag, cls, label=)``,
``ctx.atom_attr(b)`` and ``ctx.builtin(b)`` (the default rendering) keep every ``data-atom``, so an
override keeps coverage intact.

Course-type views sit on top of the same registry.  ``view(kind, *families)`` adds ``fn`` to a
per-kind chain and registers one dispatcher for that kind; the dispatcher asks each view whose
family matches the guide's course type, and the first one that returns a string wins.  A view
returns ``None`` to decline, and the builtin rendering is used.  An explicit ``register`` of the
same kind (a test, an app) still wins; ``unregister`` then puts the dispatcher back.

Families by course type (``meta.course_type`` of the view, or ``--course-type``)::

    language    -> language, diagrams         (German vocabulary cards, reader chrome, grammar view)
    procedural  -> procedural, diagrams       (step tables, formulas, worked steps, Watch out)
    hybrid      -> programming, procedural, diagrams   (predict -> run -> expected; master view)
    conceptual  -> conceptual, procedural, diagrams    (comparisons, argument maps)

Two more hooks let a view tag structure without owning it: ``node_classes`` adds CSS classes to a
lesson or part (``node(*families)`` registers one), and ``page`` lets a view adjust the page
fills (``page_hook(*families)``).  ``guide_view(...)`` declares a switchable reading view of the
same file (P4 master path, P5 grammar companion).  ``GUIDE_HTML_VIEWS=none`` turns every view off.
"""

from __future__ import annotations

import json
import os
from typing import Callable

_REGISTRY: dict[str, Callable] = {}
_VIEWS: dict[str, list] = {}          # kind -> [(families, fn)]
_NODE_HOOKS: list = []                # [(families, fn(view, node, where) -> iterable of classes)]
_PAGE_HOOKS: list = []                # [(families, fn(view, fills) -> None)]
_GUIDE_VIEWS: list = []               # [(families, {"id", "label", "test"})]

FAMILIES = {
    "language": ("language", "diagrams"),
    "procedural": ("procedural", "diagrams"),
    "hybrid": ("programming", "procedural", "diagrams"),
    "programming": ("programming", "procedural", "diagrams"),
    "conceptual": ("conceptual", "procedural", "diagrams"),
}


# ---------------------------------------------------------------- F3 registry

def register(kind: str, fn: Callable) -> Callable:
    """Register ``fn`` as the renderer for block ``kind``; returns ``fn`` so it works as a decorator."""
    if not isinstance(kind, str) or not kind:
        raise ValueError("kind must be a non-empty string")
    if not callable(fn):
        raise TypeError("fn must be callable")
    _REGISTRY[kind] = fn
    return fn


def get(kind: str) -> Callable | None:
    """Return the registered renderer for ``kind``, or None."""
    return _REGISTRY.get(kind)


def unregister(kind: str) -> None:
    """Remove a registration (tests use this to restore the default); a view dispatcher returns."""
    _REGISTRY.pop(kind, None)
    if _VIEWS.get(kind):
        _REGISTRY[kind] = _dispatcher(kind)


def registered() -> list[str]:
    """Registered kinds, sorted (view dispatchers included)."""
    return sorted(_REGISTRY)


# ---------------------------------------------------------------- course-type views

def enabled() -> bool:
    return os.environ.get("GUIDE_HTML_VIEWS", "").strip().lower() != "none"


def families(view: dict | None) -> frozenset:
    """The view families that apply to a learner view (empty when views are off)."""
    if not enabled() or not isinstance(view, dict):
        return frozenset()
    ctype = str((view.get("meta") or {}).get("course_type") or "").strip().lower()
    return frozenset(FAMILIES.get(ctype, ()))


def builtin(block: dict, ctx) -> str:
    """The default rendering of ``block``, bypassing the registry."""
    fn = getattr(ctx, "builtin", None)
    if fn is not None:
        return fn(block)
    meth = getattr(ctx, "k_" + block["kind"].replace("-", "_"), None)
    if meth:
        return meth(block, block.get("data") or {})
    return ctx.leaf(block) if block.get("atom") else ""


def _dispatcher(kind: str) -> Callable:
    def dispatch(block, ctx):
        fams = families(getattr(ctx, "view", None))
        if fams:
            for fs, fn in _VIEWS.get(kind, ()):
                if fs & fams:
                    out = fn(block, ctx)
                    if out is not None:
                        return out
        return builtin(block, ctx)
    dispatch.__name__ = f"view_dispatch_{kind}"
    dispatch.views = kind
    return dispatch


def view(kind: str, *fams: str) -> Callable:
    """Decorator: add ``fn(block, ctx) -> str | None`` as a view of ``kind`` for ``fams``."""
    if not fams:
        raise ValueError("a view needs at least one family")

    def deco(fn: Callable) -> Callable:
        _VIEWS.setdefault(kind, []).append((frozenset(fams), fn))
        if not getattr(_REGISTRY.get(kind), "views", None):
            _REGISTRY[kind] = _dispatcher(kind)
        return fn
    return deco


def views() -> dict:
    """{kind: [view function names]} for every kind that has a course-type view."""
    return {k: [f"{fn.__module__.rsplit('.', 1)[-1]}.{fn.__name__}" for _, fn in v] for k, v in sorted(_VIEWS.items())}


def node(*fams: str) -> Callable:
    """Decorator: ``fn(view, node, where) -> iterable of CSS classes`` for lessons and parts."""
    def deco(fn):
        _NODE_HOOKS.append((frozenset(fams), fn))
        return fn
    return deco


def node_classes(view: dict, node_: dict, where: str) -> str:
    """Extra classes for one lesson (``where="lesson"``) or part (``"unit"``, ``"part"``)."""
    fams = families(view)
    if not fams:
        return ""
    out = []
    for fs, fn in _NODE_HOOKS:
        if fs & fams:
            out += [c for c in (fn(view, node_, where) or ()) if c and c not in out]
    return "".join(" " + c for c in out)


def page_hook(*fams: str) -> Callable:
    """Decorator: ``fn(view, fills)`` may edit the page fills (``{{LANG}}``, ``{{MAIN}}``, ...)."""
    def deco(fn):
        _PAGE_HOOKS.append((frozenset(fams), fn))
        return fn
    return deco


def guide_view(view_id: str, label: str, *fams: str, test: Callable | None = None) -> None:
    """Declare a switchable reading view of the same guide file (CSS ``body[data-view=<id>]``)."""
    _GUIDE_VIEWS.append((frozenset(fams), {"id": view_id, "label": label, "test": test}))


def available_views(view: dict) -> list[dict]:
    fams = families(view)
    out = []
    for fs, gv in _GUIDE_VIEWS:
        if fs & fams and (gv["test"] is None or gv["test"](view)):
            out.append({"id": gv["id"], "label": gv["label"]})
    return out


def page(view: dict, fills: dict) -> dict:
    """Apply page hooks and add the guide-view list the page script reads."""
    fams = families(view)
    if not fams:
        return fills
    for fs, fn in _PAGE_HOOKS:
        if fs & fams:
            fn(view, fills)
    gv = available_views(view)
    if gv:
        data = json.dumps([{"id": "full", "label": "Full guide"}] + gv, ensure_ascii=False).replace("</", "<\\/")
        fills["{{MAIN}}"] = fills.get("{{MAIN}}", "") + f'<script type="application/json" id="lh-views">{data}</script>'
    return fills


def load_views() -> list[str]:
    """Import the course-type view modules (idempotent); returns their names."""
    from . import common, conceptual, diagrams, language, methods, procedural, programming  # noqa: F401
    return ["common", "conceptual", "diagrams", "language", "methods", "procedural", "programming"]


load_views()
