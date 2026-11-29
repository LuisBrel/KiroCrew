"""Synchronize shared rendering into the portable study-pack adapter.

The path-first CLI, explicit overwrite permission and its stronger source/schema
checks remain in the adapter. The canonical teaching renderer and visual assets
are shared by content, with the synchronization recorded for regression checks.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ADAPTER=ROOT.parent/'skills/study-pack'
#: The offline HTML guide renderer and its coverage gate travel whole (every source file of the tree).
HTML_TREE='guide_html'
HTML_SUFFIXES={'.py','.html','.css','.js'}
#: Portable files that are no longer shared and must not linger in the adapter.  The P9 page-image
#: reader is legacy (the HTML guide replaces it); it stays in learning-protocol for its importers.
RETIRED=['guide_progress_reader.py','progress_reader/reader.css','progress_reader/reader.js','progress_reader/listening.js']


def html_modules():
    files=sorted(p.relative_to(ROOT/'tools').as_posix() for p in (ROOT/'tools'/HTML_TREE).rglob('*')
                 if p.is_file() and p.suffix in HTML_SUFFIXES and '__pycache__' not in p.parts)
    return ['guide_coverage.py']+files


def function_source(text,name):
    for node in ast.parse(text).body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name==name:
            return ast.get_source_segment(text,node)
    raise ValueError('Missing function: '+name)


def prepare():
    changes={}
    def assign(path,text):
        if not path.is_file() or path.read_bytes()!=text.encode('utf-8'):changes[path]=text
    portable=ADAPTER/'runtime/tools'
    shared=['reader_links.py','listening_practice.py','lexical_completion.py','german_catalogue.py','guide_progress.py','gap_review.py','german_lexical.py','curriculum_coverage.py','review_priorities.py','claim_evidence.py','claim_evidence_render.py','visual_content_checks.py','reproducible_build.py','pedagogy_quality.py','concept_illustrations.py','visual_image_assets.py','reading_layout.py','audit_reading_layout.py','annotated_teaching.py','learning_diagrams.py','code_presentation.py','unified_study_guide.py','visual_assets.py','visual_layout.py','visual_document.py','visual_scenes.py','archive_sources.py','math_omml.py','math_literal_guard.py','labels.py','study_package_template.json']
    for name in shared:assign(portable/name,(ROOT/'tools'/name).read_text(encoding='utf-8'))
    html=html_modules()
    for name in html:assign(portable/name,(ROOT/'tools'/name).read_text(encoding='utf-8'))
    stale=[p for p in (portable/HTML_TREE).rglob('*') if p.is_file() and '__pycache__' not in p.parts
           and p.relative_to(portable).as_posix() not in html] if (portable/HTML_TREE).is_dir() else []
    for path in stale+[portable/name for name in RETIRED]:
        if path.is_file():changes[path]=None
    original=(portable/'gen_utils.py').read_text(encoding='utf-8')
    canonical=(ROOT/'tools/gen_utils.py').read_text(encoding='utf-8')
    helpers='\n\n'.join(function_source(original,n) for n in ('resolve_course_dir','default_pack_dir','pack_assets_dir'))
    assign(portable/'gen_utils.py',canonical+'\n\n'+helpers+'\n')
    original=(portable/'build_docs.py').read_text(encoding='utf-8')
    main=function_source(original,'main')
    main=main.replace('requested = args.doc_types or list(DOC_TYPES)','requested = args.doc_types or ["study_guide"]')
    main=main.replace('        builder(package, ctx).save(path)','        temporary = path.with_name(path.stem + ".building.docx")\n        builder(package, ctx).save(temporary)\n        if path.exists():\n            archive = assets_dir / "previous_builds" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")\n            archive.mkdir(parents=True, exist_ok=True)\n            shutil.copy2(path, archive / path.name)\n        temporary.replace(path)') if 'temporary = path.with_name' not in main else main
    if 'normalize_docx(temporary)' not in main:
        main=main.replace('        builder(package, ctx).save(temporary)','        builder(package, ctx).save(temporary)\n        from tools.reproducible_build import normalize_docx\n        normalize_docx(temporary)')
    if 'protect_existing(path)' not in main:
        main=main.replace('        temporary = path.with_name(path.stem + ".building.docx")',
            '        if doc_type == "study_guide":\n            from tools.guide_progress import protect_existing\n            protect_existing(path)\n        temporary = path.with_name(path.stem + ".building.docx")')
    canonical=(ROOT/'tools/build_docs.py').read_text(encoding='utf-8').split('def main() -> int:')[0]
    additions='\nfrom tools.gen_utils import resolve_course_dir, default_pack_dir\nRUN_ARTIFACTS = ("Study_Guide.docx", "Study_Guide.html", "Worked_Examples.docx", "Revision_Companion.docx", "Assessment_Companion.docx", "generation_report.md")\n\n'
    assign(portable/'build_docs.py',canonical+additions+main+'\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n')
    original=(portable/'course_intake.py').read_text(encoding='utf-8')
    main=function_source(original,'main')
    canonical=(ROOT/'tools/course_intake.py').read_text(encoding='utf-8').split('def main() -> int:')[0]
    # Path-first signature = the canonical one plus `course_dir`, so new canonical parameters carry over.
    sig=re.search(r'(?m)^def build_intake\((.*)\) -> dict:$',canonical)
    if sig is None:raise ValueError('Missing build_intake signature in tools/course_intake.py; portable intake not synced')
    params=sig.group(1).replace('slug: str,','slug: str | None,',1)
    params=params.replace('*, ','*, course_dir: Path | None = None, ',1) if '*, ' in params else params+', *, course_dir: Path | None = None'
    canonical=canonical[:sig.start()]+'def build_intake('+params+') -> dict:'+canonical[sig.end():]
    canonical=canonical.replace('    course_dir = Path(get_course_path(slug)).resolve()', '    course_dir = Path(course_dir).resolve() if course_dir is not None else Path(get_course_path(slug)).resolve()')
    canonical=canonical.replace('from tools.archive_sources import', 'from tools.gen_utils import resolve_course_dir, default_pack_dir, pack_assets_dir\nfrom tools.archive_sources import',1)
    assign(portable/'course_intake.py',canonical.rstrip('\n')+'\n\n\n'+main+'\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n')
    path=portable/'validate_study_package.py';text=path.read_text(encoding='utf-8')
    main=function_source(text,'main')
    sentinel='_validate_path_first_base = validate'
    if sentinel in text:
        base=text.split(sentinel,1)[0]
    elif '_validate_path_first = validate' in text:
        base=text.split('_validate_path_first = validate',1)[0]
    else:
        base=text[:text.index('def main() -> int:')]
    wrapper="_validate_path_first_base = validate\n\n\ndef validate(package, *args, portable_visuals=False, **kwargs):\n    from tools.visual_assets import derive_section_visual, visual_issues\n    report = _validate_path_first_base(package, *args, **kwargs)\n    if package.get('content_profile') == 'unified-visual-v1':\n        meta = package.get('meta', {})\n        course_type = meta.get('course_type', 'conceptual')\n        if meta.get('document_layout') != 'comprehensive-unified':\n            report['errors'].append('Unified guide requires meta.document_layout = comprehensive-unified')\n        if meta.get('document_theme') != 'learning-protocol-terracotta':\n            report['errors'].append('Unified guide requires meta.document_theme = learning-protocol-terracotta')\n        required = ('key_points','voice_activity') if meta.get('teaching_design') == 'concept-specific-v2' else ('intuition','why_it_matters','connections','recognition','method_selection','considerations','key_points','voice_activity')\n        for unit in package.get('units', []):\n            if not str(unit.get('tutor_prompt','')).strip():\n                report['errors'].append('Unified guide unit needs tutor_prompt: ' + str(unit.get('number','')))\n            for section in unit.get('sections', []):\n                if meta.get('teaching_design') == 'concept-specific-v2':\n                    from tools.pedagogy_quality import issues as teaching_issues\n                    report['errors'].extend(teaching_issues(section))\n                number = str(section.get('number',''))\n                for field in required:\n                    value = section.get(field)\n                    if not value or (isinstance(value, str) and not value.strip()):\n                        report['errors'].append('Unified guide section ' + number + ' needs ' + field)\n                if not section.get('visuals') and derive_section_visual(section, course_type) is None:\n                    report['errors'].append('Unified guide section ' + number + ' has no authored or derivable teaching visual')\n    visuals = []\n    if package.get('orientation_visual'):\n        visuals.append(package['orientation_visual'])\n    for unit in package.get('units', []):\n        visuals.extend(unit.get('visuals', []))\n        for section in unit.get('sections', []):\n            visuals.extend(section.get('visuals', []))\n    for reference in package.get('reference_sections', []):\n        for lesson in reference.get('lessons', []):\n            visuals.extend(lesson.get('visuals', []))\n    ids = set()\n    for visual in visuals:\n        report['errors'].extend(visual_issues(visual, portable=portable_visuals))\n        if visual.get('id') in ids:\n            report['errors'].append('Duplicate visual id: ' + str(visual.get('id')))\n        ids.add(visual.get('id'))\n    from tools.annotated_teaching import view_issues\n    for unit in package.get('units', []):\n        for section in unit.get('sections', []):\n            report['errors'].extend(view_issues(section))\n            for studio in section.get('learning_studios', []):\n                report['errors'].extend(view_issues(studio))\n                for visual in studio.get('visuals', []): report['errors'].extend(visual_issues(visual, portable=portable_visuals))\n    from tools.visual_content_checks import checks as all_visual_checks\n    report['errors'].extend(all_visual_checks(package, kwargs.get('figure_base_dirs'), portable=portable_visuals))\n    report['valid'] = not report['errors']\n    return report\n\n\n"
    wrapper=wrapper.replace("    report['valid'] = not report['errors']", "    from tools.claim_evidence import audit as evidence_audit\n    source_root = kwargs.get('course_dir') or (Path(args[0]) if args else None)\n    grounding = evidence_audit(package, root=source_root)\n    report['errors'].extend(grounding['errors'])\n    report['grounding'] = grounding\n    if package.get('meta', {}).get('grounding_required') and 'grounding' not in package:\n        report['errors'].append('Required claim-evidence ledger is missing')\n    report['valid'] = not report['errors']")
    wrapper=wrapper.replace("    report['valid'] = not report['errors']", "    from tools.curriculum_coverage import audit as coverage_audit, implementation_issues\n    coverage=coverage_audit(package)\n    report['coverage']=coverage\n    report['errors'].extend(coverage['errors'])\n    for unit in package.get('units',[]):\n        for section in unit.get('sections',[]):\n            for lab in section.get('implementation_labs',[]):report['errors'].extend(implementation_issues(lab))\n    report['valid'] = not report['errors']")
    wrapper=wrapper.replace("    report['valid'] = not report['errors']", "    from tools.pedagogy_quality import answer_support_report\n    report['answer_support']=answer_support_report(package)\n    report['errors'].extend(report['answer_support']['errors'])\n    report['valid'] = not report['errors']")
    text=base+wrapper+main+'\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'
    text=text.replace('info.get("role") == "course_config"','info.get("role") in {"course_config", "archive_container"}')
    assign(path,text)
    assign(portable/'schemas/study_package.schema.json',(ROOT/'tools/schemas/study_package.schema.json').read_text(encoding='utf-8'))
    assign(portable/'schemas/claim_evidence.schema.json',(ROOT/'tools/schemas/claim_evidence.schema.json').read_text(encoding='utf-8'))
    assign(ADAPTER/'runtime/requirements.lock',(ROOT/'requirements.lock').read_text(encoding='utf-8'))
    assign(ADAPTER/'runtime/requirements.txt','# Shared pinned rendering dependencies; generated from learning-protocol/uv.lock.\n-r requirements.lock\n')
    path=ADAPTER/'runtime/cli.py';text=path.read_text(encoding='utf-8')
    text=text.replace('empty list as "default 4 docs"','empty list as "one unified Study Guide"')
    assign(path,text)
    path=ADAPTER/'tests/test_path_first_e2e.py';text=path.read_text(encoding='utf-8')
    for name in ['Worked_Examples.docx','Revision_Companion.docx','Assessment_Companion.docx','generation_report.md']:
        text=text.replace('                "'+name+'",\n','')
    text=text.replace('                "build_report.json",','                "build_report.json",\n                "generation_report.md",\n                "visual_manifest.json",\n                "tutor_index.json",') if '"tutor_index.json"' not in text else text
    assign(path,text)
    assign(ADAPTER/'references/structured-reading.md',(ROOT/'docs/design/structured-reading-standard.md').read_text(encoding='utf-8'))
    manifest={'schema_version':'1.0','canonical_root':'learning-protocol','adapter_root':'skills/study-pack/runtime','shared_modules':{n:hashlib.sha256((ROOT/'tools'/n).read_bytes()).hexdigest() for n in shared+html},'policy':'Path-first entrypoints and source/schema checks are retained; default output is one unified Study_Guide.docx. The offline HTML guide renderer (tools/guide_html) and its coverage gate (tools/guide_coverage.py) are shared whole.'}
    assign(ADAPTER/'runtime/shared-renderer-manifest.json',json.dumps(manifest,indent=2)+'\n')
    return changes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true',help='write the changes into the adapter')
    parser.add_argument('--check',action='store_true',help='exit 1 when the adapter drifts from the canonical modules')
    args=parser.parse_args()
    if args.apply and args.check:parser.error('--apply and --check are exclusive')
    changes=prepare()
    if args.apply:
        for path,text in changes.items():
            if text is None:
                path.unlink()
                if path.parent!=ADAPTER/'runtime/tools' and not any(path.parent.iterdir()):path.parent.rmdir()
                continue
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(text.encode('utf-8'))
    print(json.dumps({'applied':args.apply,'changed':[p.relative_to(ROOT.parent).as_posix() for p in changes if changes[p] is not None],
                      'removed':[p.relative_to(ROOT.parent).as_posix() for p in changes if changes[p] is None]},indent=2))
    return 1 if args.check and changes else 0


if __name__=='__main__':raise SystemExit(main())
