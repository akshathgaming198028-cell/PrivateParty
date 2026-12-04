#!/usr/bin/env python3
"""Replace one native library entry in an APK, keeping every other entry unchanged.

Usage: swap_lib.py <in.apk> <lib_source.apk> <entry> <out.apk>
  entry: e.g. lib/armeabi-v7a/libil2cpp.so (must exist in both archives)
The output is unsigned; the workflow re-signs it afterwards.
"""
import sys
import zipfile


def main(src, lib_src, entry, dst):
    lib_bytes = zipfile.ZipFile(lib_src).read(entry)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        seen = False
        for info in zin.infolist():
            if info.filename.startswith("META-INF/") and info.filename.endswith((".SF", ".RSA", ".DSA", ".EC", "MANIFEST.MF")):
                continue
            data = lib_bytes if info.filename == entry else zin.read(info.filename)
            if info.filename == entry:
                seen = True
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.external_attr = info.external_attr
            zi.compress_type = info.compress_type
            zout.writestr(zi, data)
        if not seen:
            raise SystemExit("entry not found in source apk: " + entry)
    print("swapped %s (%d bytes) -> %s" % (entry, len(lib_bytes), dst))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
