# -*- coding: utf-8 -*-
"""7 テロップの切れ方。"""
import re
from common import norm


def check(script, subs):
    """言葉の途中で切れていないか、助詞から始まっていないか。"""
    from janome.tokenizer import Tokenizer
    tk = Tokenizer()
    starts, pos = {}, 0
    for line in script:
        for t in tk.tokenize(line):
            n = norm(t.surface)
            if n:
                starts[pos] = (t.surface, t.part_of_speech.split(",")[0])
                pos += len(n)
    bad, p = [], 0
    for i, s in enumerate(subs, 1):
        if p not in starts:
            bad.append(f"{i}枚目「{s['text']}」: 言葉の途中で切れている")
        elif starts[p][1] in ("助詞", "助動詞") and not re.match("なん(です|だ)|あり(ません|ます)", s["text"]):   # 「なんです」「ありません」は、そこから始まっても自然
            bad.append(f"{i}枚目「{s['text']}」: 「{starts[p][0]}」から始まっている（前の言葉と離れている）")
        p += len(norm(s["text"]))
    return bad
