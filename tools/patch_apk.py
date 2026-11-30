# Patches an IL2CPP APK's ARMv7 libil2cpp.so in place: each listed method address gets a
# "return immediately" stub. Addresses come from the IL2CPP dump (RVA = file offset here).
# Usage: patch_apk.py <in.apk> <out.apk> <spec.json>
import json, struct, sys, zipfile

ARM_BX_LR = bytes.fromhex("1eff2fe1")                  # bx lr
ARM_MOV_R0_0_BX_LR = bytes.fromhex("0000a0e3" "1eff2fe1")  # mov r0,#0 ; bx lr
STUBS = {"void": ARM_BX_LR, "ret0": ARM_MOV_R0_0_BX_LR}
LIB = "lib/armeabi-v7a/libil2cpp.so"

def vaddr_to_offset(so, va):
    phoff = struct.unpack_from("<I", so, 0x1C)[0]
    phentsize, phnum = struct.unpack_from("<HH", so, 0x2A)
    for i in range(phnum):
        ptype, poff, pva, _, pfsz, _, _, _ = struct.unpack_from("<8I", so, phoff + i * phentsize)
        if ptype == 1 and pva <= va < pva + pfsz:
            return va - pva + poff
    raise ValueError("address not in a loadable segment: %x" % va)

def main(src, dst, spec_path):
    spec = json.load(open(spec_path))
    xor = spec.get("xor")  # some builds store the code section XOR-encoded in the file
    zin = zipfile.ZipFile(src)
    so = bytearray(zin.read(LIB))
    for p in spec["patches"]:
        va = int(p["rva"], 16)
        off = vaddr_to_offset(so, va)
        if p["kind"] == "bytes":
            stub = bytes.fromhex(p["hex"])
        else:
            stub = STUBS[p["kind"]]
        if xor is not None:
            stub = bytes(b ^ xor for b in stub)
        before = bytes(so[off:off + len(stub)])
        so[off:off + len(stub)] = stub
        print("patched %-32s rva=%s off=%x was=%s" % (p["name"], p["rva"], off, before.hex(" ")))
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename.startswith("META-INF/") and item.filename.endswith((".SF", ".RSA", ".DSA", ".EC", "MANIFEST.MF")):
                continue  # old signature: the output is re-signed by the workflow
            data = bytes(so) if item.filename == LIB else zin.read(item.filename)
            zout.writestr(item, data, compress_type=zipfile.ZIP_STORED if item.filename.endswith((".so", ".arsc")) else zipfile.ZIP_DEFLATED)
    print("wrote", dst)

if __name__ == "__main__":
    main(*sys.argv[1:4])
