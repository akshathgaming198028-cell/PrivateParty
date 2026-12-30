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
    lines = [f"metadata bytes={len(data)} header={data[:0x100].hex()}"]
    header_pairs=[]
    for off in range(8,0x100,8):
        a,b=struct.unpack_from("<II",data,off)
        header_pairs.append((off,a,b))
        lines.append(f"header_pair@0x{off:02X}: offset=0x{a:X} count=0x{b:X}")
    # Version-23 header ordering: usage lists and usage pairs follow assemblies.
    usage_lists_off, usage_lists_bytes = struct.unpack_from("<II",data,0xB8)
    usage_pairs_off, usage_pairs_bytes = struct.unpack_from("<II",data,0xC0)
    lines.append(f"metadataUsageLists offset=0x{usage_lists_off:X} bytes=0x{usage_lists_bytes:X}")
    lines.append(f"metadataUsagePairs offset=0x{usage_pairs_off:X} bytes=0x{usage_pairs_bytes:X}")
    if usage_lists_off+usage_lists_bytes <= len(data) and usage_pairs_off+usage_pairs_bytes <= len(data):
        lists=[struct.unpack_from("<II",data,p) for p in range(usage_lists_off,usage_lists_off+usage_lists_bytes,8)]
        pairs=[struct.unpack_from("<II",data,p) for p in range(usage_pairs_off,usage_pairs_off+usage_pairs_bytes,8)]
        for token in [0x18AD,0xBBF6]:
            lines.append(f"usage token 0x{token:X}: listEntry={lists[token] if token<len(lists) else None} pairEntry={pairs[token] if token<len(pairs) else None}")
        for label, lit_index in (("KEY",7284),("KNOWN_HASH",16166),("CCTOR_STRING",7354)):
            encoded_sources=[(lit_index << 3) | t for t in range(8)]
            found=[(i,dest,src,src&7,src>>3) for i,(dest,src) in enumerate(pairs) if src in encoded_sources]
            lines.append(f"{label} usage pairs=" + repr([(i,hex(dest),hex(src),typ,idx) for i,dest,src,typ,idx in found]))
        for idx,(dest,src) in enumerate(pairs):
            if src in (0x18AD,0xBBF6) or (src>>3)==3834 or (src&7)==5 and (src>>3)<17770 and src in (0x18AD,0xBBF6):
                stype=src&7; sidx=src>>3
                lines.append(f"usagePair[{idx}] dest=0x{dest:X} encodedSource=0x{src:X} type={stype} sourceIndex={sidx}")
    magic, version = struct.unpack_from("<II", data, 0)
    header_pairs = [struct.unpack_from("<ii", data, 8+i*8) for i in range(32)]
    lit_off, lit_bytes = header_pairs[0]
    litdata_off, litdata_bytes = header_pairs[1]
    string_off, string_bytes = header_pairs[2]
    lines.append(f"magic=0x{magic:08X} version={version}")
    # Resolve the exact StringLiteral lengths at the addresses recovered from Key..cctor.
    inferred_base = KNOWN_KEY_VA - (data.find(KEY) if data.find(KEY) >= 0 else 0)
    for va in [0x02E1D930,0x02E1DCEC,0x02E1DCF0]:
        file_off = va - inferred_base
        data_index = file_off - litdata_off
        matches=[]
        for pos in range(lit_off,lit_off+lit_bytes,8):
            length, index = struct.unpack_from("<II",data,pos)
            if index <= data_index < index+length:
                raw=data[litdata_off+index:litdata_off+index+length]
                matches.append(((pos-lit_off)//8,length,data_index-index,raw[:256].decode("utf-8","replace")))
        lines.append(f"literal at VA 0x{va:08X}: fileoff=0x{file_off:X} dataIndex=0x{data_index:X} entries={matches}")
    lines.append(f"stringLiteralTable=0x{lit_off:X}+0x{lit_bytes:X}; literalData=0x{litdata_off:X}+0x{litdata_bytes:X}; stringData=0x{string_off:X}+0x{string_bytes:X}")
    # Resolve each matching string literal table entry, not merely a raw file offset.
    for label, needle in (("KEY", KEY), ("KNOWN_HASH", KNOWN_HASH)):
        matches=[]
        for pos in range(lit_off, lit_off+lit_bytes, 8):
            length, data_index = struct.unpack_from("<II", data, pos)
            if length == len(needle) and data_index+length <= litdata_bytes:
                if data[litdata_off+data_index:litdata_off+data_index+length] == needle:
                    matches.append((pos, (pos-lit_off)//8, data_index))
        lines.append(f"{label} literal_entries=" + repr([(hex(p),i,hex(di)) for p,i,di in matches]))
    # Locate the same values in the ordinary metadata string table.
    for label, needle in (("KEY", KEY), ("KNOWN_HASH", KNOWN_HASH)):
        offsets=[]; pos=string_off
        while True:
            pos=data.find(needle,pos,string_off+string_bytes)
            if pos<0: break
            offsets.append(pos); pos+=1
        lines.append(f"{label} ordinary_string_offsets={[hex(x) for x in offsets]}")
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
    for va in [0x02E02080,0x02E03920,0x02E19DF0,0x02E1D924,0x02E1D930,0x02E1DCEC,0x02E1DCF0]:
        off=va-base
        lines.append(f"\nVA=0x{va:08X} file_offset=0x{off:X}")
        if off < 0 or off >= len(data):
            lines.append("outside metadata file"); continue
        blob=data[off:off+128]
        before=data[max(0,off-32):off]
        lines.append(f"before32={before.hex()}")
        if off>=16:
            lines.append("preceding_u32=" + repr([hex(struct.unpack_from("<I",data,p)[0]) for p in range(off-16,off,4)]))
        lines.append(f"raw128={blob.hex()}")
        # Show plausible null-terminated UTF-8 and UTF-16LE views.
        lines.append(f"utf8={blob.split(bytes([0]),1)[0]!r}")
        try:
            lines.append(f"utf16le={blob.decode('utf-16le','ignore').split(chr(0),1)[0]!r}")
        except Exception:
            pass
    # Decode metadata-usage source types and inspect adjacent string-literal slots.
    usage_type_counts={}
    usage_string=[]
    for pair_index,(dest,src) in enumerate(pairs):
        typ=src & 7; source_index=src >> 3
        usage_type_counts[typ]=usage_type_counts.get(typ,0)+1
        if typ==5 and source_index < lit_bytes//8:
            length,data_index=struct.unpack_from("<II",data,lit_off+source_index*8)
            raw=data[litdata_off+data_index:litdata_off+data_index+length]
            value=raw.decode("utf-8","replace")
            usage_string.append((dest,source_index,length,value))
    lines.append("metadata usage type counts="+repr(usage_type_counts))
    usage_short=[(dest,source_index,length,value) for dest,source_index,length,value in usage_string if length in (8,10,14,16,24,32,40,64,128,176)]
    lines.append("short string-literal usage refs="+repr([(hex(d),i,n,v[:100]) for d,i,n,v in usage_short[:1200]]))
    adjacent=[]
    by_dest={x[0]:x for x in usage_string}
    for dest,item in by_dest.items():
        nxt=by_dest.get(dest+1)
        if nxt and (item[2] in (8,10,14,16,24,32,40,64,128,176) or nxt[2] in (8,10,14,16,24,32,40,64,128,176)):
            adjacent.append((dest,item,nxt))
    lines.append("adjacent string literal usage pairs="+repr([(hex(d),(a[1],a[2],a[3][:100]),(b[1],b[2],b[3][:100])) for d,a,b in adjacent[:500]]))
    short_lines=[]
    for pos in range(lit_off,lit_off+lit_bytes,8):
        length,data_index=struct.unpack_from("<II",data,pos)
        if length not in (8,10,14,16,24,32,40,64,128,176) or data_index+length>litdata_bytes:
            continue
        raw=data[litdata_off+data_index:litdata_off+data_index+length]
        try: value=raw.decode("utf-8")
        except UnicodeDecodeError: continue
        short_lines.append(f"literal_index={(pos-lit_off)//8} length={length} data_index=0x{data_index:X} value={value!r}")
    Path(out).with_name("key-sized-literals.txt").write_text("\\n".join(short_lines)+"\\n",encoding="utf-8")
    for off in key_offsets:
        lines.append(f"key occurrence 0x{off:X} exact={data[off:off+len(KEY)]==KEY}")
    for off in hash_offsets:
        lines.append(f"hash occurrence 0x{off:X} exact={data[off:off+len(KNOWN_HASH)]==KNOWN_HASH}")
    Path(out).write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"wrote {out}")
if __name__ == "__main__":
    main(sys.argv[1],sys.argv[2])
