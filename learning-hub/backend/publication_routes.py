"""Owner-reviewed, one-way publication of concept snapshots to Knowledge.

No learner record is read here. Tutors retain only course-bound MCP tools.
The proposed text is shown before its immutable hash can be approved.
"""
from __future__ import annotations
import asyncio
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from aiohttp import web
from .service import course_id

APP = "learning-hub"
MAX_BODY = 64000

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def stored_proposal(raw):
    """A stored proposal column, refused with a clean message when damaged.

    The publications store is owner-editable, so the ``proposal`` column can hold
    text that is not valid JSON or an object without a usable ``title``. Decoding
    it raw surfaced json's own message ("Expecting property name...") from the
    route, and a missing title raised an unlabelled KeyError out of the list view.
    """
    try: proposal = json.loads(raw)
    except (TypeError, ValueError): raise ValueError("The stored publication proposal is damaged; nothing was changed.") from None
    if not isinstance(proposal, dict) or not isinstance(proposal.get("title"), str):
        raise ValueError("The stored publication proposal is damaged; nothing was changed.")
    return proposal

def stored_receipt(raw):
    """A stored receipt column, refused with a clean message when damaged."""
    if not raw: return None
    try: return json.loads(raw)
    except (TypeError, ValueError): raise ValueError("The stored publication receipt is damaged; nothing was changed.") from None

def text(value, label, maximum=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"Invalid {label}")
    return value.strip()

def clean_proposal(course, payload):
    course_id(course)
    if not isinstance(payload, dict) or set(payload) != {"title", "concepts", "relations"}:
        raise ValueError("Expected title, concepts and relations only; no learning records")
    concepts, relations = payload["concepts"], payload["relations"]
    if not isinstance(concepts, list) or not 1 <= len(concepts) <= 40 or not isinstance(relations, list) or len(relations) > 100:
        raise ValueError("Publish 1–40 concepts and at most 100 relations")
    normalized = []
    ids = set()
    for entry in concepts:
        if not isinstance(entry, dict) or set(entry) != {"id", "name", "definition", "references"}:
            raise ValueError("Each concept requires id, name, definition and references")
        key = text(entry["id"], "concept id", 80)
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key) or key in ids:
            raise ValueError("Concept IDs must be unique lowercase identifiers")
        ids.add(key)
        refs = entry["references"]
        if not isinstance(refs, list) or not 1 <= len(refs) <= 8:
            raise ValueError("Every published concept needs 1–8 source references")
        normalized.append({"id": key, "name": text(entry["name"], "concept name", 200),
                           "definition": text(entry["definition"], "definition"),
                           "references": [text(ref, "source reference", 500) for ref in refs]})
    edges = []
    for edge in relations:
        if not isinstance(edge, dict) or set(edge) != {"source", "target", "type", "explanation"}:
            raise ValueError("Each relation requires source, target, type and explanation")
        if not isinstance(edge["source"], str) or not isinstance(edge["target"], str) or edge["source"] not in ids or edge["target"] not in ids:
            raise ValueError("Relations must connect concepts in this proposal")
        edges.append({"source": edge["source"], "target": edge["target"],
                      "type": text(edge["type"], "relation type", 100),
                      "explanation": text(edge["explanation"], "relation explanation", 1000)})
    result = {"course_id": course, "title": text(payload["title"], "title", 200), "concepts": normalized, "relations": edges}
    if len(canonical(result).encode()) > MAX_BODY:
        raise ValueError("Proposal exceeds 64 KB")
    return result

def bundle_for(proposal, digest):
    prefix = "learning-" + digest
    source = prefix + "-source"
    items, entities, mentions = [], [], []
    for concept in proposal["concepts"]:
        item, entity = prefix + "-item-" + concept["id"], prefix + "-concept-" + concept["id"]
        content = concept["definition"] + "\n\nSources:\n" + "\n".join(concept["references"])
        items.append({"id": item, "title": concept["name"], "content": content, "item_type": "document", "source_id": source,
                      "namespace": "learning-approved", "tags": canonical(["learning", proposal["course_id"], "owner-approved"]), "status": "active"})
        entities.append({"id": entity, "name": concept["name"], "entity_type": "concept", "description": concept["definition"], "aliases": "[]"})
        mentions.append({"item_id": item, "entity_id": entity, "context": concept["definition"]})
    relations = [{"id": prefix + "-relation-" + str(i), "source_id": prefix + "-concept-" + edge["source"],
                  "target_id": prefix + "-concept-" + edge["target"], "relation_type": edge["type"], "description": edge["explanation"],
                  "source_item_id": prefix + "-item-" + edge["source"]} for i, edge in enumerate(proposal["relations"])]
    return {"sources": [{"id": source, "name": proposal["title"], "source_type": "upload", "uri": "upload://learning/" + proposal["course_id"] + "/" + digest,
                         "properties": canonical({"course_id": proposal["course_id"], "approval_hash": digest}), "sync_status": "synced"}],
            "items": items, "entities": entities, "relations": relations, "mentions": mentions}

class Publications:
    def __init__(self, data_dir):
        self.path = Path(data_dir) / "publications.sqlite3"
    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=20)
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE IF NOT EXISTS publications (hash TEXT PRIMARY KEY, course TEXT NOT NULL, owner TEXT NOT NULL, proposal TEXT NOT NULL, receipt TEXT, created_at TEXT NOT NULL)")
        try:
            with conn:
                yield conn
        finally:
            conn.close()
    def propose(self, course, owner, payload):
        proposal = clean_proposal(course, payload)
        digest = hashlib.sha256(canonical(proposal).encode()).hexdigest()
        with self.connect() as conn:
            conn.execute("INSERT OR IGNORE INTO publications VALUES (?,?,?,?,NULL,?)", (digest, course, owner, canonical(proposal), datetime.now(timezone.utc).isoformat()))
        return self.get(course, owner, digest)
    def get(self, course, owner, digest):
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Invalid snapshot hash")
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM publications WHERE hash=? AND course=? AND owner=?", (digest, course, owner)).fetchone()
        if row is None:
            raise ValueError("Publication proposal not found")
        proposal = stored_proposal(row["proposal"])
        if hashlib.sha256(canonical(proposal).encode()).hexdigest() != digest:
            raise ValueError("Publication proposal changed after review")
        return {"snapshot_hash": digest, "proposal": proposal, "receipt": stored_receipt(row["receipt"]),
                "status": "published" if row["receipt"] else "awaiting-approval"}
    def list(self, course, owner):
        course_id(course)
        with self.connect() as conn:
            rows = conn.execute("SELECT hash,proposal,receipt,created_at FROM publications WHERE course=? AND owner=? ORDER BY created_at DESC LIMIT 50", (course, owner)).fetchall()
        return [{"snapshot_hash": row["hash"], "title": stored_proposal(row["proposal"])["title"], "created_at": row["created_at"],
                 "status": "published" if row["receipt"] else "awaiting-approval"} for row in rows]
    def approve(self, course, owner, digest, approval, importer):
        if approval != {"approved": True, "snapshot_hash": digest} or type(approval.get("approved")) is not bool:
            raise ValueError("Explicit approval of this exact snapshot is required")
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            reviewed = self.get(course, owner, digest)
            if reviewed["receipt"]:
                return reviewed
            bundle = bundle_for(reviewed["proposal"], digest)
            # Host import uses immutable IDs and INSERT OR IGNORE. If host commit
            # succeeds but our receipt write fails, retry imports no duplicates.
            result = importer(bundle)
            receipt = {"snapshot_hash": digest, "published_at": datetime.now(timezone.utc).isoformat(), "host_result": result,
                       "item_ids": [item["id"] for item in bundle["items"]], "source_id": bundle["sources"][0]["id"]}
            conn.execute("UPDATE publications SET receipt=? WHERE hash=?", (canonical(receipt), digest))
        return self.get(course, owner, digest)

async def admit(request, ctx):
    from kiro_crew.apps.manager import is_app_enabled
    if ctx.name != APP or request.get("user") is None:
        raise web.HTTPUnauthorized()
    if request.get("app") not in (None, "", APP):
        raise web.HTTPForbidden()
    if not await asyncio.to_thread(is_app_enabled, APP):
        raise web.HTTPForbidden(text="Learning is disabled")
    return course_id(request.match_info["course_id"]), str(request["user"])

async def body(request):
    from kiro_crew.dashboard.handlers._shared import read_bounded_json
    value, error = await read_bounded_json(request, max_bytes=MAX_BODY)
    if error is not None:
        raise web.HTTPBadRequest(text="Invalid or oversized proposal")
    return value

def _store_unavailable(exc):
    """A locked, read-only or corrupt publications store is a server-side fault.

    sqlite3 raises ``Error`` subclasses (``OperationalError``, ``DatabaseError``)
    that aiohttp does not map, so they used to escape as HTTP 500 with a generic
    message. The transaction aborts, so nothing was changed.
    """
    return web.json_response(
        {"error": "The publications store is unavailable; nothing was changed.",
         "code": "publications_store_unavailable", "detail": type(exc).__name__},
        status=503,
    )


async def propose(request, ctx):
    try:
        course, owner = await admit(request, ctx)
        payload = await body(request)
        # Redact BEFORE review so approval matches exactly what will be shared.
        def scrub(value):
            if isinstance(value, str): return ctx.scrub.outbound(value).text
            if isinstance(value, list): return [scrub(x) for x in value]
            if isinstance(value, dict): return {k: scrub(v) for k, v in value.items()}
            return value
        result = await asyncio.to_thread(Publications(ctx.data_dir).propose, course, owner, scrub(payload))
        return web.json_response(result)
    except (ValueError, OSError) as exc:
        return web.json_response({"error": str(exc)}, status=400)
    except sqlite3.Error as exc:
        return _store_unavailable(exc)

async def listing(request, ctx):
    try:
        course, owner = await admit(request, ctx)
        return web.json_response({"proposals": await asyncio.to_thread(Publications(ctx.data_dir).list, course, owner)})
    except (ValueError, OSError) as exc:
        # course_id() raises ValueError for an unknown course. Without this guard
        # aiohttp does not map that to a status, so the route answered a generic
        # HTTP 500 instead of a labelled refusal (matching the sibling review GET).
        return web.json_response({"error": str(exc)}, status=404)
    except sqlite3.Error as exc:
        return _store_unavailable(exc)

async def review(request, ctx):
    try:
        course, owner = await admit(request, ctx)
        result = await asyncio.to_thread(Publications(ctx.data_dir).get, course, owner, request.match_info["snapshot_hash"])
        return web.json_response(result)
    except (ValueError, OSError) as exc:
        return web.json_response({"error": str(exc)}, status=404)
    except sqlite3.Error as exc:
        return _store_unavailable(exc)

async def approve(request, ctx):
    try:
        course, owner = await admit(request, ctx)
        payload = await body(request)
        digest = request.match_info["snapshot_hash"]
        def publish(bundle):
            from kiro_crew.dashboard.handlers.knowledge import _validate_knowledge_bundle
            error = _validate_knowledge_bundle(bundle)
            if error: raise ValueError(error)
            result = request.app["state"].knowledge_store.import_bundle(bundle)
            if ctx.audit is not None:
                ctx.audit.record("learning.publish_concepts", outcome="completed", resources=digest)
            return result
        result = await asyncio.to_thread(Publications(ctx.data_dir).approve, course, owner, digest, payload, publish)
        return web.json_response(result)
    except (ValueError, OSError) as exc:
        return web.json_response({"error": str(exc)}, status=400)
    except sqlite3.Error as exc:
        return _store_unavailable(exc)

def register_routes(ctx):
    from kiro_crew.apps.route_registry import AppRoute
    base = "/publication/{course_id}/proposals"
    return [AppRoute("POST", base, propose), AppRoute("GET", base, listing), AppRoute("GET", base + "/{snapshot_hash}", review),
            AppRoute("POST", base + "/{snapshot_hash}/approve", approve)]
