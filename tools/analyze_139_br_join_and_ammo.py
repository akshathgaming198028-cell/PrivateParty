#!/usr/bin/env python3
"""Decrypt and compare 1.39 Classic BR join packets against direct Zombie PvE."""
from __future__ import annotations
import argparse, ast, base64, json, struct, zlib
from pathlib import Path

def read_varint(data, pos):
    value=shift=0
    while True:
        if pos>=len(data) or shift>=70: raise ValueError("bad protobuf varint")
        b=data[pos]; pos+=1; value|=(b&127)<<shift
        if b<128: return value,pos
        shift+=7

def proto_fields(data):
    out=[]; p=0
    while p<len(data):
        tag,p=read_varint(data,p); field,wire=tag>>3,tag&7
        if wire==0: value,p=read_varint(data,p)
        elif wire==1: value=data[p:p+8]; p+=8
        elif wire==2:
            n,p=read_varint(data,p); value=data[p:p+n]; p+=n
        elif wire==5: value=data[p:p+4]; p+=4
        else: raise ValueError("unsupported protobuf wire")
        if p>len(data): raise ValueError("truncated protobuf")
        out.append((field,wire,value))
    return out

def get_secret(conv_path):
    conv=json.loads(zlib.decompress(base64.b64decode(conv_path.read_text())).decode())
    for entry in conv:
        for hx in entry.get("replies",[]):
            packet=bytes.fromhex(hx)
            if len(packet)<5 or packet[:2]!=b"\\x03\\x00": continue
            if int.from_bytes(packet[2:5],"big")!=len(packet)-5: continue
            try:
                for f,w,v in proto_fields(packet[5:]):
                    if f==5 and w==2:
                        for f2,w2,v2 in proto_fields(v):
                            if f2==3 and w2==2:
                                key=bytes.fromhex(v2.decode("ascii"))
                                if len(key)==16: return key
            except Exception: pass
    raise RuntimeError("could not recover 16-byte UDP secret")

def tea_block(block,key):
    v0,v1=struct.unpack("<2I",block); k0,k1,k2,k3=struct.unpack("<4I",key)
    total=(0x9e3779b9*16)&0xffffffff
    for _ in range(16):
        v1=(v1-((((v0<<4)+k2)&0xffffffff)^((v0+total)&0xffffffff)^((v0>>5)+k3)))&0xffffffff
        v0=(v0-((((v1<<4)+k0)&0xffffffff)^((v1+total)&0xffffffff)^((v1>>5)+k1)))&0xffffffff
        total=(total-0x9e3779b9)&0xffffffff
    return struct.pack("<2I",v0,v1)

def tea_decrypt(cipher,key):
    if len(cipher)%8: raise ValueError("TEA ciphertext not block aligned")
    out=bytearray(); prev_c=b"\\0"*8; prev_i=b"\\0"*8
    for off in range(0,len(cipher),8):
        c=cipher[off:off+8]; mixed=bytes(a^b for a,b in zip(c,prev_i))
        inter=tea_block(mixed,key); out.extend(a^b for a,b in zip(inter,prev_c))
        prev_c,prev_i=c,inter
    if len(out)<10 or out[-7:]!=b"\\0"*7: raise ValueError("bad Tencent TEA padding")
    pad=(out[0]&7)+2
    return bytes(out[pad+1:-7])

def parse_packet(packet,key):
    if len(packet)<8 or packet[0]!=0x6c: return None
    opt=packet[2]; reliable=opt in (1,2,5); hs=12 if reliable else 8
    if len(packet)<hs: return None
    cmd=int.from_bytes(packet[3:5],"little")
    flags=packet[9] if reliable else packet[5]
    n=int.from_bytes(packet[10:12],"little") if reliable else int.from_bytes(packet[6:8],"little")
    if hs+n!=len(packet): return None
    payload=packet[hs:]
    if flags&1: payload=tea_decrypt(payload,key)
    if flags&2: payload=zlib.decompress(payload,16+zlib.MAX_WBITS)
    return {"cmd":cmd,"opt":opt,"flags":flags,"payload":payload,"wire_len":len(packet)}

def decode_stream(encoded):
    raw=zlib.decompress(base64.b64decode(encoded)); p=0; rows=[]
    while p<len(raw):
        delta,n=struct.unpack_from("<IH",raw,p); p+=6
        rows.append((delta,raw[p:p+n])); p+=n
    return rows

def i32(b,p): return struct.unpack_from("<i",b,p)[0],p+4
def u32(b,p): return struct.unpack_from("<I",b,p)[0],p+4
def u64(b,p): return struct.unpack_from("<Q",b,p)[0],p+8
def read_string(b,p):
    n,p=i32(b,p)
    if n<0 or p+n>len(b): raise ValueError("bad string length")
    return b[p:p+n].decode("utf-8",errors="replace"),p+n
def read_list(b,p):
    n,p=i32(b,p)
    if n<0 or n>4096 or p+n*4>len(b): raise ValueError("bad list count")
    vals=list(struct.unpack_from("<"+"I"*n,b,p)) if n else []
    return vals,p+n*4

def parse_join(b):
    p=0; uid,p=u64(b,p); qwi,p=u32(b,p); nick,p=read_string(b,p)
    p+=21
    if p>len(b): raise ValueError("truncated join prefix")
    wag,p=i32(b,p)
    if wag<0 or wag>4096 or p+wag*9>len(b): raise ValueError("bad WAg count")
    p+=wag*9
    p+=1+4+4+1+2+1+4+1+1+4+2+2+4+4+1
    if p>len(b): raise ValueError("truncated profile scalar region")
    _tail,p=read_string(b,p)
    outer,p=u32(b,p); avatar,p=u32(b,p); skin,p=u32(b,p)
    clothes,p=read_list(b,p); skills,p=read_list(b,p)
    banner,p=u32(b,p); head,p=u32(b,p); clan,p=read_string(b,p)
    rank,p=u32(b,p); level,p=u32(b,p); slots,p=read_list(b,p)
    p+=1; badge_count,p=u32(b,p); badge_id,p=u32(b,p); passv,p=u32(b,p); p+=1
    shows,p=read_list(b,p); label,p=read_string(b,p); extra,p=u32(b,p)
    skins,p=read_list(b,p); tail,p=u32(b,p)
    if p!=len(b): raise ValueError(f"layout consumed {p}/{len(b)} bytes")
    return {"uid":uid,"qwi":qwi,"nickname":nick,"payload_bytes":len(b),
      "avatar_id":avatar,"skin_color":skin,"clothes_ids":clothes,"skills_ids":skills,
      "wag_count":wag,"outer_value":outer,"banner":banner,"head_pic":head,
      "clan":clan,"rank":rank,"level":level,"profile_slots":slots,
      "badge_count":badge_count,"badge_id":badge_id,"pass_value":passv,
      "shows":shows,"profile_label":label,"extra":extra,"weapon_skin_pairs":skins,"tail":tail}

def load_modes(path):
    tree=ast.parse(path.read_text())
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="MODE_STREAMS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError("MODE_STREAMS missing")

def inspect_stream(label, rows, key):
    joins=[]; counts={}; fire=[]; ammo=[]; damage=[]
    for delta,wire in rows:
        p=parse_packet(wire,key)
        if not p: continue
        cmd=p["cmd"]; counts[cmd]=counts.get(cmd,0)+1
        if cmd==101:
            try: joins.append({"delta_ms":delta,"wire_len":p["wire_len"],"flags":p["flags"],"profile":parse_join(p["payload"])})
            except Exception as e: joins.append({"delta_ms":delta,"wire_len":p["wire_len"],"flags":p["flags"],"payload_bytes":len(p["payload"]),"parse_error":str(e),"payload_prefix":p["payload"][:40].hex()})
        elif cmd==104 and len(p["payload"])>=16:
            fire.append({"delta_ms":delta,"payload_len":len(p["payload"]),"fields_u32":list(struct.unpack_from("<4I",p["payload"])),"hex":p["payload"].hex()})
        elif cmd==207:
            ammo.append({"delta_ms":delta,"payload_len":len(p["payload"]),"hex":p["payload"].hex(),"u32":list(struct.unpack("<"+"I"*(len(p["payload"])//4),p["payload"])) if len(p["payload"])%4==0 else None})
        elif cmd==253:
            damage.append({"delta_ms":delta,"payload_len":len(p["payload"]),"hex_prefix":p["payload"][:48].hex()})
    return {"label":label,"packet_count":len(rows),"command_counts":dict(sorted(counts.items())),
            "command101_count":len(joins),"command101":joins,
            "command104_first12":fire[:12],"command104_samples":len(fire),
            "command207_first8":ammo[:8],"command207_samples":len(ammo),
            "command253_first5":damage[:5],"command253_samples":len(damage)}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode-module",type=Path,required=True); ap.add_argument("--tcp-conv",type=Path,required=True); ap.add_argument("--output",type=Path,required=True); a=ap.parse_args()
    key=get_secret(a.tcp_conv); modes=load_modes(a.mode_module)
    br=modes["classic_br"]; pve=modes["zombie_pve"]
    report={"udp_secret_recovered":True,
      "classic_br_waiting":inspect_stream("classic_br_waiting",decode_stream(br["WAIT_STREAM_B64"]),key),
      "classic_br_battle":inspect_stream("classic_br_battle",decode_stream(br["BATTLE_STREAM_B64"]),key),
      "zombie_pve_direct":inspect_stream("zombie_pve_direct",decode_stream(pve["DIRECT_STREAM_B64"]),key)}
    brjoins=report["classic_br_waiting"]["command101"]+report["classic_br_battle"]["command101"]
    pvejoins=report["zombie_pve_direct"]["command101"]
    report["comparison"]={"br_total_command101":len(brjoins),"pve_total_command101":len(pvejoins),
      "br_all_parse":all("profile" in x for x in brjoins),"pve_all_parse":all("profile" in x for x in pvejoins),
      "br_vs_pve_payload_lengths":[x.get("profile",{}).get("payload_bytes",x.get("payload_bytes")) for x in brjoins],
      "pve_payload_lengths":[x.get("profile",{}).get("payload_bytes",x.get("payload_bytes")) for x in pvejoins],
      "br_uid_qwi":[[x.get("profile",{}).get("uid"),x.get("profile",{}).get("qwi")] for x in brjoins],
      "pve_uid_qwi":[[x.get("profile",{}).get("uid"),x.get("profile",{}).get("qwi")] for x in pvejoins],
      "same_layout_signature":bool(brjoins and pvejoins and all("profile" in x for x in brjoins+pvejoins) and
        all((x["profile"]["payload_bytes"],x["profile"]["wag_count"],x["profile"]["clothes_ids"] is not None) ==
            (pvejoins[0]["profile"]["payload_bytes"],pvejoins[0]["profile"]["wag_count"],True) for x in brjoins))}
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report["comparison"],indent=2))
    for k in ("classic_br_waiting","classic_br_battle","zombie_pve_direct"):
        row=report[k]; print(f"{k}: cmd101={row['command101_count']} cmd104={row['command104_samples']} cmd207={row['command207_samples']} cmd253={row['command253_samples']}")

if __name__=="__main__": main()
