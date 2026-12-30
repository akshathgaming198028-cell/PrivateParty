#!/usr/bin/env python3
"""Verify the mode data and routing modules inside a built 1.39 APK."""
from __future__ import annotations

import io
import sys
import tempfile
import zipfile
from pathlib import Path

APK = Path(sys.argv[1])
REQUIRED = {
    "alpha_srv.py",
    "replies_data.py",
    "guest_accounts.py",
    "mode_streams_data.py",
    "udp_capture_data.py",
    "mode_tcp_schedule_data.py",
    "mode_routing.py",
    "matchmaking_protocol.py",
}


def main():
    with zipfile.ZipFile(APK) as apk:
        app_imy = apk.read("assets/chaquopy/app.imy")
    with zipfile.ZipFile(io.BytesIO(app_imy)) as embedded:
        names = set(embedded.namelist())
        missing = REQUIRED - names
        if missing:
            raise SystemExit("APK app.imy missing: " + ", ".join(sorted(missing)))
        with tempfile.TemporaryDirectory() as temp:
            embedded.extractall(temp)
            sys.path.insert(0, temp)
            import mode_streams_data
            import udp_capture_data
            import mode_tcp_schedule_data
            import alpha_srv

            expected_modes = {"classic_br", "clash_squad", "zombie_pve"}
            if set(mode_streams_data.MODE_STREAMS) != expected_modes:
                raise SystemExit("unexpected mode stream map: " +
                                 repr(sorted(mode_streams_data.MODE_STREAMS)))
            if set(mode_tcp_schedule_data.MODE_TCP_SCHEDULES) != {1, 15, 101}:
                raise SystemExit("mode TCP schedule module is incomplete")
            if not udp_capture_data.WAIT_STREAM_B64 or not udp_capture_data.BATTLE_STREAM_B64:
                raise SystemExit("legacy UDP capture module is empty")
            if alpha_srv.MODE_TCP_SCHEDULES_IMPORT_ERROR is not None:
                raise SystemExit("embedded server failed to import mode TCP schedules: " +
                                 alpha_srv.MODE_TCP_SCHEDULES_IMPORT_ERROR)
            if set(alpha_srv.MODE_TCP_SCHEDULES) != {1, 15, 101}:
                raise SystemExit("embedded server did not load all TCP schedules")
            if set(alpha_srv.MODE_UDP_STREAMS_BY_GAME_MODE) != {1, 15, 101}:
                raise SystemExit("embedded server did not load all mode UDP streams")
            if alpha_srv.PVP_STAGE_TRACKER is None or alpha_srv.parse_client_match_start is None:
                raise SystemExit("embedded server mode-routing dependencies did not import")

            print("APK embedded Python files:")
            for name in sorted(REQUIRED):
                print("  " + name)
            print("Embedded alpha_srv import: OK")
            print("MODE_TCP_SCHEDULES_IMPORT_ERROR: None")
            print("Loaded TCP schedule modes: 1, 15, 101")
            print("Loaded mode-indexed UDP stream modes: 1, 15, 101")
            print("Mode routing and matchmaking protocol imports: OK")


if __name__ == "__main__":
    main()
