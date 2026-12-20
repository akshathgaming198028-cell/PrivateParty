#!/usr/bin/env python3
"""Build a separate-install clone of the Smoky 2022 APK.

Usage: make_clone.py <smoky22.apk> <out.apk>

- Changes only the identity strings in AndroidManifest.xml: the package value,
  the provider authorities and the C2D permission. Same byte length, so no
  binary XML rebuild. Component class names stay, because the dex code still
  lives under com.smokeydev.ff22lan (renaming them breaks dex string order).
- Replaces assets/ff22-login.html with a one-tap guest login page.
- Aligns stored entries to 4 bytes, drops the old signature, signs with a key
  generated on first run (perm.jks, like make_perm.py).
"""
import os
import re
import subprocess
import sys
import zipfile

OLD = "com.smokeydev.ff22lan"
NEW = "com.infernuzz.ff22lan"
PAIRS = [
    (OLD, NEW),
    (OLD + ".fileprovider", NEW + ".fileprovider"),
    (OLD + ".firebaseinitprovider", NEW + ".firebaseinitprovider"),
    (OLD + ".init", NEW + ".init"),
    (OLD + ".permission.C2D_MESSAGE", NEW + ".permission.C2D_MESSAGE"),
]
HERE = os.path.dirname(os.path.abspath(__file__))
LOGIN_HTML = os.path.join(HERE, "ff22-login.html")
KEY = "perm.jks"
PASS = "pocketpass"
ALIAS = "pocket"


def patch_manifest(data):
    m = bytearray(data)
    for old, new in PAIRS:
        assert len(old) == len(new)
        uo, un = old.encode("utf-16-le"), new.encode("utf-16-le")
        lp = len(old).to_bytes(2, "little")
        i = 0
        while True:
            j = m.find(lp + uo + b"\x00\x00", i)
            if j < 0:
                break
            m[j + 2:j + 2 + len(uo)] = un
            i = j + 2 + len(uo)
    return bytes(m)


def ensure_key():
    if not os.path.exists(KEY):
        subprocess.run(["keytool", "-genkeypair", "-keystore", KEY, "-storepass", PASS,
                        "-keypass", PASS, "-alias", ALIAS, "-keyalg", "RSA", "-keysize", "2048",
                        "-validity", "20000", "-dname", "CN=clone"], check=True)


def build(src_path, out_path):
    src = zipfile.ZipFile(src_path)
    html = open(LOGIN_HTML, "rb").read()
    tmp = out_path + ".unsigned"
    out = zipfile.ZipFile(tmp, "w", allowZip64=True)
    skip = lambda n: n.startswith("META-INF/") and (
        n.endswith((".SF", ".RSA", ".DSA", ".EC", ".MF")))
    for info in src.infolist():
        n = info.filename
        if skip(n):
            continue
        zi = zipfile.ZipInfo(n, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        if info.compress_type == zipfile.ZIP_STORED:
            pos = out.fp.tell()
            need = (-(pos + 30 + len(n.encode()))) % 4
            if need:
                L = need if need >= 4 else need + 4
                zi.extra = b"\xd9\x35" + (L - 4).to_bytes(2, "little") + b"\0" * (L - 4)
        with out.open(zi, "w", force_zip64=True) as dst:
            if n == "AndroidManifest.xml":
                dst.write(patch_manifest(src.read(info)))
            elif n == "assets/ff22-login.html":
                dst.write(html)
            else:
                with src.open(info) as s:
                    while True:
                        b = s.read(1 << 20)
                        if not b:
                            break
                        dst.write(b)
    out.close()
    os.replace(tmp, out_path)
    ensure_key()
    subprocess.run(["jarsigner", "-keystore", KEY, "-storepass", PASS, "-keypass", PASS,
                    "-digestalg", "SHA-256", "-sigalg", "SHA256withRSA", out_path, ALIAS], check=True)
    print("built", out_path, os.path.getsize(out_path))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
