"""Synthetic format fixtures ONLY. White PNGs are not app captures or design approval evidence."""
from __future__ import annotations
import copy,json,struct,zlib
from datetime import datetime,timezone
from pathlib import Path
from kitlib import KIT_ROOT,load,sha,tree_digest,write_json

def png_bytes():
    def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    # Valid tiny white test image. Never use as real UI evidence.
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',120,120,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\x00'+b'\xff'*360)*120))+chunk(b'IEND',b'')

def fixture(repo,policy,scope='task',source=KIT_ROOT,reviewer='Synthetic Reviewer'):
    matrix=copy.deepcopy(load(source/'design/review-matrix.json'))
    screens=copy.deepcopy(load(source/'design/screen-contracts.json'))
    # In isolated release FORMAT tests only, model hypothetical fully implemented one-state screens.
    if scope=='release':
        for s in screens['screens']:s['implemented']='implemented';s['states']=['fixture']
        selected=matrix['required_screen_ids']
    else:selected=['jobs']
    write_json(policy/'design/review-matrix.json',matrix);write_json(policy/'design/screen-contracts.json',screens)
    sm={s['id']:s for s in screens['screens']}
    when=datetime.now(timezone.utc).isoformat();states={s:[sm[s]['states'][0]] for s in selected}
    captures=[]
    for screen in selected:
        for scenario in matrix['required_scenarios']:
            base=repo/'.local/visual-fixture'/screen/scenario['id'];base.mkdir(parents=True,exist_ok=True)
            picture=base/'not-a-real-app.png';picture.write_bytes(png_bytes())
            notes=base/'synthetic-notes.md';notes.write_text('SYNTHETIC FORMAT TEST ONLY. No device was run. These notes and this image only exercise metadata validation and do not certify a real interface.\n')
            captures.append({'scenario_id':scenario['id'],'screen_id':screen,'state':states[screen][0],'device':'Synthetic device','os':'Synthetic 26','sdk':'Synthetic 26','build':'TEST-1','settings_origin':'system','captured_at':when,'notes':'Synthetic fixture only; no app render, settings or interaction was actually tested.','artifacts':[{'path':str(picture.relative_to(repo)),'sha256':sha(picture),'kind':'screenshot'},{'path':str(notes.relative_to(repo)),'sha256':sha(notes),'kind':'manual_notes'}]})
    return {'schema_version':1,'scope':scope,'candidate':{'repo_root':str(repo.resolve()),'commit':'a'*40,'build':'TEST-1','source_tree_sha256':tree_digest(repo)},'reviewer':reviewer,'reviewed_at':when,'decision':'pass','provenance':'native_runtime_review','screen_ids':selected,'states':states,'criteria':[{'id':x,'status':'pass','notes':'Synthetic format-only assertion, not real design review.'} for x in matrix['required_criteria']],'issues':[],'captures':captures,'test_only':'This record asserts mock conditions solely for validator tests. NEVER reuse as release evidence.'}
