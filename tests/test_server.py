import json
from pathlib import Path
import sys
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.server import create_server
from syncscan.model import Simulator


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = create_server(0, Simulator())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        return urlopen(Request(self.origin + path, data=data, headers=headers or {}), timeout=3)

    def headers(self):
        return {"Origin": self.origin, "X-SyncScan": "simulator", "Content-Type": "application/json"}

    def test_viewport_assets_and_state(self):
        for path in ("/", "/app.js", "/style.css", "/api/state", "/api/report", "/api/recording"):
            with self.request(path) as r:
                self.assertEqual(r.status, 200)
                self.assertIn("frame-ancestors 'none'", r.headers["Content-Security-Policy"])

    def test_foreign_origin_rejected(self):
        for headers in ({}, {**self.headers(), "Origin": "https://attacker.example"}, {**self.headers(), "Host": "attacker.example"}):
            with self.assertRaises(HTTPError) as error:
                self.request("/api/step", {"count": 1}, headers)
            self.assertEqual(error.exception.code, 403)

    def test_simulated_action(self):
        with self.request("/api/step", {"count": 2}, self.headers()) as r:
            self.assertEqual(json.load(r)["tick"], 2)

    def test_unknown_commands_and_fields_rejected(self):
        for path, body in (("/api/can", {"payload": "04"}), ("/api/step", {"count": 1, "live": True})):
            with self.assertRaises(HTTPError) as error:
                self.request(path, body, self.headers())
            self.assertEqual(error.exception.code, 400)

    def test_no_file_traversal(self):
        with self.assertRaises(HTTPError) as error:
            self.request("/../../docs/MASTER-DIRECTIVE.md")
        self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
