from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend import server


class BridgeHttpBoundaryTests(unittest.TestCase):
    def test_signed_policy_round_trip_and_unsigned_data_rejection(self) -> None:
        secret = "http-test-secret"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(server, "DATA_DIR", root), \
                    patch.object(server, "CONFIG_PATH", root / "config.json"), \
                    patch.object(server, "USAGE_PATH", root / "usage.json"), \
                    patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": secret}):
                server._write_config(server.default_config())
                try:
                    httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
                except PermissionError:
                    self.skipTest("sandbox disallows loopback listener creation")
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                try:
                    base = f"http://127.0.0.1:{httpd.server_port}"
                    health = json.loads(urlopen(f"{base}/health", timeout=2).read())
                    self.assertTrue(health["ok"])
                    proxied_health = self._signed_get(base, "/api/health", secret)
                    self.assertTrue(proxied_health["ok"])

                    with self.assertRaises(HTTPError) as unsigned:
                        urlopen(f"{base}/api/usage", timeout=2)
                    self.assertEqual(unsigned.exception.code, 401)

                    reserve_body = json.dumps({
                        "operation": "voice",
                        "provider": "local",
                        "requestedMinutes": 1,
                        "toolCalls": 1,
                    }, separators=(",", ":")).encode()
                    reserve = self._request(base, "/api/policy/reserve", reserve_body, secret)
                    self.assertTrue(reserve["allowed"])
                    reservation_id = reserve["reservationId"]

                    release_body = json.dumps({"reservationId": reservation_id}, separators=(",", ":")).encode()
                    release = self._request(base, "/api/policy/release", release_body, secret)
                    self.assertTrue(release["released"])
                finally:
                    httpd.shutdown()
                    httpd.server_close()
                    thread.join(timeout=2)

    @staticmethod
    def _signed_get(base: str, path: str, secret: str) -> dict:
        timestamp = str(int(time.time()))
        digest = hashlib.sha256(b"").hexdigest()
        message = f"{timestamp}:GET:{path}:{digest}"
        signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        request = Request(f"{base}{path}", headers={
            "X-KiroCrew-Proxy": f"{timestamp}:{signature}",
        })
        return json.loads(urlopen(request, timeout=2).read())

    @staticmethod
    def _request(base: str, path: str, body: bytes, secret: str) -> dict:
        timestamp = str(int(time.time()))
        digest = hashlib.sha256(body).hexdigest()
        message = f"{timestamp}:POST:{path}:{digest}"
        signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        request = Request(f"{base}{path}", data=body, method="POST", headers={
            "Content-Type": "application/json",
            "X-KiroCrew-Proxy": f"{timestamp}:{signature}",
        })
        return json.loads(urlopen(request, timeout=2).read())


if __name__ == "__main__":
    unittest.main()
