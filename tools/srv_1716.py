"""Minimal local server for 1.7.16 (generated reply table from the 1.7.16 dump).

Serves the game's HTTP endpoints (schema-driven replies) and the UNet matchmaker
POST /json/reply (CreateMatch, JoinMatch, ListMatches, DropConnection) on 127.0.0.1:8088.
The matchmaker points the client at 127.0.0.1:10010 (game server, not built yet).
Build trigger: 2026-12-25 05:27 UTC (re-run after the first server-change build did not publish).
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

LOCAL_CONFIG = {"serverUrl": BASE, "CDNAddr": BASE + "sbt/ABHotUpdates/", "verAddr": BASE + "live/"}

REQ_TO_RES = {
 "GetFriendRequestList": "FriendRequest",
 "GetAnnouncement": "AnnouceData",
 "Announcement": "AnnouceData",
 "AnnounceData": "AnnouceData",
 "GetFriend": "Friend",
 "ChooseLoadout": "ChooseClothes"
}

OVERRIDES = {
 "Login": {
  "coins": 9999,
  "gems": 9999,
  "token": "offline",
  "ttl": 86400,
  "level": 1,
  "exp": 0
 }
}

SCHEMA = json.loads('{"AccountFriend":{"friends":[]},"AnnouceData":{"announcements":[]},"AttendanceSignin":{},"ChooseAvatar":{},"ChooseClothes":{},"FBLink":{},"FBLogin":{},"FBRegister":{},"FaceBookFriend":{},"Friend":{"friends":[]},"FriendRequest":{"infos":[]},"GetAccountMatchStats":{"income":"","match_stats":""},"GetAccountSelectedItems":{"items":{"avatar_id":0,"clothes":[],"loadouts":[],"skin_color":0}},"GetAttendanceList":{"attendance":[]},"GetBackpack":{"items":[],"selected_items":{"avatar_id":0,"clothes":[],"loadouts":[],"skin_color":0},"wallet":{"coins":0,"gems":0}},"GetCBTGiftsAnnouncement":{"has_announcement":false},"GetPlayerStats":{"detailed_stats":"","games_played":0,"kills":0,"mmr":0.0,"wins":0},"GetPresenceByAccountIds":{"presences":[]},"GetRecommendedFriend":{"friends":[]},"GetStore":{"store_items":[]},"Leaderboard":{"topn_daily_leaderboard":[]},"Login":{"account_id":0,"account_type":0,"avatar_id":0,"clothes":[],"coins":0,"create_at":0,"event_log_url":"","exp":0,"gems":0,"last_logout_at":0,"level":0,"nickname":"","notification_channel":"","region":"","region_id_mapping":[],"skin_color":0,"token":"","ttl":0,"voice_server":0},"Logout":{},"OpenTreasureBox":{"awards":{"items":[]},"left_box_num":0},"PlatformGuestBind":{"result":0},"PlatformProfile":{"external_icon":"","external_id":"","external_name":"","external_type":0},"PlatformRegister":{"reason":"","success":false},"Purchase":{"coins":0,"data":{"add_item_list":[],"coins_delta":0,"del_item_list":[],"gems_delta":0,"trans_id":0},"gems":0},"ReadCBTGiftsAnnouncement":{},"Register":{},"SearchFriend":{"infos":[]},"SearchFriendWithID":{},"ServerStatus":{"desc":"","enabled":0,"id":0}}')


GAME_PORT = 10010
MATCH_OK = {"success": True, "extendedInfo": "", "networkId": 1, "address": "127.0.0.1",
            "port": GAME_PORT, "domain": 0, "accessTokenString": "offline", "nodeId": 1,
            "usingRelay": False}


def match_reply(raw):
    try:
        req = json.loads(raw.decode("utf-8") or "{}")
    except Exception:
        req = {}
    rt = str(req.get("requestType") or req.get("type") or "")
    log("matchmaker body: " + str(req)[:300])
    if rt in ("CreateMatch", "JoinMatch"):
        body = dict(MATCH_OK)
    elif rt == "ListMatches":
        body = {"success": True, "extendedInfo": "", "matches": []}
    elif rt == "DropConnection":
        body = {"success": True, "extendedInfo": ""}
    else:
        body = {"success": False, "extendedInfo": "", "info": "unknown request " + rt}
    body["_type"] = rt
    return body

_log_lock = threading.Lock()


def log(line):
    try:
        with _log_lock, open(LOG_PATH, "a") as f:
            f.write(time.strftime("%H:%M:%S") + " " + line + "\n")
    except Exception:
        pass


log("module imported")


def reply_for(name):
    cls = REQ_TO_RES.get(name, name)
    body = dict(SCHEMA.get(cls, {}))
    body.update(OVERRIDES.get(name, {}))
    body.update(OVERRIDES.get(cls, {}))
    return body


class Handler(http.server.BaseHTTPRequestHandler):
    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length) if length else b""
        path = self.path.split("?")[0]
        name = path.strip("/").split("/")[-1]
        if path.endswith("/json/reply"):
            body = match_reply(raw_body)
            log("%s %s matchmaker type=%s" % (self.command, self.path, body.get("_type")))
            body.pop("_type", None)
            data = json.dumps(body).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if name == "versioninfo":
            data = VERSION.encode("utf-8")
            ctype = "text/plain"
            known = True
        else:
            body = reply_for(name)
            known = name in SCHEMA or name in REQ_TO_RES
            data = json.dumps(body).encode("utf-8")
            ctype = "application/json"
        log("%s %s known=%s" % (self.command, self.path, known))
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
    except Exception as e:
        log("localConfig failed: %r" % (e,))


def start(*args, **kwargs):
    log("start() called with %d args" % len(args))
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
