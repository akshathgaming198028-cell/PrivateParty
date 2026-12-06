#!/usr/bin/env python3
"""XOR-decode one ELF section of a native library entry inside an APK.

Usage: xor_section.py <in.apk> <entry> <section> <key-hex> <out.apk>
Example: xor_section.py in.apk lib/armeabi-v7a/libil2cpp.so .text 4b out.apk

Refuses to run unless the section is clearly encoded on disk (raw bytes look
like noise) and becomes plausible ARM code after the XOR. Every other entry is
copied byte-for-byte with its original compression settings.
"""
import struct
import sys
import zipfile


def find_section(data, name):
    shoff = struct.unpack_from('<I', data, 0x20)[0]
    shentsize, shnum, shstrndx = struct.unpack_from('<HHH', data, 0x2e)
    secs = [struct.unpack_from('<IIIIIIIIII', data, shoff + i * shentsize) for i in range(shnum)]
    stro = secs[shstrndx][4]
    for s in secs:
        end = data.index(b'\0', stro + s[0])
        if data[stro + s[0]:end].decode() == name:
            return s[4], s[5]  # file offset, size
    raise SystemExit('section not found: ' + name)


def cond_ratio(buf):
    """Fraction of 32-bit words whose top nibble is 0xE (ARM 'always' condition)."""
    words = len(buf) // 4
    if words == 0:
        return 0.0
    hits = sum(1 for i in range(0, words * 4, 4) if (buf[i + 3] >> 4) == 0xE)
    return hits / words


def main(src, entry, section, key_hex, dst):
    key = int(key_hex, 16)
    with zipfile.ZipFile(src) as zin:
        info_list = zin.infolist()
        blob = bytearray(zin.read(entry))
    off, size = find_section(blob, section)
    raw = bytes(blob[off:off + size])
    dec = bytes(x ^ key for x in raw)
    before = cond_ratio(raw)
    after = cond_ratio(dec)
    print('section %s off=%#x size=%#x  plausible ARM raw=%.3f  after XOR=%.3f' % (section, off, size, before, after))
    if before > 0.1 or after < 0.8:
        raise SystemExit('refused: section does not look XOR-encoded (need raw<=0.1, decoded>=0.8)')
    blob[off:off + size] = dec
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w') as zout:
        for info in info_list:
            if info.filename == entry:
                payload = bytes(blob)
            else:
                payload = zin.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.external_attr = info.external_attr
            zi.compress_type = info.compress_type
            zout.writestr(zi, payload)
    print('wrote', dst)


if __name__ == '__main__':
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
