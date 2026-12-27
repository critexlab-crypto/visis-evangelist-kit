# -*- coding: utf-8 -*-
"""22 最初の一言が3秒以内に始まるか。人が止まるかどうかは、ここでは分からない。"""
from common import RULES


def check(subs):
    s = min(x["start"] for x in subs)
    return [] if s < RULES["hook_sec"] else [f"最初の一言が{s:.1f}秒から（{RULES['hook_sec']}秒より前に始める）"]
