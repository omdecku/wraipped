"""Optional, loopback-only, one-edition server for a secure clipboard origin."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets


def serve(document):
    """Serve the freshly rendered HTML bytes only. No path is ever opened here."""
    if not isinstance(document, bytes) or not document.startswith(b'<!doctype html>'):
        raise ValueError('Expected generated WRAIPPED HTML bytes')
    route = '/' + secrets.token_urlsafe(24) + '/'

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(8)
            super().setup()

        def log_message(self, fmt, *args):
            pass  # do not log the capability URL, queries or client headers

        def do_HEAD(self):
            self.respond(False)

        def do_GET(self):
            self.respond(True)

        def respond(self, write):
            host = '127.0.0.1:' + str(self.server.server_port)
            # BaseHTTPRequestHandler can normalize leading //; test the actual request target too.
            target = self.requestline.split()[1]
            allowed = (target == route == self.path and
                       self.headers.get_all('Host') == [host] and
                       self.headers.get('Sec-Fetch-Site', 'none') in ('none', 'same-origin') and
                       self.headers.get('Origin', 'http://' + host) == 'http://' + host)
            self.send_response(200 if allowed else 404)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy',
                             "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                             "img-src data: blob:; font-src data:; connect-src 'none'; "
                             "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(document) if allowed else 0))
            self.end_headers()
            if allowed and write:
                self.wfile.write(document)

    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        print(f'http://127.0.0.1:{server.server_port}{route}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
