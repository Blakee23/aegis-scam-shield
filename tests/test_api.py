from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.request

from aegis.agent import AegisAgent
from aegis.config import Settings
from aegis.server import _handler_factory
from aegis.storage import AssessmentStore


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        store = AssessmentStore(Path(self.temp.name) / "api.db")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _handler_factory(AegisAgent(), store, Settings()))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=2); self.temp.cleanup()

    def test_health_and_analysis(self):
        with urllib.request.urlopen(f"{self.base}/api/health") as response: self.assertEqual(json.load(response)["status"], "ok")
        body = json.dumps({"description": "A caller threatened arrest and demanded immediate payment using gift cards."}).encode()
        request = urllib.request.Request(f"{self.base}/api/analyze", body, {"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request) as response: payload = json.load(response)
        self.assertEqual(payload["score"]["risk_level"], "critical"); self.assertTrue(payload["escalation_required"])

    def test_large_text_accessibility_asset(self):
        with urllib.request.urlopen(f"{self.base}/large-text.css") as response:
            css = response.read().decode()
        self.assertIn("body.large-text", css)
        self.assertIn("font-size: 20px", css)

        with urllib.request.urlopen(f"{self.base}/") as response:
            html = response.read().decode()
        self.assertIn('href="large-text.css"', html)

if __name__ == "__main__": unittest.main()
