"""One Venture navigation tree, applied only through a native owner transaction.

An explicit anchor reuses a folder ID WITHOUT adopting its ownership or changing
its defaults. Existing names, defaults, tags, projects and chat membership survive.
New folders have explicit defaults. Name matches are suggestions, never authority.
"""
from __future__ import annotations

import asyncio
import copy
import hashlib
import json
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

SCHEMA = "venture.workspace-layout.v1"
MAX_FOLDERS = 500
MAX_BYTES = 2 * 1024 * 1024
APPS = frozenset({"venture-control", "aws-operations"})


class LayoutError(ValueError):
    pass


def digest(value: object) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode()
    except (TypeError, ValueError, RecursionError) as exc:
        raise LayoutError("layout data must be bounded finite JSON") from exc
    if len(raw) > MAX_BYTES:
        raise LayoutError("layout data exceeds the byte budget")
    return hashlib.sha256(raw).hexdigest()


def _string(value: object, *, empty: bool = False, cap: int = 512) -> bool:
    return (isinstance(value, str) and len(value) <= cap and
            (empty or bool(value)) and not any(ord(c) < 32 for c in value))


def _rows(value: object) -> list[dict[str, Any]]:
    if not isinstance(value, list) or len(value) > MAX_FOLDERS:
        raise LayoutError("expected a bounded folder list")
    digest(value)
    rows = copy.deepcopy(value)
    ids: set[str] = set()
    for row in rows:
        if not isinstance(row, dict) or not _string(row.get("id"), cap=128):
            raise LayoutError("invalid folder identity")
        if row["id"] in ids:
            raise LayoutError("duplicate folder identity")
        ids.add(row["id"])
        if not _string(row.get("parent_id", ""), empty=True, cap=128):
            raise LayoutError("invalid parent identity")
        for field in ("name", "owner_app", "default_agent", "project_dir"):
            if field in row and not _string(row[field], empty=True, cap=4096):
                raise LayoutError("invalid folder field: " + field)
        if "tags" in row and (not isinstance(row["tags"], list) or
                any(not _string(t, cap=128) for t in row["tags"])):
            raise LayoutError("invalid folder tags")
        if "order" in row and type(row["order"]) is not int:
            raise LayoutError("invalid folder order")
    indexed = {row["id"]: row for row in rows}
    for row in rows:
        parent, seen = row.get("parent_id", ""), {row["id"]}
        while parent:
            if parent not in indexed or parent in seen:
                raise LayoutError("folder graph has a cycle or missing parent")
            seen.add(parent)
            parent = indexed[parent].get("parent_id", "")
    return rows


def _inheritance(rows: list[dict[str, Any]], identity: str) -> tuple[Any, ...]:
    indexed = {row["id"]: row for row in rows}
    agent = project = None
    tags: set[str] = set()
    while identity:
        row = indexed[identity]
        if agent is None and row.get("default_agent"):
            agent = row["default_agent"]
        if project is None and row.get("project_dir"):
            project = row["project_dir"]
        tags.update(row.get("tags", []))
        identity = row.get("parent_id", "")
    return agent, project, tuple(sorted(tags))


def _layout(value: object) -> list[dict[str, str]]:
    if not isinstance(value, dict) or set(value) != {"schema", "nodes"} or value["schema"] != SCHEMA:
        raise LayoutError("invalid workspace schema")
    nodes = value["nodes"]
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 64:
        raise LayoutError("invalid node list")
    keys: set[str] = set()
    for node in nodes:
        if not isinstance(node, dict) or set(node) != {"key", "name", "parent", "app", "agent"}:
            raise LayoutError("invalid workspace node")
        for field, text in node.items():
            if not _string(text, empty=(field == "parent"), cap=128) or text != text.strip():
                raise LayoutError("invalid node text")
        if node["key"] in keys or node["app"] not in APPS:
            raise LayoutError("unknown app or duplicate node")
        if node["parent"] and node["parent"] not in keys:
            raise LayoutError("layout must be parent-first")
        keys.add(node["key"])
    roots = [node for node in nodes if not node["parent"]]
    if len(roots) != 1 or roots[0]["key"] != "venture" or roots[0]["app"] != "venture-control":
        raise LayoutError("exactly one Venture root is required")
    if not {"venture", "control", "research", "finance", "aws-deploy"} <= keys:
        raise LayoutError("layout is missing a required group")
    return copy.deepcopy(nodes)


def _mapping(value: object, label: str, keys: set[str], *, reverse=False) -> dict[str, str]:
    if value is None:
        return {}
    if not isinstance(value, Mapping) or len(value) > 64:
        raise LayoutError("invalid " + label)
    if any(not _string(k, cap=128) or not _string(v, cap=128) for k, v in value.items()):
        raise LayoutError("invalid " + label + " identities")
    result = dict(value)
    if (set(result.values()) if reverse else set(result)) - keys:
        raise LayoutError("unknown workspace key in " + label)
    if not reverse and len(set(result.values())) != len(result):
        raise LayoutError("one folder cannot represent multiple groups")
    return result


def _same_label(a: object, b: object) -> bool:
    return isinstance(a, str) and isinstance(b, str) and a.strip().casefold() == b.strip().casefold()


def plan_layout(snapshot: object, layout: object, *, registered: Mapping[str, set[str]],
                adoptions: Mapping[str, str] | None = None,
                mounts: Mapping[str, str] | None = None,
                anchors: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Plan against a real snapshot; no filesystem, native-state or Git writes.

    anchors: group key -> owner-selected existing ID. User ownership survives.
    adoptions: retained compatibility for already app-owned group nodes only.
    mounts: explicit non-root attachments; mounting a root under Venture is refused.
    """
    before = _rows(snapshot)
    nodes = _layout(layout)
    if not isinstance(registered, Mapping) or any(
            not isinstance(k, str) or not isinstance(v, (set, frozenset)) or
            any(not _string(a, cap=128) for a in v) for k, v in registered.items()):
        raise LayoutError("registration must be verified app-to-agent sets")
    keys = {node["key"] for node in nodes}
    anchors = _mapping(anchors, "anchors", keys)
    adoptions = _mapping(adoptions, "adoptions", keys)
    mounts = _mapping(mounts, "mounts", keys, reverse=True)
    if set(anchors) & set(adoptions) or set(anchors.values()) & set(adoptions.values()):
        raise LayoutError("an anchor cannot also be adopted")
    if set(mounts) & (set(anchors.values()) | set(adoptions.values())):
        raise LayoutError("an anchored/adopted folder cannot also be mounted")
    if "venture" in mounts.values():
        raise LayoutError("do not nest Venture roots; use anchors={venture: existing_id}")
    selected = {**adoptions, **anchors}
    after = copy.deepcopy(before)
    indexed = {row["id"]: row for row in after}
    resolved: dict[str, dict[str, Any]] = {}
    changes: list[dict[str, Any]] = []
    defaults: list[dict[str, Any]] = []
    unavailable: list[dict[str, str]] = []
    used: set[str] = set()
    next_order = max((r.get("order", -1) for r in before if type(r.get("order")) is int), default=-1) + 1

    for node in nodes:
        key, app, agent = node["key"], node["app"], node["agent"]
        if agent not in registered.get(app, set()):
            if app == "aws-operations":
                unavailable.append({"key": key, "app": app, "agent": agent,
                                    "reason": "external AWS role not admitted"})
                continue
            raise LayoutError(f"host registration missing for {app}/{agent}")
        matches = [r for r in after if r.get("workspace_key") == key and r.get("workspace_schema") == SCHEMA]
        if len(matches) > 1:
            raise LayoutError("ambiguous workspace key: " + key)
        if node["parent"] and node["parent"] not in resolved:
            raise LayoutError("a folder cannot sit under an unavailable optional role: " + key)
        parent = resolved[node["parent"]]["id"] if node["parent"] else ""
        is_anchor = key in anchors
        if key in selected:
            row = indexed.get(selected[key])
            if row is None:
                raise LayoutError("selected folder is absent: " + selected[key])
            if matches and matches[0]["id"] != row["id"]:
                raise LayoutError("selection conflicts with established workspace identity")
        elif matches:
            row = matches[0]
            is_anchor = row.get("workspace_anchor") is True
        else:
            candidates = [r["id"] for r in before if r.get("parent_id", "") == parent
                          and _same_label(r.get("name"), node["name"]) and r["id"] not in used]
            if candidates:
                raise LayoutError("select an explicit anchor for " + key + ": " + ", ".join(candidates))
            identity = hashlib.sha256((SCHEMA + ":" + app + ":" + key).encode()).hexdigest()[:12]
            if identity in indexed:
                raise LayoutError("stable folder ID collision")
            row = {"id": identity, "name": node["name"], "parent_id": parent,
                   "order": next_order, "collapsed": False, "hidden": False,
                   "project_dir": "", "owner_app": app, "default_agent": agent}
            next_order += 1
            after.append(row)
            indexed[identity] = row
            changes.append({"action": "create", "id": identity, "key": key,
                            "owner_app": app, "default_agent": agent, "parent_id": parent})
        owner = row.get("owner_app", "")
        acceptable_legacy = (key == "research" and owner == "venture-research") or (key == "finance" and owner == "venture-finance")
        if row["id"] in used or (is_anchor and owner not in ("", app) and not acceptable_legacy):
            raise LayoutError("anchor cannot borrow another application's folder")
        if not is_anchor and owner != app:
            raise LayoutError("adoption cannot change folder ownership; use an explicit anchor")
        if key == "venture" and row.get("parent_id", ""):
            raise LayoutError("the selected Venture root must be top-level")
        if row.get("parent_id", "") != parent:
            changes.append({"action": "move", "id": row["id"], "from": row.get("parent_id", ""), "to": parent})
            row["parent_id"] = parent
        markers = {"workspace_key": key, "workspace_schema": SCHEMA}
        if is_anchor:
            markers["workspace_anchor"] = True
        if any(row.get(k) != v for k, v in markers.items()):
            changes.append({"action": "bind-navigation", "id": row["id"], "key": key,
                            "ownership_changed": False, "defaults_changed": False})
            row.update(markers)
        used.add(row["id"])
        resolved[key] = row
        # Readback does not silently award the desired default to an anchor.
        effective = _inheritance(after, row["id"])[0]
        defaults.append({"key": key, "folder_id": row["id"], "desired_agent": agent,
                         "explicit_agent": row.get("default_agent", ""),
                         "effective_agent": effective,
                         "status": "matched" if effective == agent else "existing-context-preserved",
                         "coordinator_folder": resolved.get("control", {}).get("id")})

    # Move NOTHING merely because an app owns it. Existing roots must be explicitly
    # selected; hidden automatic mounts were the source of Venture/Venture trees.
    for identity, key in mounts.items():
        row = indexed.get(identity)
        if row is None or identity in used or key not in resolved:
            raise LayoutError("invalid explicit mount")
        if row.get("owner_app", "") not in ("", resolved[key].get("owner_app", "")):
            raise LayoutError("mount cannot cross foreign ownership")
        destination = resolved[key]["id"]
        if row.get("parent_id", "") == destination:
            continue  # A fresh preview after application is also a no-op.
        if row.get("parent_id", ""):
            raise LayoutError("mount must be top-level or already at the requested target")
        changes.append({"action": "mount", "id": identity, "from": "", "to": destination})
        row["parent_id"] = destination
    _rows(after)
    for original in before:
        if _inheritance(before, original["id"]) != _inheritance(after, original["id"]):
            raise LayoutError("move would change inherited agent/project/tags for " + original["id"] +
                              "; choose a context-preserving plan, not a forced default change")
    unowned = [r["id"] for r in before if not r.get("owner_app") and not r.get("parent_id")
               and _same_label(r.get("name"), "Venture") and r["id"] not in used]
    result = {"schema": SCHEMA, "revision": "single-package-2",
              "snapshot_sha256": digest(before), "layout_sha256": digest(layout),
              "after_sha256": digest(after), "after": after, "changes": changes,
              "unowned_candidates": unowned, "default_readback": defaults,
              "unavailable_optional_roles": unavailable,
              "execution_authorized": False, "permissions_changed": False,
              "history_deleted": False, "existing_defaults_changed": False}
    result["plan_sha256"] = digest(result)
    return result


async def apply_layout(state: Any, plan: object, *, authorize: Callable[[str], Awaitable[bool]],
                       layout: object, registered: Mapping[str, set[str]],
                       adoptions: Mapping[str, str] | None = None,
                       mounts: Mapping[str, str] | None = None,
                       anchors: Mapping[str, str] | None = None) -> dict[str, Any]:
    if not isinstance(plan, dict) or plan.get("schema") != SCHEMA:
        raise LayoutError("invalid plan")
    candidate = copy.deepcopy(plan)
    claimed = candidate.pop("plan_sha256", None)
    if not isinstance(claimed, str) or digest(candidate) != claimed:
        raise LayoutError("plan changed after preview")
    after = _rows(candidate.get("after"))
    if digest(after) != candidate.get("after_sha256") or candidate.get("unowned_candidates"):
        raise LayoutError("invalid or unresolved workspace plan")
    if await authorize(claimed) is not True:
        raise PermissionError("native owner approval not verified")

    def commit(rows):
        if digest(rows) == candidate["after_sha256"]:
            return False, {"status": "unchanged", "plan_sha256": claimed, "folders": len(rows),
                           "history_deleted": False, "permissions_changed": False}
        if digest(rows) != candidate["snapshot_sha256"]:
            raise LayoutError("folder snapshot changed; preview again")
        expected = plan_layout(rows, layout, registered=registered, adoptions=adoptions,
                               mounts=mounts, anchors=anchors)
        if expected["plan_sha256"] != claimed:
            raise LayoutError("plan differs from trusted layout and registration")
        original_ids = {r["id"] for r in rows}
        replacements = {r["id"]: r for r in after}
        if not original_ids <= replacements.keys():
            raise LayoutError("no existing folder may be deleted")
        allowed = {"parent_id", "workspace_key", "workspace_schema", "workspace_anchor"}
        for original in rows:
            replacement = replacements[original["id"]]
            if {k: v for k, v in original.items() if k not in allowed} != {
                    k: v for k, v in replacement.items() if k not in allowed}:
                raise LayoutError("existing names/ownership/defaults/context are immutable")
        changed = rows != after
        if changed:
            rows[:] = copy.deepcopy(after)
        return changed, {"status": "applied" if changed else "unchanged",
                         "plan_sha256": claimed, "folders": len(rows), "history_deleted": False,
                         "permissions_changed": False, "existing_defaults_changed": False}

    task = asyncio.create_task(state.mutate_folders(commit))
    cancelled = False
    while True:
        try:
            result = await asyncio.shield(task)
            break
        except asyncio.CancelledError:
            cancelled = True
            if task.done():
                result = task.result()
                break
    state.push_slots_update()
    if cancelled:
        raise asyncio.CancelledError
    return result
