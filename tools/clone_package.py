#!/usr/bin/env python3
"""Make a separate-install clone of an APK: change only its identity.

Usage: clone_package.py <in.apk> <out.apk> <new_pkg>

- Replaces the package attribute (exact string "com.dts.freefireth") in the
  binary AndroidManifest.xml and the package name in resources.arsc.
- Renames custom permissions that would collide with the original install
  (INSTALL_FAILED_DUPLICATE_PERMISSION). Class names are left alone, because the
  dex code still lives under the original namespace.
- Same-length replacement only, so no binary XML or table rebuild is needed.
"""
import re
import struct
import sys
import zipfile

OLD = "com.dts.freefireth"
ROLE_PERMS = [OLD + ".permission.C2D_MESSAGE"]


def u16(s):
    return s.encode("utf-16-le")


def patch_manifest(data, new):
    assert len(new) == len(OLD), "new package name must be 18 chars"
    n = 0
    # exact package attribute string: UTF-16 chars followed by the string terminator
    pat = re.compile(re.escape(u16(OLD)) + rb"(?=\x00\x00)")
    data, k = pat.subn(u16(new), data)
    n += k
    for p in ROLE_PERMS:
        new_p = new + p[len(OLD):]
        data, k = re.subn(re.escape(u16(p)), u16(new_p), data)
        n += k
    return data, n


def patch_arsc(data, new):
    # ResTable_package.name: 128 UTF-16 code units at offset 12 of each package chunk
    n = 0
    old_b = u16(OLD)
    idx = data.find(old_b)
    while idx != -1:
        if idx % 2 == 0:  # aligned name field
            data = data[:idx] + u16(new) + data[idx + len(old_b):]
            n += 1
        idx = data.find(old_b, idx + len(old_b))
    return data, n


def main():
    src, dst, new = sys.argv[1], sys.argv[2], sys.argv[3]
    if len(new) != len(OLD):
        sys.exit("new package must be %d characters" % len(OLD))
    with zipfile.ZipFile(src) as zin, open(dst, "wb") as fh, zipfile.ZipFile(fh, "w") as zout:
        for info in zin.infolist():
            if re.match(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))$", info.filename):
                continue  # old signature: the clone is re-signed by the caller
            data = zin.read(info.filename)
            if info.filename == "AndroidManifest.xml":
                data, n = patch_manifest(data, new)
                print("manifest replacements:", n)
            elif info.filename == "resources.arsc":
                data, n = patch_arsc(data, new)
                print("resources.arsc replacements:", n)
            stored = info.filename.endswith((".so", ".arsc"))
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.external_attr = info.external_attr
            zi.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            if stored:
                # Page-align stored native libraries so Android can map them from the APK.
                name_len = len(info.filename.encode())
                pos = fh.tell()
                pad = (-(pos + 30 + name_len)) % 4096
                while pad < 4:
                    pad += 4096
                zi.extra = struct.pack("<HH", 0xD935, pad - 4) + b"\0" * (pad - 4)
            zout.writestr(zi, data)
    print("wrote", dst)


if __name__ == "__main__":
    main()
