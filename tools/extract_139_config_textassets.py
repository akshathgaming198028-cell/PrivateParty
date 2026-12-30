#!/usr/bin/env python3
"""Extract Unity TextAssets from the captured 1.39 config AssetBundle."""
import hashlib, json, sys
from pathlib import Path
import UnityPy

def main(root, outdir):
    root=Path(root); out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    report=[]
    for path in sorted(root.rglob("*entry-29-body.bin")):
        try:
            raw=path.read_bytes()
            if raw.startswith(bytes([0x1f,0x8b])):
                import gzip
                raw=gzip.decompress(raw)
            env=UnityPy.load(raw)
            report.append({"source":str(path),"container_keys":list(env.container.keys())})
            # UnityPy resolves the AssetBundle's container paths to the actual asset objects.
            for asset_path,ptr in env.container.items():
                try:
                    obj=ptr.deref() if hasattr(ptr,"deref") else ptr
                    typ=obj.type.name
                    report.append({"source":str(path),"asset_path":asset_path,"object_type":type(obj).__name__,"type":typ,"path_id":getattr(obj,"path_id",None)})
                    if typ != "TextAsset":
                        continue
                    data=obj.read()
                    name=getattr(data,"m_Name","") or asset_path
                    payload=bytes(getattr(data,"m_Script",b""))
                    filename=(name or f"{path.stem}_{getattr(obj,'path_id',0)}").replace("/","_").replace("\\","_")
                    dest=out/(filename+".bytes")
                    dest.write_bytes(payload)
                    report.append({"source":str(path),"asset_path":asset_path,"type":typ,"name":name,"path_id":obj.path_id,"size":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),"output":str(dest),"preview_hex":payload[:64].hex(),"preview_ascii":payload[:128].decode("utf-8","replace")})
                except Exception as e:
                    report.append({"source":str(path),"asset_path":asset_path,"error":repr(e),"ptr_type":type(ptr).__name__})
        except Exception as e:
            report.append({"source":str(path),"bundle_error":str(e)})
    (out/"unity-textasset-inventory.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
