#!/usr/bin/env python3
"""Local server for the They Call Me Lokesh site.

The experience uses ES modules, fetch() for .glb models and byte ranges for
audio/video, so it must be served over http:// - opening index.html directly
from disk will not work in Chrome.
"""
import datetime
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.parse
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8000"))
GUESTBOOK_SEED = os.path.join(ROOT, "guestbook.json")
GUESTBOOK_DB = os.path.join(ROOT, "guestbook.local.json")
GUESTBOOK_LOCK = threading.Lock()

EXTRA_TYPES = {
    ".glb": "model/gltf-binary",
    ".gltf": "model/gltf+json",
    ".wasm": "application/wasm",
    ".avif": "image/avif",
    ".webmanifest": "application/manifest+json",
    ".json": "application/json",
    ".woff2": "font/woff2",
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def guess_type(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in EXTRA_TYPES:
            return EXTRA_TYPES[ext]
        return super().guess_type(path)

    def list_directory(self, path):
        self.send_error(404, "Not found")
        return None

    def _spa_fallback(self):
        """Extensionless unknowns are SPA routes: serve the app shell."""
        url_path = urllib.parse.urlparse(self.path).path
        if os.path.splitext(url_path)[1]:
            return False
        if url_path.startswith(
            ("/rest/", "/assets/", "/projects/", "/basis/", "/fonts/", "/favicon/")
        ):
            return False
        if os.path.isfile(self.translate_path(self.path)):
            return False
        parsed = urllib.parse.urlparse(self.path)
        self.path = "/" + (("?" + parsed.query) if parsed.query else "")
        return True

    def do_HEAD(self):
        if self._spa_fallback():
            return super().do_HEAD()
        return super().do_HEAD()

    # --- guestbook (small Supabase-compatible endpoint) -------------------
    def supabase_guestbook(self):
        return urllib.parse.urlparse(self.path).path.rstrip("/") == "/rest/v1/guestbook"

    def read_guestbook(self):
        source = GUESTBOOK_DB if os.path.exists(GUESTBOOK_DB) else GUESTBOOK_SEED
        with open(source, "r", encoding="utf-8") as f:
            return json.load(f)

    def write_guestbook(self, entries):
        with open(GUESTBOOK_DB, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)

    def guestbook_response(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Range", "0-0/*")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_POST(self):
        if not self.supabase_guestbook():
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            self.guestbook_response(400, {"message": "invalid JSON"})
            return
        rows = payload if isinstance(payload, list) else [payload]
        with GUESTBOOK_LOCK:
            entries = self.read_guestbook()
            next_id = max((e.get("id", 0) for e in entries), default=0) + 1
            inserted = []
            for row in rows:
                entry = {
                    "id": next_id,
                    "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "name": str(row.get("name", ""))[:200],
                    "origin": str(row.get("origin", ""))[:200],
                    "referral": str(row.get("referral", ""))[:200],
                    "message": str(row.get("message", ""))[:2000],
                }
                next_id += 1
                entries.append(entry)
                inserted.append(entry)
            self.write_guestbook(entries)
        prefer = (self.headers.get("Prefer") or "").lower()
        if "return=representation" in prefer:
            self.guestbook_response(201, inserted)
        else:
            self.send_response(201)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def do_GET(self):
        url_path = urllib.parse.urlparse(self.path).path
        if url_path == "/health":
            self.guestbook_response(200, {"ok": True})
            return
        if url_path == "/favicon.ico":
            self.path = "/favicon/favicon-32x32.png"
            return super().do_GET()
        if self.supabase_guestbook():
            with GUESTBOOK_LOCK:
                entries = self.read_guestbook()
            self.guestbook_response(200, entries)
            return
        self._spa_fallback()

        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().do_GET()

        range_header = self.headers.get("Range")
        if not range_header or not os.path.isfile(path):
            return super().do_GET()

        match = re.match(r"bytes=(\d*)-(\d*)$", range_header.strip())
        if not match:
            return super().do_GET()

        size = os.path.getsize(path)
        start_s, end_s = match.group(1), match.group(2)
        if start_s == "":
            start = max(0, size - int(end_s))
            end = size - 1
        else:
            start = int(start_s)
            end = int(end_s) if end_s else size - 1
        if start >= size or end < start:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return
        end = min(end, size - 1)
        length = end - start + 1

        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(64 * 1024, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        url_path = urllib.parse.urlparse(self.path).path
        if url_path.startswith(("/assets/", "/projects/", "/basis/", "/fonts/")):
            self.send_header("Cache-Control", "public, max-age=86400")
        elif url_path == "/" or url_path.endswith(".html"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        if os.environ.get("FULL_LOG") or (args and str(args[0]).startswith("4")):
            super().log_message(fmt, *args)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    server = None
    port = PORT
    last_err = None
    for attempt in range(6):
        try:
            server = Server(("127.0.0.1", port), Handler)
            break
        except OSError as exc:
            last_err = exc
            port += 1
    if server is None:
        print(f"Could not start on any port near {PORT}: {last_err}", file=sys.stderr)
        sys.exit(1)
    url = f"http://localhost:{port}/"
    print(f"They Call Me Lokesh -> {url}")
    print("Press Ctrl+C to stop.")

    def open_browser():
        # Only open once the server actually answers (no refused-connection race).
        import urllib.request

        for _ in range(60):
            try:
                with urllib.request.urlopen(url, timeout=1) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                threading.Event().wait(0.25)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=open_browser, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    try:
        main()
    except OSError as exc:
        print(f"Could not start on port {PORT}: {exc}", file=sys.stderr)
        sys.exit(1)
