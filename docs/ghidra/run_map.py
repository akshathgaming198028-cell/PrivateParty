# PyGhidra driver: decompile the target functions by address and list what each one calls.
# Runs without full auto-analysis (the 48 MB library takes too long to fully analyze in CI).
# Usage: python3 run_map.py <libil2cpp.so> <targets.txt> <out.txt> <project_dir>
import sys
import pyghidra

lib_path, targets_path, out_path, proj_dir = sys.argv[1:5]
pyghidra.start()

from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor
from java.math import BigInteger

targets = []
for line in open(targets_path):
    parts = line.split()
    if len(parts) == 3 and not parts[0].startswith('#') and parts[0] != 'name':
        targets.append((parts[0], parts[1], int(parts[2], 16)))

out = []
with pyghidra.open_program(lib_path, project_location=proj_dir,
                           project_name="map_il2cpp", analyze=False) as flat:
    program = flat.getCurrentProgram()
    mon = ConsoleTaskMonitor()
    dec = DecompInterface()
    dec.openProgram(program)
    tmode = program.getProgramContext().getRegister("TMode")
    for label, name, addr_int in targets:
        addr = flat.toAddr(addr_int & ~1)
        out.append("")
        out.append("== %s %s at %s" % (label, name, addr))
        try:
            # Thumb mode: the pointer table's low address bit marks Thumb code
            program.getProgramContext().setValue(tmode, addr, addr, BigInteger.ONE)
            flat.disassemble(addr)
            f = flat.getFunctionAt(addr)
            if f is None:
                f = flat.createFunction(addr, name)
            if f is None:
                out.append("no function at this address")
                continue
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
