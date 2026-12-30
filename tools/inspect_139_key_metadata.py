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
    key_off = data.find(KEY)
    hash_off = data.find(KNOWN_HASH)
    lines += [f"known_key_string_file_offset={key_off}", f"known_hash_file_offset={hash_off}"]
    if key_off < 0:
        raise RuntimeError("known key-like string not found in global-metadata.dat")
    base = KNOWN_KEY_VA - key_off
    lines.append(f"inferred_metadata_va_base=0x{base:08X}")
    for va in ENTRY_VAS:
        off = va - base
        lines.append(f"\nentry VA=0x{va:08X} inferred_file_offset=0x{off:X}")
        if off < 0 or off + 8 > len(data):
            lines.append("entry is outside metadata file")
            continue
        raw = data[off:off+8]
        a,b = struct.unpack("<II",raw)
        lines.append(f"raw={raw.hex()} u32=({a},{b})")
        # Try the two common Il2CppStringLiteral field orders against all
        # plausible header offset/count pairs in the metadata header.
        for label,length,index in [("length,dataIndex",a,b),("dataIndex,length",b,a)]:
            candidates=[]
            for h_off in range(0,0x100,4):
                table_off,table_count=struct.unpack_from("<II",data,h_off)
                if table_off < len(data) and table_count < len(data) and table_off+index+length <= len(data):
                    sample=data[table_off+index:table_off+index+min(length,64)]
                    if sample and all(32 <= c < 127 for c in sample[:min(length,16)]):
                        candidates.append((h_off,table_off,table_count,sample))
            for h_off,table_off,table_count,sample in candidates[:6]:
                lines.append(f"{label} candidate header@0x{h_off:X} dataOffset=0x{table_off:X} dataCount={table_count} sample={sample!r}")
    Path(out).write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"wrote {out}")
if __name__ == "__main__":
    main(sys.argv[1],sys.argv[2])
