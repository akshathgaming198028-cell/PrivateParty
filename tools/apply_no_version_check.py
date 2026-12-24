#!/usr/bin/env python3
"""Enable NoVersionCheck in the 1.7.16 hot-update context (libil2cpp.so, armeabi-v7a).

Decoded from the 1.7.16 dump and the uploaded logcat:
  ResHotUpdaterContext.NoVersionCheck is at +0x34. The Alpha lobby reference (skipVersionCheck)
  runs with this flag on. In 1.7.16 it is written as 0 at UILauncherController.CheckVersion:
    0x92C5C4  mov r1, #0        (e3a01000)
    0x92C5CC  strb r1, [r4,#0x34]   NoVersionCheck = 0
  Changing the mov to #1 sets NoVersionCheck = 1 (the same as the Alpha reference).
  With the flag set, ResHotUpdater.onRemoveVersionInfoLoaded (0xD25CC0) takes the branch at
  0xD25CC4 (bne 0xD25DD0) and skips the file-list comparison that dereferenced the missing
  version data, which is the SIGSEGV in the logcat.

Usage: python3 apply_no_version_check.py <in.apk> <out.apk>
"""
import struct, sys, zipfile

LIB = "lib/armeabi-v7a/libil2cpp.so"
PC = 0x92C5C4
EXPECT_OLD = 0xE3A01000  # mov r1, #0
NEW = 0xE3A01001         # mov r1, #1


def file_off(so, va):
    phoff = struct.unpack_from("<I", so, 0x1C)[0]
    phentsize, phnum = struct.unpack_from("<HH", so, 0x2A)
    for i in range(phnum):
        t, off, pva, pa, fsz, msz, flags, al = struct.unpack_from("<8I", so, phoff + i * phentsize)
        if t == 1 and pva <= va < pva + fsz:
            return va - pva + off
    raise SystemExit("address not in a load segment: %#x" % va)


def patch_lib(so):
    so = bytearray(so)
    off = file_off(so, PC)
    cur, = struct.unpack_from("<I", so, off)
    assert cur == EXPECT_OLD, "unexpected bytes at %#x: %#x" % (PC, cur)
    struct.pack_into("<I", so, off, NEW)
    return bytes(so)


def main(src, dst):
    zin = zipfile.ZipFile(src)
    zout = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        if info.filename.startswith("META-INF/"):
            continue
        data = zin.read(info.filename)
        if info.filename == LIB:
            data = patch_lib(data)
        stored = info.filename.endswith((".so", ".arsc"))
        zout.writestr(info.filename, data,
                      compress_type=zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED)
    zout.close()
    print("patched ->", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
