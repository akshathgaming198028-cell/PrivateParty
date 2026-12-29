#!/usr/bin/env python3
"""Disassemble selected 1.39 IL2CPP methods and find direct BL callers."""
import json
import sys
from collections import defaultdict

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile

TARGETS = [
    "GameFacade_CurrentLocalPlayer",
    "LobbyServiceConnectionHandler_OnMsgMatchMakingSussNtf",
    "LobbyServiceConnectionHandler_OnMsgMatchMakingStartNtf",
    "MatchmakingSussNtf_get_prepare_token",
    "MatchmakingSussNtf_get_sleep_ms",
    "MatchmakingSussNtf_get_map_id",
    "MatchmakingSussNtf_get_game_mode",
    "MatchmakingSussNtf_get_match_mode",
    "Player_CreatePlayer_1",
    "Player_IsLocalPlayer",
    "Player_IsLocalPlayer_1",
    "PlayerNetwork_SetIsInWaitingRoom",
    "PlayerNetwork_SyncStateWithServer",
    "PlayerNetwork_UpdateKinematics",
    "PlayerNetwork_ReviveInitMotionState",
    "Player_ReviveInitMotionState",
    "PlayerSpawnRegion__ctor",
    "PlayerSpawnPoint__ctor",
    "PlayerRoundSpawnPoints__ctor",
    "WaitingResponseHandler_Init",
    "UILoginController_GetResourceID",
    "UILoginController_InitLoginButtons",
    "UIDebugInfoController_GetResourceID",
    "UIDebugInfoController_OnUIInit",
    "UIDebugInfoController_OnUIDestory",
    "UIDebugInfoController_OnDebugInfoClick",
    "UIDebugInfoController_OnTestChangeClothCheckBox",
    "UIDebugLoginController_GetResourceID",
    "UIDebugLoginController_OnUIInit",
    "UIDebugLoginController_RefreshViewData",
    "UIDebugLoginController_OnUIDestroy",
    "UIDebugLoginController_OnConfirmClick",
    "UIDebugSettingView_OnInit",
    "UIModelLogin_RequestLogin",
    "UIModelLogin_CreateLoginReqInfoData",
    "UIModelLogin_ProcessSuccessfulLogin",
    "UIModelLogin_RequestPlatformRegister",
    "UIModelLogin_RequestPlatformRegister_c_AnonStorey2___m__0",
    "UIModelLogin_RequestPlatformRegister_c_AnonStorey2_RequestPlatformRegister_c_AnonStorey3___m__0",
    "UIModelLogin_RequestPlatformRegister_c_AnonStorey2_RequestPlatformRegister_c_AnonStorey3___m__1",
    "PlatformRegisterReq_set_nickname",
    "PlatformGuestBindReq__ctor",
    "UIModelInventory_RequestBackpack",
    "UIModelInventory_ChooseLoadOut",
    "UIModelInventory_UpdateBackPackInfo",
    "UIModelCollection_RequestBackpackCollection",
    "UIModelGacha_RequestGachaInfoRes",
    "UIModelGacha_RequestGachaDescRes",
    "UIModelGacha_Purchase",
    "UIModelGacha_ExchangeGachaExtraReward",
    "UIModelGacha_RequestGachaInfoRes",
    "UIModelGacha_RequestGachaDescRes",
    "UIModelGacha_Purchase",
    "UIModelGacha_ExchangeGachaExtraReward",
    "UIModelInventory_RequestBackpack",
    "UIModelInventory_ChooseLoadOut",
    "UIModelInventory_UpdateBackPackInfo",
    "UIModelCollection_RequestBackpackCollection",
]

def walk(node, out):
    if isinstance(node, dict):
        name, address, signature = node.get("name"), node.get("virtualAddress"), node.get("signature")
        if isinstance(name, str) and isinstance(address, str) and isinstance(signature, str):
            try: out.append((int(address, 16) & ~1, name, signature))
            except ValueError: pass
        for value in node.values(): walk(value, out)
    elif isinstance(node, list):
        for value in node: walk(value, out)

def main(lib_path, metadata_path, output_path, xor_key=0x4B):
    methods=[]
    walk(json.load(open(metadata_path, encoding="utf-8")), methods)
    methods=sorted(set(methods))
    with open(lib_path, "rb") as f:
        elf=ELFFile(f)
        text=elf.get_section_by_name(".text")
        if text is None: raise RuntimeError("ELF has no .text section")
        code=text.data()
        text_addr=text["sh_addr"]
        text_end=text_addr+len(code)
    in_text=[m for m in methods if text_addr <= m[0] < text_end]
    by_name=defaultdict(list)
    for m in in_text: by_name[m[1]].append(m)
    targets={}
    for name in TARGETS:
        matches=by_name.get(name,[])
        if matches: targets[name]=matches[0][0]
    thumb=Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm=Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    thumb.detail=True
    arm.detail=True
    lines=["# 1.39 ARM32 disassembly and direct-call xrefs",
           f".text: 0x{text_addr:08X}–0x{text_end:08X} ({len(code)} bytes)",
           f"Method entries indexed: {len(in_text)}",""]
    for name,address in targets.items():
        offset=address-text_addr
        chunk=code[offset:min(len(code),offset+256)]
        lines += [f"## {name} @ 0x{address:08X}",
                  "### Thumb decode"]
        for ins in list(thumb.disasm(chunk,address))[:40]:
            lines.append(f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}")
        lines += ["","### ARM decode"]
        for ins in list(arm.disasm(chunk,address))[:40]:
            lines.append(f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}")
        lines.append("")
    # Scan the decrypted Thumb text for direct BL/BLX references.
    target_by_addr={addr:name for name,addr in targets.items()}
    xrefs=defaultdict(list)
    for decoder in (thumb, arm):
        for ins in decoder.disasm(code,text_addr):
            if ins.mnemonic not in ("bl","blx") or not ins.operands:
                continue
            op=ins.operands[0]
            if op.type==2:
                dest=op.imm & ~1
                if dest in target_by_addr:
                    xrefs[target_by_addr[dest]].append((ins.address,ins.mnemonic,ins.op_str))
    lines += ["## Direct call references"]
    for name,address in targets.items():
        refs=xrefs.get(name,[])
        lines.append(f"### {name} @ 0x{address:08X}: {len(refs)} direct call(s)")
        for src,mnemonic,op_str in refs[:80]:
            lines.append(f"- 0x{src:08X}: {mnemonic} {op_str}")
    open(output_path,"w",encoding="utf-8").write("\n".join(lines)+"\n")
    print(f"Disassembled {len(targets)} targets; indexed {len(in_text)} method entries")

if __name__=="__main__":
    args=sys.argv[1:]\n    key=int(args[3],0) if len(args)>3 else 0x4B\n    main(*args[:3], xor_key=key)
