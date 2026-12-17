"""No-cloud local demo server; Python 3.9+; never use as a public server."""
import base64
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import uuid

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'local_reports.json'
LOCK = threading.Lock()


def read_reports():
    return json.loads(DATA.read_text(encoding='utf-8')) if DATA.exists() else []


def write_reports(reports):
    DATA.write_text(json.dumps(reports, indent=2), encoding='utf-8')


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, value):
        body = json.dumps(value).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def payload(self):
        length = int(self.headers.get('Content-Length', 0))
        if length > 6000000:
            raise ValueError('Request too large')
        return json.loads(self.rfile.read(length))

    def do_GET(self):
        if self.path == '/api/reports':
            with LOCK:
                self.reply(200, {'reports': list(reversed(read_reports()))})
        elif self.path in ('/', '/index.html'):
            body = (ROOT / 'index.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.reply(404, {'error': 'Not found'})

    def do_POST(self):
        if self.path != '/api/reports':
            return self.reply(404, {'error': 'Not found'})
        try:
            obj = self.payload()
            msg = str(obj.get('message', '')).strip()[:1000]
            loc = str(obj.get('location', '')).strip()[:200]
            image = obj.get('image_base64') or ''
            mime = obj.get('image_type') or ''
            if not loc or not (msg or image):
                raise ValueError('Location and a message or image are required')
            if image:
                if mime not in ('image/png', 'image/jpeg'):
                    raise ValueError('Only PNG/JPEG files are supported')
                raw = base64.b64decode(image, validate=True)
                if len(raw) > 4 * 1024 * 1024:
                    raise ValueError('Photo too large')
                if mime == 'image/png' and not raw.startswith(b'\x89PNG\r\n\x1a\n'):
                    raise ValueError('Invalid PNG')
                if mime == 'image/jpeg' and not raw.startswith(b'\xff\xd8\xff'):
                    raise ValueError('Invalid JPEG')
            item = {'report_id': str(uuid.uuid4()), 'created_at': datetime.now(timezone.utc).isoformat(),
                    'location': loc, 'message': msg, 'status': 'Submitted', 'labels': [],
                    'analysis': 'Local demo: AI analysis requires AWS deployment.', 'image_present': bool(image)}
            with LOCK:
                reports = read_reports()
                reports.append(item)
                write_reports(reports)
            self.reply(201, item)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self.reply(400, {'error': str(exc)})

    def do_PATCH(self):
        if not self.path.startswith('/api/reports/'):
            return self.reply(404, {'error': 'Not found'})
        try:
            status = self.payload().get('status')
            if status not in ('Submitted', 'In Progress', 'Resolved'):
                raise ValueError('Invalid status')
            with LOCK:
                reports = read_reports()
                item = next((r for r in reports if r['report_id'] == self.path.split('/')[-1]), None)
                if item is None:
                    return self.reply(404, {'error': 'Report not found'})
                item['status'] = status
                write_reports(reports)
            self.reply(200, item)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self.reply(400, {'error': str(exc)})


if __name__ == '__main__':
    print('Open http://localhost:8000')
    ThreadingHTTPServer(('127.0.0.1', 8000), Handler).serve_forever()
