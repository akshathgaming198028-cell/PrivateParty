#!/usr/bin/env python3
"""Apply verified byte patches to one NATIVE library entry inside an APK, stored as plain bytes.

Usage: patch_plain.py <in.apk> <entry> <patches.json> <out.apk>
Each patch: {"offset": "0x...", "expect": "hex", "set": "hex"}. Refused unless the
current bytes equal "expect" exactly. Used for libtersafe2.so (not XOR-encoded).
"""
import json
import sys
import zipfile


def main(src, entry, patch_file, dst):
    patches = json.load(open(patch_file))
    with zipfile.ZipFile(src) as zin:
        lib = bytearray(zin.read(entry))
    for p in patches:
        off = int(p["offset"], 16)
        expect = bytes.fromhex(p["expect"])
        new = bytes.fromhex(p["set"])
        if len(expect) != len(new):
            raise SystemExit("expect/set length mismatch at " + p["offset"])
        cur = bytes(lib[off:off + len(expect)])
        if cur != expect:
            raise SystemExit("refusing patch at %s: found %s, expected %s" % (p["offset"], cur.hex(), expect.hex()))
        lib[off:off + len(new)] = new
        print("patched %s: %s -> %s" % (p["offset"], expect.hex(), new.hex()))
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if info.filename.startswith("META-INF/") and info.filename.endswith((".SF", ".RSA", ".DSA", ".EC", "MANIFEST.MF")):
                continue
            data = bytes(lib) if info.filename == entry else zin.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.external_attr = info.external_attr
            zi.compress_type = info.compress_type
            zout.writestr(zi, data)
    print("wrote", dst)


if __name__ == "__main__":
    main(*sys.argv[1:5])
