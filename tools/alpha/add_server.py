"""Embed the Chaquopy Python runtime and the local login server into the alpha APK.

Usage: add_server.py <alpha.apk> <ex2018.apk> <srv_classes.dex> <alpha_srv.py> <out.apk>

- Adds armeabi-v7a Chaquopy native libs and the Chaquopy assets from the 2018 APK.
- Adds the 2018 classes.dex after the APK's last classes*.dex (it carries the Chaquopy Java classes).
- Adds our launcher dex after the APK's last classes*.dex.
- Replaces assets/chaquopy/app.imy with a zip holding alpha_srv.py.
- Renames the manifest's com.facebook.FacebookContentProvider to our launcher class (same length).
"""
import os
import io
import shutil
import sys
import zipfile

OLD_PROVIDER = b'com.facebook.FacebookContentProvider'
NEW_PROVIDER = b'com.dts.freefire.srv.SrvBootProvider'
assert len(OLD_PROVIDER) == len(NEW_PROVIDER)

alpha, src2018, srv_dex, srv_py, out = sys.argv[1:6]

src = zipfile.ZipFile(src2018)
keep_native = ['libchaquopy_java.so', 'libcrypto_chaquopy.so', 'libcrypto_python.so', 'libpython3.11.so',
               'libpython3.so', 'libsqlite3_chaquopy.so', 'libsqlite3_python.so', 'libssl_chaquopy.so',
               'libssl_python.so']
extra = {}
for n in keep_native:
    extra['lib/armeabi-v7a/' + n] = src.read('lib/armeabi-v7a/' + n)
for n in src.namelist():
    if n.startswith('assets/chaquopy/') and n != 'assets/chaquopy/app.imy':
        if '/bootstrap-native/' in n and '/armeabi-v7a/' not in n:
            continue
        extra[n] = src.read(n)

app_buf = io.BytesIO()
with zipfile.ZipFile(app_buf, 'w', zipfile.ZIP_DEFLATED) as zz:
    zz.write(srv_py, 'alpha_srv.py')
extra['assets/chaquopy/app.imy'] = app_buf.getvalue()
# Built-in config (Smoky style): the launcher copies it to the game's data folder at startup.
_cfg = os.environ.get('LOCAL_CONFIG') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'srv', 'localConfig.json')
extra['assets/localConfig.json'] = open(_cfg, 'rb').read()
# Put our dex after the APK's existing classes*.dex (1.39 already has classes2/3 for Firebase etc.).
existing = [n for n in zipfile.ZipFile(alpha).namelist() if n.startswith('classes') and n.endswith('.dex')]
top = max([1] + [int(n[len('classes'):-len('.dex')] or 1) for n in existing])
launcher_name = 'classes%d.dex' % (top + 1)
ex2018_name = 'classes%d.dex' % (top + 2)
extra[launcher_name] = open(srv_dex, 'rb').read()
extra[ex2018_name] = src.read('classes.dex')
print('embedded dex: %s (launcher), %s (2018 chaquopy), existing %s' % (launcher_name, ex2018_name, sorted(existing)))

tmp = out + '.tmp'
seen = set()
with zipfile.ZipFile(alpha) as zin, zipfile.ZipFile(tmp, 'w') as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == 'AndroidManifest.xml':
            # binary manifest string pool stores names as UTF-16LE; same length, so offsets stay valid
            old16 = OLD_PROVIDER.decode().encode('utf-16le')
            new16 = NEW_PROVIDER.decode().encode('utf-16le')
            n = data.count(old16)
            assert n >= 1, 'provider not found in manifest'
            data = data.replace(old16, new16)
            print('manifest provider renamed x%d (utf-16)' % n)
        if info.filename in extra:
            continue
        zout.writestr(info, data)
    for name, data in extra.items():
        zi = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_STORED if name.endswith(('.so', '.dex', '.imy')) else zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
        seen.add(name)
shutil.move(tmp, out)
print('wrote', out, 'added', len(seen), 'entries')
