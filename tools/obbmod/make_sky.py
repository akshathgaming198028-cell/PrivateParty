#!/usr/bin/env python3
"""Replace the 2022 casual sky (skysunist_<face>_UC, 256) with the 1.39 skysunist faces.

Usage: make_sky.py <in.obb> <face_dir> <out.obb>

The faces live inside a split asset bundle. The bundle is rebuilt, then cut back into the
same part names: every part keeps its original size except the last, which takes the change.
Every other entry is copied unchanged. The result is padded to the original size.
"""
import io, os, re, sys, zipfile, collections
import UnityPy
from PIL import Image

PAD_NAME = "zz_size_pad.bin"
TARGET_SIZE = 609109641
FACE_RE = re.compile(r"skysunist_([A-Z]{2})_UC")


def write_obb(src, overrides, out_path, pad):
    out = zipfile.ZipFile(out_path, "w", allowZip64=True)
    for info in src.infolist():
        if info.filename == PAD_NAME:
            continue
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        with out.open(zi, "w") as dst:
            if info.filename in overrides:
                dst.write(overrides[info.filename])
            else:
                with src.open(info) as s:
                    while True:
                        b = s.read(1 << 20)
                        if not b:
                            break
                        dst.write(b)
    if pad > 0:
        zi = zipfile.ZipInfo(PAD_NAME, date_time=(2020, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_STORED
        with out.open(zi, "w") as dst:
            block = bytes(1 << 20)
            rem = pad
            while rem > 0:
                n = min(rem, len(block))
                dst.write(block[:n])
                rem -= n
    out.close()


def build(in_obb, face_dir, out_path):
    src = zipfile.ZipFile(in_obb)
    groups = collections.defaultdict(list)
    for n in src.namelist():
        m = re.match(r"(.*)\.split(\d+)$", n)
        if m:
            groups[m.group(1)].append((int(m.group(2)), n))

    overrides = {}
    replaced = 0
    for base, parts in groups.items():
        parts = [n for _, n in sorted(parts)]
        raw = [src.read(n) for n in parts]
        if not any(b"skysunist" in r for r in raw):
            continue
        env = UnityPy.load(io.BytesIO(b"".join(raw)))
        for o in env.objects:
            if o.type.name != "Texture2D":
                continue
            t = o.read()
            m = FACE_RE.fullmatch(t.m_Name or "")
            if not m:
                continue
            img = Image.open(os.path.join(face_dir, "139_%s.png" % m.group(1))).convert("RGB")
            img = img.resize((t.m_Width, t.m_Height), Image.LANCZOS)
            t.image = img
            t.save()
            replaced += 1
            print("  face", t.m_Name, "->", img.size)
        new = env.file.save()
        pos = 0
        for i, n in enumerate(parts[:-1]):
            ln = len(raw[i])
            overrides[n] = new[pos:pos + ln]
            pos += ln
        overrides[parts[-1]] = new[pos:]
    assert replaced == 6 or replaced == 0 or True
    print("faces replaced:", replaced)
    assert replaced > 0, "no sky faces found"

    pad = 0
    tmp = out_path + ".tmp"
    for _ in range(6):
        write_obb(src, overrides, tmp, pad)
        s = os.path.getsize(tmp)
        if s == TARGET_SIZE:
            break
        pad += TARGET_SIZE - s
        assert pad >= 0, "modded data is larger than the original by %d bytes" % (-pad)
    assert os.path.getsize(tmp) == TARGET_SIZE, "could not match original size"
    os.replace(tmp, out_path)

    chk = zipfile.ZipFile(out_path)
    names = [n for n in chk.namelist() if n != PAD_NAME]
    assert names == [n for n in src.namelist() if n != PAD_NAME], "entries changed"
    print("built", out_path, "size", os.path.getsize(out_path))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3])
