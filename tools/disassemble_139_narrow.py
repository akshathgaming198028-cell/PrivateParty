#!/usr/bin/env python3
"""Narrow 1.39 ARM32 IL2CPP method extractor for authorized static analysis.

The Research build's .text is bytewise XOR-protected with key 0x4B (as reported
by Il2CppInspector). This script reverses that storage transform in memory only,
then disassembles a deliberately narrow set of spawn/ownership/camera methods.
It does not patch or write the binary.
"""
import json
import sys
from collections import defaultdict
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile

EXACT = {
    "ResDecryption__ctor", "ResDecryption_GetFileHash",
    "ResDecryption_HashBlock", "ResDecryption_HashFinalBlock",
    "ResDecryption_Decryption", "ResDecryption__cctor",
    "Key_get_InitVectorKeys", "Key_get_Keys",
    "PlayerNetwork_w_EKynB", "PlayerNetwork_EGHhYfA",
    "PlayerNetwork_InitProperties", "PlayerNetwork_RSvOx_E",
    "Player_InitProperties", "BaseProfileInfo__ctor", "BaseProfileInfo__ctor_3",
    "BaseProfileInfo_ResetMyWeapons", "BaseProfileInfo_ResetMyVehicleSkins", "BaseProfileInfo_RefreshMyShows",
    "BaseProfileInfo_RefreshEmoteSlots", "BaseProfileInfo_ChangeEmoteSlots", "BaseProfileInfo_ResetAllSlots",
    "BaseProfileInfo_RefreshSlots", "UDPClientMessageBase_ReadString", "UDPClientMessageBase_ReadSByte",
    "UDPClientMessageBase_ReadInt16", "UDPClientMessageBase_ReadInt32", "UDPClientMessageBase_ReadInt64",
    "UDPClientMessageBase_ReadByte", "UDPClientMessageBase_ReadUInt16", "UDPClientMessageBase_ReadUInt32",
    "UDPClientMessageBase_ReadUInt64", "UDPClientMessageBase_ReadSingle", "UDPClientMessageBase_ReadDouble",
    "UDPClientMessageBase_ReadBoolean", "UDPClientMessageBase_WriteString",
    "UekDT_u_u0080qUe_u0081m", "UekDT_u__ctor", "UekDT_u_oZhEIs_", "UekDT_u__X_ro_m",
    "UekDT_u_Oku0081dGRK", "UekDT_u__gCn_UL", "UekDT_u_F_jaWu0080K", "UekDT_u__pp_WZU", "UekDT_u_XSkcG_u0080", "UekDT_u_ya__IKa", "aeu007FzaPn_Serialize", "aeu007FzaPn_UnSerialize", "aeu007FzaPn_uP_QRqx", "aeu007FzaPn_PgGZNu0080u", "aeu007FzaPn_WWRxu007FMN", "Su007Fu007FvnjM_GetSubGameType", "Su007Fu007FvnjM_wwlfKuh", "Su007Fu007FvnjM_nf_u0082__p", "Su007Fu007FvnjM_OnSceneLoaded", "pGrcqix_yRquIYz", "pGrcqix_BBYZPMl", "UekDT_u_a_dmXy_", "Su007Fu007FvnjM_Opu007FW_OC", "yOHrnqZ_NzFHsa_", "yOHrnqZ_Opu007FW_OC", "GameFacade_Send", "MatchGameClient_Send", "MatchGameClient_HandleRecvPacket", "MatchGameClient_OnConnected", "UDPClientMessageBase_SerializeMessage", "UDPClientMessageBase_Serialize", "QWiJtu0081D_NfLY_p_", "QWiJtu0081D_mkoTJGP", "QWiJtu0081D_A_CfJMu007F", "QWiJtu0081D_t_eCMcC", "UDPClientMessageBase_UnSerializeMessage", "UDPClientMessageBase_UnSerialize", "UDPClientMessageBase_ReadUInt64", "UDPClientMessageBase_ReadUInt32", "UDPClientMessageBase_ReadUInt16", "UDPClientMessageBase_ReadBoolean", "UDPClientMessageBase_ReadByte", "UDPClientMessageBase_ReadString", "UDPClientMessageBase_ReadInt32", "UDPClientMessageBase_ReadInt64", "i_u0080u0080tuP_UnSerialize", "i_u0080u0080tuP_Serialize", "u007FIJL_UnSerialize", "_xwY__h_UnSerialize", "x_ya_u0080F_UnSerialize", "x_ya_u0080F_Serialize", "_ChdTZA_UnSerialize", "_ChdTZA_Serialize", "My_x_u0081o_UnSerialize", "My_x_u0081o_Serialize", "NaLeUvx_UnSerialize", "NaLeUvx_Serialize", "klifV_T_Serialize", "BaseProfileInfo__ctor", "x_ya_u0080F__ctor", "My_x_u0081o__ctor", "NaLeUvx__ctor", "klifV_T__ctor", "_ChdTZA__ctor", "EfBQTtW_UnSerialize", "FHztu0082I_UnSerialize", "pGrcqix_OnSceneLoaded", "pGrcqix_GetGameType", "pGrcqix_GetSceneName", "pGrcqix_IsOnlineGame", "pGrcqix_u0081_N_uzl", "pGrcqix_u0080ou0080XNUI",
    "uMXDrLu_l__fu0081_J", "uMXDrLu_OnConnected", "uMXDrLu_OnDisconnected", "uMXDrLu_OnSceneLoaded",
    "uMXDrLu_OnAwake", "uMXDrLu_OnPreloadLoaded",
    "uMXDrLu_Mu0081__B_O", "uMXDrLu__rZ_ka_", "uMXDrLu_chtIQ__", "uMXDrLu_Kitxo__",
    "uMXDrLu_OnUpdate", "uMXDrLu_OnFixedUpdate", "uMXDrLu_OnNetworkFixedUpdate",
    "yTXBUny_Oc_rVNO",
    "yTXBUny_u0082nl_A_f", "yTXBUny_xGVLcqT",
    "MatchGameClient__ctor", "MatchGameClient_HandleRecvPacket", "MatchGameClient_Update",
    "MatchGameClient_OnConnected", "MatchGameClient_OnDisconnected", "MatchGameClient_Send",
    "NetworkClient_Send", "NetworkClient_RegisterHandler",
    "NetworkClient_RegisterHandlerSafe", "NetworkMessageDispatcher_RegisterHandler",
    "NetworkMessageDispatcher_Invoke", "NetworkMessageDispatcher_GetCmdType",
    "CameraControllerBase_set_TargetEntity", "CameraControllerBase_Z__jf_X",
    "MatchGame_GetMatch", "MatchGame_RegisterRepEntity", "MatchGame_UnRegisterRepEntity",
    "MatchGame_GetRepEntity", "MatchGame_OnSyncReplicationData", "MatchGame_OnSceneLoaded",
    "ReplicationEntity_OnReplicationBind", "ReplicationEntity_InvokeInitialCallback",
    "COWReplicationEntity_IsLocalEntity", "COWReplicationEntity_RegisterEntity",
    "Player_get_MyFollowCamera", "Player_IsLocalPlayer", "Player_IsLocalPlayer_1", "Player_StartSkyDiving", "yTXBUny_LzK__oY", "lu0080_Ek_l", "UIModelMatch_OnKill", "UIModelMatch_OnKillByZombie", "UIModelMatch_UpdatePVEEmemyKillCount", "UIModelMatch_get_PVEEmemyKillCount", "NetworkAIPawn_Dead", "NetworkAIPawn_TakeDamage", "RobotClient_GameBase_OnMsgJoinMatchRes", "RobotClient_GameBase_OnMsgPlayerJoin", "RobotClient_GameBase_OnMsgPlayerDead", "RobotClient_GameBase_OnMsgBattleStart", "RobotClient_GameBase_OnMsgMatchEnd", "EPPlayerInfo__ctor", "UIModelLogin_ProcessSuccessfulLogin", "UIModelLogin_CreateLoginReqInfoData", "MajorLoginRes_get_account_id",
    "CameraControllerManager_ChangeCamera",
    "CameraControllerManager_GetCameraController", "CameraControllerBase_LateUpdate",
    "ArenaPlayerManager_CreatePlayers", "ArenaPlayerManager_OnUmaDCReady", "ArenaPlayerManager_Start",
    "PlayerNetwork__ctor", "PlayerNetwork_PlayerBaseProfile", "Player_CreatePlayer_1", "Player_InitWhenAvatarReady",
    "GameFacade_CurrentMatch", "GameFacade_CurrentLocalPlayer", "GameFacade_GetLocalPlayerUserID", "GameFacade_IsOnlineGame", "GameFacade_CurrentCameraControllerManager",
    "GameFacade_LoadMPBattleGame", "GameFacade_LoadMPWaitingGame",
    "yOHrnqZ_OnPreloadLoaded", "yOHrnqZ_NzFHsa_", "yOHrnqZ_Opu007FW_OC", "yOHrnqZ_OnSceneLoaded",
    "yTXBUny_Oc_rVNO", "yTXBUny_RPiKu0082qV", "yTXBUny_u0082aSTHWo", "yTXBUny_qAdmgNQ",
    "yTXBUny__Uu0080zkrO", "yTXBUny_PJJPuBJ", "yTXBUny__qKY_eJ",
    "yTXBUny_mU_FmZQ", "yTXBUny_ju007FjS_mZ", "yTXBUny_oV_jiZY",
    "yTXBUny_VK_Yhh_", "yTXBUny_u0082CLTu0082AS", "yTXBUny_RfDF_xP",
    "yTXBUny_pRY__aH", "yTXBUny_xGVLcqT", "yTXBUny_ylXDs__", "yTXBUny_HHJJoMg",
    "yTXBUny_iRcbhbK", "yTXBUny_YsXuP_A", "yTXBUny_u007Fjo_lCT",
    "yTXBUny__Y_epkG", "yTXBUny_p_D__wz", "yTXBUny_r_zu007FmBi",
    "CameraControllerBase_LateUpdate",
    "NetworkIdentity_SetLocalPlayer", "NetworkIdentity_SetNotLocalPlayer",
    "NetworkIdentity_get_isLocalPlayer", "NetworkIdentity_get_hasAuthority",
    "NetworkIdentity_HandleClientAuthority", "NetworkIdentity_OnStartAuthority",
    "NetworkIdentity_OnStopAuthority",
    "ClientScene_CheckForOwner", "ClientScene_OnOwnerMessage",
    "ClientScene_OnClientAuthority", "LocalClient_AddLocalPlayer",
    "NetworkBehaviour_OnStartLocalPlayer", "NetworkBehaviour_OnStartAuthority",
    "NetworkBehaviour_get_isLocalPlayer", "NetworkBehaviour_get_hasAuthority",
    "UekDT_u_dyu0080wQUb",
    "UekDT_u_u007F_u0080__Vr",
    "UekDT_u_qZ_u0080EPq",
    "UekDT_u_au0081u007FW__F",
    "UekDT_u__q_YstJ",
    "UekDT_u_tgzu0080_Cl",
    "UekDT_u_PN_FDGC",
    "UekDT_u_Xbp_j_R",
    "UekDT_u_u007Fu0080jsP_v", "UekDT_u_jju_u007FWs", "PingCounter_PingSent", "PingCounter_PushPingPack", "PingCounter_PushPingValue", "PingCounter_CurrentPingValue", "YNZT_UnSerialize", "YNZT_Serialize",
    "PwddaVy_u0080sHPyNf", "PwddaVy_lqu0080xD_u0082", "PwddaVy_Fnz_HRv",
    "PwddaVy_IKlMmtV", "PwddaVy_mkpFVru0080", "PwddaVy_sWtobIp",
    "wmwzEt_ULCtAoE_get", "wmwzEt_ULCtAoE_set", "wmwzEt_pRnUoFn",
    "iM_O_IKlMmtV", "iM_O_FIDU_BE", "iM_O__gXihjf", "iM_O_u0081fHE__S",
    "iM_O_e_wu0081paA", "iM_O_pza_psT", "iM_O_bdCGuZz", "iM_O_XcAfTu007FZ",
    "iM_O_u0081Ou0082oqcG", "iM_O_TShJE_i", "iM_O_STbErFr", "iM_O_egZfWok",
    "iM_O_DP_ES_C", "iM_O_QGIbeYk", "iM_O_eiBFvfX", "iM_O_mhJE_cz",
    "iM_O_Kp_YEh_", "iM_O_UK__IxR", "iM_O_fMbXNAS", "iM_O_mkMlvyX",
    "iM_O_pIW_au_", "iM_O_FpMrLMy", "iM_O_yJOpyMi", "iM_O_fmCZrAq",
    "iM_O_cK_CKnA", "iM_O_BZuwjCT", "iM_O_uoW__g_", "iM_O_swu0080HUNF",
    "iM_O_pUQFII_", "iM_O_wj_yAu0082t", "iM_O_XDwTKVR", "iM_O_FcdBPPU",
    "iM_O_oZhEIs_", "iM_O_u007FCdTNu0082h", "iM_O_Stu0080DyNz",
    "PlayerNetwork_OnWeaponLift",
    "PlayerNetwork_OnWeaponReloadStarted",
    "PlayerNetwork_OnWeaponReloadFinished",
    "PlayerNetwork_StartFiring",
    "PlayerNetwork_StopFire",
    "PlayerNetwork_TakeDamage",
    "PlayerNetwork_SwapWeapon",
    "PlayerNetwork_SwapWeapon_1",
    "PlayerNetwork_DoUpdateActionState",
    "PlayerNetwork_NotifyServerGotForceSyncState",
    "PlayerNetwork_RequestFoceSyncPosition",
    "PlayerNetwork_TakeHealing",
    "PlayerNetwork_StopCharge",
    "PlayerNetwork_RequestRescureTarget",
    "Player_FullWeaponAmmo",
    "Player_ReloadWeapon",
    "Player_SyncWeaponAmmoInClip",
    "PlayerNetwork_SyncWeaponAmmoInClip",
    "Player_OnPlayerTotalDamageChanged",
    "NetworkAIPawn_TakeDamage",
    "NetworkAIPawn_TakeDamage_1",
    "NetworkAIPawn_Dead",
    "Player_OnKillByZombie",
    "Player_OnPlayerPVEKillCountChanged",
    "Player_OnKillCountChanged",
    "Player_OnKill",
    "Player_Dead",
    "Player_TakeDamage",
    "GSwbdM__UnSerialize",
    "GSwbdM__Serialize",
    "W_ZBMRo_UnSerialize",
    "POau0081VBG_UnSerialize",
    "u0082REOJFd_UnSerialize",
    "HhTcxLg_UnSerialize",
    "jIpQuzy_UnSerialize",
    "VwD_KDZ_UnSerialize",
    "YNZT_UnSerialize",
    "_BB_wuZ_lu0080_Ek_l",
    "BDVMLj__Serialize",
    "BDVMLj__UnSerialize",
    "Zaf_MKF_Serialize",
    "Zaf_MKF_UnSerialize",
    "_C_BTOw_Serialize",
    "_C_BTOw_UnSerialize",
    "hSwTHu007FP_Serialize",
    "hSwTHu007FP_UnSerialize",
}
PREFIXES = ("FollowCamera_", "yTXBUny_", "PlayerNetwork_")
MAX_BODY = 0x8000
DIRECT = {
    "COWReplicationEntity_IsLocalEntity_Helper_015F7330": 0x015F7330,
    "MatchGame_RegisterRepEntity_BindHelper_01AA21EC": 0x01AA21EC,
    "MatchGame_RegisterRepEntity_CollectionHelper_006C03CC": 0x006C03CC,
    "FollowCamera_TargetValidationHelper_023A6C18": 0x023A6C18,
    "FollowCamera_TargetFallbackHelper_017DB310": 0x017DB310,
    "Helper_021F5128": 0x021F5128,
    "MatchGameClient_RecvDecodeHelper_0082DBCC": 0x0082DBCC,
    "MatchGameClient_RecvParseHelper_0082E0E4": 0x0082E0E4,
    "MessageReaderFactory_008DAE68": 0x008DAE68,
    "MessageReaderLookup_00675948": 0x00675948,
    "MessageReaderTypeResolve_006759D0": 0x006759D0,
    "MessageDecodeHelper_00674928": 0x00674928,
    "MessageDecodeHelper_00675D48": 0x00675D48,
    "MessageCreateHelper_01B424D4": 0x01B424D4,
    # Weapon firing / per-projectile and ammo-state investigation.
    "iM_O_Update_IKlMmtV_012098FC": 0x012098FC,
    "iM_O_FIDU_BE_0120AF90": 0x0120AF90,
    "iM_O_bdCGuZz_0120A38C": 0x0120A38C,
    "iM_O_STbErFr_0120C67C": 0x0120C67C,
    "iM_O_u0082_yMz_u0081_0120CB38": 0x0120CB38,
    "iM_O_vu0082GmWJs_0120CF5C": 0x0120CF5C,
    "iM_O_u0081Ou0082oqcG_0120D0A8": 0x0120D0A8,
    "iM_O_oZhEIs__0120D9B0": 0x0120D9B0,
    "iM_O_XcAfTu007FZ_0120E144": 0x0120E144,
    "iM_O_u0081fHE__S_0120F1B8": 0x0120F1B8,
    "iM_O_UogHOzH_0120FCE0": 0x0120FCE0,
    "iM_O_e_wu0081paA_0121018C": 0x0121018C,
    "iM_O__CwzXPO_012104D4": 0x012104D4,
    "iM_O_u0082__kcWR_01210954": 0x01210954,
    "iM_O_uRDndnR_012115B4": 0x012115B4,
    "iM_O_I__vhVQ_01212E24": 0x01212E24,
    "iM_O_sbnAM_Y_01212FE4": 0x01212FE4,
    "iM_O_u007FZaQYJR_012131B8": 0x012131B8,
    "iM_O_Fnz_HRv_01213CD8": 0x01213CD8,
    "iM_O__wicXNG_012142D0": 0x012142D0,
    "iM_O_TShJE_i_012143DC": 0x012143DC,
    "InventoryManager_lu0080_Ek_l": 0x01609608,
    "InventoryManager_KtHWau0081p": 0x01609348,
    "PlayerNetwork_StartFiring": 0x00951D10,
    "PlayerNetwork_UpdateBehavior": 0x00951E9C,
    "PlayerNetwork_SyncWeaponAmmoInClip": 0x0094F808,
    "YNZT_UnSerialize": 0x01EB89F8,
    "YNZT_Serialize": 0x01EB8A68,
    "YNZT_PgGZNu0080u": 0x01EB88AC,
    "YNZT_Zju0081_Ku0080u0081": 0x01EB8918,
}

def walk(node, out):
    if isinstance(node, dict):
        name, address, signature = node.get("name"), node.get("virtualAddress"), node.get("signature")
        if isinstance(name, str) and isinstance(address, str) and isinstance(signature, str):
            try:
                out.append((int(address, 16) & ~1, name, signature, int(address, 16) & 1))
            except ValueError:
                pass
        for value in node.values():
            walk(value, out)
    elif isinstance(node, list):
        for value in node:
            walk(value, out)

def reachable(decoder, code, text_addr, start, end):
    todo = [start]
    seen_blocks = set()
    insns = {}
    while todo:
        pc = todo.pop()
        if pc in seen_blocks or not (start <= pc < end):
            continue
        seen_blocks.add(pc)
        while pc + 4 <= end:
            off = pc - text_addr
            if off < 0 or off + 4 > len(code):
                break
            decoded = next(decoder.disasm(code[off:off+4], pc, count=1), None)
            if decoded is None:
                break
            insns[decoded.address] = decoded
            m = decoded.mnemonic.lower()
            call = m in ("bl", "blx")
            branch = m.startswith("b") and not call
            if branch and decoded.operands and decoded.operands[0].type == 2:
                dest = decoded.operands[0].imm & ~1
                if start <= dest < end and dest not in seen_blocks:
                    todo.append(dest)
                if m == "b":
                    break
            if (m == "bx" and "lr" in decoded.op_str) or (m == "pop" and "pc" in decoded.op_str):
                break
            pc = decoded.address + decoded.size
    return [insns[k] for k in sorted(insns)]

def main(lib_path, metadata_path, output_path, xor_key=0x4B):
    methods = []
    with open(metadata_path, encoding="utf-8") as f:
        walk(json.load(f), methods)
    methods = sorted(set(methods), key=lambda x: (x[0], x[1]))
    with open(lib_path, "rb") as f:
        elf = ELFFile(f)
        sec = elf.get_section_by_name(".text")
        if sec is None:
            raise RuntimeError("ELF .text section missing")
        raw = sec.data()
        text_addr = int(sec["sh_addr"])
    code = bytes(b ^ xor_key for b in raw) if xor_key is not None else raw
    text_end = text_addr + len(code)
    in_text = [m for m in methods if text_addr <= m[0] < text_end]
    by_name = defaultdict(list)
    for m in in_text:
        by_name[m[1]].append(m)
    selected = {}
    for name, entries in by_name.items():
        if name in EXACT or name.startswith(PREFIXES):
            selected[name] = entries[0]
    for name, addr in DIRECT.items():
        if text_addr <= addr < text_end:
            selected[name] = (addr, name, "direct helper address; prototype unknown", 0)
    starts = sorted(set(m[0] for m in in_text))
    method_by_start = {}
    for m in in_text:
        method_by_start.setdefault(m[0], []).append(m)
    decoder_arm = Cs(CS_ARCH_ARM, CS_MODE_ARM + CS_MODE_LITTLE_ENDIAN)
    decoder_thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB + CS_MODE_LITTLE_ENDIAN)
    decoder_arm.detail = True
    decoder_thumb.detail = True
    lines = [
        "1.39 NARROW SPAWN / OWNERSHIP / CAMERA DISASSEMBLY",
        f"ELF .text VA=0x{text_addr:08X}, bytes={len(raw)}, XOR key=0x{xor_key:02X}",
        f"Metadata method entries in .text={len(in_text)}; selected unique names={len(selected)}",
        "NOTE: This is ARM/Thumb disassembly, not source-level decompilation.",
        "Each body is bounded by the next metadata method start and a 0x3000-byte cap.",
        ""
    ]
    target_addrs = {}
    for name, item in sorted(selected.items(), key=lambda kv: (kv[1][0], kv[0])):
        addr, _, signature, thumb = item
        target_addrs[addr] = name
        import bisect
        next_idx = bisect.bisect_right(starts, addr)
        end = starts[next_idx] if next_idx < len(starts) else min(text_end, addr + MAX_BODY)
        end = min(end, addr + MAX_BODY, text_end)
        decoder = decoder_thumb if thumb else decoder_arm
        body = reachable(decoder, code, text_addr, addr, end)
        lines.append(f"## {name} @ 0x{addr:08X} {'THUMB' if thumb else 'ARM'}")
        lines.append(f"signature: {signature}")
        lines.append(f"metadata-bounded range: 0x{addr:08X}..0x{end:08X}; decoded instructions={len(body)}")
        lines.append(f"raw stored bytes (first 32): {raw[addr-text_addr:addr-text_addr+32].hex()}")
        lines.append(f"de-XOR bytes (first 32): {code[addr-text_addr:addr-text_addr+32].hex()}")
        if body:
            for ins in body:
                lines.append(f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}")
        else:
            lines.append("[NO INSTRUCTIONS DECODED: inspect address mapping, mode, XOR key and function boundary]")
        lines.append("")
    # Direct BL/BLX references only to selected targets. This scan is narrow in
    # output and records caller method identity where metadata boundaries allow.
    lines.append("## Direct call references to selected methods")
    target_names = dict(target_addrs)  # address -> method name
    # Decode each metadata-bounded caller body in the relevant production
    # ranges. A linear whole-.text scan can stop at literal pools or mix ARM
    # and Thumb code; bounded reachable decoding avoids that failure mode.
    caller_ranges = (
        (0x008D0000, 0x00960000),  # Player / PlayerNetwork
        (0x00A70000, 0x00A80000),  # QWiJtu identity helpers
        (0x00AB0000, 0x00AF0000),  # UekDT / session handlers
        (0x00E50000, 0x00E70000),  # yTXBUny match object
        (0x01000000, 0x01010000),  # Player.CreatePlayer
        (0x011D0000, 0x011E3000),  # FollowCamera
        (0x015F0000, 0x015F9000),  # GameFacade
        (0x017C0000, 0x017E0000),  # camera / replication
        (0x01D00000, 0x01D10000),  # MatchGame
        (0x01EFA000, 0x01F00000),  # ArenaPlayerManager
        (0x021F0000, 0x02200000),  # MatchGameClient
        (0x011D0000, 0x01217000),  # weapon firing/reload/ammo state
        (0x015F0000, 0x01610000),  # inventory manager and weapon item state
        (0x00AC0000, 0x00AE0000),  # UekDT ammo-sync dispatch
    )
    import bisect
    emitted = set()
    relevant_starts = [
        a for a in starts
        if any(lo <= a < hi for lo, hi in caller_ranges)
    ]
    for addr in relevant_starts:
        entries = method_by_start.get(addr, [])
        if not entries:
            continue
        _, caller_name, _, thumb = entries[0]
        next_idx = bisect.bisect_right(starts, addr)
        body_end = starts[next_idx] if next_idx < len(starts) else min(text_end, addr + MAX_BODY)
        body_end = min(body_end, addr + MAX_BODY, text_end)
        decoder = decoder_thumb if thumb else decoder_arm
        for ins in reachable(decoder, code, text_addr, addr, body_end):
            if ins.mnemonic.lower() not in ("bl", "blx", "b"):
                continue
            if not ins.operands or ins.operands[0].type != 2:
                continue
            dest = ins.operands[0].imm & ~1
            if dest not in target_names:
                continue
            key = (ins.address, addr, dest)
            if key in emitted:
                continue
            emitted.add(key)
            lines.append(
                f"0x{ins.address:08X}: {ins.mnemonic} {caller_name} @ 0x{addr:08X} "
                f"-> {target_names[dest]} @ 0x{dest:08X}"
            )
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {output_path}: {len(selected)} selected methods, {len(in_text)} metadata method entries")

if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit("usage: disassemble_139_narrow.py libil2cpp.so metadata.json output.txt [xor_key]")
    key = int(sys.argv[4], 0) if len(sys.argv) == 5 else 0x4B
    main(sys.argv[1], sys.argv[2], sys.argv[3], key)
