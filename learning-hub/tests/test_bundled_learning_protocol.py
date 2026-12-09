"""The Learning app bundles Learning Protocol and its skills; the candidate must carry them.

Synthetic filesystem fixtures plus one bounded read of the real source tree. No
live host, gateway, learner state or model is touched.
"""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).parents[1]
COURSES = ('math-analysis', 'computer-vision', 'statistics', 'artificial-intelligence',
           'german', 'python', 'cloud-computing', 'oop-functional-python',
           'interdisciplinary-knowledge', 'communication-business')
BUNDLED_SKILLS = ('skills/course-tutor', 'skills/learning-protocol', 'skills/study-pack', 'skills/course-factory',
                  'setup/session-folders', 'skills/iu-academic-craft', 'skills/iu-portfolio', 'skills/iu-project-report',
                  'skills/iu-case-study', 'skills/iu-research-essay', 'skills/iu-oral-assignment',
                  'skills/syntea-ingestion')


def _load_preparer(monkeypatch):
    service = types.ModuleType('backend.service')
    service.COURSES = COURSES
    monkeypatch.setitem(sys.modules, 'backend.service', service)
    spec = importlib.util.spec_from_file_location('bundled_candidate_under_test', ROOT/'prepare_install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if sys.platform == 'win32':
        # Windows lstat/fstat disagree on st_ctime_ns (a pre-existing POSIX-only
        # race guard, app platform is macos/linux). Drop ctime so these tests can
        # exercise packaging here; the POSIX guard itself is unchanged.
        monkeypatch.setattr(module, '_stamp', lambda i: (i.st_dev, i.st_ino, i.st_size, i.st_mtime_ns))
    return module


@pytest.fixture
def context(tmp_path, monkeypatch):
    module = _load_preparer(monkeypatch)
    source = tmp_path/'source'
    (source/'agents').mkdir(parents=True)
    (source/'backend').mkdir()
    (source/'backend/course_catalog.py').write_text('COURSES = ()\n')
    (source/'mcp').mkdir()
    (source/'mcp/course.py').write_text('# synthetic entrypoint\n')
    (source/'mcp/conductor.py').write_text('# synthetic conductor entrypoint\n')
    for skill in BUNDLED_SKILLS:
        (source/skill).mkdir(parents=True)
        (source/skill/'SKILL.md').write_text('---\nname: synthetic\n---\n')
    for rel in module.BUNDLED_PROTOCOL:
        (source/rel).parent.mkdir(parents=True, exist_ok=True)
        (source/rel).write_text('# synthetic bundled runtime\n')
    authoring = source/'learning-protocol/input/course'
    authoring.mkdir(parents=True)
    (authoring/'study_package.json').write_text('{"authoring": "not packaged"}')
    journal = source/'learning-protocol/knowledge/german-a1-b2/morphology-migration-journal.json'
    journal.parent.mkdir(parents=True)
    journal.write_text('{"journal": "not packaged"}')
    (journal.parent/'lexicon.jsonl').write_text('{"kept": true}\n')
    (source/'learning-protocol/output').mkdir()
    (source/'learning-protocol/output/learner.json').write_text('{"private": "never packaged"}')
    manifest = {'name': 'learning-hub', 'agents': [f'agents/{c}.json' for c in COURSES]
                + [f'agents/{a}.json' for a in module.APP_AGENTS],
                'skills': list(BUNDLED_SKILLS)}
    for a, scope in module.APP_AGENTS.items():
        (source/'agents'/f'{a}.json').write_text(json.dumps({
            'name': a, 'prompt': 'Synthetic', 'includeMcpJson': False, 'resources': [],
            'tools': list(scope['tools']), 'allowedTools': list(scope['allowedTools'])}))
    (source/'app.json').write_text(json.dumps(manifest))
    for c in COURSES:
        (source/'agents'/f'{c}.json').write_text(json.dumps({
            'name': c, 'prompt': 'Synthetic', 'includeMcpJson': False, 'resources': [],
            'tools': ['@learning-hub:'+c], 'allowedTools': ['@learning-hub:'+c]}))
    ambient = tmp_path/'ambient.json'
    ambient.write_text(json.dumps({'mcpServers': {'external': {'command': 'never-run'}}}))
    return types.SimpleNamespace(m=module, src=source, dest=source/'data/candidate',
                                 installed=tmp_path/'installed/learning-hub', ambient=ambient)


def prepare(c, **kwargs):
    return c.m.prepare(c.src, c.dest, c.installed, c.ambient, **kwargs)


def test_source_manifest_declares_every_bundled_skill_and_they_exist():
    manifest = json.loads((ROOT/'app.json').read_text(encoding='utf-8'))
    assert tuple(manifest['skills']) == BUNDLED_SKILLS
    for skill in BUNDLED_SKILLS:
        assert (ROOT/skill/'SKILL.md').is_file(), skill
    for rel in ('learning-protocol/agents.md', 'learning-protocol/scripts/learning_hub.py',
                'learning-protocol/scripts/state_store.py', 'learning-protocol/tests'):
        assert (ROOT/rel).exists(), rel


def test_candidate_ships_skills_and_runtime_but_not_authoring_or_learner_output(context):
    c = context
    result = prepare(c)
    for skill in BUNDLED_SKILLS:
        assert (c.dest/skill/'SKILL.md').is_file()
    for rel in c.m.BUNDLED_PROTOCOL:
        assert (c.dest/rel).is_file()
    assert (c.dest/'learning-protocol/knowledge/german-a1-b2/lexicon.jsonl').is_file()
    assert not (c.dest/'learning-protocol/input').exists()
    assert not (c.dest/'learning-protocol/knowledge/german-a1-b2/morphology-migration-journal.json').exists()
    assert not (c.dest/'learning-protocol/output').exists()
    receipt = json.loads((c.dest/'install-candidate-provenance.json').read_text())
    assert not any(p.startswith('learning-protocol/input') for p in receipt['output_hashes'])
    assert result['python_command'] == 'python3'


def test_candidate_stages_only_allowlisted_guideline_data(context):
    c = context
    included = {
        'data/guidelines/iu/manifest.json': b'{}',
        'data/guidelines/iu/normalized/portfolio.json': b'{"rules": {}}',
        'data/guidelines/iu/raw/portfolio.pdf': b'%PDF-1.4\n%%EOF',
    }
    excluded = ('data/learner.json', 'data/bug-reports/index.json',
                'data/guidelines/iu/raw/upload.json', 'data/guidelines/iu/normalized/draft/portfolio.json')
    for rel, content in {**included, **dict.fromkeys(excluded, b'private')}.items():
        path = c.src / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    prepare(c)
    receipt = json.loads((c.dest/'install-candidate-provenance.json').read_text())
    assert {p for p in receipt['output_hashes'] if p.startswith('data/')} == set(included)
    for rel, content in included.items():
        assert (c.dest/rel).read_bytes() == content


def test_declared_skill_without_skill_md_refuses_before_output(context):
    c = context
    (c.src/'skills/study-pack/SKILL.md').unlink()
    with pytest.raises(ValueError, match='declared skill'):
        prepare(c)
    assert not c.dest.exists()


def test_learning_router_without_bundled_runtime_refuses(context):
    c = context
    (c.src/'learning-protocol/scripts/learning_hub.py').unlink()
    with pytest.raises(ValueError, match='Bundled Learning Protocol runtime'):
        prepare(c)
    assert not c.dest.exists()


def test_default_interpreter_is_python3_everywhere(context):
    c = context
    prepare(c)
    manifest = json.loads((c.dest/'app.json').read_text())
    assert {e['command'] for e in manifest['mcpServers'].values()} == {'python3'}
    spec = json.loads((c.dest/'agents/german.json').read_text())
    assert {e['command'] for e in spec['mcpServers'].values()} == {'python3'}


@pytest.mark.parametrize('command', ['python3.12', 'python', 'py.exe'])
def test_bare_python_launcher_is_configurable(context, command):
    c = context
    result = prepare(c, python_command=command)
    manifest = json.loads((c.dest/'app.json').read_text())
    assert {e['command'] for e in manifest['mcpServers'].values()} == {command}
    assert result['python_command'] == command


def test_absolute_interpreter_path_is_accepted(context):
    c = context
    prepare(c, python_command=sys.executable)
    manifest = json.loads((c.dest/'app.json').read_text())
    assert manifest['mcpServers']['python']['command'] == sys.executable


@pytest.mark.parametrize('command', ['', ' python3', 'bash -c x', 'node', 'relative/python3',
                                     '/definitely/missing/python3', 'python3\n'])
def test_unsafe_or_unknown_interpreter_refuses_before_output(context, command):
    c = context
    with pytest.raises(ValueError, match='Python launcher'):
        prepare(c, python_command=command)
    assert not c.dest.exists()


def test_real_source_tree_fits_the_candidate_bounds(monkeypatch):
    module = _load_preparer(monkeypatch)
    files, _modes = module._snapshot(ROOT.resolve())
    assert sum(len(raw) for raw in files.values()) <= module.MAX_TOTAL
    assert len(files) < module.MAX_ENTRIES
    assert not any(p.startswith(('learning-protocol/input/', 'learning-protocol/output/'))
                   for p in files)
    assert all(p.startswith('data/guidelines/iu/') for p in files if p.startswith('data/'))
    for skill in BUNDLED_SKILLS:
        assert skill + '/SKILL.md' in files
    assert all(p in files for p in module.BUNDLED_PROTOCOL)


def _isolation(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT/'backend'))
    spec = importlib.util.spec_from_file_location('isolation_launch_under_test', ROOT/'backend/isolation.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_admission_expects_the_interpreter_the_app_declares(tmp_path, monkeypatch):
    iso = _isolation(monkeypatch)
    (tmp_path/'app.json').write_text(json.dumps({'mcpServers': {'python': {'command': '/opt/py/bin/python3.12', 'args': []}}}))
    assert iso.declared_launch_command(tmp_path, 'python') == '/opt/py/bin/python3.12'
    assert iso.declared_launch_command(tmp_path, 'german') == 'python3'
    assert iso.declared_launch_command(ROOT, 'python') == 'python3'


@pytest.mark.parametrize('body', ['{not json', json.dumps({'mcpServers': {'python': {'command': ''}}}),
                                  json.dumps({'mcpServers': {'python': {'command': 7}}})])
def test_unreadable_or_invalid_declared_command_fails_closed(tmp_path, monkeypatch, body):
    iso = _isolation(monkeypatch)
    (tmp_path/'app.json').write_text(body)
    with pytest.raises(iso.IsolationError):
        iso.declared_launch_command(tmp_path, 'python')
