#!/usr/bin/env python3
"""Incrementally replace the embedded Chaquopy server module in an existing APK.

This deliberately starts from the already-integrated Barbosa139-srv.apk.
It does not rebuild the client from BarbosaReferenceOG.apk.
"""
from __future__ import annotations

import argparse
import io
import sys
import zipfile
from pathlib import Path

APP_IMY = "assets/chaquopy/app.imy"
ENTRY_MODULE = "alpha_srv.py"


def replace_server_module(base_apk: Path, output_apk: Path, server_module: Path) -> None:
    if base_apk.resolve() == output_apk.resolve():
        raise ValueError("input and output APK paths must differ")
    with zipfile.ZipFile(base_apk, "r") as apk:
        if APP_IMY not in apk.namelist():
            raise RuntimeError(f"base APK is missing {APP_IMY}")
        original_imy = apk.read(APP_IMY)

        with zipfile.ZipFile(io.BytesIO(original_imy), "r") as app:
            names = set(app.namelist())
            if ENTRY_MODULE not in names:
                raise RuntimeError(f"embedded app is missing {ENTRY_MODULE}")
            if "replies_data.py" not in names:
                raise RuntimeError("embedded app is missing replies_data.py")
            app_buffer = io.BytesIO()
            with zipfile.ZipFile(app_buffer, "w") as updated_app:
                for info in app.infolist():
                    payload = (
                        server_module.read_bytes()
                        if info.filename == ENTRY_MODULE
                        else app.read(info)
                    )
                    updated_app.writestr(info, payload)
            new_imy = app_buffer.getvalue()

        output_apk.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output_apk, "w") as rebuilt:
            for info in apk.infolist():
                # Remove stale JAR signatures; apksigner adds fresh v2/v3 signatures.
                if info.filename.startswith("META-INF/"):
                    continue
                payload = new_imy if info.filename == APP_IMY else apk.read(info)
                rebuilt.writestr(info, payload)

    # Re-open and verify the embedded module before the caller signs the APK.
    with zipfile.ZipFile(output_apk, "r") as rebuilt:
        embedded = rebuilt.read(APP_IMY)
    with zipfile.ZipFile(io.BytesIO(embedded), "r") as app:
        actual = app.read(ENTRY_MODULE)
        if actual != server_module.read_bytes():
            raise RuntimeError("embedded server module verification failed")
        if "replies_data.py" not in app.namelist():
            raise RuntimeError("replies_data.py was not preserved")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, type=Path,
                        help="existing integrated Barbosa139-srv.apk")
    parser.add_argument("--server", required=True, type=Path,
                        help="updated srv_139.py to embed as alpha_srv.py")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    replace_server_module(args.base, args.output, args.server)
    print(f"Updated embedded server in existing APK: {args.output}")
    print("Original client APK entries were copied; only app.imy was replaced.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"APK UPDATE ERROR: {exc}", file=sys.stderr)
        raise
