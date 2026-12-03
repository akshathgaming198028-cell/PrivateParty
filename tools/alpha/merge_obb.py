"""Merge an OBB (zip) into a base APK so the game data ships inside one APK.

usage: merge_obb.py <base.apk> <main.obb> <out.apk>

Base entries are copied unchanged (same name, same compression). OBB entries that the
base does not already have are added as STORED so the engine can read them from the APK.
"""
import sys
import zipfile


def merge(base, obb, out):
    seen = set()
    with zipfile.ZipFile(base) as zb, zipfile.ZipFile(out, 'w', allowZip64=True) as zo:
        for info in zb.infolist():
            zo.writestr(info, zb.read(info.filename), compress_type=info.compress_type)
            seen.add(info.filename)
        added = 0
        with zipfile.ZipFile(obb) as zobb:
            for info in zobb.infolist():
                if info.is_dir() or info.filename in seen:
                    continue
                zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                zi.compress_type = zipfile.ZIP_STORED
                zo.writestr(zi, zobb.read(info.filename))
                seen.add(info.filename)
                added += 1
    return added


if __name__ == '__main__':
    n = merge(sys.argv[1], sys.argv[2], sys.argv[3])
    print('added %d entries from obb' % n)
