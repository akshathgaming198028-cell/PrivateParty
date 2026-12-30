#!/usr/bin/env python3
"""Fast ARM32 call-site trace for the 1.39 FPS startup arbitration."""
import bisect
import json
import struct
import sys
from collections import defaultdict

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile

XOR_KEY = 0x4B
TARGET_NAMES = (
    "COWGameEntry_Awake",
    "GameSettingData_SetHighFPSSetting",
    "GameFacade_SetFrameRate",
    "GameSettingData_IsHighFramerate",
    "GameSettingData_HasHighFPSSetting",
    "GameSettingData_GetHighFPSSetting",
    "UISettingController_OnUIInit",
    "UISettingController__OnUIInit_m__3",
    "UISettingToggleGroup_OnValueChange",
    "UISettingToggleGroup_SetToggleValue",
    "UISettingController__OnUIInit_m__E",
    "UISettingController_OnQualityChange",
    "UISettingToggleGroup_Awake",
    "UISettingToggleGroup_OnEnable",
    "UISettingToggleGroup_SetTogglesGroup",
    "UIToggle_set_value",
        "PlayerPrefsUtil_GetInt",
        "PlayerPrefsUtil_SetInt",
        "PlayerPrefsUtil_HasKey",
        "PlayerPrefsUtil_GenKeyWithUserPrefix",
        "PlayerPrefsUtil__cctor",
        "UIModelLogin_ProcessSuccessfulLogin",
        "UIModelLogin_ProcessMiddleLoginRes",
        "UIModelLogin_ProcessLastLoginRes",
        "UIModelLogin_OnLoginSDK_Garena_Success",
        "LoginRes_get_account_id",
        "MajorLoginRes_get_account_id",
        "GameFacade_get_CurrentUser",
        "GameFacade_get_UserInfo",
        "GameFacade_get_UserData",
        "UserInfo_get_uid",
        "UserInfo_get_UID",
        "UserInfo_get_UserID",
        "UserInfo_get_UserId",
        "PlayerPrefs_SetInt",
        "PlayerPrefs_GetInt",
        "PlayerPrefs_HasKey",
        "PlayerPrefsUtil_SetString",
        "PlayerPrefsUtil_SetInt",
        "GameSettingData_GetQuality",
        "GameSettingData_SetQuality",
        "GameConfig_get_DisplayDebugInfo",
        "GameConfig_get_ShowDebugInfo",
        "UIDebugInfoController_OnUIInit",
        "HUDFPS_Start",
        "HUDFPS_Update",
        "FPSCounter_Awake",
        "FPSCounter_Start",
        "FPSCounter_Update",
        "FPSCounter_GetCurrentFPS",
    "UIToggle_Set",
    "UIToggle_OnClick",
    "UIToggle_Start",
    "UIToggle_OnEnable",
)

def sign_extend_24(value):
    return value - 0x1000000 if value & 0x800000 else value

def main(elf_path, metadata_path, output_path):
    with open(metadata_path, encoding="utf-8") as f:
        metadata = json.load(f)
    definitions = metadata["addressMap"]["methodDefinitions"]
    by_name = defaultdict(list)
    method_rows = []
    for item in definitions:
        try:
            address = int(item["virtualAddress"], 16) & ~1
        except (KeyError, TypeError, ValueError):
            continue
        name = item.get("name", "")
        method_rows.append((address, name, item.get("signature", "")))
        by_name[name].append(address)
    method_rows.sort()
    starts = sorted(set(row[0] for row in method_rows))
    name_at = {}
    for address, name, _ in method_rows:
        name_at.setdefault(address, name)

    with open(elf_path, "rb") as f:
        elf = ELFFile(f)
        section = elf.get_section_by_name(".text")
        if section is None:
            raise RuntimeError("ELF has no .text section")
        text_address = int(section["sh_addr"])
        raw = section.data()
        load_segments = [(int(seg["p_vaddr"]), int(seg["p_filesz"]), seg.data()) for seg in elf.iter_segments() if seg["p_type"] == "PT_LOAD"]
    code = bytes(b ^ XOR_KEY for b in raw)
    decoder = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    decoder.detail = True

    targets = {}
    for name in TARGET_NAMES:
        candidates = by_name.get(name, [])
        if candidates:
            targets[name] = candidates[0]

    calls = defaultdict(list)
    # Scan 4-byte aligned ARM words for immediate BL and B branches.
    # B is included because SetHighFPSSetting tail-calls SetFrameRate.
    for offset, (word,) in enumerate(struct.iter_unpack("<I", code[:len(code) // 4 * 4])):
        opcode = word & 0x0F000000
        if opcode not in (0x0A000000, 0x0B000000):
            continue
        imm = sign_extend_24(word & 0x00FFFFFF)
        callsite = text_address + offset * 4
        destination = (callsite + 8 + (imm << 2)) & 0xFFFFFFFF
        branch_kind = "BL" if opcode == 0x0B000000 else "B/tail"
        for name, address in targets.items():
            if destination == address:
                index = bisect.bisect_right(starts, callsite) - 1
                caller_start = starts[index] if index >= 0 else text_address
                caller_name = name_at.get(caller_start, "unknown")
                calls[name].append((callsite, caller_start, caller_name, branch_kind))

    def disassemble_range(start, end):
        # Follow reachable ARM basic blocks so inline literal pools are not
        # mistaken for instructions and later callback setup is not skipped.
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
                offset = address - text_address
                if offset < 0 or offset + 4 > len(code):
                    break
                batch = list(decoder.disasm(code[offset:offset + 4], address, count=1))
                if not batch:
                    break
                ins = batch[0]
                decoded[ins.address] = ins
                next_address = ins.address + ins.size
                mnemonic = ins.mnemonic.lower()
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
                address = next_address
        return [decoded[key] for key in sorted(decoded)]

    lines = [
        "PrivateParty 1.39 FPS startup caller trace",
        f".text VA=0x{text_address:08X}, bytes={len(code)}, XOR=0x{XOR_KEY:02X}",
        "Call references are ARM-state B/BL immediate matches; Thumb/indirect calls are outside this scan.",
        "",
        "## Target method entries",
    ]
    for name in TARGET_NAMES:
        address = targets.get(name)
        lines.append(f"- {name}: " + (f"0x{address:08X}" if address else "NOT FOUND"))

    lines.append("")
    lines.append("## Direct caller inventory")
    for target_name in ("GameFacade_SetFrameRate", "GameSettingData_SetHighFPSSetting", "PlayerPrefsUtil_SetInt", "PlayerPrefsUtil_GetInt", "PlayerPrefsUtil_HasKey", "PlayerPrefsUtil_GenKeyWithUserPrefix"):
        target = targets.get(target_name)
        refs = calls.get(target_name, [])
        lines.append(f"### {target_name} @ 0x{target:08X}: {len(refs)} direct branch caller(s)" if target else f"### {target_name}: target missing")
        for callsite, caller_start, caller_name, branch_kind in refs:
            lines.append(f"- {branch_kind} callsite=0x{callsite:08X}; caller={caller_name} @ 0x{caller_start:08X}")

    lines.append("")
    lines.append("## Relevant method disassembly")
    for name in TARGET_NAMES:
        start = targets.get(name)
        if start is None:
            continue
        idx = bisect.bisect_right(starts, start)
        end = starts[idx] if idx < len(starts) else min(text_address + len(code), start + 0x2000)
        end = min(end, start + 0x3000)
        lines.append(f"### {name} @ 0x{start:08X} (next metadata method boundary 0x{end:08X})")
        for ins in disassemble_range(start, end):
            lines.append(f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}".rstrip())
        lines.append("")

    lines.append("## PC-relative literal values in key/login methods")
    for target_name in ("PlayerPrefsUtil_GenKeyWithUserPrefix", "PlayerPrefsUtil__cctor", "UIModelLogin_ProcessSuccessfulLogin"):
        start = targets.get(target_name)
        if start is None:
            continue
        idx = bisect.bisect_right(starts, start)
        end = starts[idx] if idx < len(starts) else min(text_address + len(code), start + 0x3000)
        end = min(end, start + 0x3000)
        lines.append(f"### {target_name} @ 0x{start:08X}")
        for ins in disassemble_range(start, end):
            if ins.mnemonic.lower() != "ldr" or not ins.operands or ins.operands[1].type != 3:
                continue
            mem = ins.operands[1].mem
            if mem.base != 11:  # ARM PC register
                continue
            literal_va = (ins.address + 8 + mem.disp) & 0xFFFFFFFF
            literal_off = literal_va - text_address
            if literal_off < 0 or literal_off + 4 > len(code):
                continue
            value = struct.unpack_from("<I", code, literal_off)[0]
            detail = f"literal@0x{literal_va:08X}=0x{value:08X}"
            if target_name in ("PlayerPrefsUtil_GenKeyWithUserPrefix", "PlayerPrefsUtil__cctor") and value < 0x02000000:
                got_base = 0x0011A73C
                data_va = (ins.address + 8 + value + got_base) & 0xFFFFFFFF
                data_value = None
                for segment_va, segment_size, segment_data in load_segments:
                    if segment_va <= data_va and data_va + 4 <= segment_va + segment_size:
                        data_value = struct.unpack_from("<I", segment_data, data_va - segment_va)[0]
                        break
                detail += f"; GOT-base+PC address=0x{data_va:08X}"
                if data_value is not None:
                    detail += f"; word=0x{data_value:08X}"
            lines.append(f"0x{ins.address:08X}: {ins.op_str} ; {detail}")
        lines.append("")

    lines.append("## Call-site register context")
    for target_name in ("GameFacade_SetFrameRate", "GameSettingData_SetHighFPSSetting"):
        for callsite, caller_start, caller_name, branch_kind in calls.get(target_name, []):
            lines.append(f"### {target_name}: {branch_kind} 0x{callsite:08X} from {caller_name} @ 0x{caller_start:08X}")
            for ins in disassemble_range(max(caller_start, callsite - 32), callsite + 4):
                lines.append(f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}".rstrip())
            lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {output_path}; targets={len(targets)}; SetFrameRate branch callers={len(calls.get('GameFacade_SetFrameRate', []))}; SetHighFPSSetting branch callers={len(calls.get('GameSettingData_SetHighFPSSetting', []))}")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: trace_139_fps_callers.py libil2cpp.v7a.so metadata.json output.txt")
    main(*sys.argv[1:])
