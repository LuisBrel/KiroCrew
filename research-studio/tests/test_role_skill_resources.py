"""Each controller role reaches its method skills through skill:// resources.

KiroCrew attaches a skill to an agent only through a ``skill://`` entry in the
agent's ``resources``; a skill named only in prose is never loaded. A role's
prompt quotes its method guidance from named curriculum checkpoints, so those
checkpoints' skills are the role's resources; ``rs-mentor`` guides every
checkpoint and carries all twelve. Offline: reads files, runs the doctor on a copy.
"""
import importlib.util
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / 'app.json').read_text(encoding='utf-8'))
STEPS = json.loads((ROOT / 'curriculum/core.json').read_text(encoding='utf-8'))['steps']
RESEARCH = [s for s in MANIFEST['skills'] if s.startswith('skills/')]
ROLES = [r for r in MANIFEST['agents'] if Path(r).stem.startswith('rs-')]


def uri(skill):
    return 'skill://~/.kiro/crew/skills/research-studio/' + skill.split('/')[-1] + '/SKILL.md'


def profile(rel, root=ROOT):
    return json.loads((root / rel).read_text(encoding='utf-8'))


def taught_skills(prompt):
    marker = 'Original method guidance'
    if marker not in prompt:
        return None
    guidance = prompt[prompt.index(marker):]
    named = {'skills/research-' + s['id'] for s in STEPS if '\n' + s['title'] + '\n' in guidance}
    return [s for s in RESEARCH if s in named]


def test_every_role_maps_the_skills_its_prompt_teaches():
    assert len(ROLES) == 7
    for rel in ROLES:
        spec = profile(rel)
        skills = taught_skills(spec['prompt'])
        if skills is None:
            assert spec['name'] == 'rs-mentor', rel
            skills = RESEARCH
        assert skills, rel
        assert spec['resources'] == [uri(s) for s in skills], rel


def test_doctor_accepts_research_skills_on_a_role_and_refuses_anything_else(tmp_path):
    loader = importlib.util.spec_from_file_location('rs_doctor_roles', ROOT / 'tools/doctor.py')
    doctor = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(doctor)
    copy = tmp_path / 'app'
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache', 'SHA256SUMS.json'))
    role = copy / 'agents/rs-supervisor.json'
    base = profile('agents/rs-supervisor.json', copy)

    def accepted(resources):
        role.write_text(json.dumps(dict(base, resources=resources), indent=2), encoding='utf-8')
        return doctor.check_package(copy)['ok']

    assert accepted([uri('skills/research-design'), uri('skills/research-question')])
    for bad in ([uri('setup/session-folders')],
                [uri('skills/research-question'), uri('skills/research-design')],
                [uri('skills/research-question')] * 2,
                ['skill://~/.kiro/crew/skills/other-app/research-question/SKILL.md'],
                ['file://~/.kiro/steering/**/*.md'],
                []):
        assert not accepted(bad), bad
