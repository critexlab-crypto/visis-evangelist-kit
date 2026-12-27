# -*- coding: utf-8 -*-
"""鍵やお客さんの情報が混ざっていないか。GitHubに入れる前に必ず動かす。1つでも見つかれば入れない。"""
import os, re, sys
PAT = {"鍵": r"ghp_|github_pat_|gh[osu]_[A-Za-z0-9]{10}|\bsk-[A-Za-z0-9_-]{16}|shp(at|ss|ca)_|AKIA[0-9A-Z]{12}|AIza[0-9A-Za-z_-]{20}|xox[abp]-|PRIVATE KEY|ssh-(rsa|ed25519) AAAA|eyJ[A-Za-z0-9_-]{20,}\.",
       "パスワード": r"(?i)(password|passwd|secret|token|api[_-]?key)[\"']?\s*[:=]\s*[\"'][^\"'\s]{6,}",
       "メール": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", "電話": r"\b0\d{1,3}-\d{2,4}-\d{4}\b",
       "人の名前": r"足[立]|アキ[ラ]", "紹介コード": r"[?&](ref|code|coupon|discount)=(?!【|\{|T\b|A1B2C3\b)[^&\s\"']+"}


def scan(root):
    bad = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in (".git", "__pycache__")]
        for f in fs:
            p = os.path.join(d, f)
            if os.path.basename(p) == "secret_scan.py":
                continue
            if f in (".env", "id_rsa", "id_ed25519") or f.endswith((".pem", ".key", ".p12")):
                bad.append(f"{p}: 鍵のファイル")
            t = open(p, "rb").read().decode("utf-8", "ignore")
            bad += [f"{p}: {n}らしい物" for n, r in PAT.items() if re.search(r, t)]
    return bad


if __name__ == "__main__":
    b = scan(sys.argv[1])
    print("\n".join("× " + x for x in b) or "鍵もお客さんの情報も無い")
    sys.exit(1 if b else 0)
