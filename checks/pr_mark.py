# -*- coding: utf-8 -*-
"""「PR」の透かし。作る側（つなぐ）とチェックが、同じ形・同じ場所を使う。

使い方: python pr_mark.py <元の動画.mp4> <透かし入り.mp4>
"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import RULES

P = RULES["pr"]


def mark():
    """RGBAの絵。暗い半透明の板に、白い字。どんな絵の上でも読める。"""
    im = Image.new("RGBA", (P["w"], P["h"]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, P["w"] - 1, P["h"] - 1), 14, fill=(0, 0, 0, P["box_alpha"]))
    f = next(x for x in P["fonts"] if os.path.exists(x))
    d.text((P["w"] / 2, P["h"] / 2), "PR", font=ImageFont.truetype(f, P["font_size"]), anchor="mm",
           fill=(255, 255, 255, P["text_alpha"]))
    return im


def shape():
    """字の所=1、板の所=0。"""
    a = np.asarray(mark()).astype(float)
    return (a[..., 0] * (a[..., 3] > 0)) / 255


def stamp(src, out):
    with tempfile.TemporaryDirectory() as t:
        mark().save(f"{t}/pr.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", f"{t}/pr.png", "-filter_complex",
                        f"[0:v][1:v]overlay={P['x']}:{P['y']}:format=auto,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?",
                        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-c:a", "copy", out], check=True)


if __name__ == "__main__":
    stamp(sys.argv[1], sys.argv[2])
