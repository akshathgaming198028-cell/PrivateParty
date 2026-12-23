"""Minimal local server for 1.7.16 startup, run in-app via Chaquopy.

Entry point: Java calls Python.getInstance().getModule("alpha_srv").callAttr("start").

DIAGNOSTIC BUILD. Writes /sdcard/Download/srv1716.log (the path the Alpha hybrid's
logs were written to on this device):
  "module imported"  -> written when Python loads this file at all
  every step of start(), every request the game makes
Writes localConfig.json (serverUrl, CDNAddr, verAddr) into the app data folder.
Answers on 127.0.0.1:8088: versioninfo (text), ServerStatus, AnnounceData/Announcement, Login.
"""
import http.server
import json
import os
import socketserver
import threading
import time

PORT = 8088
VERSION = "1.7.16"
PKG = "com.dts.freefireth"
DATA_DIR = "/storage/emulated/0/Android/data/%s/files" % PKG
LOG_PATH = "/sdcard/Download/srv1716.log"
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

_log_lock = threading.Lock()


def log(line):
    try:
        with _log_lock, open(LOG_PATH, "a") as f:
            f.write(time.strftime("%H:%M:%S") + " " + line + "\n")
    except Exception:
        pass


log("module imported")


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

        log("%s %s answered=%s" % (self.command, self.path, name in ROUTES or name == "versioninfo"))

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
        log("localConfig written to " + DATA_DIR)
        return True
    except Exception as e:
        log("localConfig failed: %r" % (e,))
        return False


def start():
    log("start() called")
    write_local_config()
    try:
        srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler)
        srv.allow_reuse_address = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        log("server started on %d" % PORT)
        return True
    except Exception as e:
        log("start failed: %r" % (e,))
        return False
