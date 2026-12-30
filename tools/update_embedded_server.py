#!/usr/bin/env python3
"""Incrementally update the embedded Chaquopy server and optional UDP data module.

This deliberately starts from the already-integrated Barbosa139-srv.apk.
It does not rebuild the client from BarbosaReferenceOG.apk.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path

APP_IMY = "assets/chaquopy/app.imy"
LOCAL_CONFIG = "assets/localConfig.json"
BILLBOARD_MESSAGE = "Welcome to Infernuzz's Offline Game"
DEBUG_INFO_OVERRIDE = "debugInfoOverride"
DEBUG_INFO_DISPLAY = "debugInfoDisplay"
ENTRY_MODULE = "alpha_srv.py"
UDP_CAPTURE_MODULE = "udp_capture_data.py"
MODE_STREAMS_MODULE = "mode_streams_data.py"
MODE_TCP_SCHEDULE_MODULE = "mode_tcp_schedule_data.py"
MATCHMAKING_PROTOCOL_MODULE = "matchmaking_protocol.py"
MODE_ROUTING_MODULE = "mode_routing.py"
REPLIES_DATA_MODULE = "replies_data.py"
GUEST_ACCOUNTS_MODULE = "guest_accounts.py"


def replace_server_module(
    base_apk: Path,
    output_apk: Path,
    server_module: Path,
    udp_capture_data: Path | None = None,
    mode_streams_data: Path | None = None,
    mode_tcp_schedule_data: Path | None = None,
    matchmaking_protocol: Path | None = None,
    mode_routing: Path | None = None,
    replies_data: Path | None = None,
    guest_accounts: Path | None = None,
) -> None:
    if base_apk.resolve() == output_apk.resolve():
        raise ValueError("input and output APK paths must differ")
    with zipfile.ZipFile(base_apk, "r") as apk:
        if APP_IMY not in apk.namelist():
            raise RuntimeError(f"base APK is missing {APP_IMY}")
        if LOCAL_CONFIG not in apk.namelist():
            raise RuntimeError(f"base APK is missing {LOCAL_CONFIG}; cannot set the offline billboard")
        try:
            local_config = json.loads(apk.read(LOCAL_CONFIG).decode("utf-8"))
        except Exception as exc:
            raise RuntimeError(f"base APK has invalid {LOCAL_CONFIG}") from exc
        if not isinstance(local_config, dict):
            raise RuntimeError(f"{LOCAL_CONFIG} must contain a JSON object")
        local_config["BillboardDesc"] = BILLBOARD_MESSAGE
        # 1.39 GameConfig.LocalConfig exposes these exact fields. The native
        # DisplayDebugInfo getter returns debugInfoDisplay when debugInfoOverride
        # is true; ShowDebugInfo then honors that nullable override.
        local_config[DEBUG_INFO_OVERRIDE] = True
        local_config[DEBUG_INFO_DISPLAY] = True
        updated_local_config = json.dumps(local_config, separators=(",", ":")).encode("utf-8")
        original_imy = apk.read(APP_IMY)

        with zipfile.ZipFile(io.BytesIO(original_imy), "r") as app:
            names = set(app.namelist())
            if ENTRY_MODULE not in names:
                raise RuntimeError(f"embedded app is missing {ENTRY_MODULE}")
            if "replies_data.py" not in names:
                raise RuntimeError("embedded app is missing replies_data.py")
            app_buffer = io.BytesIO()
            with zipfile.ZipFile(app_buffer, "w", compression=zipfile.ZIP_DEFLATED) as updated_app:
                for info in app.infolist():
                    if info.filename == ENTRY_MODULE:
                        payload = server_module.read_bytes()
                    elif info.filename == UDP_CAPTURE_MODULE and udp_capture_data is not None:
                        payload = udp_capture_data.read_bytes()
                    elif info.filename == MODE_STREAMS_MODULE and mode_streams_data is not None:
                        payload = mode_streams_data.read_bytes()
                    elif info.filename == MODE_TCP_SCHEDULE_MODULE and mode_tcp_schedule_data is not None:
                        payload = mode_tcp_schedule_data.read_bytes()
                    elif info.filename == MATCHMAKING_PROTOCOL_MODULE and matchmaking_protocol is not None:
                        payload = matchmaking_protocol.read_bytes()
                    elif info.filename == MODE_ROUTING_MODULE and mode_routing is not None:
                        payload = mode_routing.read_bytes()
                    elif info.filename == REPLIES_DATA_MODULE and replies_data is not None:
                        payload = replies_data.read_bytes()
                    elif info.filename == GUEST_ACCOUNTS_MODULE and guest_accounts is not None:
                        payload = guest_accounts.read_bytes()
                    else:
                        payload = app.read(info)
                    updated_app.writestr(info, payload)
                if udp_capture_data is not None and UDP_CAPTURE_MODULE not in names:
                    updated_app.writestr(UDP_CAPTURE_MODULE, udp_capture_data.read_bytes())
                if mode_streams_data is not None and MODE_STREAMS_MODULE not in names:
                    updated_app.writestr(MODE_STREAMS_MODULE, mode_streams_data.read_bytes())
                if mode_tcp_schedule_data is not None and MODE_TCP_SCHEDULE_MODULE not in names:
                    updated_app.writestr(MODE_TCP_SCHEDULE_MODULE, mode_tcp_schedule_data.read_bytes())
                if matchmaking_protocol is not None and MATCHMAKING_PROTOCOL_MODULE not in names:
                    updated_app.writestr(MATCHMAKING_PROTOCOL_MODULE, matchmaking_protocol.read_bytes())
                if mode_routing is not None and MODE_ROUTING_MODULE not in names:
                    updated_app.writestr(MODE_ROUTING_MODULE, mode_routing.read_bytes())
                if replies_data is not None and REPLIES_DATA_MODULE not in names:
                    updated_app.writestr(REPLIES_DATA_MODULE, replies_data.read_bytes())
                if guest_accounts is not None and GUEST_ACCOUNTS_MODULE not in names:
                    updated_app.writestr(GUEST_ACCOUNTS_MODULE, guest_accounts.read_bytes())
            new_imy = app_buffer.getvalue()

        output_apk.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output_apk, "w") as rebuilt:
            for info in apk.infolist():
                # Remove stale JAR signatures; apksigner adds fresh v2/v3 signatures.
                if info.filename.startswith("META-INF/"):
                    continue
                if info.filename == APP_IMY:
                    payload = new_imy
                elif info.filename == LOCAL_CONFIG:
                    payload = updated_local_config
                else:
                    payload = apk.read(info)
                rebuilt.writestr(info, payload)

    # Re-open and verify embedded modules before the caller signs the APK.
    with zipfile.ZipFile(output_apk, "r") as rebuilt:
        embedded = rebuilt.read(APP_IMY)
        verified_config = json.loads(rebuilt.read(LOCAL_CONFIG).decode("utf-8"))
        if verified_config.get("BillboardDesc") != BILLBOARD_MESSAGE:
            raise RuntimeError("local billboard config verification failed")
        if verified_config.get(DEBUG_INFO_OVERRIDE) is not True:
            raise RuntimeError("local debug-info override verification failed")
        if verified_config.get(DEBUG_INFO_DISPLAY) is not True:
            raise RuntimeError("local debug-info display verification failed")
    with zipfile.ZipFile(io.BytesIO(embedded), "r") as app:
        actual = app.read(ENTRY_MODULE)
        if actual != server_module.read_bytes():
            raise RuntimeError("embedded server module verification failed")
        if "replies_data.py" not in app.namelist():
            raise RuntimeError("replies_data.py was not preserved")
        if udp_capture_data is not None:
            actual_udp = app.read(UDP_CAPTURE_MODULE)
            if actual_udp != udp_capture_data.read_bytes():
                raise RuntimeError("embedded UDP capture module verification failed")
        if mode_streams_data is not None:
            actual_modes = app.read(MODE_STREAMS_MODULE)
            if actual_modes != mode_streams_data.read_bytes():
                raise RuntimeError("embedded mode streams module verification failed")
        if mode_tcp_schedule_data is not None:
            actual_schedule = app.read(MODE_TCP_SCHEDULE_MODULE)
            if actual_schedule != mode_tcp_schedule_data.read_bytes():
                raise RuntimeError("embedded mode TCP schedule module verification failed")
        if matchmaking_protocol is not None:
            actual_protocol = app.read(MATCHMAKING_PROTOCOL_MODULE)
            if actual_protocol != matchmaking_protocol.read_bytes():
                raise RuntimeError("embedded matchmaking protocol module verification failed")
        if mode_routing is not None:
            actual_routing = app.read(MODE_ROUTING_MODULE)
            if actual_routing != mode_routing.read_bytes():
                raise RuntimeError("embedded mode routing module verification failed")
        if replies_data is not None:
            actual_replies = app.read(REPLIES_DATA_MODULE)
            if actual_replies != replies_data.read_bytes():
                raise RuntimeError("embedded replies data module verification failed")
        if guest_accounts is not None:
            actual_accounts = app.read(GUEST_ACCOUNTS_MODULE)
            if actual_accounts != guest_accounts.read_bytes():
                raise RuntimeError("embedded guest account module verification failed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, type=Path,
                        help="existing integrated Barbosa139-srv.apk")
    parser.add_argument("--server", required=True, type=Path,
                        help="updated srv_139.py to embed as alpha_srv.py")
    parser.add_argument("--udp-capture-data", type=Path,
                        help="generated UDP capture module to embed as udp_capture_data.py")
    parser.add_argument("--mode-streams-data", type=Path,
                        help="generated mode-indexed UDP capture module to embed")
    parser.add_argument("--mode-tcp-schedule-data", type=Path,
                        help="generated mode-specific timed TCP schedule module to embed")
    parser.add_argument("--matchmaking-protocol", type=Path,
                        help="strict matchmaking TCP protobuf parser module to embed")
    parser.add_argument("--mode-routing", type=Path,
                        help="mode routing and PvP stage tracker module to embed")
    parser.add_argument("--replies-data", type=Path,
                        help="generated active-branch replies_data.py module to embed")
    parser.add_argument("--guest-accounts", type=Path,
                        help="durable guest account store module to embed as guest_accounts.py")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    replace_server_module(args.base, args.output, args.server,
                          args.udp_capture_data, args.mode_streams_data,
                          args.mode_tcp_schedule_data, args.matchmaking_protocol,
                          args.mode_routing, args.replies_data, args.guest_accounts)
    print(f"Updated embedded server in existing APK: {args.output}")
    print("Original client APK entries were copied; only app.imy was replaced.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"APK UPDATE ERROR: {exc}", file=sys.stderr)
        raise
