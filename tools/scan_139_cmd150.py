#!/usr/bin/env python3
"""Scan every retained 1.39 PCAP for server/client command-150 packets.

This is a research extractor. It records exact packet and decrypted payload
bytes in a private workflow artifact for serializer and packet-template correlation so the command-150 DTO can be compared
with its IL2CPP serializer. Never print access tokens or login HTTP bodies.
"""
from __future__ import annotations
import argparse, json, socket, struct, zipfile
from pathlib import Path
from inventory_139_udp_modes import extract_secret, tea_decrypt

def iter_udp(data):
    magic=data[:4]
    endian={bytes.fromhex("d4c3b2a1"):"<",bytes.fromhex("a1b2c3d4"):">",bytes.fromhex("4d3cb2a1"):"<",bytes.fromhex("a1b23c4d"):">"}.get(magic)
    if not endian: raise ValueError("unsupported PCAP magic")
    link=struct.unpack(endian+"HHIIII",data[4:24])[5]
    pos=24
    while pos+16<=len(data):
        sec,usec,incl,_=struct.unpack_from(endian+"IIII",data,pos); pos+=16
        frame=data[pos:pos+incl]; pos+=incl
        if len(frame)!=incl: raise ValueError("truncated PCAP frame")
        if link==1:
            if len(frame)<14: continue
            ether=frame[12:14]
            if ether==b"\\x81\\x00" and len(frame)>=18:
                ether=frame[16:18]; frame=frame[:12]+frame[16:]
            if ether!=b"\\x08\\x00": continue
            frame=frame[14:]
        elif link!=101:
            continue
        if len(frame)<28 or frame[0]>>4!=4: continue
        ihl=(frame[0]&15)*4
        if frame[9]!=17 or len(frame)<ihl+8: continue
        if int.from_bytes(frame[6:8],"big")&0x1fff: continue
        src=socket.inet_ntoa(frame[12:16]); dst=socket.inet_ntoa(frame[16:20])
        sport,dport,n,_=struct.unpack("!HHHH",frame[ihl:ihl+8])
        packet=frame[ihl+8:ihl+n]
        if len(packet)!=n-8 or len(packet)<12 or packet[0]!=0x6c: continue
        if sport!=10112 and dport!=10112: continue
        option=packet[2]
        reliable=option in (1,2,5)
        hsize=12 if reliable else 8
        if len(packet)<hsize: continue
        command=int.from_bytes(packet[3:5],"little")
        if command!=150: continue
        if reliable:
            seq=int.from_bytes(packet[5:7],"little")
            order=int.from_bytes(packet[7:9],"little")
            flags=packet[9]
            plen=int.from_bytes(packet[10:12],"little")
        else:
            seq=order=None; flags=packet[5]; plen=int.from_bytes(packet[6:8],"little")
        if plen!=len(packet)-hsize: continue
        yield {"timestamp_us":sec*1_000_000+usec,"src":src,"sport":sport,"dst":dst,"dport":dport,
               "send_option":option,"sequence_id":seq,"order_id":order,"flags":flags,
               "packet":packet,"header_size":hsize}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--pcap-zip",required=True,type=Path)
    ap.add_argument("--tcp-conv",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path)
    a=ap.parse_args()
    key=extract_secret(a.tcp_conv)
    report=[]
    with zipfile.ZipFile(a.pcap_zip) as z:
        for name in z.namelist():
            if not name.lower().endswith((".pcap",".pcapng")): continue
            if name.lower().endswith(".pcapng"): continue
            try:
                rows=[]
                for item in iter_udp(z.read(name)):
                    cipher=item["packet"][item["header_size"]:]
                    plain=tea_decrypt(cipher,key) if item["flags"]&1 else cipher
                    rows.append({
                        "timestamp_us":item["timestamp_us"],"src":item["src"],"sport":item["sport"],
                        "dst":item["dst"],"dport":item["dport"],"packet_bytes":len(item["packet"]),
                        "payload_bytes":len(plain),"sequence_id":item["sequence_id"],"order_id":item["order_id"],
                        "flags":item["flags"],"packet_hex":item["packet"].hex(),"payload_hex":plain.hex()
                    })
                if rows: report.append({"capture":name,"command150_count":len(rows),"samples":rows[:50]})
            except Exception as exc:
                report.append({"capture":name,"error":str(exc)})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps([{"capture":r["capture"],"count":r.get("command150_count",0),"error":r.get("error")} for r in report],indent=2))
if __name__=="__main__": main()
