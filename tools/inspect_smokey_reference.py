#!/usr/bin/env python3
"""Inventory Smokey 2022 APKs and Research release archives without modifying them."""
from __future__ import annotations
import argparse, hashlib, io, json, re, zipfile
from pathlib import Path

KEY = re.compile(rb"debug|developer|devmenu|debugmenu|debugbutton|showdebug|enabledebug|console|cheat|testmode", re.I)
MATCH_NATIVE_TERMS = re.compile(r"\\b(bot|npc|computer|training|dummy|fake player|fill bot)\\b", re.I)
TEXT_EXT = {".json",".xml",".txt",".ini",".cfg",".properties",".py",".js",".lua",".yaml",".yml",".md"}

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def inspect_zip(data: bytes, label: str, depth: int = 0):
    out = {"label":label,"bytes":len(data),"sha256":digest(data),"entries":[],"debug_hits":[],"nested":[]}
    if depth > 3: return out
    try: z=zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        out["not_zip"]=True; return out
    for i in z.infolist():
        if i.is_dir(): continue
        row={"path":i.filename,"bytes":i.file_size,"compressed":i.compress_size}
        out["entries"].append(row)
        base=Path(i.filename).name.lower()
        if i.file_size > 0 and i.file_size <= 32*1024*1024 and (
            Path(i.filename).suffix.lower() in TEXT_EXT or base.endswith(".dex") or
            base in {"global-metadata.dat","libil2cpp.so","libil2cpp.v7a.so"}
        ):
            try:
                b=z.read(i)
                hits=[]
                for m in KEY.finditer(b):
                    lo=max(0,m.start()-90); hi=min(len(b),m.end()+150)
                    snippet=b[lo:hi].decode("utf-8","replace").replace("\x00"," ")
                    hits.append({"offset":m.start(),"snippet":snippet[:260]})
                    if len(hits)>=120: break
                if hits: out["debug_hits"].append({"path":i.filename,"hits":hits})
            except Exception: pass
        # The actual match simulation may live in Smokey's native match-server,
        # not the Node.js matchmaking gateway. Extract only printable strings
        # matching narrowly scoped bot/NPC/training terms; never dump binary bytes.
        if base == "libmatchserver.so" and 0 < i.file_size <= 64*1024*1024:
            try:
                b = z.read(i)
                native_hits = []
                for m in re.finditer(rb"[\\x20-\\x7e]{5,}", b):
                    value = m.group(0).decode("ascii", "replace").strip()
                    if MATCH_NATIVE_TERMS.search(value):
                        native_hits.append({"offset": m.start(), "string": value[:240]})
                        if len(native_hits) >= 200:
                            break
                if native_hits:
                    out.setdefault("native_matchserver_string_hits", []).append({
                        "path": i.filename, "hits": native_hits
                    })
            except Exception:
                pass
        if i.file_size and i.file_size <= 1_500_000_000 and (
            i.filename.endswith((".zip",".apk",".xapk",".imy",".bin")) or i.filename.endswith("app.imy")
        ):
            try:
                child=z.read(i)
                if child[:4] in (b"PK\x03\x04",b"PK\x05\x06"):
                    out["nested"].append(inspect_zip(child,i.filename,depth+1))
            except Exception as e: row["nested_error"]=str(e)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--hits",type=Path,required=True)
    a=ap.parse_args()
    reports=[]; all_hits=[]
    for p in sorted(a.input.iterdir()):
        if not p.is_file(): continue
        data=p.read_bytes()
        if data[:4] in (b"PK\x03\x04",b"PK\x05\x06"):
            r=inspect_zip(data,p.name)
        else:
            r={"label":p.name,"bytes":len(data),"sha256":digest(data),"not_zip":True}
        reports.append(r)
        def walk(x):
            for h in x.get("debug_hits",[]): all_hits.append({"archive":x["label"],**h})
            for n in x.get("nested",[]): walk(n)
        walk(r)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(reports,indent=2)+"\n",encoding="utf-8")
    a.hits.write_text(json.dumps(all_hits,indent=2)+"\n",encoding="utf-8")
    for r in reports:
        print(r["label"],r["bytes"],"entries",len(r.get("entries",[])),"debug-hit-files",len(r.get("debug_hits",[])))
    print("debug-hit files:",len(all_hits))

if __name__=="__main__": main()
