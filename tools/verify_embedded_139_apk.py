#!/usr/bin/env python3
"""Verify the final 1.39 APK contains every generated server module inside app.imy."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

APP_IMY = "assets/chaquopy/app.imy"
CONFIG = "assets/localConfig.json"
REQUIRED = (
    "alpha_srv.py",
    "guest_accounts.py",
    "replies_data.py",
    "udp_capture_data.py",
    "mode_streams_data.py",
    "mode_tcp_schedule_data.py",
    "matchmaking_protocol.py",
    "mode_routing.py",
)

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def verify(apk_path: Path) -> dict:
    with zipfile.ZipFile(apk_path) as apk:
        names = set(apk.namelist())
        missing = [name for name in (APP_IMY, CONFIG) if name not in names]
        if missing:
            raise ValueError("APK missing required entries: " + ", ".join(missing))
        config = json.loads(apk.read(CONFIG).decode("utf-8"))
        if config.get("debugInfoOverride") is not True:
            raise ValueError("localConfig debugInfoOverride is not enabled")
        if config.get("debugInfoDisplay") is not True:
            raise ValueError("localConfig debugInfoDisplay is not enabled")
        with zipfile.ZipFile(io.BytesIO(apk.read(APP_IMY))) as app:
            app_names = set(app.namelist())
            missing_modules = [name for name in REQUIRED if name not in app_names]
            if missing_modules:
                raise ValueError("nested app.imy missing modules: " + ", ".join(missing_modules))
            modules = {
                name: {"bytes": len(app.read(name)), "sha256": sha256(app.read(name))}
                for name in REQUIRED
            }
        # Loose Python files beside app.imy are not a substitute for embedded imports.
        loose = sorted(
            name for name in names
            if name.startswith("assets/") and name.endswith(".py")
        )
        native_abis = sorted({
            name.split("/")[1] for name in names
            if name.startswith("lib/") and name.count("/") >= 2 and name.endswith(".so")
        })
        return {
            "apk": apk_path.name,
            "apk_bytes": apk_path.stat().st_size,
            "apk_sha256": sha256(apk_path.read_bytes()),
            "embedded_archive": APP_IMY,
            "modules": modules,
            "loose_assets_python_files": loose,
            "native_abis": native_abis,
            "local_config": {
                "debugInfoOverride": config.get("debugInfoOverride"),
                "debugInfoDisplay": config.get("debugInfoDisplay"),
                "all_keys": sorted(config.keys()),
                "network_related_fields": {
                    key: value for key, value in config.items()
                    if any(token in key.lower() for token in
                           ("server", "host", "url", "cdn", "addr", "port", "region"))
                },
            },
        }

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = verify(args.apk)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
