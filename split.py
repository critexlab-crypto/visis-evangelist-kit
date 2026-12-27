# -*- coding: utf-8 -*-
"""台本の1文を、10字までのテロップに分ける。言葉の途中で切らない。助詞から始めない。"""
import re
from janome.tokenizer import Tokenizer

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "checks"))
from common import norm

_t, MAX, DROP = Tokenizer(), 10, "、。\n"


def chunks(line):
    """(1枚の中の言葉のまとまり) の一覧。まとまりは、色が変わる単位。"""
    units, cut = [], []                                          # cut: その前で必ず切る
    force, soft = False, 0
    for tk in _t.tokenize(line):
        s, pos = tk.surface, tk.part_of_speech.split(",")
        if all(c in DROP for c in s):
            force = True
            continue
        s = "".join(c for c in s if c not in DROP)
        if pos[0] in ("助詞", "助動詞"):                          # 「優しい、とは」は、「、」があっても離さない
            force = False
        joined = units and not force and (units[-1][0][-1].isdigit() or pos[0] in ("助詞", "助動詞", "記号") or pos[1] in ("接尾", "非自立") or units[-1][1] in ("接頭詞",)
                                          or (pos[0] == "名詞" and units[-1][1] == "名詞" and len(units[-1][0]) + len(s) <= MAX and re.fullmatch(r"[A-Za-z0-9.一-龥ァ-ヴー]+", units[-1][0] + s)))
        if joined and len(units[-1][0]) + len(s) > MAX and 0 < soft:   # 長い言い回しは「放って／おいていませんか」のように分ける
            a = units[-1][0]
            units[-1:] = [(a[:soft], "動詞"), (a[soft:], units[-1][1])]; cut.append(False); soft = 0
        if joined and len(units[-1][0]) + len(s) <= MAX:
            if pos[1] == "非自立" and pos[0] == "動詞":
                soft = len(units[-1][0])
            units[-1] = (units[-1][0] + s, pos[0])
        elif joined and (m := re.search("(なん|ありませ?)$", units[-1][0])) and m.start() > 1:   # 「1型コラーゲン／なんです」「良いことじゃ／ありません」
            a, i = units[-1][0], m.start()
            units[-1:] = [(a[:i], "名詞"), (a[i:] + s, pos[0])]; cut.append(False); soft = 0
        elif joined and pos[0] in ("助詞", "助動詞"):
            raise ValueError(f"「{units[-1][0]}{s}」が10字を超えます。短く言い換えてください")
        else:
            units.append((s, pos[0])); cut.append(force); soft = 0
        force = False
    # 一番きれいな分け方：枚数が少なく、長さがそろい、「、」の所で切れる
    n = len(units)
    best = [(0, [])] + [None] * n
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            L = sum(len(u[0]) for u in units[i:j])
            if L > MAX or best[i] is None:
                if L > MAX and j - i > 1:
                    break
                if L > MAX:
                    raise ValueError(f"1つの言葉が10字を超えています。短い言葉に変えてください: {units[i][0]}")
                continue
            c = best[i][0] + 10 + (7 - min(L, 7)) ** 2 + 40 * sum(cut[i + 1:j])
            if best[j] is None or c < best[j][0]:
                best[j] = (c, best[i][1] + [[u[0] for u in units[i:j]]])
    return best[n][1]
