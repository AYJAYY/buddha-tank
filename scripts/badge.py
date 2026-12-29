"""Badged JPG copies of the catalogue and layouts (renders/badged), plus catalogue_small.jpg.
blender -b --python scripts/badge.py -- [catalogue layout_lost_city ...]        (default: all)"""
import glob
import os
import sys

import bpy
import numpy as np

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "renders")
BADGE = os.path.join(R, "Actual render disclosure badge.png")


def read(path, width=None):
    i = bpy.data.images.load(path)
    i.colorspace_settings.name = "Non-Color"
    if width:
        i.scale(width, max(1, round(i.size[1] * width / i.size[0])))
    a = np.empty(i.size[0] * i.size[1] * 4, np.float32)
    i.pixels.foreach_get(a)
    return a.reshape(i.size[1], i.size[0], 4)


def write(a, path):
    a[..., 3] = 1
    o = bpy.data.images.new("o", a.shape[1], a.shape[0])
    o.colorspace_settings.name = "Non-Color"
    o.pixels.foreach_set(a.astype(np.float32).ravel())
    o.filepath_raw, o.file_format = path, "JPEG"
    o.save()


def trim(b):
    y, x = np.nonzero(b[..., 3] > .5)
    return b[y.min():y.max() + 1, x.min():x.max() + 1]


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = names or [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(R, "layout_*.png"))] + ["catalogue"]
    bpy.context.scene.render.image_settings.quality = 92
    raw = read(BADGE)
    share = trim(raw).shape[1] / raw.shape[1]               # the badge file has a wide clear border
    for n in names:
        a = read(os.path.join(R, n + ".png"))
        W = a.shape[1]
        b, o = trim(read(BADGE, int(W * .21 / share))), int(W * .0185)
        s, k = a[o:o + b.shape[0], o:o + b.shape[1]], b[..., 3:]
        s[..., :3] = s[..., :3] * (1 - k) + b[..., :3] * k
        write(a, os.path.join(R, "badged", n + "_badged.jpg"))
        if n == "catalogue":
            write(read(os.path.join(R, n + ".png"), 1600), os.path.join(R, "catalogue_small.jpg"))
        print("BADGE done", n)
