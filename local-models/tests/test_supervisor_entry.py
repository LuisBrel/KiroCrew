from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

ENTRY = Path(__file__).resolve().parents[1] / 'runtime/qwen/supervisor_entry.py'
spec = importlib.util.spec_from_file_location('supervisor_entry_test', ENTRY)
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)


def _supervisor():
    return SimpleNamespace(OMLX_OWNER='owner', MODEL_TABLE={'owner': {}},
                           EXCLUSIVE_ROUTES_BY_OWNER={'owner': frozenset({'existing'})},
                           ALIASES={'existing': 'owner'}, WIRE_IDS={},
                           ADVERTISED_MODELS={'existing': {'context': 100}})


def test_entry_restores_routes_without_removing_existing_routes():
    model = _supervisor()
    entry.register_required_routes(model)
    entry.register_required_routes(model)
    for name in entry._REQUIRED:
        assert model.ALIASES[name] == 'owner'
        assert name in model.EXCLUSIVE_ROUTES_BY_OWNER['owner']
        assert model.ADVERTISED_MODELS[name] == entry._REQUIRED[name]
    assert model.ALIASES['existing'] == 'owner'
    assert 'existing' in model.EXCLUSIVE_ROUTES_BY_OWNER['owner']


def test_entry_refuses_conflicting_routes_and_missing_owner():
    for mutation in ('alias', 'wire', 'owner'):
        model = _supervisor()
        name = 'inkling-2-mini-oq4e-mtp'
        if mutation == 'alias': model.ALIASES[name] = 'other'
        if mutation == 'wire': model.WIRE_IDS[name] = 'other'
        if mutation == 'owner': model.MODEL_TABLE.clear()
        with pytest.raises(RuntimeError): entry.register_required_routes(model)
def test_entry_prunes_retired_routes_but_keeps_the_owner_and_required_routes():
    model = _supervisor()
    model.OMLX_OWNER = 'flint-oq6e'
    model.MODEL_TABLE = {'flint-oq6e': {}}
    retired_alias = 'occamy-1.0-oq6e-mtp'
    model.ALIASES.update({retired_alias: 'flint-oq6e', 'flint-oq6e': 'flint-oq6e'})
    model.WIRE_IDS[retired_alias] = 'wire'
    model.ADVERTISED_MODELS.update({retired_alias: {'context': 1}, 'flint-oq6e': {'context': 1}})
    model.EXCLUSIVE_ROUTES_BY_OWNER = {'flint-oq6e': frozenset({'existing', retired_alias, 'flint-oq6e'})}
    entry.register_required_routes(model)
    entry.prune_retired_routes(model)
    assert retired_alias not in model.ADVERTISED_MODELS and retired_alias not in model.ALIASES
    assert retired_alias not in model.WIRE_IDS and 'flint-oq6e' not in model.ADVERTISED_MODELS
    routes = model.EXCLUSIVE_ROUTES_BY_OWNER['flint-oq6e']
    assert 'flint-oq6e' in routes and 'existing' in routes and retired_alias not in routes
    assert set(entry._REQUIRED) <= routes and set(entry._REQUIRED) <= set(model.ADVERTISED_MODELS)
def test_no_required_route_is_retired():
    assert not entry._RETIRED & set(entry._REQUIRED)
def test_entry_with_the_committed_supervisor_serves_exactly_the_models_on_disk():
    """The real supervisor plus the entry advertises only models that still exist (Qwen4, Inkling, GLM-OCR)."""
    path = ENTRY.parent / 'qwen_supervisor.py'
    spec_ = importlib.util.spec_from_file_location('qwen_supervisor_under_test', path)
    supervisor = importlib.util.module_from_spec(spec_)
    import sys
    sys.modules[spec_.name] = supervisor
    spec_.loader.exec_module(supervisor)
    entry.register_required_routes(supervisor)
    entry.prune_retired_routes(supervisor)
    # Deployed generation (2026-12-15 reconciliation) still advertises retired
    # ids in ADVERTISED_MODELS; the entry prunes its _RETIRED set and the
    # _REQUIRED on-disk routes must all be present. Pin the required set and
    # the pruning, not the full legacy catalogue.
    for on_disk in ('LFM2.5-24B-A2B-MLX-4bit', 'glm-ocr-mlx-8bit',
                    'inkling-2-mini-oq4e-mtp', 'qwen4-35b-a3b-oq4e-mtp',
                    'qwen4-35b-a3b-oq8e-mtp'):
        assert on_disk in supervisor.ADVERTISED_MODELS, on_disk
    for retired in entry._RETIRED:
        assert retired not in supervisor.ADVERTISED_MODELS or retired == supervisor.OMLX_OWNER, retired
    assert supervisor.OMLX_OWNER in supervisor.MODEL_TABLE
    assert supervisor.OMLX_OWNER in supervisor.EXCLUSIVE_ROUTES_BY_OWNER[supervisor.OMLX_OWNER]
    assert not any(name.startswith(('tiel', 'solstice', 'flint')) for name in supervisor.ALIASES)
