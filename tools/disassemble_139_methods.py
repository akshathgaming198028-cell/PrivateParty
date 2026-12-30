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
    "ArenaNPCPlayer_CreatePlayer", "GameFacade_LoadMPWaitingGame",
    "GameFacade_GetLocalPlayerOrObserverTarget", "GameFacade_GetLocalPlayerUserID",
    "ArenaPlayerManager_CreatePlayers", "PlayerNetwork_InitProperties",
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
    "DevSpecWhitelistDataManager_OnInit", "DevSpecWhitelistData_SetupSortPriority",
    "DevSpecWhitelistData_SetupSortPriorityForItems",
    "DevSpecWhitelistDataManager_get_MatchingDevSpecWhitelistData",
    "GameSettingData_GetMemoryLevel", "GameSettingData_HasHighFPSSetting",
    "GameSettingData_GetHighFPSSetting", "GameSettingData_ShowHighFrameOption",
    "GameSettingData_IsHighFramerate", "GameSettingData_ShowShadowOption",
    "GameSettingData_GetShadowSetting", "GameSettingData_IsHDGraphics",
    "GameSettingData_SetHighFPSSetting", "GameSettingData_GetQuality",
    "GameSettingData_SetQuality", "GameSettingData_GetGraphicQuality",
    "GameFacade_SetFrameRate", "GameFacade__cctor", "UISettingController_OnUIInit",
    "UISettingToggleGroup_OnEnable", "UISettingToggleGroup_SetTogglesGroup",
    "UISettingToggleGroup_OnValueChange", "UISettingToggleGroup_SetToggleValue",
    "GraphicQualityConfigData_LoadDataFromConfig", "GraphicQualityConfigData_GetCurrentConfig",
    "VibrateManager_Awake", "VibrateManager_isAsusRogPhone",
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
    })

    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    thumb.detail = True
    arm.detail = True
    # ARM code contains inline literal/data pools. Skip invalid 32-bit words
    # without losing instruction alignment or truncating later basic blocks.
    def skip_arm_word(_code, _offset, _userdata):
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
    for ins in arm.disasm(code, text_addr):
        if ins.mnemonic not in ("strb", "str") or len(ins.operands) < 2:
            continue
        mem = ins.operands[1]
        if mem.type != 3 or mem.mem.disp != 0x78:
            continue
        method_index = bisect.bisect_right(method_addresses, ins.address) - 1
        method_start = method_addresses[method_index] if method_index >= 0 else text_addr
        method = method_by_start.get(method_start, (method_start, "unknown", ""))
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
        if item.get("name") == "GameFacade__TypeInfo":
            try:
                special_addresses[int(item["virtualAddress"], 16)] = "GameFacade__TypeInfo"
            except (KeyError, TypeError, ValueError):
                pass

    def read_word(va):
        for section_addr, section_data in mapped_sections:
            offset = va - section_addr
            if 0 <= offset <= len(section_data) - 4:
                return int.from_bytes(section_data[offset:offset + 4], "little")
        return None

    special_refs = []
    for ins in arm.disasm(code, text_addr):
        if not ins.mnemonic.startswith("ldr") or len(ins.operands) < 2:
            continue
        op = ins.operands[1]
        if op.type != 3 or ins.reg_name(op.mem.base) != "pc":
            continue
        literal_slot = (ins.address + 8 + op.mem.disp) & 0xFFFFFFFF
        loaded_word = read_word(literal_slot)
        matches = []
        if literal_slot in special_addresses:
            matches.append((literal_slot, special_addresses[literal_slot]))
        if loaded_word in special_addresses:
            matches.append((loaded_word, special_addresses[loaded_word]))
        for target_va, label in matches:
            method_index = bisect.bisect_right(method_addresses, ins.address) - 1
            method_start = method_addresses[method_index] if method_index >= 0 else text_addr
            method = method_by_start.get(method_start, (method_start, "unknown", ""))
            special_refs.append((ins.address, method[1], method_start, label, literal_slot, loaded_word))

    lines.append("## ASUS / GameFacade static-data reference scan")
    lines.append("References below are candidate xrefs from ARM PC-relative literal loads; confirm each in the emitted instruction context.")
    if not special_refs:
        lines.append("No direct PC-relative literal-slot references to the selected ASUS model strings or GameFacade type-info pointer were found.")
    for source, method_name, method_start, label, slot, value in special_refs:
        lines.append(
            f"- 0x{source:08X}: {label}; caller={method_name} @ 0x{method_start:08X}; "
            f"literal_slot=0x{slot:08X}; loaded_word={('0x%08X' % value) if value is not None else 'unmapped'}"
        )
        # If a method references GameFacade's type-info pointer, report byte
        # stores at static-field offset 0x78 as possible IsROGPhone writers.
        if label == "GameFacade__TypeInfo":
            next_methods = [x for x in method_addresses if x > method_start]
            method_end = min(next_methods) if next_methods else min(text_end, method_start + 0x4000)
            method_code = code[method_start - text_addr:method_end - text_addr]
            for candidate in arm.disasm(method_code, method_start):
                if candidate.mnemonic.startswith("strb") and len(candidate.operands) >= 2:
                    mem = candidate.operands[1]
                    if mem.type == 3 and mem.mem.disp == 0x78:
                        lines.append(f"  possible IsROGPhone byte store: 0x{candidate.address:08X}: {candidate.mnemonic} {candidate.op_str}")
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
