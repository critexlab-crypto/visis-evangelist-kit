# -*- coding: utf-8 -*-
"""3 薬機法。言ってはいけない言い方を止める。題名・投稿文にも同じ物を使う。
言葉だけでは分からない言い方（遠回しな言い方）は、見る担当が全部の文を読む（review_yakki.md）。"""
import re
from common import RULES

W = RULES["words"]


def check(texts):
    bad = []
    for t in texts:
        for r in W["ng"]:
            for m in re.finditer(r["re"], t):
                bad.append(f"使えない言葉「{m.group()}」（{r['why']}）: 「{t[:30]}」")
        for x in re.split(r"[。！？\n]", t):
            if "浸透" in x and not re.search("角質層|角層", x):
                bad.append(f"「浸透」に「角質層」が付いていない: 「{x[:30]}」")
    return bad
