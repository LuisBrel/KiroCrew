from __future__ import annotations

import json
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

import typer

from apple_agents_core import AgentEngine, AgentSystemError, run_demo

app = typer.Typer(help="Bounded local agent control plane", no_args_is_help=True)
agents_app = typer.Typer(help="Inspect configured agents")
tasks_app = typer.Typer(help="Inspect tasks")
approvals_app = typer.Typer(help="Decide scoped approvals")
decisions_app = typer.Typer(help="Inspect decisions")
risks_app = typer.Typer(help="Inspect risks")
checkpoints_app = typer.Typer(help="Inspect or restore checkpoints")
logs_app = typer.Typer(help="Inspect audit logs")
app.add_typer(agents_app, name="agents")
app.add_typer(tasks_app, name="tasks")
app.add_typer(approvals_app, name="approvals")
app.add_typer(decisions_app, name="decisions")
app.add_typer(risks_app, name="risks")
app.add_typer(checkpoints_app, name="checkpoints")
app.add_typer(logs_app, name="logs")


def engine() -> AgentEngine:
    return AgentEngine(Path.cwd())


def emit(data: Any, as_json: bool) -> None:
    if as_json:
        typer.echo(json.dumps(data, indent=2, sort_keys=True, default=str))
    elif isinstance(data, dict):
        for key, value in data.items():
            typer.echo(f"{key}: {value}")
    else:
        typer.echo(str(data))


def guarded(fn: Any) -> Any:
    try:
        return fn()
    except AgentSystemError as exc:
        typer.echo(json.dumps(exc.as_dict(), indent=2), err=True)
        raise typer.Exit(code=2) from exc


@app.command()
def init(project_name: str | None = None, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().initialize(project_name, dry_run=dry_run)), json_output)


@app.command()
def doctor(json_output: bool = typer.Option(False, "--json")) -> None:
    tools = {name: shutil.which(name) for name in ("git", "node", "tsc", "swift", "xcodebuild", "docker")}
    result = {
        "python": sys.version.split()[0], "platform": platform.platform(), "tools": tools,
        "workspace_writable": os.access(Path.cwd(), os.W_OK),
        "cloud_credentials_required": False,
    }
    emit(result, json_output)


@app.command()
def plan(feature: Path, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().plan(feature, dry_run=dry_run)), json_output)


@app.command("run")
def run_command(dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().run(dry_run=dry_run)), json_output)


@app.command()
def status(json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().status()), json_output)


@app.command()
def pause(dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().pause(dry_run=dry_run)), json_output)


@app.command()
def resume(dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().resume(dry_run=dry_run)), json_output)


@app.command()
def review(json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().review()), json_output)


@app.command()
def validate(json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().validate()), json_output)


@app.command("release-check")
def release_check(json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().release_check()), json_output)


@app.command()
def version(json_output: bool = typer.Option(False, "--json")) -> None:
    emit({"version": "1.0.0"}, json_output)


@agents_app.command("list")
def agents_list(json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_simple("agents")), json_output)


@tasks_app.command("list")
def tasks_list(json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_tasks(item.current_run_id())), json_output)


@tasks_app.command("show")
def tasks_show(task_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.get_task(item.current_run_id(), task_id)), json_output)


@approvals_app.command("list")
def approvals_list(json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_approvals(item.current_run_id())), json_output)


@approvals_app.command("approve")
def approvals_approve(approval_id: str, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    def action() -> dict[str, Any]:
        if dry_run:
            return {"dry_run": True, "approval_id": approval_id, "decision": "APPROVED"}
        item.db.decide_approval(approval_id, True, "cli-operator")
        return {"approval_id": approval_id, "state": "APPROVED"}
    emit(guarded(action), json_output)


@approvals_app.command("reject")
def approvals_reject(approval_id: str, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    def action() -> dict[str, Any]:
        if dry_run:
            return {"dry_run": True, "approval_id": approval_id, "decision": "REJECTED"}
        item.db.decide_approval(approval_id, False, "cli-operator")
        return {"approval_id": approval_id, "state": "REJECTED"}
    emit(guarded(action), json_output)


@decisions_app.command("list")
def decisions_list(json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_simple("decisions", item.current_run_id())), json_output)


@risks_app.command("list")
def risks_list(json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_simple("risks", item.current_run_id())), json_output)


@checkpoints_app.command("list")
def checkpoints_list(json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_checkpoints(item.current_run_id())), json_output)


@checkpoints_app.command("restore")
def checkpoints_restore(checkpoint_id: str, dry_run: bool = False, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: engine().restore_checkpoint(checkpoint_id, dry_run=dry_run)), json_output)


@logs_app.command("tail")
def logs_tail(limit: int = 50, json_output: bool = typer.Option(False, "--json")) -> None:
    item = engine()
    emit(guarded(lambda: item.db.list_audit(item.current_run_id(), limit=limit)), json_output)


@app.command("export-run")
def export_run(run_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    emit(guarded(lambda: {"path": engine().export_run(run_id)}), json_output)


@app.command()
def demo(output_directory: Path | None = None, json_output: bool = typer.Option(False, "--json")) -> None:
    destination = output_directory.resolve() if output_directory else Path.cwd() / "reports" / "runtime"
    destination.mkdir(parents=True, exist_ok=True)
    emit(guarded(lambda: run_demo(destination)), json_output)


if __name__ == "__main__":
    app()
