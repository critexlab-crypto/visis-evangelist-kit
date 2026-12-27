# -*- coding: utf-8 -*-
"""5 テロップの字が台本と同じか（違い・抜け）。"""
import difflib
from common import norm


def check(script, subs):
    bad = []
    want, got = norm("".join(script)), norm("".join(s["text"] for s in subs))
    if want != got:
        for op, a, b, c, d in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
            if op != "equal":
                bad.append(f"テロップが台本と違う: 台本「{want[max(0,a-4):b+4]}」→ テロップ「{got[max(0,c-4):d+4]}」")
    return bad
