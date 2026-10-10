"""Retired Protocol launch routes stay inert in the bundled personal-protocol tree.

Relocated on 2026-09-30 from the agents repository's
tests/consolidation/test_component_retirements.py (class RetiredLaunchTests),
when personal-protocol moved into this app. The test bodies are unchanged; only
RUNTIME now points at the bundled copy, and (2026-10-01) the shell-route test
skips on a machine with no POSIX /bin/sh instead of erroring. The retired-path list below mirrors the
agents repository's integrations/mcp/retired.json entries for personal-protocol,
because that repository's reintroduction guard can no longer see this tree.
"""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'personal-protocol/protocol/runtime'

# integrations/mcp/retired.json @64ab2eb7, retired_component_paths under personal-protocol/.
RETIRED_PROTOCOL_BLOBS = (
    'protocol/runtime/protocol_no_mcp_server.py',
    'protocol/runtime/protocol_no_mcp_server.sh',
    'protocol/tests/test_protocol_no_mcp_server.py',
    'protocol/runtime/protocol_disposable_worker.py',
    'protocol/runtime/protocol_external_worker_guard.py',
    'protocol/runtime/protocol_lima_disposable_policy.yaml',
    'protocol/runtime/protocol_lima_policy_guard.py',
    'protocol/runtime/protocol_lima_socket_ingress.py',
    'protocol/runtime/protocol_live_broker.py',
    'protocol/runtime/protocol_live_broker.sh',
    'protocol/runtime/protocol_qemu_observer.py',
    'protocol/runtime/protocol_qemu_provider.py',
    'protocol/runtime/protocol_qemu_worker.sh',
    'protocol/runtime/protocol_safe_replacement_preflight.py',
    'protocol/runtime/protocol_vm_ingress.py',
    'protocol/tests/test_protocol_disposable_worker.py',
    'protocol/tests/test_protocol_external_worker_guard.py',
    'protocol/tests/test_protocol_lima_policy_guard.py',
    'protocol/tests/test_protocol_lima_socket_ingress.py',
    'protocol/tests/test_protocol_live_broker.py',
    'protocol/tests/test_protocol_qemu_guard.py',
    'protocol/tests/test_protocol_safe_replacement_preflight.py',
    'protocol/tests/test_protocol_vm_guard.py',
    'protocol/tests/test_protocol_vm_ingress.py',
    'protocol/tests/test_verified_socket_receiver.py',
)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with patch('platform.machine', return_value='x86_64'):
        spec.loader.exec_module(module)
    return module


class RetiredLaunchTests(unittest.TestCase):
    @unittest.skipUnless(Path('/bin/sh').is_file(), 'needs a POSIX /bin/sh to run the retired shell launchers')
    def test_shell_routes_are_blocked_even_with_old_latches(self):
        for name in ('protocol_safe_acp.sh','protocol_safe_agent_exec.sh'):
            for args in ([],['--help'],['arbitrary-command']):
                result=subprocess.run(['/bin/sh',str(RUNTIME/name),*args],capture_output=True,text=True,timeout=5,
                  env={'PATH':'/usr/bin:/bin','PROTOCOL_SAFE_ACP_LATCH':'1','PROTOCOL_CREDENTIAL_CUSTODY_LATCH':'1',
                       'BUZZ_PRIVATE_KEY':'synthetic-do-not-disclose','BUZZ_AUTH_TAG':'synthetic-tag','BUZZ_RELAY_URL':'synthetic-url'})
                with self.subTest(name=name,args=args):
                    self.assertEqual(result.returncode,78);self.assertEqual(result.stdout,'')
                    self.assertIn('was retired',result.stderr);self.assertNotIn('synthetic-',result.stderr)

    def test_python_entrypoints_never_prepare_environment_or_execute(self):
        for name in ('protocol_safe_exec.py','protocol_safe_agent_exec.py'):
            module=load('disabled_'+name.replace('.','_'),RUNTIME/name)
            with patch.object(module,'build_child_environment',side_effect=AssertionError('must not inspect environment')), \
                 patch.object(module.os,'execve',side_effect=AssertionError('must not execute')), patch('builtins.print'):
                self.assertEqual(module.main([]),78)
                self.assertEqual(module.main([getattr(module,'ACP_PATH',getattr(module,'CODEX_PATH','none'))]),78)

    def test_agent_entrypoint_never_creates_state(self):
        module=load('disabled_agent_state',RUNTIME/'protocol_safe_agent_exec.py')
        with patch.object(module,'prepare_state_directory',side_effect=AssertionError('no private state')), patch('builtins.print'):
            self.assertEqual(module.main([module.CODEX_PATH]),78)

    def test_harness_render_cannot_overwrite_or_create_registration(self):
        module=load('disabled_harness',RUNTIME/'protocol_render_harness.py')
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'owner.json';p.write_text('owner registration')
            with patch.object(Path,'read_text',side_effect=AssertionError('no template read')):
                with self.assertRaisesRegex(ValueError,'retired'):module.render(p,template=Path(temp)/'missing')
            self.assertEqual(p.read_text(),'owner registration')
            missing=Path(temp)/'nested/new.json'
            with self.assertRaises(ValueError):module.render(missing)
            self.assertFalse(missing.parent.exists())

    def test_harness_cli_returns_explicit_block_without_empty_mcp_config(self):
        result=subprocess.run([sys.executable,'-B',str(RUNTIME/'protocol_render_harness.py'),'ignored.json'],capture_output=True,text=True,timeout=5)
        self.assertEqual(result.returncode,78)
        data=json.loads(result.stdout);self.assertEqual(data['status'],'blocked')
        self.assertIs(data['registration_written'],False);self.assertNotIn('mcp_command',data)

    def test_no_tools_server_is_not_a_replacement(self):
        for name in ('protocol_no_mcp_server.py','protocol_no_mcp_server.sh'):
            self.assertFalse((RUNTIME/name).exists())


class RetiredPathTests(unittest.TestCase):
    def test_retired_protocol_components_are_not_reintroduced(self):
        present = [p for p in RETIRED_PROTOCOL_BLOBS if (ROOT / 'personal-protocol' / p).exists()]
        self.assertEqual(present, [])


if __name__ == '__main__':
    unittest.main()
