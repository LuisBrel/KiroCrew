"""Transactional, schema-enforced local canonical store for LifeOS."""
from __future__ import annotations
import hashlib,json,os,sqlite3,uuid
from pathlib import Path
from datetime import datetime,timezone
from typing import Any,Iterable
from .paths import default_root
from .schema_registry import SchemaRegistry

SENSITIVITY_ORDER={'public':0,'ordinary':1,'private':2,'sensitive':3,'restricted':4}
PRIVACY_MODES={'normal','private','restricted','temporary','sealed'}
EDGE_RELATIONS={'supports','opposes','qualifies','conflicts_with','derived_into','summarized_into','accepted_as','produced','archived_as','has_memory','has_evidence','supersedes','superseded_by','has_outcome','answered_by','selected_from','promoted_to','depends_on','contains','watches','has_run','has_check','part_of_epoch','involves_person','occurred_at_place','has_context','concerns_relationship','relates_to_person','has_relationship_event','describes_event','interpreted_by','corrected_by','resulted_in','requests_erasure_of','merged_into','dates','has_member','documents'}
DERIVATION_RELATIONS={'supports','opposes','qualifies','conflicts_with','derived_into','summarized_into','accepted_as','produced','has_memory','has_evidence','has_outcome','answered_by','selected_from','promoted_to','depends_on','contains','has_run','has_check','has_relationship_event','interpreted_by','corrected_by','resulted_in'}
LINEAGE_RELATIONS=EDGE_RELATIONS

def utc_now()->str: return datetime.now(timezone.utc).isoformat()

def sha256_text(text:str)->str: return hashlib.sha256(text.encode('utf-8')).hexdigest()

DDL="""
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS objects(
 id TEXT PRIMARY KEY, object_type TEXT NOT NULL, sensitivity TEXT NOT NULL,
 privacy_mode TEXT NOT NULL DEFAULT 'normal', status TEXT NOT NULL DEFAULT 'active',
 version INTEGER NOT NULL DEFAULT 1, payload TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_objects_type_status ON objects(object_type,status);
CREATE INDEX IF NOT EXISTS idx_objects_sensitivity ON objects(sensitivity,privacy_mode);
CREATE TABLE IF NOT EXISTS versions(
 object_id TEXT NOT NULL, version INTEGER NOT NULL, payload TEXT NOT NULL,
 recorded_at TEXT NOT NULL, PRIMARY KEY(object_id,version),
 FOREIGN KEY(object_id) REFERENCES objects(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS edges(
 source_id TEXT NOT NULL, target_id TEXT NOT NULL, relation TEXT NOT NULL,
 metadata TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL,
 PRIMARY KEY(source_id,target_id,relation),
 FOREIGN KEY(source_id) REFERENCES objects(id), FOREIGN KEY(target_id) REFERENCES objects(id)
);
CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target_id,relation);
CREATE TABLE IF NOT EXISTS audit(
 seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL,
 actor TEXT NOT NULL, action TEXT NOT NULL, object_id TEXT,
 details TEXT NOT NULL, at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_object ON audit(object_id,seq);
CREATE TABLE IF NOT EXISTS tombstones(
 object_id TEXT PRIMARY KEY, reason TEXT NOT NULL, at TEXT NOT NULL,
 payload_hash TEXT
);
CREATE TABLE IF NOT EXISTS system_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS migration_ledger(
 version INTEGER PRIMARY KEY,name TEXT NOT NULL,checksum TEXT NOT NULL,applied_at TEXT NOT NULL
);
"""

class StoreError(RuntimeError): pass

class LifeStore:
    def __init__(self,path: str|Path,root: str|Path|None=None,registry: SchemaRegistry|None=None):
        self.path=Path(path).expanduser().resolve(); self.path.parent.mkdir(parents=True,exist_ok=True)
        try: os.chmod(self.path.parent,0o700)
        except OSError: pass
        self.root=Path(root or default_root()).resolve(); self.registry=registry or SchemaRegistry.cached(self.root/'schemas')
        self.db=sqlite3.connect(str(self.path),timeout=30,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON'); self.db.execute('PRAGMA busy_timeout=30000'); self.db.execute('PRAGMA journal_mode=WAL'); self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript(DDL)
        self.fts_enabled=True
        try: self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(object_id UNINDEXED,object_type,text,tokenize='unicode61')")
        except sqlite3.OperationalError:
            self.fts_enabled=False; self.db.execute('CREATE TABLE IF NOT EXISTS search_index(object_id TEXT PRIMARY KEY,object_type TEXT,text TEXT)')
        try: os.chmod(self.path,0o600)
        except OSError: pass
    def close(self): self.db.close()
    def __enter__(self): return self
    def __exit__(self,*_): self.close()
    def begin(self): self.db.execute('BEGIN IMMEDIATE')
    def commit(self): self.db.execute('COMMIT')
    def rollback(self): self.db.execute('ROLLBACK')
    def audit(self,actor:str,action:str,object_id:str|None=None,details:dict[str,Any]|None=None):
        safe={}
        secret_keys={'passphrase','token','secret','api_key','authorization','password'}
        for k,v in (details or {}).items():
            if k.lower() in secret_keys: safe[k]='<redacted>'
            elif isinstance(v,(str,int,float,bool,type(None))): safe[k]=v if not isinstance(v,str) else v[:500]
            elif isinstance(v,list): safe[k]=[str(x)[:120] for x in v[:100]]
            else: safe[k]=type(v).__name__
        self.db.execute('INSERT INTO audit(event_id,actor,action,object_id,details,at) VALUES(?,?,?,?,?,?)',(str(uuid.uuid4()),actor,action,object_id,json.dumps(safe,sort_keys=True),utc_now()))
    @staticmethod
    def _flatten(v:Any)->str:
        if isinstance(v,dict): return ' '.join(LifeStore._flatten(x) for x in v.values())
        if isinstance(v,list): return ' '.join(LifeStore._flatten(x) for x in v)
        return '' if v is None else str(v)
    def _reindex(self,oid:str,object_type:str,payload:dict[str,Any],privacy_mode:str,status:str='active'):
        self.db.execute('DELETE FROM search_index WHERE object_id=?',(oid,))
        if privacy_mode in {'temporary','sealed'} or status!='active' or object_type=='journal_entry': return
        self.db.execute('INSERT INTO search_index(object_id,object_type,text) VALUES(?,?,?)',(oid,object_type,self._flatten(payload)))
    def _put(self,object_type:str,payload:dict[str,Any],*,object_id:str|None,sensitivity:str,privacy_mode:str,actor:str,validate:bool)->str:
        if sensitivity not in SENSITIVITY_ORDER: raise ValueError('unknown sensitivity')
        if privacy_mode not in PRIVACY_MODES or privacy_mode=='temporary': raise ValueError('temporary content must not enter canonical storage')
        if not isinstance(payload,dict): raise TypeError('payload must be a mapping')
        if validate: self.registry.validate(object_type,payload)
        oid=object_id or str(uuid.uuid4())
        if self.db.execute('SELECT 1 FROM tombstones WHERE object_id=?',(oid,)).fetchone(): raise ValueError('tombstoned object id cannot be reused')
        existing=self.db.execute('SELECT version FROM objects WHERE id=?',(oid,)).fetchone(); ts=utc_now(); data=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':'))
        if existing:
            ver=int(existing['version'])+1
            self.db.execute("UPDATE objects SET object_type=?,sensitivity=?,privacy_mode=?,status='active',version=?,payload=?,updated_at=? WHERE id=?",(object_type,sensitivity,privacy_mode,ver,data,ts,oid))
        else:
            ver=1
            self.db.execute("INSERT INTO objects(id,object_type,sensitivity,privacy_mode,status,version,payload,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",(oid,object_type,sensitivity,privacy_mode,'active',ver,data,ts,ts))
        self.db.execute('INSERT INTO versions(object_id,version,payload,recorded_at) VALUES(?,?,?,?)',(oid,ver,data,ts)); self._reindex(oid,object_type,payload,privacy_mode); self.audit(actor,'put',oid,{'type':object_type,'version':ver,'sensitivity':sensitivity,'privacy_mode':privacy_mode}); return oid
    def put(self,object_type:str,payload:dict[str,Any],*,object_id:str|None=None,sensitivity:str='ordinary',privacy_mode:str='normal',actor:str='system',validate:bool=True)->str:
        self.begin()
        try:
            oid=self._put(object_type,payload,object_id=object_id,sensitivity=sensitivity,privacy_mode=privacy_mode,actor=actor,validate=validate); self.commit(); return oid
        except Exception:
            self.rollback(); raise
    def put_graph(self,records:list[dict[str,Any]],edges:list[dict[str,Any]],*,actor:str='system')->list[str]:
        for rec in records: self.registry.validate(rec['object_type'],rec['payload'])
        self.begin()
        try:
            ids=[]
            for rec in records:
                r=dict(rec); r.setdefault('object_id',None);r.setdefault('sensitivity','ordinary');r.setdefault('privacy_mode','normal')
                ids.append(self._put(actor=actor,validate=False,**r))
            for edge in edges: self._link(actor=actor,**edge)
            self.commit(); return ids
        except Exception:
            self.rollback(); raise
    def get(self,oid:str,include_sealed:bool=False,include_invalidated:bool=False)->dict[str,Any]|None:
        sql='SELECT * FROM objects WHERE id=?'+('' if include_invalidated else " AND status='active'"); row=self.db.execute(sql,(oid,)).fetchone()
        if not row or (row['privacy_mode']=='sealed' and not include_sealed): return None
        out=dict(row);out['payload']=json.loads(out['payload']);return out
    def versions(self,oid:str)->list[dict[str,Any]]:
        rows=self.db.execute('SELECT * FROM versions WHERE object_id=? ORDER BY version',(oid,)).fetchall();out=[]
        for r in rows: d=dict(r);d['payload']=json.loads(d['payload']);out.append(d)
        return out
    def query(self,object_types:Iterable[str]|None=None,*,max_sensitivity:str='restricted',privacy_modes:Iterable[str]=('normal','private','restricted'),limit:int=100,include_invalidated:bool=False)->list[dict[str,Any]]:
        if max_sensitivity not in SENSITIVITY_ORDER: raise ValueError('unknown sensitivity ceiling')
        sql='SELECT * FROM objects WHERE 1=1';args=[]
        if not include_invalidated: sql+=" AND status='active'"
        types=list(object_types or [])
        if types: sql+=' AND object_type IN ('+','.join('?' for _ in types)+')';args+=types
        modes=list(privacy_modes)
        if modes: sql+=' AND privacy_mode IN ('+','.join('?' for _ in modes)+')';args+=modes
        rows=self.db.execute(sql+' ORDER BY updated_at DESC LIMIT ?',(*args,int(limit))).fetchall();ceiling=SENSITIVITY_ORDER[max_sensitivity];out=[]
        for row in rows:
            if SENSITIVITY_ORDER.get(row['sensitivity'],99)>ceiling: continue
            d=dict(row);d['payload']=json.loads(d['payload']);out.append(d)
        return out
    @staticmethod
    def _fts_query(text:str)->str:
        words=[w for w in text.replace('"',' ').split() if w]; return ' AND '.join('"'+w.replace('"','')+'"' for w in words) or '""'
    def search(self,text:str,*,object_types:Iterable[str]|None=None,max_sensitivity:str='restricted',privacy_modes:Iterable[str]=('normal','private','restricted'),limit:int=20)->list[dict[str,Any]]:
        if not text.strip(): return self.query(object_types,max_sensitivity=max_sensitivity,privacy_modes=privacy_modes,limit=limit)
        if self.fts_enabled:
            rows=self.db.execute("SELECT o.* FROM search_index s JOIN objects o ON o.id=s.object_id WHERE search_index MATCH ? AND o.status='active' ORDER BY bm25(search_index) LIMIT ?",(self._fts_query(text),int(limit)*5)).fetchall()
        else:
            rows=self.db.execute("SELECT o.* FROM search_index s JOIN objects o ON o.id=s.object_id WHERE lower(s.text) LIKE ? AND o.status='active' ORDER BY o.updated_at DESC LIMIT ?",('%'+text.lower()+'%',int(limit)*5)).fetchall()
        allowed_types=set(object_types or []);allowed_modes=set(privacy_modes);ceiling=SENSITIVITY_ORDER[max_sensitivity];out=[]
        for row in rows:
            if allowed_types and row['object_type'] not in allowed_types: continue
            if row['privacy_mode'] not in allowed_modes or SENSITIVITY_ORDER.get(row['sensitivity'],99)>ceiling: continue
            d=dict(row);d['payload']=json.loads(d['payload']);out.append(d)
            if len(out)>=limit: break
        return out
    def _link(self,source:str,target:str,relation:str,metadata:dict[str,Any]|None=None,actor:str='system'):
        if relation not in EDGE_RELATIONS: raise ValueError('unknown lineage relation')
        for oid in (source,target):
            if not self.db.execute('SELECT 1 FROM objects WHERE id=?',(oid,)).fetchone(): raise ValueError(f'edge endpoint not found: {oid}')
        self.db.execute('INSERT OR REPLACE INTO edges(source_id,target_id,relation,metadata,created_at) VALUES(?,?,?,?,?)',(source,target,relation,json.dumps(metadata or {},sort_keys=True),utc_now()));self.audit(actor,'link',source,{'target':target,'relation':relation})
    def link(self,source:str,target:str,relation:str,metadata:dict[str,Any]|None=None,actor:str='system'):
        self.begin()
        try: self._link(source,target,relation,metadata,actor);self.commit()
        except Exception: self.rollback();raise
    def unlink(self,source:str,target:str,relation:str,*,actor:str='user')->bool:
        if relation not in EDGE_RELATIONS: raise ValueError('unknown lineage relation')
        self.begin()
        try:
            cursor=self.db.execute('DELETE FROM edges WHERE source_id=? AND target_id=? AND relation=?',(source,target,relation))
            removed=bool(cursor.rowcount)
            if removed:self.audit(actor,'unlink',source,{'target':target,'relation':relation})
            self.commit();return removed
        except Exception:
            self.rollback();raise

    def edges(self,oid:str,direction:str='both')->list[dict[str,Any]]:
        if direction=='out': rows=self.db.execute('SELECT * FROM edges WHERE source_id=?',(oid,)).fetchall()
        elif direction=='in': rows=self.db.execute('SELECT * FROM edges WHERE target_id=?',(oid,)).fetchall()
        else: rows=self.db.execute('SELECT * FROM edges WHERE source_id=? OR target_id=?',(oid,oid)).fetchall()
        out=[]
        for r in rows: d=dict(r);d['metadata']=json.loads(d['metadata']);out.append(d)
        return out
    def descendants(self,oid:str)->list[str]:
        placeholders=','.join('?' for _ in DERIVATION_RELATIONS);params=[oid,*sorted(DERIVATION_RELATIONS),*sorted(DERIVATION_RELATIONS)]
        rows=self.db.execute(f"""WITH RECURSIVE d(id) AS (
          SELECT target_id FROM edges WHERE source_id=? AND relation IN ({placeholders})
          UNION SELECT e.target_id FROM edges e JOIN d ON e.source_id=d.id WHERE e.relation IN ({placeholders})
        ) SELECT DISTINCT id FROM d""",params).fetchall();return [r['id'] for r in rows]
    def delete_with_lineage(self,oid:str,reason:str,actor:str='user')->list[str]:
        if not self.db.execute('SELECT 1 FROM objects WHERE id=?',(oid,)).fetchone(): return []
        affected=[oid]+self.descendants(oid);ts=utc_now();self.begin()
        try:
            for x in affected:
                row=self.db.execute('SELECT payload FROM objects WHERE id=?',(x,)).fetchone();payload_hash=hashlib.sha256((row['payload'] if row else '').encode()).hexdigest() if row else None
                self.db.execute("UPDATE objects SET status='invalidated',updated_at=? WHERE id=?",(ts,x));self.db.execute('DELETE FROM search_index WHERE object_id=?',(x,));self.db.execute('INSERT OR REPLACE INTO tombstones(object_id,reason,at,payload_hash) VALUES(?,?,?,?)',(x,reason,ts,payload_hash))
            self.audit(actor,'delete_with_lineage',oid,{'affected':affected,'reason':reason});self.commit();return affected
        except Exception: self.rollback();raise
    def invalidate_only(self,oid:str,reason:str,actor:str='user')->list[str]:
        """Invalidate one leaf object without following derivation edges.

        This is intentionally permitted only when the object has no active
        derivation descendants; callers must use lineage erasure otherwise.
        """
        if not self.db.execute("SELECT 1 FROM objects WHERE id=? AND status='active'",(oid,)).fetchone(): return []
        descendants=[item for item in self.descendants(oid) if self.get(item,include_sealed=True)]
        if descendants: raise ValueError('target-only erasure denied because derived records exist')
        ts=utc_now();self.begin()
        try:
            row=self.db.execute('SELECT payload FROM objects WHERE id=?',(oid,)).fetchone()
            payload_hash=hashlib.sha256((row['payload'] if row else '').encode()).hexdigest() if row else None
            self.db.execute("UPDATE objects SET status='invalidated',updated_at=? WHERE id=?",(ts,oid))
            self.db.execute('DELETE FROM search_index WHERE object_id=?',(oid,))
            self.db.execute('INSERT OR REPLACE INTO tombstones(object_id,reason,at,payload_hash) VALUES(?,?,?,?)',(oid,reason,ts,payload_hash))
            self.audit(actor,'invalidate_only',oid,{'reason':reason});self.commit();return [oid]
        except Exception:
            self.rollback();raise

    def invalidate_with_lineage(self,oid:str,reason:str,actor:str='user')->list[str]:
        """Compatibility alias for transitive deletion/invalidation."""
        return self.delete_with_lineage(oid,reason,actor)

    def set_meta(self,key:str,value:Any):
        encoded=json.dumps(value,sort_keys=True);self.db.execute('INSERT OR REPLACE INTO system_meta(key,value,updated_at) VALUES(?,?,?)',(key,encoded,utc_now()))
    def get_meta(self,key:str,default:Any=None)->Any:
        row=self.db.execute('SELECT value FROM system_meta WHERE key=?',(key,)).fetchone()
        if not row:return default
        try:return json.loads(row['value'])
        except json.JSONDecodeError:return row['value']
    def integrity_check(self)->str: return str(self.db.execute('PRAGMA integrity_check').fetchone()[0])
    def foreign_key_check(self)->list[dict[str,Any]]: return [dict(r) for r in self.db.execute('PRAGMA foreign_key_check').fetchall()]
    def object_counts(self)->dict[str,int]: return {r['object_type']:r['n'] for r in self.db.execute("SELECT object_type,COUNT(*) n FROM objects WHERE status='active' GROUP BY object_type")}
    def inspect_audit(self,*,object_id:str|None=None,action:str|None=None,limit:int=100)->list[dict[str,Any]]:
        sql='SELECT * FROM audit WHERE 1=1';args=[]
        if object_id:sql+=' AND object_id=?';args.append(object_id)
        if action:sql+=' AND action=?';args.append(action)
        rows=self.db.execute(sql+' ORDER BY seq DESC LIMIT ?',(*args,int(limit))).fetchall();out=[]
        for r in rows:d=dict(r);d['details']=json.loads(d['details']);out.append(d)
        return out
    def export_jsonl(self,path:str|Path)->Path:
        out=Path(path).resolve();out.parent.mkdir(parents=True,exist_ok=True);temp=out.with_name(out.name+'.tmp')
        with temp.open('w',encoding='utf-8') as f:
            f.write(json.dumps({'kind':'header','format':'lifeos-jsonl','version':1,'created_at':utc_now()},ensure_ascii=False)+'\n')
            # Invalidated objects remain internally auditable, but exports are
            # user-facing portability artifacts and must not resurrect erased
            # payloads or historical personal text.
            for r in self.db.execute("SELECT * FROM objects WHERE status='active' ORDER BY created_at,id"):
                d=dict(r);d['payload']=json.loads(d['payload']);f.write(json.dumps({'kind':'object','record':d},ensure_ascii=False,sort_keys=True)+'\n')
            for r in self.db.execute('SELECT * FROM edges ORDER BY source_id,target_id,relation'):
                d=dict(r);d['metadata']=json.loads(d['metadata']);f.write(json.dumps({'kind':'edge','record':d},ensure_ascii=False,sort_keys=True)+'\n')
            for r in self.db.execute('SELECT * FROM tombstones ORDER BY object_id'):f.write(json.dumps({'kind':'tombstone','record':dict(r)},ensure_ascii=False,sort_keys=True)+'\n')
            f.flush();os.fsync(f.fileno())
        os.replace(temp,out)
        try:os.chmod(out,0o600)
        except OSError:pass
        return out
    def validate_import(self,path:str|Path)->dict[str,Any]:
        p=Path(path);counts={'header':0,'object':0,'edge':0,'tombstone':0};object_ids=set();edges=[]
        with p.open('r',encoding='utf-8') as f:
            for lineno,line in enumerate(f,1):
                try:row=json.loads(line)
                except json.JSONDecodeError as exc:raise StoreError(f'invalid JSONL line {lineno}') from exc
                kind=row.get('kind')
                if kind not in counts:raise StoreError(f'unknown import kind at line {lineno}')
                counts[kind]+=1
                if kind=='header':
                    if row.get('format')!='lifeos-jsonl' or row.get('version')!=1:raise StoreError('unsupported import format')
                elif kind=='object':
                    rec=row.get('record',{}); self.registry.validate(rec.get('object_type',''),rec.get('payload')); object_ids.add(rec.get('id'))
                elif kind=='edge': edges.append(row.get('record',{}))
        if counts['header']!=1:raise StoreError('import requires exactly one header')
        for e in edges:
            if e.get('source_id') not in object_ids or e.get('target_id') not in object_ids:raise StoreError('import edge endpoint missing')
            if e.get('relation') not in EDGE_RELATIONS:raise StoreError('import relation invalid')
        return {'status':'validated','valid':True,'counts':counts,'objects':len(object_ids)}
    def import_jsonl(self,path:str|Path,*,dry_run:bool=True,actor:str='user')->dict[str,Any]:
        result=self.validate_import(path)
        if dry_run:return {**result,'dry_run':True}
        rows=[json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]
        self.begin()
        try:
            for row in rows:
                if row['kind']!='object':continue
                rec=row['record'];oid=rec['id']
                if self.db.execute('SELECT 1 FROM objects WHERE id=?',(oid,)).fetchone():raise StoreError(f'import object already exists: {oid}')
                self._put(rec['object_type'],rec['payload'],object_id=oid,sensitivity=rec['sensitivity'],privacy_mode=rec['privacy_mode'],actor=actor,validate=True)
            for row in rows:
                if row['kind']=='edge':
                    e=row['record'];self._link(e['source_id'],e['target_id'],e['relation'],e.get('metadata'),actor)
            self.audit(actor,'import_state',None,{'objects':result['objects']});self.commit()
        except Exception:self.rollback();raise
        return {**result,'status':'imported'}
