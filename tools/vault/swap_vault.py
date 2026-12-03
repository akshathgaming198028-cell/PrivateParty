"""Replace the two encrypted vault assets in an APK with blobs keyed to the clone.

Usage: swap_vault.py <apk> <code.smk> <data.smk>
Entries are rewritten as STORED, matching the original APK layout.
"""
import shutil
import sys
import zipfile

apk, code, data = sys.argv[1:4]
tmp = apk + '.tmp'
repl = {'assets/ffvault_code.smk': code, 'assets/ffvault_data.smk': data}
seen = set()
with zipfile.ZipFile(apk) as zin, zipfile.ZipFile(tmp, 'w') as zout:
    for info in zin.infolist():
        if info.filename in repl:
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED
            with open(repl[info.filename], 'rb') as f:
                zout.writestr(zi, f.read())
            seen.add(info.filename)
            print('replaced', info.filename)
        else:
            zout.writestr(info, zin.read(info.filename))
missing = set(repl) - seen
if missing:
    raise SystemExit('missing in APK: %s' % sorted(missing))
shutil.move(tmp, apk)
