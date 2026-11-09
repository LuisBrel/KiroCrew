"""Small deterministic input checks, not caller authentication or a sandbox."""
from __future__ import annotations
import hashlib
import json
import math
import re
from collections.abc import Mapping


def integer(value, name, minimum=0, maximum=1_000_000):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f'{name} must be an integer in [{minimum}, {maximum}]')
    return value


def finite(value, name, minimum=-1e100, maximum=1e100):
    if type(value) not in (int, float) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f'{name} must be a bounded finite number')
    return float(value)


def identity(value, name='identity'):
    if not isinstance(value, str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}', value):
        raise ValueError(f'Invalid {name}')
    return value


def sha256(value, name='SHA-256'):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise ValueError(f'Invalid {name}')
    return value


def canonical(value):
    def check(v, depth=0):
        if depth > 20:
            raise ValueError('JSON nesting limit')
        if v is None or type(v) in (bool, int, str):
            return
        if type(v) is float:
            finite(v, 'JSON number')
        elif isinstance(v, Mapping):
            if any(type(k) is not str for k in v):
                raise ValueError('JSON keys must be strings')
            for x in v.values():
                check(x, depth + 1)
        elif type(v) in (list, tuple):
            for x in v:
                check(x, depth + 1)
        else:
            raise ValueError('Non-JSON value')
    check(value)
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    if len(raw) > 1_048_576:
        raise ValueError('JSON payload limit')
    return raw


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()
