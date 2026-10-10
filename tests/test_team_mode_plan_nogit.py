"""No-Git checks of tools/prepare_team_modes.plan() over an in-memory committed tree.

The Git-backed fixtures live in test_team_mode_projection.py; these replace only
the three Git readers, so they also run where Git is unavailable.
"""
import ast
import importlib.util
import json
import os
import sys
from pathlib import Path, PurePosixPath

import pytest

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('team_modes_nogit', HERE / 'tools/prepare_team_modes.py')
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
CONTRACT = '# Modes\n## Teach me\nExplain.\n## Build with me\nCollaborate.\n## Execute and report\nVerify.\n'
APPS = Path('fixture-kirocrew_apps')
MB = 1024 * 1024
JOURNAL = 'learning-protocol/knowledge/german-a1-b2/morphology-migration-journal.json'


class Tree:
    """One committed app tree. Integer values stand for blobs of that size."""
    def __init__(self, app, files, contract=CONTRACT):
        self.app, self.files, self.contract = app, files, contract
        self.read, self.status, self.repos = [], [], []

    def repository(self, root, expected):
        self.repos.append(expected)
        return Path(root), ('a' if expected == 'kirocrew_apps' else 'b') * 40

    def git(self, root, *args):
        if args[0] == 'status':
            self.status.append(args)
            return b''
        assert args[0] == 'ls-tree'
        return b''.join(f'100644 blob {"0" * 40}\t{self.app}/{rel}'.encode() + b'\0' for rel in self.files)

    def read_blob(self, root, revision, path):
        self.read.append(path)
        assert Path(root) == APPS, root
        if path == M.MODE_PATH:
            return self.contract.encode()
        data = self.files[path.split('/', 1)[1]]
        if isinstance(data, int):
            if data > M.MAX_FILE:
                raise ValueError('Committed source file exceeds the size bound')
            data = b'x' * data
        return data


@pytest.fixture
def fake(monkeypatch):
    def install(tree):
        monkeypatch.setattr(M, 'repository', tree.repository)
        monkeypatch.setattr(M, 'git', tree.git)
        monkeypatch.setattr(M, 'read_blob', tree.read_blob)
        return tree
    return install


def agent(name, prompt):
    return (json.dumps({'name': name, 'prompt': prompt, 'tools': [], 'model': 'auto'}) + '\n').encode()


def learning_files(**extra):
    files = {'app.json': json.dumps({'name': 'learning-hub', 'agents': ['agents/tutor.json']}).encode(),
             'agents/tutor.json': agent('tutor', 'Tutor rules'),
             'learning-protocol/agents.md': b'guide\n',
             'learning-protocol/input/german_a1_b2_researched/study_package.json': 12 * MB,
             'learning-protocol/input/notes.md': b'owner input\n',
             JOURNAL: 20 * MB,
             'learning-protocol/knowledge/german-a1-b2/lexicon.json': b'{}\n'}
    files.update(extra)
    return files


def test_learning_hub_skips_protocol_inputs_and_journal(fake):
    tree = fake(Tree('learning-hub', learning_files()))
    report, files = M.plan(APPS, 'learning-hub')
    assert 'learning-protocol/agents.md' in files
    assert 'learning-protocol/knowledge/german-a1-b2/lexicon.json' in files
    assert not any(p.startswith('learning-protocol/input') for p in files)
    assert JOURNAL not in files and JOURNAL not in report['file_modes']
    assert not any('/learning-protocol/input/' in p or p.endswith(JOURNAL) for p in tree.read)
    assert CONTRACT.rstrip() in json.loads(files['agents/tutor.json'])['prompt']


def test_contract_is_read_from_kirocrew_apps_only(fake):
    tree = fake(Tree('learning-hub', learning_files()))
    M.plan(APPS, 'learning-hub')
    assert tree.repos == ['kirocrew_apps']
    assert M.MODE_PATH in tree.read


def test_an_oversized_file_outside_the_exclusions_is_still_refused(fake):
    fake(Tree('learning-hub', learning_files(**{'learning-protocol/knowledge/big.json': 9 * MB})))
    with pytest.raises(ValueError, match='size bound'):
        M.plan(APPS, 'learning-hub')


def test_exclusion_is_exact_and_learning_hub_only():
    assert M.excluded('learning-hub', PurePosixPath('learning-protocol/input'))
    assert M.excluded('learning-hub', PurePosixPath('learning-protocol/input/a/b.json'))
    assert M.excluded('learning-hub', PurePosixPath(JOURNAL))
    assert not M.excluded('learning-hub', PurePosixPath('learning-protocol/inputs/a.json'))
    assert not M.excluded('learning-hub', PurePosixPath(JOURNAL + '.bak'))
    assert not M.excluded('learning-hub', PurePosixPath('learning-protocol/knowledge/german-a1-b2/lexicon.json'))
    assert not M.excluded('venture-control', PurePosixPath('learning-protocol/input/a.json'))


def test_exclusions_mirror_the_learning_hub_install_candidate():
    tree = ast.parse((HERE / 'learning-hub/prepare_install.py').read_text(encoding='utf-8'))
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and any(getattr(t, 'id', None) == 'EXCLUDED_PATHS' for t in n.targets))
    assert set(ast.literal_eval(node.value.args[0])) == set(M.EXCLUDED_PATHS['learning-hub'])


def aws_files(prompt='AWS gates\n' + CONTRACT, name='aws-agent'):
    return {'app.json': json.dumps({'name': 'aws-operations', 'agents': ['agents/aws-agent.json']}).encode(),
            'agents/aws-agent.json': agent(name, prompt)}


def test_aws_agent_passes_through_and_reads_no_agents_repo_copy(fake):
    tree = fake(Tree('aws-operations', aws_files()))
    report, files = M.plan(APPS, 'aws-operations')
    assert files['agents/aws-agent.json'] == aws_files()['agents/aws-agent.json']
    assert report['agents'][0]['before_sha256'] == report['agents'][0]['after_sha256']
    assert not any('agents/aws-agent/agent.json' in p for p in tree.read)
    assert tree.status and not any('agents/aws-agent/agent.json' in args for args in tree.status)


def test_aws_agent_without_the_contract_is_refused(fake):
    fake(Tree('aws-operations', aws_files(prompt='AWS gates only')))
    with pytest.raises(ValueError, match='shared mode contract'):
        M.plan(APPS, 'aws-operations')


def test_aws_app_must_declare_the_canonical_aws_agent(fake):
    fake(Tree('aws-operations', aws_files(name='other-agent')))
    with pytest.raises(ValueError, match='canonical aws-agent'):
        M.plan(APPS, 'aws-operations')


def aws_with_conductor(conductor_prompt='Conductor gates\n' + CONTRACT, conductor='aws-operations-conductor'):
    files = aws_files()
    files['app.json'] = json.dumps({'name': 'aws-operations',
                                    'agents': ['agents/aws-agent.json', 'agents/conductor.json']}).encode()
    files['agents/conductor.json'] = agent(conductor, conductor_prompt)
    return files


def test_aws_agent_and_its_conductor_both_pass_through(fake):
    fake(Tree('aws-operations', aws_with_conductor()))
    report, files = M.plan(APPS, 'aws-operations')
    assert {r['agent'] for r in report['agents']} == {'aws-agent', 'aws-operations-conductor'}
    assert all(r['before_sha256'] == r['after_sha256'] for r in report['agents'])
    assert files['agents/conductor.json'] == aws_with_conductor()['agents/conductor.json']


def test_aws_conductor_needs_the_contract_and_its_exact_name(fake):
    fake(Tree('aws-operations', aws_with_conductor(conductor_prompt='Conductor gates only')))
    with pytest.raises(ValueError, match='shared mode contract'):
        M.plan(APPS, 'aws-operations')
    fake(Tree('aws-operations', aws_with_conductor(conductor='venture-control-conductor')))
    with pytest.raises(ValueError, match='canonical aws-agent'):
        M.plan(APPS, 'aws-operations')


def _link_dir(target, link, monkeypatch):
    """A directory link prepare() must not follow: a junction on Windows, else a symlink.

    On POSIX the symlink is hidden from is_symlink(), which is exactly how a Windows
    junction looks to it, so the test proves the same blind spot on every OS.
    """
    if sys.platform == 'win32':
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)
        real = Path.is_symlink
        monkeypatch.setattr(Path, 'is_symlink', lambda self: False if self == link else real(self))


def test_candidate_never_writes_into_the_apps_agents_folder(monkeypatch, tmp_path):
    root = tmp_path / 'apple-engineering-control'
    (root / 'agents').mkdir(parents=True)
    (root / 'agents/lead.json').write_bytes(b'{}\n')
    before = sorted(p.relative_to(root).as_posix() for p in root.rglob('*'))
    link = root / '.team-candidates'
    _link_dir(root / 'agents', link, monkeypatch)
    monkeypatch.setattr(M, 'plan', lambda apps_root, app: (
        {'file_modes': {}}, {'agents/lead.json': b'PROJECTED\n', 'app.json': b'{}\n'}))
    try:
        with pytest.raises(ValueError, match='symlink or junction'):
            M.prepare(tmp_path, 'apple-engineering-control', 'candidate')
        after = sorted(p.relative_to(root).as_posix() for p in (root / 'agents').rglob('*'))
        assert after == ['agents/lead.json'] and (root / 'agents/lead.json').read_bytes() == b'{}\n'
        assert before == ['agents', 'agents/lead.json']
    finally:
        if sys.platform == 'win32':
            os.rmdir(link)  # removes the junction, not its target


def test_apple_projection_stays_in_the_candidate(monkeypatch, tmp_path):
    # S-A1: apple-engineering-control's agents/ is generated by tools/apple_team.py and
    # verify_package.py fails on drift, so a projection may land in the candidate only.
    app = HERE / 'apple-engineering-control'
    manifest = json.loads((app / 'app.json').read_text(encoding='utf-8'))
    files = {'app.json': (app / 'app.json').read_bytes()}
    files.update({rel: (app / rel).read_bytes() for rel in manifest['agents']})
    contract = (HERE / M.MODE_PATH).read_text(encoding='utf-8')
    root = tmp_path / 'apple-engineering-control'
    for rel, data in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
    before = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}
    tree = Tree('apple-engineering-control', files, contract=contract)
    monkeypatch.setattr(M, 'repository', lambda root_, expected: (Path(root_), 'a' * 40))
    monkeypatch.setattr(M, 'git', tree.git)
    monkeypatch.setattr(M, 'read_blob', lambda root_, revision, path: (
        contract.encode() if path == M.MODE_PATH else files[path.split('/', 1)[1]]))
    result = M.prepare(tmp_path, 'apple-engineering-control', 'apple-modes')
    candidate = Path(result['candidate'])
    assert candidate == root / '.team-candidates' / 'apple-modes'
    after = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*')
             if p.is_file() and '.team-candidates' not in p.relative_to(root).parts}
    assert after == before  # agents/ and app.json are byte-for-byte untouched
    for rel in manifest['agents']:
        projected = json.loads((candidate / rel).read_text(encoding='utf-8'))['prompt']
        assert projected.count(M.MARKER) == 1 and M.MARKER not in json.loads(files[rel])['prompt']


def sec_files():
    return {'app.json': json.dumps({'name': 'software-engineering-control',
                                    'agents': ['agents/lead.json', 'agents/coder.json']}).encode(),
            'agents/lead.json': agent('software-engineering-lead-swe', 'Lead rules'),
            'agents/coder.json': agent('implementation-engineer-swe', 'Coder rules')}


def test_software_engineering_control_is_a_projection_target(fake):
    # SE-T2 (R13-E-D4): its prompts get the canonical block like the other specialist apps.
    fake(Tree('software-engineering-control', sec_files()))
    report, files = M.plan(APPS, 'software-engineering-control')
    assert [r['agent'] for r in report['agents']] == ['software-engineering-lead-swe', 'implementation-engineer-swe']
    for rel in ('agents/lead.json', 'agents/coder.json'):
        prompt = json.loads(files[rel])['prompt']
        assert prompt.count(M.MARKER) == 1 and CONTRACT.rstrip() in prompt


def test_the_shipped_software_engineering_control_prompts_project(fake):
    # Every prompt the app ships today accepts the block: no marker conflict, no capability change.
    app = HERE / 'software-engineering-control'
    manifest = json.loads((app / 'app.json').read_text(encoding='utf-8'))
    files = {'app.json': (app / 'app.json').read_bytes()}
    files.update({rel: (app / rel).read_bytes() for rel in manifest['agents']})
    contract = (HERE / M.MODE_PATH).read_text(encoding='utf-8')
    fake(Tree('software-engineering-control', files, contract=contract))
    report, out = M.plan(APPS, 'software-engineering-control')
    assert len(report['agents']) == len(manifest['agents'])
    for rel in manifest['agents']:
        assert json.loads(out[rel])['prompt'].count(M.MARKER) == 1


def test_an_empty_contract_is_refused_for_aws(fake):
    fake(Tree('aws-operations', aws_files(), contract=''))
    with pytest.raises(ValueError, match='incomplete'):
        M.plan(APPS, 'aws-operations')
