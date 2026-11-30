# Recovers readable C# from the original IL2CPP APK.
# Steps: pull the APK's libil2cpp.so (ARMv7) and global-metadata.dat, then run
# Il2CppDumper to rebuild the managed DLLs, then ILSpy to decompile them to C#.
import glob, os, shutil, subprocess, sys, zipfile

apk, out = sys.argv[1], sys.argv[2]
work = os.path.join(out, "work")
os.makedirs(work, exist_ok=True)

with zipfile.ZipFile(apk) as z:
    z.extract("lib/armeabi-v7a/libil2cpp.so", work)
    z.extract("assets/bin/Data/Managed/Metadata/global-metadata.dat", work)
il2cpp = os.path.join(work, "lib/armeabi-v7a/libil2cpp.so")
meta = os.path.join(work, "assets/bin/Data/Managed/Metadata/global-metadata.dat")
dump = os.path.join(out, "dump")
os.makedirs(dump, exist_ok=True)

dumper = glob.glob(os.path.join("tools", "Il2CppDumper", "**", "Il2CppDumper*"), recursive=True)
dumper = [p for p in dumper if os.path.isfile(p) and not p.endswith((".pdb", ".json", ".txt", ".md"))]
print("Il2CppDumper binaries:", dumper)
if not dumper:
    sys.exit("Il2CppDumper not found")
exe = dumper[0]
cmd = ["dotnet", exe, il2cpp, meta, dump] if exe.endswith(".dll") else [exe, il2cpp, meta, dump]
# Il2CppDumper asks for the Unity version when it cannot detect it.
subprocess.run(cmd, input="5.6.3f1\n", text=True, check=False)

dlls = glob.glob(os.path.join(dump, "**", "*.dll"), recursive=True)
print("Recovered DLLs:", [os.path.basename(d) for d in dlls])
if not dlls:
    sys.exit("No DLLs recovered")

src = os.path.join(out, "csharp")
for dll in dlls:
    name = os.path.splitext(os.path.basename(dll))[0]
    target = os.path.join(src, name)
    os.makedirs(target, exist_ok=True)
    subprocess.run(["ilspycmd", "-p", "-o", target, dll], check=True)

shutil.make_archive(os.path.join(out, "OG-decompiled-csharp"), "zip", src)
print("Wrote", os.path.join(out, "OG-decompiled-csharp.zip"))
