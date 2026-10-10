"""Repository-owned exports and lossless Desktop relocation."""
from pathlib import Path
import pytest
from tests.host_caps import symlink_to
from tools.local_artifacts import export_destination
from tools.organize_desktop_exports import plan_move, move_checked, inventory


def roots(tmp_path):
    desktop=tmp_path/'Desktop';desktop.mkdir()
    owner=desktop/'agents'/'learning-protocol';owner.mkdir(parents=True)
    return desktop,owner


def test_default_and_relative_exports_are_inside_owner(tmp_path,monkeypatch):
    _,owner=roots(tmp_path)
    monkeypatch.chdir(tmp_path)
    default=export_destination(root=owner)
    assert default.is_relative_to(owner/'output'/'exports')
    assert export_destination('output/exports/version-1',root=owner)==owner/'output/exports/version-1'
    assert not (owner/'output').exists()  # Planning is not writing.


def test_external_output_requires_explicit_opt_in(tmp_path):
    desktop,owner=roots(tmp_path)
    target=desktop/'Learning_Guides_new'
    with pytest.raises(ValueError):export_destination(target,root=owner)
    assert export_destination(target,root=owner,allow_external=True)==target


def test_symlink_escape_and_traversal_are_rejected(tmp_path):
    desktop,owner=roots(tmp_path)
    (owner/'output').mkdir()
    symlink_to(owner/'output'/'exports', desktop, target_is_directory=True)
    with pytest.raises(ValueError):export_destination('output/exports/new',root=owner)
    with pytest.raises(ValueError):export_destination('../outside',root=owner)


def test_exact_export_movement_preserves_every_byte_and_empty_directory(tmp_path):
    desktop,owner=roots(tmp_path)
    source=desktop/'Learning_Protocol_fixture';source.mkdir()
    (source/'personal.docx').write_bytes(b'original user-owned bytes including progress')
    (source/'empty').mkdir()
    target=owner/'output'/'exports'/'archive'/source.name
    plan=plan_move(source,target,root=owner,desktop=desktop)
    assert source.exists() and not target.exists()
    result=move_checked(plan)
    assert result['status']=='moved_and_hash_verified'
    assert not source.exists() and inventory(target)==plan['inventory']
    assert (target/'empty').is_dir()


def test_destination_collision_never_overwrites(tmp_path):
    desktop,owner=roots(tmp_path)
    source=desktop/'Learning_Guides_fixture.zip';source.write_bytes(b'new')
    target=owner/'output/exports'/source.name;target.parent.mkdir(parents=True);target.write_bytes(b'old')
    with pytest.raises(FileExistsError):plan_move(source,target,root=owner,desktop=desktop)
    assert source.read_bytes()==b'new' and target.read_bytes()==b'old'


def test_source_changed_after_plan_is_not_moved(tmp_path):
    desktop,owner=roots(tmp_path)
    source=desktop/'Learning_Guides_fixture.zip';source.write_bytes(b'before')
    target=owner/'output/exports'/source.name
    plan=plan_move(source,target,root=owner,desktop=desktop)
    source.write_bytes(b'edited after planning')
    with pytest.raises(ValueError):move_checked(plan)
    assert source.exists() and not target.exists()


def test_unrelated_items_and_repositories_are_not_cleanup_targets(tmp_path):
    desktop,owner=roots(tmp_path)
    unrelated=desktop/'Personal';unrelated.mkdir()
    with pytest.raises(ValueError):plan_move(unrelated,owner/'output/exports/Personal',root=owner,desktop=desktop)
    repo=desktop/'Learning_Guides_repo';repo.mkdir();(repo/'.git').mkdir()
    with pytest.raises(ValueError):plan_move(repo,owner/'output/exports'/repo.name,root=owner,desktop=desktop)
    assert unrelated.exists() and repo.exists()


def test_nested_symlink_is_not_followed_or_deleted(tmp_path):
    desktop,owner=roots(tmp_path)
    source=desktop/'Learning_Guides_fixture';source.mkdir()
    secret=tmp_path/'private';secret.write_bytes(b'not a learning artifact')
    symlink_to(source/'shortcut', secret)
    with pytest.raises(ValueError):plan_move(source,owner/'output/exports'/source.name,root=owner,desktop=desktop)
    assert secret.read_bytes()==b'not a learning artifact'


@pytest.mark.parametrize('module_name,function_name',[
    ('tools.export_guides','export'),('tools.package_unified_review','package_review')])
def test_real_export_commands_reject_desktop_before_reading_courses(tmp_path,monkeypatch,module_name,function_name):
    import importlib
    desktop,owner=roots(tmp_path)
    module=importlib.import_module(module_name)
    monkeypatch.setattr(module,'ROOT',owner)
    def forbidden(*args,**kwargs):raise AssertionError('Should reject destination before auditing')
    monkeypatch.setattr(module,'audit',forbidden)
    with pytest.raises(ValueError):getattr(module,function_name)(desktop/'Learning_Guides_out.zip')
    assert not (desktop/'Learning_Guides_out.zip').exists()


def test_destination_symlink_changed_after_plan_is_rejected(tmp_path):
    desktop,owner=roots(tmp_path)
    source=desktop/'Learning_Guides_fixture.zip';source.write_bytes(b'preserve')
    target=owner/'output/exports'/source.name
    plan=plan_move(source,target,root=owner,desktop=desktop)
    target.parent.parent.mkdir(parents=True)
    symlink_to(target.parent, desktop, target_is_directory=True)
    with pytest.raises(ValueError):move_checked(plan)
    assert source.read_bytes()==b'preserve'
