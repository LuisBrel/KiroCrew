"""R14 regressions from the read-only scan: records routes, the setup preview and docs."""
import asyncio
import copy
import json
from pathlib import Path

import pytest
from aiohttp import web

import test_single_package_records as SPR
import test_single_package_workspace_routes as SPW

ROOT = Path(__file__).parents[1]
harness = SPR.harness
native = SPW.native
OWNER = {'Test-User': 'owner'}


def test_all_reads_every_venture_tag_once(harness):
    harness[2]['r'] = {'slug': 'r', 'name': 'R', 'version': 1, 'tags': ['venture:research']}
    harness[2]['f'] = {'slug': 'f', 'name': 'F', 'version': 1, 'tags': ['venture', 'venture:finance']}
    harness[2]['x'] = {'slug': 'x', 'name': 'X', 'version': 1, 'tags': ['unrelated']}

    async def tagged(req):
        tag = req.query['tag']
        return web.json_response({'artifacts': [a for a in harness[2].values() if tag in a['tags']]})
    harness[3]['artifacts'] = tagged

    async def check(c):
        d = await (await c.get('/artifacts?module=all', headers=OWNER)).json()
        assert sorted(i['slug'] for i in d['items']) == ['f', 'r'] and d['total'] == 2
    SPR.run(harness, check)


def test_a_missing_selected_slug_keeps_the_list(harness):
    harness[2]['report'] = {'slug': 'report', 'name': 'R', 'version': 1, 'tags': ['venture:research']}

    async def check(c):
        r = await c.get('/artifacts?module=research&include_slug=typo-slug', headers=OWNER)
        d = await r.json()
        assert r.status == 200 and [i['slug'] for i in d['items']] == ['report']
        assert d['selected_missing'] == 'typo-slug' and d['total'] == 1
    SPR.run(harness, check)


def test_a_missing_scenario_is_404_not_unavailable(harness):
    async def check(c):
        r = await c.get('/finance/no-such-scenario', headers=OWNER)
        d = await r.json()
        assert r.status == 404 and d['status'] == 'unavailable' and d['items'] is None
    SPR.run(harness, check)


def test_a_native_handler_that_raises_is_a_labelled_failure(harness):
    async def raises(req):
        raise web.HTTPBadGateway()
    harness[3]['artifacts'] = raises

    async def check(c):
        r = await c.get('/artifacts?module=research', headers=OWNER)
        d = await r.json()
        assert r.status == 503 and d['status'] == 'unavailable' and '502' in d['error']
        assert r.headers['Cache-Control'] == 'no-store'
    SPR.run(harness, check)


def test_malformed_scenario_json_never_echoes_parser_text(harness):
    async def check(c):
        r = await c.post('/finance', data=b'{not json', headers={**OWNER, 'Origin': 'https://owner.invalid',
                                                                'Content-Type': 'application/json'})
        d = await r.json()
        assert r.status == 400 and d['error'] == 'scenario body is not valid JSON'
        assert 'Expecting' not in d['error']
    SPR.run(harness, check)


def test_preview_with_unresolved_venture_roots_is_blocked_before_consent(native):
    async def check(c, state):
        state.rows.append({'id': 'second-root', 'name': 'Venture', 'parent_id': ''})
        r = await c.post('/workspace/preview', json={'anchors': {'venture': 'existing-root', 'research': 'existing-research'}},
                         headers={'Origin': 'https://owner.invalid'})
        d = await r.json()
        assert r.status == 409 and d['status'] == 'blocked' and 'second-root' in d['error']
        assert d['plan']['unowned_candidates'] == ['second-root'] and state.writes == 0
    SPW.run(native, check)


def test_setup_page_preselects_only_real_anchors():
    page = (ROOT / 'workspace/setup.html').read_text(encoding='utf-8')
    assert "row.workspace_schema===v.layout.schema&&row.workspace_anchor===true)select.value=row.id" in page


def test_cli_anchor_help_names_key_to_id():
    assert 'JSON map of layout key -> existing folder ID' in (ROOT / 'workspace/cli.py').read_text(encoding='utf-8')


def test_docs_no_longer_claim_setup_sets_defaults_or_that_agents_have_no_tools():
    conductor = json.loads((ROOT / 'agents/venture-control-conductor.json').read_text(encoding='utf-8'))['prompt']
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    native_work = (ROOT / 'skills/venture-workspace/references/native-work.md').read_text(encoding='utf-8')
    assert "sets each folder's default agent" not in conductor and 'Neither step sets a default agent' in conductor
    assert "set each folder's default agent" not in readme and 'Neither step sets a default agent' in ' '.join(readme.split())
    assert 'currently grant no tools' not in native_work and '`venture:research`' in native_work
    workspace_readme = ' '.join((ROOT / 'workspace/README.md').read_text(encoding='utf-8').split())
    assert 'groups all existing app-owned top-level roots' not in workspace_readme
