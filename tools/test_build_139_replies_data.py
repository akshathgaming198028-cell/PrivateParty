#!/usr/bin/env python3
import base64
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_139_replies_data import build_replies_data, read_varint


def varint(value):
    out = bytearray()
    while value > 0x7F:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def string_field(number, value):
    data = value.encode("utf-8")
    return varint((number << 3) | 2) + varint(len(data)) + data


def length_field_values(message, wanted_field):
    values = []
    pos = 0
    while pos < len(message):
        tag, pos = read_varint(message, pos)
        field, wire = tag >> 3, tag & 7
        if wire == 0:
            _, pos = read_varint(message, pos)
        elif wire == 1:
            pos += 8
        elif wire == 2:
            size, pos = read_varint(message, pos)
            payload = message[pos:pos + size]
            pos += size
            if field == wanted_field:
                values.append(payload)
        elif wire == 5:
            pos += 4
        else:
            raise ValueError("unsupported wire type")
    return values


def field_numbers(message):
    numbers = []
    pos = 0
    while pos < len(message):
        tag, pos = read_varint(message, pos)
        field, wire = tag >> 3, tag & 7
        numbers.append((field, wire))
        if wire == 0:
            _, pos = read_varint(message, pos)
        elif wire == 1:
            pos += 8
        elif wire == 2:
            size, pos = read_varint(message, pos)
            pos += size
        elif wire == 5:
            pos += 4
        else:
            raise ValueError("unsupported wire type")
    return numbers


class RuntimeReplyBuilderTests(unittest.TestCase):
    def test_filters_oauth_fixtures_and_strips_captured_majorlogin_jwt(self):
        captured_access = "CAPTURED_ACCESS_TOKEN_SENTINEL"
        captured_refresh = "CAPTURED_REFRESH_TOKEN_SENTINEL"
        captured_jwt = "CAPTURED_MAJORLOGIN_JWT_SENTINEL"
        major = (
            string_field(8, captured_jwt)
            + string_field(10, "https://captured.example/")
            + varint(8) + varint(10980827)
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            replies = root / "replies.json"
            login = root / "login.b64"
            tcp = root / "tcp.b64"
            output = root / "replies_data.py"
            fixture = {
                "POST /oauth/guest/token/grant": {"b64": base64.b64encode(
                    json.dumps({"access_token": captured_access,
                                "refresh_token": captured_refresh}).encode()).decode()},
                "GET /oauth/token/inspect": {"b64": base64.b64encode(
                    json.dumps({"access_token": captured_access}).encode()).decode()},
                "POST /MajorLogin": {"b64": base64.b64encode(major).decode()},
                "POST /GetLoginData": {"b64": base64.b64encode(b"login-data").decode()},
            }
            replies.write_text(json.dumps(fixture), encoding="utf-8")
            login.write_text("LOGIN_FIXTURE", encoding="utf-8")
            tcp.write_text("TCP_FIXTURE", encoding="utf-8")

            removed, count = build_replies_data(replies, login, tcp, output)
            spec = importlib.util.spec_from_file_location("runtime_replies_test", output)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            self.assertEqual(set(removed), {
                "POST /oauth/guest/token/grant", "GET /oauth/token/inspect"})
            self.assertEqual(count, 2)
            self.assertNotIn("POST /oauth/guest/token/grant", module.DATA)
            self.assertNotIn("GET /oauth/token/inspect", module.DATA)
            self.assertEqual(module.LOGIN_DATA_B64, "LOGIN_FIXTURE")
            self.assertEqual(module.TCP_CONV_B64, "TCP_FIXTURE")
            cleaned_major = base64.b64decode(module.DATA["POST /MajorLogin"]["b64"])
            self.assertIn((8, 2), field_numbers(cleaned_major))
            self.assertEqual(length_field_values(cleaned_major, 8), [b""])
            self.assertIn((10, 2), field_numbers(cleaned_major))
            generated = output.read_text(encoding="utf-8")
            self.assertNotIn(captured_access, generated)
            self.assertNotIn(captured_refresh, generated)
            self.assertNotIn(captured_jwt, generated)


if __name__ == "__main__":
    unittest.main()
