# -*- coding: utf-8 -*-
"""投稿の直前のチェック：題名の「PR」、投稿文の #PR とURL、使えない言葉、名前の綴り。

使い方: python check_post.py <post.json>   {"title": "...", "caption": "...", "url_in_caption": true}
Xのように題名が無い所は "title": null にする（その時は投稿文だけを見る）。
終了コード: 0=合格 1=不合格 2=調べられない（どちらも投稿しない）
"""
import json, re, sys
import v7_words, v8_names
from common import RULES, run


def title(p):
    if "title" not in p:
        return ["題名の欄が無い"]
    if p["title"] is None:
        return []
    return [] if re.search(r"(?<![A-Za-z])PR(?![A-Za-z])", p["title"]) else [f"題名に「PR」が無い: 「{p['title']}」"]


def tag(p):
    tags = re.findall(r"[#＃]([^\s#＃]+)", p["caption"])
    if "PR" not in tags:
        return ["投稿文に #PR が無い"]
    return [] if tags[0] == "PR" else ["#PR がほかのタグに埋もれている（タグの一番前に置く）"]


def url(p):
    u = re.findall(r"https://[^\s]+", p["caption"])
    ok = any(re.match(r"https://(www\.)?visis\.jp/", x) and "utm_" in x and re.search(r"[?&]ref=[A-Za-z0-9_-]{2,}", x) for x in u)
    return [] if ok else ["計測用のタグと紹介コードが付いた、VISISのURLが無い"]


def main(path):
    D = {}

    def files():
        D.update(json.load(open(path, encoding="utf-8")))
        if not isinstance(D.get("caption"), str) or not D["caption"].strip():
            raise RuntimeError("投稿文が無い")
        return []
    texts = lambda: [t for t in (D.get("title"), D["caption"]) if t]
    return run([("ファイル", files, 0), ("題名のPR", lambda: title(D), 0), ("投稿文の#PR", lambda: tag(D), 0),
                ("計測用のURL", lambda: url(D), 0), ("薬機法", lambda: v7_words.check(texts()), 0),
                ("名前の綴り", lambda: v8_names.check([re.sub(r'https?://\S+', '', t) for t in texts()]), 0)])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
