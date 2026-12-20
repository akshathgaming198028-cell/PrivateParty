"""Build the permanent-test APK from your own original Barbosa APK.

Usage (on the PC):
    python make_perm.py "C:\\path\\to\\barbosa.apk" "C:\\path\\to\\perm_signed.apk"

What it does:
  1. Replaces the host 'barbosasmobile' with 'pocketff.local' (same 14-byte length) in
     assets/bin/Data/Managed/Metadata/global-metadata.dat, classes.dex and classes2.dex.
  2. Recomputes the dex SHA-1 signature and Adler-32 checksum, so Android accepts the dex.
  3. Removes the old signature files and signs the APK with a personal key (perm.jks).

Needs: Python 3 and the Java tools keytool and jarsigner (come with a JDK).
Your original APK is not changed.
"""
import hashlib
import os
import struct
import subprocess
import sys
import zipfile
import zlib

OLD = b'barbosasmobile'
NEW = b'pocketff-local'
TEXT_FILES = ('assets/bin/Data/Managed/Metadata/global-metadata.dat', 'classes.dex', 'classes2.dex')
DEX_FILES = ('classes.dex', 'classes2.dex', 'classes3.dex')
KEY = 'perm.jks'
PASS = 'pocketpass'
ALIAS = 'pocket'


def fix_dex(b):
    b = bytearray(b)
    b[12:32] = hashlib.sha1(bytes(b[32:])).digest()
    b[8:12] = struct.pack('<I', zlib.adler32(bytes(b[12:])) & 0xffffffff)
    return bytes(b)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    src, dst = sys.argv[1], sys.argv[2]
    assert len(OLD) == len(NEW) == 14
    here = os.path.dirname(os.path.abspath(__file__))
    tmp = os.path.join(here, 'perm_nosig.apk')

    zin = zipfile.ZipFile(src)
    zout = zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        name = info.filename
        if name.startswith('META-INF/') and name.upper().endswith(('.SF', '.RSA', '.DSA', '.EC')):
            continue
        if name == 'META-INF/MANIFEST.MF':
            continue
        data = zin.read(name)
        scope = os.environ.get('HOST_SCOPE', 'all')
        if scope == 'sdk' and name == 'classes.dex':
            data = data.replace(b'https://connect.barbosasmobile.com', b'http://127.0.0.1:8088/' + b' ' * 12)
        if name in TEXT_FILES and os.environ.get('NO_HOST') != '1':
            if scope == 'all' or scope == 'sdk' and (name.endswith('.dat') or name == 'classes.dex') or (scope == 'meta' and name.endswith('.dat')) or (scope == 'dex' and name.endswith('.dex')) or (scope == 'dex1' and name == 'classes.dex') or (scope == 'meta1' and (name.endswith('.dat') or name == 'classes.dex')):
                data = data.replace(OLD, NEW)
        if name in DEX_FILES:
            data = fix_dex(data)
        zout.writestr(info, data)
    zout.close()
    print('patched copy written to temp file')

    if not os.path.exists(os.path.join(here, KEY)):
        subprocess.run(['keytool', '-genkeypair', '-keystore', KEY, '-storepass', PASS,
                        '-keypass', PASS, '-alias', ALIAS, '-keyalg', 'RSA', '-keysize', '2048',
                        '-validity', '10000', '-dname', 'CN=pocket', '-noprompt'], check=True)
    subprocess.run(['jarsigner', '-keystore', KEY, '-storepass', PASS, '-keypass', PASS,
                    '-sigalg', 'SHA256withRSA', '-digestalg', 'SHA-256', '-signedjar', dst,
                    tmp, ALIAS], check=True)
    os.remove(tmp)
    print('signed APK written:', dst)
    return 0


if __name__ == '__main__':
    sys.exit(main())
