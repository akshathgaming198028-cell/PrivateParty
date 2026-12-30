#!/usr/bin/env python3
from __future__ import annotations

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from update_embedded_server import replace_server_module


class IncrementalApkUpdaterTests(unittest.TestCase):
    def test_replaces_server_and_adds_udp_capture_without_touching_game_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "base.apk"
            output = root / "candidate.apk"
            server = root / "srv_139.py"
            udp_capture = root / "udp_capture_data.py"
            mode_streams = root / "mode_streams_data.py"
            mode_tcp_schedule = root / "mode_tcp_schedule_data.py"
            matchmaking_protocol = root / "matchmaking_protocol.py"
            mode_routing = root / "mode_routing.py"
            replies_data = root / "replies_data.py"
            guest_accounts = root / "guest_accounts.py"
            server.write_bytes(b"# updated local server\n")
            udp_capture.write_bytes(b"WAIT_STREAM_B64 = 'abc'\n")

            mode_streams.write_bytes(b"MODE_STREAMS = {}\\n")
            mode_tcp_schedule.write_bytes(b"MODE_TCP_SCHEDULES = {1: []}\\n")
            matchmaking_protocol.write_bytes(b"def parse_client_match_start(frame): return {}\\n")
            mode_routing.write_bytes(b"class PvpStageTracker: pass\\n")
            replies_data.write_bytes(b"DATA = {'POST /PlatformRegister': {'b64': 'CAE='}}\\n")
            guest_accounts.write_bytes(b"class GuestAccountStore: pass\\n")

            app_buffer = io.BytesIO()
            with zipfile.ZipFile(app_buffer, "w") as app:
                app.writestr("alpha_srv.py", b"# old server\n")
                app.writestr("replies_data.py", b"DATA = {}\n")
                app.writestr("keep.txt", b"keep")

            with zipfile.ZipFile(base, "w") as apk:
                apk.writestr("AndroidManifest.xml", b"manifest")
                apk.writestr("assets/chaquopy/app.imy", app_buffer.getvalue())
                apk.writestr("lib/armeabi-v7a/libil2cpp.so", b"native-core")
                apk.writestr("assets/game-data.bin", b"game-assets")
                apk.writestr("assets/localConfig.json", json.dumps({
                    "skipVersionCheck": True,
                    "legacyGuest": True,
                    "BillboardDesc": "",
                }))
                apk.writestr("META-INF/CERT.SF", b"old-signature")

            replace_server_module(
                base, output, server, udp_capture, mode_streams,
                mode_tcp_schedule, matchmaking_protocol, mode_routing,
                replies_data, guest_accounts,
            )

            with zipfile.ZipFile(output, "r") as apk:
                names = set(apk.namelist())
                self.assertNotIn("META-INF/CERT.SF", names)
                self.assertEqual(apk.read("AndroidManifest.xml"), b"manifest")
                self.assertEqual(apk.read("lib/armeabi-v7a/libil2cpp.so"), b"native-core")
                self.assertEqual(apk.read("assets/game-data.bin"), b"game-assets")
                config = json.loads(apk.read("assets/localConfig.json").decode("utf-8"))
                self.assertEqual(config["BillboardDesc"], "Welcome to Infernuzz's Offline Game")
                self.assertTrue(config["legacyGuest"])
                self.assertTrue(config["skipVersionCheck"])
                self.assertIs(config["debugInfoOverride"], True)
                self.assertIs(config["debugInfoDisplay"], True)
                embedded = apk.read("assets/chaquopy/app.imy")

            with zipfile.ZipFile(io.BytesIO(embedded), "r") as app:
                self.assertEqual(app.read("alpha_srv.py"), server.read_bytes())
                self.assertEqual(app.read("replies_data.py"), replies_data.read_bytes())
                self.assertEqual(app.read("guest_accounts.py"), guest_accounts.read_bytes())
                self.assertEqual(app.read("keep.txt"), b"keep")
                self.assertEqual(app.read("udp_capture_data.py"), udp_capture.read_bytes())
                self.assertEqual(app.read("mode_streams_data.py"), mode_streams.read_bytes())
                self.assertEqual(app.read("mode_tcp_schedule_data.py"), mode_tcp_schedule.read_bytes())
                self.assertEqual(app.read("matchmaking_protocol.py"), matchmaking_protocol.read_bytes())
                self.assertEqual(app.read("mode_routing.py"), mode_routing.read_bytes())

    def test_refuses_apk_without_embedded_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "base.apk"
            output = root / "candidate.apk"
            server = root / "srv_139.py"
            server.write_text("# server", encoding="utf-8")
            with zipfile.ZipFile(base, "w") as apk:
                apk.writestr("AndroidManifest.xml", b"manifest")
            with self.assertRaises(RuntimeError):
                replace_server_module(base, output, server)


if __name__ == "__main__":
    unittest.main()
