# -*- coding: utf-8 -*-
"""4 名前の綴り。間違えた綴りを見つけて、正しい物を出す。"""
import re
from common import RULES


def check(texts):
    return [f"綴りが違う「{m.group()}」→「{r['ok']}」" for t in texts for r in RULES["words"]["names"]
            for m in re.finditer(r["re"], t)]
