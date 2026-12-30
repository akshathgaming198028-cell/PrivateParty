#!/usr/bin/env python3
"""Extract selected IL2CPP generated type layouts from Il2CppInspector types.cs."""
import argparse
import re
from pathlib import Path

TARGETS = (
    "PlayerSpawnRegion", "PlayerSpawnPoint", "PlayerRoundSpawnPoints",
    "i_u0080u0080tuP", "yqE_RGM", "B_vNjXD", "GSwbdM_", "u007FnSa_rX",
    "x_ya_u0080F", "NaLeUvx", "My_x_u0081o",
    "RobotClient", "RobotClient_GameBase", "StressTestMatch", "UDPClientMessageBase",
    "NetworkMessageDispatcher", "NetworkClient_1", "NetworkMessageHandler",
    "FollowCamera", "CameraControllerBase", "QWiJtu0081D",
    "WaitingResponseHandler", "PlayerNetwork", "Player",
    "GameConfig", "GameSettingData", "DevSpecWhitelistData",
    "PlayerSetup", "MenuScript", "ArenaPlayerManager", "ArenaNPCPlayer", "EPPlayerInfo",
    "UMAAvatarBase", "UMADynamicAvatar", "UMADynamicCharacterAvatar",
    "UMADynamicCharacterAvatarRecipe", "UMATextRecipe", "UMAContext", "UMAData",
    "UMAGeneratorBase", "DynamicCharacterSystemBase", "DynamicCharacterAvatar",
    "RaceLibraryBase", "SlotLibraryBase", "OverlayLibraryBase", "AvatarManager",
    "GameFacade", "PlayerManager", "PlayerController", "PlayerNetworkManager",
    "RoomJoinNtf", "RoomStateNtf", "RoomPlayerInfo",
    "LoginReq", "LoginRes", "MajorLoginRes", "GameServerNodeManagerDesc",
    "MatchmakingSussNtf", "RegionIDMapping",
    "PlatformRegisterReq", "PlatformRegisterRes",
    "AccountInfoBasic", "AccountInfoWithPresence", "AccountInfoBasicBundleRes",
    "CSGetBackpackReq", "CSGetBackpackRes", "BackPackBaseInfo", "BackPackData",
    "CSGetWalletReq", "CSGetWalletRes", "CSGetSelectedItemsReq",
    "InventoryItemInfo", "LoadoutInfo",
    "CSGetGachaInfoRes", "GachaInfo", "CSGetGachaDescRes", "GachaDesc",
    "GachaResultInfo", "GachaShowItem", "ExchangedAward", "ExtraRewardDesc",
    "ClientChestType", "ELottery", "ELottery_Type__Enum", "ELottery_ConsumeType__Enum",
    "UIModelGacha_GachaDrawType__Enum", "UIModelGacha_ConsumeType__Enum",
    "CSDoGachaSpecialExchangeReq", "CSDoGachaSpecialExchangeRes",
    "CSLotteryExtraRewardReq", "CSExchangeGachaExtraRewardRes",
    "CSGetGachaSpecialExchangeDescReq", "CSGetGachaSpecialExchangeDescRes",
    "UIModelGacha_GachaCachePrefs", "UIModelGacha_GachaCachePref",
    "UIGachaTurntableContent", "UIGachaController",
    "UIGachaTurntableContent_RewardIdx",
    "CSLotteryReq", "CSLotteryRes",
    "CSSelectProfileReq", "CSSelectProfileRes",
    "CSModifyNicknameReq", "CSModifyNicknameRes",
    "AvatarProfile", "AvatarProfileData", "BaseProfileInfo",
    "LoginProfileRes", "CSGetProfileListRes",
    "GameSettingData", "EHighFPS", "EHighFPS__Enum",
    "EShowShadow", "EShowShadow__Enum", "jGlZrw", "jGlZrw_", "wxfxZdk", "wxfxZdk_",
    "GameModeSetting", "GameModeSettingManager", "GameModeNameDesc",
    "GameOpeningInfoReq", "GameOpeningInfoRes", "GameOpeningInfoDesc", "GameOpeningInfoDescList", "GameModeNameList",
    "MapConfigData", "EMapDifficulty", "MapOpeningInfo", "MapModeData",
    "COWGameBase_GameMode__Enum", "UIModelMapOpeningInfo",
    "LobbyServiceConnectionHandler", "TCPClientMessageUtil", "GameOpeningInfoReq",
    "UILobbyNewController", "UIModelGroup",
    "UIDebugInfoController", "UIDebugLoginController", "UIDebugSettingView",
    "UILoginController", "UILoginView", "UILoginViewExt", "DebugInfoUI",
    "UIBaseController", "UIBaseView", "ResourceID",
    "UISettingController", "UISettingView",
    "UIDebugSetting", "GameConfig", "GameConfig_LocalConfig", "LocalConfig",
    "CSGetEPInfoRes", "CSGetManualCollectInfoRes", "ManualCollectInfo",
    "InventoryChangeMessage", "Item", "AwardData",
    "UIModelLogin", "UIModelInventory", "UIModelGacha",
    "PlatformGuestBindReq", "PlatformGuestBindRes",
    "LoginReq", "LoginRes", "MajorLoginReq", "MajorLoginRes",
    "GetLoginDataReq", "GetLoginDataRes", "LoginDataReq", "LoginDataRes",
    "LoginData", "LoginDataResponse", "LoginInfo", "LoginInfoRes",
    "LoginUserInfo", "PlayerInfo", "UserInfo", "AccountInfo", "AccountData",
    "PlayerData", "UserData",
    "AccountWallet", "SelectedItems", "GachaInfo", "GachaDesc",
    "ExchangedAward", "CSChooseLoadoutReq", "CSChooseLoadoutRes",
    "CSGetSelectedItemsRes", "CSChangeClothesReq", "CSChangeClothesRes",
    "CSUnlockProfileReq", "CSUnlockProfileRes",
    "CSGetGachaInfoRes", "CSGetGachaDescRes",
    "CSLotteryExtraRewardReq", "CSExchangeGachaExtraRewardRes",
    "CSGetEPInfoRes", "LoginDescRes",
    "CSGetSkillListRes", "PetInfo", "AvatarSkillSlot",
    "HttpManager", "HttpRequest",
    "ProtoMemberAttribute", "ValueMember", "MetaType", "RuntimeTypeModel",
)
DECL = re.compile(
    r"\b(?:class|struct|enum)\s+(" + "|".join(map(re.escape, TARGETS)) + r")\b"
)


def extract_blocks(source):
    lines = source.splitlines()
    output = []
    seen = set()
    for index, line in enumerate(lines):
        match = DECL.search(line)
        if not match or match.group(1) in seen:
            continue
        name = match.group(1)
        start = max(0, index - 5)
        depth = 0
        opened = False
        end = min(len(lines), index + 2000)
        for cursor in range(index, end):
            current = lines[cursor].split("//", 1)[0]
            depth += current.count("{") - current.count("}")
            if "{" in current:
                opened = True
            if opened and depth <= 0:
                end = cursor + 1
                break
        output.append((name, start, lines[start:end]))
        seen.add(name)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--types", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = args.types.read_text(encoding="utf-8", errors="replace")
    blocks = extract_blocks(source)
    report = [
        "# Selected 1.39 IL2CPP type layouts",
        "",
        "Generated from the exact Barbosa 1.39 libil2cpp.v7a.so and global-metadata.dat.",
        "Fields and offsets are static metadata, not proof that a runtime object is populated.",
        "",
    ]
    for name, start, lines in blocks:
        report += [f"## {name} (types.cs lines {start + 1}-{start + len(lines)})", "CSHARP_BEGIN"]
        report += lines
        report += ["CSHARP_END", ""]
    missing = sorted(set(TARGETS) - {name for name, _, _ in blocks})
    if missing:
        report += ["## Not found", ""] + [f"- {name}" for name in missing]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Extracted {len(blocks)} selected type declarations")


if __name__ == "__main__":
    main()
