import json
from pathlib import Path
from apple_agents_core.schema_validation import local_validator
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1]
def test_all_schema_examples_validate():
    matched=0
    for example in (ROOT/"fixtures/schema-examples").glob("*.json"):
        schema=ROOT/"schemas"/(example.stem+".schema.json")
        if schema.exists():
            local_validator(schema, ROOT).validate(json.loads(example.read_text())); matched+=1
    assert matched>=20
def test_control_plane_health_and_auth(monkeypatch,tmp_path):
    monkeypatch.setenv("APPLE_AGENTS_WORKSPACE",str(tmp_path)); monkeypatch.setenv("APPLE_AGENTS_API_TOKEN","test-token")
    import importlib, control_plane_api.app as module
    module=importlib.reload(module); client=TestClient(module.app)
    assert client.get("/health").status_code==200
    assert client.get("/v1/status").status_code==401
    response=client.get("/v1/status",headers={"Authorization":"Bearer test-token"}); assert response.status_code in {200,409}
