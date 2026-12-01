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
# Il2CppDumper asks for the Unity version when it cannot detect it. The engine
# version is not readable from the APK, so try likely candidates until one works.
import os
CANDIDATES = os.environ.get("UNITY_CANDIDATES", "").split(",") if os.environ.get("UNITY_CANDIDATES") else ["2019.4.41f2", "2019.4.0f1", "2019.4.31f1", "2020.3.48f1", "2020.3.0f1", "2021.3.0f1", "2018.4.36f1", "2018.3.0f2"]
dlls = []
for version in CANDIDATES:
    shutil.rmtree(dump, ignore_errors=True)
    os.makedirs(dump, exist_ok=True)
    print("Trying Unity version", version, flush=True)
    subprocess.run(cmd, input=version + "\n", text=True, check=False)
    dlls = glob.glob(os.path.join(dump, "**", "*.dll"), recursive=True)
    if dlls:
        print("Success with", version)
        break

if not dlls:
    # Fallback: Cpp2IL, pointed at the extracted APK folder (it finds lib/ and assets/ itself).
    game = os.path.join(work, "apk")
    with zipfile.ZipFile(apk) as z:
        z.extractall(game, members=[m for m in z.namelist() if m.startswith(("lib/armeabi-v7a/", "assets/bin/Data/Managed/Metadata/"))])
    cpp = glob.glob(os.path.join("tools", "Cpp2IL", "**", "Cpp2IL*"), recursive=True)
    cpp = [p for p in cpp if os.path.isfile(p) and not p.endswith((".pdb", ".json", ".txt", ".md"))]
    print("Cpp2IL binaries:", cpp, flush=True)
    if cpp:
        exe = cpp[0]
        cmd2 = ["dotnet", exe] if exe.endswith(".dll") else [exe]
        subprocess.run(cmd2 + ["--game-path", game], check=False)
        out2 = glob.glob(os.path.join(game, "**", "*.dll"), recursive=True) + glob.glob(os.path.join(game, "**", "DummyDll", "*.dll"), recursive=True)
        if out2:
            dlls = out2
            print("Cpp2IL produced", len(out2), "DLLs", flush=True)

print("Recovered DLLs:", [os.path.basename(d) for d in dlls])
if not dlls:
    sys.exit("No DLLs recovered (Il2CppDumper and Cpp2IL both failed)")

src = os.path.join(out, "csharp")
for dll in dlls:
    name = os.path.splitext(os.path.basename(dll))[0]
    target = os.path.join(src, name)
    os.makedirs(target, exist_ok=True)
    subprocess.run(["ilspycmd", "-p", "-o", target, dll], check=True)

shutil.make_archive(os.path.join(out, "OG-decompiled-csharp"), "zip", src)
print("Wrote", os.path.join(out, "OG-decompiled-csharp.zip"))
