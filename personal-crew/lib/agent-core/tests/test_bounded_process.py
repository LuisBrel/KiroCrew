from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

AGENT_CORE = Path(__file__).resolve().parents[1]  # personal-crew/lib/agent-core
sys.path.insert(0, str(AGENT_CORE))
from core.bounded_process import Limits, run_worker

# The worker sandbox is POSIX-only by design: elsewhere run_worker() refuses before it
# spawns anything (test_non_posix_host_refuses_before_spawning). Tests that need a
# real worker run only where one can start.
POSIX = sys.platform in {'linux', 'darwin'}
needs_posix = unittest.skipUnless(POSIX, 'needs a POSIX host (rlimits, process groups)')


class WorkerBoundaryTests(unittest.TestCase):
    def call(self, code, **limits):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / 'worker.py'
            script.write_text(code, encoding='utf-8')
            return run_worker(script, {}, Limits(**limits))

    @needs_posix
    def test_success(self):
        result = self.call('import sys; sys.stdin.read(); print(\'{"status":"executed"}\')')
        self.assertEqual(result['status'], 'executed')
        self.assertEqual(result['resource_control']['hard_allocation_ceiling'], sys.platform == 'linux')

    @needs_posix
    def test_stdout_is_bounded_before_capture_finishes(self):
        result = self.call('import sys; sys.stdin.read(); sys.stdout.write("x" * 2000000)', output_bytes=1000)
        self.assertEqual(result['reason'], 'output_size')

    @needs_posix
    def test_stderr_is_bounded(self):
        result = self.call('import sys; sys.stdin.read(); sys.stderr.write("x" * 2000000)', output_bytes=1000)
        self.assertEqual(result['reason'], 'output_size')

    @needs_posix
    def test_wall_timeout(self):
        result = self.call('import time; time.sleep(10)', wall_seconds=0.1)
        self.assertEqual(result['reason'], 'wall_time')

    @needs_posix
    def test_invalid_worker_json(self):
        result = self.call('print("not JSON")')
        self.assertEqual(result['error'], 'invalid_worker_response')

    @needs_posix
    def test_nonfinite_worker_json(self):
        self.assertEqual(self.call('print(\'{"x": NaN}\')')['error'], 'invalid_worker_response')

    @needs_posix
    def test_non_object_response(self):
        self.assertEqual(self.call('print("[]")')['error'], 'invalid_worker_response')

    @needs_posix
    def test_request_bound(self):
        with self.assertRaises(ValueError):
            run_worker(Path(__file__), {'x': 'x' * 2000}, Limits(request_bytes=1000))

    def test_invalid_limits(self):
        for value in (0, -1, float('nan'), float('inf'), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Limits(wall_seconds=value).validate()

    def test_non_posix_host_refuses_before_spawning(self):
        with patch('core.bounded_process.sys.platform', 'win32'), \
                patch('core.bounded_process.subprocess.Popen', side_effect=AssertionError('spawned')):
            result = run_worker(Path(__file__), {}, Limits())
        self.assertEqual(result, {'error': 'resource_sandbox_unavailable', 'status': 'unavailable'})

    def test_unsupported_platform(self):
        with patch('core.bounded_process.sys.platform', 'unsupported'):
            result = self.call('print("{}")')
        self.assertEqual(result['status'], 'unavailable')

    @needs_posix
    def test_rss_watchdog_logic_on_linux_is_not_mac_acceptance(self):
        from unittest.mock import Mock
        import psutil
        observer = Mock()
        observer.memory_info.return_value.rss = 2 * 1024 * 1024 * 1024
        with patch('core.bounded_process.sys.platform', 'darwin'), patch.object(psutil, 'Process', return_value=observer):
            result = self.call('import time; time.sleep(10)')
        self.assertEqual(result['reason'], 'memory_rss')

    @unittest.skipUnless(sys.platform == 'linux', 'Linux hard allocation ceiling')
    def test_bootstrap_limits_worker_that_does_not_limit_itself(self):
        result = self.call('x = bytearray(1024 * 1024 * 1024); print("{}")', memory_bytes=128 * 1024 * 1024)
        self.assertEqual(result['status'], 'stopped')

    @needs_posix
    def test_bootstrap_sets_cpu_limit(self):
        result = self.call('import resource,json; print(json.dumps({"cpu":list(resource.getrlimit(resource.RLIMIT_CPU))}))')
        self.assertEqual(result['cpu'], [5, 5])
