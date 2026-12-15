import http.server
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, "web3d")


def baca(nama, default):
    try:
        return open(os.path.join(BASE, nama)).read().strip() or default
    except Exception:
        return default


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def do_GET(self):
        if self.path.startswith("/state"):
            data = json.dumps({"e": baca("ekspresi.txt", "neutral"), "b": baca("bicara.txt", "0")}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

    def log_message(self, *a):
        pass


print("Server Mao 3D jalan di http://localhost:8765 (tutup dengan Ctrl+C)")
http.server.ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
