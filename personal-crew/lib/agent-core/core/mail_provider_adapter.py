"""Register mail in an existing host registry; never start another MCP/Executor.

The host supplies its current SQLite connection, owner and explicit account.
Factory construction does not access credentials. Credentials are resolved only
inside a reserved, owner-approved send. No installation or live registration is
performed by running or importing this module.
"""
from __future__ import annotations

import base64
from copy import deepcopy
import importlib.util
from pathlib import Path
import smtplib
import socket
import ssl
import sys

AGENT_CORE = Path(__file__).resolve().parents[1]  # personal-crew/lib/agent-core
sys.path.insert(0, str(AGENT_CORE))
from core.mail_provider import make_mail_tool

# Since 2026-09-30 the apple and google-workspace skills ship only with the
# Personal Crew KiroCrew app, so provider code is loaded from its installed copy
# and from nowhere else. There is deliberately no environment override and no
# second allowed root; tests inject a root through the ``skills_root`` parameter.
APPLE_PROVIDER = 'apple/scripts/apple_lib.py'
GOOGLE_PROVIDER = 'google-workspace/scripts/gapi.py'


def crew_home() -> Path:
    """The host's crew home, ``~/.kiro/crew``."""
    return Path.home() / '.kiro' / 'crew'


def personal_crew_skills() -> Path:
    """The only root managed delivery loads provider code from."""
    return crew_home() / 'apps' / 'personal-crew' / 'skills'


def provider_path(relative: str, root: Path) -> Path:
    """Resolve ``relative`` strictly inside ``root``; anything else fails closed.

    The real path must lie inside the real root, so a symlink that escapes the
    root is refused. A missing root or file is refused, never searched for.
    """
    try:
        base = Path(root).resolve(strict=True)
        path = (base / relative).resolve(strict=True)
    except (OSError, RuntimeError):
        raise ValueError('provider_unavailable') from None
    if base not in path.parents:
        raise ValueError('provider_outside_personal_crew')
    if not path.is_file():
        raise ValueError('provider_unavailable')
    return path


def _module(name: str, relative: str, root: Path):
    path = provider_path(relative, root)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError('provider_unavailable')
    module = importlib.util.module_from_spec(spec)
    # gapi sets a process-wide socket default at import; do not change the host's
    # socket configuration as a side effect of loading this provider.
    previous_timeout = socket.getdefaulttimeout()
    try:
        spec.loader.exec_module(module)
    finally:
        socket.setdefaulttimeout(previous_timeout)
    return module


def provider_tool(*, conn, owner_user_id: int, account: str, provider: str,
                  skills_root: Path | None = None):
    # Resolved lazily inside the factory: construction touches no file.
    def root() -> Path:
        return personal_crew_skills() if skills_root is None else Path(skills_root)
    if provider == 'apple':
        def factory():
            apple = _module('_agents_mail_apple', APPLE_PROVIDER, root())
            # Keychain only. The legacy plaintext credentials-file fallback is
            # deliberately not part of managed delivery.
            username = apple._keychain_get('ICLOUD_IMAP_USER')
            password = apple._keychain_get('ICLOUD_APP_PASSWORD')
            if username != account or not password:
                raise ValueError('mail_credentials_or_account_unavailable')
            def send(message, envelope):
                outbound = deepcopy(message)
                if 'Bcc' in outbound:
                    del outbound['Bcc']
                with smtplib.SMTP('smtp.mail.me.com', 587, timeout=30) as smtp:
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.login(username, password)
                    refused = smtp.send_message(outbound, from_addr=account, to_addrs=envelope)
                return {'accepted': not refused, 'provider_message_id': str(message['Message-ID'])}
            return send
        transport_id = 'icloud-smtp'
    elif provider == 'google':
        def factory():
            gapi = _module('_agents_mail_google', GOOGLE_PROVIDER, root())
            client = gapi.api('gmail')
            # Google's authorized HTTP object owns the request timeout; avoid a
            # new process-global timeout. A transport without it is not accepted.
            http = getattr(client, '_http', None)
            underlying = getattr(http, 'http', http)
            if underlying is None or not hasattr(underlying, 'timeout'):
                raise ValueError('google_http_timeout_unavailable')
            underlying.timeout = 30
            identity = client.users().getProfile(userId='me').execute(num_retries=0)
            if identity.get('emailAddress', '').casefold() != account.casefold():
                raise ValueError('google_account_mismatch')
            def send(message, envelope):
                # Gmail derives To/Cc/Bcc from the MIME request. The explicit
                # envelope was already checked by the shared mail contract.
                raw = base64.urlsafe_b64encode(message.as_bytes()).decode('ascii')
                result = client.users().messages().send(userId='me', body={'raw': raw}).execute(num_retries=0)
                message_id = result.get('id')
                return {'accepted': isinstance(message_id, str) and bool(message_id),
                        'provider_message_id': message_id if isinstance(message_id, str) else ''}
            return send
        transport_id = 'gmail-api'
    else:
        raise ValueError('unsupported_provider')
    return make_mail_tool(conn=conn, owner_user_id=owner_user_id, account=account,
                          transport_id=transport_id, transport_factory=factory)


def register_provider(*, registry, conn, owner_user_id: int, account: str, provider: str):
    """Explicit host integration; existing Executor/ApprovalStore remain owners."""
    tool = provider_tool(conn=conn, owner_user_id=owner_user_id, account=account, provider=provider)
    registry.register(tool)
    return tool.name
