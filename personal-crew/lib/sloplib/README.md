# sloplib

`sloplib` is a dependency-free collection of defensive primitives for agent
applications. It provides deterministic prompt-injection heuristics, external
content sanitization, subprocess argument screening, and fail-closed URL/SSRF
validation.

## URL safety contract

`URLGuard.validate()` resolves the host and rejects the URL if DNS fails, if
no address is returned, or if any answer is private, loopback, link-local,
reserved, multicast, or otherwise non-global. Every redirect must be passed to
`validate_redirect()` before following it. A client must then connect only to
`result.resolved_addresses`, or compare the actual peer with
`validate_connected_peer()` to defend against DNS rebinding.

```python
from sloplib import URLGuard

guard = URLGuard()
initial = guard.validate("https://example.com/report")
if not initial.allowed:
    raise RuntimeError(initial.reason)

# If an HTTP response supplies a Location header:
redirect = guard.validate_redirect(initial.normalized or initial.url, "/latest")
if not redirect.allowed:
    raise RuntimeError(redirect.reason)
```

Validation alone does not make a redirect-following HTTP client safe. Automatic
redirect following must be disabled unless the client exposes a hook that
revalidates each target and the connected peer.

## Development

```bash
python -m pytest
python -m ruff check .
```

The package supports Python 3.10 and newer and ships a `py.typed` marker.

## License status

Internal use only while provenance and licensing are reviewed. The package is
not currently published under an open-source license.
