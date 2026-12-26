"""Webhook receiver: POST http://127.0.0.1:5000/webhook/lead"""
import json, urllib.request
from pathlib import Path
from http.server import HTTPServer
from mock_api import Handler as Base
from rules import route, REVIEW

MOCK = "http://127.0.0.1:50001"
TARGETS = {"ASSIGNED": ["/crm"], "RETRY": ["/crm"], "ESCALATED": ["/crm", "/notify"], "CLOSED": []}
seen = set()

def send(path, body):
    req = urllib.request.Request(MOCK + path, json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=3).close()

def handle(raw):
    try:
        event = json.loads(raw)
        assert isinstance(event, dict) and event
    except Exception:
        return 400, {"state": "QUARANTINE", "owner": REVIEW, "reason": "Empty or invalid JSON"}
    eid = str(event.get("event_id", ""))
    if eid in seen:
        return 409, {"event_id": eid, "state": "QUARANTINE", "owner": REVIEW, "reason": "Duplicate event_id"}
    state, owner, reason = route(event)
    result = {"event_id": eid, "state": state, "owner": owner, "reason": reason}
    if state == "QUARANTINE":
        return 422, result
    try:
        for path in TARGETS[state]:
            send(path, {**event, **result})
    except OSError:
        return 502, {**result, "reason": "Mock service unavailable, send again"}
    seen.add(eid)   # remembered only after successful delivery
    return 200, {**result, "delivered_to": TARGETS[state]}

class Webhook(Base):
    def do_POST(self):
        if self.path != "/webhook/lead":
            return self.reply(404, {"error": "unknown endpoint"})
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        code, body = handle(raw)
        print(code, json.dumps(body), flush=True)
        self.reply(code, body)

    def do_GET(self):
        if self.path == "/":
            page = (Path(__file__).parent / "ui.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            return self.wfile.write(page)
        if self.path in ("/architecture.png", "/endpoints.png", "/workflow-map.png"):
            image_path = Path(__file__).parent / self.path.lstrip("/")
            if not image_path.is_file():
                return self.reply(404, {"error": "image not found"})
            data = image_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if self.path == "/records":
            try:
                got = {k: json.load(urllib.request.urlopen(MOCK + "/" + k, timeout=3))
                       for k in ("crm", "notify")}
            except OSError:
                return self.reply(502, {"error": "Mock service is not running"})
            return self.reply(200, got)
        self.reply(404, {"error": "use POST"})

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 5000), Webhook).serve_forever()
