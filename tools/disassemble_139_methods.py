#!/usr/bin/env python3
"""Disassemble selected 1.39 IL2CPP methods from XOR-protected ARM32 ARM-state text."""
import bisect
import json
import sys
from collections import defaultdict
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile

TARGETS = [
    "GameFacade_CurrentLocalPlayer", "GameFacade_CurrentGameModeSetting",
    "GameFacade_GetLocalPlayerUserID", "GameFacade_GetLocalPlayerOrObServer",
    "GameFacade_GetLocalPlayerOrObserverTarget", "GameFacade_IsNoWaitingRoomGame",
    "ArenaNPCPlayer_CreatePlayer", "ArenaNPCPlayer_UpdateTopPlayerAvatar",
    "ArenaNPCPlayer_RerenderAfterUMAChanged", "GameFacade_LoadMPWaitingGame",
    "GameFacade_LoadMPBattleGame", "GameFacade_GetLocalPlayerOrObserverTarget",
    "GameFacade_GetLocalPlayerUserID", "ArenaPlayerManager_Start",
    "ArenaPlayerManager_OnUmaDCReady", "ArenaPlayerManager_CreatePlayers",
    "PlayerNetwork_InitProperties",
    "PlayerNetwork_OnUpdate", "ClientScene_OnObjectSpawn",
    "ClientScene_OnLocalClientObjectSpawn", "ClientScene_OnObjectSpawnFinished",
    "ClientScene_InternalAddPlayer", "ClientScene_AddPlayer",
    "ClientScene_AddPlayer_1", "ClientScene_AddPlayer_2",
    "ClientScene_get_localPlayers", "NetworkIdentity_SetLocalPlayer",
    "NetworkIdentity_SetNotLocalPlayer", "NetworkIdentity_get_isLocalPlayer",
    "NetworkIdentity_get_playerControllerId", "NetworkIdentity_SetConnectionToClient",
    "NetworkIdentity_OnStartClient", "NetworkIdentity_OnStartAuthority",
    "OwnerMessage_Deserialize", "OwnerMessage_Serialize",
    "ObjectSpawnMessage_Deserialize", "ObjectSpawnMessage_Serialize",
    "NetworkReader_ReadNetworkId", "NetworkReader_ReadInt16",
    "NetworkReader_ReadPackedUInt32", "NetworkWriter_WritePackedUInt32",
    "NetworkServer_SendSpawnMessage",
    "NetworkBehaviour_SendCommandInternal", "NetworkBehaviour_SendRPCInternal",
    "NetworkBehaviour_GetCmdHashHandlerName", "NetworkBehaviour_GetCmdHashCmdName",
    "NetworkBehaviour_GetCmdHashRpcName", "String_GetHashCode",
    "NetworkServer_OnCommandMessage", "ClientScene_OnRPCMessage",
    # Production custom-UDP match path (not the separate Unity HLAPI PlayerSetup path).
    "uMXDrLu_OnConnected", "uMXDrLu_OnDisconnected",
    "uMXDrLu_Mu0081__B_O", "uMXDrLu__rZ_ka_", "uMXDrLu_chtIQ__",
    "uMXDrLu_Kitxo__", "uMXDrLu_OnSceneLoaded",
    "MatchGame_OnSceneLoaded", "MatchGame_RegisterRepEntity",
    "MatchGame_UnRegisterRepEntity", "MatchGame_GetRepEntity",
    "MatchGame_OnSyncReplicationData", "MatchGame_GetCameraControllerManager",
    "UekDT_u_u0080qUe_u0081m", "UekDT_u__ctor",
    "PlayerNetwork_InitProperties", "PlayerNetwork_w_EKynB",
    "PlayerNetwork_EGHhYfA", "PlayerNetwork_RSvOx_E",
    "ReplicationEntity_OnReplicationBind", "ReplicationEntity_InvokeInitialCallback",
    "COWReplicationEntity_IsLocalEntity", "COWReplicationEntity_RegisterEntity",
    "CameraControllerManager_ChangeCamera", "CameraControllerManager_GetCameraController",
    "CameraControllerManager_Awake", "CameraControllerBase_LateUpdate",
    "FollowCamera_Start", "FollowCamera_TOWWfRr", "FollowCamera_zn_F_NQ",
    "Player_get_MyFollowCamera", "Player_IsLocalPlayer",
    "GameFacade_CurrentCameraControllerManager",
    "i_u0080u0080tuP_Serialize", "i_u0080u0080tuP_UnSerialize",
    "x_ya_u0080F_Serialize", "x_ya_u0080F_UnSerialize",
    "NaLeUvx_Serialize", "NaLeUvx_UnSerialize",
    "RobotClient_GameBase__ctor", "RobotClient_GameBase_Start",
    "RobotClient_GameBase_Send", "RobotClient_GameBase_OnConnected",
    "RobotClient_GameBase_OnDisconnected", "RobotClient_GameBase_OnUpdate",
    "RobotClient_GameBase_OnDestory",
    "RobotClient_GameBase_OnMsgJoinMatchRes",
    "RobotClient_GameBase_OnMsgPlayerJoin", "RobotClient_GameBase_OnMsgPlayerDead",
    "RobotClient_GameBase_OnMsgBattleStart", "RobotClient_GameBase_OnMsgMatchEnd",
    "i_u0080u0080tuP_UnSerialize", "i_u0080u0080tuP_Serialize",
    "x_ya_u0080F_UnSerialize", "x_ya_u0080F_Serialize",
    "NaLeUvx_UnSerialize", "NaLeUvx_Serialize",
    "My_x_u0081o_UnSerialize", "My_x_u0081o_Serialize",
    "NetworkIdentity_HandleCommand", "NetworkIdentity_HandleRPC",
    "NetworkBehaviour_InvokeCommand", "NetworkBehaviour_InvokeRPC",
    "NetworkBehaviour_RegisterCommandDelegate", "NetworkBehaviour_RegisterRpcDelegate",
    "NetworkBehaviour_OnStartLocalPlayer", "PlayerSetup_OnStartLocalPlayer",
    "PlayerSetup_CmdCreateChar", "PlayerSetup_CallCmdCreateChar",
    "PlayerSetup_CallRpcCreateChar", "PlayerSetup_RpcCreateChar",
    "PlayerSetup_InvokeCmdCmdCreateChar", "PlayerSetup_InvokeRpcRpcCreateChar",
    "PlayerSetup_UMAFinished", "PlayerSetup_OnSerialize", "PlayerSetup_OnDeserialize",
    "UMAAvatarBase_Initialize", "UMAContext_FindInstance", "UMAContext_Validate",
    "UMADynamicAvatar_Awake", "UMADynamicCharacterAvatarRecipe_Load",
    "UMAData_add_OnCharacterCreated", "UMAData_FireCharacterCompletedEvents",
    "UMAData_FireCharacterBegunEvents", "UMAData_FireDNAAppliedEvents",
    "MenuScript_Start", "MenuScript_Update", "MenuScript_SaveAndStart",
    "UMAContext_Start", "UMAContext_ValidateDictionaries",
    "DynamicCharacterSystemBase_Init", "DynamicCharacterSystemBase_Refresh",
    "UMAGeneratorBase_FindInstance",
    "ClientScene_ApplySpawnPayload", "ClientScene_CheckForOwner",
    "ClientScene_RegisterSystemHandlers", "ClientScene__cctor",
    "ClientScene_OnOwnerMessage", "ClientScene_OnObjectSpawnScene",
    "NetworkClient_RegisterHandler", "NetworkClient_RegisterHandlerSafe",
    "NetworkMessageHandlers_RegisterHandler", "NetworkMessageHandlers_RegisterHandlerSafe",
    "NetworkClient_1_RegisterHandler",
    "NetworkMessageDispatcher_RegisterHandler",
    "NetworkMessageDispatcher_GetCmdType", "NetworkMessageDispatcher_Invoke",
    "NetworkMessageDispatcher_NetworkMessageHandler_1_System_Object___ctor",
    "NetworkScene_GetNetworkIdentity",
    "NetworkServer_AddPlayerForConnection", "NetworkServer_InternalAddPlayerForConnection",
    "NetworkServer_SetupLocalPlayerForConnection",
    "LobbyServiceConnectionHandler_OnMsgMatchMakingSussNtf",
    "LobbyServiceConnectionHandler_OnMsgMatchMakingStartNtf",
    "MatchmakingSussNtf_get_prepare_token",
    "MatchmakingSussNtf_get_sleep_ms",
    "MatchmakingSussNtf_get_map_id",
    "MatchmakingSussNtf_get_game_mode",
    "MatchmakingSussNtf_get_match_mode",
    "Player_CreatePlayer_1", "Player_IsLocalPlayer", "Player_IsLocalPlayer_1",
    "PlayerNetwork_SetIsInWaitingRoom", "PlayerNetwork_SyncStateWithServer",
    "PlayerNetwork_UpdateKinematics", "PlayerNetwork_ReviveInitMotionState",
    "Player_ReviveInitMotionState", "PlayerSpawnRegion__ctor",
    "PlayerSpawnPoint__ctor", "PlayerRoundSpawnPoints__ctor",
    "WaitingResponseHandler_Init",
    "UILoginController_GetResourceID", "UILoginController_InitLoginButtons",
    "UIDebugInfoController_GetResourceID", "UIDebugInfoController_OnUIInit",
    "UIDebugInfoController_OnUIDestory", "UIDebugInfoController_OnDebugInfoClick",
    "UIDebugInfoController_OnTestChangeClothCheckBox",
    "UIDebugLoginController_GetResourceID", "UIDebugLoginController_OnUIInit",
    "UIDebugLoginController_RefreshViewData", "UIDebugLoginController_OnUIDestroy",
    "UIDebugLoginController_OnConfirmClick", "UIDebugSettingView_OnInit",
    "UISettingController_GetResourceID", "UISettingController_OnUIInit",
    "UISettingController_OnTopTabClick", "UISettingView_OnInit",
    "UISettingController__OnUIInit_m__0", "UISettingController__OnUIInit_m__1",
    "UISettingController__OnUIInit_m__2", "UISettingController__OnUIInit_m__3",
    "UISettingController__OnUIInit_m__E", "UISettingController__OnUIInit_m__F",
    "GameConfig_get_ShowDebugInfo", "GameConfig_set_ShowDebugInfo",
    "GameConfig_get_DisplayDebugInfo", "GameConfig_get_DebugSkipRoomCheck",
    "GameConfig_get_TestChangeClothIngame", "GameConfig_set_TestChangeClothIngame",
    "GameConfig_ReadUrlFromLocalConfig", "GameConfig_UpdateServerConfigFromHTTPVerGet",
    "UIModelLogin_RequestLogin", "UIModelLogin_CreateLoginReqInfoData",
    "UIModelLogin_ProcessSuccessfulLogin", "UIModelLogin_RequestPlatformRegister",
    "UIModelLogin_RequestPlatformRegister_c_AnonStorey2___m__0",
    "UIModelLogin_RequestPlatformRegister_c_AnonStorey2_RequestPlatformRegister_c_AnonStorey3___m__0",
    "UIModelLogin_RequestPlatformRegister_c_AnonStorey2_RequestPlatformRegister_c_AnonStorey3___m__1",
    "UIModelLogin_ProcessMiddleLoginRes", "UIModelLogin_ProcessLastLoginRes",
    "UIModelLogin_ProcessLoginError", "UIModelLogin_OnLoginSDK_Garena_Success",
    "UIModelLogin_RequestGetPlatformProfile", "UIModelLogin_RequestRegionChoose",
    "UIModelLogin__RequestGetPlatformProfile_m__3",
    "UIModelLogin__ProcessLastLoginRes_m__6",
    "UIModelLogin__ProcessMiddleLoginRes_c__AnonStorey6___m__0",
    "UILoginController_OnDataChanged", "UILoginController_GetInterestedPropID",
    "UIChangeNamePopupWindowController_OnConfirmClick", "UIChangeNamePopupWindowController_RefreshViewData", "UIChangeNamePopupWindowController_OnDataChanged",
    "UIChangeNamePopupWindowController_GetInterestedPropID",
    "UIBaseModel_NotifyDataChanged", "UIBaseModel_Login", "UIBaseModel_LoginOffline",
    "UIModelLogin__RequestLogin_m__1", "UIModelLogin__RequestLogin_m__2",
    "UIModelLogin_RequestServerStatus", "UIModelLogin__RequestServerStatus_m__0",
    "DevSpecWhitelistDataManager_OnInit", "DevSpecWhitelistData_ParseData", "DevSpecWhitelistData_GetStringCompDistance", "DevSpecWhitelistData_SetupSortPriority", "DevSpecWhitelistData_SetupSortPriorityForItems",
    "UIModelPVE_ChoosePVEPrimaryWeapon", "UIModelPVE_ChoosePVEPrimaryWeapon_c_AnonStorey0___m__0",
    "CSChoosePVEPrimaryWeaponReq__ctor", "CSChoosePVEPrimaryWeaponReq_get_primary_weapon_id",
    "CSChoosePVEPrimaryWeaponReq_set_primary_weapon_id", "CSChoosePVEPrimaryWeaponReq_get_group_id",
    "CSChoosePVEPrimaryWeaponReq_set_group_id",
    "String_IsNullOrEmpty", "String_Compare_1",
    "DevSpecWhitelistData_SetupSortPriorityForItems",
    "DevSpecWhitelistDataManager_get_MatchingDevSpecWhitelistData",
    "GameSettingData_GetMemoryLevel", "GameSettingData_HasHighFPSSetting",
    "GameSettingData_GetHighFPSSetting", "GameSettingData_ShowHighFrameOption",
    "GameSettingData_IsHighFramerate", "GameSettingData_ShowShadowOption",
    "GameSettingData_GetShadowSetting", "GameSettingData_IsHDGraphics",
    "GameSettingData_SetHighFPSSetting", "GameSettingData_GetQuality",
    "GameSettingData_SetQuality", "GameSettingData_GetGraphicQuality",
    "GameFacade_SetFrameRate", "GameFacade__cctor", "COWGameEntry_Awake", "UISettingController_OnUIInit",
    "UISettingController__OnUIInit_m__3",
    "UISettingToggleGroup_OnEnable", "UISettingToggleGroup_SetTogglesGroup",
    "UISettingToggleGroup_OnValueChange", "UISettingToggleGroup_SetToggleValue",
    "GraphicQualityConfigData_LoadDataFromConfig", "GraphicQualityConfigData_GetCurrentConfig",
    "VibrateManager_Awake", "VibrateManager_isAsusRogPhone",
    "PlatformUtility_Android_GetBuildDevice", "PlatformUtility_Android_GetBuildModel",
    "PlatformUtility_Android_GetBuildManufacturer", "PlatformUtility_Android_GetBuildBrand",
    "SystemInfo_get_deviceModel", "SystemInfo_get_deviceName", "SystemInfo_get_processorType",
    "SystemInfo_get_graphicsDeviceName", "SystemInfo_get_systemMemorySize",
    "PlatformRegisterReq_set_nickname", "PlatformRegisterRes_get_success", "PlatformRegisterRes_get_reason", "PlatformGuestBindReq__ctor",
    "UIModelInventory_RequestBackpack", "UIModelInventory_ChooseLoadOut",
    "UIModelInventory_UpdateBackPackInfo", "UIModelCollection_RequestBackpackCollection",
    "UIModelGacha_RequestGachaInfoRes", "UIModelGacha_RequestGachaDescRes",
    "UIModelGacha_Purchase", "UIModelGacha_ExchangeGachaExtraReward",
]

def walk(node, out):
    if isinstance(node, dict):
        name, address, signature = node.get("name"), node.get("virtualAddress"), node.get("signature")
        if isinstance(name, str) and isinstance(address, str) and isinstance(signature, str):
            try:
                out.append((int(address, 16) & ~1, name, signature))
            except ValueError:
                pass
        for value in node.values():
            walk(value, out)
    elif isinstance(node, list):
        for value in node:
            walk(value, out)

def disassemble_arm_function(decoder, code, text_addr, start, end):
    """Follow reachable ARM basic blocks, avoiding inline literal pools."""
    pending = [start]
    visited = set()
    decoded = {}
    while pending:
        block_start = pending.pop(0)
        if block_start in visited or not (start <= block_start < end):
            continue
        visited.add(block_start)
        address = block_start
        while address < end:
            offset = address - text_addr
            if offset < 0 or offset + 4 > len(code):
                break
            instructions = list(decoder.disasm(code[offset:offset + 4], address, count=1))
            if not instructions:
                break
            ins = instructions[0]
            decoded[ins.address] = ins
            next_address = ins.address + ins.size
            mnemonic = ins.mnemonic.lower()
            # Only BL/BLX are calls. Conditional branches such as BLS/BLE/BLT
            # also begin with "bl" in Capstone and must be followed as branches.
            is_call = mnemonic in ("bl", "blx")
            is_branch = mnemonic.startswith("b") and not is_call
            if is_branch and ins.operands and ins.operands[0].type == 2:
                target = ins.operands[0].imm & ~1
                if start <= target < end and target not in visited:
                    pending.append(target)
                if mnemonic == "b":
                    break
            if (mnemonic == "bx" and "lr" in ins.op_str) or (mnemonic == "pop" and "pc" in ins.op_str):
                break
            # PC-relative literal loads are ordinary instructions, not function ends.
            # Stop only at control-flow exits; otherwise the remainder of the method
            # (including spawn/ownership logic after its first constant load) is lost.
            address = next_address
    return [decoded[key] for key in sorted(decoded)]


def main(lib_path, metadata_path, output_path, xor_key=0x4B):
    methods = []
    with open(metadata_path, encoding="utf-8") as stream:
        metadata = json.load(stream)
        walk(metadata, methods)
    methods = sorted(set(methods))
    with open(lib_path, "rb") as stream:
        elf = ELFFile(stream)
        text = elf.get_section_by_name(".text")
        if text is None:
            raise RuntimeError("ELF has no .text section")
        raw_code = text.data()
        text_addr = text["sh_addr"]
        mapped_sections = [
            (int(section["sh_addr"]), section.data())
            for section in elf.iter_sections()
            if int(section["sh_size"]) > 0 and section.data()
        ]
    # Il2CppInspector log reports Binary file XOR decryptor, key 0x4B,
    # stripe size 0. Apply that bytewise transform to .text before decoding.
    code = bytes(byte ^ xor_key for byte in raw_code) if xor_key is not None else raw_code
    text_end = text_addr + len(code)
    in_text = [item for item in methods if text_addr <= item[0] < text_end]
    by_name = defaultdict(list)
    for item in in_text:
        by_name[item[1]].append(item)
    targets = {name: by_name[name][0][0] for name in TARGETS if by_name.get(name)}
    # Include every method in the classes most likely to initialize or consume
    # GameFacade.IsROGPhone, so field-writer candidates are not missed by a short list.
    for name, entries in by_name.items():
        if name.startswith(("GameFacade_", "PlatformUtility_", "VibrateManager_", "GameConfig_")):
            targets[name] = entries[0][0]

    # Il2CppInspector exposes ProtoMember custom-attribute generator addresses
    # in the generated types.cs comments. These generators embed the actual
    # protobuf field numbers in their constructor calls.
    targets.update({
        "ProtoMember_LoginRes_account_id": 0x0042F9E0,
        "ProtoMember_LoginRes_account_type": 0x0042F9F4,
        "ProtoMember_LoginRes_region": 0x0042FA08,
        "ProtoMember_LoginRes_nickname": 0x0042FA60,
        "ProtoMember_LoginRes_create_at": 0x0042FAB8,
        "ProtoMember_LoginRes_level": 0x0042FACC,
        "ProtoMember_LoginRes_exp": 0x0042FAE0,
        "ProtoMember_LoginRes_chat_server": 0x0042FAF4,
        "ProtoMember_LoginRes_coins": 0x0042FB08,
        "ProtoMember_LoginRes_gems": 0x0042FB1C,
        "ProtoMember_LoginRes_notification_channel": 0x0042FB30,
        "ProtoMember_LoginRes_voice_server": 0x0042FB88,
        "ProtoMember_LoginRes_event_log_url": 0x0042FB9C,
        "ProtoMember_LoginRes_region_id_mapping": 0x0042FBF4,
        # PlatformRegisterReq/Res ProtoMember custom-attribute generators.
        "ProtoMember_PlatformRegisterReq_nickname": 0x0040C548,
        "ProtoMember_PlatformRegisterReq_access_token": 0x0040C5A0,
        "ProtoMember_PlatformRegisterReq_open_id": 0x0040C5F8,
        "ProtoMember_PlatformRegisterReq_region": 0x0040C650,
        "ProtoMember_PlatformRegisterReq_avatar_id": 0x0040C6A8,
        "ProtoMember_PlatformRegisterReq_platform_type": 0x0040C6BC,
        "ProtoMember_PlatformRegisterReq_platform_sdk_id": 0x0040C6D0,
        "ProtoMember_PlatformRegisterReq_source": 0x0040C6E4,
        "ProtoMember_PlatformRegisterRes_success": 0x0040C7B0,
        "ProtoMember_PlatformRegisterRes_reason": 0x0040C7C4,
        # 1.39 Zombie PvE weapon-selection request ProtoMember generators.
        "ProtoMember_CSChoosePVEPrimaryWeaponReq_primary_weapon_id": 0x0041B3E8,
        "ProtoMember_CSChoosePVEPrimaryWeaponReq_group_id": 0x0041B3FC,
    })

    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    thumb.detail = True
    arm.detail = True
    # ARM code contains inline literal/data pools. Skip invalid 32-bit words
    # without losing instruction alignment or truncating later basic blocks.
    def skip_arm_word(_code, _offset, _size, _userdata):
        return 4
    arm.skipdata_setup = ("data", skip_arm_word, None)
    arm.skipdata = True
    lines = [
        "# 1.39 ARM32 ARM-state disassembly and direct-call xrefs",
        f".text: 0x{text_addr:08X}–0x{text_end:08X} ({len(code)} bytes)",
        f".text XOR key: {xor_key!r}",
        f"Method entries indexed: {len(in_text)}", "",
    ]
    method_addresses = sorted({item[0] for item in in_text})
    method_by_start = {item[0]: item for item in in_text}

    # A bool static field such as GameFacade.IsROGPhone may be written with
    # STRB [static_fields_base, #0x78]. Scan every method for that field offset
    # and print the containing methods plus the exact store instructions.
    byte_store_methods = defaultdict(list)
    word_store_methods = defaultdict(list)
    # Decode from each metadata method entry rather than linearly across the
    # mixed code/data .text section. Linear decoding drifts at literal pools
    # and can silently miss valid STRB/STR instructions later in a method.
    for method_index, method_start in enumerate(method_addresses):
        if method_start < text_addr or method_start >= text_end:
            continue
        method_end = method_addresses[method_index + 1] if method_index + 1 < len(method_addresses) else text_end
        method_end = min(method_end, text_end)
        if method_end <= method_start:
            continue
        method_code = code[method_start - text_addr:method_end - text_addr]
        method = method_by_start.get(method_start, (method_start, "unknown", ""))
        for ins in arm.disasm(method_code, method_start):
            if ins.mnemonic not in ("strb", "str") or len(ins.operands) < 2:
                continue
            mem = ins.operands[1]
            if mem.type != 3 or mem.mem.disp != 0x78:
                continue
            target_map = byte_store_methods if ins.mnemonic == "strb" else word_store_methods
            target_map[(method_start, method[1], method[2])].append((ins.address, ins.op_str))

    lines.append("## Global stores to candidate GameFacade.IsROGPhone field offset 0x78")
    for label, groups in (("STRB", byte_store_methods), ("STR", word_store_methods)):
        lines.append(f"### {label} stores: {sum(len(v) for v in groups.values())} instruction(s) across {len(groups)} method(s)")
        for (method_start, method_name, signature), stores in sorted(groups.items()):
            details = "; ".join(f"0x{address:08X} {operand}" for address, operand in stores)
            lines.append(f"- {method_name} @ 0x{method_start:08X} ({signature}): {details}")


    # Resolve references to the ASUS model literal and GameFacade type-info
    # pointer. This helps locate the code that sets GameFacade.IsROGPhone;
    # the static constructor alone does not necessarily initialize that flag.
    address_map = metadata.get("addressMap", {})
    special_addresses = {}
    for item in address_map.get("stringLiterals", []):
        if item.get("string") in ("ASUS_Z01QD", "ASUS_I001D"):
            try:
                special_addresses[int(item["virtualAddress"], 16)] = (
                    item.get("name", "string") + "=" + item.get("string", "")
                )
            except (KeyError, TypeError, ValueError):
                pass
    for item in address_map.get("typeInfoPointers", []):
        name = item.get("name", "")
        try:
            address = int(item["virtualAddress"], 16)
            special_addresses[address] = (
                "GameFacade__TypeInfo" if name == "GameFacade__TypeInfo"
                else "TypeInfo:" + name
            )
        except (KeyError, TypeError, ValueError):
            pass
    # Shared generic bodies (e.g. GameObject.AddComponent<T>) have one
    # native address for many T instantiations. Resolve the caller's MethodInfo
    # pointer so the disassembly does not guess the generic component type.
    for item in address_map.get("methodInfoPointers", []):
        name = item.get("name", "")
        if name.startswith((
                "GameObject_AddComponent_", "GameObject_GetComponent_",
                "Component_1_GetComponent_", "ConfigDataManager_LoadCSVNoCache_",
                "Enumerable_LastOrDefault_", "List_1_"
            )):
            try:
                special_addresses[int(item["virtualAddress"], 16)] = "MethodInfo:" + name
            except (KeyError, TypeError, ValueError):
                pass

    def read_word(va):
        # Literal pools inside .text share the XOR transform; read their
        # decrypted bytes from code rather than the raw mapped ELF section.
        if text_addr <= va <= text_end - 4:
            offset = va - text_addr
            return int.from_bytes(code[offset:offset + 4], "little")
        for section_addr, section_data in mapped_sections:
            offset = va - section_addr
            if 0 <= offset <= len(section_data) - 4:
                return int.from_bytes(section_data[offset:offset + 4], "little")
        return None

    # Resolve IL2CPP metadata indirection per method. Typical ARM pattern:
    # LDR offset,[PC]; LDR global_base,[PC]; ADD offset,PC,offset;
    # LDR type_info,[global_base,offset]. The ADD result is only an offset;
    # resolve the final slot by adding the separately loaded global base.
    special_refs = []
    special_ref_seen = set()
    typeinfo_methods = {}
    for method_index, method_start in enumerate(method_addresses):
        method_end = method_addresses[method_index + 1] if method_index + 1 < len(method_addresses) else text_end
        method = method_by_start.get(method_start, (method_start, "unknown", ""))
        # Scan each complete metadata-bounded method body. The earlier 0x100-byte /
        # 48-instruction window missed late model-string and type-info references in
        # long methods, which made a zero-hit result inconclusive.
        start_offset = method_start - text_addr
        snippet = code[start_offset:method_end - text_addr]
        literal_values = {}
        computed_offsets = {}
        for instruction_index, ins in enumerate(arm.disasm(snippet, method_start)):
            if ins.mnemonic.startswith('ldr') and len(ins.operands) >= 2:
                mem = ins.operands[1]
                if mem.type == 3 and ins.reg_name(mem.mem.base) == 'pc':
                    literal_slot = (ins.address + 8 + mem.mem.disp) & 0xFFFFFFFF
                    loaded_word = read_word(literal_slot)
                    if loaded_word is not None:
                        literal_values[ins.operands[0].reg] = (loaded_word, literal_slot, ins.address, instruction_index)
                        # Some builds load a literal pointer directly rather than
                        # through the IL2CPP metadata-usage table. Record that form too.
                        if loaded_word in special_addresses:
                            label = special_addresses[loaded_word]
                            if not (label.startswith(("MethodInfo:", "TypeInfo:")) and method[1] not in TARGETS):
                                key = (method_start, loaded_word, ins.address)
                                if key not in special_ref_seen:
                                    special_ref_seen.add(key)
                                    special_refs.append((method_start, method[1], label, literal_slot, loaded_word, ins.address))
                                    if label == 'GameFacade__TypeInfo':
                                        typeinfo_methods[method_start] = method
            if ins.mnemonic == 'add' and len(ins.operands) >= 3:
                first, second, third = ins.operands[0], ins.operands[1], ins.operands[2]
                if second.type == 1 and ins.reg_name(second.reg) == 'pc' and third.type == 1:
                    prior = literal_values.get(third.reg)
                    if prior and instruction_index - prior[3] <= 8:
                        relative_offset = (ins.address + 8 + prior[0]) & 0xFFFFFFFF
                        computed_offsets[first.reg] = (relative_offset, instruction_index, ins.address)
                elif second.type == 1 and third.type == 1:
                    base_value = literal_values.get(second.reg)
                    offset_value = computed_offsets.get(third.reg)
                    if base_value and offset_value and instruction_index - offset_value[1] <= 4:
                        target_slot = (base_value[0] + offset_value[0]) & 0xFFFFFFFF
                        loaded_from_slot = read_word(target_slot)
                        matches = []
                        if target_slot in special_addresses:
                            matches.append((target_slot, special_addresses[target_slot]))
                        if loaded_from_slot in special_addresses:
                            matches.append((loaded_from_slot, special_addresses[loaded_from_slot]))
                        for target_va, label in matches:
                            key = (method_start, target_va, ins.address)
                            if key in special_ref_seen:
                                continue
                            special_ref_seen.add(key)
                            method = method_by_start.get(method_start, (method_start, 'unknown', ''))
                            if (label.startswith(("MethodInfo:", "TypeInfo:"))
                                    and method[1] not in TARGETS):
                                continue
                            special_refs.append((method_start, method[1], label, target_slot, loaded_from_slot, ins.address))
                            if label == 'GameFacade__TypeInfo':
                                typeinfo_methods[method_start] = method
            if ins.mnemonic.startswith('ldr') and len(ins.operands) >= 2:
                mem = ins.operands[1]
                if mem.type == 3 and mem.mem.index != 0:
                    base_value = literal_values.get(mem.mem.base)
                    offset_value = computed_offsets.get(mem.mem.index)
                    if base_value and offset_value and instruction_index - offset_value[1] <= 4:
                        target_slot = (base_value[0] + offset_value[0]) & 0xFFFFFFFF
                        loaded_from_slot = read_word(target_slot)
                        matches = []
                        if target_slot in special_addresses:
                            matches.append((target_slot, special_addresses[target_slot]))
                        if loaded_from_slot in special_addresses:
                            matches.append((loaded_from_slot, special_addresses[loaded_from_slot]))
                        for target_va, label in matches:
                            key = (method_start, target_va, ins.address)
                            if key in special_ref_seen:
                                continue
                            special_ref_seen.add(key)
                            method = method_by_start.get(method_start, (method_start, 'unknown', ''))
                            if (label.startswith(("MethodInfo:", "TypeInfo:"))
                                    and method[1] not in TARGETS):
                                continue
                            special_refs.append((method_start, method[1], label, target_slot, loaded_from_slot, ins.address))
                            if label == 'GameFacade__TypeInfo':
                                typeinfo_methods[method_start] = method
            for register, prior in list(literal_values.items()):
                if instruction_index - prior[3] > 8:
                    del literal_values[register]
            for register, prior in list(computed_offsets.items()):
                if instruction_index - prior[1] > 8:
                    del computed_offsets[register]
    lines.append('## Method-aware ASUS / GameFacade metadata-usage reference scan')
    lines.append(f'Scanned {len(method_addresses)} method starts for LDR literal + ADD PC + indexed-load sequences.')
    if not special_refs:
        lines.append('No resolved references to the selected ASUS string literals or GameFacade type-info pointer were found.')
    for method_start, method_name, label, target_slot, loaded_word, load_address in special_refs:
        lines.append(f'- {label}: method={method_name} @ 0x{method_start:08X}; indexed-load=0x{load_address:08X}; slot=0x{target_slot:08X}; loaded=0x{loaded_word:08X}')
    lines.append('## Methods referencing GameFacade__TypeInfo and offset-0x78 accesses')
    if not typeinfo_methods:
        lines.append('No GameFacade__TypeInfo references were resolved by the indexed-load scan.')
    for method_start, method in sorted(typeinfo_methods.items()):
        next_index = bisect.bisect_right(method_addresses, method_start)
        method_end = method_addresses[next_index] if next_index < len(method_addresses) else min(text_end, method_start + 0x4000)
        instructions = disassemble_arm_function(arm, code, text_addr, method_start, method_end)
        accesses = []
        for candidate in instructions:
            if not candidate.mnemonic.startswith(('str', 'ldr')) or len(candidate.operands) < 2:
                continue
            mem = candidate.operands[1]
            if mem.type == 3 and mem.mem.disp == 0x78:
                accesses.append(candidate)
        if accesses:
            lines.append(f'### {method[1]} @ 0x{method_start:08X} ({method[2]})')
            for candidate in accesses:
                lines.append(f'- 0x{candidate.address:08X}: {candidate.mnemonic} {candidate.op_str}')
    for name, address in targets.items():
        offset = address - text_addr
        later = [candidate for candidate in method_addresses if candidate > address]
        end_address = min(later) if later else min(text_end, address + 0x1000)
        end_address = min(end_address, address + 0x4000)
        chunk = code[offset:offset + max(4, end_address - address)]
        lines.append(f"## {name} @ 0x{address:08X} (next method boundary 0x{end_address:08X})")
        lines.append(f"bytes: {chunk[:64].hex()}")
        instructions = disassemble_arm_function(arm, code, text_addr, address, end_address)
        for ins in instructions:
            lines.append(f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}")
        if not instructions:
            lines.append("(no reachable ARM instructions decoded)")
        lines.append("")

    # Report stores to offset 0x78 in the ROG/device-related class methods.
    # GameFacade.IsROGPhone is a static bool at offset 0x78; candidates still
    # require checking the class static-fields base before being treated as writers.
    lines.append("## ROG/device-related methods with stores to field offset 0x78")
    rog_prefixes = ("GameFacade_", "PlatformUtility_", "VibrateManager_", "GameConfig_")
    for name, address in targets.items():
        if not name.startswith(rog_prefixes):
            continue
        offset = address - text_addr
        later = [candidate for candidate in method_addresses if candidate > address]
        end_address = min(later) if later else min(text_end, address + 0x1000)
        end_address = min(end_address, address + 0x4000)
        instructions = disassemble_arm_function(arm, code, text_addr, address, end_address)
        stores = [ins for ins in instructions if ins.mnemonic.startswith("str") and "#0x78" in ins.op_str]
        if stores:
            lines.append(f"### {name} @ 0x{address:08X}")
            for ins in stores:
                lines.append(f"- 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}")
    lines.append("")

    target_by_addr = {address: name for name, address in targets.items()}
    xrefs = defaultdict(list)
    for ins in arm.disasm(code, text_addr):
        if ins.mnemonic not in ("bl", "blx") or not ins.operands:
            continue
        operand = ins.operands[0]
        if ins.id != 0 and operand.type == 2:
            dest = operand.imm & ~1
            if dest in target_by_addr:
                xrefs[target_by_addr[dest]].append((ins.address, ins.mnemonic, ins.op_str))
    lines.append("## Direct ARM-state call references with caller context")
    method_starts = sorted({item[0] for item in in_text})
    method_by_start = {item[0]: item for item in in_text}

    for name, address in targets.items():
        refs = xrefs.get(name, [])
        lines.append(f"### {name} @ 0x{address:08X}: {len(refs)} direct call(s)")
        for source, mnemonic, operand in refs[:150]:
            caller_index = bisect.bisect_right(method_starts, source) - 1
            caller_start = method_starts[caller_index] if caller_index >= 0 else text_addr
            caller = method_by_start.get(caller_start, (caller_start, "unknown", ""))
            context_start = max(text_addr, source - 32)
            context_offset = context_start - text_addr
            context_bytes = code[context_offset:context_offset + (source - context_start) + 4]
            context_ins = list(arm.disasm(context_bytes, context_start))
            context = " | ".join(
                f"{ins.mnemonic} {ins.op_str}".strip() for ins in context_ins[-9:]
            )
            lines.append(
                f"- 0x{source:08X}: caller={caller[1]} @ 0x{caller_start:08X} "
                f"({caller[2]}) :: {context}"
            )
    with open(output_path, "w", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n")
    print(f"Disassembled {len(targets)} targets; indexed {len(in_text)} method entries")

if __name__ == "__main__":
    args = sys.argv[1:]
    key = int(args[3], 0) if len(args) > 3 else 0x4B
    main(*args[:3], xor_key=key)
