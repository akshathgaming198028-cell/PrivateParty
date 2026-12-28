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
        fake.TCP_CONV_B64 = base64.b64encode(zlib.compress(b"[]")).decode()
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

    def test_observed_10702_hello_notify_and_keepalive(self):
        hello = b"\\x01\\x01" + (553).to_bytes(4, "big") + b"A" * 553
        notify = b"\\x12\\x01" + (11).to_bytes(4, "big") + b"B" * 11
        keepalive = b"\\x02\\x01"
        replies, remainder = self.srv.process_aux_tcp_buffer(
            hello + notify + keepalive
        )
        self.assertEqual(remainder, b"")
        self.assertEqual(replies, [
            b"\\x02\\x01\\x00\\x00\\x00\\x00",
            b"\\x02",
        ])

    def test_partial_frame_is_buffered(self):
        hello = b"\\x01\\x01" + (553).to_bytes(4, "big") + b"A" * 553
        replies, remainder = self.srv.process_aux_tcp_buffer(hello[:100])
        self.assertEqual(replies, [])
        self.assertEqual(remainder, hello[:100])
        replies, remainder = self.srv.process_aux_tcp_buffer(
            remainder + hello[100:]
        )
        self.assertEqual(remainder, b"")
        self.assertEqual(replies, [b"\\x02\\x01\\x00\\x00\\x00\\x00"])


if __name__ == "__main__":
    unittest.main()
