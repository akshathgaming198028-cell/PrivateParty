#!/usr/bin/env python3
"""Transplant the in-app server (Chaquopy runtime + boot provider + config) into the 1.39 Barbosa APK.

Usage: python3 build_139.py <base.apk> <hybrid.apk> <srv_module.py> <config.json> <out.apk> <replies_data.py>
  base.apk     : Barbosa 1.39 APK with SrvBootProvider already in its manifest (decoded and rebuilt)
  hybrid.apk   : Alpha-1.0.4 lobby-offline hybrid: source of the Chaquopy classes2/3.dex, assets and libs
  srv_module   : the local reply server (exposes start())
  config.json  : localConfig.json for the game (placed in assets; the boot provider copies it out)
  replies_data : generated Python module with the reply data (imported by the server)

Differences from the 1.7.16 transplant:
  - Barbosa already has classes2.dex and classes3.dex, so the Chaquopy dex files become classes4.dex and classes5.dex
    (ART loads classesN.dex in sequence, so the names must continue from classes3.dex).
  - The 1.7.16 binary patches are not applied (the config file handles URLs and the version check).
"""
import io
import sys
import zipfile

CHAQUOPY_LIBS = [
    "libchaquopy_java.so",
    "libcrypto_chaquopy.so",
    "libcrypto_python.so",
    "libpython3.11.so",
    "libpython3.so",
    "libsqlite3_chaquopy.so",
    "libsqlite3_python.so",
    "libssl_chaquopy.so",
    "libssl_python.so",
]
APP_IMY = "assets/chaquopy/app.imy"
LOCAL_CONFIG = "assets/localConfig.json"


def main(base_path, hybrid_path, srv_path, config_path, out_path, replies_path, *runtime_module_paths):
    base = zipfile.ZipFile(base_path)
    hyb = zipfile.ZipFile(hybrid_path)
    names = set(base.namelist())

    for dex in ("classes4.dex", "classes5.dex"):
        assert dex not in names, dex + " already in base"
    assert "classes2.dex" in hyb.namelist() and "classes3.dex" in hyb.namelist(), "hybrid has no classes2/3.dex"
    for lib in CHAQUOPY_LIBS:
        assert "lib/armeabi-v7a/" + lib in hyb.namelist(), lib + " missing in hybrid"

    imy = io.BytesIO()
    with zipfile.ZipFile(imy, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(srv_path, "alpha_srv.py")
        z.write(replies_path, "replies_data.py")
        z.write("docs/server/guest_accounts.py", "guest_accounts.py")
        allowed_modules = {
            "mode_streams_data.py",
            "udp_capture_data.py",
            "mode_tcp_schedule_data.py",
            "mode_routing.py",
            "matchmaking_protocol.py",
        }
        included = set()
        for module_path in runtime_module_paths:
            module_name = module_path.rsplit("/", 1)[-1]
            if module_name not in allowed_modules:
                raise ValueError("unexpected runtime module: " + module_name)
            if module_name in included:
                raise ValueError("duplicate runtime module: " + module_name)
            z.write(module_path, module_name)
            included.add(module_name)
        if runtime_module_paths and included != allowed_modules:
            raise ValueError("runtime data module set incomplete: " +
                             ", ".join(sorted(allowed_modules - included)))

    out = zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED)
    for info in base.infolist():
        if info.filename.startswith("META-INF/"):
            continue  # re-signed afterwards
        if info.filename in (LOCAL_CONFIG, APP_IMY):
            continue  # replaced below
        out.writestr(info.filename, base.read(info.filename),
                     compress_type=zipfile.ZIP_STORED
                     if info.filename.endswith((".so", ".arsc")) else zipfile.ZIP_DEFLATED)

    out.writestr("classes4.dex", hyb.read("classes2.dex"), compress_type=zipfile.ZIP_DEFLATED)
    out.writestr("classes5.dex", hyb.read("classes3.dex"), compress_type=zipfile.ZIP_DEFLATED)

    with open(config_path, "rb") as fh:
        out.writestr(LOCAL_CONFIG, fh.read(), compress_type=zipfile.ZIP_DEFLATED)

    for n in hyb.namelist():
        if n.startswith("assets/chaquopy/") and n != APP_IMY and not n.endswith("/"):
            out.writestr(n, hyb.read(n), compress_type=zipfile.ZIP_DEFLATED)
    out.writestr(APP_IMY, imy.getvalue(), compress_type=zipfile.ZIP_DEFLATED)

    for lib in CHAQUOPY_LIBS:
        n = "lib/armeabi-v7a/" + lib
        out.writestr(n, hyb.read(n), compress_type=zipfile.ZIP_STORED)

    out.close()
    print("built", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:])
