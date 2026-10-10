"""KiroCrew App Kit entry points. No core patches, global config writes or secrets."""
import importlib
import ast
import inspect
import logging
import os
import sys
from pathlib import Path
import textwrap

# The host recomputes a hook signature (app version, hook file digests, the
# rotated .app_secret) and re-runs this entrypoint's shutdown/startup cycle when
# it changes -- but it reloads the ENTRYPOINT only, so this package's sibling
# modules stay bound to the module objects imported by the previous install. A
# reinstall then serves old code: after installing 0.4.3 the running gateway kept
# answering /health with 0.4.1. The learning-hub app reloads its own admission
# module for the same reason (see its gateway_routes docstring).
#
# The refresh runs ONLY inside the hook entry points below, never at import time.
# An import-time reload replaces this package's sys.modules entries, so every
# object another importer already holds stops being the class the app raises --
# importing backend.hooks reloaded backend.common and made StudioError a
# different class than the one callers had imported, which broke the whole test
# suite (127 failures) while each file passed alone. The host calls a hook
# exactly when it wants fresh modules, so that is where the work belongs.
# Because the signature covers this file (and the version and rotated secret) but
# not every sibling module, an update that changes only a sibling is NOT replayed:
# the running gateway keeps the old module objects. Change this file (its digest)
# or the version when a sibling change must reach a gateway that is already up.
# A replay alone is not sufficient, though: ``_runtime`` deliberately keeps ONE
# Runtime per data home per process so the data-home flock is never re-taken, and
# that instance holds the store/engine/jobs/native objects built by the FIRST load.
# Re-executing their modules changes the classes but not those instances, so a
# change to their class bodies stayed inert until the gateway restarted (observed
# live: a record field added to jobs.py did not appear after Sync plus
# disable/enable, only after a restart). ``_rebind_live_runtime`` points the live
# instances at the refreshed classes instead, which keeps the store, its
# connections and the flock while making the refreshed code effective.
# ``common`` is deliberately NOT reloaded. It defines the shared types callers
# outside this package hold -- ``StudioError`` is the sharp one -- and
# importlib.reload creates NEW class objects, so reloading it makes the class the
# app raises a different class from the one any importer already bound. Left in
# this list, that broke every caller that had imported StudioError before a hook
# ran (7 deterministic failures in this app's own suite, all of them
# ``pytest.raises(StudioError)``). Reloading the modules below still delivers new
# route code and constants, and a reloaded module re-imports from the SAME
# ``common``, so the types it raises stay identical to the callers'.
_MODULE_ORDER = (
    'admission',
    'backup_crypto',
    'store',
    'lock',
    'context',
    'engine',
    'documents',
    'evidence',
    'planning',
    'execution',
    'evaluation',
    'providers',
    'transport',
    'native',
    'jobs',
    'exports',
    'importing',
    'improvement',
    'learning',
    'lifecycle',
    'campaign',
    'server',
    'api',
)


def _refresh_package_modules():
    """Reload this package's modules, dependencies before dependents.

    Best-effort and idempotent: a module that fails to reload keeps its previous
    binding rather than taking the whole app down.
    """
    for _name in _MODULE_ORDER:
        _key = f'{__package__}.{_name}'
        if _key in sys.modules:
            try:
                importlib.reload(sys.modules[_key])
            except Exception:  # noqa: BLE001 - keep the previous binding
                import traceback
                traceback.print_exc()


def _api():
    """The package's api module, refreshed for this hook call."""
    _refresh_package_modules()
    return importlib.import_module(f'{__package__}.api')


def _instance_attributes(cls) -> set[str] | None:
    """Names ``cls`` expects on ``self``, from ``__init__`` assignments and ``__slots__``.

    Returns ``None`` when the class cannot be inspected, which the caller treats as
    "do not rebind": an unverified layout is the one case where keeping the previous
    binding is safer than adopting the refreshed code.
    """
    try:
        tree = ast.parse(textwrap.dedent(inspect.getsource(cls.__init__)))
    except (OSError, TypeError, SyntaxError, AttributeError):
        return None
    names = {n for n in (getattr(cls, '__slots__', ()) or ()) if isinstance(n, str)}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)
                and isinstance(node.value, ast.Name) and node.value.id == 'self'):
            names.add(node.attr)
    return names


def _rebind_live_runtime(rt) -> list[str]:
    """Point the live Runtime's collaborators at the refreshed class definitions.

    Fail-safe: a refreshed class whose ``__init__`` expects an attribute this live
    instance does not have keeps its previous binding (today's behaviour), so an
    update that changes object state layout degrades to "needs a restart" rather
    than leaving a half-initialised object serving requests. Returns the names it
    rebound, and logs every refusal.
    """
    from . import engine as engine_mod, jobs as jobs_mod, lock as lock_mod, native as native_mod, store as store_mod
    candidates = [
        (getattr(rt, 'store', None), store_mod.Store),
        (getattr(rt, 'engine', None), engine_mod.Engine),
        (getattr(rt, 'jobs', None), jobs_mod.Jobs),
        (getattr(rt, 'native', None), native_mod.NativeBinder),
        (getattr(getattr(rt, 'jobs', None), 'lock', None), lock_mod.ProcessLock),
    ]
    rebound = []
    for live, refreshed in candidates:
        if live is None or type(live) is refreshed:
            continue
        expected = _instance_attributes(refreshed)
        missing = None if expected is None else expected - set(vars(live))
        if expected is None or missing:
            logging.getLogger('research-studio').warning(
                'Reload kept %s bound to %s: %s', type(live).__name__, refreshed.__name__,
                'the refreshed class cannot be inspected' if expected is None
                else 'the refreshed class expects %s' % sorted(missing))
            continue
        try:
            live.__class__ = refreshed
        except TypeError as error:  # pragma: no cover - layout mismatch
            logging.getLogger('research-studio').warning(
                'Reload could not rebind %s to %s: %s', type(live).__name__, refreshed.__name__, error)
            continue
        rebound.append(type(live).__name__)
    return rebound


def _runtime(ctx, runtime_cls):
    # One Runtime per data home per PROCESS. A reload (app update, rotated
    # .app_secret, code edit) must reuse the live instance: Runtime.__init__
    # takes the data directory's exclusive flock, so constructing a second one
    # while the first is still open fails with controller_busy and takes route
    # registration down with it (hundreds of such failures were logged). The
    # registry lives in _runtime_cache, excluded from _MODULE_ORDER, so it
    # survives a reload and a purge of this package's module namespace.
    from . import _runtime_cache
    rt=getattr(ctx,'_research_studio_runtime',None)
    if rt is not None:
        _rebind_live_runtime(rt)
        return rt
    crew=Path(os.environ.get('KIROCREW_HOME',str(Path.home()/'.kiro/crew')))
    # Outside apps/research-studio: ordinary uninstall must not remove projects.
    home=Path(os.environ.get('RESEARCH_STUDIO_HOME',str(crew/'research-studio-data')))
    key=str(Path(home).expanduser().resolve())
    rt=_runtime_cache.RUNTIMES.get(key)
    if rt is None:
        rt=runtime_cls(home)
        _runtime_cache.RUNTIMES[key]=rt
    else:
        # Reused across a reload: adopt the refreshed classes without touching the
        # store, its connections or the flock.
        _rebind_live_runtime(rt)
    ctx._research_studio_runtime=rt
    return rt

def register_routes(ctx):
    from kiro_crew.apps.route_registry import AppRoute
    api=_api()
    rt=_runtime(ctx,api.Runtime)
    return [AppRoute(method,path,api.wrapped(rt,op)) for method,path,op in api.OPS]

async def on_startup(ctx):
    api=_api()
    _runtime(ctx,api.Runtime)

async def on_shutdown(ctx):
    rt=getattr(ctx,'_research_studio_runtime',None)
    if rt is not None:
        await rt.close();ctx._research_studio_runtime=None
        # Evict the process cache too, or a later start would hand back a closed
        # Runtime. Keyed exactly as _runtime cached it.
        try:
            from . import _runtime_cache
            crew=Path(os.environ.get('KIROCREW_HOME',str(Path.home()/'.kiro/crew')))
            home=Path(os.environ.get('RESEARCH_STUDIO_HOME',str(crew/'research-studio-data')))
            _runtime_cache.RUNTIMES.pop(str(Path(home).expanduser().resolve()),None)
        except Exception:  # noqa: BLE001 - never fail shutdown over cache bookkeeping
            pass
