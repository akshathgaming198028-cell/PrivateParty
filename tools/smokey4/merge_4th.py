#!/usr/bin/env python3
"""Merge the Smokey 2022 offline server into the 4th anniversary (1.64.1) arm64 APK.

Steps: startup classes as classes2.dex; package name hardcoded for the unpack key;
FF22InitProvider declared in the manifest (auto-starts the server); 64-bit server
libraries and ff22server.bin copied in; rebuilt with apktool. Output is unsigned.
"""
import argparse, os, shutil, subprocess

ap = argparse.ArgumentParser()
ap.add_argument('--apktool', required=True)
ap.add_argument('--base-apk', required=True)    # 1.64.1 arm64 APK
ap.add_argument('--smokey-apk', required=True)  # 2022 arm64 APK
ap.add_argument('--work', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--pkg', default='com.smokeydev.ff22lan')
a = ap.parse_args()

def run(*cmd):
    subprocess.run(list(cmd), check=True)

base = os.path.join(a.work, 'base')
smk = os.path.join(a.work, 'smokey')
run('java', '-jar', a.apktool, 'd', '-f', '-o', base, a.base_apk)
run('java', '-jar', a.apktool, 'd', '-f', '-r', '-o', smk, a.smokey_apk)

# 1. startup classes as a second dex
src = os.path.join(smk, 'smali_classes3', 'com', 'smokeydev', 'ff22lan')
dst = os.path.join(base, 'smali_classes2', 'com', 'smokeydev', 'ff22lan')
os.makedirs(os.path.dirname(dst), exist_ok=True)
shutil.copytree(src, dst)

# 2. package name for the unpack key
p = os.path.join(dst, 'ServerBootstrap.smali')
s = open(p).read()
old = ('    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;\n'
       '\n    move-result-object p0\n')
assert s.count(old) == 1, 'ServerBootstrap package lookup not found'
open(p, 'w').write(s.replace(old, f'    const-string p0, "{a.pkg}"\n'))

# 3. init provider (starts the server at app launch)
mp = os.path.join(base, 'AndroidManifest.xml')
m = open(mp, encoding='utf-8').read()
tag = ('<provider android:name="com.smokeydev.ff22lan.FF22InitProvider" '
       'android:authorities="com.dts.freefireth.ff22init" android:exported="false" android:initOrder="100"/>')
i = m.index('</application>')
open(mp, 'w', encoding='utf-8').write(m[:i] + '    ' + tag + '\n    ' + m[i:])

# 4. 64-bit server libraries and encrypted server bundle
for l in ['libnode.so', 'libnodejni.so', 'libmatchserver.so', 'libff22guard.so', 'libc++_shared.so']:
    shutil.copy(os.path.join(smk, 'lib', 'arm64-v8a', l), os.path.join(base, 'lib', 'arm64-v8a', l))
os.makedirs(os.path.join(base, 'assets'), exist_ok=True)
shutil.copy(os.path.join(smk, 'assets', 'ff22server.bin'), os.path.join(base, 'assets', 'ff22server.bin'))

# 6. local config (skip version and resource checks, point at the local gateway),
# written to the external files dir (Unity persistentDataPath) at provider start
here = os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(here, 'localConfig.json'), os.path.join(base, 'assets', 'localConfig.json'))
shutil.copy(os.path.join(here, 'LocalConfigWriter.smali'), os.path.join(dst, 'LocalConfigWriter.smali'))
pp = os.path.join(dst, 'FF22InitProvider.smali')
ps = open(pp).read()
call = 'invoke-static {v0}, Lcom/smokeydev/ff22lan/ServerBootstrap;->start(Landroid/content/Context;)V'
assert ps.count(call) == 1, 'provider start call not found'
ps = ps.replace(call, 'invoke-static {v0}, Lcom/smokeydev/ff22lan/LocalConfigWriter;->write(Landroid/content/Context;)V\n    ' + call)
open(pp, 'w').write(ps)
print('local config wired')

# 5. point every Garena SDK host at the local gateway, same as the 2022 build
# (2022 SDKConstants: every host is http://127.0.0.1:8080/g; ProxyServer serves it)
import re, glob
HOST = re.compile(r'https?://[a-z]*\.?(?:garena|garenanow)\.com')
rewrites = 0
for f in glob.glob(os.path.join(base, 'smali*', '**', '*.smali'), recursive=True):
    t = open(f, encoding='utf-8', errors='surrogateescape').read()
    n = HOST.sub('http://127.0.0.1:8080/g', t)
    if n != t:
        rewrites += 1
        open(f, 'w', encoding='utf-8', errors='surrogateescape').write(n)
print('host rewrites in', rewrites, 'smali files')

run('java', '-jar', a.apktool, 'b', base, '-o', a.out)
print('built', a.out)
