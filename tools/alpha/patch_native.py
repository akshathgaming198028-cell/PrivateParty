#!/usr/bin/env python3
"""Apply verified byte patches to one native library entry inside an APK.

Usage: patch_native.py <in.apk> <entry> <patches.json> <out.apk>
The on-disk 1.39 libil2cpp.so stores its code XOR-encoded with 0x4B, so
offsets, "expect" and "set" are written as DECODED bytes (hex) and encoded
here. A patch is refused unless the current bytes decode to "expect".
"""
import json
import sys
import zipfile

KEY = 0x4B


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
        cur = bytes(b ^ KEY for b in lib[off:off + len(expect)])
        if cur != expect:
            raise SystemExit("refusing patch at %s: found %s, expected %s" % (p["offset"], cur.hex(), expect.hex()))
        lib[off:off + len(new)] = bytes(b ^ KEY for b in new)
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
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
