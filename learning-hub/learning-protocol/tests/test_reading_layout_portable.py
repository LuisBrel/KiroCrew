"""Shared reading modules and authoring standard must travel with portable packs."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTABLE = ROOT.parent / 'skills/study-pack'
SHARED = ('reading_layout.py', 'audit_reading_layout.py', 'annotated_teaching.py', 'unified_study_guide.py')


def test_reading_modules_match_portable_and_declared_hashes():
    manifest = json.loads((PORTABLE / 'runtime/shared-renderer-manifest.json').read_text())
    for name in SHARED:
        canonical = (ROOT / 'tools' / name).read_bytes()
        assert canonical == (PORTABLE / 'runtime/tools' / name).read_bytes(), name
        assert hashlib.sha256(canonical).hexdigest() == manifest['shared_modules'][name], name


def test_sync_command_includes_reading_modules():
    tree = ast.parse((ROOT / 'tools/sync_portable_visuals.py').read_text())
    values = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == 'shared' for t in node.targets))
    names = ast.literal_eval(values)
    assert len(names) == len(set(names))
    assert set(SHARED).issubset(set(names))


def test_portable_authoring_reference_matches_canonical_standard():
    assert (ROOT / 'docs/design/structured-reading-standard.md').read_bytes() == (
        PORTABLE / 'references/structured-reading.md').read_bytes()



def test_portable_adapter_has_no_drift():
    from tools.sync_portable_visuals import prepare
    drift = prepare()
    assert drift == {}, sorted(p.relative_to(ROOT.parent).as_posix() for p in drift)


def test_html_renderer_travels_whole_and_the_p9_reader_does_not():
    from tools.sync_portable_visuals import RETIRED, html_modules
    manifest = json.loads((PORTABLE / 'runtime/shared-renderer-manifest.json').read_text(encoding='utf-8'))
    names = html_modules()
    assert 'guide_coverage.py' in names and 'guide_html/render.py' in names and 'guide_html/learner_view.py' in names
    for name in names:
        canonical = (ROOT / 'tools' / name).read_bytes()
        assert canonical == (PORTABLE / 'runtime/tools' / name).read_bytes(), name
        assert hashlib.sha256(canonical).hexdigest() == manifest['shared_modules'][name], name
    assert 'guide_progress_reader.py' in RETIRED
    for name in RETIRED:
        assert not (PORTABLE / 'runtime/tools' / name).exists(), name
        assert name not in manifest['shared_modules'], name
