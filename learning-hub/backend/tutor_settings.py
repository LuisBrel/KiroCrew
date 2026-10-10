"""Tutor settings (R16 hook contract): one small JSON object under ``<app data>/tutor/settings.json``.

    offers        "off" | "ask" | "auto"   default "ask"   (H3: resource offers in replies)
    pack          "auto" | "ask"           default "ask"   (H4: end-of-session pack)
    pack_on_idle  bool                     default False   (H4: offer the pack when idle)
    idle_minutes  int 5..120               default 20      (H4)

``read()`` always answers the full object: a missing, oversized or malformed file, or a
bad stored value, falls back to the default for that key (the next valid write repairs
the file). ``update(partial)`` validates every key first, refuses unknown keys and bad
values with ValueError (the route's 400), then merges under a lock and replaces the file
atomically, so two writes at once never lose a key and a read never sees half a file.
"""
from __future__ import annotations

import threading

import practice

SCHEMA = "learning-hub.tutor-settings/v1"
DEFAULTS = {"offers": "ask", "pack": "ask", "pack_on_idle": False, "idle_minutes": 20}
CHOICES = {"offers": ("off", "ask", "auto"), "pack": ("auto", "ask")}
IDLE_RANGE = (5, 120)
MAX_BYTES = 16 * 1024
# Every read and replace of settings.json runs under this lock: on Windows os.replace
# fails while another thread has the file open, and a read during a replace fails too.
LOCK = threading.RLock()


def path():
    return practice.tutor_root() / "settings.json"


def _check(key, value):
    """The value when valid for *key*; ValueError naming the key otherwise."""
    if key in CHOICES:
        if not isinstance(value, str) or value not in CHOICES[key]:
            raise ValueError(f"{key} must be one of: " + ", ".join(CHOICES[key]))
        return value
    if key == "pack_on_idle":
        if type(value) is not bool:
            raise ValueError("pack_on_idle must be true or false")
        return value
    if key == "idle_minutes":
        low, high = IDLE_RANGE
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"idle_minutes must be a whole number from {low} to {high}")
        return value
    raise ValueError(f"Unknown tutor setting: {str(key)[:40]}")


def validate(payload) -> dict:
    """A clean partial update, or ValueError. An empty object is a valid no-op."""
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    return {key: _check(key, value) for key, value in payload.items()}


def _stored() -> dict:
    """The stored values that are still valid; {} when there is nothing usable."""
    try:
        raw = practice.read_json(path(), MAX_BYTES)
    except (ValueError, OSError, UnicodeError):
        return {}
    values = raw.get("settings") if isinstance(raw, dict) and isinstance(raw.get("settings"), dict) else None
    out = {}
    for key, value in (values or {}).items():
        if key in DEFAULTS:
            try:
                out[key] = _check(key, value)
            except ValueError:
                continue
    return out


def read() -> dict:
    with LOCK:
        return {**DEFAULTS, **_stored()}


def update(payload) -> dict:
    """Merge a validated partial update and answer the full object."""
    changes = validate(payload)
    with LOCK:
        current = {**DEFAULTS, **_stored()}
        if not changes:
            return current
        merged = {**current, **changes}
        practice.atomic_write_json(path(), {"schema": SCHEMA, "settings": merged})
        return dict(merged)
