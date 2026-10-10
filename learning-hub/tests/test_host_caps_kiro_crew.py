"""host_caps.kiro_crew_missing: the one condition the KiroCrew-host tests skip on.

It is True only when the kiro_crew package itself cannot be found. When the package is
present, an import error raised from inside it propagates, so test_gateway_routes and
test_publication fail on a broken host instead of skipping. Runs on any interpreter:
presence and absence are both simulated through the real import machinery.
"""
from __future__ import annotations

import importlib.abc
import importlib.machinery
import sys
import types

import pytest

import host_caps


class _BrokenKiroCrew(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Finds a 'kiro_crew' package whose own import raises ``error``."""

    def __init__(self, error):
        self.error = error

    def find_spec(self, name, path=None, target=None):
        return importlib.machinery.ModuleSpec(name, self, is_package=True) if name == "kiro_crew" else None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        raise self.error


def test_false_when_kiro_crew_imports(monkeypatch):
    monkeypatch.setitem(sys.modules, "kiro_crew", types.ModuleType("kiro_crew"))
    assert host_caps.kiro_crew_missing() is False


def test_true_when_the_package_itself_is_absent(monkeypatch):
    # A None entry makes the import system raise ModuleNotFoundError(name="kiro_crew").
    monkeypatch.setitem(sys.modules, "kiro_crew", None)
    assert host_caps.kiro_crew_missing() is True


@pytest.mark.parametrize("error", [
    ModuleNotFoundError("No module named 'aiohttp'", name="aiohttp"),
    ModuleNotFoundError("No module named 'kiro_crew.apps'", name="kiro_crew.apps"),
    ImportError("cannot import name 'x' from 'kiro_crew'", name="kiro_crew"),
    RuntimeError("host package failed to initialise"),
], ids=["missing-dependency", "missing-submodule", "import-name", "other-error"])
def test_an_error_from_inside_a_present_kiro_crew_propagates(monkeypatch, error):
    monkeypatch.delitem(sys.modules, "kiro_crew", raising=False)
    monkeypatch.setattr(sys, "meta_path", [_BrokenKiroCrew(error), *sys.meta_path])
    with pytest.raises(type(error)) as caught:
        host_caps.kiro_crew_missing()
    assert caught.value is error


def test_the_decorator_skips_with_the_reason_only_when_missing(monkeypatch):
    def probe():
        pass

    monkeypatch.setitem(sys.modules, "kiro_crew", None)
    skipped = host_caps.requires_kiro_crew()(probe)
    assert skipped.__unittest_skip__ is True
    assert skipped.__unittest_skip_why__ == "KiroCrew host package not importable"

    monkeypatch.setitem(sys.modules, "kiro_crew", types.ModuleType("kiro_crew"))
    assert not getattr(host_caps.requires_kiro_crew()(probe), "__unittest_skip__", False)
