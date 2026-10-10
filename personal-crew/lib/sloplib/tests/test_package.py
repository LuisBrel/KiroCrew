from __future__ import annotations

import sloplib


def test_public_version_and_typed_schemas() -> None:
    assert sloplib.__version__ == "1.1.0"
    assert sloplib.URLValidationRequest(url="https://example.com").stage == "initial"
    assert sloplib.SanitizeRequest(content="ok").source_url == "unknown"
