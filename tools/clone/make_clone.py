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
import hashlib
import os
import re
import struct
import subprocess
import sys
import zlib
import zipfile

OLD = "com.smokeydev.ff22lan"
NEW = "com.infernuzz.ff22lan"
PAIRS = [
    (OLD, NEW),
    (OLD + ".fileprovider", NEW + ".fileprovider"),
    (OLD + ".firebaseinitprovider", NEW + ".firebaseinitprovider"),
    (OLD + ".init", NEW + ".init"),
    (OLD + ".permission.C2D_MESSAGE", NEW + ".permission.C2D_MESSAGE"),
    (OLD + ".facebook.2036793259884297", NEW + ".facebook.2036793259884297"),
    # Provider classes: same namespace, different class name, so the provider names do not
    # clash with Smokey's install. Dex order was checked for these exact replacements.
    (OLD + ".FF22InitProvider", OLD + ".FF22InitProvnuzz"),
    (OLD + ".FacebookInitProvider", OLD + ".FacebookInitProvnuzz"),
]
# Only Smokey's own FF22InitProvider class is renamed in the dex. The Facebook SDK's
# com.facebook.internal.FacebookInitProvider class must keep its name. The
# com.smokeydev...FacebookInitProvider manifest entry is an authority string, not a class,
# so it is renamed in the manifest only (see PAIRS).
DEX_RENAMES = [
    (b"FF22InitProvider", b"FF22InitProvnuzz"),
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


def check_arsc(path):
    import struct
    z = zipfile.ZipFile(path)
    info = z.getinfo("resources.arsc")
    assert info.compress_type == zipfile.ZIP_STORED, "resources.arsc must be stored"
    with open(path, "rb") as f:
        f.seek(info.header_offset)
        hdr = f.read(30)
        n, m = struct.unpack("<HH", hdr[26:30])
        data_off = info.header_offset + 30 + n + m
    assert data_off % 4 == 0, "resources.arsc must be 4-byte aligned"


def patch_arsc(data):
    old = OLD.encode("utf-16-le")
    new = NEW.encode("utf-16-le")
    assert len(old) == len(new)
    assert data.count(old) == 1, "expected exactly one package name in resources.arsc"
    return data.replace(old, new)


def patch_dex(data):
    d = data
    for old, new in DEX_RENAMES:
        assert len(old) == len(new)
        d = d.replace(old, new)
    d = bytearray(d)
    d[12:32] = hashlib.sha1(bytes(d[32:])).digest()
    d[8:12] = struct.pack("<I", zlib.adler32(bytes(d[12:])) & 0xFFFFFFFF)
    return bytes(d)


def ensure_key():
    if not os.path.exists(KEY):
        subprocess.run(["keytool", "-genkeypair", "-keystore", KEY, "-storepass", PASS,
                        "-keypass", PASS, "-alias", ALIAS, "-keyalg", "RSA", "-keysize", "2048",
                        "-validity", "20000", "-dname", "CN=clone"], check=True)


def realign(path):
    """Rewrite the signed APK so stored entries are 4-byte aligned and resources.arsc is stored.
    jarsigner rewrites the archive and drops alignment, so this runs after signing.
    Signature files are copied as they are; they cover contents, not offsets."""
    src = zipfile.ZipFile(path)
    tmp = path + ".aligned"
    out = zipfile.ZipFile(tmp, "w", allowZip64=True)
    for info in src.infolist():
        n = info.filename
        zi = zipfile.ZipInfo(n, date_time=info.date_time)
        zi.external_attr = info.external_attr
        zi.compress_type = zipfile.ZIP_STORED if n == "resources.arsc" else info.compress_type
        if zi.compress_type == zipfile.ZIP_STORED:
            pos = out.fp.tell()
            need = (-(pos + 30 + len(n.encode()))) % 4
            if need:
                L = need if need >= 4 else need + 4
                zi.extra = b"\xd9\x35" + (L - 4).to_bytes(2, "little") + b"\0" * (L - 4)
        with out.open(zi, "w") as dst, src.open(info) as s:
            while True:
                b = s.read(1 << 20)
                if not b:
                    break
                dst.write(b)
    out.close()
    src.close()
    check_arsc(tmp)
    os.replace(tmp, path)


def find_apksigner():
    root = os.environ.get("ANDROID_HOME", "")
    hits = []
    for dirpath, _, files in os.walk(os.path.join(root, "build-tools")) if root else []:
        if "apksigner" in files:
            hits.append(os.path.join(dirpath, "apksigner"))
    return sorted(hits)[-1] if hits else None


def sign_v2(path):
    """Sign with apksigner (v1 + v2). apksigner does not move entries, so alignment survives."""
    apks = find_apksigner()
    if not apks:
        return False
    subprocess.run([apks, "sign", "--ks", KEY, "--ks-pass", "pass:" + PASS,
                    "--ks-key-alias", ALIAS, "--key-pass", "pass:" + PASS,
                    "--v1-signing-enabled", "true", "--v2-signing-enabled", "true", path], check=True)
    subprocess.run([apks, "verify", "--verbose", path], check=True)
    return True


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
        if n == "resources.arsc":
            # Android 11+ refuses installs unless resources.arsc is stored and 4-byte aligned
            zi.compress_type = zipfile.ZIP_STORED
        if zi.compress_type == zipfile.ZIP_STORED:
            pos = out.fp.tell()
            need = (-(pos + 30 + len(n.encode()))) % 4
            if need:
                L = need if need >= 4 else need + 4
                zi.extra = b"\xd9\x35" + (L - 4).to_bytes(2, "little") + b"\0" * (L - 4)
        with out.open(zi, "w") as dst:
            if n == "AndroidManifest.xml":
                dst.write(patch_manifest(src.read(info)))
            elif n == "assets/ff22-login.html":
                dst.write(html)
            elif re.fullmatch(r"classes\d*\.dex", n):
                dst.write(patch_dex(src.read(info)))
            elif n == "resources.arsc":
                # Unity looks up strings by package name (getIdentifier). The table's package
                # name must match the new applicationId, or the lookup returns 0 and the app crashes.
                dst.write(patch_arsc(src.read(info)))
            else:
                with src.open(info) as s:
                    while True:
                        b = s.read(1 << 20)
                        if not b:
                            break
                        dst.write(b)
    out.close()
    os.replace(tmp, out_path)
    check_arsc(out_path)
    ensure_key()
    if sign_v2(out_path):
        check_arsc(out_path)
    else:
        # fallback: v1 only, then realign because jarsigner drops alignment
        subprocess.run(["jarsigner", "-keystore", KEY, "-storepass", PASS, "-keypass", PASS,
                        "-digestalg", "SHA-256", "-sigalg", "SHA256withRSA", out_path, ALIAS], check=True)
        realign(out_path)
        subprocess.run(["jarsigner", "-verify", out_path], check=True)
    print("built", out_path, os.path.getsize(out_path))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
