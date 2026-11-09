"""Owner-managed external experiment storage. No scheduler or native approval store.

POSIX single-writer/lease locks, bounded inventory, reservations and explicit
content-bound quarantine/purge. Limits are sampled, NOT OS filesystem quotas.
"""
from __future__ import annotations
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import time
import uuid

SCHEMA = 'venture.external-storage.v1'
MAX_JSON = 8 * 1024 * 1024
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,79}\Z')

class StorageError(ValueError): pass
class QuotaError(StorageError): pass

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()

def digest(value): return hashlib.sha256(encoded(value)).hexdigest()

def name(value):
    if not isinstance(value, str) or not ID.fullmatch(value): raise StorageError('Invalid simple identity')
    return value

def exact_path(value):
    p = Path(value).expanduser().absolute()
    if p.resolve() != p: raise StorageError('Symlink or ambiguous path is forbidden')
    return p

def relative(root, rel):
    if not isinstance(rel,str) or not rel or any(p in ('', '.', '..') for p in rel.split('/')) or '\\' in rel or ':' in rel:
        raise StorageError('Invalid relative path')
    p = exact_path(root / rel)
    if not p.is_relative_to(root): raise StorageError('Path escapes managed root')
    return p

def read(path):
    path = exact_path(path)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), 'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise StorageError('Not a regular file')
        raw = f.read(MAX_JSON+1)
    if len(raw)>MAX_JSON: raise StorageError('Metadata exceeds read bound')
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise StorageError('Duplicate JSON key')
            out[k]=v
        return out
    def bad(_): raise StorageError('Nonfinite JSON')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)

def atomic(path, value):
    path = exact_path(path); raw=encoded(value)
    if len(raw)>MAX_JSON: raise StorageError('Metadata exceeds write bound')
    fd,tmp = tempfile.mkstemp(prefix='.write-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
        os.chmod(tmp,0o600); os.replace(tmp,path)
        parent_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(parent_fd)
        finally:os.close(parent_fd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def fingerprint(path, cap):
    path=exact_path(path); before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>cap:
        raise StorageError('File is linked, special, or exceeds the budget')
    h=hashlib.sha256(); n=0
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        opened=os.fstat(f.fileno())
        if (opened.st_ino,opened.st_dev)!=(before.st_ino,before.st_dev): raise StorageError('File changed during opening')
        for chunk in iter(lambda:f.read(1024*1024),b''):
            n+=len(chunk)
            if n>cap: raise StorageError('File grew past limit')
            h.update(chunk)
        after=os.fstat(f.fileno())
    if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise StorageError('File changed during inventory')
    return {'sha256':h.hexdigest(),'bytes':n,'mtime_ns':before.st_mtime_ns}

def inventory(root, max_files=20000):
    """Count logical/allocated bytes; never follow symlinks, mounts or hardlinks."""
    root=exact_path(root); device=root.stat().st_dev; logical=allocated=count=0
    pending=[root]
    while pending:
        folder=pending.pop()
        for p in folder.iterdir():
            s=p.lstat(); count+=1
            if count>max_files: raise QuotaError('Inventory entry limit exceeded')
            if s.st_dev!=device: raise StorageError('Nested filesystem not admitted')
            if stat.S_ISDIR(s.st_mode): pending.append(p)
            elif stat.S_ISREG(s.st_mode) and s.st_nlink==1:
                logical+=s.st_size; allocated+=getattr(s,'st_blocks',0)*512
            else: raise StorageError('Managed storage contains symlink, hardlink or special file')
    return {'logical_bytes':logical,'allocated_bytes':allocated,'entries':count,
            'filesystem_free_bytes':shutil.disk_usage(root).free}

class Store:
    """Local data ownership/retention metadata, NOT task state or authentication."""
    def __init__(self, root):
        self.root=exact_path(root); self.config=read(self.root/'store.json')
        c=self.config
        fields={'schema','store_id','source_roots','max_bytes','max_run_bytes','min_free_bytes','max_entries','grace_seconds'}
        if not isinstance(c,dict) or set(c)!=fields or c['schema']!=SCHEMA: raise StorageError('Unknown store configuration')
        try: uuid.UUID(c['store_id'])
        except (ValueError,TypeError,AttributeError): raise StorageError('Invalid store identity')
        for k in ('max_bytes','max_run_bytes','min_free_bytes','max_entries','grace_seconds'):
            if type(c[k]) is not int or c[k]<0: raise StorageError('Invalid storage limit')
        if not 1024*1024<=c['max_run_bytes']<=c['max_bytes'] or not 100<=c['max_entries']<=1000000:
            raise StorageError('Invalid storage limits')
        if not isinstance(c['source_roots'],list) or not c['source_roots']: raise StorageError('Source boundary required')
        for source in c['source_roots']:
            p=exact_path(source)
            if self.root.is_relative_to(p) or p.is_relative_to(self.root): raise StorageError('Data/source roots overlap')
        if any((p/'.git').exists() for p in (self.root,*self.root.parents)): raise StorageError('Runtime data cannot be in a Git checkout')

    @classmethod
    def initialize(cls,root,source_roots,*,max_bytes=8*1024**3,max_run_bytes=2*1024**3,min_free_bytes=2*1024**3,max_entries=20000,grace_seconds=7*86400):
        root=exact_path(root)
        sources=[str(exact_path(x)) for x in source_roots]
        if not sources or any(root.is_relative_to(Path(x)) or Path(x).is_relative_to(root) for x in sources):
            raise StorageError('Choose an external root disjoint from every source checkout')
        if any((p/'.git').exists() for p in (root,*root.parents)): raise StorageError('Runtime data cannot be in Git')
        if root.exists(): raise StorageError('Refuse to adopt a pre-existing directory')
        for x in sources:
            if not Path(x).is_dir(): raise StorageError('Source checkout directory is missing')
        config=dict(schema=SCHEMA,store_id=str(uuid.uuid4()),source_roots=sources,max_bytes=max_bytes,
                    max_run_bytes=max_run_bytes,min_free_bytes=min_free_bytes,max_entries=max_entries,grace_seconds=grace_seconds)
        # Validate scalar limits before any filesystem mutation.
        if any(type(config[k]) is not int or config[k]<0 for k in ('max_bytes','max_run_bytes','min_free_bytes','max_entries','grace_seconds')):
            raise StorageError('Invalid limits')
        if not 1024*1024<=max_run_bytes<=max_bytes or not 100<=max_entries<=1000000: raise StorageError('Invalid limits')
        root.mkdir(parents=True,mode=0o700,exist_ok=False)
        (root/'runs').mkdir(mode=0o700);(root/'quarantine').mkdir(mode=0o700)
        atomic(root/'store.json',config);atomic(root/'reservations.json',{})
        return cls(root)

    @contextlib.contextmanager
    def locked(self,path=None):
        path=exact_path(path or self.root/'.lock')
        fd=os.open(path,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode): raise StorageError('Invalid lock file')
            try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: raise StorageError('Storage/run is busy; retry after the active owner finishes')
            yield
        finally: os.close(fd)

    def reservations(self):
        value=read(self.root/'reservations.json')
        if not isinstance(value,dict) or len(value)>self.config['max_entries']:
            raise StorageError('Invalid reservation inventory')
        for run_id,amount in value.items():
            name(run_id)
            if type(amount) is not int or amount<1:
                raise StorageError('Invalid reservation amount')
        return value

    def run_root(self,run_id): return self.root/'runs'/name(run_id)
    def meta(self,run_id): return read(self.run_root(run_id)/'record.json')

    def event(self,run_id,event,detail=None):
        name(event); p=self.run_root(run_id)/'timeline.json'
        events=read(p) if p.exists() else []
        if len(events)>=10000: raise QuotaError('Timeline entry bound exceeded')
        previous='0'*64
        for i,row in enumerate(events):
            h=row.get('sha256');body={k:v for k,v in row.items() if k!='sha256'}
            if row.get('sequence')!=i+1 or row.get('previous')!=previous or digest(body)!=h: raise StorageError('Timeline integrity mismatch')
            previous=h
        row={'sequence':len(events)+1,'utc_seconds':time.time(),'event':event,'detail':detail or {},'previous':previous}
        row['sha256']=digest(row);events.append(row);atomic(p,events)

    def check(self,run_id=None):
        usage=inventory(self.root,self.config['max_entries']);c=self.config
        if usage['logical_bytes']>c['max_bytes'] or usage['filesystem_free_bytes']<c['min_free_bytes']:
            raise QuotaError('Store quota or free-space floor exceeded')
        if run_id:
            r=inventory(self.run_root(run_id),c['max_entries'])
            if r['logical_bytes']>c['max_run_bytes']: raise QuotaError('Run byte quota exceeded')
            usage['run_logical_bytes']=r['logical_bytes']
        return usage

    @contextlib.contextmanager
    def session(self,run_id,scope,*,resume=False):
        """One caller owns a run. Stale reservations fail closed until explicit recovery."""
        name(run_id); rr=self.run_root(run_id)
        with self.locked():
            if resume:
                m=self.meta(run_id)
                if m['scope']!=scope or m['state'] not in ('paused','completed') or m['sealed']: raise StorageError('Run not resumable or scope changed')
            else:
                if rr.exists(): raise StorageError('Run already exists')
                m={'schema':'venture.run-storage.v1','id':run_id,'state':'created','scope':scope,'created_at':time.time(),'sealed':False,'pins':[]}
            usage=self.check();reservations=self.reservations()
            if run_id in reservations: raise StorageError('Unresolved reservation; explicit recovery required')
            reserve=self.config['max_run_bytes']
            if usage['logical_bytes']+sum(reservations.values())+reserve>self.config['max_bytes']:
                raise QuotaError('Insufficient unreserved store capacity')
            if usage['filesystem_free_bytes']-sum(reservations.values())-reserve<self.config['min_free_bytes']:
                raise QuotaError('Insufficient unreserved filesystem headroom')
            if not resume:
                rr.mkdir(mode=0o700);(rr/'telemetry').mkdir(mode=0o700)
                atomic(rr/'record.json',m)
            reservations[run_id]=reserve;atomic(self.root/'reservations.json',reservations)
        try:
            with self.locked(rr/'.lease'):
                m['state']='running';atomic(rr/'record.json',m);self.event(run_id,'invocation-started')
                try:
                    yield rr/'data'
                except BaseException as exc:
                    m['state']='failed';atomic(rr/'record.json',m)
                    self.event(run_id,'invocation-failed',{'exception_type':type(exc).__name__})
                    raise
                else:
                    # Paused study returns with its .incomplete marker still present.
                    m['state']='paused' if (rr/'data'/'.incomplete').exists() else 'completed'
                    atomic(rr/'record.json',m);self.event(run_id,'invocation-'+m['state'])
        finally:
            with self.locked():
                reservations=self.reservations();reservations.pop(run_id,None)
                atomic(self.root/'reservations.json',reservations)

    def recover(self,run_id):
        """Owner action only; no retry, process kill, output removal or success claim."""
        rr=self.run_root(run_id)
        with self.locked(), self.locked(rr/'.lease'):
            m=self.meta(run_id)
            r=self.reservations()
            if run_id not in r: raise StorageError('No reservation to recover')
            if m['state'] in ('running','created'):m['state']='failed'
            atomic(rr/'record.json',m)
            r.pop(run_id,None);atomic(self.root/'reservations.json',r)
            self.event(run_id,'owner-recovered-stale-reservation')

    def seal(self,run_id,*,reclaimable=(),pins=()):
        """Freeze identities. Default retention protects EVERYTHING; opt in by exact path."""
        rr=self.run_root(run_id)
        with self.locked(),self.locked(rr/'.lease'):
            m=self.meta(run_id)
            if m['state'] not in ('completed','failed') or m['sealed']: raise StorageError('Run cannot be sealed')
            self.check(run_id);root=rr/'data';files={}
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    rel=p.relative_to(root).as_posix();files[rel]=fingerprint(p,self.config['max_run_bytes'])
            if not set(reclaimable)<=set(files) or not set(pins)<=set(files): raise StorageError('Retention references unknown file')
            # Never allow pruning small scientific evidence by calling it a cache.
            if any(not rel.endswith(('.safetensors','.bin','.npy','.npz','.log')) for rel in reclaimable):
                raise StorageError('Only explicitly selected heavy output classes are reclaimable')
            if set(pins)&set(reclaimable):raise StorageError('Pinned output cannot be reclaimable')
            telemetry_files={}
            for p in sorted((rr/'telemetry').glob('*')):
                if not p.is_file():raise StorageError('Unexpected telemetry directory')
                telemetry_files[p.name]=fingerprint(p,self.config['max_run_bytes'])
            # The sealed prefix binds the timeline even after later retention events.
            history=read(rr/'timeline.json');previous='0'*64
            for i,row in enumerate(history):
                if row.get('sequence')!=i+1 or row.get('previous')!=previous or digest({k:v for k,v in row.items() if k!='sha256'})!=row.get('sha256'):
                    raise StorageError('Timeline changed before seal')
                previous=row['sha256']
            manifest={'files':files,'reclaimable':sorted(reclaimable),'sealed_at':time.time(),
                      'telemetry_files':telemetry_files,'timeline_prefix_length':len(history),
                      'timeline_prefix_sha256':previous,'scope_sha256':digest(m['scope']),
                      'storage_at_seal':self.check(run_id)}
            atomic(rr/'manifest.json',manifest)
            m.update(sealed=True,pins=sorted(pins),manifest_sha256=digest(manifest));atomic(rr/'record.json',m)
            self.event(run_id,'evidence-sealed',{'manifest_sha256':m['manifest_sha256']})
            return manifest

    def prune_plan(self,run_id,*,minimum_age_seconds=14*86400):
        if type(minimum_age_seconds) is not int or minimum_age_seconds<0:raise StorageError('Invalid retention age')
        rr=self.run_root(run_id);m=self.meta(run_id)
        if not m['sealed'] or m['state'] not in ('completed','failed'): raise StorageError('Only sealed inactive runs are eligible')
        manifest=read(rr/'manifest.json')
        if digest(manifest)!=m['manifest_sha256']:raise StorageError('Evidence manifest changed')
        rows=[]
        if time.time()-manifest['sealed_at']>=minimum_age_seconds:
            for rel in manifest['reclaimable']:
                if rel in m['pins']:continue
                p=relative(rr/'data',rel);actual=fingerprint(p,self.config['max_run_bytes'])
                if actual!=manifest['files'][rel]:raise StorageError('Output changed since sealing')
                rows.append({'path':rel,**actual})
        body={'schema':'venture.prune-plan.v1','store_id':self.config['store_id'],'run_id':run_id,
              'record_sha256':digest(m),'manifest_sha256':m['manifest_sha256'],'files':rows,
              'minimum_age_seconds':minimum_age_seconds,'action':'quarantine-only','reclaimed_bytes':0}
        return {**body,'plan_sha256':digest(body)}

    def quarantine(self,packet,approved_digest):
        """Moves exact reviewed files; no reclaimed-space claim until later purge."""
        rid=name(packet['run_id']);rr=self.run_root(rid)
        with self.locked(),self.locked(rr/'.lease'):
            fresh=self.prune_plan(rid,minimum_age_seconds=packet['minimum_age_seconds'])
            if fresh!=packet or approved_digest!=fresh['plan_sha256'] or not fresh['files']:
                raise StorageError('Prune plan changed, empty, or exact confirmation missing')
            q=self.root/'quarantine'/approved_digest;q.mkdir(mode=0o700)
            receipt={'schema':'venture.quarantine.v1','plan':fresh,'created_at':time.time(),'moved':[],'complete':False,'purged':False,'previous_state':self.meta(rid)['state'],'restored':False}
            atomic(q/'receipt.json',receipt)
            try:
                for i,row in enumerate(fresh['files']):
                    src=relative(rr/'data',row['path']);dest=q/str(i)
                    if fingerprint(src,self.config['max_run_bytes'])!={k:row[k] for k in ('sha256','bytes','mtime_ns')}:raise StorageError('Output changed during pruning')
                    os.rename(src,dest)
                    receipt['moved'].append({'slot':str(i),**row});atomic(q/'receipt.json',receipt)
                receipt['complete']=True;atomic(q/'receipt.json',receipt)
            finally:
                m=self.meta(rid);m['state']='pruned';m['retention_revision']=m.get('retention_revision',0)+1;atomic(rr/'record.json',m)
                self.event(rid,'outputs-quarantined',{'plan_sha256':approved_digest,'files':len(receipt['moved']),'reclaimed_bytes':0})
            return {'quarantine_id':approved_digest,'files':len(receipt['moved']),'reclaimed_bytes':0}

    def purge_plan(self,qid):
        if not isinstance(qid,str) or not re.fullmatch('[0-9a-f]{64}',qid):raise StorageError('Invalid quarantine identity')
        q=relative(self.root,'quarantine/'+qid);r=read(q/'receipt.json')
        if not r['complete'] or r['purged'] or r.get('restored') or time.time()-r['created_at']<self.config['grace_seconds']:
            raise StorageError('Quarantine incomplete, already purged, or still in grace period')
        if r['plan']['store_id']!=self.config['store_id'] or r['plan']['plan_sha256']!=qid:raise StorageError('Quarantine belongs elsewhere')
        plan=r['plan'];body={k:v for k,v in plan.items() if k!='plan_sha256'}
        if digest(body)!=qid or len(r['moved'])!=len(plan['files']):raise StorageError('Quarantine provenance changed')
        for i,row in enumerate(r['moved']):
            if row!={'slot':str(i),**plan['files'][i]}:raise StorageError('Quarantine file identity changed')
            if fingerprint(relative(q,row['slot']),self.config['max_run_bytes'])!={k:row[k] for k in ('sha256','bytes','mtime_ns')}:
                raise StorageError('Quarantined evidence changed')
        body={'quarantine_id':qid,'store_id':self.config['store_id'],'receipt_sha256':digest(r),
              'bytes_to_delete':sum(x['bytes'] for x in r['moved']),'action':'permanent-purge'}
        return {**body,'plan_sha256':digest(body)}

    def purge(self,packet,approved_digest):
        with self.locked():
            current=self.purge_plan(packet['quarantine_id'])
            if current!=packet or approved_digest!=current['plan_sha256']:raise StorageError('Purge confirmation mismatch')
            q=self.root/'quarantine'/packet['quarantine_id'];r=read(q/'receipt.json')
            # Persist the exact irreversible intention before deletion. Partial
            # purges remain blocked for inspection, with an explicit progress record.
            intent_path=q/'purge-intent.json'
            if intent_path.exists():raise StorageError('Prior purge attempt requires inspection')
            intent={'plan':current,'deleted_slots':[],'complete':False}
            atomic(intent_path,intent)
            for row in r['moved']:
                relative(q,row['slot']).unlink()
                intent['deleted_slots'].append(row['slot']);atomic(intent_path,intent)
            r['purged']=True;r['purged_at']=time.time();atomic(q/'receipt.json',r)
            intent['complete']=True;atomic(intent_path,intent)
            self.event(r['plan']['run_id'],'quarantine-purged',{'bytes_deleted':current['bytes_to_delete'],'quarantine_id':packet['quarantine_id']})
            return {'logical_bytes_deleted':current['bytes_to_delete'],'metadata_retained':True}


    def restore_plan(self,qid):
        """Non-destructive reversal of a complete, intact quarantine only."""
        if not isinstance(qid,str) or not re.fullmatch('[0-9a-f]{64}',qid):raise StorageError('Invalid quarantine identity')
        q=relative(self.root,'quarantine/'+qid);r=read(q/'receipt.json')
        if not r['complete'] or r['purged'] or r.get('restored') or (q/'purge-intent.json').exists() or (q/'restore-intent.json').exists():
            raise StorageError('Quarantine cannot be restored; inspect incomplete operations')
        p=r['plan'];body={k:v for k,v in p.items() if k!='plan_sha256'}
        if digest(body)!=qid or p['store_id']!=self.config['store_id'] or len(r['moved'])!=len(p['files']):
            raise StorageError('Quarantine provenance changed')
        rid=name(p['run_id']);m=self.meta(rid)
        if not m['sealed'] or m['state']!='pruned' or m['manifest_sha256']!=p['manifest_sha256']:
            raise StorageError('Source run state changed')
        if r.get('previous_state') not in ('completed','failed'):raise StorageError('Original run state unavailable')
        for i,row in enumerate(r['moved']):
            if row!={'slot':str(i),**p['files'][i]}:raise StorageError('Quarantine entry changed')
            if fingerprint(relative(q,row['slot']),self.config['max_run_bytes'])!={k:row[k] for k in ('sha256','bytes','mtime_ns')}:
                raise StorageError('Quarantined file changed')
            if relative(self.run_root(rid)/'data',row['path']).exists():raise StorageError('Restore would overwrite an existing file')
        body={'schema':'venture.restore-plan.v1','store_id':self.config['store_id'],'quarantine_id':qid,
              'run_id':rid,'receipt_sha256':digest(r),'record_sha256':digest(m),
              'files':[dict(row) for row in r['moved']],'action':'restore-only'}
        return {**body,'plan_sha256':digest(body)}

    def restore(self,packet,approved_digest):
        """Requires exact confirmation; never overwrites a later file or unseals a run."""
        rid=name(packet['run_id']);rr=self.run_root(rid)
        with self.locked(),self.locked(rr/'.lease'):
            fresh=self.restore_plan(packet['quarantine_id'])
            if fresh!=packet or approved_digest!=fresh['plan_sha256']:raise StorageError('Restore confirmation mismatch')
            q=self.root/'quarantine'/packet['quarantine_id'];r=read(q/'receipt.json')
            intent={'plan_sha256':approved_digest,'restored_slots':[],'complete':False}
            atomic(q/'restore-intent.json',intent)
            for row in r['moved']:
                src=relative(q,row['slot']);dest=relative(rr/'data',row['path'])
                # link is exclusive; rename alone would overwrite a racing destination.
                os.link(src,dest,follow_symlinks=False)
                src.unlink()
                intent['restored_slots'].append(row['slot']);atomic(q/'restore-intent.json',intent)
            r['restored']=True;r['restored_at']=time.time();atomic(q/'receipt.json',r)
            m=self.meta(rid);m['state']=r['previous_state'];m['retention_revision']=m.get('retention_revision',0)+1;atomic(rr/'record.json',m)
            intent['complete']=True;atomic(q/'restore-intent.json',intent)
            self.event(rid,'quarantine-restored',{'quarantine_id':packet['quarantine_id'],'files':len(r['moved'])})
            return {'files_restored':len(r['moved']),'run_sealed':True,'native_approval_verified':False}
