"""Relay for the 1.39 client (127.0.0.1:8088).

The game talks to this server. Each request is forwarded to the upstream backend, and the
upstream reply (bytes as they come) is returned to the game. Both the request body and the
reply are saved to /sdcard/Download so the real protocol can be read later.
The version config (/live/) is rewritten so server_url points back at this relay.
"""
import datetime
import http.server
import json
import os
import threading
import urllib.error
import urllib.request

UP_VER = 'https://privateffbackendspooky.vercel.app'
UP_GAME = 'https://ffspookynights.vercel.app'
LOCAL = 'http://127.0.0.1:8088/'
LOG_NAME = 'srv_capture.log'
PORT = 8088
DATA = None
_count = [0]
_lock = threading.Lock()
FWD_HEADERS = ('Content-Type', 'User-Agent', 'X-Unity-Version', 'Authorization')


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


def _upstream(base, path, method, headers, body):
    req = urllib.request.Request(base + path, data=(body if method == 'POST' else None), method=method)
    for h in FWD_HEADERS:
        v = headers.get(h)
        if v:
            req.add_header(h, v)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.headers.get('Content-Type', 'application/octet-stream'), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('Content-Type', 'application/octet-stream'), e.read()


def _varint(b, i):
    r = 0
    s = 0
    while True:
        x = b[i]
        i += 1
        r |= (x & 0x7f) << s
        s += 7
        if not x & 0x80:
            return r, i


def _enc(v):
    out = bytearray()
    while True:
        b = v & 0x7f
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _rewrite_pb(b, field, newval):
    """Replace one length-delimited top-level protobuf field; every other byte is kept as-is."""
    out = bytearray()
    i = 0
    while i < len(b):
        start = i
        k, i = _varint(b, i)
        f = k >> 3
        t = k & 7
        if t == 0:
            _, i = _varint(b, i)
        elif t == 1:
            i += 8
        elif t == 5:
            i += 4
        elif t == 2:
            l, i = _varint(b, i)
            i += l
            if f == field:
                out += _enc(k) + _enc(len(newval)) + newval
                continue
        else:
            return b
        out += b[start:i]
    return bytes(out)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def _handle(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else b''
        with _lock:
            _count[0] += 1
            idx = _count[0]
        _log('#%d %s %s body_len=%d' % (idx, self.command, self.path, len(body)))
        for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
            if _write(os.path.join(base, 'alpha_req_%03d.bin' % idx), 'wb', body):
                break
        try:
            if self.path.startswith('/live/'):
                status, ctype, data = _upstream(UP_VER, self.path, self.command, self.headers, body)
                try:
                    obj = json.loads(data.decode('utf-8'))
                    if isinstance(obj, dict):
                        obj['server_url'] = LOCAL
                        data = json.dumps(obj).encode('utf-8')
                        ctype = 'application/json'
                except Exception as e:
                    _log('#%d live rewrite failed: %r' % (idx, e))
            else:
                status, ctype, data = _upstream(UP_GAME, self.path, self.command, self.headers, body)
                if self.path.startswith('/MajorLogin') and status == 200:
                    # Point the game's next calls back at this relay instead of the upstream host.
                    data = _rewrite_pb(data, 10, LOCAL.rstrip('/').encode('utf-8'))
                    _log('#%d MajorLogin server address rewritten to %s' % (idx, LOCAL.rstrip('/')))
        except Exception as e:
            _log('#%d upstream error: %r' % (idx, e))
            status, ctype, data = 502, 'text/plain', str(e).encode('utf-8')
        for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
            if _write(os.path.join(base, 'alpha_resp_%03d.bin' % idx), 'wb', data):
                break
        _log('#%d -> %d %s len=%d' % (idx, status, ctype, len(data)))
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = _handle
    do_POST = _handle

    def log_message(self, *args):
        pass


def start(datadir):
    global DATA
    DATA = datadir
    try:
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        _log('relay up on 127.0.0.1:%d' % PORT)
    except Exception as e:
        _log('relay %d failed: %r' % (PORT, e))
    return 'ok'
