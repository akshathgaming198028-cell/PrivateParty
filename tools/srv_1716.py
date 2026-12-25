"""Minimal local server for 1.7.16 (generated reply table from the 1.7.16 dump).

HTTP on 127.0.0.1:8088: schema-driven replies, UNet matchmaker POST /json/reply.
Login reply carries notification_channel = 127.0.0.1:10020 (lobby address the client parses).
TCP lobby on 127.0.0.1:10020: packet = cmd(1) region(1) length(4, big-endian) data.
  TCP_INIT (1): confirmed with {}. TCP_HEARTBEAT (2): answered with {}.
  TCP_MATCHMAKING (3): START {"cmd":1} -> success notification (cmd 5) to 127.0.0.1:10010.
  TCP_GROUP (5): CREATE {"cmd":1} -> success group info with the local player as member.
  Other group and matchmaking sub-commands are logged, not answered yet.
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
  "notification_channel": "127.0.0.1:%d" % 10020,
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


LOBBY_PORT = 10020
TCP_INIT = 1
TCP_HEARTBEAT = 2
TCP_MATCHMAKING = 3
TCP_GROUP = 5
GROUP_CREATE = 1
GROUP_ID = 1
SELF_MEMBER = {"account_id": 1, "nickname": "Player", "region": "", "join_time": 0,
               "level": 1, "avatar_id": 0, "skin_color": 0, "clothes": [], "ready": False}
MM_START = 1
MM_MATCHSUSS_NTF = 5
GAME_ADDR = "127.0.0.1:10010"


def _recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def _send_packet(sock, cmd, region, data):
    import struct as _st
    sock.sendall(bytes([cmd & 0xFF, region & 0xFF]) + _st.pack(">i", len(data)) + data)


class LobbyHandler(socketserver.BaseRequestHandler):
    """TCP lobby: packet = cmd(1) region(1) length(4, big-endian) data."""

    def handle(self):
        import struct as _st
        sock = self.request
        log("lobby connected from %s" % (self.client_address,))
        try:
            while True:
                head = _recv_exact(sock, 6)
                if head is None:
                    break
                cmd, region = head[0], head[1]
                length, = _st.unpack(">i", head[2:6])
                data = _recv_exact(sock, length) if length > 0 else b""
                if data is None:
                    break
                log("lobby packet cmd=%d region=%d len=%d" % (cmd, region, length))
                if cmd == TCP_INIT:
                    _send_packet(sock, TCP_INIT, 0, b"{}")
                    log("lobby init confirmed")
                elif cmd == TCP_HEARTBEAT:
                    _send_packet(sock, TCP_HEARTBEAT, 0, b"{}")
                elif cmd == TCP_MATCHMAKING:
                    text = data.decode("utf-8", "replace")
                    log("matchmaking request: " + text[:200])
                    try:
                        req = json.loads(text)
                    except Exception:
                        req = {}
                    if int(req.get("cmd", -1)) == MM_START:
                        ntf = {"ret": 0, "cmd": MM_MATCHSUSS_NTF, "data": json.dumps({
                            "server_addr": GAME_ADDR, "secret": "00", "match_id": 1,
                            "prepare_token": "offline"})}
                        _send_packet(sock, TCP_MATCHMAKING, 0, json.dumps(ntf).encode("utf-8"))
                        log("matchmaking match sent to " + GAME_ADDR)
                elif cmd == TCP_GROUP:
                    text = data.decode("utf-8", "replace")
                    log("group request: " + text[:200])
                    try:
                        req = json.loads(text)
                    except Exception:
                        req = {}
                    if int(req.get("cmd", -1)) == GROUP_CREATE:
                        info = {"group_id": GROUP_ID, "region": "", "members": [SELF_MEMBER],
                                "group_mode": 0, "auto_group": False}
                        ntf = {"ret": 0, "cmd": GROUP_CREATE, "data": json.dumps(info)}
                        _send_packet(sock, TCP_GROUP, 0, json.dumps(ntf).encode("utf-8"))
                        log("group created, reply sent")
                # other user commands not answered yet
        except Exception as e:
            log("lobby error: %r" % (e,))
        log("lobby closed")


class LobbyServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start(*args, **kwargs):
    log("start() called with %d args" % len(args))
    write_local_config()
    try:
        srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler)
        srv.allow_reuse_address = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        lobby = LobbyServer(("127.0.0.1", LOBBY_PORT), LobbyHandler)
        threading.Thread(target=lobby.serve_forever, daemon=True).start()
        log("server started on %d, lobby on %d" % (PORT, LOBBY_PORT))
        return True
    except Exception as e:
        log("start failed: %r" % (e,))
        return False
