"""Serve only the production build; no runtime third-party dependencies."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--port',type=int,default=8080)
args = parser.parse_args()
root = Path(__file__).parent / 'dist'
if not (root / 'index.html').exists():
    raise SystemExit('Run python build.py before starting the production server.')

class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
        self.send_header('Cache-Control','no-cache')
        super().end_headers()

ThreadingHTTPServer(('0.0.0.0',args.port),partial(Handler,directory=str(root))).serve_forever()
