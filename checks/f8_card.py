# -*- coding: utf-8 -*-
"""20 終わりのカード。声のすぐ後から4秒あり、QR2つが本当に読めて、行き先が合っているか。"""
import subprocess
import cv2, numpy as np, zxingcpp
from common import RULES

C = RULES["card"]


def grab(path, t, w, h):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                       capture_output=True)
    if len(p.stdout) != w * h:
        raise RuntimeError("カードの絵が読めない")
    return np.frombuffer(p.stdout, np.uint8).reshape(h, w)


def check(path, w, h, dur, voice_len, urls):
    bad = []
    if abs(dur - voice_len - C["sec"]) > C["sec_ok"]:
        bad.append(f"声の後が{dur - voice_len:.1f}秒（カードは{C['sec']}秒）")
    for name, t in (("出てすぐ", voice_len + .35), ("最後", dur - .3)):
        g = cv2.resize(grab(path, t, w, h), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)    # スマホの画面くらいに小さくして読む
        got = {b.text for b in zxingcpp.read_barcodes(g)}
        for u in urls:
            if u not in got:
                bad.append(f"カードが{name}の時に、QRが読めない／行き先が違う: {u}")
    return bad
