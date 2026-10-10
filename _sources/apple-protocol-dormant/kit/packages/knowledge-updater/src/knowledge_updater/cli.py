from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import typer

from .registry import check_offline, create_proposal, staleness_report, verify_registry

app = typer.Typer(help="Official-source knowledge registry maintenance.", no_args_is_help=True)
DEFAULT_REGISTRY = Path("docs/sources/source-index.yaml")
DEFAULT_FIXTURES = Path("packages/knowledge-updater/fixtures")


def emit(value) -> None:
    typer.echo(json.dumps(value, indent=2, sort_keys=True, default=str))


@app.command()
def doctor(registry: Path = DEFAULT_REGISTRY) -> None:
    emit({"status": "PASS", "sources": len(verify_registry(registry)), "network_default": "deny"})


@app.command()
def check(registry: Path = DEFAULT_REGISTRY, fixtures: Path = DEFAULT_FIXTURES) -> None:
    emit({"checks": [asdict(item) for item in check_offline(registry, fixtures)]})


@app.command()
def update(registry: Path = DEFAULT_REGISTRY, fixtures: Path = DEFAULT_FIXTURES, dry_run: bool = True) -> None:
    emit({"dry_run": dry_run, "checks": [asdict(item) for item in check_offline(registry, fixtures)], "applied": False})


@app.command()
def propose(registry: Path = DEFAULT_REGISTRY, fixtures: Path = DEFAULT_FIXTURES, output: Path = Path("docs/reports/knowledge-proposals")) -> None:
    emit({"status": "PROPOSAL_CREATED", "path": str(create_proposal(registry, fixtures, output))})


@app.command()
def report(registry: Path = DEFAULT_REGISTRY) -> None:
    result = staleness_report(registry)
    emit(result)
    if result["status"] != "PASS":
        raise typer.Exit(2)


@app.command("verify-sources")
def verify_sources(registry: Path = DEFAULT_REGISTRY) -> None:
    emit({"status": "PASS", "sources": verify_registry(registry)})


if __name__ == "__main__":
    app()
