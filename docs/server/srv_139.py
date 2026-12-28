# Local 1.39 server (runs on the phone).
# HTTP: serves the real Barbosa replies by request path (login data is overridden to the local TCP address).
# TCP 127.0.0.1:10701: replays the captured lobby conversation in order.
# Logging: written to the game's own external folder (no permission needed) and to Download (if allowed).
# Data comes from replies_data.py, generated at build time.
import base64, http.server, os, socket, struct, threading, traceback, zlib, json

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
    BY_PATH.setdefault(path, body)
# the game's server address: point it at this phone's TCP lobby
def _read_varint(data, pos):
    value = 0
    shift = 0
    while True:
        if pos >= len(data) or shift >= 70:
            raise ValueError('invalid protobuf varint')
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7f) << shift
        if byte < 0x80:
            return value, pos
        shift += 7


def _encode_varint(value):
    out = bytearray()
    while value > 0x7f:
        out.append((value & 0x7f) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def rewrite_protobuf_string_field(message, field_number, replacement):
    """Rewrite one top-level protobuf string field while preserving other wire bytes."""
    replacement = replacement.encode('utf-8')
    out = bytearray()
    pos = 0
    found = False
    while pos < len(message):
        start = pos
        tag, pos = _read_varint(message, pos)
        wire = tag & 7
        field = tag >> 3
        tag_end = pos
        if wire == 0:
            _, pos = _read_varint(message, pos)
            out.extend(message[start:pos])
        elif wire == 1:
            pos += 8
            if pos > len(message):
                raise ValueError('truncated protobuf fixed64')
            out.extend(message[start:pos])
        elif wire == 2:
            size, pos = _read_varint(message, pos)
            payload_start = pos
            pos += size
            if pos > len(message):
                raise ValueError('truncated protobuf string')
            if field == field_number:
                out.extend(message[start:tag_end])
                out.extend(_encode_varint(len(replacement)))
                out.extend(replacement)
                found = True
            else:
                out.extend(message[start:pos])
        elif wire == 5:
            pos += 4
            if pos > len(message):
                raise ValueError('truncated protobuf fixed32')
            out.extend(message[start:pos])
        else:
            raise ValueError('unsupported protobuf wire type %d' % wire)
    if not found:
        raise ValueError('protobuf field %d not found' % field_number)
    return bytes(out)


# Field 32 is the second TCP service endpoint in the captured 1.39 login reply.
# Keep it on-device; field 14 already points to the local 10701 lobby service.
BY_PATH['/GetLoginData'] = rewrite_protobuf_string_field(
    base64.b64decode(LOGIN_DATA_B64), 32, '127.0.0.1:10702'
)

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
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('127.0.0.1', 10701))
        s.listen(5)
        log('TCP listening 127.0.0.1:10701')
        while True:
            c, _ = s.accept()
            threading.Thread(target=tcp_conn, args=(c,), daemon=True).start()
    except Exception:
        log('TCP server failed: ' + traceback.format_exc())

def process_aux_tcp_buffer(buf):
    """Process the observed 1.39 auxiliary TCP framing on port 10702."""
    replies = []
    while buf:
        # Captured keepalive: client sends 02 01; server answers with 02.
        if len(buf) >= 2 and buf[:2] == b'\\x02\\x01':
            buf = buf[2:]
            replies.append(b'\\x02')
            continue
        if len(buf) < 6:
            break
        cmd = buf[0]
        region = buf[1]
        length = int.from_bytes(buf[2:6], 'big')
        if length > 1024 * 1024:
            raise ValueError('auxiliary TCP frame length out of range: %d' % length)
        if len(buf) < 6 + length:
            break
        buf = buf[6 + length:]
        # Captured initial client hello (cmd 1, region 1, length 553)
        # receives a six-byte empty ACK. Other observed command-18 frames
        # receive no immediate response in the reference capture.
        if cmd == 1 and region == 1:
            replies.append(b'\\x02\\x01\\x00\\x00\\x00\\x00')
        else:
            log('AUX TCP frame cmd=%d region=%d len=%d (no reply)' %
                (cmd, region, length))
    return replies, buf


def aux_tcp_conn(conn):
    buf = b''
    try:
        while True:
            data = conn.recv(65536)
            if not data:
                break
            buf += data
            replies, buf = process_aux_tcp_buffer(buf)
            for reply in replies:
                conn.sendall(reply)
    except Exception as e:
        log('AUX TCP error %s' % e)
    finally:
        conn.close()


def aux_tcp_serve():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('127.0.0.1', 10702))
        s.listen(5)
        log('AUX TCP listening 127.0.0.1:10702')
        while True:
            c, _ = s.accept()
            threading.Thread(target=aux_tcp_conn, args=(c,), daemon=True).start()
    except Exception:
        log('AUX TCP server failed: ' + traceback.format_exc())


def start(*args, **kwargs):
    log('start() called, args=%d' % len(args))
    try:
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8088), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        log('HTTP listening 127.0.0.1:8088')
    except Exception:
        log('HTTP server failed: ' + traceback.format_exc())
        srv = None
    threading.Thread(target=tcp_serve, daemon=True).start()
    threading.Thread(target=aux_tcp_serve, daemon=True).start()
    return srv
