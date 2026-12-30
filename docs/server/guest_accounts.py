"""Durable local guest accounts for the offline 1.39 service."""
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
        self.path = Path(path)

    def _read(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def _write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(str(tmp), str(self.path))

    def grant(self, now=None):
        """Create once per install; repeated grant requests are idempotent."""
        current = int(time.time() if now is None else now)
        with _LOCK:
            data = self._read()
            account = data.get("account")
            if not self._valid_account(account):
                account = {
                    "uid": secrets.randbelow(800000000) + 100000000,
                    "open_id": secrets.token_hex(16),
                    "access_token": secrets.token_hex(32),
                    "refresh_token": secrets.token_hex(32),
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
        return (isinstance(account, dict)
                and isinstance(account.get("uid"), int)
                and isinstance(account.get("open_id"), str)
                and len(account["open_id"]) == 32
                and isinstance(account.get("access_token"), str)
                and len(account["access_token"]) == 64
                and isinstance(account.get("refresh_token"), str)
                and len(account["refresh_token"]) == 64)

    @staticmethod
    def _grant_response(account):
        return {key: account[key] for key in (
            "uid", "open_id", "access_token", "refresh_token", "expiry_time",
            "refresh_expiry_time", "expires_in", "token_type", "main_active_platform",
            "platform", "create_time", "scope")} | {"code": 0}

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
            if not self._valid_account(account):
                return None
            profile = data.get("profile") if isinstance(data.get("profile"), dict) else {}
            nickname = data.get("nickname", profile.get("nickname", ""))
            return {
                "uid": account["uid"],
                "open_id": account["open_id"],
                "access_token": account["access_token"],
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
