#!/usr/bin/env python3
from __future__ import annotations

import base64
import io
import sys
import tempfile
import types
import unittest
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AuxiliaryTcpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        login_b64 = (ROOT / "docs/server/login_data_local.b64").read_text().strip()
        fake = types.ModuleType("replies_data")
        fake.DATA = {}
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

    def test_udp_hello_heartbeat_and_match_request_routing(self):
        hello = b"\\x6c\\x00\\x01\\x01" + b"\\x00" * 24
        replies, event = self.srv.process_udp_packet(hello)
        self.assertEqual([len(x) for x in replies], [14, 40])
        self.assertIn("HELLO", event)

        heartbeat = b"\\x6c\\x00\\x00\\x02" + b"\\x00" * 8
        replies, event = self.srv.process_udp_packet(heartbeat)
        self.assertEqual(replies, [heartbeat])
        self.assertIn("heartbeat", event)

        for size in (780, 868):
            match_request = b"\\x6c\\x00\\x02\\x64\\x00" + b"\\x00" * (size - 5)
            replies, event = self.srv.process_udp_packet(match_request)
            self.assertEqual(replies, [])
            self.assertIn("cmd=100", event)
            self.assertIn("no match-state reply", event)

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
