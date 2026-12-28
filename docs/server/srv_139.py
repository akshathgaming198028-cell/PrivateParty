# Local 1.39 reply server (runs on the phone). Serves the real Barbosa replies by request path.
# Replies come from replies.json (captured 200 responses). Unknown paths are logged and get 200 empty.
import json, http.server, threading, base64, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.environ.get('SRV_LOG', '/sdcard/Download/srv139.log')
REPLIES = json.load(open(os.path.join(HERE, 'replies.json')))
BY_PATH = {}
for key, v in REPLIES.items():
    path = key.split(' ', 1)[1]
    body = base64.b64decode(v['b64'])
    if path == '/live/ver.php':
        # the APK is 1.39.0; the server reply must match it (the download-error check)
        body = body.replace(b'"1.39.5"', b'"1.39.0"')
    BY_PATH.setdefault(path, body)

def log(msg):
    try:
        with open(LOG, 'a') as f:
            f.write(msg + '\n')
    except Exception:
        pass

class H(http.server.BaseHTTPRequestHandler):
    def _reply(self, body, code=200):
        self.send_response(code)
        self.send_header('Content-Type', 'application/octet-stream')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _handle(self):
        path = self.path.split('?', 1)[0]
        length = int(self.headers.get('Content-Length') or 0)
        if length:
            self.rfile.read(length)
        body = BY_PATH.get(path)
        if body is None:
            log('UNKNOWN %s %s' % (self.command, path))
            self._reply(b'')
        else:
            log('OK %s %s (%d bytes)' % (self.command, path, len(body)))
            self._reply(body)

    do_GET = _handle
    do_POST = _handle
    def log_message(self, *a):
        pass

def start():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8088), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    log('server up on 127.0.0.1:8088')
    return srv

if __name__ == '__main__':
    start()
    threading.Event().wait()
