from pathlib import Path


def test_training_fixture_remains_intentionally_broken():
    text = (Path(__file__).parents[1] / "Sources" / "BrokenExample.txt").read_text()
    assert 'Validate restored identifiers against current data and fall back to a stable route.' in text, "Expected failure before corrected reference patch is applied"
