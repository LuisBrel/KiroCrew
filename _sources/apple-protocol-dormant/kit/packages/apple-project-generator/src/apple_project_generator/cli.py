from __future__ import annotations

import json
import platform
from pathlib import Path
from typing import Any

import typer

from .generator import (
    GENERATOR_VERSION, GeneratorError, api_resource_plan, apply_plan, feature_plan,
    migration_plan, new_app_plan, plan_as_json, target_marker_plan, validate_generated,
    widget_plan,
)

app = typer.Typer(help="Deterministic Apple project and feature generator.", no_args_is_help=True)


def emit(value: Any, json_output: bool) -> None:
    if json_output:
        typer.echo(json.dumps(value, indent=2, sort_keys=True, default=str))
    else:
        typer.echo(value if isinstance(value, str) else json.dumps(value, indent=2, default=str))


def run_plan(plan, root: Path, force: bool, dry_run: bool, json_output: bool) -> None:
    try:
        result = apply_plan(root, plan, force=force, dry_run=dry_run)
        payload = {
            "generator_version": GENERATOR_VERSION,
            "root": str(root), "dry_run": dry_run,
            "created": result.created, "unchanged": result.unchanged,
            "overwritten": result.overwritten, "plan": plan_as_json(plan),
        }
        emit(payload, json_output)
    except GeneratorError as exc:
        typer.echo(json.dumps({"code": "GENERATOR_ERROR", "message": str(exc)}), err=True)
        raise typer.Exit(2) from exc


@app.command("new-app")
def new_app(name: str, root: Path = typer.Option(Path(".")), bundle_id: str = typer.Option("com.example.generated"), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(new_app_plan(name, bundle_id), root, force, dry_run, json_output)


@app.command("add-feature")
def add_feature(name: str, root: Path = typer.Option(Path(".")), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(feature_plan(name), root, force, dry_run, json_output)


@app.command("add-api-resource")
def add_api_resource(name: str, root: Path = typer.Option(Path(".")), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(api_resource_plan(name), root, force, dry_run, json_output)


@app.command("add-widget")
def add_widget(name: str, root: Path = typer.Option(Path(".")), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(widget_plan(name), root, force, dry_run, json_output)


@app.command("add-watch-companion")
def add_watch(root: Path = typer.Option(Path(".")), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(target_marker_plan("watchOS"), root, force, dry_run, json_output)


@app.command("add-macos-target")
def add_macos(root: Path = typer.Option(Path(".")), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(target_marker_plan("macOS"), root, force, dry_run, json_output)


@app.command("add-database-migration")
def add_migration(name: str = typer.Option("AddField"), sequence: int = typer.Option(1), root: Path = typer.Option(Path(".")), force: bool = False, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    run_plan(migration_plan(sequence, name), root, force, dry_run, json_output)


@app.command()
def doctor(json_output: bool = typer.Option(False, "--json")) -> None:
    emit({"status": "PASS", "generator_version": GENERATOR_VERSION, "python": platform.python_version()}, json_output)


@app.command("list-templates")
def list_templates(json_output: bool = typer.Option(False, "--json")) -> None:
    emit({"templates": ["new-app", "feature", "api-resource", "widget", "watchOS", "macOS", "database-migration"]}, json_output)


@app.command()
def validate(root: Path = typer.Option(Path(".")), json_output: bool = typer.Option(False, "--json")) -> None:
    try:
        emit(validate_generated(root), json_output)
    except GeneratorError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc


@app.command()
def diff(name: str = typer.Option("SampleProduct"), bundle_id: str = typer.Option("com.example.sample"), json_output: bool = typer.Option(False, "--json")) -> None:
    emit({"template": "new-app", "files": plan_as_json(new_app_plan(name, bundle_id))}, json_output)


if __name__ == "__main__":
    app()
