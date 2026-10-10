"""Validate and merge authored curriculum families without touching learner state."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

FAMILY_IDS = ("interdisciplinary-knowledge", "communication-business")
_PATH = Path(__file__).resolve().parents[1] / "knowledge/learning-hub/curriculum-families.v1.json"
_ID = re.compile(r"[a-z0-9][a-z0-9.-]{0,127}\Z")


def merge_catalog(base: object, family_path: Path = _PATH) -> dict:
    if not isinstance(base, dict) or not isinstance(base.get("courses"), list):
        raise ValueError("Invalid base curriculum catalog")
    path = Path(family_path)
    if path.absolute().resolve() != path.absolute() or not path.is_file() or path.stat().st_size > 512000:
        raise ValueError("Family catalog is not a bounded regular file")
    with path.open("rb") as stream:
        raw = stream.read(512001)
    if len(raw) > 512000:
        raise ValueError("Family catalog exceeds its read bound")
    extra = json.loads(raw)
    if not isinstance(extra, dict) or extra.get("schema_version") != "1.0":
        raise ValueError("Unknown family catalog schema")
    courses = extra.get("courses")
    if (not isinstance(courses, list) or len(courses) != 2
            or any(not isinstance(c, dict) or not isinstance(c.get("id"), str) for c in courses)
            or {c["id"] for c in courses} != set(FAMILY_IDS)):
        raise ValueError("Expected exactly the two approved curriculum families")
    result = copy.deepcopy(base)
    seen = set()
    for course in result["courses"] + courses:
        if not isinstance(course, dict) or not isinstance(course.get("id"), str):
            raise ValueError("Invalid course record")
        cid = course["id"]
        if cid in seen:
            raise ValueError("Duplicate course identity")
        seen.add(cid)
        if cid not in FAMILY_IDS: continue
        if course.get("source_folder") != f"knowledge/learning-hub/programs/{cid}":
            raise ValueError("Family source folder is outside its canonical course")
        if course.get("content_status") != "authored-starter-requires-review":
            raise ValueError("Family must retain its unreviewed content status")
        policy = course.get("review_policy")
        if not isinstance(policy, dict) or policy.get("automatic_scheduling") is not False:
            raise ValueError("Family cannot enable automatic scheduling")
        topics = course.get("topics")
        if not isinstance(topics, list) or not 1 <= len(topics) <= 128:
            raise ValueError("Family requires a bounded nonempty topic list")
        known = set()
        for topic in topics:
            if not isinstance(topic, dict): raise ValueError("Invalid family topic")
            tid = topic.get("id")
            if not isinstance(tid, str) or not _ID.fullmatch(tid) or not tid.startswith(cid+'.') or tid in known:
                raise ValueError("Topic identity is duplicate or outside its course")
            if not isinstance(topic.get("title"), str) or not topic["title"].strip():
                raise ValueError("Topic title missing")
            prereqs = topic.get("prerequisites", [])
            if not isinstance(prereqs, list) or any(not isinstance(p, str) or p not in known for p in prereqs):
                raise ValueError("Topic prerequisites must precede the topic")
            known.add(tid)
        starters = course.get("starter_artifacts", [])
        if not isinstance(starters, list) or not 1 <= len(starters) <= 16:
            raise ValueError("Family requires bounded starter practice")
        for artifact in starters:
            if (not isinstance(artifact, dict) or set(artifact) != {"template", "title", "spec"}
                    or artifact["template"] != "retrieval"):
                raise ValueError("Family starters must be data-only retrieval artifacts")
            spec = artifact["spec"]
            if (not isinstance(spec, dict) or set(spec) != {"topic_id", "question", "answer", "explanation"}
                    or not isinstance(spec["topic_id"], str) or spec["topic_id"] not in known):
                raise ValueError("Starter topic does not belong to family")
            for value in [artifact["title"], spec["question"], spec["answer"], spec["explanation"]]:
                if not isinstance(value, str) or not value.strip() or len(value) > 5000:
                    raise ValueError("Starter text is missing or oversized")
        if course.get("mastery_automatic") is not False:
            raise ValueError("Family cannot award automatic mastery")
    result["courses"].extend(copy.deepcopy(courses))
    return result


def merged_course_ids(base) -> tuple[str, ...]:
    """Course ids in the merged catalog the adapter loads; refuses an empty result.

    A caller that hard-codes a subset of courses silently skips the authored
    families -- an owner backup then reported success while covering no state for
    them, and the media-job entry point refused their video work outright. Derive
    the set through this helper instead of listing ids anywhere.
    """
    merged = merge_catalog(base)
    ids = tuple(entry["id"] for entry in merged.get("courses", [])
                if isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"])
    if not ids:
        raise ValueError("The merged curriculum catalog lists no courses")
    return ids
