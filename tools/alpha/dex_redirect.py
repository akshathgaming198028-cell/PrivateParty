"""Rewrite Garena SDK host strings inside classes*.dex of an APK to a local server.

usage: dex_redirect.py <in.apk> <out.apk>

Each target string is replaced in place: the string_data_item gets a new (shorter or equal)
utf16 length, new bytes and a NUL terminator. Leftover bytes stay unreferenced. The dex
header's SHA-1 signature and Adler-32 checksum are recomputed. File size does not change.
"""
import hashlib
import struct
import sys
import zipfile

TARGETS = [
    b'https://sso.garena.com',
    b'https://connect.garena.com',
    b'https://testsso.garena.com',
    b'https://testconnect.garena.com',
    b'https://devsso.garena.com',
    b'https://devconnect.garena.com',
]


def same_length_host(orig):
    """Local replacement with exactly the same length as the original string.

    ART reads string data items in sequence, so a shorter string would leave stray bytes that
    parse as broken strings. Padding the port with leading zeros keeps the length and the value:
    http://127.0.0.1:0008088 -> port 8088.
    """
    prefix = b'http://127.0.0.1:'
    port = b'8088'
    zeros = len(orig) - len(prefix) - len(port)
    assert zeros >= 0
    return prefix + b'0' * zeros + port


REPLACE = {t: same_length_host(t) for t in TARGETS}
for _t, _r in REPLACE.items():
    assert len(_r) == len(_t)


def uleb(buf, pos):
    result = shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7


def enc_uleb(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def mutf8_len(s):
    # utf16 code units (all targets are ASCII)
    return len(s)


def redirect_dex(d):
    d = bytearray(d)
    size = struct.unpack_from('<I', d, 0x38)[0]
    off = struct.unpack_from('<I', d, 0x3C)[0]
    changed = 0
    for i in range(size):
        data_off = struct.unpack_from('<I', d, off + 4 * i)[0]
        ln, p = uleb(d, data_off)
        raw = bytes(d[p:p + ln])  # ascii targets: byte length == utf16 length
        if raw in REPLACE:
            new = REPLACE[raw]
            assert len(new) == len(raw), 'replacement must keep the same length'
            payload = enc_uleb(len(new)) + new + b'\x00'
            # the new string must fit in the same header slot (length prefix + bytes + NUL)
            old_total = (p - data_off) + ln + 1
            assert len(payload) == old_total, 'does not fit in place'
            d[data_off:data_off + len(payload)] = payload
            changed += 1
    # recompute signature (SHA-1 over bytes 32..end) and checksum (Adler-32 over bytes 12..end)
    d[12:32] = hashlib.sha1(bytes(d[32:])).digest()
    struct.pack_into('<I', d, 8, zlib_adler(bytes(d[12:])))
    return bytes(d), changed


def zlib_adler(buf):
    import zlib
    return zlib.adler32(buf) & 0xFFFFFFFF


def transform_apk(src, dst):
    total = 0
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w', allowZip64=True) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.startswith('classes') and info.filename.endswith('.dex'):
                data, n = redirect_dex(data)
                total += n
            zout.writestr(info, data, compress_type=info.compress_type)
    return total


if __name__ == '__main__':
    print('replaced %d strings' % transform_apk(sys.argv[1], sys.argv[2]))
