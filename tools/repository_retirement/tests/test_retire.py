from pathlib import Path
import json, hashlib, sys, subprocess
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
import retire as R


def cmd(root,*args,**kwargs):
    return R.git(root,*args,**kwargs)

@pytest.fixture
def mirror(tmp_path):
    work=tmp_path/'work';cmd(None,'init','-q','--initial-branch=main',str(work))
    cmd(work,'config','user.name','Fixture');cmd(work,'config','user.email','fixture@example.invalid')
    (work/'readme.txt').write_text('first\n');cmd(work,'add','.');cmd(work,'commit','-qm','first')
    cmd(work,'tag','-a','v1','-m','retained annotated tag')
    cmd(work,'checkout','-qb','older-research');(work/'research.py').write_text('x=2\n');cmd(work,'add','.');cmd(work,'commit','-qm','research')
    cmd(work,'checkout','-q','main');(work/'readme.txt').write_text('new main\n');cmd(work,'add','.');cmd(work,'commit','-qm','main')
    bare=tmp_path/'mirror.git';cmd(None,'clone','--mirror','--no-hardlinks',str(work),str(bare))
    return bare


def test_real_all_ref_bundle_restores_unique_branch_and_tag(mirror,tmp_path):
    before=R.refs(mirror);dest=tmp_path/'backup'
    result=R.backup_local(mirror,dest,'neural-rule-packing-lab',before,max_bytes=16*1024**2)
    assert result['restored_refs_match'] and result['restored_objects_match']
    assert set(result['refs'])=={'refs/heads/main','refs/heads/older-research','refs/tags/v1'}
    assert R.refs(dest/'restore-test.git')==before==R.refs(mirror)
    assert (dest/'history.bundle').stat().st_size==result['bundle']['bytes']
    assert not (dest/'.incomplete').exists()
    assert result['repository_deletion_authorized'] is False
    assert result['remote_freshness_verified'] is False


def test_incomplete_ref_inventory_is_not_accepted(mirror,tmp_path):
    refs=R.refs(mirror);refs.pop('refs/heads/older-research')
    with pytest.raises(R.RetirementError,match='refs'):
        R.backup_local(mirror,tmp_path/'backup','AirMLX',refs,max_bytes=16*1024**2)
    assert not (tmp_path/'backup').exists()

@pytest.mark.parametrize('hazard',['alternates','promisor','shallow','graft'])
def test_incomplete_or_external_object_stores_block_backup(mirror,tmp_path,hazard):
    if hazard=='alternates':(mirror/'objects/info/alternates').write_text('/nonexistent\n')
    if hazard=='promisor':(mirror/'objects/pack/fake.promisor').write_text('')
    if hazard=='shallow':(mirror/'shallow').write_text(cmd(mirror,'rev-parse','main').decode())
    if hazard=='graft':(mirror/'info/grafts').write_text('')
    with pytest.raises(R.RetirementError):
        R.backup_local(mirror,tmp_path/'backup','AirMLX',{'refs/heads/main':'a'*40},max_bytes=16*1024**2)
    assert not (tmp_path/'backup').exists()


def test_existing_backup_and_source_nested_path_refused(mirror,tmp_path):
    dest=tmp_path/'backup';dest.mkdir();(dest/'keep').write_text('keep')
    with pytest.raises(R.RetirementError):R.backup_local(mirror,dest,'AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    with pytest.raises(R.RetirementError):R.backup_local(mirror,mirror/'archive','AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    assert (dest/'keep').read_text()=='keep'


def test_source_worktree_not_misrepresented_as_all_ref_mirror(mirror,tmp_path):
    with pytest.raises(R.RetirementError,match='bare'):
        R.backup_local(tmp_path/'work',tmp_path/'backup','AirMLX',R.refs(mirror),max_bytes=16*1024**2)


def add_tree_commit(mirror,mode,blob,path):
    tree=cmd(mirror,'mktree',data=f'{mode} {"commit" if mode=="160000" else "blob"} {blob}\t{path}\n'.encode()).decode().strip()
    # Commit-tree uses local config identity; still only a test mirror.
    cmd(mirror,'config','user.name','Fixture');cmd(mirror,'config','user.email','fixture@example.invalid')
    commit=cmd(mirror,'commit-tree',tree,'-p','main',data=b'fixture\n').decode().strip()
    cmd(mirror,'update-ref','refs/heads/extra',commit)


def test_lfs_pointer_without_real_object_is_not_complete(mirror,tmp_path):
    raw=b'weights data';sha=hashlib.sha256(raw).hexdigest()
    pointer=f'version https://git-lfs.github.com/spec/v1\noid sha256:{sha}\nsize {len(raw)}\n'.encode()
    blob=cmd(mirror,'hash-object','-w','--stdin',data=pointer).decode().strip();add_tree_commit(mirror,'100644',blob,'weights.bin')
    dest=tmp_path/'backup'
    with pytest.raises((R.RetirementError,FileNotFoundError)):
        R.backup_local(mirror,dest,'AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    assert (dest/'.incomplete').exists()
    assert not (dest/'preservation.json').exists()


def test_lfs_actual_bytes_are_copied_and_verified(mirror,tmp_path):
    raw=b'weights data';sha=hashlib.sha256(raw).hexdigest()
    pointer=f'version https://git-lfs.github.com/spec/v1\noid sha256:{sha}\nsize {len(raw)}\n'.encode()
    blob=cmd(mirror,'hash-object','-w','--stdin',data=pointer).decode().strip();add_tree_commit(mirror,'100644',blob,'weights.bin')
    relative=Path('lfs/objects')/sha[:2]/sha[2:4]/sha
    (mirror/relative).parent.mkdir(parents=True);(mirror/relative).write_bytes(raw)
    result=R.backup_local(mirror,tmp_path/'backup','AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    assert result['lfs_copied']==[{'sha256':sha,'bytes':len(raw)}]
    assert (tmp_path/'backup'/relative).read_bytes()==raw
    assert (tmp_path/'backup/restore-test.git'/relative).read_bytes()==raw


def test_submodule_commit_is_not_submodule_backup(mirror,tmp_path):
    add_tree_commit(mirror,'160000','1'*40,'submodule')
    result=R.backup_local(mirror,tmp_path/'backup','AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    assert result['inventory']['submodule_commits']==['1'*40]
    assert result['submodule_content_verified'] is False


def test_real_placeholder_recipe_restores_without_upstream_repository(tmp_path):
    path=Path(__file__).parents[3]/'docs/consolidation/retirement/AI-Venture.recovery.json'
    recipe=json.loads(path.read_text());dest=tmp_path/'restored.git'
    result=R.restore_placeholder(recipe,dest)
    assert result['exact_commit']=='894a92367d789250128f746e8a004bedf584332e'
    assert R.inventory_objects(dest)['objects']==3
    assert cmd(dest,'show','main:.gitattributes').decode()==recipe['blob_text']
    with pytest.raises(R.RetirementError):R.restore_placeholder(recipe,dest)

@pytest.mark.parametrize('field',['commit_sha','tree_sha','blob_sha','commit_text','blob_text'])
def test_altered_recovery_recipe_never_creates_repo(tmp_path,field):
    path=Path(__file__).parents[3]/'docs/consolidation/retirement/AI-Venture.recovery.json'
    recipe=json.loads(path.read_text());recipe[field]='a'*40 if field.endswith('_sha') else 'changed'
    with pytest.raises(R.RetirementError):R.restore_placeholder(recipe,tmp_path/'bad')
    assert not (tmp_path/'bad').exists()


def test_administrative_checklist_defaults_to_blocked():
    result=R.assess({},{});assert result['status']=='blocked'
    assert result['repository_deletion_authorized'] is False
    assert 'backup_in_owner_custody' in result['blockers']


def test_git_wrapper_caps_output(mirror):
    with pytest.raises(R.RetirementError,match='bound'):
        R.git(mirror,'log','--format=fuller',cap=10)


def test_unknown_repo_cannot_label_a_backup(mirror,tmp_path):
    with pytest.raises(R.RetirementError):R.backup_local(mirror,tmp_path/'bad','Unrelated',R.refs(mirror))


def test_source_ref_change_during_backup_blocks_publication(mirror,tmp_path,monkeypatch):
    original=R.git;changed=[False]
    def race(root,*a,**kw):
        result=original(root,*a,**kw)
        if root==mirror and a[:2]==('bundle','create') and not changed[0]:
            changed[0]=True;original(mirror,'update-ref','refs/heads/concurrent',R.refs(mirror)['refs/heads/main'])
        return result
    monkeypatch.setattr(R,'git',race)
    with pytest.raises(R.RetirementError,match='moved'):
        R.backup_local(mirror,tmp_path/'backup','AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    assert (tmp_path/'backup/.incomplete').exists()


def test_independent_recovery_uses_only_bundle_not_source(mirror,tmp_path):
    result=R.backup_local(mirror,tmp_path/'backup','AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    mirror.rename(tmp_path/'original-hidden.git')
    restored=R.verify_backup(tmp_path/'backup',tmp_path/'standalone.git')
    assert restored['status']=='standalone-restore-verified'
    assert restored['refs']==result['refs']
    assert restored['source_repository_accessed'] is False


def test_corrupted_backup_never_claims_a_verified_restore(mirror,tmp_path):
    R.backup_local(mirror,tmp_path/'backup','AirMLX',R.refs(mirror),max_bytes=16*1024**2)
    p=tmp_path/'backup/history.bundle';p.write_bytes(p.read_bytes()+b'changed')
    with pytest.raises(R.RetirementError):R.verify_backup(tmp_path/'backup',tmp_path/'standalone.git')
    assert not (tmp_path/'standalone.git').exists()
