"""The contract validator for a factory build: full where it can run, labelled partial where not.

``validate_contract`` runs ``tools.validate_study_package.validate`` unchanged.  On this kind of
host the validator's visual-content checks import matplotlib; when that (or another third-party)
import is missing, ONLY ``tools.visual_content_checks`` is replaced, for this one call, by a stub
that returns no findings, and every other check still runs.  The report then says
``mode: partial`` and names what was NOT CHECKED.  Nothing is installed, nothing is hidden.
"""
from __future__ import annotations

import sys
import types

STUBBED = "tools.visual_content_checks"


def _third_party(exc: ModuleNotFoundError) -> bool:
    return (exc.name or "tools").split(".")[0] != "tools"


def validate_contract(contract: dict, *, course_dir=None, manifest_path=None, figure_base_dirs=None) -> dict:
    from tools.validate_study_package import validate

    kwargs = {"course_dir": course_dir, "manifest_path": manifest_path,
              "figure_base_dirs": figure_base_dirs, "portable_visuals": True}
    try:
        report = validate(contract, **kwargs)
        report.update(mode="full", not_checked=[], reason="every validator check ran")
        return report
    except ModuleNotFoundError as exc:
        if not _third_party(exc):
            raise
        missing = exc.name
    stub = types.ModuleType(STUBBED)
    stub.checks = lambda *args, **kw: []
    saved = sys.modules.get(STUBBED)
    sys.modules[STUBBED] = stub
    try:
        report = validate(contract, **kwargs)
    except ModuleNotFoundError as exc:
        if not _third_party(exc):
            raise
        return {"valid": None, "mode": "not-run", "not_checked": ["all validator checks"], "errors": [],
                "warnings": [], "reason": f"{missing} and {exc.name} are not installed; nothing was installed"}
    finally:
        if saved is None:
            sys.modules.pop(STUBBED, None)
        else:
            sys.modules[STUBBED] = saved
    report.update(mode="partial", not_checked=["visual_content_checks"],
                  reason=f"{missing} is not installed: the visual content checks were NOT CHECKED; "
                         "every other validator check ran. Nothing was installed.")
    return report


def validation_line(report: dict) -> str:
    valid = report.get("valid")
    state = "VALID" if valid else "NOT RUN" if valid is None else "INVALID"
    return (f"VALIDATION {state} mode={report.get('mode')} errors={len(report.get('errors') or [])} "
            f"warnings={len(report.get('warnings') or [])} - {report.get('reason', '')}")
