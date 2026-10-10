"""Real HTTP static-module delivery, separate from the DOM test bridge."""
import pytest
from .test_api import client

@pytest.mark.asyncio
@pytest.mark.parametrize('path,fragment',[
 ('/','Research Studio'),
 ('/ui/standalone.mjs','mountStudio'),
 ('/ui/app.mjs','presentation.mjs'),
 ('/ui/extensions.mjs','createExtensions'),
 ('/ui/presentation.mjs','0.5.1'),
 ('/ui/studio.css','.rs-studio'),
])
async def test_standalone_assets_are_actually_served(client,path,fragment):
    response=await client.get(path)
    assert response.status==200
    assert fragment in await response.text()
    assert response.headers['X-Content-Type-Options']=='nosniff'
    assert response.headers['Cache-Control']=='no-store'
    if path.endswith('.mjs'):
        assert 'javascript' in response.headers['Content-Type']

@pytest.mark.asyncio
async def test_static_delivery_does_not_expose_backend_or_secrets(client):
    for path in ('/ui/.env','/ui/secret.json','/ui/api.py','/ui/index.mjs'):
        # index.mjs is host-only and intentionally absent from standalone allowlist.
        assert (await client.get(path)).status==404
