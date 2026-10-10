from __future__ import annotations

import json
import platform
from pathlib import Path

import typer

from .matrix import full_matrix, load_matrix, pairwise_matrix, resolve_simulators, risk_based_matrix, write_test_plan

app = typer.Typer(help="Apple simulator and device quality-matrix runner.", no_args_is_help=True)
DEFAULT_MATRIX = Path("quality-security-release/device-matrix/default.yaml")


def emit(value) -> None:
    typer.echo(json.dumps(value, indent=2, sort_keys=True, default=str))


@app.command()
def doctor() -> None:
    emit({"host": platform.system(), "simulators": resolve_simulators()})


@app.command()
def validate(matrix: Path = DEFAULT_MATRIX) -> None:
    config = load_matrix(matrix)
    emit({"status": "PASS", "dimensions": {key: len(getattr(config, key)) for key in config.model_fields}})


@app.command()
def expand(matrix: Path = DEFAULT_MATRIX, full: bool = typer.Option(False, "--full-matrix"), pairwise: bool = False, output: Path | None = None) -> None:
    config = load_matrix(matrix)
    cases = full_matrix(config) if full else pairwise_matrix(config) if pairwise else risk_based_matrix(config)
    payload = {"strategy": "full" if full else "pairwise" if pairwise else "risk_based", "case_count": len(cases), "cases": [{"id": item.case_id, **item.values} for item in cases]}
    if output:
        write_test_plan(cases, output)
        payload["output"] = str(output)
    emit(payload)


@app.command()
def run(matrix: Path = DEFAULT_MATRIX, full: bool = typer.Option(False, "--full-matrix")) -> None:
    config = load_matrix(matrix)
    cases = full_matrix(config) if full else risk_based_matrix(config)
    simulator_state = resolve_simulators()
    emit({"case_count": len(cases), "execution": simulator_state})
    if simulator_state["status"] == "NOT_RUN_ENVIRONMENT_UNAVAILABLE":
        raise typer.Exit(2)


if __name__ == "__main__":
    app()
