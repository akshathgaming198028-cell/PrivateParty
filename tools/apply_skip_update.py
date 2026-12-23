#!/usr/bin/env python3
"""Force hot-update success in 1.7.16 (libil2cpp.so, armeabi-v7a).

ResHotUpdater.NotifyHotUpdateFinished(this, result, error) at RVA 0xD23C5C.
Patches two register moves so the finish callback always gets result=true, error=0:
  0xD23C70  mov r8, r2  -> mov r8, #0
  0xD23C78  mov r6, r1  -> mov r6, #1
Usage: python3 apply_skip_update.py <in.apk> <out.apk>
"""
import struct, sys, zipfile

LIB = "lib/armeabi-v7a/libil2cpp.so"
PATCHES = {
    0xD23C70: (0xE1A08002, 0xE3A08000),  # mov r8, r2 -> mov r8, #0
    0xD23C78: (0xE1A06001, 0xE3A06001),  # mov r6, r1 -> mov r6, #1
}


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
    for va, (old, new) in PATCHES.items():
        off = file_off(so, va)
        cur, = struct.unpack_from("<I", so, off)
        assert cur == old, "unexpected bytes at %#x: %#x" % (va, cur)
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
