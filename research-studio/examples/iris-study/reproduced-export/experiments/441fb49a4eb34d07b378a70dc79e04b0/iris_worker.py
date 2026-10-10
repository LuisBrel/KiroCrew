"""Reproducible, dependency-free, fixed Iris holdout study.

Only this reviewed program runs on the host. It accepts a bounded seed list and
holdout size, not user code, filenames, URLs, expressions or model parameters.
"""
from __future__ import annotations
import csv, hashlib, json, math, random, statistics, sys
from pathlib import Path


def validate_spec(spec):
    if not isinstance(spec,dict) or set(spec)!={'seeds','test_per_class'}:raise ValueError('Expected seeds and test_per_class only.')
    seeds=spec['seeds'];n=spec['test_per_class']
    if not isinstance(seeds,list) or not 1<=len(seeds)<=10 or any(type(s) is not int or not 0<=s<2**32 for s in seeds) or len(set(seeds))!=len(seeds):raise ValueError('Use 1–10 distinct 32-bit nonnegative integer seeds.')
    if type(n) is not int or not 5<=n<=25:raise ValueError('Hold out 5–25 observations per class.')
    return spec


def load_data(path):
    with path.open(newline='') as f:rows=list(csv.DictReader(f))
    expected={'sepal_length_cm','sepal_width_cm','petal_length_cm','petal_width_cm','species'}
    if len(rows)!=150 or any(set(r)!=expected for r in rows):raise ValueError('Unexpected dataset dimensions.')
    data=[]
    for i,row in enumerate(rows):
        x=[float(row[k]) for k in ('sepal_length_cm','sepal_width_cm','petal_length_cm','petal_width_cm')]
        if any(not math.isfinite(v) or v<=0 for v in x):raise ValueError('Measurements must be finite and positive.')
        if row['species'] not in ('setosa','versicolor','virginica'):raise ValueError('Unknown species.')
        data.append((i,x,row['species']))
    if any(sum(r[2]==s for r in data)!=50 for s in ('setosa','versicolor','virginica')):raise ValueError('Expected 50 samples per class.')
    return data


def train_parameters(train):
    # No reference to test rows. This boundary is exercised by adversarial tests.
    mu=[statistics.mean(r[1][i] for r in train) for i in range(4)]
    sd=[statistics.pstdev(r[1][i] for r in train) or 1.0 for i in range(4)]
    labels=sorted({r[2] for r in train})
    centroids={s:[statistics.mean((r[1][i]-mu[i])/sd[i] for r in train if r[2]==s) for i in range(4)] for s in labels}
    majority=min(labels,key=lambda s:(-sum(r[2]==s for r in train),s))
    return mu,sd,centroids,majority


def evaluate(data,seed,test_per_class):
    rng=random.Random(seed);train=[];test=[]
    labels=sorted({r[2] for r in data})
    for s in labels:
        group=[r for r in data if r[2]==s];rng.shuffle(group)
        test.extend(group[:test_per_class]);train.extend(group[test_per_class:])
    mu,sd,centroids,majority=train_parameters(train);predictions=[];confusion=[[0]*len(labels) for _ in labels]
    for rid,x,truth in sorted(test):
        z=[(x[i]-mu[i])/sd[i] for i in range(4)]
        pred=min(labels,key=lambda s:(sum((z[i]-centroids[s][i])**2 for i in range(4)),s))
        confusion[labels.index(truth)][labels.index(pred)]+=1
        predictions.append({'row_id':rid,'truth':truth,'predicted':pred})
    correct=sum(x['truth']==x['predicted'] for x in predictions);base=sum(r[2]==majority for r in test)
    return {'seed':seed,'train_ids':sorted(r[0] for r in train),'test_ids':sorted(r[0] for r in test),'training_means':mu,'training_scales':sd,'class_order':labels,'confusion':confusion,'predictions':predictions,'correct':correct,'test_n':len(test),'accuracy':correct/len(test),'majority_accuracy':base/len(test),'accuracy_difference':(correct-base)/len(test),'majority_label':majority}


def run(spec,path):
    validate_spec(spec);data=load_data(path);splits=[evaluate(data,s,spec['test_per_class']) for s in spec['seeds']]
    return {'dataset_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'protocol':'Stratified holdout by species; train-only standardization; Euclidean nearest class centroid; training-majority baseline; fixed seed list; no test-set hyperparameter selection.','splits':splits,'summary':{'splits':len(splits),'mean_accuracy':statistics.mean(s['accuracy'] for s in splits),'mean_majority_accuracy':statistics.mean(s['majority_accuracy'] for s in splits),'mean_difference':statistics.mean(s['accuracy_difference'] for s in splits),'minimum_accuracy':min(s['accuracy'] for s in splits),'maximum_accuracy':max(s['accuracy'] for s in splits)},'limitations':['Same small historical dataset across splits; results do not establish broad superiority.','Repeated holdouts overlap and are not independent replication; min/max are descriptive, not a confidence interval.','Species-balanced sampling makes the majority baseline weak; stronger alternative classifiers need separate predeclared comparisons.','Dataset version and row identity matter. No new data were collected.']}


if __name__=='__main__':
    try:
        raw=sys.stdin.buffer.read(20001)
        if len(raw)>20000:raise ValueError('Input too large.')
        spec=json.loads(raw)
        # The dataset path is fixed relative to the reviewed worker, including in exports.
        path=Path(__file__).resolve().parent/'iris.csv'
        if not path.exists():path=Path(__file__).resolve().parents[1]/'examples/iris-study/data/iris.csv'
        print(json.dumps(run(spec,path),sort_keys=True,allow_nan=False))
    except Exception as e:
        print(json.dumps({'error':type(e).__name__+': '+str(e)}),file=sys.stderr);sys.exit(1)
