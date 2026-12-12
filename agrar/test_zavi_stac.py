from datetime import date
from io import BytesIO
import json
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
from zavi_stac import search, QUVA_DEMO

DAY = date(2026, 12, 11)

def feature(i, hour, cloud=None):
    return {"id": i, "collection": "sentinel-2-l2a", "properties":
            {"datetime": f"2026-12-11T{hour}:00Z", "eo:cloud_cover": cloud}}

class CatalogueTests(unittest.TestCase):
    def test_query_and_scene_metadata(self):
        def reply(request, timeout):
            params = parse_qs(urlsplit(request.full_url).query)
            self.assertEqual(params["bbox"], ["72.04,40.51,72.08,40.55"])
            self.assertEqual(params["collections"], ["sentinel-2-l2a"])
            self.assertTrue(params["datetime"][0].endswith("23:59:59.999Z"))
            self.assertEqual(params["sortby"], ["-datetime"])
            self.assertIsNone(request.get_header("Authorization"))
            return BytesIO(json.dumps({"type": "FeatureCollection",
                "features": [feature("older", "06:10"), feature("new", "06:20", 93)]
            }).encode())
        results = search(QUVA_DEMO, DAY, DAY, opener=reply)
        self.assertEqual([x["id"] for x in results], ["new", "older"])
        self.assertIsNone(results[1]["scene_cloud_percent"])

    def test_no_results_is_not_an_outage(self):
        reply = lambda *args, **kwargs: BytesIO(b'{"type":"FeatureCollection","features":[]}')
        self.assertEqual(search(QUVA_DEMO, DAY, DAY, opener=reply), [])
        def fails(*args, **kwargs):
            raise URLError("offline")
        with self.assertRaises(URLError):
            search(QUVA_DEMO, DAY, DAY, opener=fails)

    def test_bad_inputs_and_malformed_response(self):
        for bbox in [(1, 0, 0, 1), (0, 0, float("nan"), 1)]:
            with self.assertRaises(ValueError):
                search(bbox, DAY, DAY)
        with self.assertRaises(ValueError):
            search(QUVA_DEMO, DAY, DAY, opener=lambda *a, **kw: BytesIO(b'{}'))

if __name__ == "__main__":
    unittest.main()
