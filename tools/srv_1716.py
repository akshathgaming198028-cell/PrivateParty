"""Minimal local server for 1.7.16 (generated reply table from the 1.7.16 dump).
UDP 10010: diagnostic listener (logs client datagrams with the checksum check, Alpha header layout).
Serves the OBB's own file list at .../fileinfo and version at .../versioninfo (update check input).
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

# The OBB's own file list (assets/android/fileinfo). The client compares its remote list with this,
# and the update gate only opens when they differ.
FILEINFO = 'gameassetbundles,cb/dLMH2lHjAtIIX4vkgAoAeyEA=,11965,0\nmain/gameentry,DZlCrLRuzwyuNzUZrh+p0QxJCcI=,2018,0\nlocalization/loc,ZPAGcUDeH3AXuMy20SeZJ8ypBUs=,59485,0\ningame/avatarmanager,Tjb+QEzOiGwy+DBpxlLrVBZRphA=,1915,0\nconfig/attachmenttable,E7HCbFyzDmivqvsRvungF5wBQEQ=,3253,0\nconfig/avatar,wT7/bNn6TlDY/wO1p3C6h+3AkmI=,1821,0\nconfig/avatartable,g2DHoTTWitFZRRtarLygDdzjuXM=,2825,0\nconfig/avatarwardrobetable,IQ2cegQr3MwVbGbE9C6JJOII0Xc=,1535,0\nconfig/billboardlocalization,OC7e+w6rcefnFv5nAUIBcT+MsTc=,1065,0\nconfig/clothes,IaEaQ2he9TcZVu9v81Tbl+89RoE=,17784,0\nconfig/consumabletable,pWC5lynLast6aRrCMVVkubp9at8=,1078,0\nconfig/equipmenttable,w5sq1iuBPcn3i9DZQxyzqkgI3tY=,1198,0\nconfig/gamevar,dpsE+QWUskBlUU1MKdhgNWEbWSQ=,3159,0\nconfig/item,MEngqE5nudyG39ZFtzH/NZGapQg=,24723,0\nconfig/itemtable,3rROAt0hxnXUKinJ0VzHToUAmWI=,8808,0\nconfig/levelexp,8GqVjoAIx4DR2dk9Yd2iERkGMJE=,1811,0\nconfig/profilemapthreshold,KtFf6aS3uPyj/wSydF2zlM5Cy90=,1002,0\nconfig/regionsettings,N16ySTwZ3KOZvXSyo0+NH7n0g1Y=,1033,0\nconfig/resconf,arnnoDUZ7NC4D/KNViydy2KneqU=,7532,0\nconfig/serversettings,E3SlEURD6ae2oNGqsCfQ9KNf4T4=,1259,0\nconfig/vehicletable,XrG2+a3FH83OszO1EWpOc0G9Fic=,1200,0\nconfig/weapontable,6cY4sz+sWw887YWoJgQsxp/e4xQ=,4525,0\nconfig/zh-tw/dirtydata,/iI6XkJYeXWnKysLMzf2MKRYVAo=,14889,0\nconfig/zh-tw/firstnamedata,8nAG9FuypODP5PGsgDgniJ6ghTo=,13970,0\nconfig/zh-tw/lastnamedata,/ZTHybrvFlFWNguOiXxoy+jl3XI=,10215,0\nconfig/zh-cn/dirtydata,D/Y3tcgDKr/ugX3YWexsdP1dxdw=,12763,0\nconfig/zh-cn/firstnamedata,DGqASXjoDJL359Nrm2HUyM4Oq4c=,4932,0\nconfig/zh-cn/lastnamedata,esBf6hoS6PVo5LhJxQ63WvuYKxU=,929,0\nconfig/vn/dirtydata,zHrGfj+sPhPF1nbUxD3NhKQFyo0=,72092,0\nconfig/vn/firstnamedata,Ry5rqya7YGDptIjL4+GURUIo9rY=,4929,0\nconfig/vn/lastnamedata,ZmVNTZWpxmzopHbRwohy55TLQYM=,925,0\nconfig/tr/dirtydata,OLcuuLTqowpBsmdrPG0MyW//S4E=,12761,0\nconfig/tr/firstnamedata,Y8p4p9I+B8psUaqnAZjbSxFgEbc=,4920,0\nconfig/tr/lastnamedata,Pqtd18npyz9GlV7UJLYembJOTsE=,915,0\nconfig/th/dirtydata,JwS586vJoTbsc0uGtZvm3JaxwKU=,12854,0\nconfig/th/firstnamedata,XCzACe/I+dFhdXSF4m8WbIrr8t8=,4929,0\nconfig/th/lastnamedata,Gaz448fFXyDvkrSvq6smPYhgL8E=,916,0\nconfig/ru/dirtydata,evhNVWXAJerFOkwV0Go8+UVw+iI=,1369,0\nconfig/ru/firstnamedata,hOIprqeK5OsXpObDtuUPHT4bQ2Y=,4923,0\nconfig/ru/lastnamedata,is03h9CPMEY8E3+1QDvOrImy6HU=,927,0\nconfig/pt-br/dirtydata,7ZRiEyBP3YlM793vU59A3mrsah0=,5264,0\nconfig/pt-br/firstnamedata,GDpl5SIiMTSxAxlo6zDhkcJbCMc=,4932,0\nconfig/pt-br/lastnamedata,mC2v+Y5OBQ/y64AG4CFr9bwcuUo=,921,0\nconfig/ko/dirtydata,4aImpJ2RtHd5Q4SQJ0yScfn7IWw=,12761,0\nconfig/ko/firstnamedata,ciY3F7FnOvD4DZBYwVlnOMfg3FM=,4920,0\nconfig/ko/lastnamedata,VRGceLFfHbmDQqFI6zOUPhPNj0c=,919,0\nconfig/ind/dirtydata,Cnt5sLJRszZMrZn9nnuQEDBAELA=,3535,0\nconfig/ind/firstnamedata,r2vZKmtqvaIbF5eigYuRD20qH5c=,4931,0\nconfig/ind/lastnamedata,uXLNR+63DHZe24qh7v4MNUeHtXA=,915,0\nconfig/fr/dirtydata,qjAI8HGZ0pNeSYeVh7U5jC6ZcmY=,12750,0\nconfig/fr/firstnamedata,NuiWKMrlytAHmNTcwDYkXAxBJdk=,4918,0\nconfig/fr/lastnamedata,QS42GBHVHLmDapfBew1my2meDfE=,925,0\nconfig/es/dirtydata,XLtNhSYN9JNp+CRhgMsNveagyeU=,12463,0\nconfig/es/firstnamedata,rAFS6eztEkC05wHvFaH13qu4t6I=,4931,0\nconfig/es/lastnamedata,k3OLW5yNTBheRqwHy8o33qziHaY=,927,0\nconfig/en/dirtydata,miEn4jT6RhABUvLt1qVOaZbyZjE=,12750,0\nconfig/en/firstnamedata,wqKkuUMInaIs8b2lcDLhiNJen1o=,4929,0\nconfig/en/lastnamedata,/0QicwUpU9yfZOE2WW8CTRIwFzc=,916,0\nconfig/de/dirtydata,VEH/bAzkkKEr+35PBQrOeTbjb7E=,12751,0\nconfig/de/firstnamedata,CmN0zEM7+WuntpbktLhBMrOMvn8=,4920,0\nconfig/de/lastnamedata,ATEmnqsTJBTuEA/rVLJH1t2VbhY=,915,0\navatar/assetindexer,L1bZROLbqItexK/dKT98hT5UK+Q=,385737,0\navatar/umadynamiccharacteravatar,m6wcO672HluBhvRJwloEQDlxmgM=,21884,0\navatar/uma_dcs,cqD5z4Y9h0kLJTMmFVoVdg6J1ew=,14471,0\nassets/arts/avatarassets/male04/racebase,WEhO1Q6IYTxPqKCpO1v5HDLqYag=,495408,0\nassets/arts/avatarassets/male04/wardrobe_faces,XKnQDWYT1iwY+sinDpBFB62jHVM=,433338,0\nassets/arts/avatarassets/male04/wardrobe_hair,U9Tl/TYmg8o6lziODvOV6ZrIFTM=,96433,0\nassets/arts/avatarassets/male04/wardrobe_ingame_backpack,NUeAuK6Jepsjcaos24dDcqbiIuM=,144936,0\nassets/arts/avatarassets/male04/wardrobe_ingame_helmet,3u7U8rXbFnLtIT30gFTgNM5Hzqo=,247100,0\nassets/arts/avatarassets/male04/wardrobe_ingame_legpack,Mf8vM/sc1zjENxd73R0bG2pi9IQ=,79781,0\nassets/arts/avatarassets/male04/wardrobe_ingame_parachute,QaEKYR4AIAmMaYYcltFrvIqSmfk=,91836,0\nassets/arts/avatarassets/male04/wardrobe_ingame_vest,RJ0d0H1MleYRpcdnEBr/UjiMvds=,188234,0\nassets/arts/avatarassets/male04/wardrobe_pants,oO01NkPDjsnESopu7IPegZMCJIw=,876855,0\nassets/arts/avatarassets/male04/wardrobe_shirt,o8O3xObbtdcC/KrUs+eByRPhVkE=,1021544,0\nassets/arts/avatarassets/male04/wardrobe_shoes,yAAVRAIIWssNkv1fTgu6zd++o/4=,563834,0\nassets/arts/avatarassets/male04/wardrobe_shorts,hNhy9L4nidSESFjiuW2SnoHzIl0=,62182,0\nassets/arts/avatarassets/male04/wardrobe_vest,1P08l3HwT+02S/L+b5mOcZ0w1+0=,1358,0\nassets/arts/avatarassets/humanshared/wardrobe_pants,FSE/vvwJyY9No9BHbgWADEN8hEE=,242527,0\nassets/arts/avatarassets/humanshared/wardrobe_shirts,gx0TXHXYlht1j8mA0jqxbGzRCxg=,206572,0\nassets/arts/avatarassets/humanshared/wardrobe_shoes,HysbMRNYgFOsE5hXtNRSBjDHX4g=,123001,0\nassets/arts/avatarassets/female01/racebase,E74hv93oWpx/9lGGHTPiUwktXaM=,638953,0\nassets/arts/avatarassets/female01/wardrobe_faces,+uWavjhRtFF/20G0hGioxN+TLVo=,660297,0\nassets/arts/avatarassets/female01/wardrobe_hair,An+0a2TSDij8xRbWYtVQ5bhx3sk=,154306,0\nassets/arts/avatarassets/female01/wardrobe_ingame_backpack,QSsP7ivSXRkkK+du4xeZH1OwHrw=,146693,0\nassets/arts/avatarassets/female01/wardrobe_ingame_helmet,S5yNxeP0VZQfhQIFDSLHLSBWKds=,244771,0\nassets/arts/avatarassets/female01/wardrobe_ingame_legpack,AnohNIUvvWUglCA+6jcc1d319Ac=,79817,0\nassets/arts/avatarassets/female01/wardrobe_ingame_parachute,o+RaPGv/axXdG+TcWdvdm05XDSE=,91613,0\nassets/arts/avatarassets/female01/wardrobe_ingame_vest,P+x2ZXy4Zp3RiitRSvjO8RPaTz8=,188629,0\nassets/arts/avatarassets/female01/wardrobe_pants,6rDYuKbQd7ylDWMBmD+2gd4FyZ8=,871943,0\nassets/arts/avatarassets/female01/wardrobe_shirts,76Xl+duU0RxzLBog0+ObpR7eX+0=,933555,0\nassets/arts/avatarassets/female01/wardrobe_shoes,eHbk7s1GQicoukmEF+epdtXRZ50=,521141,0\n'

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
        elif name == "fileinfo":
            data = FILEINFO.encode("utf-8")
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
MM_NOTIFY_DELAY = 6.0
GAME_ADDR = "127.0.0.1:10010"
MATCH_ADDR = "127.0.0.1:8088"  # client's match connection is HTTP (HttpRequest), not UDP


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
                        log("matchmaking match scheduled in %.1fs to %s" % (MM_NOTIFY_DELAY, GAME_ADDR))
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


# ---- UDP diagnostic listener (port 10010): logs client datagrams with the checksum check ----

UDP_PORT = 10010
DIAG_LOG = "/sdcard/Download/srv1716_udp.log"
CRC_TABLE = [0, 9, 18, 27, 36, 45, 54, 63, 72, 65, 90, 83, 108, 101, 126, 119, 25, 16, 11, 2, 61, 52, 47, 38, 81, 88, 67, 74, 117, 124, 103, 110, 50, 59, 32, 41, 22, 31, 4, 13, 122, 115, 104, 97, 94, 87, 76, 69, 43, 34, 57, 48, 15, 6, 29, 20, 99, 106, 113, 120, 71, 78, 85, 92, 100, 109, 118, 127, 64, 73, 82, 91, 44, 37, 62, 55, 8, 1, 26, 19, 125, 116, 111, 102, 89, 80, 75, 66, 53, 60, 39, 46, 17, 24, 3, 10, 86, 95, 68, 77, 114, 123, 96, 105, 30, 23, 12, 5, 58, 51, 40, 33, 79, 70, 93, 84, 107, 98, 121, 112, 7, 14, 21, 28, 35, 42, 49, 56, 65, 72, 83, 90, 101, 108, 119, 126, 9, 0, 27, 18, 45, 36, 63, 54, 88, 81, 74, 67, 124, 117, 110, 103, 16, 25, 2, 11, 52, 61, 38, 47, 115, 122, 97, 104, 87, 94, 69, 76, 59, 50, 41, 32, 31, 22, 13, 4, 106, 99, 120, 113, 78, 71, 92, 85, 34, 43, 48, 57, 6, 15, 20, 29, 37, 44, 55, 62, 1, 8, 19, 26, 109, 100, 127, 118, 73, 64, 91, 82, 60, 53, 46, 39, 24, 17, 10, 3, 116, 125, 102, 111, 80, 89, 66, 75, 23, 30, 5, 12, 51, 58, 33, 40, 95, 86, 77, 68, 123, 114, 105, 96, 14, 7, 28, 21, 42, 35, 56, 49, 70, 79, 84, 93, 98, 107, 112, 121]


def _crc_fold(buf):
    """Alpha's CRC7: fold the table over every byte after the checksum byte (sendopt .. body)."""
    c = 0
    for b in buf:
        c = CRC_TABLE[((c << 1) ^ b) & 0xFF]
    return c


def _dlog(line):
    try:
        with open(DIAG_LOG, "a") as f:
            f.write(time.strftime("%H:%M:%S") + " " + line + "\n")
    except Exception:
        pass


def _describe(data, addr):
    """Packet: key(108) crc sendopt seq(u16) order(u16) cmd(u16) len(u16) body (all little-endian)."""
    if len(data) < 11:
        return "short packet len=%d hex=%s" % (len(data), data.hex())
    key, crc, send_opt = data[0], data[1], data[2]
    seq, order, cmd, ln = struct.unpack("<HHHH", data[3:11])
    ok = _crc_fold(data[2:11 + ln]) == crc
    return "from=%s len=%d key=%d sendopt=%d seq=%d order=%d cmd=%d plen=%d crc_ok=%s hex=%s" % (
        addr, len(data), key, send_opt, seq, order, cmd, ln, ok, data[:48].hex())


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
