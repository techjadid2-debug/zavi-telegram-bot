from datetime import date
import json
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

import serve

QUERY = "bbox=72.04,40.51,72.08,40.55&start=2026-11-12&end=2026-12-12"

class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def read_json(self, path):
        with urlopen(self.origin + path, timeout=5) as response:
            return json.load(response)

    def test_health_and_static(self):
        self.assertEqual(self.read_json("/health")["service"], "zavi-agro")
        with urlopen(self.origin + "/", timeout=5) as response:
            self.assertIn(b"Dala kuzatuvi", response.read())
            self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])

    def test_date_and_bounds_before_upstream(self):
        with patch("serve.search") as upstream, self.assertRaises(HTTPError) as error:
            self.read_json("/api/scenes?bbox=0,0,10,10&start=2026-01-01&end=2026-12-12")
        self.assertEqual(error.exception.code, 400)
        upstream.assert_not_called()

    def test_valid_empty_separate_from_upstream_outage(self):
        with patch("serve.search", return_value=[]) as upstream:
            body = self.read_json("/api/scenes?" + QUERY)
            self.assertEqual(body["scenes"], [])
            self.assertEqual(body["area"], "quva_demo_not_a_field")
            upstream.assert_called_once_with(serve.QUVA_DEMO, date(2026,11,12),date(2026,12,12),limit=12)
        with patch("serve.search", side_effect=OSError("private upstream detail")), self.assertRaises(HTTPError) as err:
            self.read_json("/api/scenes?" + QUERY)
        self.assertEqual(err.exception.code, 502)
        self.assertNotIn(b"private upstream detail", err.exception.read())
