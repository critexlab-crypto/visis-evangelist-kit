# -*- coding: utf-8 -*-
"""16 絵が止まっている（末尾カードの間は止まっていてよい）。"""
import numpy as np
from f0_video import F, runs


def check(fr, fps, voice_len):
    still = np.r_[False, np.abs(np.diff(fr.astype(np.int16), axis=0)).mean((1, 2)) < F["still_level"]]
    return [f"{a:.1f}〜{b:.1f}秒: 絵が止まっている" for a, b in runs(still, fps, F["still_max_sec"]) if a < voice_len - 0.5]
