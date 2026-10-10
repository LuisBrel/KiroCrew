"""A replayed hook must make refreshed class bodies effective on the live Runtime.

The Runtime is deliberately reused across reloads (one per data home per process, so the
data-home flock is never re-taken), and that instance holds the store/engine/jobs/native
objects the FIRST load built. Re-executing their modules mints new classes but leaves
those instances alone, so a class-body change stayed inert until the gateway restarted
(observed live: a field added to ``jobs.py`` did not appear after Sync plus
disable/enable, only after a restart).
"""
import types

from backend import hooks


def _live(cls, **state):
    instance = object.__new__(cls)
    instance.__dict__.update(state)
    return instance


def test_refreshed_classes_rebind_onto_the_live_instances(monkeypatch, tmp_path):
    from backend import store as store_mod

    class OldStore:
        pass

    class RefreshedStore:
        def __init__(self, home):
            self.db = home
            self.root = home

    monkeypatch.setattr(store_mod, "Store", RefreshedStore)
    live = _live(OldStore, db=tmp_path, root=tmp_path)
    runtime = types.SimpleNamespace(store=live, engine=None, jobs=None, native=None)

    assert hooks._rebind_live_runtime(runtime) == ["RefreshedStore"]
    assert type(live) is RefreshedStore                      # new behaviour in effect
    assert live.db is tmp_path and live.root is tmp_path     # same instance, same state
    assert hooks._rebind_live_runtime(runtime) == []         # idempotent


def test_a_refreshed_class_expecting_new_state_keeps_the_previous_binding(monkeypatch, tmp_path):
    """Fail-safe: an update that changes instance layout degrades to "needs a restart".

    Adopting it would leave a half-initialised object serving requests, which is worse
    than serving the old code until the operator restarts.
    """
    from backend import store as store_mod

    class OldStore:
        pass

    class WiderStore:
        def __init__(self, home):
            self.db = home
            self.root = home
            self.cache = {}

    live = _live(OldStore, db=tmp_path, root=tmp_path)       # no 'cache' attribute
    monkeypatch.setattr(store_mod, "Store", WiderStore)
    runtime = types.SimpleNamespace(store=live, engine=None, jobs=None, native=None)

    assert hooks._rebind_live_runtime(runtime) == []
    assert type(live) is OldStore


def test_uninspectable_class_is_not_adopted(monkeypatch, tmp_path):
    from backend import store as store_mod

    class OldStore:
        pass

    # A builtin __init__ has no retrievable source, so the layout cannot be verified.
    synthetic = type("Synthetic", (object,), {"__init__": object.__init__})
    monkeypatch.setattr(store_mod, "Store", synthetic)
    live = _live(OldStore, db=tmp_path)
    runtime = types.SimpleNamespace(store=live, engine=None, jobs=None, native=None)

    assert hooks._rebind_live_runtime(runtime) == []         # cannot verify the layout
    assert type(live) is OldStore
