# -*- coding: utf-8 -*-
"""15 黒い画面。"""
from f0_video import F, runs


def check(fr, fps):
    dark = fr.reshape(len(fr), -1).mean(1) < F["black_level"]
    return [f"{a:.1f}〜{b:.1f}秒: 黒い画面" for a, b in runs(dark, fps, 2 / fps)]
