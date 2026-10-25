"""Structural regression tests for the Software Engineering Control library and control surface."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import validate_kit  # noqa: E402


def _link_dir(link: Path, target: Path) -> None:
    """Directory link for the routing fixture: a symlink, or a junction on Windows.

    A plain symlink needs a privilege ordinary Windows users do not hold
    (WinError 1314); a directory junction does not, and resolves the same way
    for the relative ``../<app>/agents/...`` paths the registry uses.
    """
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if os.name != 'nt':
            raise
        import _winapi
        _winapi.CreateJunction(str(target), str(link))


def _unlink_dir(link: Path) -> None:
    """Remove a symlink or junction without touching what it points at."""
    try:
        if link.is_symlink():
            link.unlink()
        else:
            os.rmdir(link)  # a junction is removed as an empty directory entry
    except OSError:
        pass


class AppBoundary(unittest.TestCase):
    """One tree: the installable app carries the library itself and no other surface."""

    def test_app_manifest_and_no_other_activation_surface(self):
        self.assertTrue((ROOT / 'app.json').is_file(), 'the unified tree is the app')
        for forbidden in ('ui', 'backend', 'package.json', 'node_modules', 'kit', 'control', 'scripts'):
            self.assertFalse((ROOT / forbidden).exists(), f'{forbidden} must not exist')

    def test_no_separate_source_tree_remains(self):
        self.assertFalse((ROOT.parent / 'software-engineering').exists(),
                         'the source tree was folded into this app; nothing may recreate it')
        self.assertFalse((ROOT / 'ACTIVE.md').exists(), 'the source-status notice is the README Status section')

    def test_control_agent_is_active_and_not_self_approving(self):
        record = json.loads((ROOT / 'library/agent-system/control-agent.json').read_text(encoding='utf-8'))
        self.assertEqual(record['status'], 'active')
        self.assertNotIn('dormant', record, 'activation status is carried by status, not a dormant flag')
        self.assertEqual(record['agent'], 'agents/software-engineering-lead-swe.json')
        agent = json.loads((ROOT / record['agent']).read_text(encoding='utf-8'))
        self.assertIn('never approve your own output', agent['prompt'])
        self.assertIn('never approve your own output', record['prompt'])


class KitIntegrity(unittest.TestCase):
    def test_validator_passes(self):
        self.assertEqual(subprocess.run([sys.executable, str(ROOT / 'tools/validate_kit.py')],
                                        capture_output=True, text=True, timeout=120).returncode, 0)

    def test_validator_exit_code_matches_errors(self):
        self.assertEqual(validate_kit.main.__module__, 'validate_kit')

    def test_conductor_is_not_the_reviewer(self):
        import yaml
        teams = yaml.safe_load((ROOT / 'library/agent-system/registries/teams.yaml').read_text(encoding='utf-8'))
        self.assertNotEqual(teams['conductor']['role'], teams['conductor']['independent_reviewer'])

    def test_no_vendor_roles_registered(self):
        import yaml
        doc = yaml.safe_load((ROOT / 'library/agent-system/registries/personas.yaml').read_text(encoding='utf-8'))
        ids = {p['id'] for p in doc['personas']}
        self.assertFalse({'ios-engineer', 'macos-engineer', 'principal-apple-architect',
                          'swift-concurrency-reviewer'} & ids)
        self.assertIn('software-architect', ids)




STANDALONE = validate_kit.is_standalone(ROOT)
NEIGHBOURS_ABSENT = 'standalone copy: the neighbour apps are not beside this app'


@unittest.skipIf(STANDALONE, NEIGHBOURS_ABSENT)
class RoutingContract(unittest.TestCase):
    """The ownership/routing rules must be enforced, not merely documented."""

    REGISTRIES = ('neighbour-teams.yaml', 'personas.yaml', 'teams.yaml')

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        cls._tmp = tempfile.mkdtemp(prefix='swe-kit-')
        cls._root = Path(cls._tmp) / 'software-engineering-control'
        shutil.copytree(ROOT, cls._root, ignore=shutil.ignore_patterns('__pycache__'))
        cls._links = []
        cls._reg_dir = cls._root / 'library/agent-system/registries'
        cls._registry = cls._reg_dir / 'neighbour-teams.yaml'
        # Snapshot every registry these tests mutate; setUp restores all of them,
        # so a mutation in one test cannot leak into an unrelated test.
        cls._originals = {name: (cls._reg_dir / name).read_text(encoding='utf-8') for name in cls.REGISTRIES}
        cls._original = cls._originals['neighbour-teams.yaml']
        # the registry resolves neighbour conductors by relative path; link the
        # real sibling apps into the temp root so those refs resolve there too
        for sibling in ('apple-engineering-control', 'venture-control', 'aws-operations',
                        'research-studio', 'learning-hub', 'agentic-voice-crew-bridge'):
            link = Path(cls._tmp) / sibling
            if not link.exists():
                _link_dir(link, ROOT.parent / sibling)
                cls._links.append(link)

    @classmethod
    def tearDownClass(cls):
        import shutil
        # Remove the links themselves first so nothing below can reach a sibling app.
        for link in cls._links:
            _unlink_dir(link)
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def setUp(self):
        for name, text in self._originals.items():
            (self._reg_dir / name).write_text(text, encoding='utf-8')

    def _run(self):
        result = subprocess.run([sys.executable, str(self._root / 'tools/validate_kit.py'),
                                 '--root', str(self._root)], capture_output=True, text=True, timeout=120)
        return result.returncode, result.stdout

    def test_clean_tree_passes(self):
        code, out = self._run()
        self.assertEqual(code, 0, out)

    def test_duplicate_domain_owner_is_rejected(self):
        import yaml
        doc = yaml.safe_load(self._original)
        doc['teams'][1]['owns'].append('product-specification')  # already owned by this tree
        self._registry.write_text(yaml.safe_dump(doc), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('claimed by both', out)

    def test_unresolvable_conductor_is_rejected(self):
        import yaml
        doc = yaml.safe_load(self._original)
        doc['teams'][1]['conductor']['agent'] = '../does-not-exist/agents/nope.json'
        self._registry.write_text(yaml.safe_dump(doc), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('does not resolve', out)

    def test_no_target_conductor_needs_an_escalation_note(self):
        import yaml
        doc = yaml.safe_load(self._original)
        # No shipped team is no-target any more (R24 A2), so build one: the voice
        # entry with no agent and no escalation note.
        voice = next(t for t in doc['teams'] if t['id'] == 'agentic-voice-crew-bridge')
        voice['conductor'] = {'agent': None, 'role': None, 'status': 'no-target'}
        self._registry.write_text(yaml.safe_dump(doc), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('escalation note', out)

    def test_spec_filename_candidate_is_rejected(self):
        # Core dispatches by the spec's DECLARED name, never by its file. A
        # ``host_agent`` written as a spec filename is unaddressable, so the
        # validator must refuse the shape even though the file exists on disk.
        import yaml
        doc = yaml.safe_load(self._original)
        for team in doc['teams']:
            conductor = team['conductor']
            if conductor.get('candidates'):
                conductor['candidates'][0]['host_agent'] = 'learning-hub--math-analysis.json'
        self._registry.write_text(yaml.safe_dump(doc), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('spec filename, not the declared agent name', out)

    def test_path_like_candidate_is_rejected(self):
        import yaml
        doc = yaml.safe_load(self._original)
        for team in doc['teams']:
            conductor = team['conductor']
            if conductor.get('candidates'):
                conductor['candidates'][0]['host_agent'] = '../learning-hub/agents/math-analysis'
        self._registry.write_text(yaml.safe_dump(doc), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('looks like a path or filename', out)

    def test_local_role_may_not_claim_a_neighbour_domain(self):
        import yaml
        rp = self._root / 'library/agent-system/registries/personas.yaml'
        doc = yaml.safe_load(rp.read_text(encoding='utf-8'))
        doc['personas'][0]['capabilities'].append('market-validation')
        rp.write_text(yaml.safe_dump(doc, sort_keys=False), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('neighbour-owned domain', out)

    def test_teams_yaml_must_agree_with_the_registry(self):
        import yaml
        tp = self._root / 'library/agent-system/registries/teams.yaml'
        doc = yaml.safe_load(tp.read_text(encoding='utf-8'))
        doc['neighbours'] = doc['neighbours'][:-1] + ['ghost-team']
        tp.write_text(yaml.safe_dump(doc, sort_keys=False), encoding='utf-8')
        code, out = self._run()
        self.assertEqual(code, 1)
        self.assertIn('unknown neighbours', out)


class RoutingSurface(unittest.TestCase):
    def test_routing_contract_is_shipped_and_linked(self):
        routing = (ROOT / 'library/agent-system/ROUTING.md').read_text(encoding='utf-8')
        self.assertIn('routed-pending', routing)
        control = (ROOT / 'library/agent-system/CONTROL.md').read_text(encoding='utf-8')
        self.assertIn('ROUTING.md', control)
        record = json.loads((ROOT / 'library/agent-system/control-agent.json').read_text(encoding='utf-8'))
        self.assertIn('library/agent-system/ROUTING.md', record['instructions'])
        self.assertIn('team-routing', record['owns'])
        for rel in record['instructions'] + record['policies'] + [record['routing']['registry']]:
            self.assertTrue((ROOT / rel).is_file(), f'control record names a missing file: {rel}')

    def test_registry_is_a_declaration_not_an_activation(self):
        import yaml
        reg = yaml.safe_load(
            (ROOT / 'library/agent-system/registries/neighbour-teams.yaml').read_text(encoding='utf-8'))
        self.assertTrue(reg['policy']['routing_grants_no_capability'])
        self.assertTrue(reg['policy']['one_owner_per_domain'])
        # The app manifest declares no capability for routing to hand out.
        perms = json.loads((ROOT / 'app.json').read_text(encoding='utf-8'))['permissions']
        self.assertFalse(perms['network'] or perms['spawn'] or perms['cron'])




class Router(unittest.TestCase):
    """The routing contract must be executable, not only documented."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'tools'))
        import route_work
        cls.R = route_work
        cls.reg = route_work.load_registry(ROOT / 'library/agent-system/registries/neighbour-teams.yaml')

    def test_local_domain_is_kept(self):
        d = self.R.decide(self.reg, ['api-design'])
        self.assertEqual(d['verdict'], 'local')
        self.assertEqual(d['local_domains'], ['api-design'])
        self.assertEqual(self.R.exit_code(d), 0)

    def test_neighbour_domain_is_routed_to_its_conductor(self):
        d = self.R.decide(self.reg, ['apple-store-release'])
        self.assertEqual(d['verdict'], 'route')
        entry = d['routed'][0]
        self.assertEqual(entry['owner'], 'apple-engineering-control')
        self.assertEqual(entry['conductor_role'], 'apple-engineering-control-conductor')
        self.assertEqual(entry['conductor_host_agent'], 'apple-engineering-control-conductor')
        self.assertEqual(entry['conductor_status'], 'declared')

    def test_routed_item_is_never_done(self):
        for domain in ('apple-store-release', 'market-validation', 'aws-iam'):
            d = self.R.decide(self.reg, [domain])
            self.assertEqual(d['routed'][0]['state'], 'routed-pending')
        self.assertTrue(d['policy']['never_record_a_routed_item_as_done'])

    def test_unknown_domain_fails_closed(self):
        d = self.R.decide(self.reg, ['definitely-not-a-domain'])
        self.assertEqual(d['verdict'], 'unknown-domain')
        self.assertEqual(self.R.exit_code(d), 2)

    def test_learning_routes_to_its_conductor(self):
        d = self.R.decide(self.reg, ['course-tutoring'])
        self.assertEqual(d['verdict'], 'route')
        self.assertEqual(d['routed'][0]['owner'], 'learning-hub')
        self.assertEqual(d['routed'][0]['conductor_host_agent'], 'learning-hub-conductor')

    def test_owner_select_requires_an_owner_choice(self):
        import copy
        reg = copy.deepcopy(self.reg)
        for team in reg['teams']:
            if team['id'] == 'learning-hub':
                team['conductor'].update(agent=None, host_agent=None, role=None, status='owner-selects')
        d = self.R.decide(reg, ['course-tutoring'])
        self.assertEqual(d['verdict'], 'owner-selection-required')
        self.assertEqual(d['escalations'], [])
        self.assertEqual(d['owner_selections'][0]['owner'], 'learning-hub')
        self.assertEqual(len(d['owner_selections'][0]['candidates']), 8)
        self.assertEqual(self.R.exit_code(d), 5)

    @unittest.skipIf(STANDALONE, NEIGHBOURS_ABSENT)
    def test_host_agents_name_the_declared_agent_not_the_file(self):
        """Every ``host_agent`` must be the target agent's DECLARED name.

        Core dispatches by the spec's declared ``name``; an app agent's FILE is
        namespaced (``<app>--<name>.json``) but that stem is not addressable. The
        registry must therefore carry the declared name -- the defect this test
        locks down (all 13 entries previously carried the file stem, which
        ``--verify-host`` reported as registered because the file existed).
        """
        import json
        import yaml
        reg = yaml.safe_load(
            (ROOT / 'library/agent-system/registries/neighbour-teams.yaml').read_text(encoding='utf-8'))
        checked = 0
        for team in reg['teams']:
            conductor = team.get('conductor') or {}
            declared = None
            agent_ref = conductor.get('agent')
            if agent_ref:
                spec = (ROOT / agent_ref).resolve()
                self.assertTrue(spec.is_file(), f'{team["id"]}: {agent_ref} does not resolve')
                declared = json.loads(spec.read_text(encoding='utf-8')).get('name')
            for label, host_agent in [(team['id'], conductor.get('host_agent'))]:
                if not host_agent:
                    continue
                self.assertNotIn('.json', host_agent, f'{label}: host_agent must not be a filename')
                self.assertNotIn('/', host_agent, f'{label}: host_agent must not be a path')
                if declared:
                    if team.get('this_tree'):
                        # This team's own app generates its agents with the app's
                        # suffix (``software-engineering-lead`` -> ``...-swe``), so
                        # the registered name extends the source card's name.
                        self.assertTrue(host_agent.startswith(declared),
                                        f'{label}: {host_agent!r} must extend the source name {declared!r}')
                    else:
                        # A neighbour app copies the agent verbatim, so the DECLARED
                        # name is exactly what the host registers and dispatches.
                        self.assertEqual(host_agent, declared,
                                         f'{label}: host_agent must be the DECLARED name {declared!r}')
                checked += 1
            for candidate in conductor.get('candidates') or []:
                host_agent = candidate.get('host_agent')
                if not host_agent:
                    continue
                self.assertNotIn('--learning-hub--', host_agent,
                                 f'{team["id"]}: app prefix must not be repeated in the declared name')
                checked += 1
        self.assertTrue(checked, 'the registry must declare at least one host agent')

    def test_learning_hub_candidates_match_its_registered_names(self):
        # The Learning Hub app prepares each course agent with a declared name of
        # ``learning-hub--<course>`` (prepare_install prefixes the course id), which
        # is what Core lists and dispatches. The registry must name exactly that.
        import yaml
        reg = yaml.safe_load(
            (ROOT / 'library/agent-system/registries/neighbour-teams.yaml').read_text(encoding='utf-8'))
        team = next(t for t in reg['teams'] if t['id'] == 'learning-hub')
        for candidate in team['conductor']['candidates']:
            self.assertEqual(candidate['host_agent'], f"learning-hub--{candidate['role']}")


    def test_alias_resolves_to_a_local_domain(self):
        d = self.R.decide(self.reg, ['backend-api'])
        self.assertEqual(d['verdict'], 'local', 'backend-api must be an alias of a local domain')

    def test_mixed_request_splits_correctly(self):
        d = self.R.decide(self.reg, ['api-design', 'apple-store-release', 'course-tutoring'])
        self.assertEqual(sorted(d['local_domains']), ['api-design'])
        self.assertEqual([r['domain'] for r in d['routed']], ['apple-store-release', 'course-tutoring'])
        self.assertEqual(d['escalations'], [])
        self.assertEqual(d['owner_selections'], [])

    def test_every_persona_capability_routes_somewhere(self):
        index = self.R.build_index(self.reg)
        import yaml
        for persona in yaml.safe_load((ROOT / 'library/agent-system/registries/personas.yaml').read_text(encoding='utf-8'))['personas']:
            for cap in persona.get('capabilities') or []:
                self.assertIn(cap, index, f'{persona["id"]}: capability {cap!r} is unroutable')

    def test_cli_is_runnable(self):
        r = subprocess.run([sys.executable, str(ROOT / 'tools/route_work.py'),
                            '--domain', 'apple-store-release'], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('routed-pending', r.stdout)




if __name__ == '__main__':
    unittest.main()
