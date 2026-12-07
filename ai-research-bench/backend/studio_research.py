"""Operations available in the Workbench's authenticated Harkness research view."""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlencode

from pipeline_orchestrator import _STUDIO_ROOT, _studio_request
from runtime_config import RuntimeConfig

_ID = re.compile(r"[A-Za-z0-9_-]{1,96}")
_READ = {"architecture-inventory", "vault", "harness-comparisons", "topics", "overview", "expert-activation", "evaluation-capabilities", "evaluations", "benchmarks"}
_RUN_FIELDS = ("id", "status", "suite_id", "run_label", "created_at", "finished_at", "runtime_seconds", "error", "promotable")


def read(cfg: RuntimeConfig, name: str, query: dict[str, list[str]]) -> tuple[int, dict]:
    route = name
    if name == "knowledge-graph":
        if query and (set(query) not in ({"focus"}, {"q"}) or any(
            len(v) != 1 or not 1 <= len(v[0]) <= 1024 or not v[0].isprintable() for v in query.values()
        )):
            return 400, {"error": "Select a graph node or search phrase."}
        if query:
            route += "?" + urlencode({k: v[0] for k, v in query.items()})
    elif name == "checkpoint-map":
        ids = query.get("id", [])
        if set(query) != {"id"} or len(ids) != 1 or not _ID.fullmatch(ids[0]):
            return 400, {"error": "Select an installed checkpoint."}
        route += "?" + urlencode({"id": ids[0]})
    elif name == "architecture-view":
        if set(query) - {"id", "base"} or "id" not in query or any(
            len(values) != 1 or not _ID.fullmatch(values[0]) for values in query.values()
        ):
            return 400, {"error": "Select a checkpoint or trained design."}
        route += "?" + urlencode({field: values[0] for field, values in query.items()})
    elif name == "doc":
        ids = query.get("id", [])
        if set(query) != {"id"} or len(ids) != 1 or not 1 <= len(ids[0]) <= 512 or any(ord(char) < 32 for char in ids[0]):
            return 400, {"error": "Select a document from the research vault."}
        route += "?" + urlencode({"id": ids[0]})
    elif name not in _READ and not (name.startswith("evaluations/") and _ID.fullmatch(name.removeprefix("evaluations/"))):
        return 404, {"error": "Unknown research resource."}
    elif query:
        return 400, {"error": "Unexpected research query."}
    status, data = _studio_request(cfg, "/v1/research/" + route)
    if status != 200:
        return status, data
    # History includes full tensor inventories and per-case observations. Load those on demand.
    if name == "vault":
        return status, {"ok": True, "documents": data.get("documents", [])}
    if name == "evaluation-capabilities":
        return status, {**data, "studio_url": _STUDIO_ROOT + "/"}
    if name == "evaluations":
        runs = []
        for item in data.get("runs", []):
            row = {key: item[key] for key in _RUN_FIELDS if key in item}
            row.update({key: (item.get(key) or {}).get("label") for key in ("baseline", "candidate")})
            overall = (item.get("summary") or {}).get("overall")
            if overall:
                row["overall"] = {key: overall.get(key) for key in ("pairs", "baseline_correct", "candidate_correct", "gains", "losses", "mcnemar_p")}
            runs.append(row)
        return status, {"ok": True, "runs": runs}
    if name == "benchmarks":
        return status, {"ok": True, "agent_track": [{key: value for key, value in item.items() if key != "raw"} for item in data.get("agent_track", [])]}
    return status, data


def action(cfg: RuntimeConfig, name: str, payload: dict[str, Any]) -> tuple[int, dict]:
    if not cfg.harkness_workbench_enabled:
        return 403, {"error": "Harkness Workbench controls are disabled on this installation."}
    if name == "architecture-studies":
        if set(payload) != {"suite_id", "recipe"} or payload.get("suite_id") != "custom-decoder-v1":
            return 400, {"error": "Choose a custom decoder recipe."}
        return _studio_request(cfg, "/v1/research/architecture-studies", payload)
    if name in {"evaluations", "harness-comparisons"} or re.fullmatch(r"evaluations/[A-Za-z0-9_-]{1,96}/cancel", name):
        return _studio_request(cfg, "/v1/research/" + name, payload)
    return 404, {"error": "Unknown research action."}
