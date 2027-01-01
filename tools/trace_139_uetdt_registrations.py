#!/usr/bin/env python3
"""Resolve UekDT's generic UDP handler registrations for the 1.39 ARMv7 build.

The code segment is bytewise XOR 0x4B in the Research artifact. This script
emulates only the straight-line register setup around delegate creation and
NetworkClient_1.RegisterHandler calls; it does not execute the target binary.
"""
import json
import re
import sys
from collections import defaultdict
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile

START = 0x00AD886C       # UekDT_u_oZhEIs_
END = 0x00ADEED4
DELEGATE_ALLOC = 0x02608C74
DELEGATE_CREATE = 0x022D79E8
REGISTER_HANDLER = 0x01BACCA8
XOR_KEY = 0x4B

def collect_methods(node, out):
    if isinstance(node, dict):
        name, va = node.get("name"), node.get("virtualAddress")
        if isinstance(name, str) and isinstance(va, str):
            try:
                out.setdefault(int(va, 16) & ~1, []).append(name)
            except ValueError:
                pass
        for value in node.values():
            collect_methods(value, out)
    elif isinstance(node, list):
        for value in node:
            collect_methods(value, out)

def main(binary, metadata, output):
    methods = {}
    with open(metadata, encoding="utf-8") as f:
        metadata_obj = json.load(f)
        collect_methods(metadata_obj, methods)
    # MethodInfo pointers are file-backed in metadata even when the runtime
    # delegate's raw method-pointer table is not. Resolve the MethodInfo name
    # back to the code RVA so handler identity is still auditable.
    method_info_names = {}
    for item in metadata_obj.get("addressMap", {}).get("methodInfoPointers", []):
        try:
            method_info_names[int(item["virtualAddress"], 16)] = item["name"]
        except (KeyError, TypeError, ValueError):
            continue
    name_to_va = defaultdict(list)
    for va, names in methods.items():
        for name in names:
            if not name.endswith("__MethodInfo"):
                name_to_va[name].append(va)

    with open(binary, "rb") as stream:
        elf = ELFFile(stream)
        text = elf.get_section_by_name(".text")
        if text is None:
            raise RuntimeError("ELF .text missing")
        text_va = int(text["sh_addr"])
        text_size = int(text["sh_size"])
        text_off = int(text["sh_offset"])
        stream.seek(text_off)
        encoded_text = stream.read(text_size)
        decoded_text = bytes(b ^ XOR_KEY for b in encoded_text)
        segments = []
        for seg in elf.iter_segments():
            if seg["p_type"] == "PT_LOAD":
                segments.append((int(seg["p_vaddr"]), int(seg["p_filesz"]), int(seg["p_offset"])))
        stream.seek(0)
        file_data = stream.read()

        def read32(va):
            if not isinstance(va, int):
                return None
            if text_va <= va and va + 4 <= text_va + text_size:
                off = va - text_va
                return int.from_bytes(decoded_text[off:off+4], "little")
            for pva, psize, poff in segments:
                if pva <= va and va + 4 <= pva + psize:
                    off = poff + va - pva
                    raw = file_data[off:off+4]
                    return int.from_bytes(raw, "little") if len(raw) == 4 else None
            return None

    code = decoded_text[START-text_va:END-text_va]
    decoder = Cs(CS_ARCH_ARM, CS_MODE_ARM + CS_MODE_LITTLE_ENDIAN)
    decoder.detail = True
    insns = list(decoder.disasm(code, START))

    regs = {f"r{i}": None for i in range(13)}
    regs["pc"] = None
    delegate_targets = {}
    next_delegate = 1
    registrations = []
    pending_delegate = None
    last_handler_load = None

    def reg(name):
        return regs.get(name.lower())

    def setreg(name, value):
        regs[name.lower()] = value

    def literal_addr(ins, disp):
        return (ins.address + 8 + disp) & 0xFFFFFFFF

    for ins in insns:
        mnem = ins.mnemonic.lower()
        op = ins.op_str.strip()

        if mnem == "ldr":
            mm = re.match(r"^(r\d+),\s*\[pc,\s*#(-?(?:0x[0-9a-f]+|\d+))\]$", op)
            if mm:
                dst = mm.group(1)
                disp = int(mm.group(2), 0)
                setreg(dst, read32(literal_addr(ins, disp)))
                continue
            mm = re.match(r"^(r\d+),\s*\[(r\d+)(?:,\s*(r\d+))?(?:,\s*lsl\s*#(\d+))?(?:,\s*#(-?(?:0x[0-9a-f]+|\d+)))?\]$", op)
            if mm:
                dst, base, index, shift, disp = mm.groups()
                b = reg(base)
                i = reg(index) if index else 0
                d = int(disp, 0) if disp else 0
                if isinstance(b, int) and isinstance(i, int):
                    addr = (b + (i << int(shift or 0)) + d) & 0xFFFFFFFF
                    value = read32(addr)
                    setreg(dst, value)
                    if dst == "r0" and base == "r1" and index == "r4":
                        last_handler_load = {"table_address": addr, "method_info_ptr": value, "r1": b, "r4": i}
                    if dst == "r7" and base == "r0":
                        last_handler_load = {"method_info_ptr": b, "handler_method_ptr": value, "table_trace": last_handler_load}
                else:
                    setreg(dst, None)
                continue

        if mnem == "add":
            mm = re.match(r"^(r\d+),\s*pc,\s*(r\d+)$", op)
            if mm:
                dst, src = mm.groups()
                val = reg(src)
                setreg(dst, ((ins.address + 8) + val) & 0xFFFFFFFF if isinstance(val, int) else None)
                continue
            mm = re.match(r"^(r\d+),\s*(r\d+),\s*(r\d+)(?:,\s*lsl\s*#(\d+))?$", op)
            if mm:
                dst, a, b, shift = mm.groups()
                av, bv = reg(a), reg(b)
                setreg(dst, ((av + (bv << int(shift or 0))) & 0xFFFFFFFF) if isinstance(av, int) and isinstance(bv, int) else None)
                continue

        if mnem == "mov":
            mm = re.match(r"^(r\d+),\s*(r\d+)$", op)
            if mm:
                setreg(mm.group(1), reg(mm.group(2)))
                continue
            mm = re.match(r"^(r\d+),\s*#(0x[0-9a-f]+|\d+)$", op)
            if mm:
                setreg(mm.group(1), int(mm.group(2), 0))
                continue

        if mnem in ("movw", "movt"):
            mm = re.match(r"^(r\d+),\s*#(0x[0-9a-f]+|\d+)$", op)
            if mm:
                dst, imm = mm.groups()
                val = int(imm, 0)
                old = reg(dst) if isinstance(reg(dst), int) else 0
                setreg(dst, ((old & 0xFFFF0000) | val) if mnem == "movw" else ((old & 0xFFFF) | (val << 16)))
                continue

        if mnem in ("bl", "blx"):
            target = None
            if ins.operands and ins.operands[0].type == 2:
                target = ins.operands[0].imm & ~1
            if target == DELEGATE_ALLOC:
                token = 0xD0000000 + next_delegate
                next_delegate += 1
                setreg("r0", token)
            elif target == DELEGATE_CREATE:
                token = reg("r0")
                method_ptr = reg("r2")
                method_info = reg("r3")
                if isinstance(token, int):
                    delegate_targets[token] = (method_ptr, method_info, ins.address, last_handler_load)
                # Delegate.CreateDelegate returns the delegate object in r0.
                setreg("r0", token)
            elif target == REGISTER_HANDLER:
                cmd = reg("r1")
                delegate = reg("r2")
                generic_method_info = reg("r3")
                method_ptr, handler_info, create_site, pointer_trace = delegate_targets.get(delegate, (None, None, None, None))
                names = methods.get(method_ptr & ~1, []) if isinstance(method_ptr, int) else []
                resolved_info_ptr = handler_info if isinstance(handler_info, int) else None
                if resolved_info_ptr is None and isinstance(pointer_trace, dict):
                    resolved_info_ptr = pointer_trace.get("method_info_ptr")
                info_name = method_info_names.get(resolved_info_ptr) if isinstance(resolved_info_ptr, int) else None
                info_method_name = info_name[:-len("__MethodInfo")] if isinstance(info_name, str) and info_name.endswith("__MethodInfo") else None
                info_method_vas = name_to_va.get(info_method_name, []) if info_method_name else []
                registrations.append({
                    "site": ins.address, "command": cmd, "delegate": delegate,
                    "handler_method_ptr": method_ptr, "handler_method_names": names,
                    "handler_method_info": resolved_info_ptr,
                    "handler_method_info_name": info_name,
                    "handler_method_info_target_vas": info_method_vas,
                    "delegate_create_site": create_site,
                    "register_generic_method_info": generic_method_info,
                    "pointer_trace": pointer_trace,
                })
                for r in ("r0", "r1", "r2", "r3"):
                    setreg(r, None)
            else:
                # AAPCS caller-saved registers; callee-saved r4-r11 survive.
                for r in ("r0", "r1", "r2", "r3", "r12"):
                    setreg(r, None)
            continue

        # Most remaining instructions do not affect the small tracked register
        # subset. Branches are not executed; this linear trace follows the
        # sequential registration table in the method body.

    lines = [
        "UekDT 1.39 UDP handler registration trace",
        f"binary .text VA=0x{text_va:08X}, size=0x{text_size:X}, XOR=0x{XOR_KEY:02X}",
        f"method range 0x{START:08X}..0x{END:08X}",
        f"register calls resolved={len(registrations)}",
        "Note: command IDs are recovered from the registration callsites. Handler pointers are resolved only if their static metadata pointer chain is file-backed and readable.",
        "PT_LOAD segments: " + ", ".join(f"0x{a:08X}..0x{a+b:08X}" for a,b,_ in segments),
        ""
    ]
    for row in registrations:
        ptr = row["handler_method_ptr"]
        ptr_s = f"0x{ptr:08X}" if isinstance(ptr, int) else "UNRESOLVED"
        names = ", ".join(row["handler_method_names"]) or "no exact metadata-name match"
        info_vas = ",".join(f"0x{x:08X}" for x in row["handler_method_info_target_vas"]) or "UNRESOLVED"
        lines.append(
            f"cmd={row['command']} call=0x{row['site']:08X} "
            f"delegate_create=0x{row['delegate_create_site']:08X} "
            f"handler={ptr_s} [{names}] "
            f"handler_method_info={row['handler_method_info']} "
            f"method_info_name={row['handler_method_info_name']} "
            f"method_info_code_rva={info_vas} "
            f"register_method_info={row['register_generic_method_info']} "
            f"pointer_trace={row['pointer_trace']}"
        )
    with open(output, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Resolved {len(registrations)} handler registration calls")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: trace_139_uetdt_registrations.py libil2cpp.so metadata.json output.txt")
    main(sys.argv[1], sys.argv[2], sys.argv[3])
