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
# The game re-copies its data file from the APK whenever the copy in Android/obb differs in
# size. The modded file is padded to the original size with a dummy entry the game never reads.
TARGET_SIZE = 609109641
PAD_NAME = "zz_size_pad.bin"


def pad_build(src_path, src, out_path, pad):
    """Copy the modded archive to out_path and append a stored dummy entry of `pad` bytes."""
    inp = zipfile.ZipFile(src_path)
    out = zipfile.ZipFile(out_path, "w", allowZip64=True)
    for info in inp.infolist():
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        with out.open(zi, "w") as dst, inp.open(info) as s:
            while True:
                b = s.read(1 << 20)
                if not b:
                    break
                dst.write(b)
    zi = zipfile.ZipInfo(PAD_NAME, date_time=(2020, 1, 1, 0, 0, 0))
    zi.compress_type = zipfile.ZIP_STORED
    with out.open(zi, "w") as dst:
        remaining = pad
        block = bytes(1 << 20)
        while remaining > 0:
            n = min(remaining, len(block))
            dst.write(block[:n])
            remaining -= n
    out.close()
    inp.close()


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

    import os
    pad = 0
    for _ in range(4):
        pad_build(out_path, src, out_path + ".tmp", pad)
        size = os.path.getsize(out_path + ".tmp")
        if size == TARGET_SIZE:
            os.replace(out_path + ".tmp", out_path)
            break
        pad += TARGET_SIZE - size
    assert os.path.getsize(out_path) == TARGET_SIZE, "could not match the original size"

    # verify: same entries, the texture reloads at the new size, nothing else changed
    chk = zipfile.ZipFile(out_path)
    names = [n for n in chk.namelist() if n != PAD_NAME]
    assert names == src.namelist(), "entries changed"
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
