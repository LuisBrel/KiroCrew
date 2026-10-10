"""Workspace setup routes: host-path text stays out of the browser, owner data is never cached."""
from __future__ import annotations
import asyncio

from aiohttp.test_utils import TestClient, TestServer

from test_workspace_routes import R, State, env  # noqa: F401  (env is a fixture)

ORIGIN = {'Origin': 'http://native.test'}


def run(coro):
    asyncio.run(coro)


def test_snapshot_with_an_unreadable_host_row_is_a_json_block_not_a_500(env):
    async def go():
        state = State(); state.rows = [{'id': 'f1', 'name': 'bad\x01name'}]
        app = env.app(state); app.router.add_get('/workspace/snapshot', R.snapshot)
        async with TestClient(TestServer(app)) as c:
            r = await c.get('/workspace/snapshot')
            assert r.status == 409 and r.headers.get('Cache-Control') == 'no-store'
            assert (await r.json())['status'] == 'blocked'
    run(go())


def test_os_error_text_with_host_paths_never_reaches_the_browser(env, monkeypatch):
    def broken(_):
        raise OSError(13, 'Permission denied', '/Users/someone/private/layout.v1.json')
    monkeypatch.setattr(R, '_object', broken)
    async def go():
        async with TestClient(TestServer(env.app())) as c:
            r = await c.post('/workspace/preview', json={}, headers=ORIGIN)
            body = await r.json()
            assert r.status == 409 and body['status'] == 'blocked'
            assert '/Users/' not in body['error'] and 'Permission' not in body['error']
    run(go())


def test_layout_error_text_is_still_shown_to_the_owner(env):
    async def go():
        async with TestClient(TestServer(env.app())) as c:
            r = await c.post('/workspace/preview', json={'approve': True}, headers=ORIGIN)
            assert 'unknown fields' in (await r.json())['error']
    run(go())


def test_preview_response_is_no_store(env):
    async def go():
        async with TestClient(TestServer(env.app())) as c:
            r = await c.post('/workspace/preview', json={}, headers=ORIGIN)
            assert r.status == 200 and r.headers.get('Cache-Control') == 'no-store'
    run(go())


def test_deeply_nested_body_is_blocked_not_a_500(env):
    async def go():
        async with TestClient(TestServer(env.app())) as c:
            r = await c.post('/workspace/preview', data='[' * 16000 + ']' * 16000,
                             headers={**ORIGIN, 'Content-Type': 'application/json'})
            assert r.status == 409 and (await r.json())['status'] == 'blocked'
    run(go())
