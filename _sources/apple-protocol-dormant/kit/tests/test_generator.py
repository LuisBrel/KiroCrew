import pytest
from apple_project_generator.generator import GeneratorError, PlannedFile, apply_plan, new_app_plan, validate_generated, validate_name

def test_generator_dry_run_idempotency_and_no_overwrite(tmp_path):
    plan=new_app_plan("Orion","com.example.orion"); preview=apply_plan(tmp_path,plan,dry_run=True); assert preview.created
    apply_plan(tmp_path,plan); assert validate_generated(tmp_path)["status"]=="PASS"; again=apply_plan(tmp_path,plan); assert again.unchanged
    target=tmp_path/plan[0].path; target.write_text("changed")
    with pytest.raises(GeneratorError): apply_plan(tmp_path,plan)
def test_generator_rejects_names_and_traversal(tmp_path):
    for name in ["../Bad","123Bad","class"]:
        with pytest.raises(GeneratorError): validate_name(name)
    with pytest.raises(GeneratorError): apply_plan(tmp_path,[PlannedFile("../escape","x")])
