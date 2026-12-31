#!/usr/bin/env python3
"""Build a compact mode-indexed UDP capture module from verified 1.39 PCAPs."""
from __future__ import annotations
import argparse, ast, base64, json, pprint, struct, zipfile, zlib
from pathlib import Path
from extract_139_udp_stream import extract, extract_direct_pve

MODES = {
    "classic_br": {
        "capture": "br phuss.pcap",
        "flow_type": "pvp_waiting_island",
        "map_id": 1, "game_mode": 1, "match_mode": 1,
    },
    "clash_squad": {
        "capture": "clash squad.pcap",
        "flow_type": "pvp_waiting_island",
        "map_id": 1, "game_mode": 15, "match_mode": 1,
    },
    "zombie_pve": {
        "capture": "zbi.pcap",
        "flow_type": "direct_pve",
        "map_id": 6, "game_mode": 101, "match_mode": 1,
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


def validate_mode_streams(modes):
    """Enforce distinct PvP waiting-island and direct PvE data contracts."""
    if not isinstance(modes, dict) or not modes:
        raise ValueError("mode stream map must be a non-empty dictionary")
    for name, row in modes.items():
        for field in ("map_id", "game_mode", "match_mode"):
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("%s has invalid %s" % (name, field))
        flow = row.get("flow_type")
        if flow == "pvp_waiting_island":
            required = ("WAIT_WELCOME_HEX", "BATTLE_WELCOME_HEX",
                        "WAIT_STREAM_B64", "BATTLE_STREAM_B64",
                        "WAIT_STREAM_COUNT", "BATTLE_STREAM_COUNT",
                        "WAIT_STREAM_DURATION_MS", "BATTLE_STREAM_DURATION_MS")
            forbidden = ("DIRECT_WELCOME_HEX", "DIRECT_STREAM_B64")
        elif flow == "direct_pve":
            required = ("DIRECT_WELCOME_HEX", "DIRECT_JOIN_REQUEST_HEX", "DIRECT_STREAM_B64",
                        "DIRECT_STREAM_COUNT", "DIRECT_STREAM_DURATION_MS")
            forbidden = ("WAIT_WELCOME_HEX", "WAIT_STREAM_B64",
                         "BATTLE_WELCOME_HEX", "BATTLE_STREAM_B64")
        else:
            raise ValueError("%s has unsupported flow_type %r" % (name, flow))
        missing = [key for key in required if key not in row]
        present_forbidden = [key for key in forbidden if key in row]
        if missing:
            raise ValueError("%s missing required %s data: %s" %
                             (name, flow, ", ".join(missing)))
        if present_forbidden:
            raise ValueError("%s mixes incompatible flow data: %s" %
                             (name, ", ".join(present_forbidden)))
        stream_fields = (
            ("DIRECT_WELCOME_HEX", "DIRECT_STREAM_B64", "DIRECT_STREAM_COUNT",
             "DIRECT_STREAM_DURATION_MS")
            if flow == "direct_pve" else
            ("WAIT_WELCOME_HEX", "BATTLE_WELCOME_HEX", "WAIT_STREAM_B64",
             "BATTLE_STREAM_B64", "WAIT_STREAM_COUNT", "BATTLE_STREAM_COUNT",
             "WAIT_STREAM_DURATION_MS", "BATTLE_STREAM_DURATION_MS")
        )
        for field in stream_fields:
            value = row[field]
            if field.endswith("_COUNT") or field.endswith("_DURATION_MS"):
                if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                    raise ValueError("%s has invalid positive integer %s" % (name, field))
            elif not isinstance(value, str) or not value:
                raise ValueError("%s has empty or invalid %s" % (name, field))
        welcome_fields = ("DIRECT_WELCOME_HEX",) if flow == "direct_pve" else (
            "WAIT_WELCOME_HEX", "BATTLE_WELCOME_HEX")
        for field in welcome_fields:
            try:
                if len(bytes.fromhex(row[field])) < 8:
                    raise ValueError()
            except ValueError:
                raise ValueError("%s has invalid hexadecimal %s" % (name, field))

        stream_pairs = (
            (("DIRECT_STREAM_B64", "DIRECT_STREAM_COUNT"),)
            if flow == "direct_pve" else
            (("WAIT_STREAM_B64", "WAIT_STREAM_COUNT"),
             ("BATTLE_STREAM_B64", "BATTLE_STREAM_COUNT"))
        )
        for encoded_field, count_field in stream_pairs:
            try:
                packed = zlib.decompress(base64.b64decode(row[encoded_field], validate=True))
            except Exception as exc:
                raise ValueError("%s has invalid compressed stream %s: %s" %
                                 (name, encoded_field, exc))
            offset = 0
            records = 0
            while offset < len(packed):
                if offset + 6 > len(packed):
                    raise ValueError("%s has truncated record header in %s" %
                                     (name, encoded_field))
                packet_size = struct.unpack_from("<H", packed, offset + 4)[0]
                offset += 6
                if packet_size == 0 or offset + packet_size > len(packed):
                    raise ValueError("%s has invalid packet record in %s" %
                                     (name, encoded_field))
                offset += packet_size
                records += 1
            if records != row[count_field]:
                raise ValueError("%s %s count mismatch: metadata=%d decoded=%d" %
                                 (name, encoded_field, row[count_field], records))
    return True


def build(pcap_zip:Path):
    result={}
    with zipfile.ZipFile(pcap_zip) as archive:
        for mode,meta in MODES.items():
            member=next((n for n in archive.namelist() if n.endswith(meta["capture"])),None)
            if not member: raise ValueError("capture missing: "+meta["capture"])
            capture_bytes=archive.read(member)
            if meta["flow_type"] == "direct_pve":
                source,summary=extract_direct_pve(capture_bytes)
                values={}
                tree=ast.parse(source)
                values={node.targets[0].id:ast.literal_eval(node.value)
                        for node in tree.body
                        if isinstance(node,ast.Assign) and len(node.targets)==1
                        and isinstance(node.targets[0],ast.Name)}
                required={"DIRECT_WELCOME_HEX","DIRECT_JOIN_REQUEST_HEX","DIRECT_STREAM_B64",
                          "DIRECT_STREAM_COUNT","DIRECT_STREAM_DURATION_MS"}
                missing=required-values.keys()
                if missing: raise ValueError("direct PvE module missing "+", ".join(sorted(missing)))
                stream_data={key:values[key] for key in sorted(required)}
            else:
                source,summary=extract(capture_bytes)
                stream_data=constants_from_module(source)
                summary = dict(summary)
                summary["waiting_battle_welcome_identical"] = (
                    stream_data["WAIT_WELCOME_HEX"] == stream_data["BATTLE_WELCOME_HEX"]
                )
                summary["waiting_battle_welcome_bytes"] = (
                    len(bytes.fromhex(stream_data["WAIT_WELCOME_HEX"]))
                    if stream_data["WAIT_WELCOME_HEX"] == stream_data["BATTLE_WELCOME_HEX"]
                    else None
                )
            row={k:v for k,v in meta.items() if k!="capture"}
            row["capture"]=meta["capture"]
            row.update(stream_data)
            row["summary"]=summary
            result[mode]=row
    validate_mode_streams(result)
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
