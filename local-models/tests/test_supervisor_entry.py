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
