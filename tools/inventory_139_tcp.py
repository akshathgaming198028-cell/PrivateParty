#!/usr/bin/env python3
"""Summarize 1.39 TCP application frames from selected PCAPs without dumping payloads."""
from __future__ import annotations
import argparse, collections, json, socket, struct, zipfile
from pathlib import Path

def tcp_flows(data):
    magic=data[:4]
    endian={bytes.fromhex("d4c3b2a1"):"<",bytes.fromhex("a1b2c3d4"):">",bytes.fromhex("4d3cb2a1"):"<",bytes.fromhex("a1b23c4d"):">"}.get(magic)
    if not endian: raise ValueError("unsupported PCAP magic")
    linktype=struct.unpack(endian+"HHIIII",data[4:24])[5]
    if linktype not in (1,101): raise ValueError("unsupported linktype %d"%linktype)
    pos=24; flows=collections.defaultdict(list)
    while pos+16<=len(data):
        _,_,incl,_=struct.unpack_from(endian+"IIII",data,pos); pos+=16
        frame=data[pos:pos+incl]; pos+=incl
        if len(frame)!=incl: raise ValueError("truncated packet")
        if linktype==1:
            if len(frame)<14 or frame[12:14]!=b"\x08\x00": continue
            frame=frame[14:]
        if len(frame)<40 or frame[0]>>4!=4: continue
        ihl=(frame[0]&15)*4
        if frame[9]!=6 or len(frame)<ihl+20: continue
        total=int.from_bytes(frame[2:4],"big")
        tcp=frame[ihl:min(total,len(frame))]
        if len(tcp)<20: continue
        sport,dport,seq=struct.unpack("!HHI",tcp[:8])
        off=(tcp[12]>>4)*4
        if off<20 or len(tcp)<off: continue
        payload=tcp[off:]
        if not payload: continue
        src=socket.inet_ntoa(frame[12:16]); dst=socket.inet_ntoa(frame[16:20])
        key=(src,sport,dst,dport)
        flows[key].append((seq,payload))
    result=[]
    for key,segments in flows.items():
        segments.sort(key=lambda x:x[0])
        stream=bytearray(); next_seq=None
        for seq,payload in segments:
            if next_seq is None:
                stream.extend(payload); next_seq=seq+len(payload); continue
            delta=seq-next_seq
            if delta>0:
                break
            elif delta<0:
                overlap=-delta
                if overlap<len(payload):
                    stream.extend(payload[overlap:]); next_seq+=len(payload)-overlap
        result.append((key,bytes(stream)))
    return result

def summarize(stream, port, response=False):
    frames=[]; pos=0; guard=0
    while pos<len(stream) and guard<100000:
        guard+=1
        if port == 13006:
            if pos+4>len(stream): break
            size=int.from_bytes(stream[pos:pos+4],"big")
            if size>2*1024*1024 or pos+4+size>len(stream): break
            frames.append({"framing":"u32be","payload_len":size})
            pos+=4+size
            continue
        if stream[pos:pos+2]==b"\\x02\\x01":
            ack_size=6 if port==10702 and response else 2
            if pos+ack_size<=len(stream):
                frames.append({"ack":stream[pos:pos+ack_size].hex()}); pos+=ack_size; continue
            break
        if response:
            if pos+5>len(stream): break
            cmd,region=stream[pos],stream[pos+1]
            size=int.from_bytes(stream[pos+2:pos+5],"big")
            header_size=5
        else:
            if pos+6>len(stream): break
            cmd,region=stream[pos],stream[pos+1]
            size=int.from_bytes(stream[pos+2:pos+6],"big")
            header_size=6
        if size>2*1024*1024 or pos+header_size+size>len(stream): break
        frames.append({"cmd":cmd,"region":region,"payload_len":size})
        pos+=header_size+size
    return frames

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--pcap-zip",required=True,type=Path)
    p.add_argument("--capture",action="append",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args(); report=[]
    with zipfile.ZipFile(a.pcap_zip) as z:
        for name in a.capture:
            member=next((n for n in z.namelist() if n.endswith(name)),None)
            if not member: report.append({"capture":name,"error":"not found"}); continue
            rows=[]
            for key,stream in tcp_flows(z.read(member)):
                src,sport,dst,dport=key
                if sport not in (10701,10702,13006) and dport not in (10701,10702,13006): continue
                frames=summarize(stream, sport if sport in (10701,10702,13006) else dport, response=(sport in (10701,10702,13006)))
                rows.append({"src":src,"sport":sport,"dst":dst,"dport":dport,"stream_bytes":len(stream),"prefix_hex":stream[:5].hex(),"frames":frames[:160],"frame_count":len(frames)})
            report.append({"capture":name,"flows":rows})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
