"""Point the alpha client's server table at 127.0.0.1 by rewriting IL2CPP string literals in place.

Usage: redirect_metadata.py <in global-metadata.dat> <out global-metadata.dat>

Each literal keeps its data index; only its length is shortened, so no offsets move.
Metadata version 21 layout: header pairs at offset 8 (literals offset/count, data offset/count).
"""
import struct
import sys

# literal index -> replacement (must be no longer than the original)
REDIRECT = {
    7030: b'127.0.0.1',
    7031: b'http://127.0.0.1:8088/',
    7032: b'http://127.0.0.1:9006/',
    7033: b'http://127.0.0.1:9012/',
    7034: b'127.0.0.1',
    7035: b'http://127.0.0.1:8088/',
    7036: b'http://127.0.0.1:9006/',
    7037: b'http://127.0.0.1:9012/',
    7038: b'127.0.0.1',
    7039: b'http://127.0.0.1:8088/',
    7040: b'http://127.0.0.1:9006/',
    7041: b'http://127.0.0.1:9012/',
    7042: b'127.0.0.1',
    7043: b'http://127.0.0.1:8088/',
    7044: b'http://127.0.0.1:9006/',
    7045: b'http://127.0.0.1:9012/',
    7046: b'http://127.0.0.1/ABHotUpdates/',
    7049: b'http://127.0.0.1/ABHotUpdates/',
    7050: b'http://127.0.0.1:8000/',
    8576: b'127.0.0.1:10002',
    8577: b'127.0.0.1:10003',
    8578: b'127.0.0.1:10004',
    8579: b'127.0.0.1:10005',
    8580: b'127.0.0.1:10006',
}


def transform(data: bytes) -> bytes:
    m = bytearray(data)
    sanity, version = struct.unpack_from('<II', m, 0)
    assert sanity == 0xFAB11BAF and version == 21, (hex(sanity), version)
    lo, lc, do, dc = struct.unpack_from('<4i', m, 8)
    for idx, new in REDIRECT.items():
        entry = lo + idx * 8
        ln, di = struct.unpack_from('<II', m, entry)
        assert len(new) <= ln, (idx, ln, new)
        old = bytes(m[do + di:do + di + ln])
        assert old.startswith(b'127.') is False, old
        m[do + di:do + di + len(new)] = new
        struct.pack_into('<I', m, entry, len(new))
        print(idx, old[:40], '->', new)
    return bytes(m)


def main(src, dst):
    open(dst, 'wb').write(transform(open(src, 'rb').read()))
    print('wrote', dst)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
