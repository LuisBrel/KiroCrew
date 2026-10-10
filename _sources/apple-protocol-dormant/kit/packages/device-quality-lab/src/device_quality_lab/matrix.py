from __future__ import annotations

import itertools
import json
import math
import os
import platform
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator


class MatrixError(ValueError):
    pass


class MatrixConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    appearance: list[str] = Field(min_length=1)
    content_size: list[str] = Field(min_length=1)
    language: list[str] = Field(min_length=1)
    conditions: list[str] = Field(min_length=1)
    devices: list[str] = Field(min_length=1)

    @field_validator("appearance", "content_size", "language", "conditions", "devices")
    @classmethod
    def unique_values(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("matrix values must be unique")
        if any(not item or len(item) > 80 for item in value):
            raise ValueError("matrix values must be non-empty and at most 80 characters")
        return value


@dataclass(frozen=True)
class MatrixCase:
    case_id: str
    values: dict[str, str]


DIMENSIONS = ("appearance", "content_size", "language", "conditions", "devices")


def load_matrix(path: Path) -> MatrixConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "matrix" in raw:
        raw = raw["matrix"]
    return MatrixConfig.model_validate(raw)


def _case(values: dict[str, str]) -> MatrixCase:
    raw = "|".join(f"{key}={values[key]}" for key in DIMENSIONS)
    import hashlib
    return MatrixCase(f"case-{hashlib.sha256(raw.encode()).hexdigest()[:12]}", values)


def full_matrix(config: MatrixConfig) -> list[MatrixCase]:
    values = [getattr(config, dimension) for dimension in DIMENSIONS]
    return [_case(dict(zip(DIMENSIONS, combination, strict=True))) for combination in itertools.product(*values)]


def _pair_tokens(values: dict[str, str]) -> set[tuple[str, str, str, str]]:
    tokens: set[tuple[str, str, str, str]] = set()
    for left, right in itertools.combinations(DIMENSIONS, 2):
        tokens.add((left, values[left], right, values[right]))
    return tokens


def pairwise_matrix(config: MatrixConfig) -> list[MatrixCase]:
    candidates = full_matrix(config)
    uncovered: set[tuple[str, str, str, str]] = set()
    for candidate in candidates:
        uncovered.update(_pair_tokens(candidate.values))
    selected: list[MatrixCase] = []
    while uncovered:
        best = max(candidates, key=lambda candidate: (len(_pair_tokens(candidate.values) & uncovered), candidate.case_id))
        covered = _pair_tokens(best.values) & uncovered
        if not covered:
            break
        selected.append(best)
        uncovered -= covered
        candidates.remove(best)
    if uncovered:
        raise MatrixError(f"pairwise reduction failed with {len(uncovered)} uncovered pairs")
    return sorted(selected, key=lambda case: case.case_id)


def risk_based_matrix(config: MatrixConfig) -> list[MatrixCase]:
    selected = {case.case_id: case for case in pairwise_matrix(config)}
    high_risk_conditions = {"offline", "slow_network", "expired_session", "server_500", "large_dataset", "reduced_motion", "increased_contrast"}
    high_risk_languages = {"ar", "ja"}
    for case in full_matrix(config):
        values = case.values
        if values["conditions"] in high_risk_conditions and (
            values["language"] in high_risk_languages or
            values["content_size"] == "accessibility_large" or
            values["devices"] in {"small_iphone", "ipad_split_view", "mac"}
        ):
            selected[case.case_id] = case
    return sorted(selected.values(), key=lambda item: item.case_id)


def resolve_simulators(timeout_seconds: float = 10.0) -> dict[str, Any]:
    if platform.system() != "Darwin" or not shutil_which("xcrun"):
        return {"status": "NOT_RUN_ENVIRONMENT_UNAVAILABLE", "reason": "xcrun unavailable"}
    completed = subprocess.run(
        ["xcrun", "simctl", "list", "devices", "available", "--json"],
        check=False, capture_output=True, text=True, timeout=timeout_seconds,
    )
    if completed.returncode != 0:
        return {"status": "FAIL", "stderr": completed.stderr[-4000:]}
    return {"status": "PASS", "devices": json.loads(completed.stdout)}


def shutil_which(command: str) -> str | None:
    import shutil
    return shutil.which(command)


def write_test_plan(cases: Iterable[MatrixCase], output: Path) -> Path:
    payload = {
        "configurations": [
            {"id": case.case_id, "name": case.case_id, "options": case.values}
            for case in cases
        ]
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, output)
    return output


def compare_ppm(expected: Path, actual: Path, threshold: float = 0.02) -> dict[str, Any]:
    if not 0 <= threshold <= 1:
        raise MatrixError("threshold must be between zero and one")
    left = _read_ppm(expected)
    right = _read_ppm(actual)
    if left[:2] != right[:2]:
        return {"status": "FAIL", "reason": "dimension mismatch", "expected": left[:2], "actual": right[:2]}
    a, b = left[2], right[2]
    mean_error = sum(abs(x - y) for x, y in zip(a, b, strict=True)) / (len(a) * 255)
    return {"status": "PASS" if mean_error <= threshold else "FAIL", "mean_absolute_error": mean_error, "threshold": threshold}


def _read_ppm(path: Path) -> tuple[int, int, list[int]]:
    tokens = path.read_text(encoding="ascii").split()
    if len(tokens) < 4 or tokens[0] != "P3":
        raise MatrixError("only ASCII P3 PPM fixtures are supported in portable mode")
    width, height, maximum = map(int, tokens[1:4])
    if maximum != 255 or width <= 0 or height <= 0 or width * height > 16_000_000:
        raise MatrixError("unsupported or oversized PPM")
    pixels = [int(value) for value in tokens[4:]]
    if len(pixels) != width * height * 3 or any(value < 0 or value > 255 for value in pixels):
        raise MatrixError("invalid PPM pixel payload")
    return width, height, pixels
