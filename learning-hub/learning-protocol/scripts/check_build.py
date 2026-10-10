"""Single local/CI check entry for the committed learning compiler, no publication."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from contextlib import nullcontext
ROOT=Path(__file__).resolve().parents[1]


def run_stage(name,command,cwd,log,*,timeout=3600):
    # Each pytest invocation owns a fresh automatically cleaned sandbox.
    # It does not walk another project's shared pytest-of-user retention tree.
    pytest_run=command[1:3]==['-m','pytest']
    context=tempfile.TemporaryDirectory(prefix='lp-check-'+name+'-') if pytest_run else nullcontext(None)
    with context as temporary:
        actual=[*command,'--basetemp',str(Path(temporary)/'pytest')] if temporary else list(command)
        return subprocess.run(actual,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,timeout=timeout).returncode


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reproduce',action='store_true');p.add_argument('--office');p.add_argument('--all-courses',action='store_true');args=p.parse_args()
    py=sys.executable
    commands=[
      ('environment',[py,'tools/build_doctor.py'],ROOT),
      ('source-budget',[py,'tools/repository_budget.py','--report','output/_checks/source-budget.json'],ROOT),
      ('reading-layout',[py,'tools/audit_reading_layout.py'],ROOT),
      ('core',[py,'-m','pytest','-q','tests'],ROOT),
      ('portable',[py,'-m','pytest','-q','../skills/study-pack/tests'],ROOT),
      # The agents-repository skill catalog no longer carries these skills; the
      # Learning app declares them. Validate the bundled portable skill package.
      ('skill-package',[py,'-B','../skills/study-pack/scripts/validate_study_pack.py'],ROOT),
      ('package',[py,'scripts/validate_package.py'],ROOT),
      ('examples',[py,'tools/release_checks.py','examples'],ROOT),
      ('priority-content',[py,'tools/verify_priority_review.py'],ROOT),
      ('implementations',[py,'tools/verify_implementation_labs.py'],ROOT),
      ('studios',[py,'tools/verify_annotated_studios.py'],ROOT),
    ]
    if args.reproduce: commands.append(('repeatability',[py,'tools/verify_rebuild.py','--report','output/_checks/reproducibility.json'],ROOT))
    if args.office or args.all_courses:
        selected=[] if args.all_courses else ['introduction_to_computer_vision','python_zero_to_ml_ai','german_a1_b2_researched']
        build_command = [py, 'tools/rebuild_unified_guides.py', *selected]
        if args.office:
            build_command.extend(['--render', '--office', args.office])
        commands.append(('build-render' if args.office else 'build', build_command, ROOT))
    results=[];directory=ROOT/'output/_checks';directory.mkdir(parents=True,exist_ok=True)
    for name,command,cwd in commands:
        print('CHECK',name,flush=True)
        try:
            with (directory/(name+'.log')).open('w',encoding='utf-8') as log:
                code=run_stage(name,command,cwd,log)
        except subprocess.TimeoutExpired:
            code=124
            with (directory/(name+'.log')).open('a',encoding='utf-8') as log:
                log.write('\nStage exceeded its timeout.\n')
        except OSError as exc:
            code=127
            with (directory/(name+'.log')).open('a',encoding='utf-8') as log:
                log.write('\nStage could not start: '+str(exc)+'\n')
        results.append({'stage':name,'returncode':code,'passed':code==0})
        if code: print((directory/(name+'.log')).read_text()[-4000:],flush=True)
    # Synchronization is a check, not an implicit rewrite during CI.
    sys.path.insert(0,str(ROOT))
    sync_error = None
    try:
        from tools.sync_portable_visuals import prepare
        drift=[str(x.relative_to(ROOT.parent)) for x in prepare()]
    except (OSError, ValueError, ImportError, SyntaxError) as exc:
        drift=[]
        sync_error=type(exc).__name__+': '+str(exc)
    report={'passed':all(x['passed'] for x in results) and not drift and sync_error is None,'stages':results, 'sync_error':sync_error, 'all_courses_requested':args.all_courses, 'render_requested':bool(args.office), 'reproducibility_requested':args.reproduce,'portable_drift':drift,'learner_state_changed':False}
    (directory/'check-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
