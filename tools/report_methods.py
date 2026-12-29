#!/usr/bin/env python3
"""Search Il2CppInspector metadata.json for login, offline, version and hot-update methods.

Usage: report_methods.py <metadata.json> <report.txt>
"""
import json
import re
import sys

PATTERN = re.compile(r"Offline|SwitchToOffline|UIModelLogin|GuestLogin|Login|VersionCheck|HotUpdate|Hotupdater|Bugly|Guest|Nickname|NickName|SetName|ChangeName|CreateRole|PlayerName|UserName|Profile|Backpack|Inventory|Loadout|Equip|Unequip|Gacha|Lucky|Roulette|Incubator|Clothes|Costume|Skin|Collection|Outfit|FPS|FrameRate|Shadow|Graphics|Quality|ModeSelect|GameMode|SelectMode|BattleMode|Ranked|SpeedRoyale|Classic|ClashSquad|Zombie|DeathUprising|ResourcePack|Expansion|DownloadResource|PlayerSpawnRegion|PlayerSpawnPoint|WaitingResponseHandler|LobbyGameCutScene|LobbyFogSetting|RoomStateNtf|RoomPlayerInfo|PlayerNetwork|SetIsInWaitingRoom|SyncStateWithServer|UpdateKinematics|ReviveInitMotionState|PlayerRoundSpawnPoints|MatchmakingSussNtf|MatchmakingSuccess|Matchmaking|BattleStart|OnMsgMatch|OnMsgBattle|WaitingRoom|RoomJoinNtf|RoomInfo|MessageNotify|Zombie|DeathUprising|Death_Uprising|PvE|PVE|Wave|Boss|Butcher|Monster|NetworkMessageDispatcher|NetworkClient|LocalPlayer|PlayerManager|PlayerController|PlayerSystem|PlayerFacade|SetLocalPlayer|CreatePlayer|BattleServiceConnectionHandler|BattleService|GameServiceConnectionHandler|OnMsg|RegisterHandler|MessageHandler", re.I)


def main(src, dst):
    data = json.load(open(src))
    hits = []

    def walk(node, path):
        if isinstance(node, dict):
            strings = [v for v in node.values() if isinstance(v, str)]
            if any(PATTERN.search(v) for v in strings):
                flat = {k: v for k, v in node.items() if not isinstance(v, (dict, list))}
                hits.append((path, flat))
            for k, v in node.items():
                walk(v, path + "/" + str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, "%s[%d]" % (path, i))

    walk(data, "")
    with open(dst, "w") as f:
        f.write("matches: %d\n" % len(hits))
        for path, flat in hits:
            f.write(path[:160] + "\n    " + json.dumps(flat)[:400] + "\n")
    print("matches", len(hits))


if __name__ == "__main__":
    main(*sys.argv[1:3])
