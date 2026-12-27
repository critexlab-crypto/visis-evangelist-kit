# -*- coding: utf-8 -*-
"""文字化け：壊れた字と、テロップの字の形（フォント）に無い字を止める。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import ImageFont

BROKEN = re.compile("[\ufffd\ue000-\uf8ff\x00-\x08\x0b-\x1f]|縺|繧|繝|ã[\x80-\xbf‚ƒ]|譁|\\?{3,}|�")


def check(texts, font=None):
    from telop import FONT
    path = font or FONT
    if not os.path.exists(path):
        raise RuntimeError(f"テロップの字の形が入っていない（{path}）。setup.py を動かす")
    f = ImageFont.truetype(path, 40)
    shape = lambda c: (f.getbbox(c), bytes(f.getmask(c)))
    none, bad = shape("\U0010fffe"), []
    for t in texts:
        if BROKEN.search(t):
            bad.append(f"文字化けしている: 「{t}」")
            continue
        no = [c for c in dict.fromkeys(t) if not c.isspace() and shape(c) == none]
        if no:
            bad.append(f"テロップに出せない字がある（{'、'.join(no)}）。ふつうの字に変える: 「{t}」")
    return bad
