#!/usr/bin/env python3
from __future__ import annotations

import base64
import json
import builtins
import io
import sys
import struct
import threading
from unittest import mock
import tempfile
import types
import unittest
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "server"))


def _test_command101_payload(uid=10980858, qwi=16777217, nickname="NeymarBBJr",
                             avatar_id=102000012, clothes=None, skills=None):
    if clothes is None:
        clothes = [203000000, 204000000, 200000000, 200000000]
    if skills is None:
        skills = [1506]
    out = bytearray()
    pack_string = lambda value: struct.pack("<i", len(value.encode("utf-8"))) + value.encode("utf-8")
    pack_list = lambda values: struct.pack("<i", len(values)) + b"".join(
        struct.pack("<I", value) for value in values
    )
    out += struct.pack("<Q", uid) + struct.pack("<I", qwi)
    out += pack_string(nickname)
    out += struct.pack("<3i", 26194, 550, 5525)
    out += struct.pack("<3h", -92, 0, -40)
    out += b"\x00\x00\x00"
    out += struct.pack("<i", 0)  # _WAg list
    out += struct.pack("<BIIBHBIBBIHHIIB",
                       0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    out += pack_string("capture-tag")
    out += struct.pack("<I", 0)  # outer i_u0080u0080tuP uint
    out += struct.pack("<II", avatar_id, 5)
    out += pack_list(clothes)
    out += pack_list(skills)
    out += struct.pack("<II", 901000006, 902000196)
    out += pack_string("test-clan")
    out += struct.pack("<II", 1, 5)
    out += pack_list([903000008, 904000005])
    out += b"\x00"
    out += struct.pack("<III", 124, 1001000017, 0)
    out += b"\x01"
    out += pack_list([907001614, 904000005])
    out += pack_string("")
    out += struct.pack("<I", 0)
    out += pack_list([903000008, 904000005])
    out += struct.pack("<I", 0)
    return bytes(out)


class AuxiliaryTcpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        login_b64 = (ROOT / "docs/server/login_data_local.b64").read_text().strip()
        fake = types.ModuleType("replies_data")
        fake.DATA = json.loads(
            (ROOT / "docs/server/replies.json").read_text(encoding="utf-8")
        )
        fake.LOGIN_DATA_B64 = login_b64
        fake.TCP_CONV_B64 = (ROOT / "docs/server/tcp_conv.b64").read_text().strip()
        sys.modules["replies_data"] = fake

        import os
        original_isdir = os.path.isdir
        os.path.isdir = lambda _path: True
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "srv139_under_test", ROOT / "docs/server/srv_139.py"
            )
            cls.srv = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.srv)
        finally:
            os.path.isdir = original_isdir
        cls.srv.log = lambda _message: None


    def test_direct_pve_replay_rewrites_command101_identity_and_saved_profile(self):
        session_uid = 875943804
        payload = _test_command101_payload()
        encrypted = self.srv.tea_encrypt(payload, self.srv.UDP_SECRET)
        join = self.srv.build_udp_packet(
            2, 101, encrypted, sequence_id=3, order_id=2, flags=1
        )
        match_registration = self.srv.build_udp_packet(
            2, 107, b"match-registration-unchanged",
            sequence_id=4, order_id=3, flags=0
        )
        movement = self.srv.build_udp_packet(
            2, 143, b"movement-unchanged",
            sequence_id=5, order_id=4, flags=0
        )
        local_profile = {
            "nickname": "OfflineGuest",
            "avatar_id": 102000004,
            "equipment": {"clothes_ids": [0, 0, 0, 0]},
        }
        stream = [(352, join), (400, match_registration), (450, movement)]
        messages = []
        self.srv.log = messages.append

        prepared = self.srv._prepare_direct_pve_replay_stream(
            stream, session_uid, local_profile
        )

        self.assertEqual([delta for delta, _ in prepared], [352, 400, 450])
        rewritten_join = prepared[0][1]
        decoded = self.srv.parse_udp_packet(rewritten_join)
        self.assertEqual(decoded["cmd"], 101)
        self.assertEqual(int.from_bytes(decoded["payload"][:8], "little"), session_uid)
        self.assertEqual(int.from_bytes(decoded["payload"][8:12], "little"), 16777217)
        before = self.srv._command101_parse_profile_payload(payload)
        after = self.srv._command101_parse_profile_payload(decoded["payload"])
        self.assertEqual(before["nickname"], "NeymarBBJr")
        self.assertEqual(before["avatar_id"], 102000012)
        self.assertEqual(before["clothes_ids"], [203000000, 204000000, 200000000, 200000000])
        self.assertEqual(after["nickname"], "OfflineGuest")
        self.assertEqual(after["avatar_id"], 102000004)
        self.assertEqual(after["skin_color"], 5)
        self.assertEqual(after["clothes_ids"], [0, 0, 0, 0])
        self.assertEqual(after["skills_ids"], before["skills_ids"])
        self.assertEqual(len(decoded["payload"]), len(payload) + 2)
        self.assertEqual(prepared[1][1], match_registration)
        self.assertEqual(prepared[2][1], movement)
        self.assertEqual(self.srv.crc7(rewritten_join[2:]), rewritten_join[1])
        self.assertTrue(any(
            "nickname_original='NeymarBBJr' nickname_new='OfflineGuest'" in line
            for line in messages
        ))
        self.assertTrue(any(
            "avatar_id_original=102000012 avatar_id_new=102000004" in line
            for line in messages
        ))
        self.assertTrue(any(
            "uid_original=10980858 session_uid=875943804 uid_new=875943804" in line
            for line in messages
        ))
        self.assertTrue(any(
            "rewritten_packets=1 command=101 session_uid=875943804" in line
            for line in messages
        ))

    def test_command101_profile_rewrite_rejects_missing_saved_nickname(self):
        payload = _test_command101_payload()
        with self.assertRaisesRegex(ValueError, "saved local nickname"):
            self.srv._rewrite_command101_profile_payload(
                payload, {"nickname": "", "avatar_id": 102000004,
                          "equipment": {"clothes_ids": [0, 0, 0, 0]}}
            )

    def test_command101_profile_parser_rejects_truncated_payload(self):
        with self.assertRaisesRegex(ValueError, "truncated"):
            self.srv._command101_parse_profile_payload(_test_command101_payload()[:-3])



    def test_direct_pve_replay_requires_authenticated_major_login_uid(self):
        with self.assertRaisesRegex(ValueError, "no authenticated MajorLogin UID"):
            self.srv._major_login_uid_for_client("127.0.0.77")
        with self.assertRaisesRegex(ValueError, "positive authenticated session UID"):
            self.srv._rewrite_direct_pve_player_join_packet(b"", 0)

    def test_major_login_uid_is_bound_to_client_ip(self):
        self.srv._ACTIVE_MAJOR_LOGIN_UIDS.clear()
        self.srv._remember_major_login_uid("127.0.0.1", 566042909)
        self.assertEqual(self.srv._major_login_uid_for_client("127.0.0.1"), 566042909)
        with self.assertRaisesRegex(ValueError, "no authenticated MajorLogin UID"):
            self.srv._major_login_uid_for_client("127.0.0.2")
        self.srv._ACTIVE_MAJOR_LOGIN_UIDS.clear()

    def test_direct_pve_rewrite_rejects_unexpected_uid_and_wrong_join_count(self):
        payload = struct.pack("<Q", 12345678) + struct.pack("<I", 16777217) + bytes(543)
        encrypted = self.srv.tea_encrypt(payload, self.srv.UDP_SECRET)
        bad_join = self.srv.build_udp_packet(
            2, 101, encrypted, sequence_id=3, order_id=2, flags=1
        )
        with self.assertRaisesRegex(ValueError, "captured UID mismatch"):
            self.srv._prepare_direct_pve_replay_stream([(352, bad_join)], 566042909)
        non_join = self.srv.build_udp_packet(2, 143, b"movement", sequence_id=4)
        with self.assertRaisesRegex(ValueError, "exactly one command-101"):
            self.srv._prepare_direct_pve_replay_stream([(450, non_join)], 566042909)

    def test_highfps_probe_writes_three_int_keys_to_unity_playerprefs(self):
        class FakeEditor:
            def __init__(self, prefs):
                self.prefs = prefs
                self.pending = {}

            def putInt(self, key, value):
                self.pending[key] = int(value)
                return self

            def commit(self):
                self.prefs.values.update(self.pending)
                return True

        class FakePrefs:
            def __init__(self):
                self.values = {}

            def edit(self):
                return FakeEditor(self)

            def getInt(self, key, default):
                return self.values.get(key, default)

        class FakeContext:
            def __init__(self):
                self.prefs = FakePrefs()

            def getApplicationContext(self):
                return self

            def getPackageName(self):
                return "com.dts.freefireth"

            def getSharedPreferences(self, name, mode):
                self.asserted_name = name
                self.asserted_mode = mode
                return self.prefs

        context = FakeContext()
        messages = []
        self.srv._highfps_android_context = lambda _args=(): context
        self.srv.log = messages.append
        account = {"uid": 824815179, "open_id": "0123456789abcdef0123456789abcdef"}
        self.assertTrue(self.srv._write_highfps_probe("test", account))
        self.assertEqual(context.asserted_name, "com.dts.freefireth.v2.playerprefs")
        self.assertEqual(context.asserted_mode, 0)
        self.assertEqual(context.prefs.values, {
            "HighFPS": 0,
            "824815179HighFPS": 0,
            "0123456789abcdef0123456789abcdefHighFPS": 0,
        })
        self.assertTrue(any("key=824815179HighFPS write=0 readback=0" in m for m in messages))
        self.assertTrue(any("key=0123456789abcdef0123456789abcdefHighFPS write=0 readback=0" in m for m in messages))

    def _invoke_http(self, path, method="GET", body=b"", headers=None):
        handler = object.__new__(self.srv.H)
        handler.path = path
        handler.command = method
        handler.headers = {"Content-Length": str(len(body)), **(headers or {})}
        handler.rfile = io.BytesIO(body)
        handler.wfile = io.BytesIO()
        handler.status = None
        handler.response_headers = {}
        handler.send_response = lambda code: setattr(handler, "status", code)
        handler.send_header = lambda key, value: handler.response_headers.__setitem__(key, value)
        handler.end_headers = lambda: None
        self.srv.H._handle(handler)
        return handler

    def test_guest_grant_inspect_and_major_login_http_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_store = self.srv.ACCOUNT_STORE
            test_store = self.srv.GuestAccountStore(Path(tmp) / "account.json")
            self.srv.ACCOUNT_STORE = test_store
            try:
                grant_body = b"uid=&password=&response_type=token&client_type=2"
                granted = self._invoke_http(
                    "/oauth/guest/token/grant", method="POST", body=grant_body,
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
                self.assertEqual(granted.status, 200)
                self.assertIn("application/json", granted.response_headers["Content-Type"])
                grant = json.loads(granted.wfile.getvalue())
                self.assertEqual(set(grant), {
                    "code", "uid", "open_id", "access_token", "refresh_token",
                    "expiry_time", "refresh_expiry_time", "expires_in", "token_type",
                    "main_active_platform", "platform", "create_time", "scope"})
                self.assertEqual(grant["code"], 0)
                self.assertEqual(grant["token_type"], "Bearer")
                self.assertEqual(grant["main_active_platform"], 4)
                self.assertEqual(grant["platform"], 4)
                self.assertEqual(grant["scope"], ["get_user_info", "get_friends", "payment", "send_request"])
                self.assertNotEqual(grant["uid"], 10980827)
                self.assertGreater(grant["expiry_time"], 0)

                valid = self._invoke_http(
                    "/oauth/token/inspect?token=" + grant["access_token"])
                self.assertEqual(valid.status, 200)
                self.assertIn("application/json", valid.response_headers["Content-Type"])
                inspected = json.loads(valid.wfile.getvalue())
                self.assertEqual(inspected["uid"], grant["uid"])
                self.assertEqual(inspected["app_id"], 100067)
                self.assertEqual(inspected["login_type"], 2)
                self.assertEqual(inspected["login_platform"], 4)
                self.assertEqual(set(inspected), {
                    "expiry_time", "uid", "open_id", "main_active_platform",
                    "app_id", "platform", "create_time", "scope", "login_type",
                    "login_platform"})

                refresh_as_access = self._invoke_http(
                    "/oauth/token/inspect?token=" + grant["refresh_token"])
                self.assertEqual(refresh_as_access.status, 401)
                self.assertEqual(json.loads(refresh_as_access.wfile.getvalue())["code"], 401)

                invalid = self._invoke_http(
                    "/oauth/token/inspect?token=not-stored")
                self.assertEqual(invalid.status, 401)
                self.assertIn("application/json", invalid.response_headers["Content-Type"])
                self.assertEqual(json.loads(invalid.wfile.getvalue())["code"], 401)

                # Even if a legacy client supplies the captured UID, a fresh local
                # account must be generated rather than adopting that identity.
                self.srv.ACCOUNT_STORE = self.srv.GuestAccountStore(Path(tmp) / "second-account.json")
                captured_uid_body = b"uid=10980827&password=legacy&response_type=token&client_type=2"
                second = self._invoke_http(
                    "/oauth/guest/token/grant", method="POST", body=captured_uid_body,
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
                second_grant = json.loads(second.wfile.getvalue())
                self.assertEqual(second.status, 200)
                self.assertNotEqual(second_grant["uid"], 10980827)

                self.srv.ACCOUNT_STORE = self.srv.GuestAccountStore(Path(tmp) / "new-hint-account.json")
                new_hint = self._invoke_http(
                    "/oauth/guest/token/grant", method="POST",
                    body=b"uid=new&password=&response_type=token&client_type=2",
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
                self.assertEqual(new_hint.status, 200)
                new_hint_uid = json.loads(new_hint.wfile.getvalue())["uid"]
                self.assertIsInstance(new_hint_uid, int)
                self.assertNotEqual(new_hint_uid, 10980827)

                bad_shape = self._invoke_http(
                    "/oauth/guest/token/grant", method="POST",
                    body=b"uid=&password=&response_type=code&client_type=2")
                self.assertEqual(bad_shape.status, 400)
                self.assertIn("application/json", bad_shape.response_headers["Content-Type"])

                self.srv.ACCOUNT_STORE = test_store
                login = self._invoke_http(
                    "/MajorLogin", method="POST", body=bytes(762),
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                # A newly granted guest has no saved nickname, so 1.39 must
                # receive the 404 that raises PropID_LoginRetNewUser.
                self.assertEqual(login.status, 404)
                self.assertEqual(login.wfile.getvalue(), b"")
            finally:
                self.srv.ACCOUNT_STORE = old_store

    def test_get_login_data_uses_fresh_local_identity_and_first_install_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_store = self.srv.ACCOUNT_STORE
            old_paths = self.srv.PROFILE_PATHS
            account_path = Path(tmp) / "privateparty-profile.json"
            self.srv.PROFILE_PATHS = [str(account_path)]
            self.srv.ACCOUNT_STORE = self.srv.GuestAccountStore(account_path)
            try:
                grant = self.srv.ACCOUNT_STORE.grant()
                first = self._invoke_http(
                    "/GetLoginData", method="POST", body=bytes(762),
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                self.assertEqual(first.status, 200)
                fields = self.srv.parse_proto_fields(first.wfile.getvalue())
                self.assertEqual(
                    next(v for f, w, v in fields if f == 1 and w == 0),
                    grant["uid"])
                nested = next(v for f, w, v in fields if f == 35 and w == 2)
                nested_fields = self.srv.parse_proto_fields(nested)
                self.assertEqual(
                    next(v for f, w, v in nested_fields if f == 1 and w == 0),
                    grant["uid"])
                self.assertEqual(
                    next(v for f, w, v in fields if f == 4 and w == 2), b"")

                def string_field(number, value):
                    payload = value.encode("utf-8")
                    return (self.srv._encode_varint((number << 3) | 2)
                            + self.srv._encode_varint(len(payload)) + payload)

                def varint_field(number, value):
                    return (self.srv._encode_varint(number << 3)
                            + self.srv._encode_varint(value))

                invalid_register_body = b"".join((
                    string_field(1, "ShouldNotSave"),
                    string_field(2, "unknown-access-token"),
                    string_field(3, grant["open_id"]),
                    string_field(4, "BR"),
                    varint_field(5, 7),
                    varint_field(6, 4),
                    varint_field(7, 0),
                    varint_field(8, 0),
                ))
                rejected = self._invoke_http(
                    "/PlatformRegister", method="POST", body=invalid_register_body,
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                self.assertEqual(rejected.status, 200)
                rejected_fields = self.srv.parse_proto_fields(rejected.wfile.getvalue())
                self.assertEqual(next(v for f, w, v in rejected_fields if f == 1 and w == 0), 0)

                wrong_open_id_body = b"".join((
                    string_field(1, "ShouldNotSave"),
                    string_field(2, grant["access_token"]),
                    string_field(3, "different-open-id"),
                    string_field(4, "BR"),
                    varint_field(5, 7), varint_field(6, 4),
                    varint_field(7, 0), varint_field(8, 0),
                ))
                wrong_open_id = self._invoke_http(
                    "/PlatformRegister", method="POST", body=wrong_open_id_body,
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                self.assertEqual(wrong_open_id.status, 200)
                wrong_open_fields = self.srv.parse_proto_fields(wrong_open_id.wfile.getvalue())
                self.assertEqual(next(v for f, w, v in wrong_open_fields if f == 1 and w == 0), 0)

                still_blank = self._invoke_http(
                    "/GetLoginData", method="POST", body=bytes(762),
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                still_blank_fields = self.srv.parse_proto_fields(still_blank.wfile.getvalue())
                self.assertEqual(
                    next(v for f, w, v in still_blank_fields if f == 4 and w == 2), b"")

                register_body = b"".join((
                    string_field(1, "OfflineGuest"),
                    string_field(2, grant["access_token"]),
                    string_field(3, grant["open_id"]),
                    string_field(4, "BR"),
                    varint_field(5, 7),
                    varint_field(6, 4),
                    varint_field(7, 0),
                    varint_field(8, 0),
                ))
                registered = self._invoke_http(
                    "/PlatformRegister", method="POST", body=register_body,
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                self.assertEqual(registered.status, 200)
                self.assertEqual(registered.wfile.getvalue(), b"\x08\x01")
                after_name = self._invoke_http(
                    "/GetLoginData", method="POST", body=bytes(762),
                    headers={"Content-Type": "application/octet-stream",
                             "Authorization": "Bearer local-test-session"})
                after_fields = self.srv.parse_proto_fields(after_name.wfile.getvalue())
                self.assertEqual(
                    next(v for f, w, v in after_fields if f == 4 and w == 2),
                    b"OfflineGuest")
            finally:
                self.srv.ACCOUNT_STORE = old_store
                self.srv.PROFILE_PATHS = old_paths

    def test_start_guard_is_process_wide_across_module_aliases(self):
        key = "_privateparty_srv139_start_registry"
        previous = getattr(builtins, key, None)
        registry = {
            "lock": threading.Lock(),
            "attempted": False,
            "http_server": None,
        }
        setattr(builtins, key, registry)
        try:
            import importlib.util
            modules = []
            for name in ("srv139_alias_one", "srv139_alias_two"):
                spec = importlib.util.spec_from_file_location(
                    name, ROOT / "docs/server/srv_139.py"
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                module.log = lambda _message: None
                modules.append(module)

            first, second = modules
            with mock.patch.object(
                first.http.server, "ThreadingHTTPServer"
            ) as http_server, mock.patch.object(first.threading, "Thread") as thread:
                first.start()
                second.start()

            self.assertEqual(http_server.call_count, 1)
            self.assertEqual(thread.call_count, 4)
            self.assertTrue(registry["attempted"])
            self.assertIs(registry["http_server"], http_server.return_value)
        finally:
            if previous is None:
                try:
                    delattr(builtins, key)
                except AttributeError:
                    pass
            else:
                setattr(builtins, key, previous)

    def test_major_login_rewrite_failure_never_returns_captured_public_endpoint(self):
        key = ("POST", "/MajorLogin")
        previous = self.srv.BY_METHOD_PATH.get(key)
        old_store = self.srv.ACCOUNT_STORE
        with tempfile.TemporaryDirectory() as tmp:
            self.srv.ACCOUNT_STORE = self.srv.GuestAccountStore(Path(tmp) / "account.json")
            self.srv.ACCOUNT_STORE.grant(now=1800000000)
            # Exercise the protobuf rewrite failure on an existing account;
            # first-login accounts intentionally exit earlier with HTTP 404.
            self.srv.ACCOUNT_STORE.save_profile(nickname="ExistingGuest")
            self.srv.BY_METHOD_PATH[key] = b"\x08\x01"
            replies = []
            handler = object.__new__(self.srv.H)
            handler.path = "/MajorLogin"
            handler.command = "POST"
            handler.headers = {"Content-Length": "0"}
            handler.rfile = io.BytesIO(b"")
            handler._reply = lambda body, code=200, content_type="application/octet-stream": replies.append((body, code, content_type))
            try:
                self.srv.H._handle(handler)
            finally:
                self.srv.ACCOUNT_STORE = old_store
                if previous is None:
                    self.srv.BY_METHOD_PATH.pop(key, None)
                else:
                    self.srv.BY_METHOD_PATH[key] = previous
        self.assertEqual(len(replies), 1)
        self.assertEqual(replies[0][0], b"")
        self.assertEqual(replies[0][1], 502)

    def test_major_login_missing_account_prepares_idempotent_guest_regrant(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_store = self.srv.ACCOUNT_STORE
            store = self.srv.GuestAccountStore(Path(tmp) / "privateparty-profile.json")
            self.srv.ACCOUNT_STORE = store
            try:
                missing = self._invoke_http(
                    "/MajorLogin", method="POST", body=bytes(762),
                    headers={"Content-Type": "application/octet-stream"})
                self.assertEqual(missing.status, 404)
                self.assertEqual(missing.wfile.getvalue(), b"")

                account = store.snapshot()["account"]
                self.assertTrue(store._valid_account(account))
                self.assertGreater(account["expiry_time"], __import__("time").time())

                grant_body = b"uid=&password=&response_type=token&client_type=2"
                grant_reply = self._invoke_http(
                    "/oauth/guest/token/grant", method="POST", body=grant_body,
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
                self.assertEqual(grant_reply.status, 200)
                grant = json.loads(grant_reply.wfile.getvalue())
                self.assertEqual(grant["uid"], account["uid"])
                self.assertEqual(grant["access_token"], account["access_token"])

                relaunched = self.srv.GuestAccountStore(store.paths)
                reloaded = relaunched.major_login()
                self.assertIsNotNone(reloaded)
                self.assertEqual(reloaded["uid"], account["uid"])
            finally:
                self.srv.ACCOUNT_STORE = old_store

    def test_major_login_prepared_uid_accepts_stale_sdk_registration_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_store = self.srv.ACCOUNT_STORE
            old_paths = self.srv.PROFILE_PATHS
            account_path = Path(tmp) / "privateparty-profile.json"
            store = self.srv.GuestAccountStore(account_path)
            self.srv.ACCOUNT_STORE = store
            self.srv.PROFILE_PATHS = [str(account_path)]
            try:
                login = self._invoke_http(
                    "/MajorLogin", method="POST", body=bytes(762),
                    headers={"Content-Type": "application/octet-stream"})
                self.assertEqual(login.status, 404)
                account = store.snapshot()["account"]
                self.assertEqual(self.srv._PENDING_REGISTRATION["uid"], account["uid"])

                def string_field(number, value):
                    raw = value.encode("utf-8")
                    return (self.srv._encode_varint((number << 3) | 2)
                            + self.srv._encode_varint(len(raw)) + raw)

                def varint_field(number, value):
                    return self.srv._encode_varint(number << 3) + self.srv._encode_varint(value)

                # PlatformRegisterReq has no UID field. Authorize this one request
                # only through the server-owned UID prepared by the preceding 404.
                stale_request = b"".join((
                    string_field(1, "FreshInstallGuest"),
                    string_field(2, "stale-sdk-access-token"),
                    string_field(3, "stale-sdk-open-id"),
                    string_field(4, "BR"),
                    varint_field(5, 7), varint_field(6, 4),
                    varint_field(7, 0), varint_field(8, 0),
                ))
                registered = self._invoke_http(
                    "/MajorRegister", method="POST", body=stale_request,
                    headers={"Content-Type": "application/octet-stream"})
                self.assertEqual(registered.status, 200)
                self.assertEqual(registered.wfile.getvalue(), b"\x08\x01")
                self.assertEqual(store.snapshot()["nickname"], "FreshInstallGuest")
                self.assertIsNone(self.srv._PENDING_REGISTRATION["uid"])

                rejected = self._invoke_http(
                    "/MajorRegister", method="POST", body=stale_request,
                    headers={"Content-Type": "application/octet-stream"})
                self.assertEqual(rejected.status, 200)
                fields = self.srv.parse_proto_fields(rejected.wfile.getvalue())
                self.assertEqual(next(v for f, w, v in fields if f == 1 and w == 0), 0)
                self.assertEqual(store.snapshot()["nickname"], "FreshInstallGuest")
            finally:
                self.srv.ACCOUNT_STORE = old_store
                self.srv.PROFILE_PATHS = old_paths
                self.srv._clear_pending_registration()

    def test_guest_account_store_rejects_multiple_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            primary = Path(tmp) / "private" / "privateparty-profile.json"
            shared_fallback = Path(tmp) / "shared" / "privateparty-profile.json"
            with self.assertRaisesRegex(ValueError, "exactly one app-private path"):
                self.srv.GuestAccountStore([primary, shared_fallback])

    def test_production_profile_store_has_only_one_private_path(self):
        self.assertEqual(len(self.srv.PROFILE_PATHS), 1)
        self.assertEqual(
            self.srv.ACCOUNT_STORE.path,
            Path(self.srv.PROFILE_PATHS[0]),
        )
        self.assertNotEqual(
            str(self.srv.ACCOUNT_STORE.path),
            "/sdcard/Android/data/com.tech.barbosa/files/privateparty-profile.json",
        )

    def test_guest_account_store_generates_and_validates_local_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self.srv.GuestAccountStore(Path(tmp) / "account.json")
            grant = store.grant(now=1800000000)
            self.assertGreater(grant["expiry_time"], 1800000000)
            self.assertGreater(grant["refresh_expiry_time"], grant["expiry_time"])
            self.assertEqual(store.inspect(grant["access_token"], now=1800000001)["uid"], grant["uid"])
            self.assertIsNone(store.inspect("captured-or-unknown-token", now=1800000001))
            login = store.major_login()
            self.assertEqual(login["uid"], grant["uid"])
            self.assertTrue(login["needs_nickname"])
            self.assertEqual(len(login["session_token"].split(".")), 3)

    def test_captured_oauth_replay_routes_are_removed(self):
        self.assertNotIn("/oauth/guest/token/grant", self.srv.BY_PATH)
        self.assertNotIn("/oauth/token/inspect", self.srv.BY_PATH)
        self.assertFalse(hasattr(self.srv, "refresh_oauth_response"))

    def test_start_is_idempotent_within_module(self):
        from unittest.mock import patch

        class FakeServer:
            def serve_forever(self):
                pass

        class FakeThread:
            started = 0
            def __init__(self, *args, **kwargs):
                pass
            def start(self):
                FakeThread.started += 1

        with patch.object(self.srv.http.server, "ThreadingHTTPServer",
                          return_value=FakeServer()) as http_server, \
             patch.object(self.srv.threading, "Thread", FakeThread):
            first = self.srv.start()
            second = self.srv.start()
        self.assertIs(first, second)
        http_server.assert_called_once()
        self.assertEqual(FakeThread.started, 4)

    def test_diagnostics_use_installed_barbosa_package_path(self):
        self.assertIn(
            "/sdcard/Android/data/com.tech.barbosa/files/srv139.log",
            self.srv.LOG_PATHS,
        )
        self.assertNotIn(
            "/sdcard/Android/data/com.dts.freefireth/files/srv139.log",
            self.srv.LOG_PATHS,
        )

    def test_platform_register_request_extracts_identity_and_profile_fields(self):
        def string_field(number, value):
            payload = value.encode("utf-8")
            return self.srv._encode_varint((number << 3) | 2) + self.srv._encode_varint(len(payload)) + payload
        def varint_field(number, value):
            return self.srv._encode_varint(number << 3) + self.srv._encode_varint(value)
        request = b"".join((
            string_field(1, "Guest_42"), string_field(2, "local-access"),
            string_field(3, "local-open-id"), string_field(4, "BR"),
            varint_field(5, 7), varint_field(6, 4),
            varint_field(7, 0), varint_field(8, 0),
        ))
        parsed = self.srv.parse_platform_register_request(request)
        self.assertEqual(parsed, {
            "nickname": "Guest_42", "access_token": "local-access",
            "open_id": "local-open-id", "region": "BR", "avatar_id": 7,
            "platform_type": 4, "platform_sdk_id": 0, "source": 0,
        })

    def test_local_profile_persists_nickname_without_auth_fields(self):
        # Always restore the process-wide profile path after the temporary-store test.
        with tempfile.TemporaryDirectory() as tmp:
            old_paths = self.srv.PROFILE_PATHS
            self.srv.PROFILE_PATHS = [str(Path(tmp) / "profile.json")]
            try:
                self.assertTrue(self.srv.save_local_profile("Guest_42", 7))
                loaded = self.srv.load_local_profile()
                self.assertEqual(loaded["nickname"], "Guest_42")
                self.assertEqual(loaded["avatar_id"], 7)
                self.assertEqual(loaded["schema_version"], 1)
                saved = json.loads(Path(self.srv.PROFILE_PATHS[0]).read_text())
                self.assertEqual(saved["nickname"], "Guest_42")
                self.assertIn("equipment", saved)
                self.assertIn("inventory", saved)
            finally:
                self.srv.PROFILE_PATHS = old_paths

    def test_local_profile_state_survives_identity_update_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_paths = self.srv.PROFILE_PATHS
            self.srv.PROFILE_PATHS = [str(Path(tmp) / "profile.json")]
            try:
                self.assertTrue(self.srv.save_local_profile("OfflineBoss", 7))
                self.assertTrue(self.srv.update_local_profile_state(
                    "equipment", {
                        "clothes_ids": [101, 202, 303, 404],
                        "pet_id": 9,
                        "pet_skin_id": 12,
                        "weapon_skins": {"primary": 555},
                        "loadouts": [1, 2, 3],
                    }
                ))
                self.assertTrue(self.srv.update_local_profile_state(
                    "inventory", {
                        "owned_items": [101, 202, 303, 404, 555],
                        "currencies": {"gold": 5000, "diamonds": 250},
                    }
                ))
                self.assertTrue(self.srv.update_local_profile_state(
                    "inventory", {"currencies": {"gold": 6000}}
                ))
                # Simulate a fresh module read after process restart.
                reloaded = self.srv.load_local_profile()
                self.assertEqual(reloaded["nickname"], "OfflineBoss")
                self.assertEqual(reloaded["avatar_id"], 7)
                self.assertEqual(reloaded["equipment"]["clothes_ids"], [101, 202, 303, 404])
                self.assertEqual(reloaded["equipment"]["pet_id"], 9)
                self.assertEqual(reloaded["equipment"]["weapon_skins"], {"primary": 555})
                self.assertEqual(reloaded["inventory"]["currencies"]["gold"], 6000)
                # A later nickname/avatar update must not reset saved equipment or inventory.
                self.assertTrue(self.srv.save_local_profile("OfflineBossRenamed", 8))
                after_identity_change = self.srv.load_local_profile()
                self.assertEqual(after_identity_change["nickname"], "OfflineBossRenamed")
                self.assertEqual(after_identity_change["avatar_id"], 8)
                self.assertEqual(after_identity_change["equipment"]["pet_skin_id"], 12)
                self.assertEqual(after_identity_change["inventory"]["currencies"]["diamonds"], 250)
            finally:
                self.srv.PROFILE_PATHS = old_paths

    def test_legacy_profile_migrates_without_losing_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_paths = self.srv.PROFILE_PATHS
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps({"nickname": "LegacyGuest", "avatar_id": 3}))
            self.srv.PROFILE_PATHS = [str(path)]
            try:
                migrated = self.srv.load_local_profile()
                self.assertEqual(migrated["nickname"], "LegacyGuest")
                self.assertEqual(migrated["avatar_id"], 3)
                self.assertEqual(migrated["schema_version"], 1)
                self.assertEqual(migrated["equipment"]["clothes_ids"], [0, 0, 0, 0])
            finally:
                self.srv.PROFILE_PATHS = old_paths

    def test_platform_register_http_route_persists_name_into_next_login_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_paths = self.srv.PROFILE_PATHS
            old_store = self.srv.ACCOUNT_STORE
            account_path = Path(tmp) / "profile.json"
            self.srv.PROFILE_PATHS = [str(account_path)]
            self.srv.ACCOUNT_STORE = self.srv.GuestAccountStore(account_path)
            try:
                grant = self.srv.ACCOUNT_STORE.grant()
                def string_field(number, value):
                    payload = value.encode("utf-8")
                    return self.srv._encode_varint((number << 3) | 2) + self.srv._encode_varint(len(payload)) + payload
                def varint_field(number, value):
                    return self.srv._encode_varint(number << 3) + self.srv._encode_varint(value)
                request = b"".join((
                    string_field(1, "Guest_42"),
                    string_field(2, grant["access_token"]),
                    string_field(3, grant["open_id"]),
                    string_field(4, "BR"),
                    varint_field(5, 7), varint_field(6, 4),
                    varint_field(7, 0), varint_field(8, 0),
                ))

                def make_handler(path, body=b""):
                    handler = object.__new__(self.srv.H)
                    handler.path = path
                    handler.command = "POST"
                    handler.headers = {"Content-Length": str(len(body))}
                    handler.rfile = io.BytesIO(body)
                    handler.wfile = io.BytesIO()
                    handler.send_response = lambda code: setattr(handler, "status", code)
                    handler.send_header = lambda _key, _value: None
                    handler.end_headers = lambda: None
                    handler._reply = types.MethodType(self.srv.H._reply, handler)
                    return handler

                register = make_handler("/PlatformRegister", request)
                self.srv.H._handle(register)
                self.assertEqual(register.status, 200)
                self.assertEqual(register.wfile.getvalue(), b"\x08\x01")

                login = make_handler("/GetLoginData", bytes(762))
                self.srv.H._handle(login)
                actual = self.srv.parse_proto_fields(login.wfile.getvalue())
                self.assertEqual(
                    next(v for f, w, v in actual if f == 4 and w == 2),
                    b"Guest_42")
                self.assertEqual(
                    next(v for f, w, v in actual if f == 1 and w == 0),
                    grant["uid"])
            finally:
                self.srv.ACCOUNT_STORE = old_store
                self.srv.PROFILE_PATHS = old_paths

    def test_major_login_and_login_data_advertise_only_local_endpoints(self):
        major = self.srv.lookup_http_response("POST", "/MajorLogin")
        rewritten_major = self.srv.rewrite_major_login_server_url(major)
        major_fields = self.srv.parse_proto_fields(rewritten_major)
        self.assertEqual(
            next(value for field, wire, value in major_fields
                 if field == 10 and wire == 2),
            self.srv.LOCAL_HTTP_SERVER_URL.encode("utf-8"),
        )
        self.assertNotIn(b"client.barbosasmobile.com", rewritten_major)

        login_data = self.srv.lookup_http_response("POST", "/GetLoginData")
        fields = self.srv.parse_proto_fields(login_data)
        endpoints = {
            field: value.decode("utf-8")
            for field, wire, value in fields
            if field in (14, 32) and wire == 2
        }
        self.assertEqual(endpoints[14], self.srv.LOCAL_MAIN_TCP_ENDPOINT)
        self.assertEqual(endpoints[32], self.srv.LOCAL_AUX_TCP_ENDPOINT)
        self.assertNotIn(b"129.121.41.138", login_data)

    def test_major_login_http_route_returns_local_account_and_session_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_store = self.srv.ACCOUNT_STORE
            major_key = ("POST", "/MajorLogin")
            old_major_template = self.srv.BY_METHOD_PATH.get(major_key)
            self.srv.ACCOUNT_STORE = self.srv.GuestAccountStore(Path(tmp) / "account.json")
            try:
                original_template = self.srv.BY_METHOD_PATH[major_key]
                self.srv.BY_METHOD_PATH[major_key] = self.srv.rewrite_protobuf_string_field(
                    original_template, 8, ""
                )
                grant = self.srv.ACCOUNT_STORE.grant(now=1800000000)
                login = self.srv.ACCOUNT_STORE.major_login()
                handler = object.__new__(self.srv.H)
                handler.path = "/MajorLogin"
                handler.client_address = ("127.0.0.1", 45678)
                handler.command = "POST"
                handler.headers = {"Content-Length": "0"}
                handler.rfile = io.BytesIO()
                handler.wfile = io.BytesIO()
                handler.send_response = lambda code: setattr(handler, "status", code)
                handler.send_header = lambda _key, _value: None
                handler.end_headers = lambda: None
                self.srv.H._handle(handler)
                # First login: the client interprets 404 as the New User path.
                self.assertEqual(handler.status, 404)
                self.assertEqual(handler.wfile.getvalue(), b"")

                # After the player registers a nickname, the same guest account
                # is an existing account and must receive the normal 200 reply.
                self.srv.ACCOUNT_STORE.save_profile(nickname="ReturningGuest")
                handler = object.__new__(self.srv.H)
                handler.path = "/MajorLogin"
                handler.client_address = ("127.0.0.1", 45678)
                handler.command = "POST"
                handler.headers = {"Content-Length": "0"}
                handler.rfile = io.BytesIO()
                handler.wfile = io.BytesIO()
                handler.send_response = lambda code: setattr(handler, "status", code)
                handler.send_header = lambda _key, _value: None
                handler.end_headers = lambda: None
                self.srv.H._handle(handler)
                self.assertEqual(handler.status, 200)
                self.assertEqual(self.srv._major_login_uid_for_client("127.0.0.1"), grant["uid"])
                fields = self.srv.parse_proto_fields(handler.wfile.getvalue())
                self.assertEqual(next(value for field, wire, value in fields if field == 1 and wire == 0), grant["uid"])
                session_jwt = next(value for field, wire, value in fields if field == 8 and wire == 2).decode("utf-8")
                self.assertEqual(len(session_jwt.split(".")), 3)
                import base64
                claims_part = session_jwt.split(".")[1]
                claims = json.loads(base64.urlsafe_b64decode(claims_part + "=" * (-len(claims_part) % 4)))
                self.assertEqual(claims["uid"], grant["uid"])
                self.assertEqual(claims["nickname"], "ReturningGuest")
                self.assertEqual(claims["client_version"], "1.39.0")
                self.assertEqual(set(claims), {
                    "apk_signature", "avatar_id", "banner_id", "client_version",
                    "clothes", "exp", "head_pic", "iat", "jti", "lms",
                    "nickname", "pp", "skin_color", "uid"})
                self.assertGreater(claims["exp"], claims["iat"])
                self.assertNotEqual(claims["jti"], "43a40ef5a7cdde831be8e38da214b84a")
                self.assertEqual(next(value for field, wire, value in fields if field == 10 and wire == 2), self.srv.LOCAL_HTTP_SERVER_URL.encode("utf-8"))
            finally:
                self.srv.ACCOUNT_STORE = old_store
                if old_major_template is not None:
                    self.srv.BY_METHOD_PATH[major_key] = old_major_template

    def test_get_login_data_http_route_returns_local_tcp_endpoints(self):
        handler = object.__new__(self.srv.H)
        handler.path = "/GetLoginData"
        handler.command = "POST"
        handler.headers = {"Content-Length": "0"}
        handler.rfile = io.BytesIO()
        handler.wfile = io.BytesIO()
        handler.send_response = lambda code: setattr(handler, "status", code)
        handler.send_header = lambda _key, _value: None
        handler.end_headers = lambda: None

        self.srv.H._handle(handler)

        self.assertEqual(handler.status, 200)
        fields = self.srv.parse_proto_fields(handler.wfile.getvalue())
        endpoints = {
            field: value.decode("utf-8")
            for field, wire, value in fields
            if field in (14, 32) and wire == 2
        }
        self.assertEqual(endpoints[14], self.srv.LOCAL_MAIN_TCP_ENDPOINT)
        self.assertEqual(endpoints[32], self.srv.LOCAL_AUX_TCP_ENDPOINT)

    def test_login_data_nickname_rewrite_preserves_other_fields(self):
        captured = b"\x08\x01\x22\x03Old"
        rewritten = self.srv.rewrite_protobuf_string_field(
            captured, 4, "Guest_42"
        )
        self.assertEqual(rewritten, b"\x08\x01\x22\x08Guest_42")
        self.assertEqual(
            self.srv.build_platform_register_response(True),
            b"\x08\x01",
        )

    def test_local_backpack_builder_uses_persisted_state_not_captured_account_items(self):
        profile = self.srv.default_local_profile()
        profile["avatar_id"] = 7
        profile["profile"]["selected_profile_id"] = 7
        profile["equipment"]["clothes_ids"] = [11, 22, 33, 44]
        profile["inventory"]["currencies"] = {"coins": 500, "gems": 25}
        profile["inventory"]["owned_items"] = [
            101,
            {"id": 202, "cnt": 3, "item_type": 4},
        ]
        body = self.srv.build_local_backpack_response(profile)
        top = self.srv.parse_proto_fields(body)
        wallet = next(v for f, w, v in top if f == 1 and w == 2)
        selected = next(v for f, w, v in top if f == 2 and w == 2)
        items = [v for f, w, v in top if f == 3 and w == 2]
        wallet_fields = self.srv.parse_proto_fields(wallet)
        self.assertEqual(
            {f: v for f, w, v in wallet_fields if w == 0},
            {1: 500, 2: 25, 3: 0},
        )
        selected_fields = self.srv.parse_proto_fields(selected)
        self.assertEqual(
            next(v for f, w, v in selected_fields if f == 1 and w == 0),
            7,
        )
        clothes = next(v for f, w, v in selected_fields if f == 3 and w == 2)
        decoded = []
        offset = 0
        while offset < len(clothes):
            value, offset = self.srv._read_varint(clothes, offset)
            decoded.append(value)
        self.assertEqual(decoded, [11, 22, 33, 44])
        self.assertEqual(len(items), 2)
        self.assertEqual(
            next(v for f, w, v in self.srv.parse_proto_fields(items[1])
                 if f == 1 and w == 0),
            202,
        )

    def test_choose_loadout_and_select_profile_request_schemas(self):
        packed = b"".join(self.srv._encode_varint(x) for x in [11, 22, 33, 44])
        choose = (
            self.srv.encode_proto_bytes_field(1, packed)
            + self.srv.encode_proto_varint_field(2, 9001)
        )
        self.assertEqual(
            self.srv.parse_choose_loadout_request(choose),
            {"clothes_ids": [11, 22, 33, 44], "loadout_group_id": 9001},
        )
        select = self.srv.encode_proto_varint_field(1, 7)
        self.assertEqual(
            self.srv.parse_select_profile_request(select),
            {"selected_profile_id": 7},
        )

    def test_local_profile_mutation_http_routes_persist_equipment_and_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_paths = self.srv.PROFILE_PATHS
            self.srv.PROFILE_PATHS = [str(Path(tmp) / "profile.json")]
            try:
                def make_handler(path, body=b""):
                    handler = object.__new__(self.srv.H)
                    handler.path = path
                    handler.command = "POST"
                    handler.headers = {"Content-Length": str(len(body))}
                    handler.rfile = io.BytesIO(body)
                    handler.wfile = io.BytesIO()
                    handler.send_response = lambda code: setattr(handler, "status", code)
                    handler.send_header = lambda _key, _value: None
                    handler.end_headers = lambda: None
                    handler._reply = types.MethodType(self.srv.H._reply, handler)
                    return handler

                packed = b"".join(self.srv._encode_varint(x) for x in [11, 22, 33, 44])
                choose_request = (
                    self.srv.encode_proto_bytes_field(1, packed)
                    + self.srv.encode_proto_varint_field(2, 9001)
                )
                choose = make_handler("/ChooseLoadout", choose_request)
                self.srv.H._handle(choose)
                saved = self.srv.load_local_profile()
                self.assertEqual(saved["equipment"]["clothes_ids"], [11, 22, 33, 44])
                self.assertEqual(saved["equipment"]["loadout_group_id"], 9001)
                choose_fields = self.srv.parse_proto_fields(choose.wfile.getvalue())
                self.assertEqual([f for f, w, _ in choose_fields], [1])
                chosen_items = next(v for f, w, v in choose_fields if f == 1 and w == 2)
                chosen_fields = self.srv.parse_proto_fields(chosen_items)
                chosen_clothes = next(v for f, w, v in chosen_fields if f == 3 and w == 2)
                decoded_clothes = []
                offset = 0
                while offset < len(chosen_clothes):
                    value, offset = self.srv._read_varint(chosen_clothes, offset)
                    decoded_clothes.append(value)
                self.assertEqual(decoded_clothes, [11, 22, 33, 44])

                select = make_handler(
                    "/SelectProfile", self.srv.encode_proto_varint_field(1, 7)
                )
                self.srv.H._handle(select)
                saved = self.srv.load_local_profile()
                self.assertEqual(saved["profile"]["selected_profile_id"], 7)
                avatar_wrapper = self.srv.parse_proto_fields(select.wfile.getvalue())
                avatar = next(v for f, w, v in avatar_wrapper if f == 1 and w == 2)
                avatar_fields = self.srv.parse_proto_fields(avatar)
                self.assertEqual(
                    next(v for f, w, v in avatar_fields if f == 1 and w == 0),
                    7,
                )
                self.assertEqual(
                    next(v for f, w, v in avatar_fields if f == 6 and w == 0),
                    1,
                )

                backpack = make_handler("/GetBackpack")
                self.srv.H._handle(backpack)
                # Diagnostic POST must return byte-for-byte the same captured body as GET.
                captured = self.srv.lookup_http_response("GET", "/GetBackpack")
                self.assertIsNotNone(captured)
                self.assertEqual(len(captured), 43251)
                self.assertEqual(backpack.wfile.getvalue(), captured)
            finally:
                self.srv.PROFILE_PATHS = old_paths

    def test_real_http_reply_table_loads_and_rewrites_version_response(self):
        version = json.loads(
            self.srv.lookup_http_response("GET", "/live/ver.php").decode("utf-8")
        )
        self.assertEqual(version["remote_version"], "1.39.0")
        self.assertEqual(
            version["billboard_msg"],
            "Welcome to Infernuzz's Offline Game",
        )
        self.assertEqual(
            self.srv.lookup_http_response("GET", "/GetManualCollectInfo"),
            b"",
        )

    def test_manual_collect_info_reply_is_valid_empty_1_39_message(self):
        replies = json.loads(
            (ROOT / "docs/server/replies.json").read_text(encoding="utf-8")
        )
        entry = replies["GET /GetManualCollectInfo"]
        body = base64.b64decode(entry["b64"])
        self.assertEqual(entry["len"], len(body))
        # CSGetManualCollectInfoRes contains only repeated uint32 manual_event_ids.
        # An empty protobuf instance is valid; the former field-15 varint was not.
        self.assertEqual(body, b"")

    def test_version_response_sets_local_version_and_requested_billboard(self):
        import json
        captured = {
            "code": 0,
            "remote_version": "1.39.5",
            "remote_option_version": "1.39.5",
            "billboard_msg": "",
            "systemon": True,
        }
        rewritten = json.loads(
            self.srv.rewrite_version_response(
                json.dumps(captured).encode("utf-8")
            ).decode("utf-8")
        )
        self.assertEqual(rewritten["remote_version"], "1.39.0")
        self.assertEqual(rewritten["remote_option_version"], "1.39.0")
        self.assertEqual(
            rewritten["billboard_msg"],
            "Welcome to Infernuzz's Offline Game",
        )
        self.assertEqual(rewritten["systemon"], True)

    def test_login_data_aux_endpoint_is_local(self):
        body = self.srv.BY_PATH["/GetLoginData"]
        self.assertIn(b"127.0.0.1:10701", body)
        self.assertIn(b"127.0.0.1:10702", body)
        self.assertNotIn(b"129.121.41.138:10702", body)


    def test_matchmaking_reply_routes_udp_endpoint_to_localhost(self):
        replies = [
            bytes.fromhex(packet)
            for entry in self.srv.CONV
            for packet in entry.get("replies", [])
        ]
        local = [packet for packet in replies if b"127.0.0.1:10112" in packet]
        external = [packet for packet in replies if b"129.121.41.138:10112" in packet]
        self.assertEqual(len(local), 1)
        self.assertEqual(external, [])
        self.assertEqual(int.from_bytes(local[0][2:5], "big"), len(local[0]) - 5)

    def test_udp_crypto_packet_builders_and_captured_join_response(self):
        captured_ack = bytes.fromhex("6c65000200000600000000000000")
        captured_welcome = bytes.fromhex(
            "6c1a01010000000000001c0013000000"
            "6d6b2d63323938633831633565363164623065"
            "0000000000"
        )
        self.assertEqual(self.srv.UDP_ACK, captured_ack)
        self.assertEqual(self.srv.UDP_WELCOME, captured_welcome)
        self.assertEqual(
            self.srv.crc7(captured_welcome[2:]), captured_welcome[1]
        )

        captured_join_response = bytes.fromhex(
            "6c2b026400010000000160001303e7093c103e4b1267062703cdd26f180c2460"
            "008bc6bd1036008422465e74edce1c1747fa040a88021823d9058289a233b46c"
            "068ae1a55697d0c67cdc91907b8897a181ad2779659fa6d5af7c04960fbaac"
            "72bfb98aac7833a3c116ea4dd7"
        )
        parsed = self.srv.parse_udp_packet(captured_join_response)
        self.assertEqual(parsed["cmd"], 100)
        self.assertEqual(len(parsed["payload"]), 81)
        self.assertEqual(parsed["payload"][:4], b"\x00" * 4)

        sample = b"PrivateParty 1.39 TEA round-trip test"
        encrypted = self.srv.tea_encrypt(sample, self.srv.UDP_SECRET)
        self.assertEqual(
            self.srv.tea_decrypt(encrypted, self.srv.UDP_SECRET), sample
        )

    def test_udp_hello_heartbeat_and_both_join_request_sizes(self):
        hello = self.srv.build_udp_packet(
            1, 1, b"\x00" * 16, sequence_id=0, order_id=0, flags=0
        )
        replies, event = self.srv.process_udp_packet(hello)
        self.assertEqual(replies, [self.srv.UDP_ACK, self.srv.UDP_WELCOME])
        self.assertIn("HELLO", event)

        heartbeat = self.srv.build_udp_packet(0, 2, b"PING")
        replies, event = self.srv.process_udp_packet(heartbeat)
        self.assertEqual(replies, [heartbeat])
        self.assertIn("heartbeat", event)

        for plain_size, packet_size in ((755, 780), (844, 868)):
            encrypted = self.srv.tea_encrypt(
                b"X" * plain_size, self.srv.UDP_SECRET
            )
            request = self.srv.build_udp_packet(
                2, 100, encrypted, sequence_id=1, order_id=0, flags=1
            )
            self.assertEqual(len(request), packet_size)
            replies, event = self.srv.process_udp_packet(request)
            self.assertEqual(replies, [])
            self.assertIn("cmd=100", event)
            self.assertIn("decrypted_len=%d" % plain_size, event)

    def test_udp_capture_stream_decoder_and_ack_bitmap(self):
        packet = self.srv.build_udp_packet(
            2, 101, b"sample", sequence_id=7, order_id=3, flags=0
        )
        raw = struct.pack("<IH", 125, len(packet)) + packet
        encoded = base64.b64encode(zlib.compress(raw)).decode("ascii")
        decoded = self.srv.decode_capture_stream(encoded, expected_count=1)
        self.assertEqual(decoded, [(125, packet)])

        session = {
            "lock": __import__("threading").Lock(),
            "pending": {
                1: {"packet": b"a"},
                2: {"packet": b"b"},
                3: {"packet": b"c"},
                4: {"packet": b"d"},
            },
        }
        self.assertEqual(
            self.srv._mark_udp_acks(session, b"\x01\x00\x01\x00\x00\x00"), 1
        )
        self.assertEqual(set(session["pending"]), {2, 3, 4})
        self.assertEqual(
            self.srv._mark_udp_acks(session, b"\x02\x00\x03\x00\x00\x00"), 2
        )
        self.assertEqual(set(session["pending"]), {4})

    def test_pvp_stage_waits_for_replay_completion_not_hello_count(self):
        tracker_type = self.srv.PVP_STAGE_TRACKER.__class__
        original_tracker = self.srv.PVP_STAGE_TRACKER
        self.srv.PVP_STAGE_TRACKER = tracker_type()
        try:
            mode_data = {"flow_type": "pvp_waiting_island"}
            generation = self.srv.PVP_STAGE_TRACKER.begin_match("127.0.0.1")
            stages = [
                self.srv.next_udp_stage(mode_data, "127.0.0.1")
                for _ in range(6)
            ]
            self.assertEqual(stages, ["waiting"] * 6)
            self.assertTrue(
                self.srv.PVP_STAGE_TRACKER.mark_stream_complete(
                    "127.0.0.1", generation, "waiting"
                )
            )
            self.assertEqual(
                self.srv.next_udp_stage(mode_data, "127.0.0.1"), "battle"
            )
        finally:
            self.srv.PVP_STAGE_TRACKER = original_tracker

    def test_observed_10702_hello_notify_and_keepalive(self):
        hello = b"\x01\x01" + (553).to_bytes(4, "big") + b"A" * 553
        notify = b"\x12\x01" + (11).to_bytes(4, "big") + b"B" * 11
        keepalive = b"\x02\x01"
        replies, remainder = self.srv.process_aux_tcp_buffer(
            hello + notify + keepalive
        )
        self.assertEqual(remainder, b"")
        self.assertEqual(replies, [
            b"\x02\x01\x00\x00\x00\x00",
            b"\x02",
        ])



    def test_get_login_data_special_rewrite_updates_post_method_map(self):
        self.assertEqual(
            self.srv.BY_METHOD_PATH[("POST", "/GetLoginData")],
            self.srv.BY_PATH["/GetLoginData"],
        )
        self.assertEqual(
            self.srv.lookup_http_response("POST", "/GetLoginData"),
            self.srv.BY_PATH["/GetLoginData"],
        )

    def test_http_lookup_prefers_method_specific_capture(self):
        original_method = self.srv.BY_METHOD_PATH
        original_path = self.srv.BY_PATH
        self.srv.BY_METHOD_PATH = {
            ("GET", "/GetAttendance"): b"get-response",
            ("POST", "/GetAttendance"): b"post-response",
        }
        self.srv.BY_PATH = {"/GetAttendance": b"get-response"}
        try:
            self.assertEqual(
                self.srv.lookup_http_response("GET", "/GetAttendance"),
                b"get-response",
            )
            self.assertEqual(
                self.srv.lookup_http_response("POST", "/GetAttendance"),
                b"post-response",
            )
            self.assertEqual(
                self.srv.lookup_http_response("PUT", "/GetAttendance"),
                b"get-response",
            )
        finally:
            self.srv.BY_METHOD_PATH = original_method
            self.srv.BY_PATH = original_path

    def test_waiting_udp_replay_advances_stage_only_after_full_send(self):
        tracker_type = self.srv.PVP_STAGE_TRACKER.__class__
        original_tracker = self.srv.PVP_STAGE_TRACKER
        self.srv.PVP_STAGE_TRACKER = tracker_type()
        generation = self.srv.PVP_STAGE_TRACKER.begin_match("127.0.0.1")
        class FakeSocket:
            def __init__(self):
                self.sent = []
            def sendto(self, packet, addr):
                self.sent.append((packet, addr))
        session = {
            "stop": False,
            "stage": "waiting",
            "match_generation": generation,
            "stream_done": False,
            "pending": {},
            "lock": __import__("threading").Lock(),
        }
        sock = FakeSocket()
        try:
            self.srv._replay_udp_stream(
                sock, ("127.0.0.1", 20001), session,
                [(0, b"first"), (0, b"second")], "waiting-island"
            )
            self.assertEqual([x[0] for x in sock.sent], [b"first", b"second"])
            self.assertTrue(session["stream_done"])
            self.assertEqual(
                self.srv.PVP_STAGE_TRACKER.current_stage("127.0.0.1"),
                "battle",
            )
        finally:
            self.srv.PVP_STAGE_TRACKER = original_tracker

    def test_failed_waiting_udp_replay_does_not_advance_stage(self):
        tracker_type = self.srv.PVP_STAGE_TRACKER.__class__
        original_tracker = self.srv.PVP_STAGE_TRACKER
        self.srv.PVP_STAGE_TRACKER = tracker_type()
        generation = self.srv.PVP_STAGE_TRACKER.begin_match("127.0.0.1")
        class FailingSocket:
            def __init__(self):
                self.calls = 0
            def sendto(self, packet, addr):
                self.calls += 1
                if self.calls > 1:
                    raise OSError("simulated send failure")
        session = {
            "stop": False,
            "stage": "waiting",
            "match_generation": generation,
            "stream_done": False,
            "pending": {},
            "lock": __import__("threading").Lock(),
        }
        try:
            self.srv._replay_udp_stream(
                FailingSocket(), ("127.0.0.1", 20001), session,
                [(0, b"first"), (0, b"second")], "waiting-island"
            )
            self.assertEqual(
                self.srv.PVP_STAGE_TRACKER.current_stage("127.0.0.1"),
                "waiting",
            )
        finally:
            self.srv.PVP_STAGE_TRACKER = original_tracker

    def test_mode_udp_sessions_route_pvp_waiting_then_battle(self):
        original = self.srv.MODE_UDP_STREAMS_BY_GAME_MODE
        self.srv.MODE_UDP_STREAMS_BY_GAME_MODE = {
            15: {
                'mode_name': 'clash_squad',
                'flow_type': 'pvp_waiting_island',
                'wait_welcome': b'wait-welcome',
                'battle_welcome': b'battle-welcome',
                'wait_stream': [(0, b'wait-packet')],
                'battle_stream': [(0, b'battle-packet')],
            }
        }
        tracker_type = self.srv.PVP_STAGE_TRACKER.__class__
        original_tracker = self.srv.PVP_STAGE_TRACKER
        self.srv.PVP_STAGE_TRACKER = tracker_type()
        generation = self.srv.PVP_STAGE_TRACKER.begin_match("127.0.0.1")
        # Old HELLO counters must never force the battle stream before the
        # waiting-island replay has completed.
        self.srv.UDP_HELLO_COUNTS_BY_IP["127.0.0.1"] = 99
        try:
            first = self.srv.make_udp_session(('127.0.0.1', 20001), 15)
            second_before_completion = self.srv.make_udp_session(('127.0.0.1', 20002), 15)
            self.assertEqual(first['stage'], 'waiting')
            self.assertEqual(first['welcome'], b'wait-welcome')
            self.assertEqual(first['stream'], [(0, b'wait-packet')])
            self.assertEqual(first['expected_cmd100_bytes'], 780)
            self.assertEqual(second_before_completion['stage'], 'waiting')
            self.assertTrue(
                self.srv.PVP_STAGE_TRACKER.mark_stream_complete(
                    "127.0.0.1", generation, "waiting"
                )
            )
            second = self.srv.make_udp_session(('127.0.0.1', 20003), 15)
            self.assertEqual(second['stage'], 'battle')
            self.assertEqual(second['welcome'], b'battle-welcome')
            self.assertEqual(second['stream'], [(0, b'battle-packet')])
            self.assertEqual(second['expected_cmd100_bytes'], 868)
        finally:
            self.srv.MODE_UDP_STREAMS_BY_GAME_MODE = original
            self.srv.PVP_STAGE_TRACKER = original_tracker

    def test_mode_udp_sessions_route_zombie_direct_pve_without_waiting_island(self):
        original = self.srv.MODE_UDP_STREAMS_BY_GAME_MODE
        self.srv.MODE_UDP_STREAMS_BY_GAME_MODE = {
            101: {
                'mode_name': 'zombie_pve',
                'flow_type': 'direct_pve',
                'direct_welcome': b'direct-welcome',
                'direct_stream': [(0, b'direct-packet')],
            }
        }
        self.srv.UDP_HELLO_COUNTS_BY_IP.clear()
        try:
            session = self.srv.make_udp_session(('127.0.0.1', 20003), 101)
            self.assertEqual(session['stage'], 'direct_pve')
            self.assertEqual(session['welcome'], b'direct-welcome')
            self.assertEqual(session['stream'], [(0, b'direct-packet')])
            self.assertEqual(session['label'], 'direct-pve')
            self.assertEqual(session['expected_cmd100_bytes'], 868)
        finally:
            self.srv.MODE_UDP_STREAMS_BY_GAME_MODE = original
            self.srv.UDP_HELLO_COUNTS_BY_IP.clear()

    def test_mode_udp_sessions_reject_unverified_modes(self):
        self.assertIsNone(
            self.srv.make_udp_session(('127.0.0.1', 20004), 999)
        )

    def test_mode_tcp_schedule_uses_absolute_deadlines_and_preserves_order(self):
        class Clock:
            now = 10.0
            def monotonic(self):
                return self.now

        class StopEvent:
            stopped = False
            def __init__(self, clock):
                self.clock = clock
            def wait(self, timeout):
                self.clock.now += max(0.0, timeout)
                return self.stopped
            def is_set(self):
                return self.stopped
            def set(self):
                self.stopped = True

        class FakeSocket:
            def __init__(self):
                self.sent = []
            def sendall(self, payload):
                self.sent.append(payload)

        clock = Clock()
        stop = StopEvent(clock)
        conn = FakeSocket()
        lock = threading.Lock()
        first = b"\x08\x00\x00\x00\x10" + b"\x08\x01\x10\x08\x20\x02\x2a\x05hello"
        second = b"\x08\x00\x00\x00\x10" + b"\x08\x02\x10\x08\x20\x02\x2a\x05world"
        schedule = [(100, first), (300, second)]
        with mock.patch.object(self.srv.time, "monotonic", side_effect=clock.monotonic):
            self.srv.send_mode_tcp_schedule(conn, schedule, 10.0, stop, lock)
        self.assertEqual(conn.sent, [first, second])
        self.assertAlmostEqual(clock.now, 10.3, places=6)

    def test_mode_tcp_schedule_stops_when_connection_is_cancelled(self):
        class Clock:
            def monotonic(self):
                return 0.0

        class StopEvent:
            def wait(self, _timeout):
                return True
            def is_set(self):
                return True

        class FakeSocket:
            def __init__(self):
                self.sent = []
            def sendall(self, payload):
                self.sent.append(payload)

        conn = FakeSocket()
        with mock.patch.object(self.srv.time, "monotonic", side_effect=Clock().monotonic):
            self.srv.send_mode_tcp_schedule(
                conn, [(100, b"\x08\x00\x00\x00\x10abcde")],
                0.0, StopEvent(), threading.Lock(),
            )
        self.assertEqual(conn.sent, [])

    def test_main_tcp_keepalive_ack_and_frame_order(self):
        body = b"captured-match-start"
        frame = b"\x03\x01" + len(body).to_bytes(4, "big") + body
        events, remainder = self.srv.parse_main_tcp_buffer(
            b"\x02\x01" + frame + b"\x02"
        )
        self.assertEqual(events, [
            ("keepalive", b"\x02"),
            ("frame", frame),
        ])
        self.assertEqual(remainder, b"\x02")

    def test_main_tcp_partial_keepalive_and_frame_are_buffered(self):
        body = b"captured-match-start"
        frame = b"\x03\x01" + len(body).to_bytes(4, "big") + body
        events, remainder = self.srv.parse_main_tcp_buffer(b"\x02")
        self.assertEqual(events, [])
        self.assertEqual(remainder, b"\x02")
        events, remainder = self.srv.parse_main_tcp_buffer(remainder + b"\x01" + frame[:5])
        self.assertEqual(events, [("keepalive", b"\x02")])
        self.assertEqual(remainder, frame[:5])
        events, remainder = self.srv.parse_main_tcp_buffer(remainder + frame[5:])
        self.assertEqual(events, [("frame", frame)])
        self.assertEqual(remainder, b"")

    def test_main_tcp_rejects_unknown_control_prefix(self):
        with self.assertRaisesRegex(ValueError, "unknown main TCP control"):
            self.srv.parse_main_tcp_buffer(b"\x02\x00")

    def test_partial_frame_is_buffered(self):
        hello = b"\x01\x01" + (553).to_bytes(4, "big") + b"A" * 553
        replies, remainder = self.srv.process_aux_tcp_buffer(hello[:100])
        self.assertEqual(replies, [])
        self.assertEqual(remainder, hello[:100])
        replies, remainder = self.srv.process_aux_tcp_buffer(
            remainder + hello[100:]
        )
        self.assertEqual(remainder, b"")
        self.assertEqual(replies, [b"\x02\x01\x00\x00\x00\x00"])


if __name__ == "__main__":
    unittest.main()
