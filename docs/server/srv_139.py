# Local 1.39 server (runs on the phone).
# HTTP: serves the real Barbosa replies by request path (login data is overridden to the local TCP address).
# TCP 127.0.0.1:10701: replays the captured lobby conversation in order.
# Logging: written to the game's own external folder (no permission needed) and to Download (if allowed).
# Binding: reuses the port and retries, in case a previous server process still holds it.
import base64, http.server, json, os, socket, struct, threading, time, traceback, zlib

from replies_data import DATA as REPLIES, LOGIN_DATA_B64, TCP_CONV_B64

LOG_PATHS = [
    '/sdcard/Android/data/com.dts.freefireth/files/srv139.log',
    '/sdcard/Download/srv139.log',
]

def log(msg):
    line = msg + '\n'
    for p in LOG_PATHS:
        try:
            d = os.path.dirname(p)
            if not os.path.isdir(d):
                os.makedirs(d)
            with open(p, 'a') as f:
                f.write(line)
        except Exception:
            pass

log('srv139 module loaded')

BY_PATH = {}
for key, v in REPLIES.items():
    path = key.split(' ', 1)[1]
    body = base64.b64decode(v['b64'])
    if path == '/live/ver.php':
        # the APK is 1.39.0; the version reply must match it (the download-error check)
        body = body.replace(b'"1.39.5"', b'"1.39.0"')
    if path == '/oauth/token/inspect':
        # the captured token expired; keep the same length and push the expiry far into the future
        body = body.replace(b'"expiry_time":1798376207', b'"expiry_time":4102444800')
    BY_PATH.setdefault(path, body)
# the game's server address: point it at this phone's TCP lobby
BY_PATH['/GetLoginData'] = base64.b64decode(LOGIN_DATA_B64)

CONV = json.loads(zlib.decompress(base64.b64decode(TCP_CONV_B64)).decode())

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
            log('HTTP UNKNOWN %s %s' % (self.command, path))
            self._reply(b'')
        else:
            log('HTTP OK %s %s (%d bytes)' % (self.command, path, len(body)))
            self._reply(body)

    do_GET = _handle
    do_POST = _handle
    def log_message(self, *a):
        pass

class ReusingServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

def bind_with_retry(make, what, tries=20):
    last = None
    for i in range(tries):
        try:
            return make()
        except OSError as e:
            last = e
            log('%s bind attempt %d failed: %s' % (what, i + 1, e))
            time.sleep(0.5)
    raise last

def tcp_conn(conn):
    buf = b''
    idx = 0
    try:
        while True:
            data = conn.recv(65536)
            if not data:
                break
            buf += data
            while buf:
                if buf[0] == 2:
                    buf = buf[2:]
                    continue
                if len(buf) < 6:
                    break
                ln = struct.unpack('>I', buf[2:6])[0]
                if len(buf) < 6 + ln:
                    break
                frame = buf[:6 + ln]
                buf = buf[6 + ln:]
                if idx < len(CONV):
                    log('TCP in cmd=%d -> replay #%d (%d frames)' % (frame[0], idx, len(CONV[idx]['replies'])))
                    for h in CONV[idx]['replies']:
                        conn.sendall(bytes.fromhex(h))
                    idx += 1
                else:
                    log('TCP in cmd=%d -> no more replay' % frame[0])
    except Exception as e:
        log('TCP error %s' % e)
    finally:
        conn.close()

def make_tcp():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', 10701))
    s.listen(5)
    return s

def tcp_serve():
    try:
        s = bind_with_retry(make_tcp, 'TCP')
        log('TCP listening 127.0.0.1:10701')
        while True:
            c, _ = s.accept()
            threading.Thread(target=tcp_conn, args=(c,), daemon=True).start()
    except Exception:
        log('TCP server failed: ' + traceback.format_exc())

def start(*args, **kwargs):
    log('start() called, args=%d' % len(args))
    srv = None
    try:
        srv = bind_with_retry(lambda: ReusingServer(('127.0.0.1', 8088), H), 'HTTP')
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        log('HTTP listening 127.0.0.1:8088')
    except Exception:
        log('HTTP server failed: ' + traceback.format_exc())
    threading.Thread(target=tcp_serve, daemon=True).start()
    return srv
