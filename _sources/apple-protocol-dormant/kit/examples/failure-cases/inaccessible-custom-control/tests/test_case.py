from pathlib import Path


def test_training_fixture_remains_intentionally_broken():
    text = (Path(__file__).parents[1] / "Sources" / "BrokenExample.txt").read_text()
    assert 'Use Button, provide an action label, identifier, focus behavior, and adequate hit target.' in text, "Expected failure before corrected reference patch is applied"
