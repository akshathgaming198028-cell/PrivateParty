#!/usr/bin/env python3
"""Map retained Frida stack offsets to nearest 1.39 IL2CPP method starts."""
import json
import re
import sys

STACK_OFFSETS = [
    0x00961dcc, 0x025d4cb0, 0x05dc0518, 0x05dda43c,
    0x05e0d8ac, 0x05e0d38c, 0x05e0de1c, 0x05a21754,
]
INTEREST = re.compile(
    r"PlayerSpawnRegion|PlayerSpawnPoint|PlayerRoundSpawnPoints|"
    r"WaitingResponseHandler|PlayerNetwork_(SetIsInWaitingRoom|SyncStateWithServer|"
    r"UpdateKinematics|ReviveInitMotionState)|Player_ReviveInitMotionState|"
    r"Player_CreatePlayer|RoomStateNtf|RoomPlayerInfo|LobbyGameCutScene",
    re.I,
)

def walk(node, out):
    if isinstance(node, dict):
        name = node.get("name")
        address = node.get("virtualAddress")
        signature = node.get("signature")
        if isinstance(name, str) and isinstance(address, str):
            try:
                value = int(address, 16)
                if isinstance(signature, str) and "__MethodInfo" not in name and "__TypeInfo" not in name:
                    out.append((value, name, signature))
            except ValueError:
                pass
        for value in node.values():
            walk(value, out)
    elif isinstance(node, list):
        for value in node:
            walk(value, out)

def main(src, dst):
    data=json.load(open(src,encoding="utf-8"))
    methods=[]
    walk(data,methods)
    methods=sorted(set(methods))
    lines=["# 1.39 IL2CPP spawn stack mapping","",f"Methods indexed: {len(methods)}","",
           "## Named spawn / waiting-room methods"]
    for address,name,sig in methods:
        if INTEREST.search(name):
            lines.append(f"- 0x{address:08X} {name}: {sig[:220]}")
    lines += ["","## Nearest method starts for retained Frida stack offsets"]
    for target in STACK_OFFSETS:
        previous=[m for m in methods if m[0] <= target]
        following=[m for m in methods if m[0] > target]
        lines.append(f"### stack 0x{target:08X}")
        if previous:
            m=previous[-1]
            lines.append(f"- previous: 0x{m[0]:08X} {m[1]} (+0x{target-m[0]:X})")
        else:
            lines.append("- no preceding method in IL2CPP metadata")
        if following:
            m=following[0]
            lines.append(f"- next: 0x{m[0]:08X} {m[1]} (-0x{m[0]-target:X})")
        else:
            lines.append("- no following method in IL2CPP metadata")
    open(dst,"w",encoding="utf-8").write("\n".join(lines)+"\n")
    print(f"Mapped {len(STACK_OFFSETS)} offsets against {len(methods)} methods")

if __name__=="__main__":
    main(*sys.argv[1:3])
