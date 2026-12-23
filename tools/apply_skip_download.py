#!/usr/bin/env python3
"""Skip the hot-update download start in 1.7.16 (libil2cpp.so, armeabi-v7a).

Decoded from the 1.7.16 dump:
  UILauncherController.<StartCheckVersion>c__Iterator2.MoveNext (RVA 0x92DA24)
    0x92DCDC  cmp sb, #0
    0x92DCE0  beq 0x92DD58          <- skips ResHotUpdater.StartHotUpdateDownload when sb == 0
    0x92DCF0  bl  ResHotUpdater.StartHotUpdateDownload
The Alpha lobby reference (working) never calls StartHotUpdateDownload in this state
machine, so the download start is what raises the "Download Failed, Retry?" dialog here.
This turns the guard into an unconditional branch to the same target (0x92DD58),
which is the path the Alpha reference takes.

Usage: python3 apply_skip_download.py <in.apk> <out.apk>
"""
import struct, sys, zipfile

LIB = "lib/armeabi-v7a/libil2cpp.so"
PC = 0x92DCE0
TARGET = 0x92DD58
EXPECT_OLD = 0x0A00001C  # beq 0x92DD58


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
    new = 0xEA000000 | (((TARGET - (PC + 8)) >> 2) & 0xFFFFFF)  # b 0x92DD58
    struct.pack_into("<I", so, off, new)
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
