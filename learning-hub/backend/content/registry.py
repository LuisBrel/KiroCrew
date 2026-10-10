"""Which object answers each backend name, and how a job is started.

Production uses the real backends and starts each job as a detached worker
process. Tests and previews inject fakes with ``use()`` -- never through an
environment flag read by production code -- and restore with ``restore()``.
"""
from __future__ import annotations

from .base import BACKENDS, STATES, ContentError, make_status

_override = None
_launcher = None
_defaults = None


def _real():
    global _defaults
    if _defaults is None:
        from .image import Image
        from .narration import Narration
        from .podcast import Podcast
        from .slides import NarratedSlides
        from .variants import Variants
        _defaults = {"narration": Narration(), "podcast": Podcast(), "image": Image(),
                     "narrated-slides": NarratedSlides(), "variant": Variants()}
    return _defaults


def use(backends=None, *, launcher=None):
    """Replace some backends (name -> object) and/or the launcher; returns the state to restore."""
    global _override, _launcher
    previous = (_override, _launcher)
    if backends is not None:
        unknown = set(backends) - set(BACKENDS)
        if unknown:
            raise ValueError(f"Unknown content backends: {sorted(unknown)}")
        _override = dict(backends)
    if launcher is not None:
        _launcher = launcher
    return previous


def restore(previous) -> None:
    global _override, _launcher
    _override, _launcher = previous


def reset() -> None:
    restore((None, None))


def get(name):
    if name not in BACKENDS:
        raise ContentError(f"Unknown content backend {name!r}; choose one of {', '.join(BACKENDS)}")
    if _override and name in _override:
        return _override[name]
    return _real()[name]


def launcher():
    if _launcher is not None:
        return _launcher
    from . import runner
    return runner.spawn


def status_of(name):
    """One backend's status; any exception becomes an ``error`` row, never a raise."""
    backend = None
    try:
        backend = get(name)
        row = backend.status()
        if not isinstance(row, dict) or row.get("state") not in STATES or row.get("backend") != name:
            raise ValueError("status() returned an invalid row")
        return row
    except ContentError as exc:
        return make_status(name, getattr(backend, "engine", "unknown"), "error", str(exc),
                           "Correct data/content/config.json; docs/CONTENT_GENERATION.md lists every key.")
    except Exception as exc:  # a broken probe must not hide the other backends
        return make_status(name, getattr(backend, "engine", "unknown"), "error",
                           f"Status check failed: {type(exc).__name__}: {exc}")


def statuses():
    return [status_of(name) for name in BACKENDS]
