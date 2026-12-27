# -*- coding: utf-8 -*-
"""6 テロップの長さ・出ている時間・重なり。"""
from common import RULES, norm


def check(subs, audio_len):
    bad = []
    prev = 0.0
    for i, s in enumerate(subs, 1):
        t = s["text"]
        if not norm(t):
            bad.append(f"{i}枚目: 文字が無い")
        if len(norm(t)) > RULES["max_chars"]:
            bad.append(f"{i}枚目「{t}」: 長すぎる（{len(norm(t))}字、上限{RULES['max_chars']}字）")
        if any(c in t for c in RULES["sub_ng_marks"]):
            bad.append(f"{i}枚目「{t!r}」: 「、」「。」か、改行が入っている（1行だけにする）")
        if s["end"] - s["start"] < RULES["min_show_sec"]:
            bad.append(f"{i}枚目「{t}」: 出ている時間が短い（{s['end']-s['start']:.2f}秒）")
        if s["start"] < prev - 0.001:
            bad.append(f"{i}枚目「{t}」: 前のテロップと時間が重なる")
        if s["start"] < 0 or s["end"] > audio_len + 0.5:
            bad.append(f"{i}枚目「{t}」: 声の長さ（{audio_len:.2f}秒）の外に出ている")
        prev = s["end"]
    return bad
