# PyGhidra driver: find the TEA constant, decompile the functions that use it,
# and dump the 16 bytes of data each function refers to (possible key material).
# Usage: python3 run_tea.py <library.so> <output.txt> <project_dir>
import sys
import pyghidra

lib_path, out_path, proj_dir = sys.argv[1], sys.argv[2], sys.argv[3]
pyghidra.start()

from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor
import jpype

DELTA = 0x9E3779B9
out = []

with pyghidra.open_program(lib_path, project_location=proj_dir,
                           project_name="tea_" + lib_path.split("/")[-1].replace(".", "_"),
                           analyze=True) as flat:
    program = flat.getCurrentProgram()
    mem = program.getMemory()
    listing = program.getListing()
    mon = ConsoleTaskMonitor()

    hits = []
    for ins in listing.getInstructions(True):
        for i in range(ins.getNumOperands()):
            for o in ins.getOpObjects(i):
                if hasattr(o, "getValue"):
                    try:
                        v = o.getValue() & 0xFFFFFFFF
                    except Exception:
                        continue
                    if v == DELTA:
                        hits.append(ins.getAddress())
    out.append("delta constant hits: %d" % len(hits))
    for a in hits:
        out.append("  hit at %s" % a)

    funcs = {}
    for a in hits:
        f = flat.getFunctionContaining(a)
        if f is not None:
            funcs[str(f.getEntryPoint())] = f
    out.append("functions using delta: %d" % len(funcs))

    dec = DecompInterface()
    dec.openProgram(program)
    for key in sorted(funcs.keys()):
        f = funcs[key]
        out.append("")
        out.append("== %s at %s" % (f.getName(), f.getEntryPoint()))
        r = dec.decompileFunction(f, 60, mon)
        if r.decompileCompleted():
            out.append(r.getDecompiledFunction().getC())
        else:
            out.append("decompile failed")
        seen = set()
        for ins in listing.getInstructions(f.getBody(), True):
            for ref in ins.getReferencesFrom():
                t = ref.getToAddress()
                if t is None or str(t) in seen:
                    continue
                seen.add(str(t))
                buf = jpype.JArray(jpype.JByte)(16)
                try:
                    mem.getBytes(t, buf)
                    out.append("data %s: %s" % (t, "".join("%02x" % (int(x) & 0xFF) for x in buf)))
                except Exception:
                    pass

with open(out_path, "w") as fh:
    fh.write("\n".join(out) + "\n")
print("wrote " + out_path)
