"""Minimal local server for 1.7.16 (generated reply table from the 1.7.16 dump).
HTTP on 8088 (game HTTP + matchmaker). The match connection is HTTP (HttpRequest) to
127.0.0.1:8088, so the notification points there; unknown paths are logged with known=False.
UDP 10020 lobby, UDP 10010 diagnostic listener (logs client datagrams).
"""
import http.server
import json
import os
import socket
import socketserver
import struct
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
        log("%s %s known=%s body=%s" % (self.command, self.path, known, raw_body[:120]))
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
MM_NOTIFY_DELAY = 6.0
MATCH_ADDR = "127.0.0.1:8088"  # the client's match connection is HTTP (HttpRequest), not UDP


def _send_later(sock, payload):
    try:
        _send_packet(sock, TCP_MATCHMAKING, 0, payload)
        log("matchmaking match sent, match server=" + MATCH_ADDR)
    except Exception as e:
        log("matchmaking send failed: %r" % (e,))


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
    """TCP lobby handshake: TCP packet = cmd(1) region(1) length(4, big-endian) data."""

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
                            "server_addr": MATCH_ADDR, "secret": "00", "match_id": 1,
                            "prepare_token": "offline"})}
                        payload = json.dumps(ntf).encode("utf-8")
                        threading.Timer(MM_NOTIFY_DELAY, _send_later, args=(sock, payload)).start()
                        log("matchmaking match scheduled in %.1fs to %s" % (MM_NOTIFY_DELAY, MATCH_ADDR))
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


# ---- UDP diagnostic listener (port 10010): logs client datagrams and checksum match ----

UDP_PORT = 10010
DIAG_LOG = "/sdcard/Download/srv1716_udp.log"
CRC_TABLE = [0, 9, 18, 27, 36, 45, 54, 63, 72, 65, 90, 83, 108, 101, 126, 119, 25, 16, 11, 2, 61, 52, 47, 38, 81, 88, 67, 74, 117, 124, 103, 110, 50, 59, 32, 41, 22, 31, 4, 13, 122, 115, 104, 97, 94, 87, 76, 69, 43, 34, 57, 48, 15, 6, 29, 20, 99, 106, 113, 120, 71, 78, 85, 92, 100, 109, 118, 127, 64, 73, 82, 91, 44, 37, 62, 55, 8, 1, 26, 19, 125, 116, 111, 102, 89, 80, 75, 66, 53, 60, 39, 46, 17, 24, 3, 10, 86, 95, 68, 77, 114, 123, 96, 105, 30, 23, 12, 5, 58, 51, 40, 33, 79, 70, 93, 84, 107, 98, 121, 112, 7, 14, 21, 28, 35, 42, 49, 56, 65, 72, 83, 90, 101, 108, 119, 126, 9, 0, 27, 18, 45, 36, 63, 54, 88, 81, 74, 67, 124, 117, 110, 103, 16, 25, 2, 11, 52, 61, 38, 47, 115, 122, 97, 104, 87, 94, 69, 76, 59, 50, 41, 32, 31, 22, 13, 4, 106, 99, 120, 113, 78, 71, 92, 85, 34, 43, 48, 57, 6, 15, 20, 29, 37, 44, 55, 62, 1, 8, 19, 26, 109, 100, 127, 118, 73, 64, 91, 82, 60, 53, 46, 39, 24, 17, 10, 3, 116, 125, 102, 111, 80, 89, 66, 75, 23, 30, 5, 12, 51, 58, 33, 40, 95, 86, 77, 68, 123, 114, 105, 96, 14, 7, 28, 21, 42, 35, 56, 49, 70, 79, 84, 93, 98, 107, 112, 121]


def _crc7(crc, v):
    return CRC_TABLE[((crc << 1) ^ v) & 0xFF]


def _crc_packet(send_opt, cmd, seq, order, flags, length, payload):
    c = _crc7(0, send_opt)
    c = _crc7(c, cmd & 0xFF); c = _crc7(c, (cmd >> 8) & 0xFF)
    c = _crc7(c, seq & 0xFF); c = _crc7(c, (seq >> 8) & 0xFF)
    c = _crc7(c, order & 0xFF); c = _crc7(c, (order >> 8) & 0xFF)
    c = _crc7(c, flags)
    c = _crc7(c, length & 0xFF); c = _crc7(c, (length >> 8) & 0xFF)
    for b in payload:
        c = _crc7(c, b)
    return c


def _dlog(line):
    try:
        with open(DIAG_LOG, "a") as f:
            f.write(time.strftime("%H:%M:%S") + " " + line + "\n")
    except Exception:
        pass


def _describe(data, addr):
    if len(data) < 5:
        return "short packet len=%d hex=%s" % (len(data), data.hex())
    msgkey, crc, send_opt = data[0], data[1], data[2]
    head = "from=%s len=%d msgkey=%d crc=%d sendopt=%d" % (addr, len(data), msgkey, crc, send_opt)
    if len(data) >= 12:
        cmd, seq, order = struct.unpack("<HHH", data[3:9])
        flags = data[9]
        length, = struct.unpack("<H", data[10:12])
        payload = data[12:12 + length]
        calc = _crc_packet(send_opt, cmd, seq, order, flags, length, payload)
        head += " cmd=%d seq=%d order=%d flags=%d plen=%d crc_ok=%s" % (
            cmd, seq, order, flags, length, calc == crc)
    return head + " hex=" + data[:48].hex()


def udp_loop():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", UDP_PORT))
    _dlog("udp listener on %d" % UDP_PORT)
    while True:
        try:
            data, addr = s.recvfrom(4096)
            _dlog(_describe(data, addr))
        except Exception as e:
            _dlog("udp error %r" % (e,))


def start_udp_diag():
    threading.Thread(target=udp_loop, daemon=True).start()


def start(*args, **kwargs):
    log("start() called with %d args" % len(args))
    write_local_config()
    try:
        srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler)
        srv.allow_reuse_address = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        lobby = LobbyServer(("127.0.0.1", LOBBY_PORT), LobbyHandler)
        threading.Thread(target=lobby.serve_forever, daemon=True).start()
        start_udp_diag()
        log("server started on %d, lobby on %d, udp diag on %d" % (PORT, LOBBY_PORT, UDP_PORT))
        return True
    except Exception as e:
        log("start failed: %r" % (e,))
        return False
