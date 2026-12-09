#!/usr/bin/env python3
"""One entry point for Syntea -> Learning Hub ingestion (read by skills/syntea-ingestion/SKILL.md).

    python3 pipeline/syntea_course.py status  --course math-analysis
    python3 pipeline/syntea_course.py run     --course math-analysis --mode refresh-all --yes
    python3 pipeline/syntea_course.py harvest --course math-analysis --phases documents,radio
    python3 pipeline/syntea_course.py build   --course math-analysis
    python3 pipeline/syntea_course.py import  --course math-analysis

Modes for ``run`` (harvest -> build -> import):
  from-zero       archive the course's existing Courses Analysis data, then harvest everything again
  refresh-all     harvest everything again; answer keys and probes already known are kept, only gaps are graded
  documents       File Finder documents only (course book, formulary, review book, practice exam, sessions)
  assessments     cycle quizzes + mock exams + grading (answer keys and fail / partial / full probes)
  radio           Radio Syntea episodes and transcripts only

The browser work runs in Ego Lite through ``ego-browser nodejs`` with pipeline/syntea_harvest.mjs, one short
call per step; long jobs keep running inside the Syntea page and are polled every --poll-seconds (default 60).
Grading submits real mock-exam attempts on the student's Syntea account, so phases that grade need --yes.
Cycle quizzes are only drawn, never submitted, so exam admission (PZ) is not touched.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]          # syntea-research/
APP = ROOT.parent                                    # learning-hub/
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.config import SynteaCourse, ensure_course_dirs, get_course_dirs, resolve_course  # noqa: E402

HARVEST_JS = Path(__file__).resolve().parent / "syntea_harvest.mjs"
MODES = {
    "from-zero": ["documents", "radio", "cycle", "mock", "grade"],
    "refresh-all": ["documents", "radio", "cycle", "mock", "grade"],
    "documents": ["documents"],
    "assessments": ["cycle", "mock", "grade"],
    "radio": ["radio"],
}
JOBS = ("radio", "cycle", "mock", "grade")
MARK = "@@SYNTEA@@"


# --------------------------------------------------------------------------- status

def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def course_status(course: SynteaCourse) -> dict[str, Any]:
    """What exists for this course, locally and in the app, so a caller can ask what to refresh."""
    d = get_course_dirs(course.folder)
    raw, ana, mat = d["raw_runs"], d["analytics"], d["materials"]
    def pool(name: str) -> dict[str, Any] | None:
        doc = _json(raw / name)
        if not doc:
            return None
        return {"questions": len(doc.get("questions") or []), "captured_at": doc.get("captured_at"),
                "draws": doc.get("totalRuns") or sum(int(c.get("draws", 0)) for c in doc.get("cycleStats") or []) or None,
                "zero_new_streak": doc.get("consecutive_zero_new")}
    keys = _json(raw / "answer_keys.json") or {}
    probes = (_json(raw / "open_ended_probes.json") or {}).get("probes") or {}
    tiers: dict[str, int] = {}
    for rows in probes.values():
        for t in {p.get("tier") for p in rows}:
            tiers[t] = tiers.get(t, 0) + 1
    files = sorted(str(p.relative_to(mat)) for p in mat.rglob("*") if p.is_file() and not p.name.startswith(".")
                   and "radio_transcripts" not in p.parts) if mat.is_dir() else []
    qb = _json(ana / "question_bank.json") or {}
    radio = _json(ana / "radio_transcripts.json") or {}
    def store(path: Path) -> dict[str, Any] | None:
        doc = _json(path)
        return None if not doc else {"items": len(doc.get("items") or {}), "updated_at": doc.get("updated_at")}
    return {
        "course": course.slug, "code": course.code, "syntea_name": course.syntea_name, "folder": str(d["root"]),
        "exists": d["root"].is_dir(),
        "documents": {"count": len(files), "course_book": any(f.startswith("00_") for f in files),
                      "files": files},
        "radio": {"episodes": len(radio.get("episodes") or []), "with_transcript": radio.get("withTranscript")},
        "cycle_quiz_pool": pool("cycle_quiz_saturation.json"),
        "mock_exam_pool": pool("mock_exam_saturation.json"),
        "answer_keys": {"count": len(keys.get("keys") or []), "captured_at": keys.get("captured_at")} if keys else None,
        "open_question_probes": {"questions": len(probes), "by_tier": tiers} if probes else None,
        "bank": {"questions": len(qb.get("questions") or []), "generated_at": qb.get("generated_at")} if qb else None,
        "app_store": store(APP / "data" / "tutor" / "exam_prep" / f"{course.slug}.json"),
        "installed_app_store": store(Path.home() / ".kiro" / "crew" / "apps" / "learning-hub" / "data" / "tutor"
                                     / "exam_prep" / f"{course.slug}.json"),
        "study_package": (APP / "learning-protocol" / "input" / course.study_folder / "study_package.json").is_file(),
    }


# --------------------------------------------------------------------------- browser steps

def _ego(script: str, timeout: int = 900) -> dict[str, Any]:
    """Run one ego-browser script; it prints one MARK-prefixed JSON line with its result."""
    exe = shutil.which("ego-browser")
    if not exe:
        raise SystemExit("ego-browser is not installed or not on PATH")
    proc = subprocess.run([exe, "nodejs"], input=script, capture_output=True, text=True, timeout=timeout)
    for line in reversed(f"{proc.stdout}\n{proc.stderr}".splitlines()):  # ego-browser may print to either stream
        at = line.find(MARK)
        if at >= 0:
            return json.loads(line[at + len(MARK):])
    raise RuntimeError(f"ego-browser step failed (exit {proc.returncode}): {(proc.stderr or proc.stdout)[-1500:]}")


def _step(course: SynteaCourse, space_id: int | None, body: str, args: dict[str, Any], timeout: int = 900) -> dict[str, Any]:
    script = f"""
const H = await import({json.dumps(HARVEST_JS.as_uri())});
const A = {json.dumps(args)};
const out = {{}};
try {{
  const c = await H.connect({{spaceId: {json.dumps(space_id)}, name: "syntea harvest " + A.code}});
  out.spaceId = c.task.spaceId;
  if (!c.loggedIn) {{ await c.task.handOff(); out.error = "not-logged-in"; }}
  else {{
    const page = c.page;
    out.activeCourse = await H.activeCourse(page);
    if (out.activeCourse !== A.syntea_name) out.error = "wrong-course";
    else if (!(await H.ensureAuth(page))) out.error = "no-token";
    else {{ {body} }}
  }}
}} catch (e) {{ out.error = String(e && e.message || e).slice(0, 800); }}
console.log({json.dumps(MARK)} + JSON.stringify(out));
"""
    return _ego(script, timeout)


def _state_path(course: SynteaCourse) -> Path:
    return get_course_dirs(course.folder)["root"] / ".harvest_state.json"


def _explain(out: dict[str, Any], course: SynteaCourse) -> None:
    err = out.get("error")
    if err == "not-logged-in":
        raise SystemExit("Syntea is not logged in in Ego Lite. Log in at https://syntea.com/ (the space was handed to you), then re-run.")
    if err == "wrong-course":
        raise SystemExit(f"Syntea shows '{out.get('activeCourse')}'. Switch Syntea to '{course.syntea_name}' "
                         "(Change course in the sidebar) in Ego Lite, then re-run.")
    if err:
        raise SystemExit(f"Harvest step failed: {err}")


def harvest(course: SynteaCourse, phases: list[str], *, yes: bool, from_zero: bool, poll: int,
            max_graded: int, keep_space: bool) -> dict[str, Any]:
    if "grade" in phases and not yes:
        raise SystemExit("Grading submits real mock-exam attempts on the Syntea account. Re-run with --yes to allow it.")
    dirs = ensure_course_dirs(course.folder)
    root = str(dirs["root"])
    state = _json(_state_path(course)) or {}
    space = state.get("space_id")
    args = {"code": course.code, "syntea_name": course.syntea_name, "root": root}
    log: dict[str, Any] = {"phases": phases, "started_at": datetime.now(timezone.utc).isoformat()}

    out = _step(course, space, "out.ready = true;", args)
    if out.get("spaceId") is not None:
        space = out["spaceId"]
        _state_path(course).write_text(json.dumps({"space_id": space}), encoding="utf-8")
    _explain(out, course)

    if "documents" in phases:
        out = _step(course, space, "out.documents = await H.harvestDocuments(page, A.root, {code: A.code});", args, timeout=1800)
        _explain(out, course)
        log["documents"] = out["documents"]

    if "grade" in phases and not from_zero:  # keep what is already known; grade only the gaps
        raw = dirs["raw_runs"]
        pool: dict[str, bool] = {}
        for name in ("cycle_quiz_saturation.json", "mock_exam_saturation.json"):
            for q in (_json(raw / name) or {}).get("questions") or []:
                pool[q["id"]] = pool.get(q["id"], False) or bool(q.get("options"))
        known = {"keys": ((_json(raw / "answer_keys.json") or {}).get("keys") or []),
                 "probes": ((_json(raw / "open_ended_probes.json") or {}).get("probes") or {}),
                 "pool": [{"id": i, "choice": c} for i, c in pool.items()]}
        tmp = raw / ".preload.json"
        tmp.write_text(json.dumps(known), encoding="utf-8")
        out = _step(course, space, f"""const fs = await import("node:fs/promises");
          await H.preload(page, JSON.parse(await fs.readFile({json.dumps(str(tmp))}, "utf8"))); out.preloaded = true;""", args)
        tmp.unlink(missing_ok=True)
        _explain(out, course)

    for job in [j for j in JOBS if j in phases]:
        opts = {"code": course.code}
        if job == "grade":
            opts["maxGraded"] = max_graded
        out = _step(course, space, f"out.start = await H.startJob(page, {json.dumps(job)}, {json.dumps(opts)});", args)
        _explain(out, course)
        while True:
            time.sleep(poll)
            out = _step(course, space, "out.status = await H.status(page);", args)
            _explain(out, course)
            st = (out.get("status") or {}).get(job) or {}
            print(json.dumps({"job": job, **st}), flush=True)
            if st.get("status") in ("done", "error"):
                break
            if not st:
                raise SystemExit(f"The {job} job is gone (the Syntea page was reloaded). Re-run this phase.")
        out = _step(course, space, "out.saved = await H.save(page, A.root, {code: A.code});", args, timeout=1800)
        _explain(out, course)
        log[job] = {**((out.get("saved") or {}).get("jobs") or {}).get(job, {}), "written": (out.get("saved") or {}).get("written")}

    if not keep_space:
        _ego(f"""const t = await taskSpace({json.dumps(space)}); await t.finish({{keep: []}});
console.log({json.dumps(MARK)} + JSON.stringify({{finished: true}}));""", 120)
        _state_path(course).unlink(missing_ok=True)
    log["finished_at"] = datetime.now(timezone.utc).isoformat()
    (dirs["raw_runs"] / "harvest_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    return log


# --------------------------------------------------------------------------- build / import

def archive(course: SynteaCourse) -> str | None:
    """Move existing harvest data aside (never deleted) before a from-zero run."""
    d = get_course_dirs(course.folder)
    if not d["root"].is_dir():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = d["root"] / "_archive" / stamp
    moved = False
    for name in ("raw_runs", "analytics", "rubric_probes", "materials"):
        src = d["root"] / name
        if src.is_dir() and any(src.iterdir()):
            dest.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest / name))
            moved = True
    return str(dest) if moved else None


def build(course: SynteaCourse) -> dict[str, Any]:
    from pipeline import build_course_bank, derive
    d = get_course_dirs(course.folder)
    if not (d["raw_runs"] / "answer_keys.json").is_file():
        return {"skipped": "no graded answer keys yet (run the assessments phase)", "derived": derive.derive_all(d["root"])}
    rc = build_course_bank.main(["--course", course.slug, "--code", course.code, "--folder", course.folder,
                                 "--syntea-name", course.syntea_name, "--study-folder", course.study_folder])
    return {"returncode": rc}


def import_course(course: SynteaCourse) -> dict[str, Any]:
    d = get_course_dirs(course.folder)
    if not (d["analytics"] / "question_bank.json").is_file():
        return {"skipped": "no analytics/question_bank.json yet"}
    proc = subprocess.run([sys.executable, str(APP / "import_syntea_analysis.py"), "--course", course.slug,
                           "--source", str(d["root"]), "--json"], capture_output=True, text=True, cwd=APP)
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return {"returncode": proc.returncode, "stderr": proc.stderr[-800:]}


# --------------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("status", "run", "harvest", "build", "import"))
    ap.add_argument("--course", required=True, help="Learning Hub course slug (pipeline/config.py SYNTEA_COURSES)")
    ap.add_argument("--code", default="")
    ap.add_argument("--folder", default="")
    ap.add_argument("--syntea-name", default="")
    ap.add_argument("--study-folder", default="")
    ap.add_argument("--mode", choices=sorted(MODES), help="run: what to refresh")
    ap.add_argument("--phases", default="", help="harvest: comma list of documents,radio,cycle,mock,grade")
    ap.add_argument("--yes", action="store_true", help="allow grading (creates mock-exam attempts on Syntea)")
    ap.add_argument("--poll-seconds", type=int, default=60)
    ap.add_argument("--max-graded", type=int, default=1000, help="cap on graded mock exams in one run")
    ap.add_argument("--keep-space", action="store_true", help="leave the Ego Lite space open afterwards")
    ap.add_argument("--dry-run", action="store_true", help="run/harvest: print the plan only")
    a = ap.parse_args(argv)
    course = resolve_course(a.course, code=a.code, folder=a.folder, syntea_name=a.syntea_name, study_folder=a.study_folder)

    if a.command == "status":
        print(json.dumps(course_status(course), indent=2))
        return 0
    if a.command == "build":
        print(json.dumps(build(course), indent=2))
        return 0
    if a.command == "import":
        print(json.dumps(import_course(course), indent=2))
        return 0
    phases = MODES[a.mode] if a.command == "run" else [p.strip() for p in a.phases.split(",") if p.strip()]
    if a.command == "run" and not a.mode:
        raise SystemExit("run needs --mode")
    bad = [p for p in phases if p not in ("documents", *JOBS)]
    if bad or not phases:
        raise SystemExit(f"Unknown or empty phases: {bad or phases}")
    if a.dry_run:
        print(json.dumps({"course": course.slug, "code": course.code, "phases": phases, "mode": a.mode,
                          "archives_first": a.mode == "from-zero", "grades": "grade" in phases,
                          "then": ["build", "import"] if a.command == "run" else []}, indent=2))
        return 0
    result: dict[str, Any] = {}
    if a.command == "run" and a.mode == "from-zero":
        result["archived_to"] = archive(course)
    result["harvest"] = harvest(course, phases, yes=a.yes, from_zero=a.mode == "from-zero", poll=a.poll_seconds,
                                max_graded=a.max_graded, keep_space=a.keep_space)
    if a.command == "run":
        result["build"] = build(course)
        result["import"] = import_course(course)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
