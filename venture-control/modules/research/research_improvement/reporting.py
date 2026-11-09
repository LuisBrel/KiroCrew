"""Render verified run evidence as HTML/CSV/JSON artifact proposals, not a dashboard.

No remote calls or native artifact identities. Native save/update/version readback
remains with the existing owner-admitted KiroCrew Artifact interface.
"""
from __future__ import annotations
import csv
import hashlib
import html
import io
import json
from pathlib import Path
import time
from storage import StorageError,QuotaError,read,relative,fingerprint,digest,atomic,encoded,exact_path
import os

def safe_csv(value):
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')):
        return "'"+value
    return value

def cell(value):return 'Unavailable' if value is None else html.escape(str(value))

def build(store,run_id):
    rr=store.run_root(run_id);m=store.meta(run_id)
    if not m['sealed']:raise StorageError('Seal completed evidence before exporting a report')
    manifest=read(rr/'manifest.json')
    if digest(manifest)!=m['manifest_sha256']:raise StorageError('Manifest changed')
    rel='report.json';fp=fingerprint(relative(rr/'data',rel),store.config['max_run_bytes'])
    if fp!=manifest['files'].get(rel):raise StorageError('Measured report changed')
    report=read(rr/'data'/rel);rows=[]
    for candidate in report.get('development',[]):
        for pair in candidate['paired']:
            ev=pair['candidate'];rows.append([candidate['id'],pair['seed'],'development',
                ev['metrics']['1']['accuracy'],ev['metrics']['0']['accuracy'],ev['inference']['p50_ms'],ev['inference']['p95_ms']])
    for pair in report.get('heldout',[]):
        for arm in ('baseline','candidate'):
            ev=pair[arm];rows.append([arm,pair['seed'],'heldout',ev['metrics']['1']['accuracy'],ev['metrics']['0']['accuracy'],
                ev['inference']['p50_ms'],ev['inference']['p95_ms']])
    if digest(m['scope'])!=manifest['scope_sha256']:raise StorageError('Source scope changed')
    telemetry=[]
    observed={p.name for p in (rr/'telemetry').glob('*')}
    if observed!=set(manifest['telemetry_files']):raise StorageError('Telemetry set changed')
    for filename,expected in manifest['telemetry_files'].items():
        if fingerprint(relative(rr/'telemetry',filename),store.config['max_run_bytes'])!=expected:
            raise StorageError('Telemetry evidence changed')
    for path in sorted((rr/'telemetry').glob('*.summary.json')):
        s=read(path);telemetry.append([path.name.removesuffix('.summary.json'),s.get('samples'),
            s.get('owned_cpu_seconds_lower_bound'),s.get('sampled_peak_owned_rss_bytes_sum'),s.get('gpu_status')])
    events=read(rr/'timeline.json');previous='0'*64
    for i,e in enumerate(events):
        if e['sequence']!=i+1 or e['previous']!=previous or digest({k:v for k,v in e.items() if k!='sha256'})!=e['sha256']:
            raise StorageError('Timeline changed')
        previous=e['sha256']
    prefix=manifest['timeline_prefix_length']
    if len(events)<prefix or (events[prefix-1]['sha256'] if prefix else '0'*64)!=manifest['timeline_prefix_sha256']:
        raise StorageError('Sealed timeline prefix changed')
    headers=['Candidate','Seed','Split','Target accuracy','Retention accuracy','Warm forward p50 ms','Warm forward p95 ms']
    def table(head,data,caption):
        return '<table><caption>'+cell(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+cell(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+cell(x)+'</td>' for x in row)+'</tr>' for row in data)+'</tbody></table>'
    store.check()
    usage=manifest.get('storage_at_seal',{'logical_bytes':None});body=table(headers,rows,'Candidate and baseline measurements')
    body+=table(['Job','Samples','CPU seconds (lower bound)','Sampled RSS bytes (sum)','GPU coverage'],telemetry,'Resource observations—not theoretical estimates')
    body+=table(['Sequence','UTC time','Event'],[[e['sequence'],time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(e['utc_seconds'])),e['event']] for e in events],'Execution and retention timeline')
    document='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>Research experiment evidence</title><style>body{font:16px/1.6 system-ui;margin:0;background:#f5f6f8;color:#15232c}main{max-width:1150px;margin:32px auto;padding:28px;background:white}h1{font-size:2rem;line-height:1.2}h2{font-size:1.3rem}table{border-collapse:collapse;width:100%;margin:28px 0;display:block;overflow:auto}caption{text-align:left;font-weight:bold;padding:10px 0}th,td{padding:9px 12px;border-bottom:1px solid #dde3e6;text-align:left;white-space:nowrap}th{background:#edf2f5}code{overflow-wrap:anywhere}aside{padding:16px;background:#fff4db;border-left:4px solid #ad7513}footer{font-size:.85rem;color:#4b5b68}@media(max-width:650px){main{margin:0;padding:16px}h1{font-size:1.6rem}}</style><main>'''
    document+='<p>RESEARCH / LOCAL EVIDENCE EXPORT</p><h1>'+cell(run_id)+'</h1><aside>Not a live dashboard. Not yet saved to native KiroCrew Artifacts or Knowledge. Synthetic-model evidence; no production promotion.</aside>'
    document+='<p>Protocol: <code>'+cell(report['plan_sha256'])+'</code><br>Verdict: '+cell(report['verdict']['status'])+'<br>Store usage at seal: '+cell(usage['logical_bytes'])+' logical bytes.</p>'+body
    document+='<h2>Interpretation limits</h2><p>Training accuracy, retention, latency and resource use are different measurements. Warm one-token forward latency is not generation throughput. Sampled RSS can miss spikes and double-count shared pages. Unavailable GPU/MLX observations are not zero usage. Development data selected the finalist; held-out data did not.</p><footer>Versioned evidence proposal. Source results and timeline identities retained. No scripts or external resources.</footer></main></html>'
    out=io.StringIO();writer=csv.writer(out);writer.writerow(headers);writer.writerows([[safe_csv(x) for x in row] for row in rows])
    return document,out.getvalue(),{'run_id':run_id,'manifest_sha256':m['manifest_sha256'],'plan_sha256':report['plan_sha256'],
        'candidate_rows':rows,'telemetry_rows':telemetry,'timeline_head':previous,'native_artifact':None}

def export_report(store,run_id):
    rr=store.run_root(run_id)
    with store.locked(),store.locked(rr/'.lease'):
        html_text,csv_text,summary=build(store,run_id)
        content_hash=hashlib.sha256(html_text.encode()).hexdigest();dest=exact_path(rr/'exports')
        proposal={'kind':'html','name':'Experiment '+run_id,'content':html_text,
                  'source_content_sha256':content_hash,'native_slug':None,'native_version':None,'saved':False}
        documents={content_hash+'.html':html_text.encode(),content_hash+'.csv':csv_text.encode(),
                   content_hash+'.comparison.json':encoded(summary),
                   'artifact-proposal.json':encoded(proposal),'comparison.json':encoded(summary)}
        to_write={}
        for filename,raw in documents.items():
            if len(raw)>8*1024*1024:raise QuotaError('Export size budget exceeded')
            path=exact_path(dest/filename)
            if path.exists():
                if fingerprint(path,8*1024*1024)['sha256']==hashlib.sha256(raw).hexdigest():continue
                if filename not in ('artifact-proposal.json','comparison.json'):raise StorageError('Export collision')
            to_write[filename]=raw
        # Reserve the full write volume conservatively, including atomic temporaries.
        usage=store.check(run_id);needed=sum(len(b) for b in to_write.values())
        if (usage['run_logical_bytes']+needed>store.config['max_run_bytes'] or
            usage['logical_bytes']+needed+sum(store.reservations().values())>store.config['max_bytes'] or
            usage['filesystem_free_bytes']-needed<store.config['min_free_bytes']):
            raise QuotaError('Report export would exceed available storage budget')
        dest.mkdir(exist_ok=True,mode=0o700)
        for filename,raw in to_write.items():
            path=dest/filename
            if filename in ('artifact-proposal.json','comparison.json'):
                atomic(path,json.loads(raw))
            else:
                with path.open('xb') as f:
                    f.write(raw);f.flush();os.fsync(f.fileno())
        store.check(run_id)
        return {'content_sha256':content_hash,'html':str(dest/(content_hash+'.html')),'csv':str(dest/(content_hash+'.csv')),'native_saved':False}
