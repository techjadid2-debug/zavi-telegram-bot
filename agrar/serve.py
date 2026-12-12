"""Local pilot dashboard for Zavi's Sentinel-2 catalogue search."""
from datetime import date
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit

from zavi_stac import QUVA_DEMO, search

WEB = Path(__file__).resolve().parent / "web"
STATIC = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}
SLOTS = BoundedSemaphore(3)


def parse_search(query):
    args = parse_qs(query, keep_blank_values=True, max_num_fields=6)
    allowed = {"bbox", "start", "end"}
    if set(args) != allowed or any(len(v) != 1 for v in args.values()):
        raise ValueError("Koordinatalar va ikki sana kerak.")
    values = args["bbox"][0].split(",")
    if len(values) != 4:
        raise ValueError("To‘rtta koordinata kiriting.")
    bbox = tuple(float(v) for v in values)
    w, s, e, n = bbox
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90 and e-w <= .2 and n-s <= .2):
        raise ValueError("Chegarani tekshiring. Pilotda kenglik va balandlik 0.2° dan oshmasin.")
    start, end = (date.fromisoformat(args[key][0]) for key in ("start", "end"))
    if not 0 <= (end-start).days <= 90:
        raise ValueError("Sanalar ketma-ket va oraliq 90 kundan oshmasligi kerak.")
    return bbox, start, end


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *_):
        # Do not retain field coordinates from query URLs in service logs.
        pass

    def send_bytes(self, status, body, media):
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, value):
        self.send_bytes(status, json.dumps(value, ensure_ascii=False).encode(), "application/json")

    def do_GET(self):
        try:
            u = urlsplit(self.path)
        except ValueError:
            return self.send_json(400, {"error": "So‘rov manzili noto‘g‘ri."})
        if u.path in STATIC:
            name, media = STATIC[u.path]
            return self.send_bytes(200, (WEB / name).read_bytes(), media)
        if u.path == "/health":
            return self.send_json(200, {"status": "ok", "service": "zavi-agro"})
        if u.path != "/api/scenes":
            return self.send_json(404, {"error": "Sahifa topilmadi."})
        try:
            bbox, start, end = parse_search(u.query)
        except ValueError as exc:
            return self.send_json(400, {"error": str(exc)})
        if not SLOTS.acquire(blocking=False):
            return self.send_json(503, {"error": "So‘rovlar ko‘p. Birozdan keyin qayta urinib ko‘ring."})
        try:
            rows = search(bbox, start, end, limit=12)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return self.send_json(502, {"error": "Copernicus katalogidan javob olinmadi. Qayta urinib ko‘ring."})
        finally:
            SLOTS.release()
        return self.send_json(200, {
            "area": "quva_demo_not_a_field" if bbox == QUVA_DEMO else "user_bbox",
            "cloud_scope": "whole_scene_not_field",
            "source": "Copernicus STAC / Sentinel-2 L2A",
            "scene_limit": 12,
            "scenes": rows,
        })


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Zavi private pilot dashboard")
    p.add_argument("--port", type=int, default=8084)
    args = p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as http:
        print(f"Zavi: http://127.0.0.1:{args.port}", flush=True)
        http.serve_forever()
