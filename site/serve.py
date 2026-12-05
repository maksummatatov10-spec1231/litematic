#!/usr/bin/env python3
"""LiteMatic Gallery — local web server (standard library only).

Run it with ``START.bat`` on Windows or ``start.sh`` on macOS / Linux, or:

    python3 serve.py            # opens http://127.0.0.1:8777
    python3 serve.py --port 9000 --no-browser

It serves the gallery from this folder; nothing is uploaded anywhere, and all
schematics stay on your machine.
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import socket
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".webmanifest": "application/manifest+json",
    ".litematic": "application/octet-stream",
    ".txt": "text/plain; charset=utf-8",
}
COMPRESSIBLE = {".html", ".js", ".css", ".json", ".svg", ".txt"}


def free_port(start: int) -> int:
    """First free TCP port at or after ``start``."""
    for port in range(start, start + 60):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit(f"no free port in {start}..{start + 60}")


class GalleryHandler(BaseHTTPRequestHandler):
    server_version = "LiteMaticGallery/1.0"

    # ---------------------------------------------------------------- helpers
    def _resolve(self) -> str | None:
        raw = unquote(urlsplit(self.path).path)
        if raw in ("", "/"):
            raw = "/index.html"
        rel = raw.lstrip("/")
        full = os.path.normpath(os.path.join(ROOT, rel))
        # never serve outside the site folder
        if not full.startswith(ROOT + os.sep) and full != ROOT:
            return None
        return full

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _error(self, code: int, message: str) -> None:
        page = (
            "<!doctype html><meta charset='utf-8'>"
            "<body style='font:15px/1.5 system-ui;background:#0b0f17;color:#e8edf7;"
            "padding:48px'><h1 style='font-size:22px'>%d</h1><p style='color:#9aa7bd'>%s</p>"
            "<p><a style='color:#6ea8ff' href='/'>← вернуться в галерею</a></p></body>"
        ) % (code, message)
        self._send(code, page.encode(), "text/html; charset=utf-8")

    # ---------------------------------------------------------------- routes
    def do_GET(self) -> None:  # noqa: N802
        self._handle()

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle()

    def _handle(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/info":
            data = {
                "name": "LiteMatic Gallery",
                "python": sys.version.split()[0],
                "root": ROOT,
                "port": self.server.server_address[1],
                "structures": len(self._structure_count()),
            }
            return self._send(200, json.dumps(data, ensure_ascii=False).encode(),
                              "application/json; charset=utf-8")
        if path == "/api/health":
            return self._send(200, b"ok", "text/plain; charset=utf-8")

        full = self._resolve()
        if full is None:
            return self._error(403, "Путь за пределами папки галереи.")
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            return self._error(404, "Файл не найден: " + path)

        ext = os.path.splitext(full)[1].lower()
        ctype = STATIC_TYPES.get(ext, "application/octet-stream")
        try:
            with open(full, "rb") as fh:
                body = fh.read()
        except OSError as exc:
            return self._error(500, f"Не удалось прочитать файл: {exc}")

        extra = {}
        if ext in COMPRESSIBLE and "gzip" in (self.headers.get("Accept-Encoding") or ""):
            buf = io.BytesIO()
            with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=6) as gz:
                gz.write(body)
            body = buf.getvalue()
            extra = {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
        if ext == ".litematic":
            extra["Content-Disposition"] = 'attachment; filename="%s"' % os.path.basename(full)
        self._send(200, body, ctype, extra)

    @staticmethod
    def _structure_count() -> list:
        try:
            with open(os.path.join(ROOT, "structures.json"), "r", encoding="utf-8") as fh:
                return json.load(fh).get("structures", [])
        except Exception:
            return []

    def log_message(self, fmt: str, *args) -> None:  # quieter console
        if os.environ.get("LITEMATIC_VERBOSE"):
            sys.stderr.write("  %s\n" % (fmt % args))


def main() -> int:
    ap = argparse.ArgumentParser(description="LiteMatic Gallery local server")
    ap.add_argument("--port", type=int, default=0, help="port to bind (0 = pick automatically)")
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default: localhost only)")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = ap.parse_args()

    if not os.path.isfile(os.path.join(ROOT, "index.html")):
        print("!! index.html is missing — unzip the whole archive, then run START.bat again.")
        return 1

    port = args.port or free_port(8777)
    for attempt in range(6):
        try:
            httpd = ThreadingHTTPServer((args.host, port), GalleryHandler)
            break
        except OSError:
            port = free_port(port + 1)
    else:
        print("!! could not bind a local port")
        return 1

    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '') else args.host}:{port}/"
    print()
    print("  ┌──────────────────────────────────────────────┐")
    print("  │  LiteMatic Gallery — локальный сервер        │")
    print("  └──────────────────────────────────────────────┘")
    print(f"  Открой в браузере:  {url}")
    print("  Остановить:         Ctrl + C  (или закрой это окно)")
    print()

    if not args.no_browser:
        def open_later() -> None:
            time.sleep(0.8)
            try:
                webbrowser.open(url)
            except Exception:
                pass
        threading.Thread(target=open_later, daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Пока! 👋")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
