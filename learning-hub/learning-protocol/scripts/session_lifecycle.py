#!/usr/bin/env python3
"""Governed learning-session lifecycle for KopfSprung workspaces.

Ports the governance semantics of the LifeOS engine's learning family into the
learning-protocol as its single learner-side home:

  start -> submit -> evaluate -> confirm|reject -> complete|abandon

Core principles carried over from the engine:
  * Model-generated evaluations are PROPOSALS. Only an explicit user
    confirmation turns a passing evaluation into capability evidence.
  * Submitted responses are hashed (sha256) and length-capped; exactly one of
    inline text or artifact reference must be present.
  * Every state change appends one record to an append-only, hash-chained
    journal (ledger/journal.jsonl). `verify` re-walks the chain and reports
    tampering.
  * Confirming a passing evaluation automatically seeds a spaced-review item
    (outcome-based due-in), bridging sessions to the existing SM-2 scheduler.

Stdlib-only. Workspace layout additions:
  ledger/journal.jsonl          append-only event log (source of truth)
  ledger/state.json             derived snapshot (rebuilt from journal)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from _common import atomic_write_json, load_json, require_workspace, utc_now

try:
    from portable_fs import flock, LOCK_EX
except ImportError:
    try:
        import fcntl
        def flock(f, op): fcntl.flock(f, op)
        LOCK_EX = fcntl.LOCK_EX
    except Exception:
        def flock(f, op): pass
        LOCK_EX = 0

STATES = ("active", "submitted", "evaluated", "completed", "abandoned")
EVALUATIONS = ("provisional", "confirmed", "rejected")
RESULTS = ("passed", "partial", "not_passed")
MAX_TEXT = 20_000
MAX_ARTIFACT_BYTES = 10 * 1024 * 1024
MIN_SCORE, PARTIAL_FLOOR, PASS_FLOOR = 0.0, 0.30, 0.60

# Outcome-based review seeding (bridges to review_scheduler.py's SM-2 queue).
SEED_DUE_IN = {"not_passed": 1.0, "partial": 2.0}
STRONG_PASS_BASE_DAYS = {"recognition": 4.0, "recall": 7.0, "explanation": 7.0,
                         "guided-execution": 14.0, "independent-execution": 14.0,
                         "transfer": 21.0, "delayed-retention": 30.0}


def _now() -> str:
    return utc_now()


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> tuple[str, int]:
    """Return the content digest and size for a bounded regular artifact."""
    try:
        if not path.is_file():
            raise LifecycleError(f"Artifact is not a regular file: {path}")
        size = path.stat().st_size
        if size > MAX_ARTIFACT_BYTES:
            raise LifecycleError(
                f"Artifact exceeds {MAX_ARTIFACT_BYTES} bytes: {path}"
            )
        digest = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest(), size
    except OSError as exc:
        raise LifecycleError(f"Cannot read artifact {path}: {exc}") from exc


class LifecycleError(SystemExit):
    """Raised for invalid lifecycle operations; message is user-facing."""


# ---------------------------------------------------------------- journal


def journal_path(ws: Path) -> Path:
    return ws / "ledger" / "journal.jsonl"


def append_event(ws: Path, etype: str, data: dict) -> dict:
    """Append one hash-chained event; rebuild the derived snapshot."""
    path = journal_path(ws)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = ws / "ledger" / ".journal.lock"
    with lock_path.open("a+", encoding="utf-8") as lk:
        flock(lk, LOCK_EX)
        prev_hash = ""
        seq = 0
        if path.exists():
            lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if lines:
                last = json.loads(lines[-1])
                prev_hash, seq = last["hash"], int(last["seq"])
            seq += 1
        event = {"seq": seq, "ts": _now(), "type": etype,
                 "data": json.loads(json.dumps(data, ensure_ascii=False)),
                 "prev_hash": prev_hash}
        event["hash"] = _sha256(f"{seq}|{event['ts']}|{etype}|"
                                f"{json.dumps(event['data'], sort_keys=True, ensure_ascii=False)}|{prev_hash}")
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        rebuild_state(ws)
        return event


def read_events(ws: Path) -> list[dict]:
    path = journal_path(ws)
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def verify_chain(ws: Path) -> dict:
    path = journal_path(ws)
    if not path.exists():
        return {"events": 0, "ok": True, "problems": []}
    problems = []
    events = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return {"events": 0, "ok": False, "problems": [f"journal read failed: {exc}"]}
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"line {lineno}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(event, dict):
            problems.append(f"line {lineno}: event is not an object")
            continue
        events.append(event)
    prev = ""
    for ev in events:
        try:
            expect = _sha256(f"{ev['seq']}|{ev['ts']}|{ev['type']}|"
                             f"{json.dumps(ev['data'], sort_keys=True, ensure_ascii=False)}|{ev['prev_hash']}")
            if ev["prev_hash"] != prev:
                problems.append(f"seq {ev['seq']}: broken prev_hash link")
            if ev["hash"] != expect:
                problems.append(f"seq {ev['seq']}: hash mismatch")
            prev = ev["hash"]
        except (KeyError, TypeError, ValueError) as exc:
            problems.append(f"event missing or invalid field: {exc}")
    return {"events": len(events), "ok": not problems, "problems": problems}


def rebuild_state(ws: Path) -> dict:
    """Derive current session state from the journal (single open session)."""
    sessions: dict[str, dict] = {}
    for ev in read_events(ws):
        t, d = ev["type"], ev["data"]
        sid = d.get("session_id")
        if t == "session_started":
            sessions[sid] = {"session_id": sid, "objective": d.get("objective"),
                             "topic_ids": d.get("topic_ids", []), "state": "active",
                             "started_at": ev["ts"], "attempts": [], "evaluations": {}}
        elif t == "attempt_submitted":
            s = sessions.get(sid)
            if s:
                s["state"] = "submitted"
                s["attempts"].append({"attempt_id": d["attempt_id"], "topic_id": d.get("topic_id"),
                                      "stage": d.get("stage"), "response_sha256": d["response_sha256"],
                                      "response_chars": d.get("response_chars", 0),
                                      "response_bytes": d.get("response_bytes", 0),
                                      "artifact_reference": d.get("artifact_reference"),
                                      "submitted_at": ev["ts"]})
        elif t == "evaluation_recorded":
            s = sessions.get(sid)
            if s:
                s["state"] = "evaluated"
                s["evaluations"][d["attempt_id"]] = {
                    "result": d["result"], "score": d.get("score"),
                    "confidence": d.get("confidence"), "stage": d.get("stage"),
                    "status": "provisional",
                    "notes": d.get("notes", ""), "evaluated_at": ev["ts"]}
        elif t == "evaluation_confirmed":
            s = sessions.get(sid)
            if s and d["attempt_id"] in s["evaluations"]:
                e = s["evaluations"][d["attempt_id"]]
                e["status"] = "confirmed"
                s["state"] = "evaluated"
        elif t == "evaluation_rejected":
            s = sessions.get(sid)
            if s and d["attempt_id"] in s["evaluations"]:
                s["evaluations"][d["attempt_id"]]["status"] = "rejected"
        elif t == "session_closed":
            s = sessions.get(sid)
            if s:
                s["state"] = d.get("final_state", "completed")
                s["closed_at"] = ev["ts"]
    snap = {"learner_id": None, "open_session": None, "sessions": sessions,
            "rebuilt_at": _now()}
    profile = ws / "profile" / "learner-profile.json"
    if profile.exists():
        try:
            snap["learner_id"] = load_json(profile).get("learner_id")
        except Exception:
            pass
    for s in sessions.values():
        if s["state"] in ("active", "submitted", "evaluated"):
            snap["open_session"] = s
            break
    atomic_write_json(ws / "ledger" / "state.json", snap, backup=False)
    return snap


def _open_session(ws: Path) -> dict:
    snap = load_json(ws / "ledger" / "state.json") if (ws / "ledger" / "state.json").exists() else rebuild_state(ws)
    if not snap.get("open_session"):
        raise LifecycleError("No open session. Start one with: session-lifecycle start ...")
    return snap["open_session"]


# ---------------------------------------------------------------- commands


def cmd_start(ws: Path, args) -> int:
    snap = load_json(ws / "ledger" / "state.json") if (ws / "ledger" / "state.json").exists() else rebuild_state(ws)
    if snap.get("open_session"):
        raise LifecycleError(f"Session {snap['open_session']['session_id']} is already open; close it first.")
    sid = f"{_now()[:10]}-ls-{uuid.uuid4().hex[:6]}"
    append_event(ws, "session_started",
                 {"session_id": sid, "objective": args.objective,
                  "topic_ids": args.topic or []})
    print(json.dumps({"session_id": sid, "state": "active"}, indent=2))
    return 0


def cmd_submit(ws: Path, args) -> int:
    s = _open_session(ws)
    if s["state"] != "active":
        raise LifecycleError(f"Session is '{s['state']}'; submissions need an active session.")
    if bool(args.text) == bool(args.artifact):
        raise LifecycleError("Provide exactly one of --text or --artifact.")
    if args.text is not None and len(args.text) > MAX_TEXT:
        raise LifecycleError(f"Response text exceeds {MAX_TEXT} characters.")
    artifact_reference = None
    if args.text is not None:
        response_sha256 = _sha256(args.text)
        response_chars = len(args.text)
        response_bytes = len(args.text.encode("utf-8"))
    else:
        artifact_reference = str(Path(args.artifact).expanduser())
        response_sha256, response_bytes = _sha256_file(Path(artifact_reference))
        response_chars = 0
    attempt_id = f"att-{uuid.uuid4().hex[:10]}"
    append_event(ws, "attempt_submitted", {
        "session_id": s["session_id"], "attempt_id": attempt_id,
        "topic_id": args.topic_id, "stage": args.stage,
        "response_sha256": response_sha256,
        "response_chars": response_chars,
        "response_bytes": response_bytes,
        "artifact_reference": artifact_reference})
    print(json.dumps({"attempt_id": attempt_id, "response_sha256": response_sha256}, indent=2))
    return 0


def cmd_evaluate(ws: Path, args) -> int:
    s = _open_session(ws)
    if s["state"] not in ("submitted", "evaluated"):
        raise LifecycleError(f"Session is '{s['state']}'; evaluations follow a submission.")
    attempt = next((a for a in s["attempts"] if a["attempt_id"] == args.attempt_id), None)
    if attempt is None:
        raise LifecycleError(f"Unknown attempt in this session: {args.attempt_id}")
    if args.attempt_id in s["evaluations"]:
        raise LifecycleError(f"Attempt already has an evaluation: {args.attempt_id}")
    if not MIN_SCORE <= args.score <= 1.0:
        raise LifecycleError("--score must be within [0.0, 1.0].")
    result = ("passed" if args.score >= PASS_FLOOR
              else "partial" if args.score >= PARTIAL_FLOOR else "not_passed")
    append_event(ws, "evaluation_recorded", {
        "session_id": s["session_id"], "attempt_id": args.attempt_id,
        "result": result, "score": round(args.score, 4),
        "confidence": args.confidence, "stage": args.stage or attempt["stage"],
        "notes": args.notes or ""})
    print(json.dumps({"attempt_id": args.attempt_id, "result": result,
                      "status": "provisional",
                      "note": "PROPOSAL ONLY — user must confirm before it counts as capability evidence."}, indent=2))
    return 0


def cmd_confirm(ws: Path, args) -> int:
    s = _open_session(ws)
    ev = s["evaluations"].get(args.attempt_id)
    if not ev:
        raise LifecycleError(f"No evaluation for attempt {args.attempt_id}.")
    if ev["status"] != "provisional":
        raise LifecycleError(f"Evaluation already '{ev['status']}'.")
    append_event(ws, "evaluation_confirmed",
                 {"session_id": s["session_id"], "attempt_id": args.attempt_id,
                  "confirmed_by": "user"})
    # Confirmed evidence flows into progress.json (the governed capability record).
    att = next((a for a in s["attempts"] if a["attempt_id"] == args.attempt_id), {})
    topic_id = att.get("topic_id") or args.topic_id
    stage = args.stage or ev.get("stage") or att.get("stage")
    if topic_id and stage:
        prog_path = ws / "progress" / "progress.json"
        p = load_json(prog_path)
        eid = f"ev-{uuid.uuid4().hex[:12]}"
        p.setdefault("evidence", []).append({
            "id": eid, "topic_id": topic_id, "stage": stage,
            "created_at": _now(), "result": "pass" if ev["result"] == "passed" else ev["result"],
            "score": ev.get("score"), "confidence": ev.get("confidence"),
            "support_used": [], "artifact_path": att.get("artifact_reference"),
            "notes": f"confirmed from {args.attempt_id} ({s['session_id']})",
            "confirmed": True})
        topics = p.setdefault("topics", {})
        topic = topics.setdefault(topic_id, {
            "status": "not-started", "highest_evidence_stage": "none",
            "evidence_ids": [], "confidence": None, "last_practiced_at": None,
            "next_review_at": None, "review_required": False,
            "active_misconception_ids": [], "notes": ""})
        topic.setdefault("evidence_ids", []).append(eid)
        topic["last_practiced_at"] = _now()
        if ev.get("confidence") is not None:
            topic["confidence"] = ev["confidence"]
        rank = ("none recognition recall explanation guided-execution "
                "independent-execution transfer delayed-retention").split()
        if (ev["result"] == "passed" and stage in rank
                and rank.index(stage) > rank.index(topic["highest_evidence_stage"])):
            topic["highest_evidence_stage"] = stage
        if topic.get("status") == "not-started":
            topic["status"] = "in-progress"
        p["updated_at"] = _now()
        atomic_write_json(prog_path, p)
    # Seed a spaced-review item based on outcome (SM-2 queue stays authoritative).
    seed_due = SEED_DUE_IN.get(ev["result"])
    if not seed_due and ev["result"] == "passed" and stage in STRONG_PASS_BASE_DAYS:
        conf = ev.get("confidence") or 0.0
        base = STRONG_PASS_BASE_DAYS[stage]
        seed_due = min(90.0, base * (2.0 if conf >= 0.80 else 1.0)) if (
            ev.get("score") or 0) >= 0.90 and conf >= 0.80 else base
    seeded = None
    if seed_due and topic_id:
        try:
            import subprocess, sys
            r = subprocess.run([sys.executable, str(Path(__file__).parent / "review_scheduler.py"),
                                "--workspace", str(ws), "add", "--topic-id", topic_id,
                                "--cue", f"Review after {s['session_id']} ({stage or 'practice'})",
                                "--due-in", str(seed_due)], check=False,
                               capture_output=True, text=True)
            seeded = f"{seed_due:g}d" if r.returncode == 0 else None
        except Exception:
            seeded = None
    print(json.dumps({"attempt_id": args.attempt_id, "status": "confirmed",
                      "evidence_written_to_progress": bool(topic_id and stage),
                      "review_seeded": seeded}, indent=2))
    return 0


def cmd_reject(ws: Path, args) -> int:
    s = _open_session(ws)
    ev = s["evaluations"].get(args.attempt_id)
    if not ev:
        raise LifecycleError(f"No evaluation for attempt {args.attempt_id}.")
    if ev["status"] != "provisional":
        raise LifecycleError(f"Evaluation already '{ev['status']}'.")
    append_event(ws, "evaluation_rejected",
                 {"session_id": s["session_id"], "attempt_id": args.attempt_id,
                  "reason": args.reason or ""})
    print(json.dumps({"attempt_id": args.attempt_id, "status": "rejected"}, indent=2))
    return 0


def _close(ws: Path, final_state: str, note: str | None) -> int:
    s = _open_session(ws)
    if final_state == "completed" and not s["attempts"]:
        raise LifecycleError("Cannot complete a session without a submitted attempt; use abandon.")
    unconfirmed = [aid for aid, e in s["evaluations"].items() if e["status"] == "provisional"]
    append_event(ws, "session_closed",
                 {"session_id": s["session_id"], "final_state": final_state,
                  "unconfirmed_left": len(unconfirmed), "note": note or ""})
    print(json.dumps({"session_id": s["session_id"], "state": final_state,
                      "provisional_evaluations_discarded": len(unconfirmed)}, indent=2))
    return 0


def cmd_complete(ws: Path, args) -> int:
    return _close(ws, "completed", getattr(args, "note", None))


def cmd_abandon(ws: Path, args) -> int:
    return _close(ws, "abandoned", getattr(args, "reason", None))


def cmd_status(ws: Path, args) -> int:
    path = ws / "ledger" / "state.json"
    snap = load_json(path) if path.exists() else rebuild_state(ws)
    print(json.dumps(snap.get("open_session") or {"open_session": None}, indent=2))
    return 0


def cmd_verify(ws: Path, args) -> int:
    report = verify_chain(ws)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("start"); p.add_argument("--objective", required=True)
    p.add_argument("--topic", action="append")
    p = sub.add_parser("submit"); p.add_argument("--topic-id", required=True)
    p.add_argument("--stage", default="recall",
                   choices="recognition recall explanation guided-execution independent-execution transfer delayed-retention".split())
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--text"); g.add_argument("--artifact")

    p = sub.add_parser("evaluate"); p.add_argument("--attempt-id", required=True)
    p.add_argument("--score", type=float, required=True)
    p.add_argument("--confidence", type=float)
    p.add_argument("--stage", default=None,
                   choices="recognition recall explanation guided-execution independent-execution transfer delayed-retention".split())
    p.add_argument("--notes")

    p = sub.add_parser("confirm"); p.add_argument("--attempt-id", required=True)
    p.add_argument("--topic-id"); p.add_argument("--stage",
                   choices="recognition recall explanation guided-execution independent-execution transfer delayed-retention".split())
    p = sub.add_parser("reject"); p.add_argument("--attempt-id", required=True)
    p.add_argument("--reason")
    sub.add_parser("complete").add_argument("--note")
    sub.add_parser("abandon").add_argument("--reason")
    sub.add_parser("status")
    sub.add_parser("verify")

    args = parser.parse_args()
    confidence = getattr(args, "confidence", None)
    if confidence is not None and not 0.0 <= confidence <= 1.0:
        raise LifecycleError("--confidence must be within [0.0, 1.0].")
    ws = require_workspace(args.workspace)
    handler = globals()[f"cmd_{args.command}"]
    return handler(ws, args)


if __name__ == "__main__":
    raise SystemExit(main())
