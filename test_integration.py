"""Exercise the local demo's normal request/response path with fictional data."""

import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from server import Handler


CV = "Built a Tableau dashboard from public data.\nFinished a one-week Python workshop."
REQUIREMENTS = "Data visualization\nThree years of Python experience\nDocker"


class FictionalEmbedder:
    """Use deterministic rankings to test the adapter, not model accuracy."""

    def __init__(self):
        self.calls = []

    def rank_screened(self, lines, requirements):
        self.calls.append((lines, requirements))
        return [(0, 0.84), (1, 0.92), (-1, -2.0)]


class LocalDemoIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.embedder = FictionalEmbedder()
        self.server.inference = threading.Lock()
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        self.thread.start()
        self.addCleanup(self.thread.join, 2)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, payload=None):
        client = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            if payload is None:
                client.request(method, path)
            else:
                client.request(
                    method, path, body=json.dumps(payload), headers={
                        "Content-Type": "application/json",
                        "Origin": f"http://127.0.0.1:{self.server.server_port}",
                    },
                )
            response = client.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            client.close()

    def test_entry_page_and_keyword_module_are_served(self):
        status, headers, html = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"Load fictional example", html)
        self.assertIn(b"/app.mjs", html)
        self.assertIn(b"Compare side by side", html)
        status, headers, module = self.request("GET", "/match.mjs")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["Content-Type"])
        self.assertIn(b"compareForDemo", module)

    def test_comparison_assets_are_available_without_the_model(self):
        self.server.embedder = None
        for path, mime in (("/app.css", "text/css"), ("/app.mjs", "text/javascript"),
                           ("/view-model.mjs", "text/javascript")):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertIn(mime, headers["Content-Type"])
                self.assertEqual(headers["Cache-Control"], "no-store")
                self.assertTrue(body)

    def test_semantic_path_preserves_source_and_abstains(self):
        status, headers, body = self.request("POST", "/api/semantic", {
            "cv": CV, "requirements": REQUIREMENTS,
        })
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(self.server.embedder.calls, [(CV.splitlines(), REQUIREMENTS.splitlines())])
        rows = json.loads(body)["rows"]
        self.assertEqual([row["requirement"] for row in rows], REQUIREMENTS.splitlines())
        self.assertEqual([row["evidence"] for row in rows], [CV.splitlines()[0], "", ""])
        self.assertIn("Manual review", rows[1]["status"])
        self.assertEqual(rows[2]["status"], "No clear evidence")

    def test_keyword_only_mode_explains_unavailable_model(self):
        self.server.embedder = None
        status, _, body = self.request("POST", "/api/semantic", {
            "cv": CV, "requirements": REQUIREMENTS,
        })
        self.assertEqual(status, 503)
        self.assertIn("offline server", json.loads(body)["error"])
        self.assertEqual(self.request("GET", "/match.mjs")[0], 200)


if __name__ == "__main__":
    unittest.main()
