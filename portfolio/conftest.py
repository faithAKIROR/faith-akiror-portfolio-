import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def clear_cache_between_tests():
    cache.clear()
    yield
    cache.clear()


class FakeBrevo:
    """A local stand-in for the Brevo API that records every request it receives."""

    def __init__(self):
        self.requests = []   # list of (headers, payload)
        self.status = 201
        self.response_body = {'messageId': '<test-message-id@smtp-relay.brevo.com>'}
        self.delay = 0.0     # seconds to wait before answering (to test timeouts)


@pytest.fixture
def brevo_stub(settings):
    """Point the app at a local fake Brevo server with a test API key."""
    fake = FakeBrevo()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 (http.server naming)
            length = int(self.headers.get('Content-Length', 0))
            payload = json.loads(self.rfile.read(length) or b'{}')
            fake.requests.append(({k.lower(): v for k, v in self.headers.items()}, payload))
            if fake.delay:
                time.sleep(fake.delay)
            body = json.dumps(fake.response_body if fake.status < 400 else {
                'code': 'unauthorized', 'message': 'Key not found',
            }).encode()
            self.send_response(fake.status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the app already gave up waiting (timeout test)

        def log_message(self, *args):  # keep test output quiet
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    settings.BREVO_API_KEY = 'xkeysib-test-key'
    settings.BREVO_API_URL = f'http://127.0.0.1:{server.server_address[1]}/v3/smtp/email'
    settings.BREVO_SENDER_EMAIL = 'noreply@faithakilor.dev'
    settings.BREVO_SENDER_NAME = 'Portfolio Test'
    settings.BREVO_TIMEOUT_SECONDS = 2

    yield fake

    server.shutdown()
    server.server_close()


@pytest.fixture
def seeded_db(db):
    from django.core.management import call_command
    call_command('seed_portfolio')
