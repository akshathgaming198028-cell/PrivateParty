#!/usr/bin/env python3
"""Inventory the bundled 1.39 TCP replay conversation without exposing opaque values."""
from __future__ import annotations
import argparse,base64,hashlib,json,struct,zlib
from pathlib import Path

def varint(data,pos):
    v=0;s=0
    while pos<len(data) and s<70:
        b=data[pos];pos+=1;v|=(b&127)<<s
        if b<128:return v,pos
        s+=7
    raise ValueError("bad varint")

def proto_shape(data,depth=0):
    if depth>5:return []
    out=[];pos=0
    try:
        while pos<len(data):
            tag,pos=varint(data,pos); f=tag>>3;w=tag&7
            if not f:raise ValueError("zero field")
            if w==0:
                v,pos=varint(data,pos);out.append({"field":f,"wire":0})
            elif w==1:
                if pos+8>len(data):raise ValueError("short fixed64")
                pos+=8;out.append({"field":f,"wire":1})
            elif w==2:
                n,pos=varint(data,pos);v=data[pos:pos+n];pos+=n
                if len(v)!=n:raise ValueError("short bytes")
                nested=proto_shape(v,depth+1)
                out.append({"field":f,"wire":2,"length":n,"children":nested} if nested else {"field":f,"wire":2,"length":n})
            elif w==5:
                if pos+4>len(data):raise ValueError("short fixed32")
                pos+=4;out.append({"field":f,"wire":5})
            else:raise ValueError("bad wire")
        return out
    except Exception as e:
        return [{"parse_error":str(e),"remaining":len(data)-pos}]

def first_varint_field(data, wanted):
    pos = 0
    try:
        while pos < len(data):
            tag, pos = varint(data, pos)
            field, wire = tag >> 3, tag & 7
            if wire == 0:
                value, pos = varint(data, pos)
                if field == wanted:
                    return value
            elif wire == 1:
                pos += 8
            elif wire == 2:
                size, pos = varint(data, pos)
                pos += size
            elif wire == 5:
                pos += 4
            else:
                return None
            if pos > len(data):
                return None
    except Exception:
        return None
    return None


def frame_info(hx):
    b=bytes.fromhex(hx)
    if len(b)>=5 and b[:2]==b"\x03\x00":
        n=int.from_bytes(b[2:5],"big")
        body=b[5:5+n] if 5+n<=len(b) else b""
        return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"cmd":b[0],"region":b[1],"body_len":n,"complete":len(body)==n,"outer_field1_varint":first_varint_field(body,1) if body else None,"protobuf_shape":proto_shape(body) if body else []}
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"frame_prefix_bytes":min(len(b),8)}

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    conv=json.loads(zlib.decompress(base64.b64decode(a.input.read_text())).decode())
    rows=[]
    for i,e in enumerate(conv):
        row={"index":i,"keys":sorted(e.keys()),"replies":[frame_info(x) for x in e.get("replies",[])]}
        for k in ("request","request_hex","data","frame"):
            if k in e and isinstance(e[k],str):
                try:
                    b=bytes.fromhex(e[k])
                    info={"key":k,"bytes":len(b),"prefix_hex":b[:8].hex()}
                    if len(b)>=6:
                        n=int.from_bytes(b[2:6],"big")
                        info.update({"cmd":b[0],"region":b[1],"payload_len":n,"complete":len(b)==6+n})
                        if len(b)==6+n:
                            info["outer_field1_varint"] = first_varint_field(b[6:], 1)
                        if len(b)==6+n: info["protobuf_shape"]=proto_shape(b[6:])
                    row["request"]=info
                except Exception:pass
        rows.append(row)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(rows,indent=2)+"\n");print(json.dumps(rows,indent=2))
if __name__=="__main__":main()
