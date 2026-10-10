from pathlib import Path

import pytest

from runtime.buzz_relay_probe import BuzzRelayProbe, BuzzRelayProbeError, load_probe_artifact


def test_probe_dispatches_to_in_process_runner_without_worker_or_credentials(tmp_path, monkeypatch):
    artifact = tmp_path / "outbox" / "digest.md"
    artifact.parent.mkdir()
    artifact.write_text("# synthetic digest\n", encoding="utf-8")
    calls = []

    def fake_runner(request):
        calls.append(dict(request))
        return {"status": "accepted", "receipt_id": "synthetic-receipt-1"}

    monkeypatch.setenv("BUZZ_PRIVATE_KEY", "must-not-be-read")
    result = BuzzRelayProbe(tmp_path).dispatch(artifact, fake_runner)

    assert result["status"] == "verified_synthetic"
    assert result["receipt_id"] == "synthetic-receipt-1"
    assert calls[0]["operation"] == "buzz.message.send"
    assert calls[0]["side_effects"] == {
        "network": False,
        "credentials": False,
        "acp_worker_start": False,
    }


def test_probe_rejects_runner_receipt_and_outside_artifact(tmp_path):
    artifact = tmp_path / "digest.md"
    artifact.write_text("digest\n", encoding="utf-8")
    with pytest.raises(BuzzRelayProbeError, match="accepted receipt"):
        BuzzRelayProbe(tmp_path).dispatch(artifact, lambda request: {"status": "rejected"})

    outside = Path(tmp_path.parent) / "outside.md"
    outside.write_text("outside\n", encoding="utf-8")
    with pytest.raises(BuzzRelayProbeError, match="inside"):
        BuzzRelayProbe(tmp_path).build_request(outside)


def test_probe_metadata_reader_is_read_only(tmp_path):
    metadata = tmp_path / "digest.json"
    metadata.write_text('{"publication_id":"pub-1"}\n', encoding="utf-8")
    assert load_probe_artifact(tmp_path, metadata)["publication_id"] == "pub-1"
