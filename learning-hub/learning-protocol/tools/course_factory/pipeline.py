#!/usr/bin/env python3
"""Course factory CLI: ``aion course factory|gates|quality <slug>``.

factory runs intake -> brief -> (model step) -> validate -> build -> gates [-> publish]:

* intake    reads every source in ``input/<slug>/`` (PDF, DOCX, PPTX, MD, TXT, HTML, ZIP, media
            with a transcript) into ``output/<slug>/assets/intake/{manifest.json,corpus.md}``
* brief     writes ``output/<slug>/assets/factory/model-brief.{md,json}``: what the model must write
* model     the factory stops with exit 3 until ``input/<slug>/study_package.json`` exists; a model
            writes it from the corpus and the brief.  The factory never invents course content.
* validate  the contract validator (``validation.py``: partial, and labelled so, without matplotlib)
* build     the same HTML build as ``aion course build`` (``build_docs.html_main``), coverage-gated
* gates     coverage, structure, priorities, exam signals, diagrams, method cards (``gates.py``)
* publish   with ``--publish``, only after the full QUALITY OK scorecard, into
            ``<data root>/guides/<course id>/``

``aion course quality <slug>`` is the scorecard (``quality.py``): the six gates plus the rubric of
``skills/course-factory/references/quality-rulebook.md``, each miss with a named fix; it writes
``output/<slug>/assets/factory/quality.json`` and exits 0 only when every row passes.

Exit codes: 0 done, 1 a stage or gate failed, 2 usage, 3 waiting for the model step,
4 every gate that ran passed but one is not available on this host.
State: ``output/<slug>/assets/factory/status.json``.  ``UNIVERSITY_ROOT`` moves input/ and output/.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.course_factory import STAGES  # noqa: E402
from tools.gen_utils import get_course_path, get_output_dir  # noqa: E402

OK, FAILED, USAGE, WAITING, INCOMPLETE = 0, 1, 2, 3, 4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


class Run:
    """Paths and the status record of one factory run."""

    def __init__(self, slug: str, output_dir=None, content=None):
        self.slug = slug
        self.course_dir = Path(get_course_path(slug))
        self.output_dir = Path(output_dir) if output_dir else Path(get_output_dir(slug, create=False))
        self.assets = self.output_dir / "assets"
        self.intake = self.assets / "intake"
        self.factory = self.assets / "factory"
        self.contract_path = Path(content) if content else self.course_dir / "study_package.json"
        status = self.factory / "status.json"
        self.status = json.loads(status.read_text(encoding="utf-8")) if status.is_file() else {
            "schema_version": "1.0", "course_slug": slug, "stages": {}}

    def record(self, stage: str, state: str, detail: str, next_step: str = "") -> None:
        self.status["stages"][stage] = {"status": state, "at": _now(), "detail": detail}
        self.status.update(updated_at=_now(), next=next_step)
        _write_json(self.factory / "status.json", self.status)

    def manifest(self):
        path = self.intake / "manifest.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def contract(self):
        from tools.build_docs import load_package
        return load_package(self.contract_path)

    def base_dirs(self):
        return [self.course_dir, self.output_dir, self.assets, self.assets / "figures", self.course_dir / "figures"]


def stage_intake(run: Run) -> int:
    from tools.course_intake import build_intake

    manifest = build_intake(run.slug, run.intake)
    s = manifest["summary"]
    line = (f"INTAKE {s['total_sources']} sources: {s['extracted']} extracted, {s['partial_extractions']} partial, "
            f"{s['needs_transcription']} need transcription, {s['missing_dependencies']} missing a library, "
            f"{s['skipped_unsupported']} unsupported, {s['errors']} errors")
    print(line)
    for library, formats in manifest.get("missing_libraries", {}).items():
        print(f"  Missing library: {library} (needed for {', '.join(formats)}). Nothing was installed; "
              "those sources go to meta.unresolved_sources.")
    for entry in manifest["sources"]:
        if entry["status"] not in {"extracted", "expanded_archive", "partial_extraction"}:
            print(f"  {entry['status']}: {entry['path']} - {entry.get('note') or entry.get('error') or ''}".rstrip(" -"))
    if s["errors"]:
        run.record("intake", "fail", line, "repair the sources listed as error, then re-run intake")
        return FAILED
    run.record("intake", "pass", line)
    return OK


def stage_brief(run: Run) -> int:
    from tools.course_factory.brief import write_brief

    if run.manifest() is None:
        print("BRIEF needs the intake manifest: run the intake stage first", file=sys.stderr)
        return FAILED
    data = write_brief(run.slug, run.course_dir, run.intake, run.factory)
    line = (f"BRIEF {run.factory / 'model-brief.md'}: {len(data['official_structure'])} official sections, "
            f"{len(data['read_sources'])} sources read, {len(data['unresolved_sources'])} not read")
    print(line)
    run.record("brief", "pass", line)
    return OK


def wait_for_model(run: Run) -> int:
    if run.contract_path.is_file():
        return OK
    brief = run.factory / "model-brief.md"
    print(f"WAITING FOR MODEL: write {run.contract_path} from {run.intake / 'corpus.md'} following {brief}.")
    print(f"Then run: python aion.py course factory {run.slug} --from-stage validate")
    run.record("model", "waiting", f"no contract at {run.contract_path}",
               f"model writes {run.contract_path}; then --from-stage validate")
    return WAITING



def stage_validate(run: Run) -> int:
    from tools.course_factory.validation import validate_contract, validation_line

    manifest = run.intake / "manifest.json"
    report = validate_contract(run.contract(), course_dir=run.course_dir,
                               manifest_path=manifest if manifest.is_file() else None,
                               figure_base_dirs=run.base_dirs())
    _write_json(run.factory / "validation.json", report)
    line = validation_line(report)
    print(line)
    for error in (report.get("errors") or [])[:15]:
        print("  ERROR", error)
    if report.get("valid") is False:
        run.record("validate", "fail", line, f"fix the contract, then --from-stage validate ({run.factory / 'validation.json'})")
        return FAILED
    run.record("validate", "pass" if report.get("valid") else "not-run", line)
    return OK


def stage_build(run: Run) -> int:
    from tools.build_docs import html_main

    manifest = run.intake / "manifest.json"
    try:
        code = html_main(run.contract(), slug=run.slug, content_path=run.contract_path, course_dir=run.course_dir,
                         manifest_path=manifest if manifest.is_file() else None, output_dir=run.output_dir,
                         base_dirs=run.base_dirs(), publish=False)
    except SystemExit as exc:  # html_main stops this way on an invalid contract
        print(f"BUILD stopped: {exc}", file=sys.stderr)
        code = FAILED
    report = run.assets / "html_build_report.json"
    detail = json.loads(report.read_text(encoding="utf-8")).get("coverage", "") if report.is_file() else ""
    run.record("build", "pass" if code == 0 else "fail", detail or f"exit {code}")
    return OK if code == 0 else FAILED


def stage_gates(run: Run) -> int:
    from tools.course_factory.gates import gate_lines, run_gates

    report = run_gates(run.contract(), course_dir=run.course_dir, output_dir=run.output_dir,
                       manifest=run.manifest())
    report["generated_at"] = _now()
    _write_json(run.factory / "gates.json", report)
    for line in gate_lines(report):
        print(line)
    state = "pass" if report["ok"] else "fail" if report["failed"] else "not-available"
    run.record("gates", state, report["verdict"])
    return OK if report["ok"] else FAILED if report["failed"] else INCOMPLETE


def publish(run: Run, data_root) -> int:
    from tools.build_docs import app_course_id, default_data_root, publish_html_guide

    root = data_root or default_data_root()
    if root is None:
        print("--publish needs --data-root: this protocol is not bundled in learning-hub.", file=sys.stderr)
        return USAGE
    target = publish_html_guide(run.output_dir, Path(root), app_course_id(run.slug))
    print(f"Published {target}")
    run.record("publish", "pass", str(target))
    return OK


def publish_quality(run: Run) -> int:
    """Write and enforce the full six-gate + seven-row scorecard before publication."""
    from tools.course_factory.quality import scorecard, scorecard_lines

    manifest = run.intake / "manifest.json"
    report = scorecard(run.contract(), slug=run.slug, course_dir=run.course_dir, output_dir=run.output_dir,
                       manifest=run.manifest(), manifest_path=manifest if manifest.is_file() else None,
                       figure_base_dirs=run.base_dirs())
    report["generated_at"] = _now()
    _write_json(run.factory / "quality.json", report)
    for line in scorecard_lines(report, run.slug):
        print(line)
    if report["ok"]:
        run.record("quality", "pass", report["verdict"])
        return OK
    state = "fail" if report["failed"] else "not-available"
    run.record("quality", state, report["verdict"])
    return FAILED if report["failed"] else INCOMPLETE


STAGE_FUNCS = {"intake": stage_intake, "brief": stage_brief, "validate": stage_validate,
               "build": stage_build, "gates": stage_gates}


def factory(args) -> int:
    run = Run(args.course_slug, args.output_dir, args.content)
    if not run.course_dir.is_dir():
        print(f"Course not found: {run.course_dir}", file=sys.stderr)
        return USAGE
    start, end = STAGES.index(args.from_stage), STAGES.index(args.to_stage)
    if end < start:
        print("--to-stage must not come before --from-stage", file=sys.stderr)
        return USAGE
    code = OK
    for stage in STAGES[start:end + 1]:
        if stage == "validate":
            code = wait_for_model(run)
            if code != OK:
                return code
        code = STAGE_FUNCS[stage](run)
        if code not in (OK, INCOMPLETE):
            print(f"Stopped at {stage}. Status: {run.factory / 'status.json'}")
            return code
    if args.publish:
        if code != OK:
            print("Not published: the quality gates did not all pass.")
            return code
        code = publish_quality(run)
        if code != OK:
            print("Not published: QUALITY OK is required, including every rubric row.")
            return code
        return publish(run, args.data_root)
    return code


def gates_only(args) -> int:
    run = Run(args.course_slug, args.output_dir, args.content)
    if not run.contract_path.is_file():
        print(f"No contract at {run.contract_path}: the model step has not run.", file=sys.stderr)
        return WAITING
    return stage_gates(run)


def quality_only(args) -> int:
    from tools.course_factory.quality import scorecard, scorecard_lines

    run = Run(args.course_slug, args.output_dir, args.content)
    if not run.contract_path.is_file():
        print(f"No contract at {run.contract_path}: the model step has not run.", file=sys.stderr)
        return WAITING
    manifest = run.intake / "manifest.json"
    report = scorecard(run.contract(), slug=run.slug, course_dir=run.course_dir, output_dir=run.output_dir,
                       manifest=run.manifest(), manifest_path=manifest if manifest.is_file() else None,
                       figure_base_dirs=run.base_dirs(), run_checks=not args.no_run)
    report["generated_at"] = _now()
    _write_json(run.factory / "quality.json", report)
    for line in scorecard_lines(report, run.slug):
        print(line)
    return OK if report["ok"] else FAILED if report["failed"] else INCOMPLETE


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = root.add_subparsers(dest="command", required=True)
    f = sub.add_parser("factory", help="intake -> brief -> model step -> validate -> build -> gates")
    g = sub.add_parser("gates", help="run the quality gates on a built course")
    q = sub.add_parser("quality", help="scorecard: the six gates plus the rubric, with a named fix for each miss")
    q.add_argument("--no-run", action="store_true", help="do not execute the Python checks again")
    for p in (f, g, q):
        p.add_argument("course_slug")
        p.add_argument("--content", type=Path, help="the contract (default input/<slug>/study_package.json)")
        p.add_argument("--output-dir", type=Path, help="build folder (default output/<slug>)")
    f.add_argument("--from-stage", choices=STAGES, default="intake")
    f.add_argument("--to-stage", choices=STAGES, default="gates")
    f.add_argument("--publish", action="store_true", help="after QUALITY OK, copy the guide into the app data")
    f.add_argument("--data-root", type=Path, help="--publish: the app data folder")
    return root


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    if args.command == "gates":
        return gates_only(args)
    if args.command == "quality":
        return quality_only(args)
    if args.publish and args.to_stage != "gates":
        print("--publish needs --to-stage gates: a guide is published only after QUALITY OK", file=sys.stderr)
        return USAGE
    return factory(args)


if __name__ == "__main__":
    raise SystemExit(main())
