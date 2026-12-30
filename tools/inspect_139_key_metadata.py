#!/usr/bin/env python3
"""Inventory IL2CPP global-metadata string literals relevant to Key/ResDecryption."""
import re, struct, sys, zipfile
from pathlib import Path

def parse_metadata(path):
    data=Path(path).read_bytes()
    magic,version=struct.unpack_from("<II",data,0)
    if magic != 0xFAB11B1F:
        raise SystemExit(f"unexpected metadata magic 0x{magic:08X}")
    # Il2CppGlobalMetadataHeader begins with pairs of int32 offset/count.
    pairs=[struct.unpack_from("<ii",data,8+i*8) for i in range(32)]
    lit_off,lit_bytes=pairs[0]
    data_off,data_bytes=pairs[1]
    string_off,string_bytes=pairs[2]
    print(f"metadata version={version} size={len(data)}")
    print(f"stringLiteral table offset=0x{lit_off:X} bytes={lit_bytes}; data offset=0x{data_off:X} bytes={data_bytes}")
    print(f"string table offset=0x{string_off:X} bytes={string_bytes}")
    literals=[]
    for pos in range(lit_off,lit_off+lit_bytes,8):
        if pos+8>len(data): break
        length,index=struct.unpack_from("<II",data,pos)
        if index+length>data_bytes or length>4096: continue
        raw=data[data_off+index:data_off+index+length]
        try: value=raw.decode("utf-8")
        except UnicodeDecodeError: continue
        if value and all(ch.isprintable() or ch in "\\r\\n\\t" for ch in value):
            literals.append((pos, length, index, value))
    out=Path("build/key-string-literals.txt")
    with out.open("w",encoding="utf-8") as f:
        for pos,n,index,value in literals:
            if re.search(r"key|vector|decrypt|encrypt|config|whitelist|device|aes|des",value,re.I) or (8<=len(value)<=80 and re.fullmatch(r"[A-Za-z0-9+/=_-]+",value)):
                f.write(f"entry=0x{pos:X} len={n} data=0x{index:X} {value!r}\\n")
    print(f"parsed {len(literals)} literals; candidate report {out}")

def main():
    parse_metadata(sys.argv[1])
    if len(sys.argv)>2:
        z=zipfile.ZipFile(sys.argv[2])
        with open("build/export-archive-inventory.txt","w") as f:
            for i in z.infolist(): f.write(f"{i.file_size:10d} {i.filename}\\n")
        print(f"export archive contains {len(z.infolist())} entries")
if __name__=="__main__": main()
