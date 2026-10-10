from pathlib import Path


def test_training_fixture_remains_intentionally_broken():
    text = (Path(__file__).parents[1] / "Sources" / "BrokenExample.txt").read_text()
    assert 'Use an ownership-aware capture and cancel the callback during teardown.' in text, "Expected failure before corrected reference patch is applied"
