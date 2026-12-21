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

# 5. point every Garena SDK host at the local gateway, same as the 2022 build
# (2022 SDKConstants: every host is http://127.0.0.1:8080/g; ProxyServer serves it)
import re, glob
HOST = re.compile(r'https?://(?:%s\.|[a-z0-9]+\.)*(?:garena|garenanow)\.com')
rewrites = 0
for f in glob.glob(os.path.join(base, 'smali*', '**', '*.smali'), recursive=True):
    t = open(f, encoding='utf-8', errors='surrogateescape').read()
    n = HOST.sub('http://127.0.0.1:8080/g', t)
    if n != t:
        rewrites += 1
        open(f, 'w', encoding='utf-8', errors='surrogateescape').write(n)
print('host rewrites in', rewrites, 'smali files')

# 7. server addresses inside global-metadata.dat (repeating 8-byte XOR), same strings and
# same '/'-padding as the 2022 build, so literal lengths do not change
META = os.path.join(base, 'assets', 'bin', 'Data', 'Managed', 'Metadata', 'global-metadata.dat')
KEY = bytes.fromhex('bf60b0d8ecf6fb7e')
def xor(d):
    k = (KEY * (len(d) // 8 + 1))[:len(d)]
    return (int.from_bytes(d, 'big') ^ int.from_bytes(k, 'big')).to_bytes(len(d), 'big')
dec = xor(open(META, 'rb').read())
for old, new in [(b'https://version.common.freefiremobile.com/live/', b'http://127.0.0.1:8080/live/'),
                 (b'https://{0}.connect.garena.com/', b'http://127.0.0.1:8080/connect/'),
                 (b'https://testconnect.garena.com/', b'http://127.0.0.1:8080/tconnect/')]:
    assert len(new) <= len(old) and dec.count(old) == 1, ('metadata string', old, dec.count(old))
    dec = dec.replace(old, new + b'/' * (len(old) - len(new)))
open(META, 'wb').write(xor(dec))
print('metadata addresses patched')

# 8. guest login goes to the 2022 SmokeyLogin screen
lp = os.path.join(base, 'smali', 'com', 'garena', 'sdkunity', 'Login.smali')
lt = open(lp).read()
body = (".method public login(IZ)V\n    .locals 1\n\n"
        "    invoke-static {}, Lcom/garena/sdkunity/SdkUnity;->getGameActivity()Landroid/app/Activity;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-static {v0, p1, p2}, Lcom/smokeydev/ff22lan/SmokeyLogin;->start(Landroid/app/Activity;IZ)V\n\n"
        "    return-void\n.end method")
lt, n = re.subn(r'\.method public login\(IZ\)V.*?\.end method', lambda m: body, lt, count=1, flags=re.S)
assert n == 1
open(lp, 'w').write(lt)
shutil.copy(os.path.join(smk, 'assets', 'ff22-login.html'), os.path.join(base, 'assets', 'ff22-login.html'))

# 9. Unity native hook, same place as 2022 (right before initJni)
up = os.path.join(base, 'smali', 'com', 'unity3d', 'player', 'UnityPlayer.smali')
ut = open(up).read()
init = 'invoke-direct {p0, p1}, Lcom/unity3d/player/UnityPlayer;->initJni(Landroid/content/Context;)V'
assert ut.count(init) == 1
open(up, 'w').write(ut.replace(init, 'invoke-static {}, Lcom/smokeydev/ff22lan/KillGuard;->hookUnity()V\n\n    ' + init))

# every class the 2022 startup code references must exist in the merged app
have, refs = set(), set()
for f in glob.glob(os.path.join(base, 'smali*', '**', '*.smali'), recursive=True):
    t = open(f, encoding='utf-8', errors='surrogateescape').read()
    have.update(re.findall(r'^\.class .*?(L[^;\s]+;)', t, re.M))
    if os.sep + 'ff22lan' + os.sep in f:
        refs.update(re.findall(r'L[\w/$]+;', t))
gone = sorted(c for c in refs - have if not c.startswith(('Ljava/', 'Ljavax/', 'Landroid/', 'Ldalvik/', 'Lorg/json/')))
print('classes referenced but not in app:', gone)
assert not gone

run('java', '-jar', a.apktool, 'b', base, '-o', a.out)
print('built', a.out)

import zipfile
z = zipfile.ZipFile(a.out)
m = xor(z.read('assets/bin/Data/Managed/Metadata/global-metadata.dat'))
assert m.count(b'http://127.0.0.1:8080/live/') == 1 and b'version.common.freefiremobile.com' not in m
assert b'https://%s.connect.garena.com' not in z.read('classes.dex')
print('verified: local version and connect addresses in the built APK')
