#!/usr/bin/env python3
"""Page-align stored native libraries in a (signed) APK, keeping every entry.

Usage: align_apk.py <in.apk> <out.apk>
Signature entries are copied as-is: v1 signatures cover entry contents, not offsets.
Run this after signing (jarsigner / apksigner rewrite the archive and lose alignment).
"""
import struct
import sys
import zipfile


def main(src, dst):
    with zipfile.ZipFile(src) as zin, open(dst, "wb") as fh, zipfile.ZipFile(fh, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.external_attr = info.external_attr
            stored = info.filename.endswith((".so", ".arsc"))
            zi.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            if stored:
                name_len = len(info.filename.encode())
                pad = (-(fh.tell() + 30 + name_len)) % 4096
                while pad < 4:
                    pad += 4096
                zi.extra = struct.pack("<HH", 0xD935, pad - 4) + b"\0" * (pad - 4)
            zout.writestr(zi, data)
    print("wrote", dst)


if __name__ == "__main__":
    main(*sys.argv[1:3])
