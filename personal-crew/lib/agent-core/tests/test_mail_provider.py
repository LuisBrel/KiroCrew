"""Synthetic approval/receipt fixtures; no real account or host acceptance."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import Mock, patch
AGENT_CORE = Path(__file__).resolve().parents[1]  # personal-crew/lib/agent-core
sys.path.insert(0, str(AGENT_CORE))
from core.mail_provider import make_mail_tool


class MailReceiptTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        self.addCleanup(self.conn.close)
        self.conn.executescript('''
        CREATE TABLE approvals(id INTEGER PRIMARY KEY,user_id INTEGER,action_type TEXT,payload_json TEXT,
          status TEXT,decided_by_user_id INTEGER,executed_at TEXT,expires_at TEXT);
        CREATE TABLE mail_deliveries(delivery_id TEXT PRIMARY KEY,approval_id INTEGER UNIQUE,owner_user_id INTEGER,
          payload_sha256 TEXT,transport TEXT,message_id TEXT,outcome TEXT,detail TEXT);
        ''')
        self.sender = Mock(return_value={'accepted': True, 'provider_message_id': 'provider-id'})
        self.factory = Mock(return_value=self.sender)
        self.tool = make_mail_tool(conn=self.conn, owner_user_id=1, account='owner@example.com',
                                  transport_id='icloud-smtp', transport_factory=self.factory)
        self.payload = dict(to=['person@example.org'], subject='Approved subject', body='Approved body.', **self.tool.trusted_payload)
        self.conn.execute('INSERT INTO approvals VALUES(1,?,?,?,?,?,?,?)',
            (1, self.tool.name, json.dumps(self.payload), 'approved', 1, datetime.now(timezone.utc).isoformat(),
             (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()))
        self.conn.commit()

    def call(self, **changes):
        return self.tool.handler({**deepcopy(self.payload), '_trusted_approval_id': 1, **changes})

    def test_valid_send_has_preexisting_reservation(self):
        def send(message, envelope):
            self.assertEqual(self.conn.execute('SELECT outcome FROM mail_deliveries').fetchone()[0], 'ambiguous')
            self.assertEqual(envelope, ['person@example.org'])
            self.assertEqual(str(message['Subject']), 'Approved subject')
            return {'accepted': True, 'provider_message_id': 'accepted-id'}
        self.sender.side_effect = send
        result = self.call()
        self.assertTrue(result['transport_accepted'])
        self.assertFalse(result['recipient_delivery_verified'])
        self.assertEqual(self.conn.execute('SELECT outcome FROM mail_deliveries').fetchone()[0], 'sent')
        self.assertNotIn('Approved body.', self.conn.execute('SELECT detail FROM mail_deliveries').fetchone()[0])

    def test_duplicate_does_not_reach_transport(self):
        self.call(); result = self.call()
        self.assertEqual(self.sender.call_count, 1)
        self.assertEqual(result['error'], 'attempt_already_recorded')
        self.assertFalse(result['retry_allowed'])

    def test_transport_error_is_ambiguous_and_never_retried(self):
        self.sender.side_effect = TimeoutError('must not leak credentials')
        result = self.call(); self.call()
        self.assertEqual(result['delivery_outcome'], 'ambiguous')
        self.assertEqual(self.sender.call_count, 1)
        self.assertNotIn('credentials', json.dumps(result))

    def test_partial_acceptance_is_not_success(self):
        self.sender.return_value = {'accepted': False}
        result = self.call()
        self.assertFalse(result['ok']); self.assertEqual(result['delivery_outcome'], 'ambiguous')

    def test_no_approval_no_credential_access(self):
        result = self.tool.handler(deepcopy(self.payload))
        self.assertFalse(result['ok']); self.factory.assert_not_called()

    def test_changed_body_or_account_or_recipients(self):
        for changes in ({'body': 'changed'}, {'to': ['other@example.org']}, {'_trusted_mail_account': 'other@example.com'}, {'approval_id': 1}):
            with self.subTest(changes=changes):
                self.assertFalse(self.call(**changes)['ok'])
        self.factory.assert_not_called()

    def test_denied_expired_unclaimed_wrong_owner(self):
        for field, value in [('status', 'denied'), ('user_id', 2), ('decided_by_user_id', 2), ('executed_at', None),
                             ('action_type', 'other'), ('expires_at', '2000-01-01T00:00:00+00:00')]:
            old = self.conn.execute(f'SELECT {field} FROM approvals').fetchone()[0]
            self.conn.execute(f'UPDATE approvals SET {field}=?', (value,)); self.conn.commit()
            with self.subTest(field=field): self.assertFalse(self.call()['ok'])
            self.conn.execute(f'UPDATE approvals SET {field}=?', (old,)); self.conn.commit()
        self.factory.assert_not_called()

    def test_bad_headers_and_unsupported_attachments(self):
        for changes in ({'subject': 'Hello\nBcc: stolen@example.org'}, {'to': ['bad']}, {'attachments': [{'path': '/private/file'}]}):
            with self.subTest(changes=changes): self.assertFalse(self.call(**changes)['ok'])
        self.factory.assert_not_called()

    def test_ledger_missing_prevents_send(self):
        self.conn.execute('DROP TABLE mail_deliveries'); self.conn.commit()
        result = self.call()
        self.assertFalse(result['executed']); self.factory.assert_not_called()

    def test_failure_to_finalize_keeps_reservation(self):
        self.conn.execute("CREATE TRIGGER block_finish BEFORE UPDATE ON mail_deliveries BEGIN SELECT RAISE(ABORT,'failure'); END;")
        self.conn.commit()
        result = self.call()
        self.assertEqual(result['error'], 'delivery_ledger_unavailable')
        self.assertTrue(result['delivery_ambiguous'])
        self.assertEqual(self.conn.execute('SELECT outcome FROM mail_deliveries').fetchone()[0], 'ambiguous')
        self.call(); self.assertEqual(self.sender.call_count, 1)

    def test_cancelled_attempt_keeps_receipt_and_prevents_retry(self):
        self.sender.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt): self.call()
        self.sender.side_effect = None
        self.call(); self.assertEqual(self.sender.call_count, 1)

    def test_tool_is_side_effecting_with_no_public_trusted_fields(self):
        self.assertTrue(self.tool.side_effect)
        self.assertFalse(any(k.startswith('_trusted_') for k in self.tool.parameters['properties']))
        self.assertFalse(self.tool.annotations['readOnlyHint'])

    def provider(self, kind):
        spec = importlib.util.spec_from_file_location('provider_adapter_live_fixture', AGENT_CORE/'core/mail_provider_adapter.py')
        adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(adapter)
        tool = adapter.provider_tool(conn=self.conn, owner_user_id=1, account='owner@example.com', provider=kind)
        self.payload = dict(to=['person@example.org'], bcc=['hidden@example.org'], subject='Approved subject', body='Approved body.', **tool.trusted_payload)
        self.conn.execute('UPDATE approvals SET action_type=?,payload_json=?', (tool.name, json.dumps(self.payload)))
        self.conn.commit()
        return adapter, tool

    def test_apple_provider_strips_bcc_and_checks_account(self):
        adapter, tool = self.provider('apple')
        apple = Mock()
        apple._keychain_get.side_effect = ['owner@example.com', 'synthetic-password']
        smtp = Mock(); smtp.send_message.return_value = {}
        connection = Mock(); connection.__enter__ = Mock(return_value=smtp); connection.__exit__ = Mock(return_value=False)
        with patch.object(adapter, '_module', return_value=apple), patch.object(adapter.smtplib, 'SMTP', return_value=connection):
            result = tool.handler({**self.payload, '_trusted_approval_id': 1})
        self.assertTrue(result['transport_accepted'])
        message = smtp.send_message.call_args.args[0]
        self.assertNotIn('Bcc', message)
        self.assertEqual(smtp.send_message.call_args.kwargs['to_addrs'], ['person@example.org', 'hidden@example.org'])
        smtp.starttls.assert_called_once()
        smtp.login.assert_called_once_with('owner@example.com', 'synthetic-password')

    def test_google_provider_checks_identity_and_never_retries(self):
        from types import SimpleNamespace
        import base64
        adapter, tool = self.provider('google')
        gapi = Mock(); client = gapi.api.return_value
        client._http = SimpleNamespace(http=SimpleNamespace(timeout=0))
        client.users().getProfile().execute.return_value = {'emailAddress': 'owner@example.com'}
        client.users().messages().send().execute.return_value = {'id': 'provider-id'}
        with patch.object(adapter, '_module', return_value=gapi):
            result = tool.handler({**self.payload, '_trusted_approval_id': 1})
        self.assertTrue(result['transport_accepted'])
        self.assertEqual(client._http.http.timeout, 30)
        request = client.users().messages().send.call_args.kwargs
        self.assertEqual(request['userId'], 'me')
        self.assertIn(b'Bcc: hidden@example.org', base64.urlsafe_b64decode(request['body']['raw']))
        client.users().messages().send().execute.assert_called_once_with(num_retries=0)

    def test_google_wrong_identity_never_sends(self):
        from types import SimpleNamespace
        adapter, tool = self.provider('google')
        gapi = Mock(); client = gapi.api.return_value
        client._http = SimpleNamespace(http=SimpleNamespace(timeout=0))
        client.users().getProfile().execute.return_value = {'emailAddress': 'different@example.com'}
        with patch.object(adapter, '_module', return_value=gapi):
            result = tool.handler({**self.payload, '_trusted_approval_id': 1})
        self.assertFalse(result['ok'])
        client.users().messages.assert_not_called()


class ProviderFactoryTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('provider_adapter', AGENT_CORE/'core/mail_provider_adapter.py')
        self.adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.adapter)
        self.conn = sqlite3.connect(':memory:'); self.addCleanup(self.conn.close)

    def test_construction_never_loads_credentials(self):
        with patch.object(self.adapter, '_module') as loader:
            for provider, name in [('apple', 'send_icloud_email'), ('google', 'send_gmail_email')]:
                tool = self.adapter.provider_tool(conn=self.conn, owner_user_id=1, account='owner@example.com', provider=provider)
                self.assertEqual(tool.name, name)
            loader.assert_not_called()

    def test_unknown_provider_fails(self):
        with self.assertRaises(ValueError):
            self.adapter.provider_tool(conn=self.conn, owner_user_id=1, account='owner@example.com', provider='other')


class ProviderRootTests(unittest.TestCase):
    """Provider code loads only from the installed Personal Crew app (2026-09-30)."""
    def setUp(self):
        spec = importlib.util.spec_from_file_location('provider_adapter_root', AGENT_CORE/'core/mail_provider_adapter.py')
        self.adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.adapter)
        import tempfile
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'apps/personal-crew/skills'
        self.file = self.root / self.adapter.APPLE_PROVIDER
        self.file.parent.mkdir(parents=True)
        self.file.write_text('MARKER = "inside"\n')
        self.outside = self.base / 'outside.py'
        self.outside.write_text('MARKER = "outside"\n')

    def test_default_root_is_the_installed_app_under_crew_home(self):
        with patch.object(self.adapter.Path, 'home', return_value=self.base / 'home'):
            self.assertEqual(self.adapter.personal_crew_skills(),
                             self.base / 'home/.kiro/crew/apps/personal-crew/skills')

    def test_no_environment_variable_moves_the_root(self):
        with patch.object(self.adapter.Path, 'home', return_value=self.base / 'home'), \
                patch.dict('os.environ', {'KIROCREW_HOME': str(self.base), 'AGENTS_REPO_ROOT': str(self.base),
                                          'PERSONAL_CREW_ROOT': str(self.base)}):
            self.assertEqual(self.adapter.personal_crew_skills(),
                             self.base / 'home/.kiro/crew/apps/personal-crew/skills')

    def test_inside_root_loads(self):
        module = self.adapter._module('_fixture_inside', self.adapter.APPLE_PROVIDER, self.root)
        self.assertEqual(module.MARKER, 'inside')

    def test_outside_root_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'provider_outside_personal_crew'):
            self.adapter._module('_fixture_outside', '../../../outside.py', self.root)

    def test_symlink_escape_is_refused(self):
        self.file.unlink()
        try:
            self.file.symlink_to(self.outside)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f'symlinks unavailable: {exc}')
        with self.assertRaisesRegex(ValueError, 'provider_outside_personal_crew'):
            self.adapter._module('_fixture_symlink', self.adapter.APPLE_PROVIDER, self.root)

    @unittest.skipUnless(sys.platform == 'win32', 'directory junctions are Windows-only')
    def test_directory_junction_escape_is_refused(self):
        import os, shutil, subprocess
        scripts = self.file.parent
        shutil.rmtree(scripts)
        target = self.base / 'elsewhere'
        target.mkdir()
        (target / 'apple_lib.py').write_text('MARKER = "outside"\n')
        made = subprocess.run(['cmd', '/c', 'mklink', '/J', str(scripts), str(target)],
                              capture_output=True, timeout=30)
        if made.returncode != 0:
            self.skipTest('junction unavailable')
        self.addCleanup(lambda: os.rmdir(scripts) if scripts.exists() else None)
        with self.assertRaisesRegex(ValueError, 'provider_outside_personal_crew'):
            self.adapter._module('_fixture_junction', self.adapter.APPLE_PROVIDER, self.root)

    def test_missing_file_fails_closed(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, 'provider_unavailable'):
            self.adapter._module('_fixture_missing', self.adapter.APPLE_PROVIDER, self.root)

    def test_missing_root_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'provider_unavailable'):
            self.adapter._module('_fixture_noroot', self.adapter.GOOGLE_PROVIDER, self.base / 'absent')

    def test_directory_is_not_a_provider(self):
        (self.root / 'google-workspace/scripts/gapi.py').mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'provider_unavailable'):
            self.adapter._module('_fixture_dir', self.adapter.GOOGLE_PROVIDER, self.root)

    def test_factory_uses_the_injected_root_for_both_providers(self):
        conn = sqlite3.connect(':memory:'); self.addCleanup(conn.close)
        for provider, relative in (('apple', self.adapter.APPLE_PROVIDER), ('google', self.adapter.GOOGLE_PROVIDER)):
            with patch.object(self.adapter, 'make_mail_tool', side_effect=lambda **kw: kw):
                built = self.adapter.provider_tool(conn=conn, owner_user_id=1, account='owner@example.com',
                                                   provider=provider, skills_root=self.root)
            with patch.object(self.adapter, '_module', side_effect=ValueError('stop')) as loader:
                with self.assertRaises(ValueError):
                    built['transport_factory']()
            loader.assert_called_once()
            self.assertEqual(loader.call_args.args[1:], (relative, self.root))

    def test_checkout_copies_are_not_a_fallback(self):
        # Providers load only from the installed app, never from the tree this adapter sits in.
        source = (AGENT_CORE / 'core/mail_provider_adapter.py').read_text(encoding='utf-8')
        self.assertNotIn("AGENT_CORE / 'skills", source)
        self.assertNotIn('parents[2]', source)
        self.assertNotIn("ROOT / 'skills", source)
        self.assertNotIn('os.environ', source)

if __name__ == '__main__': unittest.main()
