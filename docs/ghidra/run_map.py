# PyGhidra driver: decompile the target functions by address and list what each one calls.
# Runs without full auto-analysis (the 48 MB library takes too long to fully analyze in CI).
# Usage: python3 run_map.py <libil2cpp.so> <targets.txt> <out.txt> <project_dir>
import sys
import shutil
import tempfile
from pathlib import Path
from elftools.elf.elffile import ELFFile
import pyghidra

lib_path, targets_path, out_path, proj_dir = sys.argv[1:5]

# The Research 1.39 ARMv7 library stores its .text bytes XOR-encoded with 0x4B.
# Ghidra must receive a decrypted working copy; otherwise the decompiler sees
# invalid instructions and its pseudocode is meaningless.
decrypted_path = Path(tempfile.gettempdir()) / (Path(lib_path).name + ".ghidra-dec.so")
shutil.copy2(lib_path, decrypted_path)
with open(decrypted_path, "r+b") as stream:
    elf = ELFFile(stream)
    text_section = elf.get_section_by_name(".text")
    if text_section is None:
        raise RuntimeError("1.39 library has no .text section")
    text_offset = int(text_section["sh_offset"])
    text_size = int(text_section["sh_size"])
    stream.seek(text_offset)
    encoded = stream.read(text_size)
    if not encoded:
        raise RuntimeError("1.39 .text section is empty")
    # Avoid silently decrypting an already-processed or unexpected input.
    decoded = bytes(value ^ 0x4B for value in encoded)
    if decoded == encoded:
        raise RuntimeError("XOR decode did not change .text; check the source binary")
    stream.seek(text_offset)
    stream.write(decoded)

pyghidra.start()

from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor
from java.math import BigInteger\nfrom ghidra.program.model.address import AddressSet

targets = []
for line in open(targets_path):
    parts = line.split()
    if not parts or parts[0].startswith('#') or parts[0] == 'name':
        continue
    if len(parts) == 4:
        targets.append((parts[0], parts[1], int(parts[2], 16), int(parts[3], 16)))
    elif len(parts) == 3:
        targets.append((parts[0], parts[1], int(parts[2], 16), None))

out = []
with pyghidra.open_program(str(decrypted_path), project_location=proj_dir,
                           project_name="map_il2cpp", analyze=False) as flat:
    program = flat.getCurrentProgram()
    mon = ConsoleTaskMonitor()
    dec = DecompInterface()
    dec.openProgram(program)
    tmode = program.getProgramContext().getRegister("TMode")
    for label, name, addr_int, end_int in targets:
        addr = flat.toAddr(addr_int & ~1)
        out.append("")
        out.append("== %s %s at %s" % (label, name, addr))
        try:
            # These 1.39 method RVAs are 4-byte aligned ARM-state entries.
            # The native-code disassembler used for this build also decodes ARM mode.
            # Clear stale/conflicting mode context before forcing the known ARM state.
            range_end = flat.toAddr(end_int) if end_int is not None else addr.add(0x1000)
            try:
                program.getProgramContext().remove(addr, range_end, tmode)
                program.getProgramContext().setValue(tmode, addr, range_end, BigInteger.ZERO)
            except Exception as mode_error:
                out.append("mode-context reset skipped: %s" % mode_error)
            if end_int is not None:
                # Force decoding of the requested contiguous ARM method body.
                for raw_addr in range(addr_int & ~1, end_int, 4):
                    try:
                        flat.disassemble(flat.toAddr(raw_addr))
                    except Exception:
                        pass
                # These two Key methods tail-branch to a shared code block at 0x021E8718.
                if name in ("Key_get_Keys_forced", "Key_cctor_forced"):
                    for raw_addr in range(0x021E8718, 0x021E87D0, 4):
                        try:
                            flat.disassemble(flat.toAddr(raw_addr))
                        except Exception:
                            pass
            else:
                flat.disassemble(addr)
            f = flat.getFunctionAt(addr)
            if f is None:
                f = flat.createFunction(addr, name)
            if f is None:
                out.append("no function at this address")
                continue
            if end_int is not None:
                forced_body = AddressSet(addr, flat.toAddr(end_int - 1))
                if name in ("Key_get_Keys_forced", "Key_cctor_forced"):
                    forced_body.add(flat.toAddr(0x021E8718), flat.toAddr(0x021E87D0))
                try:
                    f.setBody(forced_body)
                except Exception as body_error:
                    out.append("forced body set failed: %s" % body_error)
            body = f.getBody()
            out.append("function body: %s .. %s (%s addresses)" % (body.getMinAddress(), body.getMaxAddress(), body.getNumAddresses()))
            r = dec.decompileFunction(f, 60, mon)
            if r.decompileCompleted():
                out.append(r.getDecompiledFunction().getC())
            else:
                out.append("decompile failed")
            callees = f.getCalledFunctions(mon)
            out.append("calls: " + ", ".join(sorted(set(str(c.getName()) for c in callees))))
        except Exception as e:
            out.append("error: %s" % e)

with open(out_path, "w") as fh:
    fh.write("\n".join(out) + "\n")
print("wrote " + out_path)
