#!/usr/bin/env python3
"""Point the 1.7.16 UNet matchmaker at the local HTTP server (libil2cpp.so, armeabi-v7a).

Decoded from the 1.7.16 disassembly:
  NetworkManager.ctor (0x47EADC): m_MatchPort = 443 at 0x47EC18 (movw r0,#0x1bb)
      -> movw r0,#0x1F98 (port 8088). StartMatchMaker then uses https = (port == 443) = false.
  NetworkManager.StartMatchMaker (0x48F780): at 0x48F864 'ldr r1,[r4,#0x68]' loads m_MatchHost
      -> bl stub2, which returns r1 = il2cpp_string_new("127.0.0.1").
Stub2 saves r0,r2,r3,r4,r5,r6,r12,lr so the caller's r0, r2, r3 survive.

Usage: python3 apply_matchmaker.py <in.apk> <out.apk>
"""
import struct, sys, zipfile

LIB = "lib/armeabi-v7a/libil2cpp.so"
PORT_PC, PORT_OLD, PORT_NEW = 0x47EC18, 0xE30001BB, 0xE3010F98   # movw r0,#0x1bb -> movw r0,#0x1f98
HOST_PC, HOST_OLD = 0x48F864, 0xE5941068                         # ldr r1,[r4,#0x68]
STRING_NEW = 0xF635D4
STUB2 = 0x123FEC0
PAD_END = 0x1240000
HOST = b"127.0.0.1\0"


def bl(frm, to):
    imm = (to - (frm + 8)) >> 2
    assert -(1 << 23) <= imm < (1 << 23)
    return 0xEB000000 | (imm & 0xFFFFFF)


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
    # 1) port
    off = file_off(so, PORT_PC)
    cur, = struct.unpack_from("<I", so, off)
    assert cur == PORT_OLD, "port bytes %#x" % cur
    struct.pack_into("<I", so, off, PORT_NEW)
    # 2) host stub
    words = [
        0xE92D507D,                    # push {r0,r2,r3,r4,r5,r6,r12,lr}
        0xE28F0008,                    # add r0, pc, #8   -> HOST
        bl(STUB2 + 8, STRING_NEW),
        0xE1A01000,                    # mov r1, r0       (host string)
        0xE8BD907D,                    # pop {r0,r2,r3,r4,r5,r6,r12,pc}
    ]
    stub = b"".join(struct.pack("<I", w) for w in words) + HOST
    stub += b"\0" * ((-len(stub)) % 4)
    assert STUB2 + len(stub) <= PAD_END, "stub2 too big"
    assert all(b == 0 for b in so[STUB2:STUB2 + len(stub)]), "stub2 area not zero"
    so[STUB2:STUB2 + len(stub)] = stub
    off = file_off(so, HOST_PC)
    cur, = struct.unpack_from("<I", so, off)
    assert cur == HOST_OLD, "host bytes %#x" % cur
    struct.pack_into("<I", so, off, bl(HOST_PC, STUB2))
    # extend exec LOAD segment to cover stub2
    phoff = struct.unpack_from("<I", so, 0x1C)[0]
    phentsize, phnum = struct.unpack_from("<HH", so, 0x2A)
    for i in range(phnum):
        base = phoff + i * phentsize
        t, off2, va, pa, fsz, msz, flags, al = struct.unpack_from("<8I", so, base)
        if t == 1 and off2 == 0 and flags == 5:
            newsz = max(fsz, STUB2 + len(stub))
            struct.pack_into("<II", so, base + 16, newsz, newsz)
            break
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
