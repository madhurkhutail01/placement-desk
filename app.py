"""Placement Desk: a single-user tracker running on your own computer."""
import json
import sqlite3
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "applications.db"
STAGES = ("Applied", "Assessment", "Interview", "Offer", "Rejected")
FILES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
         "/desk.js": ("desk.js", "text/javascript")}


def initialize():
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL, role TEXT NOT NULL,
            stage TEXT NOT NULL, due TEXT NOT NULL, notes TEXT NOT NULL
        )""")


def validate(data):
    values = []
    for key, limit in [('company', 70), ('role', 80), ('stage', 20),
                       ('due', 10), ('notes', 500)]:
        value = data.get(key, '')
        if not isinstance(value, str) or len(value.strip()) > limit:
            raise ValueError('Check field length and type.')
        values.append(value.strip())
    company, role, stage, due, notes = values
    if not company or not role or stage not in STAGES:
        raise ValueError('Enter a company, role and valid stage.')
    if due and date.fromisoformat(due).isoformat() != due:
        raise ValueError('Use YYYY-MM-DD.')
    return company, role, stage, due, notes


def records(action='list', data=None):
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        if action in ('edit', 'delete'):
            key = data.get('id')
            if type(key) is not int or not 0 < key < 2**63:
                raise ValueError('Invalid ID.')
        if action == 'add':
            db.execute('''INSERT INTO applications(company,role,stage,due,notes)
                          VALUES (?,?,?,?,?)''', validate(data))
        elif action == 'edit':
            db.execute('''UPDATE applications SET company=?,role=?,stage=?,due=?,notes=?
                          WHERE id=?''', validate(data) + (key,))
        elif action == 'delete':
            db.execute('DELETE FROM applications WHERE id=?', (key,))
        elif action != 'list':
            raise ValueError('Unknown action.')
        if action in ('edit', 'delete') and not db.execute('SELECT changes()').fetchone()[0]:
            raise ValueError('Record missing. Refresh the page.')
        rows = db.execute("SELECT * FROM applications ORDER BY due='', due, id DESC")
        return [dict(row) for row in rows]


class Desk(BaseHTTPRequestHandler):
    def reply(self, content, mime='application/json', status=200):
        body = content if isinstance(content, bytes) else json.dumps(content).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path in FILES:
            name, mime = FILES[self.path]
            return self.reply((ROOT / 'static' / name).read_bytes(), mime)
        if self.path == '/api':
            return self.reply(records())
        self.send_error(404)

    def do_POST(self):
        if (not self.allowed() or self.path != '/api' or
                self.headers.get_content_type() != 'application/json' or
                self.headers.get('Origin') != 'http://' + self.headers['Host']):
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 12000:
                raise ValueError('Invalid request size.')
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError('Expected an object.')
            self.reply(records(data.get('action'), data))
        except (ValueError, RecursionError):
            self.reply({'error': 'Check your fields and date, or reload the page.'}, status=400)
        except sqlite3.Error:
            self.reply({'error': 'Database unavailable. Check folder permissions.'}, status=500)


if __name__ == '__main__':
    initialize()
    with HTTPServer(('127.0.0.1', 8000), Desk) as server:
        print('Open http://127.0.0.1:8000 in your browser. Ctrl+C to stop.')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
