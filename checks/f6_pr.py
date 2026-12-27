# -*- coding: utf-8 -*-
"""23 「PR」の透かしが、最初から最後まで読める濃さで出ているか。"""
import subprocess
import numpy as np
from common import RULES
from pr_mark import shape

P = RULES["pr"]


def check(path):
    w, h = P["w"], P["h"]
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"crop={w}:{h}:{P['x']}:{P['y']},fps={P['look_fps']}:round=up,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    if p.returncode or not p.stdout:
        raise RuntimeError("動画の「PR」の所が読めない")
    fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, h, w).astype(float)
    m = shape()
    text, box = m > 0.9, m < 0.1
    box[:16] = box[-16:] = False
    box[:, :16] = box[:, -16:] = False
    use = text | box
    k = m[use] - m[use].mean()
    bad = []
    for i, f in enumerate(fr):
        v = f[use] - f[use].mean()
        like = float((v * k).sum() / (np.linalg.norm(v) * np.linalg.norm(k) + 1e-9))
        diff = float(f[text].mean() - f[box].mean())
        if like < P["min_like"] or diff < P["min_diff"]:
            bad.append(i / P["look_fps"])
    if not bad:
        return []
    why = "最初から出ていない" if bad[0] == 0 else "途中で消える・薄くなる"
    return [f"「PR」の透かしが無い／読めない（{why}）: {bad[0]:.1f}秒から、{len(bad)}か所"]
