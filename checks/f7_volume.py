# -*- coding: utf-8 -*-
"""19 音量。どの動画も同じ大きさに聞こえるか、割れていないか。"""
import re, subprocess
from common import RULES

V = RULES["volume"]


def measure(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = p.stderr[p.stderr.rfind("Summary:"):]
    i, k = re.search(r"I:\s+(-?[\d.]+) LUFS", s), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s)
    if p.returncode or not (i and k):
        raise RuntimeError("音の大きさが測れない")
    return float(i.group(1)), float(k.group(1))


def check(path):
    i, k = measure(path)
    bad = []
    if abs(i - V["lufs"]) > V["lufs_ok"]:
        bad.append(f"音が{'大きすぎる' if i > V['lufs'] else '小さすぎる'}（{i:.1f}、決まりは{V['lufs']}±{V['lufs_ok']}）")
    if k > V["peak_max"]:
        bad.append(f"音が割れるおそれ（一番大きい所 {k:.1f}、上限 {V['peak_max']}）")
    return bad
