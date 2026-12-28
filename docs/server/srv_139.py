# Local 1.39 server (runs on the phone).
# HTTP: serves the real Barbosa replies by request path (login data is overridden to the local TCP address).
# TCP 127.0.0.1:10701: replays the captured lobby conversation in order (request -> the server frames that followed it).
# Data comes from replies_data.py, generated at build time.
import base64, http.server, socket, struct, threading, zlib

from replies_data import DATA as REPLIES, LOGIN_DATA_B64, TCP_CONV_B64

LOG = '/sdcard/Download/srv139.log'

def log(msg):
    try:
        with open(LOG, 'a') as f:
            f.write(msg + '\n')
    except Exception:
        pass

BY_PATH = {}
for key, v in REPLIES.items():
    path = key.split(' ', 1)[1]
    body = base64.b64decode(v['b64'])
    if path == '/live/ver.php':
        # the APK is 1.39.0; the version reply must match it (the download-error check)
        body = body.replace(b'"1.39.5"', b'"1.39.0"')
    BY_PATH.setdefault(path, body)
# the game's server address: point it at this phone's TCP lobby
BY_PATH['/GetLoginData'] = base64.b64decode(LOGIN_DATA_B64)

CONV = __import__('json').loads(zlib.decompress(base64.b64decode(TCP_CONV_B64)).decode())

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

def tcp_serve():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', 10701))
    s.listen(5)
    log('TCP listening 127.0.0.1:10701')
    while True:
        c, _ = s.accept()
        threading.Thread(target=tcp_conn, args=(c,), daemon=True).start()

def start(*args, **kwargs):
    # the boot provider passes an argument; accept anything
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8088), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=tcp_serve, daemon=True).start()
    log('server up: HTTP 127.0.0.1:8088, TCP 127.0.0.1:10701')
    return srv
