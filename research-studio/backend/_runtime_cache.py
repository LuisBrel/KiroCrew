"""Process-wide Runtime registry for this app, held OUTSIDE the app's module namespace.

Why the indirection: Runtime.__init__ takes the data directory's exclusive
flock (backend/lock.py). The host reloads an app by re-importing its modules,
and the log shows the NEW instance's on_startup running BEFORE the previous
instance's on_shutdown -- so a second Runtime is constructed while the first
still holds the lock, startup raises controller_busy, route registration fails,
and the app only recovers on a later pass. That produced 168 logged failures.

A cache kept in this module's own globals does not survive, because the host
purges the app's module namespace on reload (``_runtime_cache`` is re-executed
and its dict is empty again). The registry therefore lives on a synthetic
``sys.modules`` entry that is NOT part of the app's namespace and is never
purged, so this module can be re-imported any number of times and still hand
back the SAME dict. One Runtime per resolved data home per process is exactly
the invariant ProcessLock enforces, so reuse is correct rather than a bypass.
"""
from __future__ import annotations

import sys
import types

_KEY = "_kirocrew_app_runtime_registry"  # deliberately outside the app namespace

_module = sys.modules.get(_KEY)
if _module is None:
    _module = types.ModuleType(_KEY)
    sys.modules[_KEY] = _module
if not hasattr(_module, "RUNTIMES"):
    _module.RUNTIMES = {}

#: resolved data-home path -> live Runtime for this process (shared across reloads)
RUNTIMES: dict[str, object] = _module.RUNTIMES
