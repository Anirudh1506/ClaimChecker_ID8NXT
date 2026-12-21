import json
import unittest
from io import BytesIO

from cli import text_reports
from web import app


class WebTests(unittest.TestCase):
    def request(self, path, data=None):
        body = json.dumps(data).encode()
        status = []
        env = dict(REQUEST_METHOD='GET' if data is None else 'POST', PATH_INFO=path,
                   CONTENT_LENGTH=str(len(body)))
        env['wsgi.input'] = BytesIO(body)
        response = app(env, lambda code, headers: status.append(code))
        return status[0], json.loads(response[0])

    def test_demo(self):
        status, cases = self.request('/examples')
        self.assertEqual(status, '200 OK')
        for case in cases:
            self.assertNotIn('expected', case)
            status, rows = self.request('/check', dict(case, batch=False))
            self.assertEqual(status, '200 OK')
            self.assertEqual(rows, text_reports(case['reference'], case['answer']))

    def test_batch(self):
        policy = '@@ A\nReturns are free.\n@@ B\nReturns are not free.'
        reply = '@@ B\nReturns are free.\n@@ A\nReturns are free.'
        status, rows = self.request('/check', dict(reference=policy, answer=reply, batch=True))
        self.assertEqual(status, '200 OK')
        self.assertEqual([r['results'][0]['verdict'] for r in rows], ['contradicted', 'supported'])

    def test_invalid(self):
        for answer in ('', '@@ A\nReply.', 'x' * 25000):
            status, data = self.request('/check', dict(reference='Policy.', answer=answer, batch=False))
            self.assertEqual(status, '400 Bad Request')
            self.assertIn('error', data)
