#!/usr/bin/env python3
"""Course-isolated Learning Protocol adapter; not an OS sandbox for unrestricted tutors.

Administrative source registration is deliberately absent from the tutor CLI.
All learner records live in the supplied runtime root, never in the catalog.
"""
from __future__ import annotations
import argparse
import hashlib
import math
import re
import zipfile
import xml.etree.ElementTree as ET
import json
import os
from pathlib import Path
import uuid
from datetime import datetime, timedelta, timezone
from state_store import StateStore, StateStoreError, bounded_path, digest_json, read_json, utc_now, require_safe_id
from tutor_handoff import STAGES, RESULTS

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "knowledge/learning-hub/catalog.json"
MAX_TEXT = 20000


def text(value, name, maximum=MAX_TEXT):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{name} must be nonempty text of at most {maximum} characters")
    return value


class LearningHub:
    def __init__(self, root: str | Path):
        self.root = Path(root).expanduser().resolve()
        from family_courses import merge_catalog
        catalog = merge_catalog(read_json(CATALOG))
        self.courses = {c["id"]: c for c in catalog["courses"]}
        for path in sorted((ROOT.parent / "setup").glob("unit0-*.json")):
            foundation = read_json(path)
            course_id = foundation.get("course_id") or ("math-analysis" if path.name == "unit0-math-foundations.json" else None)
            course = self.courses.get(course_id)
            if course is None:
                continue
            topics = course.setdefault("topics", [])
            seen = set()
            for topic in topics:
                tid = topic.get("id") if isinstance(topic, dict) else None
                if isinstance(tid, str) and tid.strip():
                    topic["id"] = tid.strip()
                    seen.add(topic["id"])
            for topic in foundation.get("topics", []):
                tid = topic.get("id") if isinstance(topic, dict) else None
                if isinstance(tid, str) and tid.strip():
                    tid = tid.strip()
                    if tid not in seen:
                        topics.append({**topic, "id": tid} if topic["id"] != tid else topic)
                        seen.add(tid)

    def catalog(self):
        return {"courses": list(self.courses.values()), "degree": read_json(ROOT / "knowledge/learning-hub/degree.json"),
                "policy": read_json(CATALOG)["policy"]}

    def _course(self, course_id):
        if course_id not in self.courses:
            raise ValueError("Unknown course_id")
        return self.courses[course_id]

    def _topic(self, course_id, topic_id):
        if topic_id not in {x["id"] for x in self._course(course_id)["topics"]}:
            raise ValueError("Topic does not belong to course")
        return topic_id

    def _store(self, course_id, create=False):
        self._course(course_id)
        directory = self.root / course_id
        # No course directory or state subdirectory may redirect into another course.
        if directory.is_symlink():
            raise ValueError("Symlinked course workspace is forbidden")
        bounded_path(self.root, directory)
        if create:
            directory.mkdir(parents=True, exist_ok=True)
        if not directory.is_dir():
            raise ValueError("Course is not initialized")
        for base, dirs, files in os.walk(directory):
            if any((Path(base) / name).is_symlink() for name in dirs + files):
                raise ValueError("Symlinks in course state are forbidden")
        return StateStore(directory)

    def initialize(self, course_id, learner_id):
        require_safe_id(learner_id, "learner_id")
        store = self._store(course_id, create=True)
        with store.lock():
            current = store.ensure_current_locked()
            progress = store.get_object(current["objects"]["progress"])
            if progress.get("learner_id"):
                if progress["learner_id"] != learner_id:
                    raise ValueError("Learner identity mismatch")
                # Owner initialization also admits newly authored catalog topics.
                # Keep all prior records, focus and assessment evidence unchanged.
                topics = self._course(course_id)["topics"]
                added = [t["id"] for t in topics if t["id"] not in progress["topics"]]
                for topic_id in added:
                    progress["topics"][topic_id] = {"status": "not-started", "confidence": None, "evidence_ids": []}
                roadmap = store.get_object(current["objects"]["roadmap"])
                sequence = [t["id"] for t in topics]
                sequence += [tid for tid in roadmap.get("sequence", []) if tid not in sequence]
                if added or sequence != roadmap.get("sequence"):
                    roadmap["sequence"] = sequence
                    store.commit_locked({"progress": progress, "roadmap": roadmap}, expected_revision=current["revision"])
                    return {"status": "catalog-synchronized", "course_id": course_id, "added_topics": added}
                return {"status": "already-initialized", "course_id": course_id}
            topics = self._course(course_id)["topics"]
            if not topics:
                # An empty topic list used to raise IndexError, which is none of the
                # types the app maps to a client error, so a malformed course read as
                # "Learning record unavailable" (503) instead of naming the course.
                raise ValueError(f"Course {course_id} has no authored topics; refusing to initialize it")
            progress.update({"learner_id": learner_id, "course_id": course_id, "active_topic_id": topics[0]["id"],
                "topics": {t["id"]: {"status": "not-started", "confidence": None, "evidence_ids": []} for t in topics},
                "sessions": [], "attempts": [], "exact_next_action": "Complete a short placement check; confirm your starting point."})
            store.commit_locked({"progress": progress, "roadmap": {"course_id": course_id, "sequence": [t["id"] for t in topics]},
                "curriculum": {"course_id": course_id, "sources": {}}}, expected_revision=current["revision"])
        return {"status": "initialized", "course_id": course_id}

    def resume(self, course_id):
        current, data = self._store(course_id).read_snapshot()
        # The tutor-facing projection names each source by its file name and must not
        # carry the owner's absolute directory layout: this payload reaches a model
        # provider, while read_course_source deliberately reads by identifier only.
        # ``path`` keeps the same file name for clients that derive a label from it.
        curriculum = data.get("curriculum")
        if isinstance(curriculum, dict) and isinstance(curriculum.get("sources"), dict):
            def named(entry):
                if isinstance(entry, dict) and isinstance(entry.get("path"), str) and entry["path"]:
                    label = Path(entry["path"]).name
                    return {**entry, "name": label, "path": label}
                return entry
            data = {**data, "curriculum": {**curriculum,
                    "sources": {sid: named(entry) for sid, entry in curriculum["sources"].items()}}}
        progress = data.get("progress")
        if isinstance(progress, dict) and isinstance(progress.get("attempts"), list):
            data = {**data, "progress": {**progress, "attempts": [
                {**a, "course_id": course_id} if isinstance(a, dict) and a.get("course_id") is None else a
                for a in progress["attempts"]]}}
        return {"course_id": course_id, "revision": current["revision"], "course": self._course(course_id), **data,
                "policy": {"global_graph": False, "global_memory": False, "assessment_requires_confirmation": True,
                           "mastery_automatic": False}}

    def _change(self, course_id, action):
        store = self._store(course_id)
        with store.lock():
            current = store.ensure_current_locked()
            data = {k: store.get_object(v) for k, v in current["objects"].items()}
            result = action(data)
            if any(len(json.dumps(value).encode("utf-8")) > 1900000 for value in data.values()):
                raise ValueError("Course state reached its bounded record capacity; archive through an owner-reviewed migration")
            unchanged = all(
                digest_json(value) == current["objects"][domain]
                for domain, value in data.items()
            )
            if unchanged:
                return {**result, "revision": current["revision"]}
            updated = store.commit_locked(data, expected_revision=current["revision"], metadata={"adapter": "learning-hub"})
            return {**result, "revision": updated["revision"]}

    def start_session(self, course_id, topic_id, title, *, carry_context=True, guide_location=None):
        self._topic(course_id, topic_id); text(title, "title", 200)
        if type(carry_context) is not bool:
            raise ValueError("carry_context must be a boolean")
        if guide_location is not None:
            self._check_guide_location(guide_location)
        def apply(data):
            session = {"id": "session-" + uuid.uuid4().hex, "topic_id": topic_id, "title": title, "started_at": utc_now(), "checkpoints": []}
            if not carry_context:
                session["carry_context"] = False
            if guide_location is not None:
                session["guide_location"] = guide_location
            data["progress"]["sessions"].append(session)
            data["progress"]["active_topic_id"] = topic_id
            return {"session": session}
        return self._change(course_id, apply)

    @staticmethod
    def _check_guide_location(guide_location):
        if not isinstance(guide_location, dict) or set(guide_location) != {"unit", "section"}:
            raise ValueError("Invalid guide location")
        require_safe_id(guide_location["unit"], "unit")
        if guide_location["section"] is not None:
            require_safe_id(guide_location["section"], "section")

    @staticmethod
    def _session(data, session_id):
        for s in data["progress"]["sessions"]:
            if s["id"] == session_id:
                return s
        raise ValueError("Session does not belong to course")

    def bind_session(self, course_id, session_id, slot_key, agent, *, guide_location=None):
        """Owner-only native chat binding, never exposed to tutor dispatch."""
        text(slot_key, "slot_key", 200); require_safe_id(agent, "agent")
        if guide_location is not None:
            self._check_guide_location(guide_location)
        def apply(data):
            session = self._session(data, session_id)
            if session.get("slot_key") and (session["slot_key"] != slot_key or session.get("agent") != agent):
                raise ValueError("Session already bound to another native chat")
            session.update({"slot_key": slot_key, "agent": agent})
            if guide_location is not None:
                session.setdefault("guide_location", guide_location)
            return {"session": session}
        return self._change(course_id, apply)

    def rename_tutor_session(self, course_id, session_id, title):
        """Rename one bound conversation in the owner-facing Learning Hub."""
        text(title, "title", 80)
        def apply(data):
            session = self._session(data, session_id)
            if not session.get("slot_key") or session.get("archived_at"):
                raise ValueError("This session has no tutor conversation")
            session.update({"title": title, "tutor_title_edited": True})
            return {"session": session}
        return self._change(course_id, apply)

    def archive_tutor_session(self, course_id, session_id):
        """Archive one conversation in the owner-facing Learning Hub."""
        def apply(data):
            session = self._session(data, session_id)
            if session.get("archived_at"):
                return {"status": "already-archived", "session": session}
            session["archived_at"] = utc_now()
            return {"status": "archived", "session": session}
        return self._change(course_id, apply)

    def checkpoint(self, course_id, session_id, exact_next_action, notes=""):
        text(exact_next_action, "exact_next_action", 2000)
        if not isinstance(notes, str) or len(notes) > MAX_TEXT:
            raise ValueError("notes exceed size limit")
        def apply(data):
            session = self._session(data, session_id)
            checkpoint = {"created_at": utc_now(), "exact_next_action": exact_next_action, "notes": notes,
                          "provenance": "tutor-checkpoint-not-assessment"}
            session["checkpoints"].append(checkpoint)
            data["progress"]["exact_next_action"] = exact_next_action
            return {"checkpoint": checkpoint}
        return self._change(course_id, apply)

    def close_session(self, course_id, session_id, exact_next_action, notes=""):
        text(exact_next_action, "exact_next_action", 2000)
        if not isinstance(notes, str) or len(notes) > MAX_TEXT: raise ValueError("notes exceed size limit")
        def apply(data):
            session = self._session(data, session_id)
            if session.get("ended_at"): return {"status": "already-closed", "session": session}
            session["ended_at"] = utc_now()
            session["checkpoints"].append({"created_at": utc_now(), "exact_next_action": exact_next_action,
                "notes": notes, "provenance": "tutor-checkpoint-not-assessment"})
            data["progress"]["exact_next_action"] = exact_next_action
            return {"status": "closed", "session": session}
        return self._change(course_id, apply)

    def select_topic(self, course_id, topic_id, exact_next_action):
        """Owner-selected focus. Does not advance assessed progress."""
        self._topic(course_id, topic_id); text(exact_next_action, "exact_next_action", 2000)
        def apply(data):
            data["progress"]["active_topic_id"] = topic_id
            data["progress"]["exact_next_action"] = exact_next_action
            return {"status": "focus-selected", "topic_id": topic_id}
        return self._change(course_id, apply)

    def resolve_review(self, course_id, record_id, attempt_id, kind="review"):
        """Owner-only resolution supported by a confirmed independent successful retry."""
        if kind not in {"review", "focus"}: raise ValueError("Unknown review kind")
        def apply(data):
            domain = "reviews" if kind == "review" else "misconceptions"
            record = next((r for r in data[domain]["items"] if r["id"] == record_id), None)
            attempt = next((a for a in data["progress"]["attempts"] if a["id"] == attempt_id), None)
            if record is None or attempt is None: raise ValueError("Review or attempt does not belong to course")
            # An accepted external proposal can add a review without an originating
            # attempt; the bare next() then exhausted and escaped as StopIteration,
            # which the app reports as an unavailable record (503) rather than naming
            # what is missing.
            origin = record.get("attempt_id")
            if not origin:
                raise ValueError("Resolution requires a review record that names its originating attempt")
            attempts = data["progress"]["attempts"]
            def position(attempt_identifier):
                for index, candidate in enumerate(attempts):
                    if candidate["id"] == attempt_identifier: return index
                raise ValueError("The review's originating attempt is no longer recorded")
            if (attempt["topic_id"] != record["topic_id"] or not attempt["confirmed"] or attempt["result"] != "pass"
                    or attempt["support_used"] or attempt["stage"] not in {"independent-execution", "transfer", "delayed-retention"}
                    or position(attempt_id) <= position(origin)):
                raise ValueError("Resolution requires a new confirmed independent successful retry on the same topic")
            record.update({"status": "completed" if kind == "review" else "resolved", "resolved_at": utc_now(),
                           "resolution_attempt_id": attempt_id, "mastery_certified": False})
            return {"status": record["status"], "record": record}
        return self._change(course_id, apply)

    def record_attempt(self, course_id, session_id, topic_id, learner_output, result, support_used,
                       confidence=None, feedback="", review_days=None, stage="independent-execution", difficulty="unrated"):
        self._topic(course_id, topic_id); text(learner_output, "learner_output")
        if result not in RESULTS or stage not in STAGES or difficulty not in {"easy", "medium", "difficult", "unrated"}:
            raise ValueError("Invalid assessment stage/result/difficulty")
        if not isinstance(support_used, list) or len(support_used) > 30:
            raise ValueError("support_used must be a bounded list")
        for support in support_used: text(support, "support", 500)
        if confidence is not None and (type(confidence) is not int or not 1 <= confidence <= 5):
            raise ValueError("confidence must be 1..5 or null")
        if review_days is not None and (type(review_days) is not int or not 0 <= review_days <= 365):
            raise ValueError("review_days must be 0..365 or null")
        if not isinstance(feedback, str) or len(feedback) > MAX_TEXT:
            raise ValueError("feedback exceeds size limit")
        def apply(data):
            self._session(data, session_id)
            attempt = {"id": "attempt-" + uuid.uuid4().hex, "course_id": course_id, "session_id": session_id, "topic_id": topic_id,
                "learner_output": learner_output, "result": result, "support_used": support_used,
                "submission_modality": "text", "audio_evidence_verified": False,
                "confidence": confidence, "feedback": feedback, "review_days": review_days,
                "stage": stage, "difficulty": difficulty, "confirmed": False, "created_at": utc_now()}
            data["progress"]["attempts"].append(attempt)
            return {"status": "stored-as-proposal", "attempt": attempt}
        return self._change(course_id, apply)

    def confirm_attempt(self, course_id, attempt_id):
        """Learner-controlled operation; do not expose as a model-callable tool."""
        def apply(data):
            p = data["progress"]
            attempt = next((a for a in p["attempts"] if a["id"] == attempt_id), None)
            if attempt is None: raise ValueError("Attempt does not belong to course")
            if attempt["confirmed"]: return {"status": "already-confirmed", "attempt": attempt}
            attempt["confirmed"] = True; attempt["confirmed_at"] = utc_now()
            independent = not attempt["support_used"] and attempt["stage"] in {"independent-execution", "transfer", "delayed-retention"}
            evidence = {**attempt, "independent": independent, "mastery_certified": False}
            p["evidence"].append(evidence)
            if attempt["topic_id"] not in p["topics"]:
                self._topic(course_id, attempt["topic_id"])
                p["topics"][attempt["topic_id"]] = {"status": "not-started", "confidence": None, "evidence_ids": []}
            topic = p["topics"][attempt["topic_id"]]
            # Only overwrite confidence when this attempt carries one: a later attempt
            # recorded without a confidence used to wipe the learner's last recorded
            # value to null.
            topic.update({"status": "practising", "last_practiced_at": utc_now()})
            if attempt["confidence"] is not None:
                topic["confidence"] = attempt["confidence"]
            topic["evidence_ids"].append(attempt_id)
            if attempt["review_days"] is not None or attempt["result"] != "pass" or not independent:
                days = attempt["review_days"] if attempt["review_days"] is not None else 1
                data["reviews"]["items"].append({"id": "review-" + attempt_id, "topic_id": attempt["topic_id"],
                    "due_at": (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
                    "status": "pending", "priority": "high" if attempt["result"] in {"fail", "partial"} else "normal",
                    "reason": attempt["feedback"] or "Check independent execution and retention", "attempt_id": attempt_id})
            if attempt["result"] in {"fail", "partial"} and attempt["feedback"]:
                data["misconceptions"]["items"].append({"id": "focus-" + attempt_id, "topic_id": attempt["topic_id"],
                    "description": attempt["feedback"], "status": "needs-review", "attempt_id": attempt_id})
            return {"status": "confirmed-and-applied", "attempt": attempt}
        return self._change(course_id, apply)

    def import_starting_point(self, course_id, topic_id, exact_next_action, reported_topics=None):
        """Explicit learner-reported history, never validated mastery or a percentage."""
        self._topic(course_id, topic_id); text(exact_next_action, "exact_next_action", 2000)
        reported_topics = reported_topics or {}
        for tid, note in reported_topics.items():
            self._topic(course_id, tid); text(note, "reported topic note", 2000)
        def apply(data):
            p = data["progress"]
            p["active_topic_id"] = topic_id; p["exact_next_action"] = exact_next_action
            # A topic added to the catalog after the last initialize is not yet in this
            # learner's progress; indexing it raised KeyError, which the app reports as
            # "Course record or route not found" (404) for a course record that exists.
            for tid in (topic_id, *reported_topics):
                if tid not in p["topics"]:
                    self._topic(course_id, tid)
                    p["topics"][tid] = {"status": "not-started", "confidence": None, "evidence_ids": []}
            # The learner asserted this status; say so, rather than leaving a bare
            # "learning" that a later reader cannot distinguish from an engine record.
            p["topics"][topic_id].update({"status": "learning", "status_provenance": "learner-reported", "validated": False})
            for tid, note in reported_topics.items():
                p["topics"][tid]["reported_history"] = {"note": note, "provenance": "learner-reported", "validated": False}
            return {"status": "reported-starting-point-saved", "mastery_certified": False}
        return self._change(course_id, apply)

    def register_source(self, course_id, source_id, path, scope="supplemental", *, expected_sha256=None):
        """Administrator-only exact-file allowlist. Not available in tutor dispatch."""
        require_safe_id(source_id, "source_id")
        source = Path(path).expanduser().absolute()
        if source.resolve() != source or not source.is_file():
            raise ValueError("Source must be an existing non-symlink absolute file")
        if scope not in {"official", "supplemental", "authored-unverified"}:
            raise ValueError("Invalid source scope")
        pages, digest = self._extract_source(source)
        if expected_sha256 is not None and digest != expected_sha256:
            raise ValueError("Source changed since planning")
        def apply(data):
            sources = data["curriculum"]["sources"]
            if source_id not in sources and len(sources) >= 100: raise ValueError("Source limit reached")
            sources[source_id] = {"path": str(source), "registered_at": utc_now(), "sha256": digest, "scope": scope}
            return {"status": "registered", "source_id": source_id}
        return self._change(course_id, apply)

    @staticmethod
    def _extract_source(path):
        if path.resolve() != path or not path.is_file() or path.stat().st_size > 30 * 1024 * 1024:
            raise ValueError("Approved source changed path or exceeded 30 MiB")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        suffix = path.suffix.lower()
        if suffix in {".txt", ".md", ".json", ".html"}:
            pages = [raw.decode("utf-8")]
        elif suffix == ".docx":
            import io
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                info = archive.getinfo("word/document.xml")
                if info.file_size > 4 * 1024 * 1024: raise ValueError("DOCX text exceeds bounds")
                tree = ET.fromstring(archive.read(info))
                ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                pages = ["\n".join("".join(p.itertext()) for p in tree.findall(".//w:p", ns))]
        elif suffix == ".pdf":
            try:
                import pypdf
            except ImportError as exc:
                raise ValueError("PDF extraction requires pypdf; register a reviewed text extract otherwise") from exc
            import io
            reader = pypdf.PdfReader(io.BytesIO(raw))
            if len(reader.pages) > 600: raise ValueError("PDF exceeds 600 page extraction bound")
            pages = [page.extract_text() or "" for page in reader.pages]
        else:
            raise ValueError("Supported sources: txt, md, json, html, docx and PDF with pypdf")
        if sum(len(p) for p in pages) > 2 * 1024 * 1024: raise ValueError("Extracted text exceeds 2 MiB")
        return pages, digest

    def _source(self, course_id, source_id):
        _, data = self._store(course_id).read_snapshot()
        entry = data["curriculum"]["sources"].get(source_id)
        if not entry: raise ValueError("Source does not belong to course")
        pages, digest = self._extract_source(Path(entry["path"]))
        if digest != entry["sha256"]: raise ValueError("Source changed; administrator must review and re-register")
        return entry, pages

    def read_source(self, course_id, source_id, offset=0, limit=4000, page=1):
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 12000:
            raise ValueError("Invalid read offset/limit")
        entry, pages = self._source(course_id, source_id)
        if type(page) is not int or not 1 <= page <= len(pages): raise ValueError("Invalid page")
        content = pages[page-1]
        return {"course_id": course_id, "source_id": source_id, "scope": entry["scope"], "sha256": entry["sha256"],
                "page": page, "page_count": len(pages), "locator_kind": "page" if Path(entry["path"]).suffix.lower() == ".pdf" else "text-extract",
                "offset": offset, "text": content[offset:offset+limit], "has_more": offset+limit < len(content)}

    def search_sources(self, course_id, query, limit=5):
        text(query, "query", 200)
        if type(limit) is not int or not 1 <= limit <= 10: raise ValueError("limit must be 1..10")
        _, data = self._store(course_id).read_snapshot(); matches = []
        for sid in data["curriculum"]["sources"]:
            entry, pages = self._source(course_id, sid)
            for page, content in enumerate(pages, 1):
                for n, line in enumerate(content.splitlines(), 1):
                    if query.casefold() in line.casefold():
                        matches.append({"source_id": sid, "scope": entry["scope"], "sha256": entry["sha256"],
                                        "page": page, "line": n, "text": line[:2000]})
                        if len(matches) >= limit: return {"course_id": course_id, "matches": matches}
        return {"course_id": course_id, "matches": matches}

    def save_artifact(self, course_id, template, title, spec):
        text(title, "title", 200)
        if template not in {"fraction-division", "worked-steps", "concept-map", "retrieval", "visual-story"}: raise ValueError("Unknown artifact template")
        if not isinstance(spec, dict) or len(json.dumps(spec)) > 20000: raise ValueError("Artifact specification exceeds bounds")
        # Data only. The UI must render these strings as text, never HTML or code.
        def check(value):
            if isinstance(value, str):
                if len(value) > 5000 or "<" in value or ">" in value: raise ValueError("Artifact text must be plain text; use ≤/≥ symbols")
            elif isinstance(value, dict):
                if len(value) > 30: raise ValueError("Artifact field limit exceeded")
                for key, child in value.items():
                    if key.lower() in {"html", "javascript", "script", "url", "src", "iframe", "style"}: raise ValueError("Executable artifact fields forbidden")
                    check(child)
            elif isinstance(value, list):
                if len(value) > 100: raise ValueError("Artifact item limit exceeded")
                for child in value: check(child)
            elif value is not None and type(value) not in {bool, int, float}: raise ValueError("Invalid artifact data")
        check(spec)
        if template == "visual-story":
            if set(spec) - {"topic_id", "summary", "steps", "language"}: raise ValueError("Unknown visual-story field")
            self._topic(course_id, spec.get("topic_id"))
            text(spec.get("summary"), "summary", 2000)
            if not isinstance(spec.get("language", "en"), str) or spec.get("language", "en") not in {"en", "de"}: raise ValueError("Unsupported narration language")
            steps = spec.get("steps")
            if not isinstance(steps, list) or not 1 <= len(steps) <= 12: raise ValueError("Expected 1..12 visual steps")
            for step in steps:
                if not isinstance(step, dict) or set(step) != {"title", "narration", "alt", "nodes"}: raise ValueError("Invalid visual step fields")
                text(step["title"], "step title", 160)
                for key in ("narration", "alt"): text(step[key], key, 2000)
                nodes = step["nodes"]
                if not isinstance(nodes, list) or not 1 <= len(nodes) <= 24: raise ValueError("Expected 1..24 visual nodes")
                seen = set()
                for node in nodes:
                    if not isinstance(node, dict) or set(node) != {"id", "shape", "x", "y", "width", "height", "color", "label"}: raise ValueError("Invalid visual node fields")
                    if not isinstance(node["id"], str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", node["id"]) or node["id"] in seen: raise ValueError("Invalid or duplicate node id")
                    seen.add(node["id"])
                    if not isinstance(node["shape"], str) or node["shape"] not in {"rect", "circle", "line", "text"}: raise ValueError("Unsupported visual shape")
                    for key in ("x", "y", "width", "height"):
                        value = node[key]
                        if type(value) not in {int, float} or not math.isfinite(value) or value < 0: raise ValueError("Visual coordinates must be finite nonnegative numbers")
                    if node["x"] + node["width"] > 800 or node["y"] + node["height"] > 450: raise ValueError("Visual node exceeds canvas")
                    if node["shape"] == "line":
                        if node["width"] + node["height"] == 0: raise ValueError("Line must have length")
                    elif node["width"] < 20 or node["height"] < 20: raise ValueError("Visual node must be at least 20 by 20")
                    if node["shape"] == "circle" and node["width"] != node["height"]: raise ValueError("Circle requires equal width and height")
                    if not isinstance(node["color"], str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", node["color"]): raise ValueError("Expected literal hex color")
                    text(node["label"], "node label", 100)
        elif template == "fraction-division":
            values = spec.get("values")
            if not isinstance(values, list) or len(values) != 4 or any(type(v) is not int or not 1 <= v <= 12 for v in values):
                raise ValueError("Fraction artifact requires four integers 1..12")
            self._topic(course_id, spec.get("topic_id"))
        elif template == "worked-steps":
            for key in ("given", "required", "answer", "check"): text(spec.get(key), key, 5000)
            steps = spec.get("steps")
            if not isinstance(steps, list) or not 1 <= len(steps) <= 30: raise ValueError("Expected 1..30 worked steps")
            for step in steps:
                if not isinstance(step, dict): raise ValueError("Invalid step")
                text(step.get("formula"), "formula", 5000); text(step.get("why"), "why", 5000)
        elif template == "concept-map":
            nodes = spec.get("nodes")
            if not isinstance(nodes, list) or not 1 <= len(nodes) <= 30: raise ValueError("Expected 1..30 concept nodes")
            for node in nodes:
                if not isinstance(node, dict): raise ValueError("Invalid node")
                for key in ("label", "explanation", "example"): text(node.get(key), key, 5000)
        elif template == "retrieval":
            self._topic(course_id, spec.get("topic_id"))
            for key in ("question", "answer", "explanation"): text(spec.get(key), key, 5000)
        spec = {**spec, "kind": template, "title": title}
        artifact_id = "artifact-" + hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:24]
        def apply(data):
            existing = next((a for a in data["projects"]["items"] if a["id"] == artifact_id), None)
            if existing: return {"artifact": existing}
            artifact = {"id": artifact_id, "template": template, "title": title, "spec": spec,
                        "created_at": utc_now(), "content_review": "unreviewed", "mastery_evidence": False}
            data["projects"]["items"].append(artifact)
            return {"artifact": artifact}
        return self._change(course_id, apply)

    def seed_starter_artifacts(self, course_id):
        """Owner-only idempotent supplemental examples; no assessment or source certification."""
        self._course(course_id)
        starter = read_json(ROOT / "knowledge/learning-hub/starter-artifacts.json")
        artifacts = [self.save_artifact(course_id, a["template"], a["title"], a["spec"])["artifact"]
                     for a in starter["artifacts"] if a["course_id"] == course_id]
        artifacts.extend(self.save_artifact(course_id, a["template"], a["title"], a["spec"])["artifact"]
                         for a in self._course(course_id).get("starter_artifacts", []))
        return {"artifacts": artifacts, "scope": starter["scope"], "review": starter["review"]}

    def list_artifacts(self, course_id):
        _, data = self._store(course_id).read_snapshot()
        return {"artifacts": data["projects"]["items"]}

    def get_artifact(self, course_id, artifact_id):
        for item in self.list_artifacts(course_id)["artifacts"]:
            if item["id"] == artifact_id: return {"artifact": item}
        raise ValueError("Artifact does not belong to course")

    def dispatch(self, operation, payload):
        """Bounded tutor-facing operations; confirmation and source administration excluded."""
        if operation not in {"catalog", "resume", "start_session", "checkpoint", "record_attempt", "close_session", "search_sources", "read_source", "save_artifact", "list_artifacts", "get_artifact"}:
            raise ValueError("Operation is not available to tutors")
        if not isinstance(payload, dict) or len(json.dumps(payload)) > 100000: raise ValueError("Payload exceeds bounds")
        return getattr(self, operation)(**payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("operation")
    parser.add_argument("--json", default="{}", help="JSON object arguments")
    args = parser.parse_args()
    try:
        print(json.dumps(LearningHub(args.root).dispatch(args.operation, json.loads(args.json)), ensure_ascii=False))
    except (ValueError, TypeError, StateStoreError, OSError) as exc:
        print(json.dumps({"error": str(exc)})); return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
