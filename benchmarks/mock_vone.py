"""Minimal Veeam ONE REST mock for SDK benchmarks: token, revoke, about probe, triggered alarms (Offset/Limit paging).

Usage: python mock_vone.py PORT [ALARMS]
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(sys.argv[1])
ALARMS = int(sys.argv[2]) if len(sys.argv) > 2 else 200
STATUSES = ["Error", "Warning", "Resolved", "Acknowledged"]

ALARM_LIST = [
    {
        "triggeredAlarmId": 10_000 + i,
        "name": "Backup job state" if i % 2 else "VM with no backup",
        "alarmTemplateId": 300 + i % 40,
        "predefinedAlarmId": 1000 + i % 40,
        "triggeredTime": "2026-12-16T22:41:12.000Z",
        "status": STATUSES[i % len(STATUSES)],
        "description": f"Job 'Backup Job {i:03d}' finished with Failed state. Last error: unable to reach proxy.",
        "comment": None,
        "repeatCount": i % 5,
        "alarmSource": {"objectId": 5000 + i, "objectName": f"Backup Job {i:03d}", "objectType": "VbrJob"},
        "childAlarmsCount": 0,
        "remediation": None,
    }
    for i in range(ALARMS)
]

TOKEN = json.dumps(
    {
        "access_token": "bench-access",
        "token_type": "bearer",
        "refresh_token": "bench-refresh",
        "expires_in": 900,
    }
).encode()

NOT_FOUND = b'{"type":"about:blank","title":"Not Found","status":404,"detail":"no route"}'


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):  # noqa: A002  # quiet
        pass

    def _send(self, code, body=b"", ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _drain(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)

    def do_POST(self):
        self._drain()
        path = urlparse(self.path).path
        if path == "/api/token":
            return self._send(200, TOKEN)
        if path == "/api/revoke":
            return self._send(200)
        self._send(404, NOT_FOUND)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/api/v2.3/about", "/api/v2.4/about"):
            return self._send(401, b'{"title":"Unauthorized","status":401}')
        if u.path in ("/api/v2.3/alarms/triggeredAlarms", "/api/v2.4/alarms/triggeredAlarms"):
            q = {k.lower(): v[0] for k, v in parse_qs(u.query).items()}
            offset = int(q.get("offset", "0"))
            limit = min(int(q.get("limit", "100")), 1000)
            page = ALARM_LIST[offset : offset + limit]
            return self._send(200, json.dumps({"items": page, "totalCount": len(ALARM_LIST)}).encode())
        self._send(404, NOT_FOUND)


ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer.request_queue_size = 256
ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
