"""Logging HTTP server for the alpha client (127.0.0.1:8088).

Every request is written to /sdcard/Download/srv_capture.log with its headers and body,
and the body is saved as a separate file so the exact bytes can be read later.
/Login returns an HTTP_LoginRes-shaped reply. TCP 9006 and UDP 9012 are logged (hex) so the lobby and match traffic can be read.
"""
import datetime
import http.server
import json
import os
import socketserver
import struct
import threading
import time

DATA = None
_count = [0]
MATCH_PORT = 10010
LOG_NAME = 'srv_capture.log'


DEBUG_FLAG = '/sdcard/Download/infernuzz_debug.txt'   # create this file to turn debug logs on


def _write(path, mode, data):
    """Debug output only (logs and dumps). Off unless DEBUG_FLAG exists."""
    if not os.path.exists(DEBUG_FLAG):
        return False
    try:
        with open(path, mode) as f:
            f.write(data)
        return True
    except Exception:
        return False


BIN_DIR = '/sdcard/Download/ppbins'   # debug bins go in their own folder so Downloads stays clean
ANSWER_1001 = True                    # v4 lock-up came from a reply without the Size field; fixed in v6


def _save_bin(name, data):
    if not os.path.exists(DEBUG_FLAG):
        return False
    for base in (BIN_DIR, DATA or '/data/local/tmp'):
        try:
            os.makedirs(base, exist_ok=True)
        except Exception:
            pass
        if _write(os.path.join(base, name), 'wb', data):
            return True
    return False


def _log(msg):
    line = (datetime.datetime.now().isoformat() + ' ' + msg + '\n').encode('utf-8', 'replace')
    for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
        if _write(os.path.join(base, LOG_NAME), 'ab', line):
            return


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def _handle(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else b''
        _count[0] += 1
        idx = _count[0]
        _log('#%d %s %s headers=%s body_len=%d' % (idx, self.command, self.path, dict(self.headers), len(body)))
        for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
            if _write(os.path.join(base, 'alpha_req_%03d.bin' % idx), 'wb', body):
                break
        out = _reply_body(self.path, body)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = _handle
    do_POST = _handle

    def log_message(self, *args):
        pass


GUEST_UID = 1000000001
GUEST_OPEN_ID = '1000000001'
SDK_EXPIRY = 1893456000  # 2030-01-01, int32 safe

LOGIN_REPLY = {
    'account_id': 10000001,
    'account_type': 0,
    'nickname': 'Player',
    'create_at': 1733000000,
    'level': 1,
    'exp': 0,
    'last_logout_at': 0,
    'coins': 1000,
    'gems': 100,
    'notification_channel': '',
    'token': 'alpha-local-token',
    'ttl': 86400,
    'avatar_id': 12001,
    'skin_color': 0,
    'clothes': [20301, 20401, 20501],
}


# Ids from the game's own Avatar and Clothes tables. 11001 is the female character.
AVATAR_IDS = [11001, 12001, 12002]
CLOTHES_IDS = list(range(20301, 20313)) + list(range(20401, 20413)) + list(range(20501, 20510))


def _wardrobe_path():
    return os.path.join(DATA or '/data/local/tmp', 'wardrobe.json')


def _selected():
    """The saved avatar, skin colour and clothes, else the game's defaults."""
    import json
    sel = {k: LOGIN_REPLY[k] for k in ('avatar_id', 'skin_color', 'clothes')}
    try:
        with open(_wardrobe_path()) as f:
            sel.update({k: v for k, v in json.load(f).items() if k in sel})
    except Exception:
        pass
    return sel


def _save_selection(body):
    """Keep whichever of avatar_id / skin_color / clothes the client sent."""
    import json
    try:
        req = json.loads(body.decode('utf-8'))
        if isinstance(req.get('data'), str):
            req = json.loads(req['data'])
        sel = _selected()
        if 'avatar_id' in req and int(req['avatar_id']) in AVATAR_IDS:
            sel['avatar_id'] = int(req['avatar_id'])
        if 'skin_color' in req:
            sel['skin_color'] = int(req['skin_color'])
        if isinstance(req.get('clothes'), list):
            sel['clothes'] = [int(c) for c in req['clothes'] if int(c) in CLOTHES_IDS]
        with open(_wardrobe_path(), 'w') as f:
            json.dump(sel, f)
    except Exception as e:
        _log('wardrobe save failed: %r' % (e,))


def _backpack_body():
    import json
    obj = {'wallet': {'coins': LOGIN_REPLY['coins'], 'gems': LOGIN_REPLY['gems']},
           'selected_items': _selected(),
           'items': [{'id': i, 'cnt': 1, 'expire_time': 0} for i in AVATAR_IDS + CLOTHES_IDS]}
    return json.dumps(dict(obj, code=0, msg='ok', data=obj)).encode('utf-8')


NAME_FILE = '/sdcard/Download/infernuzz_name.txt'
DEFAULT_NAME = 'Infernuzz'


def _player_name():
    """Preferred name: first line of Download/infernuzz_name.txt (max 12 characters), else the default."""
    try:
        with open(NAME_FILE, encoding='utf-8-sig') as f:
            name = f.readline().strip()[:12].strip()
        return name or DEFAULT_NAME
    except Exception:
        return DEFAULT_NAME


def _reply_body(path, body=b''):
    import json
    low = path.lower()
    if 'backpack' in low:
        return _backpack_body()
    if 'chooseclothes' in low or 'chooseavatar' in low or 'choose_clothes' in low or 'choose_avatar' in low:
        _save_selection(body)
    if path.startswith('/Login'):
        return _login_body(path)
    # Garena SDK endpoints (reached when SDKConstants.getRootUrl points here).
    # Types follow the SDK's own parsing: uid = getLong, expiry_time = getInt (or optInt),
    # strings = getString, and no top-level 'error' key on success.
    if path.startswith('/oauth/guest/register'):
        return json.dumps({'uid': GUEST_UID}).encode('utf-8')
    if path.startswith('/oauth/guest/token/grant'):
        return json.dumps({'open_id': GUEST_OPEN_ID, 'access_token': 'alpha-guest-access',
                           'refresh_token': 'alpha-guest-refresh', 'expiry_time': SDK_EXPIRY}).encode('utf-8')
    if path.startswith('/oauth/token/inspect'):
        return json.dumps({'platform': 1, 'open_id': GUEST_OPEN_ID, 'expiry_time': SDK_EXPIRY}).encode('utf-8')
    if path.startswith('/Announcement'):
        ann = [{'id': 1, 'title': 'Infernuzz Alpha', 'brief': 'Welcome to Infernuzz Alpha Offline',
                'desc': 'Welcome to Infernuzz Alpha Offline'}]
        return json.dumps({'code': 0, 'msg': 'ok', 'announcements': ann, 'data': {'announcements': ann}}).encode('utf-8')
    return json.dumps({'code': 0, 'msg': 'ok'}).encode('utf-8')


def _login_body(path):
    """Reply for HTTP_LoginRes. Top-level fields plus code/data, in case the client reads either."""
    import json
    obj = dict(LOGIN_REPLY)
    obj.update(_selected())
    obj['nickname'] = _player_name()
    out = dict(obj)
    out['code'] = 0
    out['msg'] = 'ok'
    out['data'] = obj
    return json.dumps(out).encode('utf-8')


class TcpCapture(socketserver.BaseRequestHandler):
    """Lobby TCP. Frame = cmd(1 byte) + length(4 bytes, big-endian) + data.

    cmd 1 = TCP_INIT: the client sends its token; the server confirms with an empty cmd 1.
    cmd 2 = TCP_HEARTBEAT: echoed back as an empty cmd 2.
    Every frame is logged with its bytes so the next message can be read.
    """

    def handle(self):
        _log('TCP connect from %s' % (self.client_address,))
        buf = b''
        while True:
            try:
                data = self.request.recv(4096)
            except Exception:
                break
            if not data:
                break
            buf += data
            while len(buf) >= 5:
                cmd = buf[0]
                ln = int.from_bytes(buf[1:5], 'big')
                if len(buf) < 5 + ln:
                    break
                body = buf[5:5 + ln]
                buf = buf[5 + ln:]
                _count[0] += 1
                _log('TCP #%d cmd=%d len=%d body_hex=%s' % (_count[0], cmd, ln, body[:256].hex()))
                for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
                    if _write(os.path.join(base, 'alpha_tcp_cmd%d_%03d.bin' % (cmd, _count[0])), 'wb', body):
                        break
                if cmd == 3:
                    self._matchmaking(body)
                elif cmd in (1, 2):
                    try:
                        self.request.sendall(bytes([cmd]) + (0).to_bytes(4, 'big'))
                        _log('TCP replied cmd=%d (empty)' % cmd)
                    except Exception as e:
                        _log('TCP send failed: %r' % (e,))

    def _matchmaking(self, body):
        """cmd 3 = MatchMaking. Body is JSON {"cmd":N,"data":"<json>"}.
        N=1 start (data {"game_mode":..}) -> answer with a match found
        pointing at the local match server; N=2 cancel -> nothing."""
        try:
            req = json.loads(body.decode('utf-8', 'replace'))
            inner = int(req.get('cmd', 0))
        except Exception as e:
            _log('matchmaking parse failed: %r' % (e,))
            return
        if inner != 1:
            _log('matchmaking cmd=%d (no reply)' % inner)
            return
        # The client handler (OnMsgMatchMaking) takes TCP_MatchMakingRes directly,
        # so the body is that object, not a cmd/data envelope.
        res = {
            'server_addr': '127.0.0.1:%d' % MATCH_PORT,
            'secret': 'alpha-match-secret',
            'match_id': 1,
        }
        time.sleep(4)  # short fake search so the countdown reads like the original
        payload = json.dumps(res).encode('utf-8')
        try:
            self.request.sendall(bytes([3]) + len(payload).to_bytes(4, 'big') + payload)
            _log('matchmaking reply sent: %s' % json.dumps(res))
        except Exception as e:
            _log('matchmaking send failed: %r' % (e,))


class MatchCapture(socketserver.BaseRequestHandler):
    """Match server (game traffic). Logs every chunk; no reply yet."""

    def handle(self):
        _log('MATCH connect from %s' % (self.client_address,))
        n = 0
        while True:
            try:
                data = self.request.recv(4096)
            except Exception:
                break
            if not data:
                break
            n += 1
            _count[0] += 1
            _log('MATCH #%d %d bytes hex=%s' % (n, len(data), data[:512].hex()))
            for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
                if _write(os.path.join(base, 'alpha_match_%03d.bin' % _count[0]), 'wb', data):
                    break


# CRC-7 table as stored in the game (crc7tab in global-metadata at 0x2d0b00).
CRC7_TAB = (
    b'\x00\t\x12\x1b$-6?HAZSle~w'
    b'\x19\x10\x0b\x02=4/&QXCJu|gn'
    b'2; )\x16\x1f\x04\rzsha^WLE'
    b'+"90\x0f\x06\x1d\x14cjqxGNU\\'
    b'dmv\x7f@IR[,%>7\x08\x01\x1a\x13'
    b"}tofYPKB5<'.\x11\x18\x03\n"
    b'V_DMr{`i\x1e\x17\x0c\x05:3(!'
    b'OF]Tkbyp\x07\x0e\x15\x1c#*18'
    b'AHSZelw~\t\x00\x1b\x12-$?6'
    b'XQJC|ung\x10\x19\x02\x0b4=&/'
    b'szahW^EL;2) \x1f\x16\r\x04'
    b'jcxqNG\\U"+09\x06\x0f\x14\x1d'
    b'%,7>\x01\x08\x13\x1amd\x7fvI@[R'
    b"<5.'\x18\x11\n\x03t}foPYBK"
    b'\x17\x1e\x05\x0c3:!(_VMD{ri`'
    b'\x0e\x07\x1c\x15*#81FOT]bkpy'
)
CRC7_TAB = bytes(CRC7_TAB)


def crc7(buf):
    """Client UDPChecksum: c = tab[(c << 1) ^ b], result masked to 7 bits, init 0.
    Covers header bytes 2..10 (send option onward) and the payload; the CRC byte itself is excluded."""
    c = 0
    for b in buf:
        c = CRC7_TAB[((c << 1) ^ b) & 0xFF]
    return c & 0x7F


_udp_seq = [0]


def _send_udp(sock, addr, sendopt, cmd, body, seq=None, order=0):
    """Build a match UDP packet: key(108) crc7 sendopt seq order cmd len body."""
    if seq is None:
        seq = _udp_seq[0]
        _udp_seq[0] = (_udp_seq[0] + 1) & 0xFFFF
    rest = bytes([sendopt]) + seq.to_bytes(2, 'little') + order.to_bytes(2, 'little') \
        + cmd.to_bytes(2, 'little') + len(body).to_bytes(2, 'little') + body
    sock.sendto(bytes([108, crc7(rest)]) + rest, addr)


def _ustr(s):
    raw = s.encode('utf-8')
    return struct.pack('<I', len(raw)) + raw


WAIT_MS = 40000          # warehouse countdown before the match starts
MATCH_SECRET = 'alpha-match-secret'
_battle = {'sent': False}
_join = {'t': None}   # monotonic time of the last join, for the countdown
_last_state = {'raw': None}  # our own player state (36 bytes) from the client's last 1001
_bins = [0]           # how many debug .bin files were written


def _send_battle_start(sock, addr):
    """BattleStart_Res (111): Size u16, Key str, RoomID u64, BattleID u64. Sent once when the countdown ends."""
    if _battle['sent']:
        return
    _battle['sent'] = True
    # Use the Key the client sent in its join (its own copy of the match key), not our matchmaking secret.
    key = struct.pack('<I', len(_battle.get('key', b''))) + _battle.get('key', b'') if _battle.get('key') else _ustr(MATCH_SECRET)
    body = key + struct.pack('<QQ', 1, 1)
    # Client accepts a reliable packet only at its next order number. The HELLO reply used 0 and the
    # post-join messages (also 0) are dropped by the client, so BattleStart is order 1.
    _send_udp(sock, addr, 2, 110, struct.pack('<H', len(body) + 2) + body, order=1)
    _log('MATCH UDP sent BattleStart (110, order 1) to %s' % (addr,))


def _battle_timer(gen):
    if _battle.get('gen') == gen and _battle.get('sock') is not None:
        _send_battle_start(_battle['sock'], _battle['addr'])


def _post_join(sock, addr, payload):
    """Messages the 1.0.4 client waits for after JoinMatch_Res (layouts from the decompiled C#):
    PlayerJoin_Res 101, SyncSceneInfo_Res 117, BindPRI 119, PRI data 500, VarSyncGRI 501,
    JoinMatchFinished 131, then BattleStart 111 when the countdown ends.
    Sent reliable (sendopt 2). Structs with a Size field carry their own total length."""
    uid = struct.unpack_from('<Q', payload, 2)[0]
    n = struct.unpack_from('<I', payload, 18)[0]
    nick = payload[22:22 + n].decode('utf-8', 'replace') or 'Player'
    # Join Key string follows the nickname (u32 length + bytes); keep it for BattleStart.
    kofs = 22 + n
    kn = struct.unpack_from('<I', payload, kofs)[0]
    _battle['key'] = bytes(payload[kofs + 4:kofs + 4 + kn])
    _log('MATCH join key=%r' % (_battle['key'],))
    pid = 0x01010001  # team 1, slot 1 (same as the Smoky reference)
    rep_id = 1
    _battle['sent'] = False
    _join['t'] = time.monotonic()

    # PMatchPlayerInfo: Size, UserID u64, PlayerID u32, NickName, Position (3x i32), Rotation (3x i16),
    # IsBot u8, PhysXState u8, PhysXPose u8, Equipments (i32 count)
    inner = struct.pack('<QI', uid, pid) + _ustr(nick)
    inner += struct.pack('<iii', 0, 0, 0) + struct.pack('<hhh', 0, 0, 0)
    inner += struct.pack('<BBB', 0, 0, 0) + struct.pack('<i', 0)
    player = struct.pack('<H', len(inner) + 2) + inner

    # PAvatarData: Size u16, AvatarID u32, SkinColor u32, Cloth (i32 count, 0 items)
    avatar = struct.pack('<HIIi', 14, 102000004, 1, 0)

    # PlayerJoin_Res: Size, Player, TickCount u32, AvatarData
    pj_inner = player + struct.pack('<I', 0) + avatar
    _send_udp(sock, addr, 2, 101, struct.pack('<H', len(pj_inner) + 2) + pj_inner)
    _log('MATCH UDP sent PlayerJoin (101) uid=%d nick=%s' % (uid, nick))

    # SyncSceneInfo_Res: Size, PickupDataList (i32 0), SpawnObjectDataList (i32 0)
    _send_udp(sock, addr, 2, 117, struct.pack('<Hii', 10, 0, 0))

    # BindPRI_Res: Size, PRIBindInfoList (i32 count), each PPRIBindInfo = Size u16, RepID u32, EntityType u8, EntityGameID u32
    bind = struct.pack('<H', 11) + struct.pack('<IBI', rep_id, 1, pid)  # EntityType 1 = player
    _send_udp(sock, addr, 2, 119, struct.pack('<Hi', 2 + 4 + len(bind), 1) + bind)

    # PRI data (500): RepEntityID u32, then replication pool (u16 byte length; each entry = type u8, id u8, value).
    # Player vars from Smoky's verified list: 0 CUR_HP u16 = 200, 1 MAX_HP u16 = 200, 6 CUR_EP u8 = 100, 7 MAX_EP u8 = 100, 8 STATUS u8 = 0, 10 KILL_COUNT u8 = 0
    entries = [(0, 3, 200), (1, 3, 200), (6, 1, 100), (7, 1, 100), (8, 1, 0), (10, 1, 0)]
    pool = b''
    for var_id, vtype, val in entries:
        if vtype == 3:
            pool += struct.pack('<BBH', vtype, var_id, val)
        else:
            pool += struct.pack('<BBB', vtype, var_id, val)
    _send_udp(sock, addr, 2, 500, struct.pack('<IH', rep_id, len(pool)) + pool)

    # VarSync GRI: replication pool (u16 byte length, then type u8, id u8, value). var 0 = AliveCount u8 = 1
    _send_udp(sock, addr, 2, 501, struct.pack('<H', 3) + bytes([1, 0, 1]))

    # JoinMatchFinished_Res: Size only
    _send_udp(sock, addr, 2, 131, struct.pack('<H', 2))
    _log('MATCH UDP sent BindPRI, PRI data, GRI (501) and JoinMatchFinished (131) to %s' % (addr,))

    # Battle start when the countdown ends (the client gives up if this never comes)
    # Battle start goes to the newest join only: each join bumps the generation, so stale timers do nothing.
    _battle['gen'] = _battle.get('gen', 0) + 1
    _battle['sock'], _battle['addr'] = sock, addr
    my_gen = _battle['gen']
    t = threading.Timer(WAIT_MS / 1000.0, _battle_timer, args=(my_gen,))
    t.daemon = True
    t.start()

    # Periodic server time (cmd 1000, the reference server sends it about every second).
    # 1.0.4 SyncServerTime_Req layout: Size(u16 = 6) + ServerGameTickCount(u32, 30 Hz).
    gen = _time_gen[0] = _time_gen[0] + 1
    threading.Thread(target=_time_sync_loop, args=(sock, addr, gen), daemon=True).start()


_time_gen = [0]


def _time_sync_loop(sock, addr, gen):
    start = time.monotonic()
    while _time_gen[0] == gen and time.monotonic() - start < 300:
        tick = int((time.monotonic() - start) * 30.30303) & 0xFFFFFFFF
        try:
            _send_udp(sock, addr, 0, 1000, struct.pack('<HI', 6, tick))
        except Exception as e:
            _log('time sync send failed: %r' % (e,))
            return
        time.sleep(1.0)


class MatchUdp(socketserver.BaseRequestHandler):
    """Match UDP. Header (11 bytes): key(108) crc sendopt seq(u16) order(u16) cmd(u16) len(u16), LE.
    Answers UDP_HELLO (cmd 1) with a HELLO whose body is a u64 key. CRC7 is computed the way the client checks it."""

    KEY = 0x1122334455667788

    def handle(self):
        data = self.request[0]
        sock = self.request[1]
        _count[0] += 1
        peek = int.from_bytes(data[7:9], 'little') if len(data) >= 11 else -1
        # 1001 (player state, ~30/s) and PING flood the log and the Download folder, so only the first few are kept.
        if peek not in (1001, 3) or _count[0] < 40:
            _log('MATCH UDP #%d from %s %d bytes hex=%s' % (_count[0], self.client_address, len(data), data[:64].hex()))
        if peek not in (1001, 1000, 104, 105, 3, 2) and _bins[0] < 150:
            _bins[0] += 1
            _save_bin('alpha_match_udp_%03d.bin' % _count[0], data)
        if len(data) < 11:
            return
        if peek == 1001 and ANSWER_1001:
            # PlayerState: answer with the countdown (match_time_ms), no other players yet, and server tick.
            # Smoky's reference: body = matchTimeMs(i32) + count(i32) + states + tick(u32).
            if len(data) >= 49:
                _last_state['raw'] = bytes(data[13:49])
            now = time.monotonic()
            elapsed = now - _join['t'] if _join['t'] else 0.0
            rem_ms = max(0, int(WAIT_MS - elapsed * 1000))
            tick = int(elapsed * 30.30303) & 0xFFFFFFFF
            # 1.0.4 S2C_UDP_PlayerState_Res: Size(u16, total length), MatchTime(i32), PlayerStates(i32 count + items), TickCount(u32).
            # Each PSyncedPlayerState item is 36 bytes (Size u16 = 36 included). The client's own 1001 body is
            # Size(42) + its state (36 bytes) + tick, so the state is body[2:38]. Echo it back so the room lists us.
            raw = _last_state['raw']
            states = raw or b''
            count = 1 if raw else 0
            out = struct.pack('<Hii', 14 + len(states), rem_ms, count) + states + struct.pack('<I', tick)
            _send_udp(sock, self.client_address, 0, 1001, out)
            return
        seq = int.from_bytes(data[3:5], 'little')
        cmd = int.from_bytes(data[7:9], 'little')
        so = data[2]
        # Reliable packets from the client need an ACK (cmd 2): body = acked seq (u16) + 4 bytes.
        if so & 2 and cmd != 2:
            _send_udp(sock, self.client_address, 0, 2, seq.to_bytes(2, 'little') + bytes(4))
        if cmd == 2:
            return  # client ACK for our packets: nothing to do yet
        if cmd == 3:
            # PING: S2C_UDP_Ping_Res echoes SendTickCount (4 bytes)
            _send_udp(sock, self.client_address, 0, 3, data[11:15] if len(data) >= 15 else bytes(4))
            return
        if cmd == 100:
            # RUDP_JOIN_MATCH request -> S2C_RUDP_JoinMatch_Res: Size(u16) Reason(u32, 0=ERR_NONE) RoomID(u64) MatchTime(i32)
            # MatchTime = waiting countdown in ms (client shows 40-45 s warehouse countdown)
            body = (18).to_bytes(2, 'little') + (0).to_bytes(4, 'little') + (1).to_bytes(8, 'little') + (WAIT_MS).to_bytes(4, 'little', signed=True)
            _send_udp(sock, self.client_address, 0, 100, body)
            _log('MATCH UDP join reply (ERR_NONE) to %s' % (self.client_address,))
            try:
                _post_join(sock, self.client_address, data[11:])
            except Exception as e:
                _log('MATCH post-join failed: %r' % (e,))
            return
        if cmd == 1:
            body = self.KEY.to_bytes(8, 'little')
            # HELLO reply uses seq 0 like the reference server; echoing the client's counter leaves its handshake unfinished.
            _send_udp(sock, self.client_address, 1, 1, body, 0)
            _log('MATCH UDP sent HELLO key reply to %s seq=%d' % (self.client_address, seq))


class UdpCapture(socketserver.BaseRequestHandler):
    def handle(self):
        data = self.request[0]
        _count[0] += 1
        _log('UDP #%d from %s %d bytes hex=%s' % (_count[0], self.client_address, len(data), data[:512].hex()))
        for base in ('/sdcard/Download', DATA or '/data/local/tmp'):
            if _write(os.path.join(base, 'alpha_udp_%03d.bin' % _count[0]), 'wb', data):
                break


def start(datadir):
    global DATA
    DATA = datadir
    for port in (8088, 9006, 9012):
        try:
            srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            _log('http up on 127.0.0.1:%d' % port)
        except Exception as e:
            _log('http %d failed: %r' % (port, e))
    # TCP lobby ports from the server table (game ports)
    for port in (10002, 10003, 10004, 10005, 10006):
        try:
            s = socketserver.ThreadingTCPServer(('127.0.0.1', port), TcpCapture)
            s.daemon_threads = True
            threading.Thread(target=s.serve_forever, daemon=True).start()
            _log('tcp capture up on 127.0.0.1:%d' % port)
        except Exception as e:
            _log('tcp %d failed: %r' % (port, e))
    try:
        m = socketserver.ThreadingTCPServer(('127.0.0.1', MATCH_PORT), MatchCapture)
        m.daemon_threads = True
        threading.Thread(target=m.serve_forever, daemon=True).start()
        _log('match capture up on 127.0.0.1:%d' % MATCH_PORT)
    except Exception as e:
        _log('match %d failed: %r' % (MATCH_PORT, e))
    # The match session is UDP (MatchGameClient / UDP session), so capture UDP on the same port.
    try:
        u = socketserver.ThreadingUDPServer(('127.0.0.1', MATCH_PORT), MatchUdp)
        u.daemon_threads = True
        threading.Thread(target=u.serve_forever, daemon=True).start()
        _log('match udp capture up on 127.0.0.1:%d' % MATCH_PORT)
    except Exception as e:
        _log('match udp %d failed: %r' % (MATCH_PORT, e))
    return 'ok'
