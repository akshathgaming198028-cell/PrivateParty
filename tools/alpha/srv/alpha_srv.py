"""Logging HTTP server for the alpha client (127.0.0.1:8088).

Every request is written to /sdcard/Download/alpha_capture.log with its headers and body,
and the body is saved as a separate file so the exact bytes can be read later.
Replies with a placeholder JSON until the real login format is known.
"""
import datetime
import http.server
import os
import threading

DATA = None
_count = [0]
LOG_NAME = 'alpha_capture.log'


def _write(path, mode, data):
    try:
        with open(path, mode) as f:
            f.write(data)
        return True
    except Exception:
        return False


def _log(msg):
    line = (datetime.datetime.now().isoformat() + ' ' + msg + '\n').encode('utf-8', 'replace')
    for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
        if _write(os.path.join(base, LOG_NAME), 'ab', line):
            return


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def _handle(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else b''
        _count[0] += 1
        idx = _count[0]
        _log('#%d %s %s headers=%s body_len=%d' % (idx, self.command, self.path, dict(self.headers), len(body)))
        for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
            if _write(os.path.join(base, 'alpha_req_%03d.bin' % idx), 'wb', body):
                break
        out = b'{"code":0,"msg":"alpha_srv capture"}'
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = _handle
    do_POST = _handle

    def log_message(self, *args):
        pass


def start(datadir):
    global DATA
    DATA = datadir
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8088), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _log('server up on 127.0.0.1:8088')
    return 'ok'
