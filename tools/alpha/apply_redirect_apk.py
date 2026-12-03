"""Apply the server-table redirect to the metadata inside an APK, in place.

Usage: apply_redirect_apk.py <apk>
Rewrites assets/bin/Data/Managed/Metadata/global-metadata.dat and keeps other entries unchanged.
"""
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from redirect_metadata import transform  # noqa: E402

META = 'assets/bin/Data/Managed/Metadata/global-metadata.dat'

apk = sys.argv[1]
tmp = apk + '.tmp'
with zipfile.ZipFile(apk) as zin, zipfile.ZipFile(tmp, 'w') as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == META:
            data = transform(data)
            print('redirected', META, len(data))
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        zout.writestr(zi, data)
shutil.move(tmp, apk)
