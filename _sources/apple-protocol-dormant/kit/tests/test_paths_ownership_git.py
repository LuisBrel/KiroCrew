from pathlib import Path
import pytest
from apple_agents_core.errors import PolicyViolationError
from apple_agents_core.git_ops import validate_branch_name
from apple_agents_core.ownership import OwnershipClaim, claims_conflict, enforce_owned_path
from apple_agents_core.paths import canonicalize_repository_path, detect_casefold_collisions

def test_paths_reject_traversal_and_symlink_escape(tmp_path):
    root=tmp_path/"repo"; root.mkdir(); (root/"owned").mkdir(); outside=tmp_path/"outside"; outside.mkdir(); (root/"link").symlink_to(outside,target_is_directory=True)
    with pytest.raises(PolicyViolationError): canonicalize_repository_path(root,"../outside")
    with pytest.raises(PolicyViolationError): canonicalize_repository_path(root,"link/secret")
def test_casefold_and_ownership():
    assert detect_casefold_collisions(["A/File.swift","a/file.swift"])
    a=OwnershipClaim.create("IOS-101","exclusive",["apps/**"]); b=OwnershipClaim.create("API-202","exclusive",["apps/**"])
    assert claims_conflict(a,b,["apps/x.swift"]); enforce_owned_path("IOS-101","apps/x.swift",[a])
    with pytest.raises(PolicyViolationError): enforce_owned_path("API-202","apps/x.swift",[a])
def test_branch_policy():
    assert validate_branch_name("feature/task-reminders") == "feature/task-reminders"
    with pytest.raises(PolicyViolationError): validate_branch_name("main; rm -rf /")
