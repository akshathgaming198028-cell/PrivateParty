#!/usr/bin/env python3
"""Extract Unity TextAssets from the captured 1.39 config AssetBundle."""
import hashlib, json, sys
from pathlib import Path
import UnityPy

def main(root, outdir):
    root=Path(root); out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    report=[]
    for path in sorted(root.rglob("*.cab")):
        # Entry 29 is the config/bundle CAB identified in fileinfo; other
        # captured CABs are cosmetic/config side bundles and are not needed here.
        if "entry-29-body-CAB" not in path.name:
            continue
        try:
            env=UnityPy.load(str(path))
            for obj in env.objects:
                typ=obj.type.name
                if typ != "TextAsset":
                    report.append({"source":str(path),"type":typ,"path_id":obj.path_id,"skipped":True})
                    continue
                try:
                    data=obj.read()
                    name=getattr(data,"m_Name","") or ""
                    raw=bytes(getattr(data,"m_Script",b""))
                    filename=(name or f"{path.stem}_{obj.path_id}").replace("/","_").replace("\\","_")
                    dest=out/(filename+".bytes")
                    dest.write_bytes(raw)
                    report.append({"source":str(path),"type":typ,"name":name,"path_id":obj.path_id,"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"output":str(dest),"preview_hex":raw[:64].hex(),"preview_ascii":raw[:128].decode("utf-8","replace")})
                except Exception as e:
                    report.append({"source":str(path),"path_id":obj.path_id,"error":str(e)})
        except Exception as e:
            report.append({"source":str(path),"bundle_error":str(e)})
    (out/"unity-textasset-inventory.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
