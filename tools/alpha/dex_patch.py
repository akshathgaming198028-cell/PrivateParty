"""In-place byte patch of one dex inside an APK (same sizes, no dexlib2 round trip).

Usage: dex_patch.py <in.apk> <out.apk> <patch.json>

patch.json:
  {"dex": "classes.dex",
   "rewrite": "root",                                   (optional: rebuild the dex first, see below)
   "bytes":   [{"offset": N, "expect": "hex", "set": "hex", "note": "..."}],
   "strings": [{"old": "text", "new": "text"}]}

- "rewrite" runs tools/tools/src/DexHostRewrite.java (dexlib2 writer) on the dex. That rebuild
  re-sorts the string table, so the replaced constants may change length. Needs DEXREW_CP, the
  classpath with the compiled DexHostRewrite class and tools/tools/dexlib2-rewrite.jar.

- Every byte patch checks the bytes at offset N first; a mismatch stops the build.
- Every string replacement must be the same length and occur exactly once.
- The dex header checksum (adler32) and signature (sha1) are recomputed afterwards.
- Entries other than the patched dex are copied unchanged, with their compression kept.
"""
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

inp, outp, spec_path = sys.argv[1:4]
spec = json.load(open(spec_path, encoding='utf-8'))
target = spec['dex']

with zipfile.ZipFile(inp) as zin:
    data = bytearray(zin.read(target))

if spec.get('rewrite'):
    tmp = tempfile.mkdtemp()
    src_dex = os.path.join(tmp, 'in.dex')
    out_dex = os.path.join(tmp, 'out.dex')
    open(src_dex, 'wb').write(bytes(data))
    cp = os.environ['DEXREW_CP']
    subprocess.run(['java', '-cp', cp, 'DexHostRewrite', src_dex, out_dex, spec['rewrite']], check=True)
    data = bytearray(open(out_dex, 'rb').read())
    print('rebuilt %s with DexHostRewrite (%s): %d bytes' % (target, spec['rewrite'], len(data)))

for p in spec.get('bytes', []):
    off = p['offset']
    expect = bytes.fromhex(p['expect'])
    new = bytes.fromhex(p['set'])
    assert len(expect) == len(new), 'size mismatch at %d' % off
    got = bytes(data[off:off + len(expect)])
    assert got == expect, 'expected %s at %d, found %s (%s)' % (expect.hex(), off, got.hex(), p.get('note', ''))
    data[off:off + len(new)] = new
    print('patched %d bytes at %d: %s' % (len(new), off, p.get('note', '')))

for s in spec.get('strings', []):
    old = s['old'].encode('ascii')
    new = s['new'].encode('ascii')
    assert len(old) == len(new), 'string length differs: %r -> %r' % (s['old'], s['new'])
    n = data.count(old)
    assert n == 1, 'string %r found %d times' % (s['old'], n)
    i = data.find(old)
    data[i:i + len(old)] = new
    print('replaced string at %d: %r -> %r' % (i, s['old'], s['new']))

# Dex header: signature (sha1 of everything after the 32-byte header start) at 12..32,
# then checksum (adler32 of everything after byte 12) at 8..12.
if not spec.get('keep_sha1'):
    data[12:32] = hashlib.sha1(bytes(data[32:])).digest()
data[8:12] = struct.pack('<I', zlib.adler32(bytes(data[12:])) & 0xFFFFFFFF)

with zipfile.ZipFile(inp) as zin, zipfile.ZipFile(outp, 'w') as zout:
    for info in zin.infolist():
        body = bytes(data) if info.filename == target else zin.read(info.filename)
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        zout.writestr(zi, body)
print('wrote', outp)
