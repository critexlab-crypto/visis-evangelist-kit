# -*- coding: utf-8 -*-
"""17 大きさと長さ。"""
from f0_video import F


def check(w, h, dur, voice_len):
    bad = [] if (w, h) == tuple(F["size"]) else [f"大きさが違う: {w}×{h}"]
    if dur < voice_len:
        bad.append(f"声の途中で終わる（動画{dur:.1f}秒／声{voice_len:.1f}秒）")
    return bad
