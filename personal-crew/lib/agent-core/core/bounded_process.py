"""Bounded I/O and resource control for trusted, fixed Python worker programs.

Linux: CPU and address-space ceilings. macOS: CPU ceiling and parent-side RSS
watchdog; this is not a hard allocation ceiling and can overshoot between polls.
Neither mechanism is a filesystem/network security sandbox. The trusted parent
selects the script and limits; no model-supplied command or environment is accepted.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import json
import math
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import time
from typing import Any


@dataclass(frozen=True)
class Limits:
    wall_seconds: float = 8
    cpu_seconds: int = 5
    memory_bytes: int = 768 * 1024 * 1024
    request_bytes: int = 65536
    output_bytes: int = 262144
    poll_seconds: float = 0.025

    def validate(self) -> None:
        for value in (self.wall_seconds, self.poll_seconds):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError('invalid_time_limit')
        for value in (self.cpu_seconds, self.memory_bytes, self.request_bytes, self.output_bytes):
            if type(value) is not int or value < 1:
                raise ValueError('invalid_resource_limit')
        if self.poll_seconds > 0.1:
            raise ValueError('watchdog_poll_too_slow')


def apply_limits(limits: Limits) -> None:
    """Run inside the worker before parsing input or loading heavy libraries."""
    import resource
    limits.validate()
    if sys.platform not in {'linux', 'darwin'}:
        raise RuntimeError('resource_sandbox_unavailable')
    resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_seconds, limits.cpu_seconds))
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits.output_bytes, limits.output_bytes))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if sys.platform == 'linux':
        resource.setrlimit(resource.RLIMIT_AS, (limits.memory_bytes, limits.memory_bytes))


def _stop(process: subprocess.Popen[bytes]) -> None:
    # Only the fresh session owned by this call is signalled, never a user process.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=1)


def run_worker(script: Path, request: dict[str, Any], limits: Limits = Limits()) -> dict[str, Any]:
    limits.validate()
    if sys.platform not in {'linux', 'darwin'}:
        return {'error': 'resource_sandbox_unavailable', 'status': 'unavailable'}
    memory_mode = 'address_space_limit' if sys.platform == 'linux' else 'rss_watchdog'
    psutil = None
    if sys.platform == 'darwin':
        try:
            import psutil
        except ImportError:
            return {'error': 'memory_watchdog_dependency_missing', 'status': 'unavailable'}
    raw = json.dumps(request, ensure_ascii=False, allow_nan=False).encode('utf-8')
    if len(raw) > limits.request_bytes:
        raise ValueError('request_size')
    script = script.resolve(strict=True)
    started = time.monotonic()
    process = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), '--bootstrap', str(script), json.dumps(asdict(limits))],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True, close_fds=True,
        env={'PATH': os.defpath, 'LANG': 'C.UTF-8', 'PYTHONHASHSEED': '0'}, cwd=str(script.parent),
    )
    assert process.stdin and process.stdout and process.stderr
    streams = (process.stdin, process.stdout, process.stderr)
    buffers: dict[str, bytearray] = {'stdout': bytearray(), 'stderr': bytearray()}
    sent, total = 0, 0
    reader = selectors.DefaultSelector()
    for stream in streams:
        os.set_blocking(stream.fileno(), False)
    reader.register(process.stdin, selectors.EVENT_WRITE, 'stdin')
    reader.register(process.stdout, selectors.EVENT_READ, 'stdout')
    reader.register(process.stderr, selectors.EVENT_READ, 'stderr')
    observer = None
    reason = None
    try:
        if psutil is not None:
            try:
                observer = psutil.Process(process.pid)
            except psutil.NoSuchProcess:
                observer = None
        while reader.get_map():
            remaining = limits.wall_seconds - (time.monotonic() - started)
            if remaining <= 0:
                reason = 'wall_time'
                break
            if observer is not None and process.poll() is None:
                try:
                    if observer.memory_info().rss > limits.memory_bytes:
                        reason = 'memory_rss'
                        break
                except psutil.NoSuchProcess:
                    pass
                except (psutil.AccessDenied, OSError):
                    reason = 'memory_observation_failed'
                    break
            for key, _ in reader.select(min(remaining, limits.poll_seconds)):
                stream, name = key.fileobj, key.data
                if name == 'stdin':
                    try:
                        sent += os.write(stream.fileno(), raw[sent:sent + 4096])
                    except BrokenPipeError:
                        sent = len(raw)
                    if sent == len(raw):
                        reader.unregister(stream)
                        stream.close()
                    continue
                try:
                    data = os.read(stream.fileno(), min(8192, limits.output_bytes - total + 1))
                except BlockingIOError:
                    continue
                if not data:
                    reader.unregister(stream)
                    stream.close()
                    continue
                total += len(data)
                if total > limits.output_bytes:
                    reason = 'output_size'
                    break
                buffers[name].extend(data)
            if reason:
                break
        if reason:
            _stop(process)
            return {'error': 'resource_limit', 'status': 'stopped', 'reason': reason}
        remaining = limits.wall_seconds - (time.monotonic() - started)
        try:
            code = process.wait(timeout=max(0.001, remaining))
        except subprocess.TimeoutExpired:
            _stop(process)
            return {'error': 'resource_limit', 'status': 'stopped', 'reason': 'wall_time'}
        if code:
            return {'error': 'worker_failed_or_resource_limit', 'status': 'stopped'}
        def reject(value: str) -> None:
            raise ValueError('nonfinite_json')
        try:
            result = json.loads(buffers['stdout'], parse_constant=reject)
            if not isinstance(result, dict):
                raise ValueError('worker_result_type')
        except (ValueError, UnicodeError, RecursionError):
            return {'error': 'invalid_worker_response', 'status': 'failed'}
        result['resource_control'] = {
            'host': sys.platform, 'memory_strategy': memory_mode,
            'memory_limit_bytes': limits.memory_bytes, 'wall_seconds': limits.wall_seconds,
            'cpu_seconds': limits.cpu_seconds, 'output_limit_bytes': limits.output_bytes,
            'hard_allocation_ceiling': memory_mode == 'address_space_limit',
        }
        return result
    finally:
        reader.close()
        for stream in streams:
            if not stream.closed:
                stream.close()
        if process.poll() is None:
            _stop(process)


def _bootstrap() -> None:
    """Internal child entry: the trusted parent selects the script, not tool input."""
    import runpy
    if len(sys.argv) != 4 or sys.argv[1] != '--bootstrap':
        raise SystemExit('internal_worker_invocation_required')
    script = Path(sys.argv[2]).resolve(strict=True)
    limits = Limits(**json.loads(sys.argv[3]))
    apply_limits(limits)
    sys.argv = [str(script), '--worker']
    sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name='__main__')


if __name__ == '__main__':
    _bootstrap()
