# PyGhidra driver: find the TEA constant in the data (ARM literal pools), find the code that
# reads it, decompile those functions, and dump the bytes around the constant (key candidates).
# Usage: python3 run_tea.py <library.so> <output.txt> <project_dir>
import sys
import pyghidra

lib_path, out_path, proj_dir = sys.argv[1], sys.argv[2], sys.argv[3]
pyghidra.start()

from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor
import jpype

DELTA_LE = bytes(bytearray([0xB9, 0x79, 0x37, 0x9E]))  # 0x9E3779B9, little-endian
out = []

with pyghidra.open_program(lib_path, project_location=proj_dir,
                           project_name="tea_" + lib_path.split("/")[-1].replace(".", "_"),
                           analyze=True) as flat:
    program = flat.getCurrentProgram()
    mem = program.getMemory()
    listing = program.getListing()
    refmgr = program.getReferenceManager()
    mon = ConsoleTaskMonitor()

    # 1) find the constant in initialized memory (literal pool)
    pool_addrs = []
    for blk in mem.getBlocks():
        if not blk.isInitialized():
            continue
        size = int(blk.getSize())
        buf = jpype.JArray(jpype.JByte)(size)
        mem.getBytes(blk.getStart(), buf)
        data = bytes(bytearray([(int(x) & 0xFF) for x in buf]))
        i = data.find(DELTA_LE)
        while i != -1:
            pool_addrs.append(blk.getStart().add(i))
            i = data.find(DELTA_LE, i + 1)
    out.append("constant found in data at: %d places" % len(pool_addrs))
    for a in pool_addrs:
        out.append("  pool %s" % a)

    # 2) find the code that reads those pool addresses
    funcs = {}
    for a in pool_addrs:
        for ref in refmgr.getReferencesTo(a):
            f = flat.getFunctionContaining(ref.getFromAddress())
            if f is not None:
                funcs[str(f.getEntryPoint())] = f
    out.append("functions reading the constant: %d" % len(funcs))

    # 3) decompile those functions and dump the bytes around each pool entry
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

    for a in pool_addrs:
        buf = jpype.JArray(jpype.JByte)(48)
        try:
            mem.getBytes(a.subtract(16), buf)
            out.append("bytes around pool %s (-16..+32): %s" % (a, "".join("%02x" % (int(x) & 0xFF) for x in buf)))
        except Exception:
            pass

with open(out_path, "w") as fh:
    fh.write("\n".join(out) + "\n")
print("wrote " + out_path)
