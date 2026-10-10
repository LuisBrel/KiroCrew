"""setup/session-folders.json follows the shared contract (docs/schemas/session-folders.schema.json
at the repository root): one team folder, a Conductor folder for the app's own conductor, and one
folder per other shipped agent, each with that agent as its default."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r'^[^/\\\s\x00-\x1f\x7f](?:[^/\\\x00-\x1f\x7f]{0,98}[^/\\\s\x00-\x1f\x7f])?$')


def test_session_folders_match_the_contract_and_the_shipped_agents():
    doc = json.loads((ROOT / 'setup/session-folders.json').read_text(encoding='utf-8'))
    manifest = json.loads((ROOT / 'app.json').read_text(encoding='utf-8'))
    agents = [json.loads((ROOT / p).read_text(encoding='utf-8'))['name'] for p in manifest['agents']]
    assert set(doc) == {'schema', 'app', 'folders'} and doc['schema'] == 1 and doc['app'] == manifest['name']
    folders = doc['folders']
    assert 1 <= len(folders) <= 40
    paths = [f['path'] for f in folders]
    assert len(paths) == len(set(paths))
    for f in folders:
        assert set(f) == {'path', 'default_agent'}
        for part in f['path'].split('/'):
            assert NAME.match(part) and part not in ('.', '..') and part.lower() != 'root' and not re.fullmatch(r'[0-9a-f]{12}', part), part
        assert f['default_agent'] is None or f['default_agent'] in agents + ['kirocrew-conductor', 'kirocrew-worker']
    team = folders[0]
    assert team == {'path': 'Research Studio', 'default_agent': None}
    for i, f in enumerate(folders[1:], 1):
        parent = f['path'].rsplit('/', 1)[0]
        assert parent in paths[:i], f['path']
    assert {'path': 'Research Studio/Conductor', 'default_agent': 'research-studio-conductor'} in folders
    assert 'research-studio-conductor' in agents
    # KiroCrew links only the skill directories app.json lists; W's vendored setup skill must be one.
    assert 'setup/session-folders' in manifest['skills']
    assert (ROOT / 'setup/session-folders/SKILL.md').is_file() and (ROOT / 'setup/session-folders/session_folders.py').is_file()
    for agent in agents:
        if agent != 'research-studio-conductor':
            assert {'path': 'Research Studio/' + agent, 'default_agent': agent} in folders
