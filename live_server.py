#!/usr/bin/env python3
"""Local sink for live draft state pushed from the Fantrax tab.

Run:  python3 live_server.py
Then paste console_poller.js into DevTools on the Chrome draft tab (once).
State lands in outputs/live_state.json.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "outputs", "live_state.json")
PORT = 8777


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        # Chrome Private Network Access: https page -> localhost
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            self.send_response(400)
            self._cors()
            self.end_headers()
            self.wfile.write(str(exc).encode())
            return
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, STATE)  # atomic: never read a half-written file
        made = len(data.get("made", []))
        print(f"pick {data.get('upcoming')} | {made} made | {data.get('timeLeft')}s left")
        self.send_response(200)
        self._cors()
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *a):
        pass  # keep the console readable


if __name__ == "__main__":
    print(f"listening on http://127.0.0.1:{PORT} -> {STATE}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
