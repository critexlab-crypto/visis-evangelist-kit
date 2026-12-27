# -*- coding: utf-8 -*-
"""1 動画の種類。"""
from common import RULES


def check(meta):
    k = meta.get("kind")
    return [] if k in RULES["kinds"] else [f"種類が無い／4つ以外: {k}"]
