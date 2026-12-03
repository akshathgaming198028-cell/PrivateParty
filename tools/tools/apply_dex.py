"""Replace one entry (a dex file) inside an APK, keeping every other entry unchanged.

usage: apply_dex.py <in.apk> <entry name, e.g. classes.dex> <new.dex> <out.apk>
"""
import sys
import zipfile


def main(src, entry, new_dex, dst):
    data = open(new_dex, 'rb').read()
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w', allowZip64=True) as zout:
        seen = False
        for info in zin.infolist():
            if info.filename == entry:
                zout.writestr(info, data, compress_type=info.compress_type)
                seen = True
            else:
                zout.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
        assert seen, 'entry %s not found' % entry
    print('replaced %s (%d bytes)' % (entry, len(data)))


if __name__ == '__main__':
    main(*sys.argv[1:5])
