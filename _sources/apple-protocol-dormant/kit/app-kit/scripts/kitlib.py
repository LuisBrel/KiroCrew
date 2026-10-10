"""Small shared helpers. No installation, network, model call or publication side effects."""
from __future__ import annotations
import hashlib, json, os, subprocess, tempfile, stat, sys
from pathlib import Path
from datetime import datetime, timezone
KIT_ROOT=Path(__file__).resolve().parents[1]
EXCLUDED={'.git','.build','node_modules','.local','__pycache__','.venv','.build-native','xcuserdata'}
def load(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))
def now(): return datetime.now(timezone.utc).isoformat()
def write_json(path: Path, data):
    no_symlink_ancestors(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    # Unique, private temp files: a stale .tmp never blocks subsequent safe writes.
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.tmp',dir=path.parent)
    tmp=Path(name)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n');f.flush();os.fsync(f.fileno())
        no_symlink_ancestors(path)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
def sha(path: Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def within(root: Path, rel: str, must_exist=True):
    if not isinstance(rel,str) or not rel or Path(rel).is_absolute(): raise ValueError('Expected a nonempty relative path')
    if '..' in Path(rel).parts: raise ValueError('Parent traversal is not allowed')
    base=root.resolve();p=base/rel;current=base
    for part in Path(rel).parts:
        current=current/part
        if current.is_symlink():raise ValueError('Symlink paths are not accepted for evidence/writes')
    q=p.resolve()
    if not q.is_relative_to(base):raise ValueError('Path escapes root')
    if must_exist and not q.exists():raise ValueError('Path missing: '+rel)
    return q

def trusted_system_alias(path: Path):
    # macOS uses these root-level OS aliases. No other symlink is a safe write path.
    expected={'/var':'/private/var','/tmp':'/private/tmp','/etc':'/private/etc'}
    return (sys.platform=='darwin' and str(path) in expected
            and str(path.resolve())==expected[str(path)])

def no_symlink_ancestors(path: Path):
    p=path.absolute()
    for x in [p,*p.parents]:
        if x.is_symlink() and not trusted_system_alias(x):raise ValueError('Refusing a symlinked write path: '+str(x))
    return p

def files(root: Path):
    """Include source, archives, evidence, modes and symlink entries; never follow links."""
    for base,dirs,names in os.walk(root,followlinks=False):
        keep=[]
        for name in sorted(dirs):
            p=Path(base)/name
            if name in EXCLUDED:continue
            if p.is_symlink():yield p
            else:keep.append(name)
        dirs[:]=keep
        for name in sorted(names):
            if name.endswith('.pyc') or name=='.DS_Store':continue
            p=Path(base)/name
            if not p.is_symlink() and not stat.S_ISREG(p.stat().st_mode):
                raise ValueError('Unsupported non-regular source entry: '+str(p))
            yield p

def file_fingerprint(p: Path):
    if p.is_symlink():return 'LINK:'+os.readlink(p)
    return 'EXEC:'+str(bool(p.stat().st_mode & 0o111))+':'+sha(p)

def tree_digest(root: Path):
    h=hashlib.sha256()
    for p in sorted(files(root)):
        h.update(p.relative_to(root).as_posix().encode()+b'\0')
        h.update(file_fingerprint(p).encode()+b'\n')
    return h.hexdigest()
def git_revision(root: Path):
    try:
        p=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10)
        return p.stdout.strip() if p.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):return None

def source_problems(sources, ids, today, release=False):
    from datetime import date
    out=[]
    for sid in sorted(set(ids)):
        s=sources.get(sid)
        if s is None:out.append(sid+': missing source');continue
        when=s.get('last_semantic_review')
        if s.get('verification')!='page_read' or not when:
            out.append(sid+': full semantic review missing');continue
        try:
            d=date.fromisoformat(when)
            interval=2 if release else int(s.get('review_interval_days',7))
            age=(today-d).days
            if age<0 or age>interval:out.append(sid+': semantic review stale or future-dated')
        except (ValueError,TypeError):out.append(sid+': invalid review metadata')
    return out
