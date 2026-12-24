#!/usr/bin/env python3
"""Transplant the in-app server (Chaquopy runtime + SrvBootProvider) into a 1.7.16 APK.

Usage: python3 build_srv.py <base.apk> <alpha.apk> <srv.py> <out.apk>
  base.apk   : 1.7.16 APK with the manifest already containing the SrvBootProvider <provider>
  alpha.apk  : Alpha-1.0.4 hybrid, source of classes2/3.dex, Chaquopy assets, localConfig.json and libs
  srv.py     : replacement server module (exposes start())

Fixes from the uploaded logcat:
  - localConfig.json was missing from the APK assets (provider logged FileNotFoundException)
  - libssl_chaquopy.so needs libssl_python.so, and the sqlite/crypto *_python libs too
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


def main(base_path, alpha_path, srv_path, out_path):
    base = zipfile.ZipFile(base_path)
    alpha = zipfile.ZipFile(alpha_path)
    names = set(base.namelist())

    for dex in ("classes2.dex", "classes3.dex"):
        assert dex not in names, dex + " already in base"
    assert LOCAL_CONFIG in alpha.namelist(), LOCAL_CONFIG + " missing in alpha apk"

    imy = io.BytesIO()
    with zipfile.ZipFile(imy, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(srv_path, "alpha_srv.py")

    out = zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED)
    for info in base.infolist():
        if info.filename.startswith("META-INF/"):
            continue  # re-signed afterwards
        out.writestr(info.filename, base.read(info.filename),
                     compress_type=zipfile.ZIP_STORED
                     if info.filename.endswith((".so", ".arsc")) else zipfile.ZIP_DEFLATED)

    for dex in ("classes2.dex", "classes3.dex"):
        out.writestr(dex, alpha.read(dex), compress_type=zipfile.ZIP_DEFLATED)

    out.writestr(LOCAL_CONFIG, alpha.read(LOCAL_CONFIG), compress_type=zipfile.ZIP_DEFLATED)

    for n in alpha.namelist():
        if n.startswith("assets/chaquopy/") and n != APP_IMY and not n.endswith("/"):
            out.writestr(n, alpha.read(n), compress_type=zipfile.ZIP_DEFLATED)
    out.writestr(APP_IMY, imy.getvalue(), compress_type=zipfile.ZIP_DEFLATED)

    for lib in CHAQUOPY_LIBS:
        n = "lib/armeabi-v7a/" + lib
        assert n in alpha.namelist(), n + " missing in alpha apk"
        out.writestr(n, alpha.read(n), compress_type=zipfile.ZIP_STORED)

    out.close()
    print("built", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:5])
