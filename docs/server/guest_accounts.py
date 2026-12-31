"""Durable local guest accounts for the offline 1.39 service."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

_DEFAULT_SCOPE = ["get_user_info", "get_friends", "payment", "send_request"]
_LOCK = threading.RLock()


class GuestAccountStore:
    def __init__(self, path):
        candidates = path if isinstance(path, (list, tuple)) else [path]
        self.paths = list(dict.fromkeys(Path(candidate) for candidate in candidates))
        if not self.paths:
            raise ValueError("at least one account-store path is required")
        self.path = self.paths[0]

    def _read(self):
        """Read the best available account file, preferring a valid unexpired identity."""
        fallback_data = {}
        fallback_path = None
        expired_data = None
        expired_path = None
        now = int(time.time())
        for path in self.paths:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    continue
            except (OSError, ValueError, TypeError):
                continue
            account = data.get("account")
            if self._valid_account(account):
                if int(account["expiry_time"]) > now:
                    self.path = path
                    return data
                if expired_data is None:
                    expired_data, expired_path = data, path
            elif fallback_path is None:
                fallback_data, fallback_path = data, path
        if expired_path is not None:
            self.path = expired_path
            return expired_data
        if fallback_path is not None:
            self.path = fallback_path
            return fallback_data
        self.path = self.paths[0]
        return {}

    def _write(self, data):
        """Atomically write to the current store path, falling back to the next app-private path."""
        ordered = [self.path] + [path for path in self.paths if path != self.path]
        last_error = None
        for path in ordered:
            tmp = path.with_name(path.name + ".tmp")
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp.write_text(
                    json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8",
                )
                os.replace(str(tmp), str(path))
                self.path = path
                return
            except Exception as exc:
                last_error = exc
                try:
                    if tmp.exists():
                        tmp.unlink()
                except Exception:
                    pass
        if last_error is not None:
            raise last_error
        raise OSError("no writable guest-account path")

    def diagnostics(self, now=None):
        """Return path/format health without exposing account credentials."""
        current = int(time.time() if now is None else now)
        result = []
        for path in self.paths:
            exists = path.is_file()
            data = {}
            if exists:
                try:
                    loaded = json.loads(path.read_text(encoding="utf-8"))
                    data = loaded if isinstance(loaded, dict) else {}
                except (OSError, ValueError, TypeError):
                    data = {}
            account = data.get("account")
            valid = self._valid_account(account)
            expiry = account.get("expiry_time") if isinstance(account, dict) else None
            result.append({
                "path": str(path),
                "exists": exists,
                "bytes": path.stat().st_size if exists else 0,
                "valid": valid,
                "unexpired": bool(valid and int(expiry) > current),
            })
        return result

    def grant(self, now=None):
        """Create once per install; repeated grant requests are idempotent."""
        current = int(time.time() if now is None else now)
        with _LOCK:
            data = self._read()
            account = data.get("account")
            account_is_valid = self._valid_account(account)
            if not account_is_valid or int(account.get("expiry_time", 0)) <= current:
                account = {
                    "uid": account["uid"] if account_is_valid else secrets.randbelow(800000000) + 100000000,
                    "open_id": account["open_id"] if account_is_valid else secrets.token_hex(16),
                    "access_token": secrets.token_hex(32),
                    "refresh_token": secrets.token_hex(32),
                    "session_secret": secrets.token_hex(32),
                    "create_time": current,
                    "expiry_time": current + 15 * 24 * 60 * 60,
                    "refresh_expiry_time": current + 30 * 24 * 60 * 60,
                    "expires_in": 15 * 24 * 60 * 60,
                    "token_type": "Bearer",
                    "main_active_platform": 4,
                    "platform": 4,
                    "app_id": 100067,
                    "scope": list(_DEFAULT_SCOPE),
                    "login_type": 2,
                    "login_platform": 4,
                }
                data["account"] = account
                self._write(data)
            return self._grant_response(account)

    @staticmethod
    def _valid_account(account):
        def is_hex(value, length):
            if not isinstance(value, str) or len(value) != length:
                return False
            try:
                bytes.fromhex(value)
                return True
            except ValueError:
                return False

        expiry = account.get("expiry_time") if isinstance(account, dict) else None
        refresh_expiry = account.get("refresh_expiry_time") if isinstance(account, dict) else None
        return (
            isinstance(account, dict)
            and isinstance(account.get("uid"), int)
            and not isinstance(account.get("uid"), bool)
            and account["uid"] > 0
            and is_hex(account.get("open_id"), 32)
            and is_hex(account.get("access_token"), 64)
            and is_hex(account.get("refresh_token"), 64)
            and is_hex(account.get("session_secret"), 64)
            and isinstance(expiry, int)
            and not isinstance(expiry, bool)
            and expiry > 0
            and isinstance(refresh_expiry, int)
            and not isinstance(refresh_expiry, bool)
            and refresh_expiry >= expiry
        )

    @staticmethod
    def _grant_response(account):
        return {"code": 0, **{key: account[key] for key in (
            "uid", "open_id", "access_token", "refresh_token", "expiry_time",
            "refresh_expiry_time", "expires_in", "token_type",
            "main_active_platform", "platform", "create_time", "scope")}}

    def inspect(self, access_token, now=None):
        current = int(time.time() if now is None else now)
        with _LOCK:
            account = self._read().get("account")
            if (not self._valid_account(account)
                    or not isinstance(access_token, str)
                    or not secrets.compare_digest(access_token, account["access_token"])
                    or int(account.get("expiry_time", 0)) <= current):
                return None
            return {key: account[key] for key in (
                "expiry_time", "uid", "open_id", "main_active_platform", "app_id",
                "platform", "create_time", "scope", "login_type", "login_platform")}

    def major_login(self):
        with _LOCK:
            data = self._read()
            account = data.get("account")
            if (not self._valid_account(account)
                    or int(account.get("expiry_time", 0)) <= int(time.time())):
                return None
            profile = data.get("profile") if isinstance(data.get("profile"), dict) else {}
            nickname = data.get("nickname", profile.get("nickname", ""))
            equipment = data.get("equipment") if isinstance(data.get("equipment"), dict) else {}
            identity = {
                "apk_signature": "a562cd3b55fcdc550f7acd862f8a21bc",
                "avatar_id": int(data.get("avatar_id", 102000004) or 102000004),
                "banner_id": int(profile.get("banner_id", 901000009) or 901000009),
                "client_version": "1.39.0",
                "clothes": equipment.get("clothes_ids", [203000001, 204000001, 205000001, 211000000]),
                "head_pic": int(profile.get("head_pic_id", 902000004) or 902000004),
                "exp": int(account.get("expiry_time", int(time.time()) + 900)),
                "iat": int(time.time()),
                "jti": secrets.token_hex(16),
                "lms": int(time.time() * 1000),
                "nickname": nickname,
                "pp": True,
                "skin_color": 5,
                "uid": account["uid"],
            }
            header = {"alg": "HS256", "typ": "JWT"}
            encode = lambda value: base64.urlsafe_b64encode(
                json.dumps(value, separators=(",", ":")).encode("utf-8")
            ).rstrip(b"=").decode("ascii")
            unsigned = encode(header) + "." + encode(identity)
            signature = hmac.new(
                bytes.fromhex(account["session_secret"]), unsigned.encode("ascii"), hashlib.sha256
            ).digest()
            session_token = unsigned + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")
            account["session_token"] = session_token
            data["account"] = account
            self._write(data)
            return {
                "uid": account["uid"],
                "open_id": account["open_id"],
                "access_token": account["access_token"],
                "session_token": session_token,
                "nickname": nickname,
                "needs_nickname": not bool(nickname),
            }

    def save_profile(self, nickname=None, purchases=None):
        with _LOCK:
            data = self._read()
            if not self._valid_account(data.get("account")):
                raise ValueError("guest account has not been granted")
            profile = data.setdefault("profile", {})
            if not isinstance(profile, dict):
                profile = data["profile"] = {}
            if nickname is not None:
                if not isinstance(nickname, str) or not nickname.strip() or len(nickname.strip()) > 32:
                    raise ValueError("nickname must contain 1..32 characters")
                data["nickname"] = nickname.strip()
                profile.pop("nickname", None)
            if purchases is not None:
                if not isinstance(purchases, dict):
                    raise ValueError("purchases must be an object")
                profile.setdefault("purchases", {}).update(purchases)
            self._write(data)
            return profile

    def snapshot(self):
        with _LOCK:
            return self._read()
