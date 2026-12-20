import http.server
import json
import os
import threading
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = None

ROUTES = {
    '/MajorLogin': 'MajorLogin.bin',
    '/GetPlatformProfile': 'GetPlatformProfile.bin',
    '/LoginGetSplash': 'LoginGetSplash.bin',
    '/GetFriendIDs': 'GetFriendIDs.bin',
    '/GetLoginData': 'GetLoginData.bin',
    '/LoginGetDesc': 'LoginGetDesc.bin',
    '/LoginGetProfile': 'LoginGetProfile.bin',
}

VER = {
    "code": 0, "is_server_open": True, "is_firewall_open": False, "billboard_msg": "",
    "remote_version": "1.39.5", "remote_option_version": "1.39.5",
    "cdn_url": "http://127.0.0.1:8088/live/ABHotUpdates/",
    "server_url": "http://127.0.0.1:8088/", "is_review_server": False,
    "appstore_url": "https://play.google.com/store/apps/details?id=com.dts.freefireth",
    "force_to_restart_app": False, "country_code": "IN", "gdpr_version": 2,
    "maintenance_announcement": "", "maintenance_region": "", "systemon": True,
    "client_ip": "127.0.0.1",
}


def _log(msg):
    if LOG is None:
        return
    try:
        with open(LOG, 'a') as f:
            f.write(datetime.datetime.now().isoformat() + ' ' + msg + '\n')
    except Exception:
        pass


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def _send(self, code, body=b'', ctype='application/octet-stream'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle(self):
        path = self.path.split('?')[0]
        n = int(self.headers.get('Content-Length', 0) or 0)
        if n:
            self.rfile.read(n)
        _log(self.command + ' ' + self.path)
        if path.endswith('/live/ver.php'):
            return self._send(200, json.dumps(VER).encode(), 'application/json')
        name = ROUTES.get(path)
        if name:
            with open(os.path.join(HERE, 'replies', name), 'rb') as f:
                return self._send(200, f.read(), 'application/x-protobuf')
        _log('UNHANDLED ' + self.command + ' ' + path)
        return self._send(404)

    do_GET = _handle
    do_POST = _handle

    def log_message(self, fmt, *args):
        pass


def start(files_dir):
    global LOG
    LOG = os.path.join(files_dir, 'server.log')
    try:
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8088), Handler)
    except OSError as e:
        _log('PORT 8088 BUSY, another app is using it: ' + str(e))
        return False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _log('server started on 127.0.0.1:8088')
    return True
