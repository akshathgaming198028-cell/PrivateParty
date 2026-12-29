#!/usr/bin/env python3
"""Inspect numeric protobuf fields in encrypted 1.39 cmd=100 requests."""
from __future__ import annotations
import argparse, base64, json, socket, struct, zipfile, zlib
from collections import defaultdict
from pathlib import Path

def varint(data,pos):
    value=0; shift=0
    while pos<len(data) and shift<70:
        b=data[pos]; pos+=1; value|=(b&127)<<shift
        if b<128:return value,pos
        shift+=7
    raise ValueError("bad protobuf varint")

def fields(data):
    out=[]; pos=0
    while pos<len(data):
        tag,pos=varint(data,pos); num=tag>>3; wire=tag&7
        if not num: raise ValueError("zero protobuf field")
        if wire==0:
            value,pos=varint(data,pos); out.append((num,wire,value))
        elif wire==1:
            value=data[pos:pos+8]; pos+=8
            if len(value)!=8: raise ValueError("truncated fixed64")
            out.append((num,wire,value))
        elif wire==2:
            n,pos=varint(data,pos); value=data[pos:pos+n]; pos+=n
            if len(value)!=n: raise ValueError("truncated bytes")
            out.append((num,wire,value))
        elif wire==5:
            value=data[pos:pos+4]; pos+=4
            if len(value)!=4: raise ValueError("truncated fixed32")
            out.append((num,wire,value))
        else: raise ValueError("unsupported wire type")
    return out

def extract_secret(conv_path):
    conv=json.loads(zlib.decompress(base64.b64decode(conv_path.read_text())).decode())
    for entry in conv:
        for hx in entry.get("replies",[]):
            p=bytes.fromhex(hx)
            if len(p)<5 or p[:2]!=b"\x03\x00": continue
            n=int.from_bytes(p[2:5],"big")
            if n!=len(p)-5: continue
            try:
                nested=next(v for f,w,v in fields(p[5:]) if f==5 and w==2)
                text=next(v for f,w,v in fields(nested) if f==3 and w==2)
                key=bytes.fromhex(text.decode("ascii"))
                if len(key)==16:return key
            except Exception: pass
    raise ValueError("UDP secret not found in TCP conversation")

def tea_decrypt_block(block,key):
    v0,v1=struct.unpack("<2I",block); k0,k1,k2,k3=struct.unpack("<4I",key)
    mask=0xffffffff; delta=0x9e3779b9; total=(delta*16)&mask
    for _ in range(16):
        v1=(v1-((((v0<<4)+k2)&mask)^((v0+total)&mask)^((v0>>5)+k3)))&mask
        v0=(v0-((((v1<<4)+k0)&mask)^((v1+total)&mask)^((v1>>5)+k1)))&mask
        total=(total-delta)&mask
    return struct.pack("<2I",v0,v1)

def tea_decrypt(cipher,key):
    if len(cipher)%8 or not cipher: raise ValueError("bad cipher size")
    out=bytearray(); prev_cipher=b"\0"*8; prev_inter=b"\0"*8
    for off in range(0,len(cipher),8):
        cb=cipher[off:off+8]
        mixed=bytes(a^b for a,b in zip(cb,prev_inter))
        inter=tea_decrypt_block(mixed,key)
        out.extend(a^b for a,b in zip(inter,prev_cipher))
        prev_cipher=cb; prev_inter=inter
    if len(out)<10 or out[-7:]!=b"\0"*7: raise ValueError("TEA padding invalid")
    pad=(out[0]&7)+2
    return bytes(out[pad+1:-7])

def udp_requests(pcap):
    magic=pcap[:4]
    endian={bytes.fromhex("d4c3b2a1"):"<",bytes.fromhex("a1b2c3d4"):">",bytes.fromhex("4d3cb2a1"):"<",bytes.fromhex("a1b23c4d"):">"}.get(magic)
    if not endian: raise ValueError("unsupported PCAP magic")
    link=struct.unpack(endian+"HHIIII",pcap[4:24])[5]
    pos=24
    while pos+16<=len(pcap):
        _,_,incl,_=struct.unpack_from(endian+"IIII",pcap,pos);pos+=16
        frame=pcap[pos:pos+incl];pos+=incl
        if len(frame)!=incl: raise ValueError("truncated packet")
        if link==1:
            if len(frame)<14 or frame[12:14]!=b"\x08\x00":continue
            frame=frame[14:]
        elif link!=101: raise ValueError("unsupported link type")
        if len(frame)<28 or frame[0]>>4!=4:continue
        ihl=(frame[0]&15)*4
        if frame[9]!=17 or len(frame)<ihl+8:continue
        if int.from_bytes(frame[6:8],"big")&0x1fff:continue
        src=socket.inet_ntoa(frame[12:16]);dst=socket.inet_ntoa(frame[16:20])
        sport,dport,n,_=struct.unpack("!HHHH",frame[ihl:ihl+8])
        payload=frame[ihl+8:ihl+n]
        if dport!=10112 or len(payload)!=n-8 or len(payload)<12:continue
        if payload[0]!=0x6c or payload[2] not in (1,2,5):continue
        cmd=int.from_bytes(payload[3:5],"little")
        hsize=12
        if cmd==100 and len(payload) in (780,868):
            yield {"src":src,"sport":sport,"dst":dst,"dport":dport,"packet":payload,"header_size":hsize}

def numeric_tree(data,depth=0):
    if depth>5:return []
    try: fs=fields(data)
    except Exception as exc:return [{"parse_error":str(exc),"length":len(data),"prefix_hex":data[:16].hex()}]
    out=[]
    for num,wire,value in fs:
        if wire==0: out.append({"field":num,"wire":0,"value":value})
        elif wire==2:
            nested=numeric_tree(value,depth+1)
            if nested: out.append({"field":num,"wire":2,"length":len(value),"children":nested})
            else: out.append({"field":num,"wire":2,"length":len(value)})
        else: out.append({"field":num,"wire":wire})
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--pcap-zip",required=True,type=Path)
    p.add_argument("--tcp-conv",required=True,type=Path)
    p.add_argument("--capture",action="append",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args(); key=extract_secret(a.tcp_conv); report=[]
    with zipfile.ZipFile(a.pcap_zip) as z:
        for name in a.capture:
            member=next((x for x in z.namelist() if x.endswith(name)),None)
            if not member:report.append({"capture":name,"error":"not found"});continue
            rows=[]
            for item in udp_requests(z.read(member)):
                try:
                    plain=tea_decrypt(item["packet"][item["header_size"]:],key)
                    rows.append({"client_port":item["sport"],"packet_len":len(item["packet"]),"numeric_protobuf":numeric_tree(plain)})
                except Exception as e: rows.append({"client_port":item["sport"],"packet_len":len(item["packet"]),"decrypt_error":str(e)})
            report.append({"capture":name,"cmd100_requests":rows})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
