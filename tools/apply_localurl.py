#!/usr/bin/env python3
"""Redirect 1.7.16 server URL to 127.0.0.1:8088 (binary patch of libil2cpp.so, armeabi-v7a).

Usage: python3 apply_localurl.py <in.apk> <out.apk>
Verified offsets (1.7.16 dump):
  SelectServer call site  0xE4C060  (ldr r6,[r4,#0xc]) -> bl stub
    The next instruction (ldr r0,[r5,r0] at 0xE4C064) uses r0, so the stub saves and restores
    r0 (and r5 keeps the stack 8-byte aligned for the call).
  stub location           0x123FE88 (zero padding between exec and data segments)
  il2cpp_string_new       0xF635D4
"""
import struct, sys, zipfile

CALL = 0xE4C060
STUB = 0x123FE88
PAD_END = 0x1240000
STRING_NEW = 0xF635D4
URL = b"http://127.0.0.1:8088/\0"
LIB = "lib/armeabi-v7a/libil2cpp.so"


def bl(frm, to):
    imm = (to - (frm + 8)) >> 2
    assert -(1 << 23) <= imm < (1 << 23), "branch out of range"
    return 0xEB000000 | (imm & 0xFFFFFF)


def patch_lib(so):
    so = bytearray(so)
    assert all(b == 0 for b in so[STUB:PAD_END]), "stub area not zero padding"
    words = [
        0xE92D503F,            # push {r0,r1,r2,r3,r4,r5,r12,lr}   (r0 kept for the caller)
        0xE28F0008,            # add r0, pc, #8   -> URL
        bl(STUB + 8, STRING_NEW),
        0xE1A06000,            # mov r6, r0       (result = server URL)
        0xE8BD903F,            # pop {r0,r1,r2,r3,r4,r5,r12,pc}
    ]
    stub = b"".join(struct.pack("<I", w) for w in words) + URL
    stub += b"\0" * ((-len(stub)) % 4)
    assert STUB + len(stub) <= PAD_END, "stub too big"
    so[STUB:STUB + len(stub)] = stub
    so[CALL:CALL + 4] = struct.pack("<I", bl(CALL, STUB))
    phoff = struct.unpack_from("<I", so, 0x1C)[0]
    phentsize, phnum = struct.unpack_from("<HH", so, 0x2A)
    for i in range(phnum):
        base = phoff + i * phentsize
        t, off, va, pa, fsz, msz, flags, al = struct.unpack_from("<8I", so, base)
        if t == 1 and off == 0 and flags == 5:
            newsz = STUB + len(stub)
            struct.pack_into("<II", so, base + 16, newsz, newsz)
            break
    else:
        raise SystemExit("exec LOAD segment not found")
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
