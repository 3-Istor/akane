"""Serves frontend/dist as frontend/nginx.conf.template does, for the browser service levels (no Docker needed).

    python tools/qos/serve.py frontend/dist 8096 http://127.0.0.1:8095

Same as production: files compressed at gzip -9 (the Dockerfile's gzip_static, done here once per file in memory),
API answers of 1 KB or more at level 6, `immutable` on /assets/, `no-cache` on index.html and the service worker
/sw.js, the audio and music cache
times, real 404s under /audio/ and /music/, the SPA fallback and /api/ proxied. Differences: HTTP/1.1 instead of
HTTP/2 behind Cloudflare, and no 304 on index.html (under 3 KB).
QOS_SERVE_LOG=<file>: every path asked is appended to it (the browser test checks that a warm visit fetches no JS or
CSS from the server). GET /__qos/login/on (and /off): from then on every request answers a redirect to a login page,
as an expired SSO does, the login page itself served as HTML from /__login (the service worker's test). /__qos/blank:
an empty page, opened at http://localhost:<port> between the visits of a warm measure.
"""
import gzip
import http.server
import mimetypes
import os
import socketserver
import sys
import urllib.error
import urllib.request

COMPRESSED = (".js", ".css", ".json", ".svg", ".html", ".webmanifest")
HOUR_FILES = {"/audio/stories.json", "/audio/words.json", "/audio/jlpt/index.json", "/audio/dojo/index.json",
              "/music/index.json", "/audio/versions.json"}
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("font/woff2", ".woff2")


LOGIN_PAGE = b"<!doctype html><html><body><h1>Company login</h1><form><input name=user></form></body></html>"


def make_handler(root: str, backend: str, log_path: str | None = None):
    gz_cache: dict[str, bytes] = {}
    state = {"login": False}

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def send(self, code, body, ctype, extra=()):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # the browser moved on (a visit ends while the prefetch is on its way)

        def accepts_gzip(self):
            return "gzip" in (self.headers.get("Accept-Encoding") or "")

        def proxy(self):
            n = int(self.headers.get("Content-Length") or 0)
            data = self.rfile.read(n) if n else None
            req = urllib.request.Request(backend + self.path, data=data, method=self.command)
            for k in ("Content-Type", "Accept", "Accept-Language"):
                if self.headers.get(k):
                    req.add_header(k, self.headers[k])
            try:
                r = urllib.request.urlopen(req)
                code = r.status
            except urllib.error.HTTPError as e:
                r, code = e, e.code
            body = r.read()
            ctype = r.headers.get("Content-Type", "application/json")
            extra = []
            if self.accepts_gzip() and len(body) >= 1024 and "json" in ctype:
                body = gzip.compress(body, 6)
                extra += [("Content-Encoding", "gzip"), ("Vary", "Accept-Encoding")]
            self.send(code, body, ctype, extra)

        do_POST = do_PATCH = do_PUT = do_DELETE = proxy

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            if self.path == "/__qos/blank":  # a page of "another site" (localhost) between two visits
                return self.send(200, b"<!doctype html><title>blank</title>", "text/html", [("Cache-Control", "no-store")])
            if self.path.startswith("/__qos/login/"):
                state["login"] = self.path.endswith("/on")
                return self.send(200, b"ok", "text/plain", [("Cache-Control", "no-store")])
            if state["login"] and not self.path.startswith("/__login"):
                self.send_response(302)
                self.send_header("Location", "/__login?from=" + self.path)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if self.path.startswith("/__login"):
                return self.send(200, LOGIN_PAGE, "text/html; charset=utf-8", [("Cache-Control", "no-store")])
            if log_path:  # every request that reached the server: a warm visit must fetch no JS or CSS here
                with open(log_path, "a", encoding="utf-8") as fh:
                    fh.write(self.path + "\n")
            if self.path.startswith("/api/"):
                return self.proxy()
            path = self.path.split("?")[0]
            f = os.path.join(root, path.lstrip("/"))
            extra = []
            if path.startswith("/assets/"):
                extra.append(("Cache-Control", "public, max-age=31536000, immutable"))
            elif path in HOUR_FILES:
                extra.append(("Cache-Control", "public, max-age=3600"))
            elif path.startswith(("/audio/", "/music/")):
                extra.append(("Cache-Control", "public, max-age=604800"))
            if not os.path.isfile(f):
                if path.startswith(("/audio/", "/music/")):
                    return self.send(404, b"not found", "text/plain")
                f = os.path.join(root, "index.html")
                extra = [("Cache-Control", "no-cache")]
            elif path in ("/", "/index.html", "/sw.js"):
                extra = [("Cache-Control", "no-cache")]
            ctype = mimetypes.guess_type(f)[0] or "application/octet-stream"
            with open(f, "rb") as fh:
                body = fh.read()
            if self.accepts_gzip() and f.endswith(COMPRESSED) and len(body) > 1024:
                if f not in gz_cache:
                    gz_cache[f] = gzip.compress(body, 9)
                body = gz_cache[f]
                extra += [("Content-Encoding", "gzip"), ("Vary", "Accept-Encoding")]
            extra.append(("Last-Modified", self.date_time_string(os.stat(f).st_mtime)))
            self.send(200, body, ctype, extra)

    return Handler


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        # The browser drops kept-alive connections when a visit's context closes: not an error worth a traceback.
        if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


def main(argv):
    root, port, backend = argv[1], int(argv[2]), argv[3]
    Server(("127.0.0.1", port), make_handler(root, backend, os.environ.get("QOS_SERVE_LOG"))).serve_forever()


if __name__ == "__main__":
    main(sys.argv)
