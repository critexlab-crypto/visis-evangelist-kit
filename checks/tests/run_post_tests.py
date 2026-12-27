# -*- coding: utf-8 -*-
"""投稿の直前のチェックの試験。"""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = "https://visis.jp/blogs/beauty/a?utm_source=youtube&ref=A1B2C3"
C = f"成分表の見方です。\n{U}\n#PR #スキンケア"
CASES = [("正しい物", 0, "全部合格", "PR 「化粧品の成分表」", C), ("題名が無い所（X）", 0, "全部合格", None, C),
         ("題名にPRが無い", 1, "題名に", "化粧品の成分表", C), ("PRに見える別の言葉", 1, "題名に", "PRICEの話", C),
         ("#PRが無い", 1, "#PR が無い", "PR 成分表", C.replace("#PR ", "")), ("#PREMIUMだけ", 1, "#PR が無い", "PR 成分表", C.replace("#PR", "#PREMIUM")),
         ("#PRが後ろに埋もれる", 1, "埋もれている", "PR 成分表", f"{U}\n#スキンケア #美容 #PR"),
         ("計測のタグが無い", 1, "URLが無い", "PR 成分表", C.replace("?utm_source=youtube&ref=A1B2C3", "")),
         ("紹介コードが無い", 1, "URLが無い", "PR 成分表", C.replace("&ref=A1B2C3", "")),
         ("使えない言葉", 1, "使えない言葉", "PR 肌荒れが治る", C), ("綴りの間違い", 1, "綴りが違う", "PR Deep AGE Lotion", C),
         ("投稿文が空", 2, "調べられない", "PR 成分表", "")]
ng = 0
with tempfile.TemporaryDirectory() as d:
    for name, code, word, t, c in CASES:
        json.dump({"title": t, "caption": c}, open(f"{d}/p.json", "w"), ensure_ascii=False)
        p = subprocess.run([sys.executable, f"{ROOT}/check_post.py", f"{d}/p.json"], capture_output=True, text=True)
        ok = p.returncode == code and word in p.stdout
        ng += not ok
        print(f"[{'OK' if ok else 'NG'}] {name}: 終了コード{p.returncode}（期待{code}）" + ("" if ok else "\n" + p.stdout + p.stderr[-800:]))
print(f"試験の間違い: {ng}件")
sys.exit(1 if ng else 0)
