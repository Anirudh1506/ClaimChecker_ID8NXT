"""Local ClaimCheck web app. Run python3 web.py."""
import json
from pathlib import Path
from wsgiref.simple_server import make_server

from cli import text_reports

ROOT = Path(__file__).resolve().parent
LIMIT = 24000


def app(env, start_response):
    def respond(status, data, mime='application/json'):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        start_response(status, [('Content-Type', mime + '; charset=utf-8'),
                                ('Cache-Control', 'no-store')])
        return [body]

    route = env['REQUEST_METHOD'], env['PATH_INFO']
    if route == ('GET', '/'):
        return respond('200 OK', (ROOT / 'index.html').read_bytes(), 'text/html')
    if route == ('GET', '/examples'):
        cases = json.loads((ROOT / 'examples.json').read_text(encoding='utf8'))
        return respond('200 OK', [{k: c[k] for k in ('id', 'reference', 'answer')} for c in cases])
    if route != ('POST', '/check'):
        return respond('404 Not Found', {'error': 'Unknown route.'})
    try:
        size = int(env.get('CONTENT_LENGTH') or 0)
        if not 0 < size <= LIMIT:
            raise ValueError('Use a request of at most 24,000 bytes.')
        data = json.loads(env['wsgi.input'].read(size).decode('utf8'))
        if not isinstance(data, dict) or not isinstance(data.get('batch'), bool):
            raise ValueError('Choose a mode.')
        for key in ('reference', 'answer'):
            if not isinstance(data.get(key), str) or not data[key].strip():
                raise ValueError(f'Enter a nonempty {key}.')
        reports = text_reports(data['reference'], data['answer'], data['batch'])
    except ValueError as exc:
        return respond('400 Bad Request', {'error': str(exc).replace('--batch', 'Batch mode')})
    return respond('200 OK', reports)


if __name__ == '__main__':
    with make_server('127.0.0.1', 8765, app) as server:
        print('ClaimCheck at http://127.0.0.1:8765', flush=True)
        server.serve_forever()
