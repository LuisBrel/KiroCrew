from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH_PATH = ROOT / "runtime" / "qwen" / "lilicorr-drafter-patch.py"


def _load_patch():
    spec = importlib.util.spec_from_file_location("lilicorr_patch_under_test", PATCH_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_lilicorr_patch_is_idempotent(tmp_path: Path) -> None:
    patch = _load_patch()
    target = tmp_path / "lilicorr_draft.py"
    target.write_text(
        "class LiLiCorrSelector:\n"
        "    predecessor_codebook = None\n"
        "    successor_codebook = None\n"
        "\n"
        "def first(selector):\n"
        "    return isinstance(selector, LiLiCorrSelector)\n"
        "\n"
        "def second(selector):\n"
        "    return isinstance(selector, LiLiCorrSelector)\n",
        encoding="utf-8",
    )

    assert not patch.is_patched(target.read_text(encoding="utf-8"))
    assert patch.apply(target) == "patched"
    text = target.read_text(encoding="utf-8")
    assert patch.is_patched(text)
    assert text.count(patch.NEW_CHECK) == 2
    assert patch.apply(target) == "already patched"
