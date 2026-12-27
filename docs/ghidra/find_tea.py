# @category TEA
# Ghidra headless script: find the TEA constant, decompile the functions that use it,
# and dump the 16 bytes of data each function refers to (possible key material).
from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor
from jarray import zeros

DELTA = 0x9E3779B9
prog = currentProgram
mem = prog.getMemory()
listing = prog.getListing()
mon = ConsoleTaskMonitor()
out = []

hits = []
for ins in listing.getInstructions(True):
    for i in range(ins.getNumOperands()):
        for o in ins.getOpObjects(i):
            if hasattr(o, 'getValue'):
                try:
                    v = o.getValue() & 0xffffffff
                except Exception:
                    continue
                if v == DELTA:
                    hits.append(ins.getAddress())
out.append("delta constant hits: %d" % len(hits))
for a in hits:
    out.append("  hit at %s" % a)

funcs = {}
for a in hits:
    f = getFunctionContaining(a)
    if f is not None:
        funcs[str(f.getEntryPoint())] = f
out.append("functions using delta: %d" % len(funcs))

dec = DecompInterface()
dec.openProgram(prog)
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
            buf = zeros(16, 'b')
            try:
                mem.getBytes(t, buf)
                out.append("data %s: %s" % (t, ''.join('%02x' % (x & 0xff) for x in buf)))
            except Exception:
                pass

args = getScriptArgs()
path = args[0] if len(args) > 0 else "/tmp/tea_out.txt"
fh = open(path, 'w')
fh.write('\n'.join(out) + '\n')
fh.close()
print("wrote " + path)
