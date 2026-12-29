#!/usr/bin/env python3
"""Produce a token-redacted index of retained 1.39 spawn/login Frida traces."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

TERMS = [
    "SetIsInWaitingRoom", "SyncStateWithServer", "UpdateKinematics",
    "ReviveInitMotionState", "WaitingResponseHandler", "PlayerRoundSpawnPoints",
    "PlayerNetwork", "PlayerSpawnRegion", "PlayerSpawnPoint", "Spawn", "Revive", "Camera", "camera", "Join",
    "Entity", "cmd=101", "cmd=118", "cmd=130", "cmd=500", "cmd=501",
    "MajorLogin", "GetLoginData", "GuestLogin", "token/inspect", "oauth", "login",
    "HTTP UNKNOWN", "HTTP OK", "timeout", "exception", "failed",
    "Player.CreatePlayer", "OnMsgMatchMakingSussNtf", "OnMsgMatchMakingStartNtf",
    "NetworkMessageDispatcher", "RegisterHandler", "GetCmdType", "Invoke",
    "PVEAISpawnPoint", "ZombieWanderingSpawnPoint", "OnZombieSync",
    "OnBossSpawn", "OnBossHPChanged", "IsMatchMakingLoading",
    "RequestStartMatchMaking", "MatchmakingSussNtf.get_map_id",
    "MatchmakingSussNtf.get_game_mode", "MatchmakingSussNtf.get_match_mode",\n    "SEQ ", "STATE ", "NAMED ", "name=", "UDPSession",\n    "DecTempBuffer", "InvokeConnectionResult", "LobbyGameCutScene",\n    "LobbyFogSetting", "RoomStateNtf", "RoomPlayerInfo", "CALL ",
]
REDACTIONS = [
    (re.compile(r"eyJ[A-Za-z0-9_./+=-]{24,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"(?i)\b[0-9a-f]{48,}\b"), "[REDACTED_HEX]"),
    (re.compile(r"(?i)(access_token|refresh_token|secret)(\s*[=:]\s*)[^,;\s]+"),
     r"\1\2[REDACTED]"),
]

def clean(line):
    for pattern, replacement in REDACTIONS:
        line = pattern.sub(replacement, line)
    return line[:500]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input-dir",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    files=sorted(x for x in a.input_dir.rglob("*") if x.is_file())
    report=["# 1.39 retained trace index",""]
    for path in files:
        try:
            lines=path.read_text(errors="replace").splitlines()
        except Exception:
            continue
        counts={term:sum(term.lower() in line.lower() for line in lines) for term in TERMS}
        hits=[(i,line) for i,line in enumerate(lines,1)
              if any(term.lower() in line.lower() for term in TERMS)]
        report += [f"## {path.name}",f"Lines: {len(lines)}; matched lines: {len(hits)}","",
                   "### Keyword counts"]
        report += [f"- {term}: {count}" for term,count in counts.items() if count]
        report += ["","### Matched trace lines"]
        report += [f"- L{n}: {clean(line)}" for n,line in hits[:180]]
        if path.name == "Feedback.txt":
            report += ["", "### Full feedback text"]
            report += [f"L{n}: {clean(line)}" for n,line in enumerate(lines,1)]
        if path.name in ("SpawnTraceDone.txt", "frida_spawnTrace.txt", "barbosa_out3.txt"):
            report += ["","### Context windows (up to 8 lines around each hit)"]
            seen=set()
            for n,_ in hits[:80]:
                for index in range(max(1,n-8), min(len(lines),n+8)+1):
                    if index not in seen:
                        report.append(f"L{index}: {clean(lines[index-1])}")
                        seen.add(index)
                report.append("---")
        if len(hits)>180:
            report.append(f"- ... {len(hits)-180} additional matching lines omitted")
        report.append("")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text("\n".join(report)+"\n")
    print(f"Indexed {len(files)} files; wrote {a.output}")

if __name__=="__main__":
    main()
