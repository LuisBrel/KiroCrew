#!/usr/bin/env python3
"""Create an isolated executed Iris capstone, without model calls or learning credit.

Defaults to a preview. --run creates NEW home and output directories, executes
only the shipped fixed worker, and writes a traceable example manuscript/export.
It never modifies a user's existing projects or installs software.
"""
from __future__ import annotations
import argparse,asyncio,hashlib,json,sys,uuid,zipfile,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.store import Store
from backend.engine import Engine
from backend.jobs import Jobs
from backend.exports import project_zip,manuscript_html,check_manuscript
from backend.common import require,StudioError,dumps

SPEC={'seeds':[11,42,1936],'test_per_class':15}

async def build(home: Path,output: Path) -> dict:
    home=home.expanduser().absolute();output=output.expanduser().absolute()
    require(not home.exists() and not home.is_symlink(),'home_exists','The example requires a new, nonexistent data home.')
    require(not output.exists() and not output.is_symlink(),'output_exists','The example requires a new, nonexistent output directory.')
    require(not output.is_relative_to(home) and not home.is_relative_to(output),'overlapping_paths','Home and export directories must not overlap.')
    store=Store(home);engine=Engine(store)
    p=store.create('Iris: a reproducible baseline study','Under three fixed stratified holdouts of this Iris data version, how does train-standardized nearest-centroid accuracy compare with a training-majority baseline?','computational',uuid.uuid4().hex)['project'];pid=p['id']
    def command(action,payload):
        return engine.command(pid,action,payload,expected=store.project_get(pid)['revision'],key=uuid.uuid4().hex)['result']
    source=command('source.save',{'title':'Iris dataset: UCI repository metadata','url':'https://archive.ics.uci.edu/dataset/53/iris','doi':'10.24432/C56C76','access':'metadata','license':'CC BY 4.0 per UCI; attribution and transport provenance bundled.','limitations':'Bibliographic metadata does not verify this implementation. Dataset bytes were transported from the installed scikit-learn 1.8.0 distribution, not directly downloaded from UCI during the build.'})
    protocol=command('protocol.save',{'content':'Freeze seeds 11, 42 and 1936. Within each species, choose 15 of 50 rows as test rows and use the other 35 as training rows. Fit four means and population standard deviations on training rows only. Transform train and test with those same quantities. Fit one centroid per species and predict the nearest Euclidean centroid. Compare with the majority training label, resolving ties in fixed class order. Primary outcome: held-out accuracy for each split and descriptive mean difference. Do not tune from the test results. Preserve all predictions, row IDs, training statistics and dataset/code hashes.','primary_outcome':'Accuracy difference (nearest centroid minus training-majority baseline), per fixed split; descriptive mean across splits.','stopping_rule':'Run exactly the three declared seeds once. Stop on validation or execution failure; record any further experiments as amendments.'})
    jobs=Jobs(store)
    try:
        plan=command('job.plan',{'kind':'iris','spec':SPEC})
        job=command('job.start',{'plan_id':plan['id'],'plan_hash':plan['hash'],'confirm':True})
        await jobs.launch(pid,job['id'])
        task=jobs.tasks.get(job['id'])
        if task:await asyncio.wait_for(asyncio.shield(task),40)
        end=jobs.get(pid,job['id']);require(end['status']=='completed','example_failed','The fixed capstone did not complete.')
        run=store.record_get(pid,end['outputs'][0]);summary=run['output']['summary']
        claim=command('claim.save',{'statement':f"For seeds {SPEC['seeds']} on this pinned Iris version, mean nearest-centroid accuracy was {summary['mean_accuracy']:.6f}, compared with {summary['mean_majority_accuracy']:.6f} for the training-majority baseline.",'source_ids':[],'run_ids':[run['id']],'limitations':'Descriptive repeated holdouts on one small historical dataset; not independent replications, a confidence interval, or general superiority.','relation':'proposed'})
        rows='\n'.join(f"| {s['seed']} | {len(s['train_ids'])} | {s['test_n']} | {s['correct']} | {s['accuracy']:.6f} | {s['majority_accuracy']:.6f} | {s['accuracy_difference']:.6f} |" for s in run['output']['splits'])
        sections={
            'title':'A traceable nearest-centroid comparison on a fixed Iris dataset version',
            'abstract':f"This educational reproducibility study compares a train-standardized nearest-centroid classifier with a training-majority baseline on three predeclared stratified holdouts of a pinned Iris dataset. Mean held-out accuracies were {summary['mean_accuracy']:.6f} and {summary['mean_majority_accuracy']:.6f}, respectively. The descriptive mean difference was {summary['mean_difference']:.6f}. These repeated holdouts overlap; their range is not a confidence interval and they are not independent replications. The contribution here is an inspectable workflow, not a new algorithm or discovery.",
            'introduction':'Reliable comparison requires a specified target, baseline, measurement and scope. The research question concerns only the declared splits of this dataset version. A simple baseline makes the implementation easy to audit, but does not establish competitiveness with stronger classifiers. The learning objectives are to explain train/test separation, reproduce the result, trace a reported number to an execution, and identify limits of generalization.',
            'related_work':f"Dataset identity and licensing are referenced to UCI Iris, DOI 10.24432/C56C76 [@source_{source['id']}]. Exact acquisition and transformation provenance is recorded with the dataset. This example does not claim to reproduce the original Fisher analysis or an exhaustive literature review.",
            'methods':protocol['content']+'\n\nFor feature j, let mu_j = sum of training x_ij divided by training count. Let s_j = sqrt(sum of training (x_ij-mu_j)^2 / training count). Transform z_ij=(x_ij-mu_j)/s_j, using the same training-derived values for test rows. A zero scale is replaced by one. Each class centroid is the mean of its transformed training rows. Prediction minimizes the sum over j of (z_j-centroid_kj)^2; ties use fixed class order. Accuracy = correct predictions / test count. Difference = classifier accuracy minus baseline accuracy. No statistical significance test is asserted.\n\nTrain-only behavior has a regression test: modifying held-out measurements must not change fitted training means or scales.',
            'results':'| Seed | Training rows | Test rows | Correct | Centroid accuracy | Majority accuracy | Difference |\n|---|---|---|---|---|---|---|\n'+rows+f"\n\nMean accuracy: {summary['mean_accuracy']:.6f}. Descriptive range: {summary['minimum_accuracy']:.6f}–{summary['maximum_accuracy']:.6f}. Mean baseline accuracy: {summary['mean_majority_accuracy']:.6f}. Mean difference: {summary['mean_difference']:.6f}. Each value comes from the linked executed record; every prediction and split membership is preserved.",
            'discussion':'The classifier exceeded the deliberately weak balanced-class majority baseline on the declared splits. This supports the limited recorded comparison, not universal superiority. Alternative explanations and extensions include split sensitivity, data-version differences, feature selection, and stronger baselines. Testing any extension requires a new explicit plan; inspecting test results must not retroactively redefine the original protocol.',
            'limitations':' '.join(run['output']['limitations'])+' The candidate splits use the same historical data, and reported descriptive means do not quantify uncertainty for a new population. The dataset is small and not a validation of this application’s teaching effectiveness. No human expert review or journal acceptance is claimed.',
            'contributions':'The shipped example specifies a protocol, implements a transparent baseline comparison, records execution provenance and supplies an export that can be rerun. It contributes an instructional demonstration, not a new scientific method. Reader work and assessments are intentionally left uncompleted.',
            'disclosures':'This example manuscript and instructional material were authored with AI assistance during application development. The numerical results are outputs of the bundled Python implementation, not generated model guesses. No learner competence was assessed and no real-model research run or publication submission occurred. Review scientific claims and the target venue’s current policies before adapting the text.'}
        for section,content in sections.items():
            row=command('manuscript.save',{'section':section,'content':content,'claim_ids':[claim['id']] if section in ('abstract','results','discussion') else [],'run_ids':[run['id']] if section in ('methods','results') else []})
            store.mutate(pid,'example.authorship',{},lambda tx,row=row:tx.update(row['id'],dict(row,origin='bundled AI-assisted teaching example, not learner-authored',status='example draft; needs independent review')))
        command('note.save',{'content':'Next action for the learner: explain why fitting the scaler on all rows would change the evaluation conditions. Then reproduce a prediction by hand and defend a narrower conclusion. Do not award yourself independent credit for running this supplied example.','kind':'next_action'})
        snap=store.snapshot(pid);blob=project_zip(store,pid,False)
        output.mkdir(parents=True,mode=0o700)
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            # Archive was generated from fixed application paths, not user filenames.
            for name in archive.namelist():
                target=output/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(name))
        result={'project_id':pid,'data_home':str(home),'export_directory':str(output),'execution_status':end['status'],'summary':summary,'dataset_sha256':run['output']['dataset_sha256'],'code_sha256':run['code_sha256'],'learning_phase':snap['project']['phase'],'learner_credit_awarded':False,'model_calls':end['calls'],'validation':check_manuscript(snap),'review_status':'Example only. Semantic review remains unperformed.'}
        (output/'example-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
        return result
    finally:await jobs.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    if not args.run:
        print(json.dumps({'preview':True,'home':str(args.home),'output':str(args.output),'fixed_experiment':SPEC,'model_calls':0,'action':'Add --run to create NEW directories and execute the fixed study.'},indent=2));return
    try:print(json.dumps(asyncio.run(build(args.home,args.output)),indent=2))
    except (OSError,StudioError,ValueError) as e:parser.exit(1,str(e)+'\n')
if __name__=='__main__':main()
