"""Reviewed experiment -> native Artifact -> Knowledge import adapter.

No default gateway, token lookup, global store, SQLite or network client. A host
owner-route supplies the admitted native ports; this module cannot grant them.
Ordinary experiment execution only builds previews. Publication is explicit.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Protocol


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)


def sha(raw):return hashlib.sha256(raw.encode() if isinstance(raw,str) else raw).hexdigest()


def preview(report):
    """Allowlist a small durable result, not raw corpora, checkpoints or histories."""
    if not isinstance(report,dict) or report.get('schema')!='venture.model-study-result.v1' or report.get('classification')!='synthetic-no-private-data':
        raise ValueError('Only the reviewed synthetic result format is supported')
    plan=report.get('plan_sha256')
    if not isinstance(plan,str) or not re.fullmatch('[0-9a-f]{64}',plan):raise ValueError('Missing exact experiment identity')
    verdict=report['verdict']
    if verdict.get('promotion_authorized') is not False:raise ValueError('Result cannot authorize promotion')
    if verdict.get('status') not in {'eligible-for-independent-review','rejected-by-fixed-gates','no-development-finalist'}:
        raise ValueError('Unrecognized evidence verdict')
    rows=[]
    for pair in report['heldout']:
        seed=pair['seed']
        if type(seed) is not int or not 0<=seed<2**31:raise ValueError('Invalid seed')
        row={'seed':seed, 'checkpoints':{}}
        for which in ('baseline','candidate'):
            ev=pair[which]
            if ev['data_split']!='heldout':raise ValueError('Not held-out evidence')
            checkpoint=ev.get('base_checkpoint_sha256')
            if not isinstance(checkpoint,str) or not re.fullmatch('[0-9a-f]{64}',checkpoint):raise ValueError('Checkpoint lineage missing')
            row['checkpoints'][which]=checkpoint
            summary={}
            for fam in ('0','1'):
                m=ev['metrics'][fam]
                if type(m['accuracy']) not in (int,float) or not math.isfinite(m['accuracy']) or not 0<=m['accuracy']<=1 or type(m['n']) is not int or not 1<=m['n']<=10000:
                    raise ValueError('Invalid measured result')
                summary[fam]={'accuracy':m['accuracy'],'n':m['n']}
            row[which]=summary
        rows.append(row)
    if len(rows)>16:raise ValueError('Publication result too large')
    anchors={k:report.get('study',{}).get(k) for k in ('worker_sha256','broker_sha256')}
    anchors['heldout_sha256']=report.get('datasets',{}).get('test',{}).get('sha256')
    if any(not isinstance(v,str) or not re.fullmatch('[0-9a-f]{64}',v) for v in anchors.values()):raise ValueError('Evaluator/data provenance missing')
    summary={'schema':'venture.reviewed-experiment-summary.v1','plan_sha256':plan,
             'model_family':'tiny-context-lm-v1','anchors':anchors,'evidence':'real-gradient-training-on-synthetic-data',
             'heldout_results':rows,'verdict':verdict['status'],'promoted':False,
             'limitations':['No pretrained foundation model was trained.',
                            'No generalized RSI or live agent capability gain demonstrated.',
                            'Heldout is split/phase-isolated, not physically hidden from the local operator.',
                            'Scores are descriptive; future independent replication is required.']}
    text=canonical(summary)
    digest=sha(text)
    return {'schema':'venture.publication-preview.v1','content_sha256':digest,
            'artifact':{'slug':'venture-study-'+digest[:24], 'name':'Venture synthetic model experiment',
                        'kind':'json','content':text,'tags':['venture','experiment','synthetic','unpromoted']},
            'destination':'native-artifacts-and-owner-reviewed-knowledge',
            'published':False}


def validate_preview(packet):
    if not isinstance(packet,dict) or set(packet)!={'schema','content_sha256','artifact','destination','published'}:
        raise ValueError('Unexpected publication fields')
    if packet['schema']!='venture.publication-preview.v1' or packet['published'] is not False or packet['destination']!='native-artifacts-and-owner-reviewed-knowledge':
        raise ValueError('Invalid publication state')
    a=packet['artifact']
    if not isinstance(a,dict) or set(a)!={'slug','name','kind','content','tags'} or a['kind']!='json' or not isinstance(a['content'],str) or len(a['content'])>64000:
        raise ValueError('Invalid artifact proposal')
    if a['name']!='Venture synthetic model experiment' or a['tags']!=['venture','experiment','synthetic','unpromoted']:
        raise ValueError('Unexpected unreviewed artifact metadata')
    digest=sha(a['content'])
    if packet['content_sha256']!=digest or a['slug']!='venture-study-'+digest[:24]:raise ValueError('Proposal changed since preview')
    # Reconstructing from allowlisted evidence prevents arbitrary extra data or
    # instructions from entering a persisted publication packet unnoticed.
    content=json.loads(a['content'])
    if set(content)!={'schema','plan_sha256','model_family','anchors','evidence','heldout_results','verdict','promoted','limitations'} or content['promoted'] is not False:
        raise ValueError('Unreviewed summary shape')
    return a


def artifact_ref(artifact, expected):
    if not isinstance(artifact,dict) or artifact.get('slug')!=expected['slug'] or type(artifact.get('version')) is not int or artifact['version']<1 or artifact.get('content')!=expected['content'] or artifact.get('kind')!='json':
        raise ValueError('Native artifact readback does not match exact reviewed content')
    return {'slug':artifact['slug'],'version':artifact['version'],'content_sha256':sha(artifact['content'])}


def knowledge_bundle(packet, reference):
    """Wire shape matches Core KnowledgeStore import and existing Learning export.

    IDs below are deterministic proposed graph identities, not fabricated host
    run IDs. Version-specific native artifact linkage is retained as provenance.
    """
    a=validate_preview(packet); d=packet['content_sha256'];prefix='venture-exp-'+d
    expected={'slug':a['slug'],'version':reference.get('version'),'content_sha256':d}
    if reference!=expected or type(reference['version']) is not int or reference['version']<1:
        raise ValueError('Unverified artifact reference')
    source=prefix+'-source';item=prefix+'-report';exp=prefix+'-experiment';model=prefix+'-model'
    hypothesis=prefix+'-hypothesis';dataset=prefix+'-dataset';evaluator=prefix+'-evaluator';base=prefix+'-baseline'
    summary=json.loads(a['content'])
    content='LOCAL SYNTHETIC EXPERIMENT; NOT A PRODUCTION OR GENERAL RSI RESULT\n'+a['content']+'\nNative artifact: '+canonical(reference)
    return {
      'sources':[{'id':source,'name':'Venture reviewed experiment','source_type':'upload',
                  'uri':'upload://venture-experiments/'+d,
                  'properties':canonical({'artifact':reference,'plan_sha256':summary['plan_sha256']}),'sync_status':'synced'}],
      'items':[{'id':item,'title':'Tiny-model experiment: '+summary['verdict'],'content':content,
                'item_type':'document','source_id':source,'namespace':'venture-reviewed-experiments',
                'tags':canonical(['experiment','synthetic','unpromoted']),'status':'active'}],
      'entities':[{'id':exp,'name':'Experiment '+d[:12],'entity_type':'experiment','description':summary['verdict'],'aliases':'[]'},
                  {'id':model,'name':'Tiny context model in '+d[:12],'entity_type':'model',
                   'description':'Candidate checkpoints are linked in the measured report; not a foundation model','aliases':'[]'},
                  {'id':base,'name':'Baseline in '+d[:12],'entity_type':'model','description':'Locally trained scratch baseline; exact hashes in report','aliases':'[]'},
                  {'id':hypothesis,'name':'Continuation hypothesis '+d[:12],'entity_type':'hypothesis','description':'More target-task training with replay may improve target accuracy while retaining echo behavior. Limited synthetic evidence only.','aliases':'[]'},
                  {'id':dataset,'name':'Heldout data '+summary['anchors']['heldout_sha256'][:12],'entity_type':'dataset','description':'Synthetic, example-disjoint evaluation; not a secret production benchmark','aliases':'[]'},
                  {'id':evaluator,'name':'Evaluator '+summary['anchors']['worker_sha256'][:12],'entity_type':'software','description':'Exact worker-source hash: '+summary['anchors']['worker_sha256'],'aliases':'[]'}],
      'relations':[{'id':prefix+'-uses','source_id':exp,'target_id':model,'relation_type':'uses',
                    'description':'Measured baseline and continuation on split-disjoint synthetic data','source_item_id':item},
                   {'id':prefix+'-from','source_id':model,'target_id':base,'relation_type':'depends_on','description':'Fine-tuning loads exact local baseline tensor checkpoints','source_item_id':item},
                   {'id':prefix+'-tests','source_id':exp,'target_id':hypothesis,'relation_type':'tests','description':'Bounded hypothesis test, not a universal claim','source_item_id':item},
                   {'id':prefix+'-data','source_id':exp,'target_id':dataset,'relation_type':'uses','description':'Finalist evaluation after development selection','source_item_id':item},
                   {'id':prefix+'-eval','source_id':exp,'target_id':evaluator,'relation_type':'uses','description':'Same frozen evaluation worker for baseline and candidate','source_item_id':item}],
      'mentions':[{'item_id':item,'entity_id':exp,'context':'Local experimental evidence'},
                  {'item_id':item,'entity_id':model,'context':'Synthetic next-token inference'}],
    }


class NativePorts(Protocol):
    """Implement with the existing admitted owner session, never another identity.

    Artifact operations correspond to Core's artifact_save/get and knowledge
    import to the existing validated KnowledgeStore/owner import route. No new
    ctx port or HTTP endpoint is implied by these Python method names.
    """
    async def authorize(self, action: str, exact_digest: str) -> bool: ...
    async def artifact_get(self, slug: str) -> dict | None: ...
    async def artifact_save(self, **payload) -> dict: ...
    async def knowledge_import(self, bundle: dict) -> dict: ...
    async def knowledge_item(self, identity: str) -> dict | None: ...


async def publish(packet, native: NativePorts):
    """Fail-closed, repeatable publication; no silent fallback/global-store access.

    If a call fails after artifact creation, it remains retained. Retry reads and
    verifies the deterministic slug before attempting Knowledge import. Core's
    immutable bundle IDs provide deduplication. This is NOT a distributed atomic
    transaction; callers must retain the exception and retry only after inspection.
    """
    a=validate_preview(packet)
    if await native.authorize('publish-experiment-artifact',packet['content_sha256']) is not True:
        raise PermissionError('Native owner approval absent')
    found=await native.artifact_get(a['slug'])
    if found is None:
        await native.artifact_save(**a)
        found=await native.artifact_get(a['slug'])
    reference=artifact_ref(found,a)
    bundle=knowledge_bundle(packet,reference); bundle_hash=sha(canonical(bundle))
    if await native.authorize('publish-experiment-knowledge',bundle_hash) is not True:
        raise PermissionError('Separate Knowledge publication approval absent; artifact retained')
    receipt=await native.knowledge_import(bundle)
    if not isinstance(receipt,dict) or receipt.get('error'):
        raise ValueError('Native import returned no usable receipt')
    actual=await native.knowledge_item(bundle['items'][0]['id'])
    expected=bundle['items'][0]
    if not isinstance(actual,dict) or any(actual.get(k)!=expected[k] for k in ('id','source_id','content')):
        raise ValueError('Knowledge readback mismatch; not publication success')
    return {'schema':'venture.native-publication-receipt.v1','artifact':reference,
            'knowledge_item_id':actual['id'],'knowledge_source_id':actual['source_id'],
            'knowledge_import_result':receipt,'bundle_sha256':bundle_hash,
            'readback_matched':True,'production_promotion_authorized':False}
