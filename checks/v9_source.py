# -*- coding: utf-8 -*-
"""2 情報の元。軸はVISISのページ。足す時は、論文か、国・学会のページだけ。"""
from urllib.parse import urlparse
from common import RULES


def check(meta):
    u = urlparse(meta.get("source") or "")
    bad = []
    if not (u.scheme == "https" and u.hostname in RULES["source_hosts"] and u.path.strip("/")):
        bad.append(f"情報の元がVISISの記事や章ではない: {meta.get('source')}")
    for e in meta.get("evidence") or []:
        h = urlparse(e).hostname or ""
        if h not in RULES["evidence_hosts"] and not h.endswith(tuple(RULES["evidence_suffix"])):
            bad.append(f"足した情報が、論文や国・学会のページではない: {e}")
    return bad
