import tempfile
import unittest
from pathlib import Path
import app


class TemporaryDatabase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(setattr, app, 'DB', app.DB)
        app.DB = Path(folder.name) / 'test.db'
        app.initialize()
        self.example = dict(company="O'Neil", role="QA", stage="Applied")

 
class TrackerTests(TemporaryDatabase):
    def test_persistence(self):
        app.records('add', self.example)
        app.initialize()
        self.assertEqual(app.records()[0]['company'], "O'Neil")

    def test_edit_and_delete(self):
        row = app.records('add', self.example)[0]
        row['stage'] = 'Offer'
        self.assertEqual(app.records('edit', row)[0]['stage'], 'Offer')
        self.assertEqual(app.records('delete', row), [])

    def test_order(self):
        for due in ['', '2027-02-02', '2027-01-01']:
            app.records('add', dict(self.example, due=due))
        self.assertEqual([r['due'] for r in app.records()], ['2027-01-01','2027-02-02',''])

    def test_validation(self):
        for change in [dict(company=' '), dict(role=''), dict(stage='Unknown'),
                       dict(due='2027-02-29'), dict(notes='x'*501)]:
            with self.assertRaises(ValueError):
                app.records('add', dict(self.example, **change))
        self.assertEqual(app.records(), [])

    def test_missing_id(self):
        with self.assertRaises(ValueError):
            app.records('delete', {'id': 42})


class HttpTests(TemporaryDatabase):

    def test_api(self):
        import json
        import threading
        from http.client import HTTPConnection

        server = app.HTTPServer(('127.0.0.1', 0), app.Desk)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        host = f'127.0.0.1:{server.server_port}'

        def request(path, data=None, origin='http://' + host):
            client = HTTPConnection(host, timeout=3)
            if data is None:
                client.request('GET', path)
            else:
                client.request('POST', path, json.dumps(data),
                               {'Content-Type': 'application/json', 'Origin': origin})
            response = client.getresponse()
            body = response.read()
            client.close()
            return response.status, body

        for path in app.FILES:
            self.assertEqual(request(path)[0], 200)
        self.assertEqual(request('/applications.db')[0], 404)
        item = dict(self.example, action='add')
        self.assertEqual(request('/api', item, 'http://example.org')[0], 403)
        self.assertEqual(request('/api', dict(item, role=''))[0], 400)
        row = json.loads(request('/api', item)[1])[0]
        request('/api', dict(row, action='edit', stage='Interview'))
        self.assertEqual(json.loads(request('/api')[1])[0]['stage'], 'Interview')
        self.assertEqual(json.loads(request('/api', dict(row, action='delete'))[1]), [])
