"""Small validated primitives. No user-supplied code is evaluated here."""
from __future__ import annotations
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from typing import Any

# The host reloads an app by re-executing its modules, and a ``class`` statement
# then mints a NEW class object while modules that were not re-executed keep the
# old reference. ``except StudioError`` in the HTTP layer silently stopped
# matching an error raised by ``store``, so a bounded 400 reached the operator as
# an opaque 500 (observed live: GET .../records?limit=200). importlib.reload
# reuses the module object, so this module's previous binding is still visible
# here at the top of a re-execution: keep that one identity for the whole process
# instead of publishing a second class that no older holder can catch.
_PUBLISHED_STUDIO_ERROR = globals().get('StudioError')

class StudioError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status

if _PUBLISHED_STUDIO_ERROR is not None:
    StudioError = _PUBLISHED_STUDIO_ERROR

def require(condition: bool, code: str, message: str, status: int = 400) -> None:
    if not condition:
        raise StudioError(code, message, status)

def project_phase(project) -> int:
    """The project's phase as an int.

    The project body is owner-editable, so ``phase`` can be a string, a list or a
    dict after an edit; comparing or min()ing that raised an unlabelled TypeError in
    the step-guard paths. A damaged value reads as 0 (the first step).
    """
    value=project.get('phase') if isinstance(project,dict) else None
    return value if isinstance(value,int) and not isinstance(value,bool) else 0

def moment(value) -> datetime | None:
    """A stored ISO timestamp, or None when it is missing or damaged.

    ``created_at`` lives in the owner-editable body, so it can be deleted or left
    as a non-string by an edit. Comparing or fromisoformat()ing that raised an
    unlabelled KeyError or ValueError in the prospective-suite gates, the windowed
    snapshot sort and the portfolio rollup.
    """
    if not isinstance(value,str): return None
    try: return datetime.fromisoformat(value)
    except ValueError: return None

def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def digest(value: Any) -> str:
    return hashlib.sha256(dumps(value).encode()).hexdigest()

def now() -> str:
    return datetime.now(timezone.utc).isoformat()

def text(value: Any, name: str, limit: int = 20000, minimum: int = 1) -> str:
    require(isinstance(value, str), 'invalid_text', f'{name} must be text.')
    v = value.strip()
    require(minimum <= len(v) <= limit and '\x00' not in v, 'invalid_text', f'{name} must contain {minimum}–{limit} characters, without NUL.')
    return v


def text_or_lines(value: Any, name: str, limit: int = 20000, minimum: int = 1) -> str:
    """Free text a model may return either as one string or as an array of strings.

    A JSON array of non-empty strings is a faithful representation of the same prose
    -- joining it with newlines invents nothing -- and refusing it failed an entire
    approved campaign (three model calls and a real experiment) because the model
    chose that natural shape for ``limitations``. Objects, numbers, empty arrays and
    arrays holding a non-string are still refused, and the stored value is always a
    string, so record shapes are unchanged.
    """
    if isinstance(value, list):
        require(bool(value) and all(isinstance(item, str) and item.strip() for item in value),
                'invalid_text', f'{name} must be text.')
        value = "\n".join(value)
    return text(value, name, limit, minimum)

def integer(value: Any, name: str, low: int, high: int) -> int:
    require(type(value) is int and low <= value <= high, 'invalid_integer', f'{name} must be an integer between {low} and {high}.')
    return value

def choice(value: Any, name: str, options: tuple | list) -> Any:
    require(value in options, 'invalid_choice', f'Invalid {name}; choose from {", ".join(map(str, options))}.')
    return value

def fields(value: Any, allowed: set[str], required: set[str] = frozenset()) -> dict:
    require(isinstance(value, dict), 'invalid_object', 'Expected a JSON object.')
    require(set(value) <= allowed, 'unknown_field', 'Unknown fields: ' + ', '.join(sorted(set(value) - allowed)))
    require(required <= set(value), 'missing_field', 'Missing fields: ' + ', '.join(sorted(required - set(value))))
    return value

def safe_id(value: Any) -> str:
    require(isinstance(value, str) and re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,79}', value) is not None, 'invalid_id', 'Invalid identifier.')
    return value

def finite_tree(value: Any, depth: int = 0) -> None:
    require(depth < 30, 'too_deep', 'JSON nesting exceeds the limit.')
    if isinstance(value, float):
        require(math.isfinite(value), 'invalid_number', 'Non-finite numbers are not accepted.')
    elif isinstance(value, dict):
        require(len(value) <= 2000, 'too_large', 'Too many object fields.')
        for k, v in value.items():
            require(isinstance(k, str) and k not in ('__proto__', 'constructor', 'prototype'), 'invalid_key', 'Unsafe JSON key.')
            finite_tree(v, depth + 1)
    elif isinstance(value, list):
        require(len(value) <= 10000, 'too_large', 'Too many array entries.')
        for v in value: finite_tree(v, depth + 1)

# Defense in depth, not a guarantee that every secret shape can be detected.
_SECRET = re.compile(r'(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}|(?:sk-|ghp_|github_pat_)[A-Za-z0-9_-]{16,}', re.I)
def scrub(value: Any) -> Any:
    if isinstance(value, str): return _SECRET.sub('[REDACTED]', value)
    if isinstance(value, list): return [scrub(v) for v in value]
    if isinstance(value, dict): return {str(k): scrub(v) for k, v in value.items() if str(k).lower() not in {'authorization','cookie','api_key','password','access_token','refresh_token'}}
    return value


async def read_limited(stream, limit: int) -> bytes:
    """StreamReader.read(n) may return a partial packet, not the entire body."""
    chunks = bytearray()
    async for chunk in stream.iter_chunked(65536):
        chunks.extend(chunk)
        require(len(chunks) <= limit, 'response_limit', 'Data exceeds the configured size limit.', 413)
    return bytes(chunks)
