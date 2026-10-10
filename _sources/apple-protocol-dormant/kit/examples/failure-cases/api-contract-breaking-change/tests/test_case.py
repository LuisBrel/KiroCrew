from pathlib import Path


def test_training_fixture_remains_intentionally_broken():
    text = (Path(__file__).parents[1] / "Sources" / "BrokenExample.txt").read_text()
    assert 'Add a compatible field/version, maintain old clients, and run contract diff gates.' in text, "Expected failure before corrected reference patch is applied"
