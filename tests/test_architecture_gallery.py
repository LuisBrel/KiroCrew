from pathlib import Path
from types import SimpleNamespace


def test_architecture_proxy_validates_identifiers_and_training_scope(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "ai-research-bench" / "backend"
    monkeypatch.syspath_prepend(str(folder))
    import studio_research
    calls = []
    def request(cfg, route, payload=None):
        calls.append((route, payload))
        return 200, {"ok": True}
    monkeypatch.setattr(studio_research, "_studio_request", request)
    cfg = SimpleNamespace(harkness_workbench_enabled=True)
    assert studio_research.read(cfg,"architecture-inventory",{})[0] == 200
    assert studio_research.read(cfg,"architecture-view",{"id":["native-1"],"base":["local-2"]})[0] == 200
    assert calls[-1][0].endswith("architecture-view?id=native-1&base=local-2")
    for params in [{"id":["../../escape"]},{"id":["one","two"]},{"base":["no-selection"]}]:
        assert studio_research.read(cfg,"architecture-view",params)[0] == 400
    assert studio_research.action(cfg,"architecture-studies",{"suite_id":"arbitrary"})[0] == 400
    cfg.harkness_workbench_enabled=False
    assert studio_research.action(cfg,"architecture-studies",{"suite_id":"custom-decoder-v1","recipe":{}})[0] == 403
