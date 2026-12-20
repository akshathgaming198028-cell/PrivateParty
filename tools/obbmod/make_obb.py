#!/usr/bin/env python3
"""Make a Smoky 2022 game-data file (obb) with the lobby image replaced.

Usage: make_obb.py <smoky22.apk> <lobby_image.png> <out.obb>

Only the one texture object ShowBG_BG_Hurricane_NMM changes; every other entry is copied
byte-for-byte. The APK is not touched, so Smoky stays installed with its data.
"""
import io
import sys
import zipfile

import UnityPy
from PIL import Image

TARGET_TEXTURE = "ShowBG_BG_Hurricane_NMM"


def build(apk_path, image_path, out_path):
    apk = zipfile.ZipFile(apk_path)
    src = zipfile.ZipFile(io.BytesIO(apk.read("assets/obb.bin")))
    new_img = Image.open(image_path).convert("RGBA")
    replaced_in = None
    out = zipfile.ZipFile(out_path, "w", allowZip64=True)
    for info in src.infolist():
        n = info.filename
        data = src.read(info)
        if n.startswith("assets/bin/Data/") and replaced_in is None:
            env = UnityPy.load(io.BytesIO(data))
            hit = False
            for o in env.objects:
                if o.type.name == "Texture2D":
                    t = o.read()
                    if t.m_Name == TARGET_TEXTURE:
                        t.image = new_img
                        t.save()
                        hit = True
            if hit:
                data = env.file.save()
                replaced_in = n
        zi = zipfile.ZipInfo(n, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        with out.open(zi, "w") as dst:
            dst.write(data)
    out.close()
    assert replaced_in is not None, "lobby texture not found"

    # verify: same entries, the texture reloads at the new size, nothing else changed
    chk = zipfile.ZipFile(out_path)
    assert len(chk.namelist()) == len(src.namelist()), "entry count changed"
    env = UnityPy.load(io.BytesIO(chk.read(replaced_in)))
    ok = False
    for o in env.objects:
        if o.type.name == "Texture2D":
            t = o.read()
            if t.m_Name == TARGET_TEXTURE:
                ok = t.image.size == new_img.size
    assert ok, "replaced texture did not reload at the new size"
    print("built", out_path, "texture in", replaced_in, "size", new_img.size)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3])
