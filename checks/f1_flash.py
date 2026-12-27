# -*- coding: utf-8 -*-
"""14 チカチカ（つなぎ目の光も含む）。"""
import numpy as np
from f0_video import F, H, W


def flashes(fr, fps):
    """チカチカを探す。(1)明るさが跳ねて、0.2秒以内にまた跳ねる（つなぎ目の光も含む）
    (2)同じ絵なのに明るさだけ急に変わる。場面の切り替えは1回だけ変わるので数えない。"""
    f = fr.astype(np.float32)
    a, b = (round(y * H / 1920) for y in F["telop_band"])      # テロップの帯は、字が出入りするので明るさに入れない
    use = np.ones(H, bool)
    use[a:b] = False
    g = np.stack([f[:, [y for y in range(r * H // 3, (r + 1) * H // 3) if use[y]], c * W // 2:(c + 1) * W // 2].mean((1, 2))
                  for r in range(3) for c in range(2)], 1)      # 画面を6つに分ける
    d, L, n = np.diff(g, axis=0), F["flash_level"], max(1, round(F["flash_max_sec"] * fps))
    hit = []
    for t in range(len(d)):
        for k in range(1, min(n, len(d) - 1 - t) + 1):
            both = (np.abs(d[t]) > L) & (np.abs(d[t + k]) > L)
            back = d[t] * d[t + k] < 0
            flat = k >= 2 and (np.abs(d[t + 1:t + k]) < L / 3).all()              # なめらかな重ねは除く
            if (both & (back | flat)).any():
                hit.append((t + 1) / fps)
                break
        else:
            m = f[t + 1].mean() - f[t].mean()
            if abs(m) > F["same_picture_level"]:
                x, y = f[t] - f[t].mean(), f[t + 1] - f[t + 1].mean()
                if (x * y).sum() / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-6) > F["same_picture_match"]:
                    hit.append((t + 1) / fps)
    out = []
    for t in hit:
        if not out or t - out[-1] > 0.5:
            out.append(t)
    return out


def check(fr, fps):
    return [f"{t:.1f}秒: 画面がチカッとする（明るさが急に変わる）" for t in flashes(fr, fps)]
