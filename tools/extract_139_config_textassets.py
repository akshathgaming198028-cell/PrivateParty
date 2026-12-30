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
            for asset_path,obj in env.container.items():
                typ=obj.type.name
                if typ != "TextAsset":
                    report.append({"source":str(path),"asset_path":asset_path,"type":typ,"skipped":True})
                    continue
                data=obj.read()
                name=getattr(data,"m_Name","") or asset_path
                payload=bytes(getattr(data,"m_Script",b""))
                filename=(name or f"{path.stem}_{obj.path_id}").replace("/","_").replace("\\","_")
                dest=out/(filename+".bytes")
                dest.write_bytes(payload)
                report.append({"source":str(path),"asset_path":asset_path,"type":typ,"name":name,"path_id":obj.path_id,"size":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),"output":str(dest),"preview_hex":payload[:64].hex(),"preview_ascii":payload[:128].decode("utf-8","replace")})
            # Also enumerate any directly exposed TextAssets not referenced by the container.
            for obj in env.objects:
                if obj.type.name != "TextAsset":
                    continue
                data=obj.read()
                name=getattr(data,"m_Name","") or f"{path.stem}_{obj.path_id}"
                payload=bytes(getattr(data,"m_Script",b""))
                dest=out/(name.replace("/","_").replace("\\","_")+".bytes")
                if not dest.exists():
                    dest.write_bytes(payload)
                report.append({"source":str(path),"type":"TextAsset","name":name,"path_id":obj.path_id,"size":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),"output":str(dest)})
        except Exception as e:
            report.append({"source":str(path),"bundle_error":str(e)})
    (out/"unity-textasset-inventory.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
