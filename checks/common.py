# -*- coding: utf-8 -*-
"""どの項目も使う物だけ。"""
import json, os, subprocess, sys
import numpy as np

os.environ.setdefault("HF_HUB_OFFLINE", "1")                    # 道具は setup で取った物だけを使う。外を見に行くと、毎回許可のボタンが出る

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = json.load(open(os.path.join(HERE, "rules.json"), encoding="utf-8"))
PUNCT = "、。，．！？!?「」『』（）()・…　 \n\r\t"


def norm(t):
    return "".join(c for c in t if c not in PUNCT)


def load_audio(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000",
                        "-f", "f32le", "-"], capture_output=True)
    if p.returncode or not p.stdout:
        raise RuntimeError("声のファイルが読めない: " + p.stderr.decode()[:200])
    return np.frombuffer(p.stdout, np.float32).copy()


def run(steps):
    """項目を順に見る。(名前, 関数, 段)。前の段がだめなら次の段は見ない。調べられない時は合格にしない。"""
    ng = None                                     # だめだった最初の段
    for name, fn, stage in steps:
        if ng is not None and ng < stage:
            print(f"[見ていない] {name}（前の項目を直してから）")
            continue
        try:
            bad = fn()
        except Exception as ex:
            print(f"[調べられない] {name}: {type(ex).__name__}: {ex}")
            print("不合格（調べられない物は合格にしない）")
            return 2
        print(f"[{'不合格' if bad else '合格'}] {name}")
        for b in bad:
            print("    ×", b)
        if bad and ng is None:
            ng = stage
    print("結果: 全部合格" if ng is None else "結果: 不合格")
    return int(ng is not None)
