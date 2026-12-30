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
    # The metadata image is page-mapped; test page-aligned bases against the
    # virtual addresses emitted by Il2CppInspector.
    for base in [0x02DD3000, 0x02DD4000, 0x02DD0000]:
        key_file_off = KNOWN_KEY_VA - base
        lines.append(f"\nbase_candidate=0x{base:08X} key_data_offset=0x{key_file_off:X} matches={data[key_file_off:key_file_off+len(KEY)] == KEY}")
        for va in ENTRY_VAS:
            off = va - base
            lines.append(f"entry VA=0x{va:08X} file_offset=0x{off:X}")
            if off < 0 or off + 8 > len(data):
                lines.append("entry is outside metadata file"); continue
            raw = data[off:off+8]
            a,b = struct.unpack("<II",raw)
            lines.append(f"raw={raw.hex()} u32=({a},{b})")
    # Directly check the adjacent literal data addresses known from metadata.json.
    for va, expected in [(0x02E1D924,KNOWN_HASH),(0x02E1D930,KEY)]:
        off=va-0x02DD3000
        lines.append(f"literal VA=0x{va:08X} file_offset=0x{off:X} exact_match={data[off:off+len(expected)]==expected} bytes={data[off:off+min(len(expected),48)].hex()}")
    Path(out).write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"wrote {out}")
if __name__ == "__main__":
    main(sys.argv[1],sys.argv[2])
