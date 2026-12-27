# -*- coding: utf-8 -*-
"""18 合格した声から動いていないか。"""
import numpy as np
from f0_video import F


def voice_shift(video, voice):
    """完成した動画の声が、合格した声から動いていないか。5秒ごとに実際のずれを測る。"""
    out, sr, pad = [], 16000, 16000
    v = np.concatenate([np.zeros(pad, np.float32), video, np.zeros(pad + 5 * sr, np.float32)])
    for a in range(0, len(voice) - sr, 5 * sr):
        x = voice[a:a + 5 * sr]
        if np.sqrt((x ** 2).mean()) < 0.003:
            continue
        y = v[a:a + len(x) + 2 * pad]
        n = 1 << int(np.ceil(np.log2(len(y) + len(x))))
        c = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(x, n)), n)[:len(y) - len(x) + 1]
        i = int(c.argmax())
        s = y[i:i + len(x)]
        r = c[i] / (np.linalg.norm(x) * np.linalg.norm(s) + 1e-9)
        out.append((a / sr, (i - pad) / sr, r))
    return out


def check(video, ref):
    bad = []
    for t, s, r in voice_shift(video, ref):
        if r < F["voice_match"]:
            bad.append(f"{t:.0f}秒から: 声が合格した物と違う（一致{r:.2f}）")
        elif abs(s) > F["voice_shift_sec"]:
            bad.append(f"{t:.0f}秒から: 声が{abs(s):.2f}秒動いている")
    return bad
