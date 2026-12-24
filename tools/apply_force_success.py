#!/usr/bin/env python3
"""Force the 1.7.16 hot-update check callback down its success path (libil2cpp.so, armeabi-v7a).

Decoded chain (from the 1.7.16 dump):
  Dialog text  TXT_LAUNCHER_ERR_DOWNLOADFAILED  (localization key, shown by ShowMessageBox)
  Raised by    UILauncherController.OnHotUpdateError, called only from
               UILauncherController.<CheckVersion>m__0   (RVA 0x92D530)
  Decision     0x92D558  cmp r0, #0
               0x92D55C  bne 0x92D584     <- r0 != 0 goes to the success block (OnHotUpdateFinished)
               fall through (r0 == 0)     -> OnHotUpdateError / OnColdUpdate / ShowMessageBox

Replacing that bne with an unconditional b makes every result take the success block.

Usage: python3 apply_force_success.py <in.apk> <out.apk>
"""
import struct, sys, zipfile

LIB = "lib/armeabi-v7a/libil2cpp.so"
PC = 0x92D55C
TARGET = 0x92D584
EXPECT_OLD = 0x1A000008  # bne 0x92D584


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
    new = 0xEA000000 | (((TARGET - (PC + 8)) >> 2) & 0xFFFFFF)  # b 0x92D584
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
