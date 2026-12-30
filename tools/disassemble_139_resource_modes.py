#!/usr/bin/env python3
"""Compare ARM and Thumb decoding for exact 1.39 resource-loader method ranges."""
import sys
import struct
from io import BytesIO
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN, CS_OP_MEM, CS_OP_IMM
from capstone.arm_const import ARM_REG_PC
from elftools.elf.elffile import ELFFile

METHODS = [
    ("ConfigDataManager.LoadCsvText", 0x020588B4, 0x02058B50),
    ("ResourceManager.GetResource", 0x01ABA538, 0x01ABA660),
    ("ResourceManager.GetResourceInternal", 0x01AB9BBC, 0x01ABA300),
    ("ResourceManager.GetResourceInternalFull", 0x01ABACCC, 0x01ABB1B8),
    ("ResourceManager.ParseResourceConf", 0x01ABDCB8, 0x01ABEEF4),
    ("ResourceConfig.GetPath", 0x01ABA660, 0x01ABA984),
    ("ResourceManager.LoadAssetBundleFromCache", 0x01ABB900, 0x01ABBA10),
    ("ResourceManager.GetResourceIDByName", 0x01ABCBA0, 0x01ABCFF8),
    ("ResourceManager.GetResourceAbName", 0x01ABA450, 0x01ABA538),
    ("ResourceManager.AddResourceMapping", 0x01AB9710, 0x01AB9BBC),
    ("ResourceManager.AddResourceAnoymousMapping", 0x01AB99FC, 0x01AB9B14),
    ("ResourceManager.SwapAndReleaseAnoymousMappingTmp", 0x01AB9B14, 0x01AB9BBC),
    ("ResDecryption.Decryption", 0x01AA2B74, 0x01AA314C),
    ("ResourceManager.GetResource_1", 0x01ABABE4, 0x01ABACCC),
    ("ResourceManager.InitResFieldsDict", 0x01ABDB48, 0x01ABDCB8),
    ("ResourceManager.parseResourceTag", 0x01ABCFF8, 0x01ABD7D0),
    ("ResourceManager.parseAndAddResourceMapping", 0x01ABD7D0, 0x01ABDA68),
    ("ResourceManager.AddResconfDependenciesInNeed", 0x01ABEEF4, 0x01ABF22C),
    ("TextAsset.get_bytes", 0x0231584C, 0x023158E4),
    ("AssetBundle.LoadAsset", 0x01F49934, 0x01F49A08),
    ("AssetBundle.LoadAllAssets", 0x01F49EB8, 0x01F49F84),
    ("Resources.Load", 0x023B63A8, 0x023B6474),
    ("ResDecryption..cctor", 0x01AA314C, 0x01AA31EC),
    ("ResourceManager.GetResFieldInfoByName", 0x01ABDA68, 0x01ABDB48),
    ("Key.get_Keys_impl", 0x021F2154, 0x021F2168),
    ("Key.get_InitVectorKeys", 0x021F2280, 0x021F2330),
    ("Key.get_Keys_thunk", 0x021F2330, 0x021F23C0),
    ("Key..cctor", 0x021F2B50, 0x021F2C64),
    ("Key.get_Keys_shared_impl_target", 0x01D16D7C, 0x01D17100),
    ("Key.shared_tailcall_target", 0x021E8718, 0x021E87D0),
    ("KeyHelper_EncodingGetBytes", 0x02618BE4, 0x02618C74),
    ("KeyHelper_EncodingToString", 0x02618C74, 0x02618D20),
    ("ResEncryption.Encryption", 0x01AA5368, 0x01AA598C),
    # Known ARM-state controls from the already verified 1.39 disassembly.
    ("CONTROL.GameFacade.SetFrameRate", 0x015FA1AC, 0x015FA2A4),
    ("CONTROL.COWGameEntry.Awake", 0x01E3CE54, 0x01E3D9D4),
]

def main(path, out):
    file_data = open(path, "rb").read()
    elf = ELFFile(BytesIO(file_data))
    sec = elf.get_section_by_name(".text")
    if sec is None:
        raise RuntimeError("missing .text")
    text_addr = int(sec["sh_addr"])
    raw = sec.data()
    code = bytes(b ^ 0x4B for b in raw)
    segments = []
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD":
            segments.append((int(seg["p_vaddr"]), int(seg["p_filesz"]), int(seg["p_offset"])))
    def read_va(addr, size=16):
        for va, filesz, off in segments:
            if va <= addr and addr + size <= va + filesz:
                start = off + addr - va
                blob = file_data[start:start+size]
                if text_addr <= addr and addr + size <= text_addr + len(code):
                    blob = bytes(b ^ 0x4B for b in blob)
                return blob
        return None
    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm.detail = True
    arm.skipdata = True
    thumb.skipdata = True
    lines = [f".text 0x{text_addr:08X}–0x{text_addr+len(code):08X}; XOR=0x4B"]
    lines.append("-- ELF load segments --")
    for va, filesz, off in segments:
        lines.append(f"PT_LOAD VA=0x{va:08X}..0x{va+filesz:08X} fileoff=0x{off:X} filesz=0x{filesz:X}")
    lines.append("-- ELF data sections --")
    for secx in elf.iter_sections():
        if secx.name in (".data", ".bss", ".got", ".got.plt", ".data.rel.ro", ".rel.dyn", ".rela.dyn"):
            lines.append(f"{secx.name}: VA=0x{int(secx['sh_addr']):08X} size=0x{int(secx['sh_size']):X} type={secx['sh_type']}")
    # ARM literal-pool references in Key and decryption methods.
    lines.append("-- Key/crypto PC-relative literal references --")
    for name, start, end in METHODS:
        if not any(t in name for t in ("Key.", "ResDecryption", "ResEncryption")):
            continue
        chunk = code[start-text_addr:end-text_addr]
        for ins in arm.disasm(chunk, start):
            if ins.mnemonic != "ldr" or len(ins.operands) < 2:
                continue
            op = ins.operands[1]
            if op.type == CS_OP_MEM and op.mem.base == ARM_REG_PC and op.mem.index == 0:
                lit = (ins.address + 8 + op.mem.disp) & 0xFFFFFFFF
                blob = read_va(lit, 4)
                val = struct.unpack("<I", blob)[0] if blob else None
                lines.append(f"{name}: insn=0x{ins.address:08X} {ins.op_str} literal=0x{lit:08X} value={('0x%08X'%val) if val is not None else 'not-file-backed'}")
    for addr in [0x02D25E1C,0x02D488F8,0x02D1C408,0x02D16FD0,0x02D48BF8,0x02D171D0,0x026B4C80,0x026DD95C,0x02DF4BC0,0x02DF4AEC]:
        blob = read_va(addr, 16)
        if blob is None:
            lines.append(f"VA 0x{addr:08X}: not file-backed")
        else:
            words = struct.unpack("<4I", blob)
            lines.append(f"VA 0x{addr:08X}: {blob.hex()} words=" + ",".join(f"0x{x:08X}" for x in words))
            for target in words[:2]:
                child = read_va(target, 16)
                if child is not None:
                    child_words = struct.unpack("<4I", child)
                    lines.append(f"  -> VA 0x{target:08X}: {child.hex()} words=" + ",".join(f"0x{x:08X}" for x in child_words))
    def reachable_cfg(entry, max_instructions=1800):
        pending=[entry]
        seen=set()
        insns={}
        calls=[]
        while pending and len(seen)<max_instructions:
            addr=pending.pop()
            if addr in seen or not (text_addr <= addr < text_addr+len(code)):
                continue
            one=next(arm.disasm(code[addr-text_addr:addr-text_addr+4],addr,count=1),None)
            if one is None:
                continue
            seen.add(addr); insns[addr]=one
            mn=one.mnemonic.lower()
            next_addr=addr+one.size
            imm_target=None
            if one.operands and one.operands[0].type==CS_OP_IMM:
                imm_target=one.operands[0].imm & 0xFFFFFFFF
            if mn.startswith("bl"):
                if imm_target is not None:
                    calls.append((addr,imm_target,mn))
                pending.append(next_addr)
            elif mn=="bx":
                pass
            elif mn.startswith("b") and imm_target is not None:
                pending.append(imm_target)
                if mn!="b":
                    pending.append(next_addr)
            elif mn.startswith("pop") and "pc" in one.op_str.lower():
                pass
            elif mn.startswith("ldm") and "pc" in one.op_str.lower():
                pass
            elif mn=="mov" and one.op_str.replace(" ","").lower()=="pc,lr":
                pass
            elif mn.startswith("ldr") and one.op_str.strip().lower().startswith("pc,"):
                pass
            else:
                pending.append(next_addr)
        return insns,calls
    for entry_name, entry_addr in (("Key.get_InitVectorKeys reachable CFG",0x021F2280),("Key.get_Keys reachable CFG",0x021F2330),("Key..cctor reachable CFG",0x021F2B50)):
        insns,calls=reachable_cfg(entry_addr)
        lines.append(f"\n## {entry_name} entry=0x{entry_addr:08X} reachable={len(insns)}")
        for addr,ins in sorted(insns.items()):
            lines.append(f"0x{addr:08X}: {ins.bytes.hex():8} {ins.mnemonic:8} {ins.op_str}")
        lines.append("CALLS:")
        for src,dst,mn in sorted(calls):
            lines.append(f"0x{src:08X}: {mn} -> 0x{dst:08X}")
    for name, start, end in METHODS:
        lines.append(f"\n## {name} 0x{start:08X}–0x{end:08X}")
        if not (text_addr <= start < text_addr+len(code)):
            lines.append("OUTSIDE .text")
            continue
        chunk = code[start-text_addr:min(end-text_addr,len(code))]
        lines.append(f"bytes={len(chunk)} first64={chunk[:64].hex()} tail64={chunk[-64:].hex()}")
        arm_ins=list(arm.disasm(chunk,start))
        lines.append(f"-- ARM: {len(arm_ins)} decoded instruction/data item(s) across full method --")
        for x in arm_ins:
            lines.append(f"0x{x.address:08X}: {x.bytes.hex():8} {x.mnemonic:8} {x.op_str}")
        thumb_ins=list(thumb.disasm(chunk[:min(len(chunk),0x80)],start))
        lines.append(f"-- THUMB: {len(thumb_ins)} decoded item(s) in first 0x80 bytes (control comparison) --")
        for x in thumb_ins[:32]:
            lines.append(f"0x{x.address:08X}: {x.mnemonic:8} {x.op_str}")
    with open(out,"w",encoding="utf-8") as f:
        f.write("\n".join(lines)+"\n")
    print(f"wrote {out}")
if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
