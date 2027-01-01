# Local 1.39 server (runs on the phone).
# HTTP: serves the real Barbosa replies by request path (login data is overridden to the local TCP address).
# TCP 127.0.0.1:10701: replays the captured lobby conversation in order.
# TCP 127.0.0.1:10702: local auxiliary hello/keepalive channel.
# UDP 127.0.0.1:10112: local match hello/heartbeat; encrypted match commands are logged for protocol work.
# Logging: written to the game's own external folder (no permission needed) and to Download (if allowed).
# Data comes from replies_data.py, generated at build time.
import base64, builtins, http.server, os, socket, struct, threading, time, traceback, zlib, json, urllib.parse

from replies_data import DATA as REPLIES, LOGIN_DATA_B64, TCP_CONV_B64

MODE_TCP_SCHEDULES_IMPORT_ERROR = None
try:
    from mode_tcp_schedule_data import MODE_TCP_SCHEDULES
except Exception as exc:
    MODE_TCP_SCHEDULES = {}
    MODE_TCP_SCHEDULES_IMPORT_ERROR = type(exc).__name__

try:
    from matchmaking_protocol import parse_client_match_start
except Exception:
    parse_client_match_start = None

try:
    from mode_routing import PvpStageTracker
    PVP_STAGE_TRACKER = PvpStageTracker()
except Exception:
    PvpStageTracker = None
    PVP_STAGE_TRACKER = None

LOG_PATHS = [
    '/sdcard/Android/data/com.tech.barbosa/files/srv139.log',
    '/sdcard/Download/srv139.log',
]
# Chaquopy exposes ANDROID_PRIVATE as this app's internal files directory.
# Never fall back to another package's external/shared-storage directory: that
# directory can survive uninstall and resurrect a stale guest identity.
APP_PRIVATE_DIR = os.environ.get('ANDROID_PRIVATE') or os.path.expanduser('~')
PROFILE_PATHS = [os.path.join(APP_PRIVATE_DIR, 'privateparty-profile.json')]
PROFILE_LOCK = threading.RLock()
from guest_accounts import GuestAccountStore
ACCOUNT_STORE = GuestAccountStore(PROFILE_PATHS[0])

# Bind the authenticated MajorLogin UID to the local client's source IP. The
# game connects to this on-device service over loopback for both HTTP and UDP.
_ACTIVE_MAJOR_LOGIN_UIDS = {}
_ACTIVE_MAJOR_LOGIN_UIDS_LOCK = threading.RLock()


def _remember_major_login_uid(client_ip, uid):
    if not isinstance(uid, int) or isinstance(uid, bool) or uid <= 0:
        raise ValueError('MajorLogin UID must be a positive integer')
    with _ACTIVE_MAJOR_LOGIN_UIDS_LOCK:
        _ACTIVE_MAJOR_LOGIN_UIDS[str(client_ip)] = uid


def _major_login_uid_for_client(client_ip):
    with _ACTIVE_MAJOR_LOGIN_UIDS_LOCK:
        uid = _ACTIVE_MAJOR_LOGIN_UIDS.get(str(client_ip))
    if not isinstance(uid, int) or isinstance(uid, bool) or uid <= 0:
        raise ValueError('no authenticated MajorLogin UID for UDP client %s' % client_ip)
    return uid


# A 404 from MajorLogin is the 1.39 client's NewUser UI signal.
# This marker is memory-only, expires quickly, and cannot authorize a later login. The client
# proceeds to PlatformRegister; it does not automatically request a new OAuth
# guest grant. Keep a short-lived, process-local authorization for the UID that
# this MajorLogin just prepared, so stale SDK credentials restored by Android
# backup cannot strand first-time registration.
_PENDING_REGISTRATION_LOCK = threading.RLock()
_PENDING_REGISTRATION = {"uid": None, "expires_at": 0}


def _mark_pending_registration(uid, ttl_seconds=600):
    with _PENDING_REGISTRATION_LOCK:
        _PENDING_REGISTRATION["uid"] = int(uid)
        _PENDING_REGISTRATION["expires_at"] = time.time() + ttl_seconds


def _pending_registration_matches(uid):
    with _PENDING_REGISTRATION_LOCK:
        if time.time() > _PENDING_REGISTRATION["expires_at"]:
            _PENDING_REGISTRATION["uid"] = None
            _PENDING_REGISTRATION["expires_at"] = 0
            return False
        return uid is not None and _PENDING_REGISTRATION["uid"] == int(uid)


def _clear_pending_registration(uid=None):
    with _PENDING_REGISTRATION_LOCK:
        if uid is None or _PENDING_REGISTRATION["uid"] == int(uid):
            _PENDING_REGISTRATION["uid"] = None
            _PENDING_REGISTRATION["expires_at"] = 0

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


def _highfps_android_context(start_args=()):
    """Get the app Context used by Unity's Android PlayerPrefs backend."""
    for candidate in start_args:
        try:
            if candidate is not None and candidate.getSharedPreferences is not None:
                return candidate.getApplicationContext()
        except Exception:
            pass
    try:
        from java import jclass
        context = jclass('android.app.ActivityThread').currentApplication()
        if context is not None:
            return context.getApplicationContext()
    except Exception as exc:
        log('HighFPS probe Android Context unavailable (%s)' % type(exc).__name__)
    return None


def _write_highfps_probe(stage, account=None, start_args=()):
    """Write the three candidate Int32 keys into Unity's own Android PlayerPrefs file."""
    try:
        context = _highfps_android_context(start_args)
        if context is None:
            log('HighFPS probe skipped stage=%s: no Android Context' % stage)
            return False
        package_name = str(context.getPackageName())
        prefs_name = package_name + '.v2.playerprefs'
        prefs = context.getSharedPreferences(prefs_name, 0)
        keys = ['HighFPS']
        if isinstance(account, dict):
            uid = account.get('uid')
            open_id = account.get('open_id')
            if uid is not None and str(uid):
                keys.append(str(uid) + 'HighFPS')
            if isinstance(open_id, str) and open_id:
                keys.append(open_id + 'HighFPS')
        # Preserve order while avoiding duplicate writes if an identity is malformed.
        keys = list(dict.fromkeys(keys))
        editor = prefs.edit()
        for key in keys:
            editor.putInt(key, 0)
        committed = bool(editor.commit())
        for key in keys:
            value = int(prefs.getInt(key, -2147483648))
            log('HighFPS probe stage=%s file=%s key=%s write=0 readback=%d commit=%s' % (
                stage, prefs_name, key, value, committed
            ))
        if not isinstance(account, dict) or not account.get('uid') or not account.get('open_id'):
            log('HighFPS probe stage=%s: UID/OpenID keys deferred until MajorLogin identity exists' % stage)
        return committed and all(int(prefs.getInt(key, -2147483648)) == 0 for key in keys)
    except Exception as exc:
        log('HighFPS probe failed stage=%s (%s)' % (stage, type(exc).__name__))
        return False


def _stored_highfps_account():
    """Return the persisted guest identity at boot without minting a new session token."""
    try:
        account = ACCOUNT_STORE._read().get('account')
        if ACCOUNT_STORE._valid_account(account) and int(account.get('expiry_time', 0)) > int(time.time()):
            return account
    except Exception as exc:
        log('HighFPS probe boot identity lookup failed (%s)' % type(exc).__name__)
    return None


def _log_guest_account_store_status(stage):
    """Log app-private candidate paths and account health, never credential values."""
    try:
        for item in ACCOUNT_STORE.diagnostics():
            log('GuestAccountStore stage=%s path=%s exists=%s bytes=%d valid=%s unexpired=%s' % (
                stage, item['path'], item['exists'], item['bytes'],
                item['valid'], item['unexpired']
            ))
    except Exception as exc:
        log('GuestAccountStore diagnostics failed stage=%s (%s)' % (
            stage, type(exc).__name__
        ))


log('srv139 module loaded')
_log_guest_account_store_status('startup')
if MODE_TCP_SCHEDULES_IMPORT_ERROR is None:
    log('loaded mode TCP schedules: %s' % sorted(MODE_TCP_SCHEDULES))
else:
    log('mode TCP schedules unavailable: %s' % MODE_TCP_SCHEDULES_IMPORT_ERROR)

BILLBOARD_MESSAGE = "Welcome to Infernuzz's Offline Game"


def rewrite_version_response(body):
    """Return the captured 1.39 version JSON with local version and billboard values."""
    payload = json.loads(body.decode('utf-8'))
    if not isinstance(payload, dict):
        raise ValueError("version response must be a JSON object")
    payload["remote_version"] = "1.39.0"
    payload["remote_option_version"] = "1.39.0"
    payload["billboard_msg"] = BILLBOARD_MESSAGE
    return json.dumps(payload, separators=(',', ':')).encode('utf-8')

BY_PATH = {}
BY_METHOD_PATH = {}
for key, v in REPLIES.items():
    method, path = key.split(' ', 1)
    body = base64.b64decode(v['b64'])
    if path == '/live/ver.php':
        # The APK is 1.39.0; align the version response and set the requested offline billboard.
        body = rewrite_version_response(body)
    BY_METHOD_PATH[(method.upper(), path)] = body
    BY_PATH.setdefault(path, body)


def lookup_http_response(method, path):
    """Prefer the captured method/path pair; retain path fallback for legacy callers."""
    return BY_METHOD_PATH.get((method.upper(), path), BY_PATH.get(path))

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


def parse_platform_register_request(message):
    """Read only the nickname and avatar ID from PlatformRegisterReq; discard credentials."""
    result = {}
    pos = 0
    while pos < len(message):
        tag, pos = _read_varint(message, pos)
        field = tag >> 3
        wire = tag & 7
        if wire == 0:
            value, pos = _read_varint(message, pos)
            if field == 5:
                result["avatar_id"] = value
            elif field == 6:
                result["platform_type"] = value
            elif field == 7:
                result["platform_sdk_id"] = value
            elif field == 8:
                result["source"] = value
        elif wire == 1:
            pos += 8
            if pos > len(message):
                raise ValueError("truncated PlatformRegisterReq fixed64")
        elif wire == 2:
            size, pos = _read_varint(message, pos)
            end = pos + size
            if end > len(message):
                raise ValueError("truncated PlatformRegisterReq bytes")
            value = message[pos:end]
            pos = end
            if field == 1:
                result["nickname"] = value.decode("utf-8").strip()
            elif field == 2:
                result["access_token"] = value.decode("utf-8")
            elif field == 3:
                result["open_id"] = value.decode("utf-8")
            elif field == 4:
                result["region"] = value.decode("utf-8")
        elif wire == 5:
            pos += 4
            if pos > len(message):
                raise ValueError("truncated PlatformRegisterReq fixed32")
        else:
            raise ValueError("unsupported PlatformRegisterReq wire type %d" % wire)
    nickname = result.get("nickname", "")
    if not nickname or len(nickname) > 32:
        raise ValueError("PlatformRegisterReq nickname is empty or too long")
    if not result.get("access_token") or not result.get("open_id"):
        raise ValueError("PlatformRegisterReq is missing guest identity")
    return result


def default_local_profile():
    """Empty per-install state; catalog item IDs and account values are never copied from captures."""
    return {
        "schema_version": 1,
        "account": None,
        "nickname": "",
        "avatar_id": 0,
        "profile": {"selected_profile_id": 0, "banner_id": 0, "head_pic_id": 0},
        "equipment": {
            "clothes_ids": [0, 0, 0, 0],
            "pet_id": 0,
            "pet_skin_id": 0,
            "weapon_skins": {},
            "loadouts": [],
            "pve_primary_weapon": 0,
        },
        "inventory": {"owned_items": [], "currencies": {}},
        "progression": {"gacha_draws": {}, "pass": {}, "collections": {}},
        "preferences": {"high_fps": None, "shadows": None},
    }


def normalize_local_profile(profile):
    """Migrate the original nickname-only JSON without discarding future state."""
    normalized = default_local_profile()
    if not isinstance(profile, dict):
        return normalized
    normalized["nickname"] = profile.get("nickname", "") if isinstance(profile.get("nickname", ""), str) else ""
    try:
        normalized["avatar_id"] = int(profile.get("avatar_id", 0) or 0)
    except (TypeError, ValueError):
        normalized["avatar_id"] = 0
    for section in ("profile", "equipment", "inventory", "progression", "preferences"):
        value = profile.get(section)
        if isinstance(value, dict):
            normalized[section].update(value)
    account = profile.get("account")
    normalized["account"] = account if isinstance(account, dict) else None
    normalized["schema_version"] = 1
    return normalized


def _write_local_profile_locked(payload):
    for path in PROFILE_PATHS:
        try:
            directory = os.path.dirname(path)
            if directory and not os.path.isdir(directory):
                os.makedirs(directory, exist_ok=True)
            temporary = path + ".tmp"
            with open(temporary, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, separators=(",", ":"))
            os.replace(temporary, path)
            return True
        except Exception:
            try:
                if os.path.exists(path + ".tmp"):
                    os.remove(path + ".tmp")
            except Exception:
                pass
    return False


def load_local_profile():
    with PROFILE_LOCK:
        for path in PROFILE_PATHS:
            try:
                with open(path, "r", encoding="utf-8") as stream:
                    profile = json.load(stream)
                if isinstance(profile, dict):
                    return normalize_local_profile(profile)
            except Exception:
                pass
    return default_local_profile()


def save_local_profile_state(profile):
    """Atomically persist local gameplay state; callers must supply locally validated values."""
    if not isinstance(profile, dict):
        return False
    payload = normalize_local_profile(profile)
    with PROFILE_LOCK:
        return _write_local_profile_locked(payload)


def _deep_merge_dict(target, updates):
    """Merge nested state maps so updating one currency/skin does not erase its siblings."""
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _deep_merge_dict(target[key], value)
        else:
            target[key] = value
    return target


def update_local_profile_state(section, values):
    """Merge a local state section while preserving all other saved profile/equipment data."""
    allowed = ("profile", "equipment", "inventory", "progression", "preferences")
    if section not in allowed or not isinstance(values, dict):
        return False
    with PROFILE_LOCK:
        current = default_local_profile()
        for path in PROFILE_PATHS:
            try:
                with open(path, "r", encoding="utf-8") as stream:
                    current = normalize_local_profile(json.load(stream))
                break
            except Exception:
                pass
        _deep_merge_dict(current[section], values)
        return _write_local_profile_locked(current)


def save_local_profile(nickname, avatar_id=0):
    """Persist the player-chosen identity without overwriting future progression/equipment state."""
    if not isinstance(nickname, str) or not nickname.strip() or len(nickname.strip()) > 32:
        return False
    with PROFILE_LOCK:
        current = default_local_profile()
        for path in PROFILE_PATHS:
            try:
                with open(path, "r", encoding="utf-8") as stream:
                    current = normalize_local_profile(json.load(stream))
                break
            except Exception:
                pass
        current["nickname"] = nickname.strip()
        try:
            current["avatar_id"] = int(avatar_id or 0)
        except (TypeError, ValueError):
            current["avatar_id"] = 0
        return _write_local_profile_locked(current)


def build_platform_register_response(success, reason=""):
    body = b"\x08" + _encode_varint(1 if success else 0)
    if reason:
        encoded = reason.encode("utf-8")
        body += b"\x12" + _encode_varint(len(encoded)) + encoded
    return body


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


# Keep every endpoint advertised by the captured 1.39 login replies on-device.
# MajorLoginRes.server_url is field 10; LoginRes TCP endpoints are fields 14 and 32.
LOCAL_HTTP_SERVER_URL = 'http://127.0.0.1:8088/'
LOCAL_MAIN_TCP_ENDPOINT = '127.0.0.1:10701'
LOCAL_AUX_TCP_ENDPOINT = '127.0.0.1:10702'


def rewrite_major_login_server_url(body):
    return rewrite_protobuf_string_field(
        body, 10, LOCAL_HTTP_SERVER_URL
    )


_get_login_data = base64.b64decode(LOGIN_DATA_B64)
_get_login_data = rewrite_protobuf_string_field(
    _get_login_data, 14, LOCAL_MAIN_TCP_ENDPOINT
)
_get_login_data = rewrite_protobuf_string_field(
    _get_login_data, 32, LOCAL_AUX_TCP_ENDPOINT
)
BY_PATH['/GetLoginData'] = _get_login_data
BY_METHOD_PATH[('POST', '/GetLoginData')] = _get_login_data
# OAuth responses are generated from the per-install account file, never replayed captures.
for _oauth_route in ('/oauth/guest/token/grant', '/oauth/token/inspect'):
    BY_PATH.pop(_oauth_route, None)
    BY_METHOD_PATH.pop(('GET', _oauth_route), None)
    BY_METHOD_PATH.pop(('POST', _oauth_route), None)

def rewrite_nested_proto_string(data, old_value, new_value, depth=0):
    """Rewrite an exact nested protobuf string without touching opaque token bytes."""
    if depth > 8:
        return data, False
    out = bytearray()
    pos = 0
    changed = False
    try:
        while pos < len(data):
            start = pos
            tag, pos = _read_varint(data, pos)
            wire = tag & 7
            tag_end = pos
            if wire == 0:
                _, pos = _read_varint(data, pos)
                out.extend(data[start:pos])
            elif wire == 1:
                pos += 8
                if pos > len(data):
                    raise ValueError('truncated protobuf fixed64')
                out.extend(data[start:pos])
            elif wire == 2:
                size, pos = _read_varint(data, pos)
                payload_start = pos
                pos += size
                if pos > len(data):
                    raise ValueError('truncated protobuf field')
                payload = data[payload_start:pos]
                if payload == old_value:
                    payload = new_value
                    changed = True
                else:
                    nested, nested_changed = rewrite_nested_proto_string(
                        payload, old_value, new_value, depth + 1
                    )
                    if nested_changed:
                        payload = nested
                        changed = True
                out.extend(data[start:tag_end])
                out.extend(_encode_varint(len(payload)))
                out.extend(payload)
            elif wire == 5:
                pos += 4
                if pos > len(data):
                    raise ValueError('truncated protobuf fixed32')
                out.extend(data[start:pos])
            else:
                raise ValueError('unsupported protobuf wire type %d' % wire)
        return bytes(out), changed
    except Exception:
        # Opaque binary/string payloads are not protobuf submessages.
        return data, False


def rewrite_tcp_reply_server_addr(reply_hex):
    packet = bytes.fromhex(reply_hex)
    # Captured server notification framing: command, region, 24-bit body length.
    if len(packet) < 5 or packet[0:2] != b'\x03\x00':
        return reply_hex, False
    body_length = int.from_bytes(packet[2:5], 'big')
    if body_length != len(packet) - 5:
        return reply_hex, False
    body, changed = rewrite_nested_proto_string(
        packet[5:], b'129.121.41.138:10112', b'127.0.0.1:10112'
    )
    if not changed:
        return reply_hex, False
    rebuilt = packet[:2] + len(body).to_bytes(3, 'big') + body
    return rebuilt.hex(), True


CONV = json.loads(zlib.decompress(base64.b64decode(TCP_CONV_B64)).decode())
PENDING_MATCH_MODE_BY_IP = {}
PENDING_MATCH_MODE_LOCK = threading.Lock()
UDP_HELLO_COUNTS_BY_IP = {}  # legacy test compatibility; no longer selects PvP stage


def send_mode_tcp_schedule(conn, schedule, start_time, stop_event, send_lock):
    """Send captured mode-specific lobby replies at their recorded relative times."""
    for delay_ms, frame in schedule:
        remaining = start_time + (delay_ms / 1000.0) - time.monotonic()
        if remaining > 0 and stop_event.wait(remaining):
            return
        if stop_event.is_set():
            return
        try:
            reply_hex, _changed = rewrite_tcp_reply_server_addr(frame.hex())
            payload = bytes.fromhex(reply_hex)
            with send_lock:
                conn.sendall(payload)
            log('TCP scheduled mode frame cmd=%d bytes=%d at +%dms' %
                (payload[0], len(payload), delay_ms))
        except Exception as exc:
            log('TCP schedule stopped: %s' % exc)
            stop_event.set()
            return


_udp_endpoint_rewrites = 0
for _entry in CONV:
    _entry['replies'] = [
        (lambda result: result[0])(
            rewrite_tcp_reply_server_addr(_reply)
        )
        for _reply in _entry.get('replies', [])
    ]
    for _reply in _entry.get('replies', []):
        if b'127.0.0.1:10112' in bytes.fromhex(_reply):
            _udp_endpoint_rewrites += 1
log('rewrote %d captured match endpoint reply(s) to local UDP' % _udp_endpoint_rewrites)


def parse_proto_fields(data):
    fields = []
    pos = 0
    while pos < len(data):
        tag, pos = _read_varint(data, pos)
        field = tag >> 3
        wire = tag & 7
        if wire == 0:
            value, pos = _read_varint(data, pos)
        elif wire == 1:
            value = data[pos:pos + 8]
            pos += 8
        elif wire == 2:
            size, pos = _read_varint(data, pos)
            value = data[pos:pos + size]
            pos += size
        elif wire == 5:
            value = data[pos:pos + 4]
            pos += 4
        else:
            raise ValueError('unsupported protobuf wire type %d' % wire)
        if pos > len(data):
            raise ValueError('truncated protobuf message')
        fields.append((field, wire, value))
    return fields


def encode_proto_varint_field(field_number, value):
    return _encode_varint((field_number << 3) | 0) + _encode_varint(int(value))


def encode_proto_bytes_field(field_number, payload):
    return (
        _encode_varint((field_number << 3) | 2)
        + _encode_varint(len(payload))
        + payload
    )


def encode_packed_uint32_field(field_number, values):
    packed = b"".join(_encode_varint(int(value)) for value in values)
    return encode_proto_bytes_field(field_number, packed) if packed else b""


def parse_repeated_uint32(fields, field_number):
    values = []
    for field, wire, value in fields:
        if field != field_number:
            continue
        if wire == 0:
            values.append(int(value))
        elif wire == 2:
            pos = 0
            while pos < len(value):
                item, pos = _read_varint(value, pos)
                values.append(int(item))
        else:
            raise ValueError("unexpected wire type for repeated uint32 field")
    return values


def parse_choose_loadout_request(message):
    fields = parse_proto_fields(message)
    clothes_ids = parse_repeated_uint32(fields, 1)
    group_id = next((int(value) for field, wire, value in fields
                     if field == 2 and wire == 0), 0)
    if len(clothes_ids) > 64:
        raise ValueError("too many selected loadout items")
    return {"clothes_ids": clothes_ids, "loadout_group_id": group_id}


def parse_select_profile_request(message):
    fields = parse_proto_fields(message)
    avatar_id = next((int(value) for field, wire, value in fields
                      if field == 1 and wire == 0), None)
    if avatar_id is None:
        raise ValueError("SelectProfile request has no avatar_id")
    return {"selected_profile_id": avatar_id}


def _profile_sections(profile):
    profile = normalize_local_profile(profile)
    return (
        profile,
        profile.get("profile", {}),
        profile.get("equipment", {}),
        profile.get("inventory", {}),
    )


def build_local_wallet(profile):
    _root, _profile, _equipment, inventory = _profile_sections(profile)
    currencies = inventory.get("currencies", {})
    if not isinstance(currencies, dict):
        currencies = {}
    coins = int(currencies.get("coins", currencies.get("gold", 0)) or 0)
    gems = int(currencies.get("gems", currencies.get("diamonds", 0)) or 0)
    gop_gems = int(currencies.get("gop_gems", 0) or 0)
    return (
        encode_proto_varint_field(1, max(0, coins))
        + encode_proto_varint_field(2, max(0, gems))
        + encode_proto_varint_field(3, max(0, gop_gems))
    )


def build_local_selected_items(profile):
    root, profile_data, equipment, _inventory = _profile_sections(profile)
    avatar_id = profile_data.get("selected_profile_id") or root.get("avatar_id", 0)
    clothes = equipment.get("clothes_ids", [0, 0, 0, 0])
    slots = profile_data.get("slots", [0] * 15)
    shows = profile_data.get("shows", [])
    ranking_cards = profile_data.get("ranking_cards", [])
    parts = [
        encode_proto_varint_field(1, int(avatar_id or 0)),
        encode_proto_varint_field(2, int(profile_data.get("skin_color", 0) or 0)),
        encode_packed_uint32_field(3, clothes if isinstance(clothes, list) else []),
        encode_proto_varint_field(5, int(profile_data.get("banner_id", 0) or 0)),
        encode_proto_varint_field(6, int(profile_data.get("head_pic_id", 0) or 0)),
        encode_packed_uint32_field(7, slots if isinstance(slots, list) else []),
        encode_packed_uint32_field(9, shows if isinstance(shows, list) else []),
        encode_proto_varint_field(10, int(equipment.get("pve_primary_weapon", 0) or 0)),
        encode_packed_uint32_field(11, ranking_cards if isinstance(ranking_cards, list) else []),
    ]
    return b"".join(parts)


def build_local_avatar_profile(profile):
    root, profile_data, equipment, _inventory = _profile_sections(profile)
    avatar_id = profile_data.get("selected_profile_id", root.get("avatar_id", 0))
    clothes = equipment.get("clothes_ids", [0, 0, 0, 0])
    return (
        encode_proto_varint_field(1, int(avatar_id or 0))
        + encode_proto_varint_field(2, int(profile_data.get("unlocked_level", 0) or 0))
        + encode_proto_varint_field(3, int(profile_data.get("skin_color", 0) or 0))
        + encode_packed_uint32_field(4, clothes if isinstance(clothes, list) else [])
        + encode_proto_varint_field(6, 1)
        + encode_proto_varint_field(7, int(equipment.get("pve_primary_weapon", 0) or 0))
    )


def build_local_inventory_item(item):
    if isinstance(item, int):
        item = {"id": item, "cnt": 1, "item_status": 1}
    if not isinstance(item, dict):
        return b""
    try:
        item_id = int(item.get("id", 0))
        count = int(item.get("cnt", item.get("count", 1)))
    except (TypeError, ValueError):
        return b""
    if item_id <= 0 or item_id > 0xffffffff or count <= 0 or count > 0xffffffff:
        return b""
    parts = [
        encode_proto_varint_field(1, item_id),
        encode_proto_varint_field(2, count),
        encode_proto_varint_field(7, int(item.get("item_status", 1) or 1)),
    ]
    optional = (
        ("expire_time", 3), ("left_use_times", 4), ("history_owned_cnt", 5),
        ("left_expire_time", 6), ("item_type", 8), ("item_sub_type", 9),
        ("installment_status", 10), ("installment_term", 11),
        ("installment_create_time", 12), ("installment_next_pay_time", 13),
    )
    for key, field in optional:
        if key in item:
            try:
                parts.append(encode_proto_varint_field(field, int(item[key])))
            except (TypeError, ValueError):
                pass
    return b"".join(parts)


def build_local_backpack_response(profile):
    _root, _profile, _equipment, inventory = _profile_sections(profile)
    wallet = build_local_wallet(profile)
    selected = build_local_selected_items(profile)
    items = inventory.get("owned_items", [])
    if not isinstance(items, list):
        items = []
    item_messages = [build_local_inventory_item(item) for item in items[:10000]]
    return (
        encode_proto_bytes_field(1, wallet)
        + encode_proto_bytes_field(2, selected)
        + b"".join(encode_proto_bytes_field(3, item) for item in item_messages if item)
    )


def build_local_choose_loadout_response(profile):
    return encode_proto_bytes_field(1, build_local_selected_items(profile))


def build_local_select_profile_response(profile):
    return encode_proto_bytes_field(1, build_local_avatar_profile(profile))


def extract_udp_secret_from_conversation():
    for entry in CONV:
        for reply_hex in entry.get('replies', []):
            packet = bytes.fromhex(reply_hex)
            if len(packet) < 5 or packet[:2] != b'\x03\x00':
                continue
            body_len = int.from_bytes(packet[2:5], 'big')
            if body_len != len(packet) - 5:
                continue
            try:
                outer = parse_proto_fields(packet[5:])
                nested = next(value for field, wire, value in outer
                              if field == 5 and wire == 2)
                inner = parse_proto_fields(nested)
                secret_text = next(value for field, wire, value in inner
                                   if field == 3 and wire == 2)
                secret = bytes.fromhex(secret_text.decode('ascii'))
                if len(secret) == 16:
                    return secret
            except Exception:
                continue
    raise RuntimeError('MatchmakingSussNtf secret not found in captured TCP conversation')


UDP_SECRET = extract_udp_secret_from_conversation()


def tea_encrypt_block(block, key):
    v0, v1 = struct.unpack('<2I', block)
    k0, k1, k2, k3 = struct.unpack('<4I', key)
    total = 0
    mask = 0xffffffff
    delta = 0x9e3779b9
    for _ in range(16):
        total = (total + delta) & mask
        v0 = (v0 + ((((v1 << 4) + k0) & mask) ^ ((v1 + total) & mask) ^ ((v1 >> 5) + k1))) & mask
        v1 = (v1 + ((((v0 << 4) + k2) & mask) ^ ((v0 + total) & mask) ^ ((v0 >> 5) + k3))) & mask
    return struct.pack('<2I', v0, v1)


def tea_decrypt_block(block, key):
    v0, v1 = struct.unpack('<2I', block)
    k0, k1, k2, k3 = struct.unpack('<4I', key)
    mask = 0xffffffff
    delta = 0x9e3779b9
    total = (delta * 16) & mask
    for _ in range(16):
        v1 = (v1 - ((((v0 << 4) + k2) & mask) ^ ((v0 + total) & mask) ^ ((v0 >> 5) + k3))) & mask
        v0 = (v0 - ((((v1 << 4) + k0) & mask) ^ ((v1 + total) & mask) ^ ((v1 >> 5) + k1))) & mask
        total = (total - delta) & mask
    return struct.pack('<2I', v0, v1)


def tea_decrypt(ciphertext, key):
    if len(key) != 16 or not ciphertext or len(ciphertext) % 8:
        raise ValueError('invalid TEA key or ciphertext length')
    output = bytearray()
    previous_cipher = b'\x00' * 8
    previous_intermediate = b'\x00' * 8
    for offset in range(0, len(ciphertext), 8):
        cipher_block = ciphertext[offset:offset + 8]
        mixed = bytes(a ^ b for a, b in zip(cipher_block, previous_intermediate))
        intermediate = tea_decrypt_block(mixed, key)
        plain_block = bytes(a ^ b for a, b in zip(intermediate, previous_cipher))
        output.extend(plain_block)
        previous_cipher = cipher_block
        previous_intermediate = intermediate
    if len(output) < 10 or output[-7:] != b'\x00' * 7:
        raise ValueError('invalid Tencent TEA padding')
    padding = (output[0] & 7) + 2
    return bytes(output[padding + 1:-7])


def tea_encrypt(plaintext, key):
    if len(key) != 16:
        raise ValueError('TEA key must be 16 bytes')
    fill_count = (8 - ((len(plaintext) + 2) % 8)) % 8 + 2
    first = (os.urandom(1)[0] & 0xf8) | (fill_count - 2)
    padded = bytes([first]) + os.urandom(fill_count) + plaintext + b'\x00' * 7
    output = bytearray()
    previous_cipher = b'\x00' * 8
    previous_intermediate = b'\x00' * 8
    for offset in range(0, len(padded), 8):
        plain_block = padded[offset:offset + 8]
        intermediate = bytes(a ^ b for a, b in zip(plain_block, previous_cipher))
        encrypted = tea_encrypt_block(intermediate, key)
        cipher_block = bytes(a ^ b for a, b in zip(encrypted, previous_intermediate))
        output.extend(cipher_block)
        previous_cipher = cipher_block
        previous_intermediate = intermediate
    return bytes(output)


def crc7(data, initial=0):
    crc = initial & 0x7f
    for byte in data:
        for bit_position in range(7, -1, -1):
            bit = (byte >> bit_position) & 1
            top = (crc >> 6) & 1
            crc = (crc << 1) & 0x7f
            if top ^ bit:
                crc ^= 0x09
    return crc


def build_udp_packet(send_option, cmd, payload=b'', sequence_id=0, order_id=0, flags=0):
    reliable_header = send_option in (1, 2, 5)
    packet = bytearray([0x6c, 0, send_option])
    packet.extend(struct.pack('<H', cmd))
    if reliable_header:
        packet.extend(struct.pack('<HH', sequence_id & 0xffff, order_id & 0xffff))
    packet.append(flags & 0xff)
    packet.extend(struct.pack('<H', len(payload)))
    packet.extend(payload)
    packet[1] = crc7(packet[2:])
    return bytes(packet)


def parse_udp_packet(packet):
    if len(packet) < 8 or packet[0] != 0x6c:
        raise ValueError('invalid UDP message header')
    send_option = packet[2]
    reliable_header = send_option in (1, 2, 5)
    header_size = 12 if reliable_header else 8
    if len(packet) < header_size:
        raise ValueError('truncated UDP message header')
    cmd = int.from_bytes(packet[3:5], 'little')
    if reliable_header:
        sequence_id = int.from_bytes(packet[5:7], 'little')
        order_id = int.from_bytes(packet[7:9], 'little')
        flags = packet[9]
        payload_len = int.from_bytes(packet[10:12], 'little')
    else:
        sequence_id = None
        order_id = None
        flags = packet[5]
        payload_len = int.from_bytes(packet[6:8], 'little')
    if payload_len != len(packet) - header_size:
        raise ValueError('UDP payload length mismatch')
    if crc7(packet[2:]) != packet[1]:
        raise ValueError('UDP CRC7 mismatch')
    payload = packet[header_size:]
    if flags & 1:
        payload = tea_decrypt(payload, UDP_SECRET)
    if flags & 2:
        payload = zlib.decompress(payload, 16 + zlib.MAX_WBITS)
    return {
        'send_option': send_option,
        'cmd': cmd,
        'sequence_id': sequence_id,
        'order_id': order_id,
        'flags': flags,
        'payload': payload,
    }


UDP_ACK = build_udp_packet(0, 2, b'\x00' * 6)
WELCOME_SESSION_KEY = b'mk-c298c81c5e61db0e'
WELCOME_PAYLOAD = (
    struct.pack('<I', len(WELCOME_SESSION_KEY))
    + WELCOME_SESSION_KEY
    + struct.pack('<HHB', 0, 0, 0)
)
UDP_WELCOME = build_udp_packet(1, 1, WELCOME_PAYLOAD, sequence_id=0, order_id=0, flags=0)


def process_udp_packet(data):
    """Parse and authenticate 1.39 UDP traffic; match-state replay is next."""
    try:
        packet = parse_udp_packet(data)
    except Exception as exc:
        return [], 'UDP packet rejected: %s' % exc
    cmd = packet['cmd']
    if cmd == 1 and packet['send_option'] == 1:
        return [UDP_ACK, UDP_WELCOME], 'UDP HELLO -> ACK + WELCOME'
    if cmd == 2:
        if len(packet['payload']) == 6:
            return [], 'UDP reliable ACK'
        return [data], 'UDP heartbeat -> echo'
    if cmd == 100:
        plain = packet['payload']
        has_token = b'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9' in plain
        return [], 'UDP cmd=100 decrypted_len=%d token_present=%s' % (len(plain), has_token)
    return [], 'UDP cmd=%d plaintext_len=%d' % (cmd, len(packet['payload']))


def decode_capture_stream(encoded, expected_count=None):
    raw = zlib.decompress(base64.b64decode(encoded))
    stream = []
    pos = 0
    while pos < len(raw):
        if pos + 6 > len(raw):
            raise ValueError('truncated UDP stream record')
        delta_ms, packet_len = struct.unpack_from('<IH', raw, pos)
        pos += 6
        packet = raw[pos:pos + packet_len]
        if len(packet) != packet_len:
            raise ValueError('truncated UDP stream packet')
        pos += packet_len
        stream.append((delta_ms, packet))
    if expected_count is not None and len(stream) != expected_count:
        raise ValueError('UDP stream count mismatch')
    return stream


def load_mode_udp_streams():
    loaded = {}
    try:
        from mode_streams_data import MODE_STREAMS
        for mode_name, row in MODE_STREAMS.items():
            flow_type = row['flow_type']
            if flow_type == 'pvp_waiting_island':
                loaded[row['game_mode']] = {
                    'mode_name': mode_name,
                    'flow_type': flow_type,
                    'wait_welcome': bytes.fromhex(row['WAIT_WELCOME_HEX']),
                    'battle_welcome': bytes.fromhex(row['BATTLE_WELCOME_HEX']),
                    'wait_stream': decode_capture_stream(
                        row['WAIT_STREAM_B64'], row['WAIT_STREAM_COUNT']),
                    'battle_stream': decode_capture_stream(
                        row['BATTLE_STREAM_B64'], row['BATTLE_STREAM_COUNT']),
                }
            elif flow_type == 'direct_pve':
                loaded[row['game_mode']] = {
                    'mode_name': mode_name,
                    'flow_type': flow_type,
                    'direct_welcome': bytes.fromhex(row['DIRECT_WELCOME_HEX']),
                    'direct_stream': decode_capture_stream(
                        row['DIRECT_STREAM_B64'], row['DIRECT_STREAM_COUNT']),
                }
            else:
                raise ValueError('unsupported mode flow_type %r' % flow_type)
        if loaded:
            log('loaded mode-indexed UDP streams: %s' % sorted(loaded))
            return loaded
    except Exception as exc:
        log('mode-indexed UDP streams unavailable: %s' % exc)

    # Compatibility fallback for an older embedded build: Classic BR only.
    try:
        from udp_capture_data import (
            WAIT_WELCOME_HEX, BATTLE_WELCOME_HEX,
            WAIT_STREAM_B64, BATTLE_STREAM_B64,
            WAIT_STREAM_COUNT, BATTLE_STREAM_COUNT,
        )
        loaded[1] = {
            'mode_name': 'classic_br',
            'flow_type': 'pvp_waiting_island',
            'wait_welcome': bytes.fromhex(WAIT_WELCOME_HEX),
            'battle_welcome': bytes.fromhex(BATTLE_WELCOME_HEX),
            'wait_stream': decode_capture_stream(WAIT_STREAM_B64, WAIT_STREAM_COUNT),
            'battle_stream': decode_capture_stream(BATTLE_STREAM_B64, BATTLE_STREAM_COUNT),
        }
        log('loaded legacy Classic BR UDP streams')
    except Exception as exc:
        log('captured UDP streams unavailable: %s' % exc)
    return loaded


MODE_UDP_STREAMS_BY_GAME_MODE = load_mode_udp_streams()
_classic_udp = MODE_UDP_STREAMS_BY_GAME_MODE.get(1, {})
UDP_WAIT_WELCOME = _classic_udp.get('wait_welcome', UDP_WELCOME)
UDP_BATTLE_WELCOME = _classic_udp.get('battle_welcome', UDP_WELCOME)
UDP_WAIT_STREAM = _classic_udp.get('wait_stream', [])
UDP_BATTLE_STREAM = _classic_udp.get('battle_stream', [])


def next_udp_stage(mode_data, client_ip):
    """Choose PvP stage from completed replay lifecycle, never HELLO count."""
    if mode_data['flow_type'] == 'direct_pve':
        return 'direct_pve'
    if PVP_STAGE_TRACKER is None:
        return 'waiting'
    return PVP_STAGE_TRACKER.current_stage(client_ip)


def make_udp_session(addr, mode_value):
    mode_data = MODE_UDP_STREAMS_BY_GAME_MODE.get(mode_value)
    if mode_data is None:
        return None
    stage = next_udp_stage(mode_data, addr[0])
    match_generation = (
        PVP_STAGE_TRACKER.current_generation(addr[0])
        if PVP_STAGE_TRACKER is not None else 0
    )
    if mode_data['flow_type'] == 'direct_pve':
        welcome = mode_data['direct_welcome']
        stream = mode_data['direct_stream']
        label = 'direct-pve'
        expected_cmd100_bytes = 868
    elif stage == 'waiting':
        welcome = mode_data['wait_welcome']
        stream = mode_data['wait_stream']
        label = 'waiting-island'
        expected_cmd100_bytes = 780
    else:
        welcome = mode_data['battle_welcome']
        stream = mode_data['battle_stream']
        label = 'battle'
        expected_cmd100_bytes = 868
    return {
        'addr': addr,
        'mode_value': mode_value,
        'mode_name': mode_data['mode_name'],
        'flow_type': mode_data['flow_type'],
        'stage': stage,
        'match_generation': match_generation,
        'welcome': welcome,
        'stream': stream,
        'label': label,
        'expected_cmd100_bytes': expected_cmd100_bytes,
        'started': False,
        'stream_done': False,
        'stop': False,
        'pending': {},
        'reliable_sent': 0,
        'reliable_acked': 0,
        'reliable_expired': 0,
        'heartbeat_count': 0,
        'ping_count': 0,
        'lock': threading.Lock(),
    }




def _udp_replay_header(packet):
    if len(packet) < 12 or packet[2] not in (2, 5):
        return None
    return {
        'send_option': packet[2],
        'cmd': int.from_bytes(packet[3:5], 'little'),
        'sequence_id': int.from_bytes(packet[5:7], 'little'),
    }


def _mark_udp_acks(session, payload):
    if len(payload) != 6:
        return 0
    ack_base = int.from_bytes(payload[0:2], 'little')
    ack_mask = int.from_bytes(payload[2:6], 'little')
    removed = 0
    with session['lock']:
        for sequence_id in list(session['pending']):
            delta = (sequence_id - ack_base) & 0xffff
            if delta < 32 and ((ack_mask >> delta) & 1):
                del session['pending'][sequence_id]
                removed += 1
        session['reliable_acked'] = session.get('reliable_acked', 0) + removed
    return removed


def _command101_read_i32(payload, cursor, label):
    if cursor < 0 or cursor + 4 > len(payload):
        raise ValueError('command-101 truncated while reading %s' % label)
    return struct.unpack_from('<i', payload, cursor)[0], cursor + 4


def _command101_read_u32(payload, cursor, label):
    if cursor < 0 or cursor + 4 > len(payload):
        raise ValueError('command-101 truncated while reading %s' % label)
    return struct.unpack_from('<I', payload, cursor)[0], cursor + 4


def _command101_read_u64(payload, cursor, label):
    if cursor < 0 or cursor + 8 > len(payload):
        raise ValueError('command-101 truncated while reading %s' % label)
    return struct.unpack_from('<Q', payload, cursor)[0], cursor + 8


def _command101_read_u16(payload, cursor, label):
    if cursor < 0 or cursor + 2 > len(payload):
        raise ValueError('command-101 truncated while reading %s' % label)
    return struct.unpack_from('<H', payload, cursor)[0], cursor + 2


def _command101_read_string(payload, cursor, label, decode=True):
    start = cursor
    size, cursor = _command101_read_i32(payload, cursor, label + ' length')
    if size < 0 or size > 65536 or cursor + size > len(payload):
        raise ValueError('command-101 invalid %s length: %d' % (label, size))
    raw = payload[cursor:cursor + size]
    cursor += size
    value = raw.decode('utf-8') if decode else None
    return value, (start, cursor), cursor


def _command101_read_u32_list(payload, cursor, label):
    start = cursor
    count, cursor = _command101_read_i32(payload, cursor, label + ' count')
    if count < 0 or count > 4096 or cursor + count * 4 > len(payload):
        raise ValueError('command-101 invalid %s count: %d' % (label, count))
    values_start = cursor
    values = []
    for _ in range(count):
        value, cursor = _command101_read_u32(payload, cursor, label + ' item')
        values.append(value)
    return values, (start, cursor), cursor


def _command101_parse_profile_payload(payload):
    """Parse the 1.39 i_u0080u0080tuP -> x_ya_u0080F + NaLeUvx wire layout."""
    if not isinstance(payload, (bytes, bytearray)):
        raise ValueError('command-101 payload must be bytes')
    payload = bytes(payload)
    cursor = 0
    uid, cursor = _command101_read_u64(payload, cursor, 'UID')
    qwi, cursor = _command101_read_u32(payload, cursor, 'QWi')

    nickname, nickname_span, cursor = _command101_read_string(
        payload, cursor, 'nickname', decode=True
    )
    # x_ya_u0080F: My_x_u0081o (3 x int32), klifV_T (3 x int16),
    # bool + two bytes, then List<_WAg_u007F_> (count + 9 bytes per item).
    cursor += 12 + 6 + 3
    if cursor > len(payload):
        raise ValueError('command-101 truncated before equipment-entry count')
    wag_count, cursor = _command101_read_i32(payload, cursor, '_WAg list count')
    if wag_count < 0 or wag_count > 4096 or cursor + wag_count * 9 > len(payload):
        raise ValueError('command-101 invalid _WAg list count: %d' % wag_count)
    cursor += wag_count * 9

    # Remaining x_ya_u0080F scalar fields, followed by its final string.
    cursor += 1 + 4 + 4 + 1 + 2 + 1 + 4 + 1 + 1 + 4 + 2 + 2 + 4 + 4 + 1
    if cursor > len(payload):
        raise ValueError('command-101 truncated in x_ya_u0080F scalar fields')
    _tail_string, _tail_span, cursor = _command101_read_string(
        payload, cursor, 'x_ya tail string', decode=False
    )

    # Outer i_u0080u0080tuP field at +0x0c.
    outer_value, cursor = _command101_read_u32(payload, cursor, 'outer profile value')

    # NaLeUvx fields are sequentially serialized. These first four values are
    # the avatar ID, skin color, equipped clothing IDs and avatar skill IDs.
    avatar_offset = cursor
    avatar_id, cursor = _command101_read_u32(payload, cursor, 'avatar ID')
    skin_offset = cursor
    skin_color, cursor = _command101_read_u32(payload, cursor, 'skin color')
    clothes_ids, clothes_span, cursor = _command101_read_u32_list(
        payload, cursor, 'clothes'
    )
    skills_ids, skills_span, cursor = _command101_read_u32_list(
        payload, cursor, 'avatar skills'
    )

    # Remaining NaLeUvx fields: banner, head picture, clan, rank/level,
    # slots, pass flags, shows, profile label, and weapon-skin pairs.
    _banner, cursor = _command101_read_u32(payload, cursor, 'banner')
    _head_pic, cursor = _command101_read_u32(payload, cursor, 'head picture')
    _clan, _clan_span, cursor = _command101_read_string(
        payload, cursor, 'clan name', decode=False
    )
    _rank, cursor = _command101_read_u32(payload, cursor, 'rank')
    _level, cursor = _command101_read_u32(payload, cursor, 'level')
    _slots, _slots_span, cursor = _command101_read_u32_list(
        payload, cursor, 'profile slots'
    )
    cursor += 1
    _badge_count, cursor = _command101_read_u32(payload, cursor, 'badge count')
    _badge_id, cursor = _command101_read_u32(payload, cursor, 'badge ID')
    _pass_value, cursor = _command101_read_u32(payload, cursor, 'pass value')
    cursor += 1
    _shows, _shows_span, cursor = _command101_read_u32_list(
        payload, cursor, 'shows'
    )
    _profile_label, _label_span, cursor = _command101_read_string(
        payload, cursor, 'profile label', decode=False
    )
    _extra_value, cursor = _command101_read_u32(payload, cursor, 'extra profile value')
    _weapon_skin_pairs, _weapon_skin_span, cursor = _command101_read_u32_list(
        payload, cursor, 'weapon skin pairs'
    )
    _tail_value, cursor = _command101_read_u32(payload, cursor, 'profile tail')

    if cursor != len(payload):
        raise ValueError('command-101 profile parser consumed %d of %d bytes' % (
            cursor, len(payload)
        ))
    return {
        'uid': uid,
        'qwi': qwi,
        'nickname': nickname,
        'nickname_span': nickname_span,
        'outer_value': outer_value,
        'avatar_id': avatar_id,
        'avatar_span': (avatar_offset, avatar_offset + 4),
        'skin_color': skin_color,
        'skin_span': (skin_offset, skin_offset + 4),
        'clothes_ids': clothes_ids,
        'clothes_span': clothes_span,
        'skills_ids': skills_ids,
        'skills_span': skills_span,
        'payload_bytes': len(payload),
    }


def _rewrite_command101_profile_payload(payload, local_profile):
    before = _command101_parse_profile_payload(payload)
    if not isinstance(local_profile, dict):
        raise ValueError('saved local profile is unavailable')
    nickname = local_profile.get('nickname')
    if not isinstance(nickname, str) or not nickname.strip() or len(nickname.strip()) > 32:
        raise ValueError('saved local nickname is missing or invalid')
    nickname = nickname.strip()
    nickname_bytes = nickname.encode('utf-8')
    if len(nickname_bytes) > 128:
        raise ValueError('saved local nickname exceeds the 1.39 UTF-8 limit')

    avatar_value = local_profile.get('avatar_id', 0) or 102000004
    if not isinstance(avatar_value, int) or isinstance(avatar_value, bool):
        raise ValueError('saved local avatar ID is invalid')
    avatar_id = int(avatar_value)
    if avatar_id <= 0 or avatar_id > 0xffffffff:
        raise ValueError('saved local avatar ID is out of range')

    skin_value = local_profile.get('skin_color', 5)
    if not isinstance(skin_value, int) or isinstance(skin_value, bool):
        raise ValueError('saved local skin color is invalid')
    skin_color = int(skin_value)
    if skin_color < 0 or skin_color > 0xffffffff:
        raise ValueError('saved local skin color is out of range')

    equipment = local_profile.get('equipment')
    if not isinstance(equipment, dict):
        equipment = {}
    clothes_ids = equipment.get('clothes_ids', [0, 0, 0, 0])
    if not isinstance(clothes_ids, (list, tuple)) or len(clothes_ids) > 64:
        raise ValueError('saved local clothing selection is invalid')
    clothes_ids = list(clothes_ids)
    for item_id in clothes_ids:
        if (not isinstance(item_id, int) or isinstance(item_id, bool)
                or item_id < 0 or item_id > 0xffffffff):
            raise ValueError('saved local clothing item ID is invalid')

    replacements = [
        (before['clothes_span'], struct.pack('<i', len(clothes_ids)) +
         b''.join(struct.pack('<I', item_id) for item_id in clothes_ids)),
        (before['skin_span'], struct.pack('<I', skin_color)),
        (before['avatar_span'], struct.pack('<I', avatar_id)),
        (before['nickname_span'], struct.pack('<i', len(nickname_bytes)) + nickname_bytes),
    ]
    rewritten = bytearray(payload)
    for (start, end), replacement in sorted(replacements, key=lambda item: item[0][0], reverse=True):
        rewritten = rewritten[:start] + replacement + rewritten[end:]
    rewritten = bytes(rewritten)
    after = _command101_parse_profile_payload(rewritten)
    if (after['nickname'], after['avatar_id'], after['skin_color'], after['clothes_ids']) != (
            nickname, avatar_id, skin_color, clothes_ids):
        raise ValueError('command-101 profile rewrite round-trip mismatch')
    if after['uid'] != before['uid'] or after['qwi'] != before['qwi']:
        raise ValueError('command-101 profile rewrite changed UID or QWi')
    return rewritten, {
        'nickname_original': before['nickname'],
        'nickname_new': after['nickname'],
        'avatar_id_original': before['avatar_id'],
        'avatar_id_new': after['avatar_id'],
        'skin_color_original': before['skin_color'],
        'skin_color_new': after['skin_color'],
        'clothes_original': before['clothes_ids'],
        'clothes_new': after['clothes_ids'],
        'skills_unchanged': before['skills_ids'],
        'payload_bytes_original': len(payload),
        'payload_bytes_new': len(rewritten),
    }


def _rewrite_direct_pve_player_join_packet(packet, session_uid, local_profile=None):
    """Rewrite the captured direct-PvE join identity and saved local profile only."""
    if not isinstance(session_uid, int) or isinstance(session_uid, bool) or session_uid <= 0:
        raise ValueError('direct-PvE replay requires a positive authenticated session UID')
    original = parse_udp_packet(packet)
    if original['cmd'] != 101:
        return packet, None
    if original['flags'] != 1:
        raise ValueError('direct-PvE command 101 must be TEA-encrypted without compression')
    payload = original['payload']
    if len(payload) < 12:
        raise ValueError('direct-PvE command 101 payload is shorter than the identity fields')
    old_uid = int.from_bytes(payload[0:8], 'little')
    qwi = int.from_bytes(payload[8:12], 'little')
    if old_uid != 10980858:
        raise ValueError('command-101 captured UID mismatch: expected 10980858, got %d' % old_uid)
    if qwi != 16777217:
        raise ValueError('command-101 QWi mismatch: expected 16777217, got %d' % qwi)

    if local_profile is None:
        local_profile = load_local_profile()
    profile_payload, profile_details = _rewrite_command101_profile_payload(
        payload, local_profile
    )
    new_uid = session_uid
    rewritten_payload = struct.pack('<Q', new_uid) + profile_payload[8:]
    ciphertext = tea_encrypt(rewritten_payload, UDP_SECRET)
    rewritten = build_udp_packet(
        original['send_option'], original['cmd'], ciphertext,
        sequence_id=original['sequence_id'] or 0,
        order_id=original['order_id'] or 0,
        flags=original['flags'],
    )
    checked = parse_udp_packet(rewritten)
    if checked['payload'] != rewritten_payload:
        raise ValueError('command-101 rewrite TEA round-trip mismatch')
    if len(checked['payload']) != len(rewritten_payload):
        raise ValueError('command-101 rewrite payload length mismatch')
    checked_profile = _command101_parse_profile_payload(checked['payload'])
    if checked_profile['uid'] != session_uid or checked_profile['qwi'] != qwi:
        raise ValueError('command-101 rewrite did not preserve session ownership and QWi')
    if (checked['send_option'], checked['cmd'], checked['sequence_id'],
            checked['order_id'], checked['flags']) != (
            original['send_option'], original['cmd'], original['sequence_id'],
            original['order_id'], original['flags']):
        raise ValueError('command-101 rewrite changed transport header fields')
    if crc7(rewritten[2:]) != rewritten[1]:
        raise ValueError('command-101 rewrite CRC7 validation failed')

    import hashlib
    log('UDP direct-pve profile rewrite command=101 nickname_original=%r nickname_new=%r avatar_id_original=%d avatar_id_new=%d skin_color_original=%d skin_color_new=%d clothes_original=%s clothes_new=%s skills_unchanged=%s' % (
        profile_details['nickname_original'], profile_details['nickname_new'],
        profile_details['avatar_id_original'], profile_details['avatar_id_new'],
        profile_details['skin_color_original'], profile_details['skin_color_new'],
        profile_details['clothes_original'], profile_details['clothes_new'],
        profile_details['skills_unchanged'],
    ))
    log('UDP direct-pve rewrite command=101 seq=%s order=%s uid_original=%d session_uid=%d uid_new=%d qwi=%d payload_bytes_original=%d payload_bytes_new=%d wire_bytes_original=%d wire_bytes_new=%d crc7_original=%d crc7_new=%d packet_sha256=%s' % (
        original['sequence_id'], original['order_id'], old_uid, session_uid, new_uid, qwi,
        len(payload), len(rewritten_payload), len(packet), len(rewritten), packet[1], rewritten[1],
        hashlib.sha256(rewritten).hexdigest()
    ))
    return rewritten, {
        'command': 101, 'old_uid': old_uid, 'session_uid': session_uid,
        'new_uid': new_uid, 'qwi': qwi, 'sequence_id': original['sequence_id'],
        'order_id': original['order_id'], 'profile': profile_details,
    }



def _prepare_direct_pve_replay_stream(stream, session_uid, local_profile=None):
    """Preflight the complete stream and transform exactly one command-101 packet."""
    prepared = []
    rewritten_count = 0
    for delta_ms, packet in stream:
        header = _udp_replay_header(packet)
        if header is not None and header['cmd'] == 101:
            rewritten, _details = _rewrite_direct_pve_player_join_packet(packet, session_uid, local_profile)
            rewritten_count += 1
            prepared.append((delta_ms, rewritten))
        else:
            prepared.append((delta_ms, packet))
    if rewritten_count != 1:
        raise ValueError('direct-PvE stream must contain exactly one command-101 join packet; found %d' % rewritten_count)
    log('UDP direct-pve rewrite preflight complete: rewritten_packets=%d command=101 session_uid=%d movement_commands_107_143=unchanged' % (rewritten_count, session_uid))
    return prepared


def _replay_udp_stream(sock, addr, session, stream, label):
    start_time = time.monotonic()
    sent = 0
    completed = False
    try:
        if session.get('flow_type') == 'direct_pve':
            session_uid = _major_login_uid_for_client(addr[0])
            log('UDP direct-pve authenticated session identity: client_ip=%s uid=%d' % (addr[0], session_uid))
            local_profile = load_local_profile()
            stream = _prepare_direct_pve_replay_stream(stream, session_uid, local_profile)
        for delta_ms, packet in stream:
            if session.get('stop'):
                break
            # Ping replies must be generated from the live C2S SendTickCount.
            # Never replay a captured S2C ping response with a stale tick value.
            if (len(packet) >= 8 and packet[0] == 0x6c
                    and int.from_bytes(packet[3:5], 'little') == 3):
                log('UDP replay suppressed captured cmd=3 ping response at +%dms' % delta_ms)
                continue
            delay = (delta_ms / 1000.0) - (time.monotonic() - start_time)
            if delay > 0:
                time.sleep(delay)
            info = _udp_replay_header(packet)
            if info is not None:
                with session['lock']:
                    session['pending'][info['sequence_id']] = {
                        'packet': packet,
                        'last_sent': time.monotonic(),
                        'attempts': 0,
                    }
                    session['reliable_sent'] = session.get('reliable_sent', 0) + 1
            sock.sendto(packet, addr)
            sent += 1
        else:
            completed = True
        with session['lock']:
            pending_now = len(session['pending'])
            sent_reliable = session.get('reliable_sent', 0)
            acked_reliable = session.get('reliable_acked', 0)
            expired_reliable = session.get('reliable_expired', 0)
        log('UDP %s replay finished: sent=%d complete=%s reliable_sent=%d reliable_acked=%d reliable_pending=%d reliable_expired=%d' % (
            label, sent, completed, sent_reliable, acked_reliable, pending_now, expired_reliable
        ))
    except Exception:
        log('UDP %s replay failed: ' % label + traceback.format_exc())
    finally:
        session['stream_done'] = True
        if (completed and session.get('stage') in ('waiting', 'battle')
                and PVP_STAGE_TRACKER is not None):
            advanced = PVP_STAGE_TRACKER.mark_stream_complete(
                addr[0], session.get('match_generation', 0), session['stage']
            )
            log('UDP PvP stage completion: ip=%s stage=%s generation=%s advanced=%s' % (
                addr[0], session['stage'], session.get('match_generation', 0), advanced
            ))


def _resend_udp_pending(sock, session, now):
    resent = 0
    with session['lock']:
        for sequence_id, item in list(session['pending'].items()):
            if now - item['last_sent'] < 0.25:
                continue
            if item['attempts'] >= 3:
                del session['pending'][sequence_id]
                session['reliable_expired'] = session.get('reliable_expired', 0) + 1
                log('UDP RELIABLE expired seq=%d attempts=%d pending_now=%d' % (
                    sequence_id, item['attempts'], len(session['pending'])
                ))
                continue
            sock.sendto(item['packet'], session['addr'])
            item['last_sent'] = now
            item['attempts'] += 1
            resent += 1
    return resent


def udp_serve():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.05)
        sock.bind(('127.0.0.1', 10112))
        log('UDP match service listening 127.0.0.1:10112')
        sessions = {}
        while True:
            data = None
            addr = None
            try:
                data, addr = sock.recvfrom(65535)
            except socket.timeout:
                pass
            except Exception as exc:
                log('UDP receive error: %s' % exc)

            if data is not None and addr is not None:
                try:
                    packet = parse_udp_packet(data)
                    cmd = packet['cmd']
                    payload = packet['payload']
                    with PENDING_MATCH_MODE_LOCK:
                        pending_mode = PENDING_MATCH_MODE_BY_IP.get(addr[0])

                    if cmd == 1 and packet['send_option'] == 1:
                        session = sessions.get(addr)
                        if session is None or (
                            pending_mode is not None and
                            session.get('mode_value') != pending_mode
                        ) or (session is not None and session.get('stream_done')):
                            if session is not None:
                                session['stop'] = True
                            if pending_mode is None:
                                log('UDP HELLO from %s:%d without a pending TCP match mode' %
                                    (addr[0], addr[1]))
                                continue
                            session = make_udp_session(addr, pending_mode)
                            if session is None:
                                log('UDP HELLO ignored: no embedded streams for mode %s' %
                                    pending_mode)
                                continue
                            sessions[addr] = session
                        sock.sendto(UDP_ACK, addr)
                        sock.sendto(session['welcome'], addr)
                        log('UDP HELLO from %s:%d -> mode=%d flow=%s stage=%s' % (
                            addr[0], addr[1], session['mode_value'],
                            session['flow_type'], session['stage']
                        ))

                    elif cmd == 2:
                        session = sessions.get(addr)
                        if len(payload) == 6:
                            removed = _mark_udp_acks(session, payload) if session else 0
                            if removed:
                                with session['lock']:
                                    pending_now = len(session['pending'])
                                log('UDP ACK cleared=%d pending_now=%d' % (removed, pending_now))
                        elif len(payload) == 4:
                            # Legacy heartbeat form: echo the exact datagram and record server turnaround.
                            rx_ns = time.monotonic_ns()
                            if session is not None:
                                session['heartbeat_count'] = session.get('heartbeat_count', 0) + 1
                                heartbeat_no = session['heartbeat_count']
                            else:
                                heartbeat_no = 0
                            sock.sendto(data, addr)
                            tx_ns = time.monotonic_ns()
                            log('UDP HEARTBEAT cmd=2 n=%d payload=%s server_rx_ms=%.3f server_echo_ms=%.3f server_turnaround_ms=%.3f client_rtt_ms=client-measured' % (
                                heartbeat_no, payload.hex(), rx_ns / 1e6, tx_ns / 1e6,
                                (tx_ns - rx_ns) / 1e6
                            ))

                    elif cmd == 3:
                        # 1.39 C2S_UDP_Ping_Req and S2C_UDP_Ping_Res both carry
                        # the 4-byte SendTickCount. Echo it as the ping response.
                        if len(payload) != 4:
                            log('UDP PING rejected: cmd=3 payload_len=%d expected=4' % len(payload))
                        else:
                            send_tick = struct.unpack('<i', payload)[0]
                            rx_ns = time.monotonic_ns()
                            session = sessions.get(addr)
                            if session is not None:
                                session['ping_count'] = session.get('ping_count', 0) + 1
                                ping_no = session['ping_count']
                            else:
                                ping_no = 0
                            response = build_udp_packet(0, 3, payload)
                            sock.sendto(response, addr)
                            tx_ns = time.monotonic_ns()
                            log('UDP PING cmd=3 n=%d client_send_tick_ms=%d server_rx_ms=%.3f server_echo_ms=%.3f server_turnaround_ms=%.3f echoed_tick=%d client_rtt_ms=client-measured' % (
                                ping_no, send_tick, rx_ns / 1e6, tx_ns / 1e6,
                                (tx_ns - rx_ns) / 1e6, send_tick
                            ))

                    elif cmd == 100:
                        session = sessions.get(addr)
                        if session is None or (
                            pending_mode is not None and
                            session.get('mode_value') != pending_mode
                        ):
                            if session is not None:
                                session['stop'] = True
                            if pending_mode is None:
                                log('UDP cmd=100 ignored without a pending TCP match mode')
                                continue
                            session = make_udp_session(addr, pending_mode)
                            if session is None:
                                log('UDP cmd=100 ignored: no embedded streams for mode %s' %
                                    pending_mode)
                                continue
                            sessions[addr] = session

                        log('UDP cmd=100 mode=%d flow=%s stage=%s decrypted_len=%d packet_len=%d' % (
                            session['mode_value'], session['flow_type'], session['stage'],
                            len(payload), len(data)
                        ))
                        if len(data) != session['expected_cmd100_bytes']:
                            log('UDP mode=%d stage=%s packet length differs from capture: expected=%d actual=%d' % (
                                session['mode_value'], session['stage'],
                                session['expected_cmd100_bytes'], len(data)
                            ))
                        if not session['started']:
                            stream = session['stream']
                            label = session['label']
                            if stream:
                                session['started'] = True
                                threading.Thread(
                                    target=_replay_udp_stream,
                                    args=(sock, addr, session, stream, label),
                                    daemon=True,
                                ).start()
                                log('UDP started mode=%d %s replay: %d packets' % (
                                    session['mode_value'], label, len(stream)
                                ))
                            else:
                                log('UDP mode=%d %s replay data is not embedded' % (
                                    session['mode_value'], label
                                ))
                    else:
                        log('UDP client cmd=%d plaintext_len=%d' % (
                            cmd, len(payload)
                        ))
                except Exception as exc:
                    log('UDP packet rejected: %s' % exc)

            now = time.monotonic()
            for session in list(sessions.values()):
                _resend_udp_pending(sock, session, now)
    except Exception:
        log('UDP match server failed: ' + traceback.format_exc())


def _json_bytes(payload):
    return json.dumps(payload, separators=(',', ':')).encode('utf-8')


def parse_guest_grant_request(request_body):
    """Validate the observed OAuth form shape without trusting a client-supplied UID."""
    try:
        form = urllib.parse.parse_qs(
            request_body.decode('utf-8'), keep_blank_values=True, strict_parsing=False
        )
    except (UnicodeDecodeError, AttributeError):
        raise ValueError('guest grant body must be URL-encoded form data')
    response_type = (form.get('response_type') or [''])[0]
    client_type = (form.get('client_type') or [''])[0]
    if response_type != 'token':
        raise ValueError('unsupported response_type')
    if client_type != '2':
        raise ValueError('unsupported client_type')
    # uid/password are accepted as client-shape fields only. The supplied UID is
    # deliberately ignored: each install receives a locally generated identity.
    supplied_uid = (form.get('uid') or [''])[0]
    if len(supplied_uid) > 64:
        raise ValueError('uid field is too long')
    return {'client_type': 2, 'response_type': 'token'}


def _request_access_token(handler, request_body):
    authorization = handler.headers.get('Authorization', '')
    if authorization.lower().startswith('bearer '):
        return authorization[7:].strip()
    parsed = urllib.parse.urlsplit(handler.path)
    query = urllib.parse.parse_qs(parsed.query)
    token = (query.get('access_token') or query.get('token') or [None])[0]
    if token:
        return token
    if request_body:
        try:
            payload = json.loads(request_body.decode('utf-8'))
            if isinstance(payload, dict):
                return payload.get('access_token') or payload.get('token')
        except Exception:
            try:
                form = urllib.parse.parse_qs(request_body.decode('utf-8'))
                return (form.get('access_token') or form.get('token') or [None])[0]
            except Exception:
                pass
    return None


def rewrite_protobuf_varint_field(message, field_number, replacement):
    """Rewrite a top-level protobuf varint field while preserving all other wire bytes."""
    out = bytearray()
    pos = 0
    found = False
    while pos < len(message):
        start = pos
        tag, pos = _read_varint(message, pos)
        field, wire = tag >> 3, tag & 7
        tag_end = pos
        if wire == 0:
            _, pos = _read_varint(message, pos)
            if field == field_number:
                out.extend(message[start:tag_end])
                out.extend(_encode_varint(int(replacement)))
                found = True
            else:
                out.extend(message[start:pos])
        elif wire == 1:
            pos += 8
            if pos > len(message):
                raise ValueError('truncated protobuf fixed64')
            out.extend(message[start:pos])
        elif wire == 2:
            size, pos = _read_varint(message, pos)
            pos += size
            if pos > len(message):
                raise ValueError('truncated protobuf bytes')
            out.extend(message[start:pos])
        elif wire == 5:
            pos += 4
            if pos > len(message):
                raise ValueError('truncated protobuf fixed32')
            out.extend(message[start:pos])
        else:
            raise ValueError('unsupported protobuf wire type %d' % wire)
    if not found:
        raise ValueError('protobuf varint field %d not found' % field_number)
    return bytes(out)


def rewrite_nested_protobuf_varint(message, outer_field, inner_field, replacement):
    """Rewrite a varint in a known length-delimited nested protobuf field."""
    out = bytearray()
    pos = 0
    found = False
    while pos < len(message):
        start = pos
        tag, pos = _read_varint(message, pos)
        field, wire = tag >> 3, tag & 7
        tag_end = pos
        if wire == 0:
            _, pos = _read_varint(message, pos)
            out.extend(message[start:pos])
        elif wire == 1:
            pos += 8
            if pos > len(message): raise ValueError('truncated protobuf fixed64')
            out.extend(message[start:pos])
        elif wire == 2:
            size, pos = _read_varint(message, pos)
            payload = message[pos:pos + size]
            pos += size
            if pos > len(message): raise ValueError('truncated protobuf bytes')
            if field == outer_field:
                payload = rewrite_protobuf_varint_field(payload, inner_field, replacement)
                found = True
                out.extend(message[start:tag_end])
                out.extend(_encode_varint(len(payload)))
                out.extend(payload)
            else:
                out.extend(message[start:pos])
        elif wire == 5:
            pos += 4
            if pos > len(message): raise ValueError('truncated protobuf fixed32')
            out.extend(message[start:pos])
        else:
            raise ValueError('unsupported protobuf wire type %d' % wire)
    if not found:
        raise ValueError('nested protobuf field %d not found' % outer_field)
    return bytes(out)


class H(http.server.BaseHTTPRequestHandler):
    def _reply(self, body, code=200, content_type='application/octet-stream'):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _handle(self):
        path = self.path.split('?', 1)[0]
        length = int(self.headers.get('Content-Length') or 0)
        # Record routing only; never log request bodies, tokens, or nickname text.
        log('HTTP IN %s %s host=%s bytes=%d' % (
            self.command, path, self.headers.get('Host', ''), length
        ))
        request_body = self.rfile.read(length) if length else b''

        # One-shot protocol probe: preserve the existing empty HTTP 200 reply.
        # This route is called from the pre-match Zombie PvE weapon menu.
        if self.command.upper() == 'POST' and path == '/ChoosePVEPrimaryWeapon':
            log('HTTP BODY %s length=%d hex=%s' % (
                path, len(request_body), request_body.hex()
            ))
            self._reply(b'')
            return

        # Local OAuth guest identity: no captured credentials are replayed.
        if path == '/oauth/guest/token/grant' and self.command.upper() == 'POST':
            try:
                parse_guest_grant_request(request_body)
                response = _json_bytes(ACCOUNT_STORE.grant())
                self._reply(response, content_type='application/json; charset=utf-8')
                log('HTTP OAuth guest grant created_or_reused_local_account')
            except ValueError as exc:
                self._reply(_json_bytes({'code': 400, 'message': str(exc)}),
                            code=400, content_type='application/json; charset=utf-8')
                log('HTTP OAuth guest grant rejected request (%s)' % type(exc).__name__)
            except Exception as exc:
                log('HTTP OAuth guest grant failed (%s)' % type(exc).__name__)
                self._reply(_json_bytes({'code': 1, 'message': 'account_storage_error'}),
                            code=500, content_type='application/json; charset=utf-8')
            return

        if path == '/oauth/token/inspect' and self.command.upper() in ('GET', 'POST'):
            token = _request_access_token(self, request_body)
            inspected = ACCOUNT_STORE.inspect(token)
            if inspected is None:
                self._reply(_json_bytes({'code': 401, 'message': 'invalid_token'}),
                            code=401, content_type='application/json; charset=utf-8')
            else:
                self._reply(_json_bytes(inspected),
                            content_type='application/json; charset=utf-8')
            log('HTTP OAuth inspect accepted=%s' % (inspected is not None))
            return

        # The client metadata identifies RequestPlatformRegister(String nickname, UInt32 avatar_id)
        # and PlatformRegisterReq/Res. The exact command path remains device-trace pending.
        if self.command.upper() == 'POST' and path in ('/MajorRegister', '/PlatformRegister'):
            register_stage = "protobuf_parse"
            try:
                registration = parse_platform_register_request(request_body)
                register_stage = "guest_account_check"
                # The client sends no UID in PlatformRegisterReq (confirmed
                # fields: nickname/access_token/open_id/region/avatar/platform...).
                # Bind the one-time exception to the server-owned UID prepared
                # by the immediately preceding MajorLogin 404, not to stale
                # client credentials or a client-supplied identity.
                current = ACCOUNT_STORE.major_login()
                prepared = bool(
                    current
                    and current.get("needs_nickname")
                    and _pending_registration_matches(current.get("uid"))
                )
                if prepared:
                    log("HTTP %s accepted prepared first-registration uid=%d stale_access_token=%s stale_open_id=%s" % (
                        path, current["uid"],
                        registration["access_token"] != current["access_token"],
                        registration["open_id"] != current["open_id"],
                    ))
                else:
                    account = ACCOUNT_STORE.inspect(registration["access_token"])
                    if account is None:
                        raise ValueError("PlatformRegister access token does not match app-private guest account")
                    if account.get("open_id") != registration["open_id"]:
                        raise ValueError("PlatformRegister open_id does not match app-private guest account")
                register_stage = "profile_write"
                saved = save_local_profile(
                    registration["nickname"], registration.get("avatar_id", 0)
                )
                if saved and prepared:
                    _clear_pending_registration(current["uid"])
                response = build_platform_register_response(
                    saved,
                    "" if saved else "local profile storage unavailable",
                )
                log("HTTP %s nickname_length=%d saved=%s" % (path,
                    len(registration["nickname"]), saved
                ))
            except Exception as exc:
                response = build_platform_register_response(False, "invalid registration request")
                detail = ("invalid UTF-8 in registration protobuf"
                          if isinstance(exc, UnicodeError)
                          else (str(exc) or "no detail"))
                log("HTTP %s rejected stage=%s error=%s detail=%s" % (
                    path, register_stage, type(exc).__name__, detail[:180]
                ))
            self._reply(response)
            return

        if path == '/ChooseLoadout':
            profile = load_local_profile()
            if self.command.upper() == 'POST' and request_body:
                try:
                    request = parse_choose_loadout_request(request_body)
                    saved = update_local_profile_state("equipment", {
                        "clothes_ids": request["clothes_ids"],
                        "loadout_group_id": request["loadout_group_id"],
                    })
                    log("HTTP ChooseLoadout clothes_count=%d saved=%s" % (
                        len(request["clothes_ids"]), saved
                    ))
                    profile = load_local_profile()
                except Exception as exc:
                    log("HTTP ChooseLoadout rejected request (%s)" % type(exc).__name__)
            self._reply(build_local_choose_loadout_response(profile))
            return

        if self.command.upper() == 'POST' and path == '/SelectProfile':
            try:
                request = parse_select_profile_request(request_body)
                saved = update_local_profile_state("profile", request)
                profile = load_local_profile()
                response = build_local_select_profile_response(profile)
                log("HTTP SelectProfile saved=%s" % saved)
            except Exception as exc:
                log("HTTP SelectProfile rejected request (%s)" % type(exc).__name__)
                response = lookup_http_response(self.command, path) or b''
            self._reply(response)
            return

        # Temporary probe only: compare the client's POST path against the captured inventory.
        if self.command.upper() == 'POST' and path == '/GetBackpack':
            # One-shot diagnostic: match the captured inventory already served by the GET fallback.
            response = lookup_http_response('GET', '/GetBackpack')
            if response is None:
                log("DIAGNOSTIC GetBackpack captured route unavailable")
                self._reply(b'', code=502)
                return
            log("DIAGNOSTIC GetBackpack captured-inventory route ACTIVE bytes=%d" % len(response))
            self._reply(response)
            return

        if path == '/MajorLogin':
            account = ACCOUNT_STORE.major_login()
            if account is None:
                # A stale client-side OAuth token must not trap the client in a
                # MajorLogin/401 retry loop. Prepare an idempotent local grant,
                # then use the client's known 404/NewUser path so it requests
                # /oauth/guest/token/grant and receives this same account.
                _log_guest_account_store_status('MajorLogin-missing-account')
                try:
                    grant = ACCOUNT_STORE.grant()
                    _mark_pending_registration(grant['uid'])
                    log('HTTP MajorLogin prepared guest regrant uid=%d registration_window_seconds=600' % grant['uid'])
                except Exception as exc:
                    log('HTTP MajorLogin guest regrant failed (%s)' % type(exc).__name__)
                    self._reply(b'', code=500)
                    return
                self._reply(b'', code=404)
                log('HTTP MajorLogin returned NewUser 404 to restart guest grant')
                return
            # The 1.39 client treats HTTP 404 as PropID_LoginRetNewUser.
            # Scope that signal to this install's first login only; returning
            # accounts must continue through the normal HTTP-200 protobuf path.
            if account.get('needs_nickname'):
                _mark_pending_registration(account['uid'])
                self._reply(b'', code=404)
                log('HTTP MajorLogin new guest uid=%d returned NewUser 404; registration window opened' % account['uid'])
                return
            body = lookup_http_response(self.command, path)
            if body is None:
                self._reply(b'', code=502)
                return
            try:
                body = rewrite_protobuf_varint_field(body, 1, account['uid'])
                body = rewrite_protobuf_string_field(body, 8, account['session_token'])
                body = rewrite_major_login_server_url(body)
            except Exception as exc:
                log('HTTP MajorLogin account rewrite failed (%s)' % type(exc).__name__)
                self._reply(b'', code=502)
                return
            _write_highfps_probe('MajorLogin', account)
            _remember_major_login_uid(self.client_address[0], account['uid'])
            self._reply(body, content_type='application/octet-stream')
            log('HTTP MajorLogin served local uid=%d needs_nickname=%s' % (
                account['uid'], account['needs_nickname']))
            return

        body = lookup_http_response(self.command, path)
        if body is None:
            log('HTTP UNKNOWN %s %s' % (self.command, path))
            self._reply(b'')
        else:
            if path == '/MajorLogin':
                try:
                    body = rewrite_major_login_server_url(body)
                    log('HTTP MajorLogin server_url redirected to local HTTP service')
                except Exception as exc:
                    log('HTTP MajorLogin server_url rewrite failed (%s)' % type(exc).__name__)
                    # Never leak the captured public endpoint when local redirection fails.
                    self._reply(b'', code=502)
                    return
            profile = load_local_profile()
            if path == "/GetLoginData":
                try:
                    account = ACCOUNT_STORE.major_login()
                    if account is not None:
                        body = rewrite_protobuf_varint_field(body, 1, account["uid"])
                        body = rewrite_nested_protobuf_varint(body, 35, 1, account["uid"])
                    # Empty nickname is intentional on first login: let the original
                    # 1.39 client present its own name-creation screen.
                    body = rewrite_protobuf_string_field(body, 4, profile.get("nickname", ""))
                except Exception as exc:
                    log("HTTP GetLoginData local account rewrite failed (%s)" % type(exc).__name__)
                    self._reply(b'', code=502)
                    return
            is_json = body.lstrip().startswith((b'{', b'['))
            content_type = ('application/json; charset=utf-8'
                            if is_json else 'application/octet-stream')
            log('HTTP OK %s %s (%d bytes)' % (self.command, path, len(body)))
            self._reply(body, content_type=content_type)

    do_GET = _handle
    do_POST = _handle
    def log_message(self, *a):
        pass

def parse_main_tcp_buffer(buf):
    """Split main lobby TCP frames and respondable keepalives without losing partial data."""
    events = []
    while buf:
        if buf[0] == 2:
            if len(buf) < 2:
                break
            if buf[:2] != b'\x02\x01':
                raise ValueError('unknown main TCP control frame: %s' % buf[:2].hex())
            events.append(('keepalive', b'\x02'))
            buf = buf[2:]
            continue
        if len(buf) < 6:
            break
        length = int.from_bytes(buf[2:6], 'big')
        if length > 1024 * 1024:
            raise ValueError('main TCP frame length out of range: %d' % length)
        if len(buf) < 6 + length:
            break
        events.append(('frame', buf[:6 + length]))
        buf = buf[6 + length:]
    return events, buf


def tcp_conn(conn):
    buf = b''
    idx = 0
    send_lock = threading.Lock()
    schedule_stop = threading.Event()
    schedule_thread = None
    try:
        try:
            client_ip = conn.getpeername()[0]
        except Exception:
            client_ip = 'unknown'
        while True:
            data = conn.recv(65536)
            if not data:
                break
            buf += data
            events, buf = parse_main_tcp_buffer(buf)
            for event_type, payload in events:
                if event_type == 'keepalive':
                    with send_lock:
                        conn.sendall(payload)
                    log('TCP keepalive 0201 -> ACK 02')
                    continue
                frame = payload

                # Captured match-start request: six-byte client envelope + 99-byte body.
                if frame[:2] == b'\x03\x01' and len(frame) == 105:
                    if parse_client_match_start is None:
                        log('TCP match request: protobuf parser unavailable; no replay')
                        idx += 1
                        continue
                    try:
                        mode_value = parse_client_match_start(frame)['mode_value']
                    except Exception as exc:
                        log('TCP match request rejected: %s' % exc)
                        idx += 1
                        continue

                    # A later mode request on this connection supersedes the earlier one.
                    schedule_stop.set()
                    schedule_stop = threading.Event()
                    schedule = MODE_TCP_SCHEDULES.get(mode_value)
                    if schedule:
                        with PENDING_MATCH_MODE_LOCK:
                            PENDING_MATCH_MODE_BY_IP[client_ip] = mode_value
                            if PVP_STAGE_TRACKER is not None:
                                generation = PVP_STAGE_TRACKER.begin_match(client_ip)
                            else:
                                generation = 0
                        schedule_start = time.monotonic()
                        schedule_thread = threading.Thread(
                            target=send_mode_tcp_schedule,
                            args=(conn, schedule, schedule_start, schedule_stop, send_lock),
                            daemon=True,
                        )
                        schedule_thread.start()
                        log('TCP match mode=%d generation=%d -> timed schedule (%d frames)' %
                            (mode_value, generation, len(schedule)))
                    else:
                        with PENDING_MATCH_MODE_LOCK:
                            PENDING_MATCH_MODE_BY_IP.pop(client_ip, None)
                        log('TCP match mode=%d is not captured; no cross-mode replay' %
                            mode_value)
                    idx += 1
                    continue

                if idx < len(CONV):
                    log('TCP in cmd=%d -> replay #%d (%d frames)' % (frame[0], idx, len(CONV[idx]['replies'])))
                    for h in CONV[idx]['replies']:
                        reply = bytes.fromhex(h)
                        # Keepalive ACKs are generated per incoming 0201 event.
                        if reply == b'\x02':
                            continue
                        with send_lock:
                            conn.sendall(reply)
                    idx += 1
                else:
                    log('TCP in cmd=%d -> no more replay' % frame[0])
    except Exception as e:
        log('TCP error %s' % e)
    finally:
        schedule_stop.set()
        conn.close()

def tcp_serve():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('127.0.0.1', 10701))
        s.listen(5)
        log('TCP listening 127.0.0.1:10701')
        while True:
            c, peer = s.accept()
            log('TCP accepted peer=%s:%s' % (peer[0], peer[1]))
            threading.Thread(target=tcp_conn, args=(c,), daemon=True).start()
    except Exception:
        log('TCP server failed: ' + traceback.format_exc())

def process_aux_tcp_buffer(buf):
    """Process the observed 1.39 auxiliary TCP framing on port 10702."""
    replies = []
    while buf:
        # Captured keepalive: client sends 02 01; server answers with 02.
        if len(buf) >= 2 and buf[:2] == b'\x02\x01':
            buf = buf[2:]
            replies.append(b'\x02')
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
            replies.append(b'\x02\x01\x00\x00\x00\x00')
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
            c, peer = s.accept()
            log('AUX TCP accepted peer=%s:%s' % (peer[0], peer[1]))
            threading.Thread(target=aux_tcp_conn, args=(c,), daemon=True).start()
    except Exception:
        log('AUX TCP server failed: ' + traceback.format_exc())


_START_REGISTRY_KEY = '_privateparty_srv139_start_registry'
_START_REGISTRY = getattr(builtins, _START_REGISTRY_KEY, None)
if not isinstance(_START_REGISTRY, dict) or 'lock' not in _START_REGISTRY:
    _START_REGISTRY = {
        'lock': threading.Lock(),
        'attempted': False,
        'http_server': None,
    }
    setattr(builtins, _START_REGISTRY_KEY, _START_REGISTRY)
_HTTP_SERVER = _START_REGISTRY.get('http_server')


def start(*args, **kwargs):
    """Start listeners once per Python process, even if this module is imported under aliases."""
    global _HTTP_SERVER
    with _START_REGISTRY['lock']:
        if _START_REGISTRY['attempted']:
            log('start() ignored: process-wide local services already started')
            return _START_REGISTRY.get('http_server')
        _START_REGISTRY['attempted'] = True
        log('start() called, args=%d' % len(args))
        _write_highfps_probe('server_boot', _stored_highfps_account(), args)
        try:
            _HTTP_SERVER = http.server.ThreadingHTTPServer(('127.0.0.1', 8088), H)
            _START_REGISTRY['http_server'] = _HTTP_SERVER
            threading.Thread(target=_HTTP_SERVER.serve_forever, daemon=True).start()
            log('HTTP listening 127.0.0.1:8088')
        except Exception:
            log('HTTP server failed: ' + traceback.format_exc())
            _HTTP_SERVER = None
            _START_REGISTRY['http_server'] = None
        threading.Thread(target=tcp_serve, daemon=True).start()
        threading.Thread(target=aux_tcp_serve, daemon=True).start()
        threading.Thread(target=udp_serve, daemon=True).start()
        return _HTTP_SERVER
