# -*- coding: utf-8 -*-
"""3 で使う、動画を読む物。"""
import json, subprocess
import numpy as np
from common import RULES

F = RULES["final"]
W, H = 54, 96


def probe(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    j = json.loads(o.stdout or "{}")
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a, b = map(int, v["avg_frame_rate"].split("/"))
    return v["width"], v["height"], a / b, float(j["format"]["duration"])


def frames(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H}:flags=area,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    if p.returncode or not p.stdout:
        raise RuntimeError("動画が読めない")
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W)


def runs(mask, fps, sec):
    out, s = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and s is None:
            s = i
        if not m and s is not None:
            if (i - s) / fps >= sec:
                out.append((s / fps, i / fps))
            s = None
    return out
