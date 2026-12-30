#!/usr/bin/env python3
"""PC integration smoke test: grant -> inspect -> MajorLogin -> persist -> relaunch."""
import json
import tempfile
from pathlib import Path
from guest_accounts import GuestAccountStore


def main():
    with tempfile.TemporaryDirectory(prefix="pp-guest-") as tmp:
        account_file = Path(tmp) / "privateparty-profile.json"
        store = GuestAccountStore(account_file)

        grant = store.grant(now=1_800_000_000)
        assert grant["code"] == 0
        assert grant["expiry_time"] > 1_800_000_000
        assert grant["refresh_expiry_time"] > grant["expiry_time"]
        print("GRANT: created uid=%d open_id=%s access_token_len=%d refresh_token_len=%d" % (
            grant["uid"], grant["open_id"], len(grant["access_token"]), len(grant["refresh_token"])))

        inspected = store.inspect(grant["access_token"], now=1_800_000_001)
        assert inspected and inspected["uid"] == grant["uid"]
        assert store.inspect("not-a-valid-token", now=1_800_000_001) is None
        print("INSPECT: accepted stored token; rejected unknown token; uid=%d" % inspected["uid"])

        login = store.major_login()
        assert login and login["uid"] == grant["uid"] and login["needs_nickname"]
        assert len(login["session_token"].split(".")) == 3
        import base64
        claims_part = login["session_token"].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(claims_part + "=" * (-len(claims_part) % 4)))
        assert claims["uid"] == grant["uid"] and claims["nickname"] == ""
        assert claims["client_version"] == "1.39.0" and "head_pic" in claims
        assert set(claims) == {
            "apk_signature", "avatar_id", "banner_id", "client_version", "clothes",
            "exp", "head_pic", "iat", "jti", "lms", "nickname", "pp",
            "skin_color", "uid"}
        assert claims["exp"] > claims["iat"]
        print("MAJORLOGIN: uid=%d needs_nickname=%s; 1.39.0 HS256 session JWT generated" % (
            login["uid"], login["needs_nickname"]))

        store.save_profile(nickname="OfflineGuest", purchases={"coins": 250, "owned_items": [101]})
        saved = store.snapshot()
        safe = json.loads(json.dumps(saved))
        safe["account"]["access_token"] = "<redacted>"
        safe["account"]["refresh_token"] = "<redacted>"
        safe["account"]["session_secret"] = "<redacted>"
        safe["account"]["session_token"] = "<redacted>"
        print("ACCOUNT FILE:")
        print(json.dumps(safe, indent=2, sort_keys=True))

        relaunched = GuestAccountStore(account_file)
        grant_again = relaunched.grant(now=1_800_000_100)
        login_again = relaunched.major_login()
        assert grant_again["uid"] == grant["uid"]
        assert grant_again["access_token"] == grant["access_token"]
        assert login_again["nickname"] == "OfflineGuest"
        assert relaunched.snapshot()["profile"]["purchases"] == {"coins": 250, "owned_items": [101]}
        print("RELAUNCH: same uid=%d; same access token; nickname=%s; purchases persisted" % (
            login_again["uid"], login_again["nickname"]))
        print("PASS: grant -> inspect -> MajorLogin -> save -> relaunch")


if __name__ == "__main__":
    main()
