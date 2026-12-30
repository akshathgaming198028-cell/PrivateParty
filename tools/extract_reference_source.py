#!/usr/bin/env python3
"""Extract a bounded set of reviewable source files from reference release archives."""
from __future__ import annotations
import argparse, hashlib, json, re, zipfile
from pathlib import Path

SERVER_FILES = [
    "privateparty-139-embedded/PROGRESS.md",
    "privateparty-139-embedded/PrivateParty-1.39-embedded-progress.md",
    "privateparty-139-embedded/smoky2022-server/package.json",
    "privateparty-139-embedded/smoky2022-server/bootstrap.js",
    "privateparty-139-embedded/smoky2022-server/src/server.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/_start.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/connect.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/main.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/login.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/tcp.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/matchmaker.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/framing.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/router.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/protocol.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/gateway.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/matchmaker.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/GameOpeningInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/MatchmakingStart.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/MatchmakingGroupStart.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomStart.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/GameOpeningInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/MatchmakingStart.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/MatchmakingGroupStart.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomList.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomJoin.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomChange.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomCreate.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomCountDown.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/handlers/RoomSetReady.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/csadvanced.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/rooms.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/roomsettings.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/matchstats.js",
    "privateparty-139-embedded/smoky2022-server/src/tcp/fleet.js",
    "privateparty-139-embedded/smoky2022-server/src/servers/settlement.js",
    "privateparty-139-embedded/smoky2022-server/src/lan/settlement.js",
    "privateparty-139-embedded/smoky2022-server/src/lan/routes.js",
    "privateparty-139-embedded/smoky2022-server/src/db/level.js",
    "privateparty-139-embedded/smoky2022-server/src/db/repo/sqlite.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/_economy.js",
    "privateparty-139-embedded/smoky2022-server/src/luck_royale/index.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/AttendanceSignin.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetAttendanceList.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetActivityInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetEPInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/EPPurchase.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetMailList.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/ReadMail.js",
    "privateparty-139-embedded/smoky2022-server/src/db/profile.js",
    "privateparty-139-embedded/smoky2022-server/src/db/authStore.js",
    "privateparty-139-embedded/smoky2022-server/src/db/rank.js",
    "privateparty-139-embedded/smoky2022-server/src/lan/profiles.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/MajorLogin.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/MajorRegister.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/PlatformLogin.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/Login.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetLoginData.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/LoginGetDesc.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/LoginGetProfile.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetBackpack.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetStore.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/ExchangeStorePurchase.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetExchangeStore.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetGachaInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetGachaDesc.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetGachaProbability.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/PurchaseGacha.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/ExchangeGachaExtraReward.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetRankingSeasonInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetPlayerRankingInfo.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetPlayerRankingSeasonStats.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetDailyRankingReward.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetActivityRewards.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetNewPlayerRewardsList.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/FirePassQuests.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/AccountMatchStats.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/GetMatchStatsHistory.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/ChooseLoadout.js",
    "privateparty-139-embedded/smoky2022-server/src/handlers/SelectProfile.js",
    "privateparty-139-embedded/smoky2022-server/protocol/TCP_PROTOCOL.md",
    "privateparty-139-embedded/smoky2022-server/protocol/UDP_MATCH_PROTOCOL.md",
    "privateparty-139-embedded/smoky2022-server/protocol/porting_manifest.json",
    "privateparty-139-embedded/smoky2022-server/protocol/cmd_map.json",
    "privateparty-139-embedded/smoky2022-server/protocol/udp_cmds.txt",
    "privateparty-139-embedded/smoky2022-server/src/protocol/protos.js",
]
DEBUG_FILES = [
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/DebugInfoUI.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/GameConfig.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/GameConfig.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/UISettingView.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/UISettingView.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/UISettingController.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/UISettingController.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/UIDebugInfoController.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/UIDebugLoginController.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/UIDebugSettingView.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/COW/UILoginController.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/DebugInfoUI.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/UIDebugInfoController.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/UIDebugLoginController.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/UIDebugSettingView.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/COW/UILoginController.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/GameOpeningInfoRes.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/GameOpeningInfoDesc.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/tcp/GameOpeningInfoReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/tcp/MatchmakingStartReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/tcp/MatchmakingSussNtf.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/CSChooseLoadoutReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/CSGetBackpackReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/CSSelectProfileReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/MajorLoginRes.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/LoginReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/LoginRes.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/LoginDescRes.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/LoginProfileRes.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/PlatformRegisterReq.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/csharp/proto/PlatformRegisterRes.cs",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/LoginReq.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/LoginRes.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/LoginDescRes.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/LoginProfileRes.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/MajorLoginRes.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/PlatformRegisterReq.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/proto/PlatformRegisterRes.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/tcp/MatchmakingStartReq.il",
    "il2cpp Studio Export 1.39/Assembly-CSharp/il/tcp/MatchmakingSussNtf.il",
]
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    targets={
        "2022.Server.stuff.zip":SERVER_FILES,
        "il2cpp.Studio.Export.1.39.zip":DEBUG_FILES,
    }
    result={"purpose":"Source excerpts for architecture comparison and 1.39 debug UI investigation; reference files are not copied into the runtime.","archives":{},"native_header_matches":[]}
    # The exported C# stubs delegate into native IL2CPP. Search the full generated
    # header for their native declarations instead of truncating the 11 MB header.
    export_zip=a.input/"il2cpp.Studio.Export.1.39.zip"
    if export_zip.exists():
        header_path="il2cpp Studio Export 1.39/Assembly-CSharp/Assembly-CSharp.h"
        with zipfile.ZipFile(export_zip) as z:
            if header_path in z.namelist():
                lines=z.read(header_path).decode("utf-8","replace").splitlines()
                needles=re.compile(r"UIDebug|DebugInfoUI|DegbugInfoButton|DebugInfoOn|DebugInfoOff|DisplayDebugInfo|ShowDebugInfo|GameConfig",re.I)
                hits=[]
                for i,line in enumerate(lines):
                    if needles.search(line):
                        lo=max(0,i-2); hi=min(len(lines),i+3)
                        hits.append({"line":i+1,"context":"\\n".join(f"{n+1}: {lines[n]}" for n in range(lo,hi))})
                result["native_header_matches"]=hits
            # Find cross-file references to the 1.39 debug UI and config gates.
            debug_terms = (
                "UIDebugInfoController", "UIDebugSettingView", "DebugInfoUI",
                "DebugInfoTab", "DegbugInfoButton", "ShowDebugInfo",
                "DisplayDebugInfo", "debugInfoOverride", "debugInfoDisplay",
            )
            debug_refs = []
            text_suffixes = (".cs", ".il", ".prefab", ".asset", ".json", ".xml", ".csv", ".txt")
            for member in z.namelist():
                if not member.lower().endswith(text_suffixes) or member == header_path:
                    continue
                info = z.getinfo(member)
                if info.file_size > 2_000_000:
                    continue
                try:
                    source = z.read(member).decode("utf-8", "replace")
                except Exception:
                    continue
                for term in debug_terms:
                    start = 0
                    count = 0
                    while len(debug_refs) < 400:
                        index = source.find(term, start)
                        if index < 0:
                            break
                        debug_refs.append({
                            "path": member,
                            "term": term,
                            "offset": index,
                            "context": source[max(0, index - 220):min(len(source), index + len(term) + 320)],
                        })
                        start = index + len(term)
                        count += 1
                        if count >= 12:
                            break
                if len(debug_refs) >= 400:
                    break
            result["debug_text_references"] = debug_refs
    for archive,names in targets.items():
        p=a.input/archive
        block={"archive_bytes":p.stat().st_size if p.exists() else None,"files":[]}
        if p.exists():
            with zipfile.ZipFile(p) as z:
                available=set(z.namelist())
                for name in names:
                    if name not in available:
                        block["files"].append({"path":name,"missing":True})
                        continue
                    data=z.read(name)
                    text=data.decode("utf-8","replace")
                    block["files"].append({"path":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"text":text[:60000],"truncated":len(text)>60000})
        result["archives"][archive]=block
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    for archive,block in result["archives"].items():
        present=sum(1 for f in block["files"] if not f.get("missing"))
        print(archive, "selected",present,"/",len(block["files"]))
if __name__=="__main__": main()
