"""Minimal local server for 1.7.16 startup, run in-app via Chaquopy.

Entry point: Java calls Python.getInstance().getModule("alpha_srv").callAttr("start").

On start it writes localConfig.json into the app's persistent data folder, which the
1.7.16 client reads (serverUrl, CDNAddr, verAddr). Then it answers on 127.0.0.1:8088:
  versioninfo   plain text version string "1.7.16"
  ServerStatus  (id, desc, enabled)
  AnnounceData / Announcement  (announcements[])
  Login         (HTTP_LoginRes, 1.7.16 layout: region before nickname)
No file logging, no TCP/UDP servers.
"""
import http.server
import json
import os
import socketserver
import threading

PORT = 8088
VERSION = "1.7.16"
PKG = "com.dts.freefireth"
DATA_DIR = "/storage/emulated/0/Android/data/%s/files" % PKG
BASE = "http://127.0.0.1:%d/" % PORT

LOCAL_CONFIG = {
    "serverUrl": BASE,
    "CDNAddr": BASE + "sbt/ABHotUpdates/",
    "verAddr": BASE + "live/",
}

LOGIN = {
    "account_id": 1,
    "account_type": 1,
    "region": "",
    "nickname": "Player",
    "create_at": 0,
    "level": 1,
    "exp": 0,
    "last_logout_at": 0,
    "coins": 0,
    "gems": 0,
    "notification_channel": "",
    "token": "offline",
    "ttl": 86400,
    "avatar_id": 0,
}

ROUTES = {
    "ServerStatus": {"id": 1, "desc": "", "enabled": 1},
    "AnnounceData": {"announcements": []},
    "Announcement": {"announcements": []},
    "Login": LOGIN,
}


class Handler(http.server.BaseHTTPRequestHandler):
    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        name = self.path.split("?")[0].strip("/").split("/")[-1]

        if name == "versioninfo":
            data = VERSION.encode("utf-8")
            ctype = "text/plain"
        else:
            fields = ROUTES.get(name, {})
            body = dict(fields)
            body["code"] = 0
            body["data"] = fields
            data = json.dumps(body).encode("utf-8")
            ctype = "application/json"

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = _answer
    do_POST = _answer

    def log_message(self, *args):
        pass


def write_local_config():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, "localConfig.json"), "w") as f:
            json.dump(LOCAL_CONFIG, f)
        return True
    except Exception:
        return False


def start():
    write_local_config()
    try:
        srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler)
        srv.allow_reuse_address = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return True
    except Exception:
        return False
