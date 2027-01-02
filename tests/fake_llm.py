"""Fake OpenAI-compatible server: always rewords, never at random."""
import json, itertools
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
n = itertools.count(1)
class H(BaseHTTPRequestHandler):
    def out(self, b):
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(b).encode())
    def do_GET(self): self.out({"data": [{"id": "fake-model"}]})
    def do_POST(self):
        p = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        q = p["messages"][-1]["content"]
        self.out({"choices": [{"message": {"content": f"Version {next(n)}: {q}"}}]})
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", 11498), H).serve_forever()
