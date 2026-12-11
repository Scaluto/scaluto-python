"""A minimal HTTP server verifying both of Scaluto's webhook signing schemes.

Run with:
    SCALUTO_API_KEY=... SCALUTO_WEBHOOK_SECRET=... python examples/webhook_server.py
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from scaluto import (
    WebhookSignatureError,
    verify_render_webhook_signature,
    verify_webhook_endpoint_signature,
)

API_KEY = os.environ.get("SCALUTO_API_KEY", "")
# whsec_... from POST /v1/webhooks -- only set if you've subscribed a webhook endpoint.
WEBHOOK_SECRET = os.environ.get("SCALUTO_WEBHOOK_SECRET")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler's own naming convention)
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8")
        signature = self.headers.get("X-Scaluto-Signature")

        if not signature:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"missing signature")
            return

        try:
            if self.path == "/hooks/render":
                # output.webhook_url deliveries -- signed with the API key that created the render.
                verify_render_webhook_signature(raw_body, signature, API_KEY)
            elif self.path == "/hooks/events" and WEBHOOK_SECRET:
                # POST /v1/webhooks endpoint deliveries -- signed with that endpoint's own secret.
                verify_webhook_endpoint_signature(raw_body, signature, WEBHOOK_SECRET)
            else:
                self.send_response(404)
                self.end_headers()
                return
        except WebhookSignatureError:
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b"invalid signature")
            return

        event = json.loads(raw_body)
        print("Verified event:", event.get("type") or event.get("object"), event.get("id"))

        # Answer with any 2xx within 15 seconds -- Scaluto retries otherwise.
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")


if __name__ == "__main__":
    server = HTTPServer(("", 3000), Handler)
    print("Listening on :3000")
    server.serve_forever()
