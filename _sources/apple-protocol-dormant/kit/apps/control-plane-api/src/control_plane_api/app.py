from __future__ import annotations

import asyncio
import json
import os
import secrets
import yaml
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from apple_agents_core import AgentEngine, AgentSystemError

WORKSPACE = Path(os.environ.get("APPLE_AGENTS_WORKSPACE", Path.cwd())).resolve()
engine = AgentEngine(WORKSPACE)
app = FastAPI(title="Apple Agent Control Plane", version="1.2.2")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.environ.get("APPLE_AGENTS_CORS_ORIGINS", "http://127.0.0.1:4173,http://localhost:4173").split(",")],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


class Mutation(BaseModel):
    run_id: str
    confirmed: bool
    dry_run: bool = False


class ApprovalMutation(Mutation):
    approval_id: str


def local_token() -> str:
    override = os.environ.get("APPLE_AGENTS_API_TOKEN")
    if override:
        return override
    engine._check_state_paths()
    token_file = engine.state_dir / "local-api-token"
    if not token_file.exists():
        raise HTTPException(status_code=503, detail={"code": "INITIALIZATION_REQUIRED", "message": "Initialize the local control plane using the CLI first"})
    return token_file.read_text(encoding="utf-8").strip()


def authorize(authorization: Annotated[str | None, Header()] = None) -> None:
    expected = f"Bearer {local_token()}"
    if authorization is None or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail={"code": "UNAUTHORIZED", "message": "Valid local bearer token required"})


def guarded(action: Callable[[], Any]) -> Any:
    try:
        return action()
    except AgentSystemError as exc:
        raise HTTPException(status_code=409, detail=exc.as_dict()["error"]) from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, Any]:
    initialized = engine.db.path.exists()
    return {"status": "ready" if initialized else "initialization_required", "database": initialized}


@app.get("/v1/status", dependencies=[Depends(authorize)])
def status() -> Any:
    return guarded(engine.status)


@app.get("/v1/runs", dependencies=[Depends(authorize)])
def runs(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return {"items": engine.db.list_runs(limit, offset), "limit": limit, "offset": offset}


@app.get("/v1/tasks", dependencies=[Depends(authorize)])
def tasks(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    run_id = engine.current_run_id()
    items = engine.db.list_tasks(run_id)
    return {"items": items[offset:offset + limit], "total": len(items), "limit": limit, "offset": offset}


@app.get("/v1/agents", dependencies=[Depends(authorize)])
def agents() -> dict[str, Any]:
    return {"items": engine.db.list_simple("agents")}


@app.get("/v1/approvals", dependencies=[Depends(authorize)])
def approvals() -> dict[str, Any]:
    return {"items": engine.db.list_approvals(engine.current_run_id())}


@app.get("/v1/risks", dependencies=[Depends(authorize)])
def risks() -> dict[str, Any]:
    return {"items": engine.db.list_simple("risks", engine.current_run_id())}


@app.get("/v1/decisions", dependencies=[Depends(authorize)])
def decisions() -> dict[str, Any]:
    return {"items": engine.db.list_simple("decisions", engine.current_run_id())}


@app.get("/v1/checkpoints", dependencies=[Depends(authorize)])
def checkpoints() -> dict[str, Any]:
    return {"items": engine.db.list_checkpoints(engine.current_run_id())}


@app.get("/v1/tests", dependencies=[Depends(authorize)])
def tests() -> dict[str, Any]:
    return {"items": engine.db.list_simple("test_runs", engine.current_run_id())}


@app.get("/v1/logs", dependencies=[Depends(authorize)])
def logs(limit: int = Query(100, ge=1, le=1000)) -> dict[str, Any]:
    return {"items": engine.db.list_audit(engine.current_run_id(), limit)}


@app.post("/v1/run/pause", dependencies=[Depends(authorize)])
def pause(mutation: Mutation) -> Any:
    if not mutation.confirmed:
        raise HTTPException(status_code=400, detail={"code": "CONFIRMATION_REQUIRED"})
    assert_current_run(mutation.run_id)
    return guarded(lambda: engine.pause(dry_run=mutation.dry_run, expected_run_id=mutation.run_id))


@app.post("/v1/run/resume", dependencies=[Depends(authorize)])
def resume(mutation: Mutation) -> Any:
    if not mutation.confirmed:
        raise HTTPException(status_code=400, detail={"code": "CONFIRMATION_REQUIRED"})
    assert_current_run(mutation.run_id)
    return guarded(lambda: engine.resume(dry_run=mutation.dry_run, expected_run_id=mutation.run_id))


@app.post("/v1/approvals/approve", dependencies=[Depends(authorize)])
def approve(mutation: ApprovalMutation) -> dict[str, Any]:
    if not mutation.confirmed:
        raise HTTPException(status_code=400, detail={"code": "CONFIRMATION_REQUIRED"})
    assert_approval_run(mutation.run_id, mutation.approval_id)
    if mutation.dry_run:
        return {"dry_run": True, "approval_id": mutation.approval_id, "state": "APPROVED"}
    guarded(lambda: engine.db.decide_approval(mutation.approval_id, True, "dashboard-operator"))
    return {"approval_id": mutation.approval_id, "state": "APPROVED"}


@app.post("/v1/approvals/reject", dependencies=[Depends(authorize)])
def reject(mutation: ApprovalMutation) -> dict[str, Any]:
    if not mutation.confirmed:
        raise HTTPException(status_code=400, detail={"code": "CONFIRMATION_REQUIRED"})
    assert_approval_run(mutation.run_id, mutation.approval_id)
    if mutation.dry_run:
        return {"dry_run": True, "approval_id": mutation.approval_id, "state": "REJECTED"}
    guarded(lambda: engine.db.decide_approval(mutation.approval_id, False, "dashboard-operator"))
    return {"approval_id": mutation.approval_id, "state": "REJECTED"}


@app.get("/v1/events", dependencies=[Depends(authorize)])
async def events(request: Request) -> StreamingResponse:
    async def stream() -> AsyncIterator[str]:
        run_id = guarded(engine.current_run_id)
        try:
            last_sequence = max(0, int(request.headers.get("last-event-id", "0")))
        except ValueError:
            last_sequence = 0
        while not await request.is_disconnected():
            with engine.db.connect() as connection:
                rows = connection.execute("SELECT * FROM audit_events WHERE run_id = ? AND sequence > ? ORDER BY sequence LIMIT 100", (run_id, last_sequence)).fetchall()
            items = [dict(row) for row in rows]
            for item in items:
                if item["sequence"] > last_sequence:
                    last_sequence = item["sequence"]
                    yield f"id: {last_sequence}\nevent: audit\ndata: {json.dumps(item, default=str)}\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(), media_type="text/event-stream")


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])


def assert_current_run(run_id: str) -> None:
    if guarded(engine.current_run_id) != run_id:
        raise HTTPException(status_code=409, detail={"code": "STALE_RUN", "message": "Refresh before changing a different run"})


def assert_approval_run(run_id: str, approval_id: str) -> None:
    assert_current_run(run_id)
    if not any(item["id"] == approval_id for item in engine.db.list_approvals(run_id)):
        raise HTTPException(status_code=409, detail={"code": "APPROVAL_SCOPE_MISMATCH"})


@app.middleware("http")
async def security_headers(request: Request, call_next: Any) -> Any:
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; connect-src 'self' http://127.0.0.1:8765; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    return response


@app.get("/v1/snapshot", dependencies=[Depends(authorize)])
def snapshot() -> Any:
    result = guarded(engine.dashboard_snapshot)
    kit = Path(__file__).resolve().parents[4]
    catalog = yaml.safe_load((kit/'agent-system/registries/skills-index.yaml').read_text())
    roles = yaml.safe_load((kit/'agent-system/registries/personas.yaml').read_text())
    requirements = json.loads((kit/'app-kit/compliance/release-gates.json').read_text())
    result['capabilities'] = {
        'status': 'INTEGRATED_SOURCE_LIBRARY',
        'entry_skills': sum(s.get('discovery') == 'entry' for s in catalog['skills']),
        'specialist_references': sum(s.get('discovery') == 'reference' for s in catalog['skills']),
        'roles': len(roles['personas']),
        'release_requirements': len(requirements['gates']),
        'live_agents_activated': False,
    }
    return result


@app.post("/v1/run/advance", dependencies=[Depends(authorize)])
def advance(mutation: Mutation) -> Any:
    if not mutation.confirmed:
        raise HTTPException(status_code=400, detail={"code": "CONFIRMATION_REQUIRED"})
    assert_current_run(mutation.run_id)
    return guarded(lambda: engine.run(dry_run=mutation.dry_run, expected_run_id=mutation.run_id))


# The API and GUI share one loopback origin; no token-bearing URL is necessary.
DASHBOARD = Path(__file__).resolve().parents[3] / "observability-dashboard" / "dist"
if DASHBOARD.is_dir():
    app.mount("/", StaticFiles(directory=DASHBOARD, html=True), name="dashboard")
