#!/usr/bin/env python3
"""Disassemble generated ProtoMember attribute-cache functions to recover wire tags."""
import argparse
import json
import re
import struct
from pathlib import Path

from capstone import (
    Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN,
)
from elftools.elf.elffile import ELFFile


def collect_targets(types_path, metadata_path):
    source = types_path.read_text(encoding="utf-8", errors="replace").splitlines()
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    generators = {
        int(row["virtualAddress"], 16)
        for row in metadata["addressMap"]["customAttributesGenerators"]
        if row.get("name") == "ProtoMemberAttribute_CustomAttributesCacheGenerator"
    }
    targets = []
    current_type = "unknown"
    for index, line in enumerate(source):
        type_match = re.search(r"\b(?:class|struct)\s+(\w+)", line)
        if type_match:
            current_type = type_match.group(1)
        match = re.search(r"\[ProtoMember\].*//\s*0x([0-9A-Fa-f]+)-0x([0-9A-Fa-f]+)", line)
        if not match:
            continue
        start, end = int(match.group(1), 16), int(match.group(2), 16)
        if start not in generators:
            continue
        prop = "unknown"
        for following in source[index + 1:index + 6]:
            prop_match = re.search(r"\bpublic\s+.+?\s+(\w+)\s*\{", following)
            if prop_match:
                prop = prop_match.group(1)
                break
            if "[ProtoMember]" in following:
                break
        targets.append((current_type, prop, start, end))
    return targets, metadata


def disassemble_one(decoder, code, text_addr, start, end, ctor_addresses):
    offset = start - text_addr
    size = min(max(end - start, 4), 0x80)
    chunk = code[offset:offset + size]
    instructions = list(decoder.disasm(chunk, start))
    rendered = []
    calls = []
    for ins in instructions:
        line = f"0x{ins.address:08X}: {ins.mnemonic:8} {ins.op_str}"
        if ins.mnemonic in ("bl", "blx") and ins.operands and ins.operands[0].type == 2:
            dest = ins.operands[0].imm & ~1
            if dest in ctor_addresses:
                calls.append(dest)
                line += "  ; ProtoMemberAttribute ctor"
        rendered.append(line)
    return rendered, calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", required=True, type=Path)
    parser.add_argument("--metadata", required=True, type=Path)
    parser.add_argument("--types", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    targets, metadata = collect_targets(args.types, args.metadata)
    methods = metadata["addressMap"]["methodDefinitions"]
    ctor_addresses = {
        int(row["virtualAddress"], 16) & ~1
        for row in methods
        if row.get("name") in (
            "ProtoMemberAttribute__ctor",
            "ProtoMemberAttribute__ctor_1",
        )
    }

    thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    arm = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    thumb.detail = True
    arm.detail = True

    report = [
        "# 1.39 ProtoMember attribute-cache disassembly",
        "Only instruction bytes and metadata names are emitted; no game/account values are read.",
        "A constructor call's second ARM argument (r1) is the candidate protobuf field tag.",
        "",
    ]
    with args.library.open("rb") as stream:
        elf = ELFFile(stream)
        text = elf.get_section_by_name(".text")
        if text is None:
            raise RuntimeError("ELF has no .text section")
        code = text.data()
        text_addr = int(text["sh_addr"])
        text_end = text_addr + len(code)

    for type_name, prop, start, end in targets:
        report.append(f"## {type_name}.{prop} @ 0x{start:08X}-0x{end:08X}")
        if not (text_addr <= start < text_end):
            report.append("outside .text")
            report.append("")
            continue
        for label, decoder in (("Thumb", thumb), ("ARM", arm)):
            rendered, calls = disassemble_one(
                decoder, code, text_addr, start, end, ctor_addresses
            )
            report.append(f"### {label} decode; ctor_calls={len(calls)}")
            report.extend(rendered or ["(no instructions decoded)"])
        report.append("")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Disassembled {len(targets)} ProtoMember attribute generators")


if __name__ == "__main__":
    main()
