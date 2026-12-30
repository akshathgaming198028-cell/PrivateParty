#!/usr/bin/env python3
"""Resolve IL2CPP string-literal table entries referenced by Key..cctor."""
import struct, sys
from pathlib import Path

KEY = b"rNbymcpQS0C/Vp+69PmovlQ8lJtBeHZBNaiD5nJLwP2zsCxLFrDtqoEqerq1Wbg3rVgjSJbuEKP0yqLBa6Djy5HnB3E5XCXSUfY6TQm1rtQOl7oBhrw0MvXmKfynz9UxjR7Hfv4QvXmyAbBbem/VBMTJWQ0qe7n3Xs23yzqRzeMBAAE="
KNOWN_HASH = b"91a926562ba470ba73493e1194f0e93d"
ENTRY_VAS = [0x02E02080, 0x02E03920]
KNOWN_KEY_VA = 0x02E1D930

def main(path, out):
    data = Path(path).read_bytes()
    lines = [f"metadata bytes={len(data)} header={data[:64].hex()}"]
    def all_offsets(needle):
        result=[]; pos=0
        while True:
            pos=data.find(needle,pos)
            if pos<0: break
            result.append(pos); pos+=1
        return result
    key_offsets = all_offsets(KEY)
    hash_offsets = all_offsets(KNOWN_HASH)
    lines += [f"known_key_string_offsets={[hex(x) for x in key_offsets]}",
              f"known_hash_string_offsets={[hex(x) for x in hash_offsets]}"]
    # The Il2CppInspector VA for the known 176-byte literal maps to the
    # first matching copy in this exact metadata image; use that inferred base
    # to inspect the IV string pointer recovered from Key..cctor.
    base = KNOWN_KEY_VA - (key_offsets[0] if key_offsets else 0)
    lines.append(f"\ninferred_metadata_va_base=0x{base:08X}")
    for va in [0x02E02080,0x02E03920,0x02E19DF0,0x02E1D924,0x02E1D930]:
        off=va-base
        lines.append(f"\nVA=0x{va:08X} file_offset=0x{off:X}")
        if off < 0 or off >= len(data):
            lines.append("outside metadata file"); continue
        blob=data[off:off+128]
        lines.append(f"raw128={blob.hex()}")
        # Show plausible null-terminated UTF-8 and UTF-16LE views.
        lines.append(f"utf8={blob.split(bytes([0]),1)[0]!r}")
        try:
            lines.append(f"utf16le={blob.decode('utf-16le','ignore').split(chr(0),1)[0]!r}")
        except Exception:
            pass
    for off in key_offsets:
        lines.append(f"key occurrence 0x{off:X} exact={data[off:off+len(KEY)]==KEY}")
    for off in hash_offsets:
        lines.append(f"hash occurrence 0x{off:X} exact={data[off:off+len(KNOWN_HASH)]==KNOWN_HASH}")
    Path(out).write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"wrote {out}")
if __name__ == "__main__":
    main(sys.argv[1],sys.argv[2])
