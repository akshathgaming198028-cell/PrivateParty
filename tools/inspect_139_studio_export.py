#!/usr/bin/env python3
"""Inventory the supplied IL2CPP Studio export and extract Key-related text evidence."""
import re, sys, zipfile
from pathlib import Path
src=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
z=zipfile.ZipFile(src)
inventory=[]
needles=("m_InitVectorKeys","m_Keys","Key.get_Keys","class Key","Key__cctor","ResDecryption","DESCryptoServiceProvider")
hits=[]
for info in z.infolist():
    inventory.append(f"{info.file_size:10d} {info.filename}")
    if info.is_dir() or info.file_size>30_000_000: continue
    ext=Path(info.filename).suffix.lower()
    if ext not in (".cs",".txt",".json",".xml",".h",".cpp",".c",".il",".log",".md"): continue
    try: data=z.read(info).decode("utf-8","replace")
    except Exception: continue
    if any(n in data for n in needles):
        lines=data.splitlines()
        matched=[i for i,line in enumerate(lines) if any(n in line for n in needles)]
        snippets=[]
        for i in matched:
            lo=max(0,i-8); hi=min(len(lines),i+20)
            snippets.append(f"--- {info.filename}:{i+1} ---\\n"+"\\n".join(f"{j+1}: {lines[j]}" for j in range(lo,hi)))
        hits.append("\\n".join(snippets))
# Extract managed assemblies so we can determine whether original CIL bodies survived IL2CPP export.
# Preserve exact Key and resource-decryption C# / IL export files for direct review.
# Extract the parsed metadata sections and string-literal index for independent validation.
meta_dir=out/"metadata"; meta_dir.mkdir(exist_ok=True)
wanted=("_artifacts/metadata/metadata-report.json",
        "_artifacts/metadata/sections/metadataUsageLists.bin",
        "_artifacts/metadata/sections/metadataUsagePairs.bin",
        "_artifacts/metadata/sections/stringLiteral.bin",
        "_artifacts/metadata/sections/stringLiteralData.bin",
        "_artifacts/metadata/sections/methods.bin",
        "_artifacts/metadata/sections/string.bin",
        "_artifacts/metadata/sections/typeDefinitions.bin",
        "_artifacts/metadata/sections/fields.bin",
        "_artifacts/metadata/sections/fieldDefaultValues.bin",
        "_artifacts/metadata/sections/fieldAndParameterDefaultValueData.bin",
        "_artifacts/strings/strings.json")
for info in z.infolist():
    norm=info.filename.replace("\\\\","/")
    if any(norm.endswith(w) for w in wanted):
        dest=meta_dir/Path(norm).name
        dest.write_bytes(z.read(info))
source_dir=out/"key-source"; source_dir.mkdir(exist_ok=True)
for info in z.infolist():
    base=Path(info.filename).name.lower()
    if base in ("key.cs","resdecryption.cs","resencryption.cs","key.il","resdecryption.il","resencryption.il"):
        (source_dir/Path(info.filename).name).write_bytes(z.read(info))
managed=out/"managed"; managed.mkdir(exist_ok=True)
managed_rows=[]
for info in z.infolist():
    if info.filename.startswith("assets/bin/Data/Managed/") and info.filename.lower().endswith(".dll"):
        dest=managed/Path(info.filename).name
        dest.write_bytes(z.read(info))
        import hashlib
        managed_rows.append(f"{dest.name} size={dest.stat().st_size} sha256={hashlib.sha256(dest.read_bytes()).hexdigest()}")
(managed/"managed-assemblies.txt").write_text("\\n".join(managed_rows),encoding="utf-8")
(out/"archive-inventory.txt").write_text("\\n".join(inventory),encoding="utf-8")
(out/"key-related-hits.txt").write_text("\\n\\n".join(hits),encoding="utf-8")
print(f"entries={len(inventory)} key_related_files={len(hits)}")
print("\\n".join(inventory[:80]))
print((out/"key-related-hits.txt").read_text(encoding="utf-8")[:12000])
