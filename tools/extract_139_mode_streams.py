#!/usr/bin/env python3
"""Build a compact mode-indexed UDP capture module from verified 1.39 PCAPs."""
from __future__ import annotations
import argparse, ast, json, pprint, zipfile
from pathlib import Path
from extract_139_udp_stream import extract

MODES = {
    "classic_br": {
        "capture": "br phuss.pcap",
        "map_id": 1, "game_mode": 1, "match_mode": 1,
    },
    "clash_squad": {
        "capture": "clash squad.pcap",
        "map_id": 1, "game_mode": 15, "match_mode": 1,
    },
}

def constants_from_module(source):
    tree=ast.parse(source); values={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            values[node.targets[0].id]=ast.literal_eval(node.value)
    required={"WAIT_WELCOME_HEX","BATTLE_WELCOME_HEX","WAIT_STREAM_B64","BATTLE_STREAM_B64",
              "WAIT_STREAM_COUNT","BATTLE_STREAM_COUNT","WAIT_STREAM_DURATION_MS","BATTLE_STREAM_DURATION_MS"}
    missing=required-values.keys()
    if missing: raise ValueError("extracted module missing "+", ".join(sorted(missing)))
    return {key:values[key] for key in sorted(required)}

def build(pcap_zip:Path):
    result={}
    with zipfile.ZipFile(pcap_zip) as archive:
        for mode,meta in MODES.items():
            member=next((n for n in archive.namelist() if n.endswith(meta["capture"])),None)
            if not member: raise ValueError("capture missing: "+meta["capture"])
            source,summary=extract(archive.read(member))
            row={k:v for k,v in meta.items() if k!="capture"}
            row["capture"]=meta["capture"]
            row.update(constants_from_module(source))
            row["summary"]=summary
            result[mode]=row
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--pcap-zip",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    modes=build(a.pcap_zip)
    source='"""Generated 1.39 mode streams; do not edit by hand."""\nMODE_STREAMS = '+pprint.pformat(modes,width=110,sort_dicts=True)+'\n'
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(source)
    print(json.dumps({k:{**{x:v for x,v in row.items() if x in ("map_id","game_mode","match_mode","capture")},**row["summary"]} for k,row in modes.items()},indent=2))
if __name__=="__main__":main()
