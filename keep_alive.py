"""
Minimal HTTP server for Render health checks and cron job keep-alive pinging.
Runs alongside the Telegram bot to prevent Render free tier from sleeping.
"""

import os
import logging
from threading import Thread
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

logger = logging.getLogger(__name__)


class HealthHandler(BaseHTTPRequestHandler):
    """Simple handler that responds to GET requests with status info."""

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        response = (
            '{"status":"alive",'
            f'"bot":"Zavi @zavi_ai_bot",'
            f'"timestamp":"{datetime.utcnow().isoformat()}Z"}}'
        )
        self.wfile.write(response.encode())

    def log_message(self, format, *args):
        """Suppress default request logging to keep logs clean."""
        logger.debug(f"Health check: {args[0]}")


def keep_alive():
    """Start a lightweight HTTP server in a background thread."""
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    logger.info(f"🌐 Keep-alive server started on port {port}")
    server.serve_forever()


def start_keep_alive():
    """Launch the keep-alive server in a daemon thread."""
    thread = Thread(target=keep_alive, daemon=True)
    thread.start()
