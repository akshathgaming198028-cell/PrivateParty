"""Set the app's targetSdkVersion to 27 in a binary AndroidManifest.xml (cleartext HTTP allowed for
targets below 28). Finds the targetSdkVersion attribute by its string-pool name index and changes
its int value from 28 to 27. Exactly one match is required.

usage: manifest_target27.py <in.apk> <out.apk>
"""
import struct
import sys
import zipfile

ATTR_TYPE_INT_DEC = 0x10


def string_index(m, text):
    # parse the string pool (first chunk after the 8-byte file header)
    off = 8
    while off < len(m):
        ctype, hsize, csize = struct.unpack_from('<HHI', m, off)
        if ctype == 0x0001:  # RES_STRING_POOL_TYPE
            count = struct.unpack_from('<I', m, off + 8)[0]
            flags = struct.unpack_from('<I', m, off + 16)[0]
            utf8 = bool(flags & 0x100)
            starts_off = off + struct.unpack_from('<I', m, off + 20)[0] if False else off + hsize
            idx_base = off + hsize
            for i in range(count):
                s_off = struct.unpack_from('<I', m, idx_base + 4 * i)[0]
                p = off + struct.unpack_from('<I', m, off + 20)[0] + s_off
                if utf8:
                    p += 2 if m[p] & 0x80 else 1
                    ln = m[p]
                    if ln & 0x80:
                        ln = ((ln & 0x7F) << 8) | m[p + 1]
                        p += 2
                    else:
                        p += 1
                    raw = m[p:p + ln]
                else:
                    ln = struct.unpack_from('<H', m, p)[0]
                    p += 2
                    if ln & 0x8000:
                        ln = ((ln & 0x7FFF) << 16) | struct.unpack_from('<H', m, p)[0]
                        p += 2
                    raw = m[p:p + ln * 2].decode('utf-16le', 'replace').encode()
                if raw == text:
                    return i
            return None
        off += csize
    return None


def patch_manifest(m):
    idx = string_index(m, b'targetSdkVersion')
    assert idx is not None, 'targetSdkVersion not in string pool'
    hits = []
    for p in range(0, len(m) - 20):
        name = struct.unpack_from('<I', m, p + 4)[0]
        dtype = m[p + 15]
        data = struct.unpack_from('<I', m, p + 16)[0]
        if name == idx and dtype == ATTR_TYPE_INT_DEC and data == 28:
            hits.append(p)
    assert len(hits) == 1, 'expected one targetSdkVersion=28 attribute, found %d' % len(hits)
    m = bytearray(m)
    struct.pack_into('<I', m, hits[0] + 16, 27)
    return bytes(m)


def transform_apk(src, dst):
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w', allowZip64=True) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == 'AndroidManifest.xml':
                data = patch_manifest(data)
            zout.writestr(info, data, compress_type=info.compress_type)


if __name__ == '__main__':
    transform_apk(sys.argv[1], sys.argv[2])
    print('manifest targetSdkVersion set to 27')
