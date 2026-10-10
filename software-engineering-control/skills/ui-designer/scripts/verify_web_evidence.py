#!/usr/bin/env python3
"""Validate retained web-UI evidence. Does not certify accessibility or run a browser."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path, PurePosixPath

CHECKS = frozenset({"purpose-states-tokens", "keyboard-focus", "responsive-text",
                    "loading-error-recovery", "accessibility-audit", "visual-review",
                    "behavior-regression", "performance-budget"})
STATUSES = frozenset({"PASS", "FAIL", "NOT_RUN", "UNKNOWN", "N/A"})
_SHA = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z")


def check_packet(packet: object, evidence_root: Path) -> dict:
    root = Path(evidence_root).resolve(strict=True)
    if not root.is_dir(): raise ValueError("Evidence root must be a directory")
    if not isinstance(packet, dict) or set(packet) != {"schema", "candidate_sha", "reviewer", "implementers", "checks"}:
        raise ValueError("Invalid evidence packet fields")
    if packet["schema"] != "web-ui-evidence.v1": raise ValueError("Unknown evidence schema")
    if not isinstance(packet["candidate_sha"], str) or not _SHA.fullmatch(packet["candidate_sha"]):
        raise ValueError("Invalid candidate digest")
    reviewer = packet["reviewer"]
    authors = packet["implementers"]
    if (not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer)>128
            or reviewer != reviewer.strip() or any(unicodedata.category(c).startswith("C") for c in reviewer)):
        raise ValueError("Reviewer is required")
    if not isinstance(authors,list) or not 1 <= len(authors) <= 64 or any(not isinstance(a,str) or not a.strip() or len(a)>128 or a!=a.strip() or any(unicodedata.category(c).startswith("C") for c in a) for a in authors):
        raise ValueError("Implementation authors are required")
    if len(set(authors)) != len(authors): raise ValueError("Duplicate implementation author")
    if reviewer in authors: raise ValueError("Sole reviewer cannot be an implementation author")
    rows = packet["checks"]
    if not isinstance(rows,list) or len(rows)!=len(CHECKS):raise ValueError("Provide each required check exactly once")
    seen=set();blockers=[];verified=[];unique_files={};total_bytes=0
    for item in rows:
        if not isinstance(item,dict) or set(item)!={"id","status","candidate_sha","rationale","artifacts"}:
            raise ValueError("Invalid check fields")
        key=item["id"];status=item["status"]
        if not isinstance(key,str) or key not in CHECKS or key in seen:raise ValueError("Unknown or duplicate check")
        seen.add(key)
        if not isinstance(status,str) or status not in STATUSES:raise ValueError("Invalid check status")
        if not isinstance(item["rationale"],str) or not item["rationale"].strip() or len(item["rationale"])>4000:
            raise ValueError("A bounded rationale is required")
        if item["candidate_sha"]!=packet["candidate_sha"]:blockers.append(key+":stale-candidate")
        artifacts=item["artifacts"]
        if not isinstance(artifacts,list) or len(artifacts)>24:raise ValueError("Invalid artifact list")
        if status=="PASS" and not artifacts:blockers.append(key+":missing-artifact")
        if status not in {"PASS","N/A"}:blockers.append(key+":"+status.lower())
        if status=="N/A":blockers.append(key+":requires-applicability-review")
        for artifact in artifacts:
            if not isinstance(artifact,dict) or set(artifact)!={"path","sha256"}:raise ValueError("Invalid artifact")
            raw=artifact["path"]
            if not isinstance(raw,str) or not raw or len(raw)>300 or "\\" in raw or any(unicodedata.category(c).startswith("C") for c in raw):
                raise ValueError("Invalid artifact path")
            rel=PurePosixPath(raw)
            if rel.is_absolute() or ".." in rel.parts or ":" in raw or any(p in {"", "."} for p in raw.split("/")):
                raise ValueError("Artifact path escapes evidence root")
            path=root.joinpath(*rel.parts)
            if path.resolve()!=path or not path.resolve().is_relative_to(root) or not path.is_file() or path.stat().st_size>20*1024*1024:
                raise ValueError("Artifact must be a bounded non-symlink file inside evidence root")
            expected = artifact["sha256"]
            if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected):
                raise ValueError("Artifact requires a SHA-256 digest")
            if raw not in unique_files:
                total_bytes += path.stat().st_size
                if total_bytes > 64*1024*1024 or len(unique_files) >= 64:
                    raise ValueError("Evidence artifacts exceed the verification budget")
                with path.open("rb") as stream:
                    retained = stream.read(20*1024*1024 + 1)
                if len(retained) > 20*1024*1024:
                    raise ValueError("Artifact grew beyond its verification bound")
                unique_files[raw] = hashlib.sha256(retained).hexdigest()
            digest=unique_files[raw]
            if digest!=artifact["sha256"]:blockers.append(key+":artifact-hash-mismatch")
            else:verified.append(raw)
    return {"status":"blocked" if blockers else "ready-for-independent-host-review",
            "blockers":blockers,"verified_artifacts":sorted(set(verified)),
            "candidate_sha":packet["candidate_sha"],"execution_authorized":False,
            "reviewer_identity_authenticated":False,"accessibility_certified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",type=Path,required=True);p.add_argument("--root",type=Path,required=True)
    a=p.parse_args()
    if a.evidence.is_symlink() or not a.evidence.is_file() or a.evidence.stat().st_size>512000:
        print(json.dumps({"status":"invalid","error":"Evidence packet must be a bounded regular file"}));return 2
    try:
        with a.evidence.open("rb") as stream:
            raw = stream.read(512001)
        if len(raw) > 512000: raise ValueError("Evidence packet exceeds read bound")
        result=check_packet(json.loads(raw),a.root)
    except (ValueError,OSError) as exc:
        print(json.dumps({"status":"invalid","error":str(exc)}));return 2
    print(json.dumps(result,indent=2));return 1 if result["blockers"] else 0

if __name__=="__main__":raise SystemExit(main())
