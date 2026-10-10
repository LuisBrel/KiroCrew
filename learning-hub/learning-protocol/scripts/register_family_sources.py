#!/usr/bin/env python3
"""Owner-only additive family initialization; dry-run by default, never tutor-exposed."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from family_courses import FAMILY_IDS


def build_plan(protocol_root: Path, state_root: Path, learner_id: str) -> dict:
    import re
    root = Path(protocol_root).resolve(strict=True)
    if root != Path(__file__).resolve().parents[1]:
        raise ValueError("Use the owning canonical Learning Protocol checkout")
    state = Path(state_root).expanduser().absolute()
    expected = root / "output/learner-workspaces/learning-hub"
    if state.resolve() != expected or state != expected:
        raise ValueError("State root must be the canonical Learning Hub state root")
    if not isinstance(learner_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", learner_id):
        raise ValueError("Invalid learner identity")
    sources=[]
    for cid in FAMILY_IDS:
        guide=root/f"knowledge/learning-hub/programs/{cid}/guide.md"
        if guide.is_symlink() or not guide.is_file() or guide.resolve()!=guide or guide.stat().st_size > 2*1024*1024:
            raise ValueError("Family guide is missing or redirects outside its source")
        sources.append({"course_id":cid,"source_id":"family-guide","path":str(guide),
                        "sha256":hashlib.sha256(guide.read_bytes()).hexdigest(),
                        "scope":"authored-unverified"})
    return {"state_root":str(state),"learner_id":learner_id,"sources":sources,
            "existing_courses_modified":False,"mastery_awarded":False}


def apply_plan(plan: dict, hub) -> list:
    # Preflight BOTH source identities and existing learner ownership before any write.
    for item in plan["sources"]:
        if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest()!=item["sha256"]:
            raise ValueError("Guide changed since planning")
        try:
            old=hub.resume(item["course_id"])
        except ValueError as exc:
            if str(exc)!="Course is not initialized": raise
        else:
            owner=old.get("progress",{}).get("learner_id")
            if owner and owner!=plan["learner_id"]: raise ValueError("Learner identity mismatch")
    results=[]
    for item in plan["sources"]:
        hub.initialize(item["course_id"],plan["learner_id"])
        results.append(hub.register_source(item["course_id"],item["source_id"],item["path"],scope=item["scope"],expected_sha256=item["sha256"]))
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-root",type=Path,required=True)
    parser.add_argument("--learner-id",required=True)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    plan=build_plan(Path(__file__).resolve().parents[1],args.state_root,args.learner_id)
    if args.apply:
        from learning_hub import LearningHub
        plan["results"]=apply_plan(plan,LearningHub(args.state_root))
    plan["applied"]=args.apply
    print(json.dumps(plan,indent=2))


if __name__=="__main__": main()
