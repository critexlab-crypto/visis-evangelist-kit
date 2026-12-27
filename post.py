# -*- coding: utf-8 -*-
"""投稿：ためた動画から、決めた回数と時刻で1本ずつ出す。
python post.py next [今の日時]     今出す物を1つ返す（無ければ「無い」）。実際に出すのは、それぞれのアプリの正式なつなぎ方で
python post.py done ファイル 投稿のURL   出した事を残す
"""
import datetime as D, glob, hashlib, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings
WORK = os.environ.get("VISIS_WORK", os.path.join(HERE, "work"))


def items():
    return [(p, json.load(open(p, encoding="utf-8"))) for p in sorted(glob.glob(os.path.join(WORK, "stock", "*.json")))]


def nxt(now):
    s = settings.load()
    m = settings.missing(s, "after")
    if m:
        return None, "使用者に聞く: " + m[0]["ask"]
    for k in s["kinds"]:
        c = s[k]
        h, mi = map(int, c["time"].split(":"))
        if now < now.replace(hour=h, minute=mi, second=0, microsecond=0):
            continue
        last = max((D.datetime.fromisoformat(x["posted"]).date() for _, x in items() if x["kind"] == k and x["posted"]), default=None)
        if last and (now.date() - last).days < int(c["every_days"]):
            continue
        for p, x in items():
            if x["kind"] == k and not x["posted"]:
                v = os.path.join(x["folder"], "final.mp4")
                if hashlib.sha256(open(v, "rb").read()).hexdigest()[:16] != x["sha"]:
                    return None, f"合格した後に動画が変わっている。出さない: {v}"
                if subprocess.run([sys.executable, os.path.join(HERE, "checks", "check_post.py"), p], capture_output=True).returncode:
                    return None, f"投稿の直前のチェックが不合格。出さない: {p}"
                return {"file": p, "video": v, "account": c["account"], "title": x["title"], "caption": x["caption"], "ai": True}, "出す"
    return None, "無い"


if __name__ == "__main__":
    if sys.argv[1] == "done":
        x = json.load(open(sys.argv[2], encoding="utf-8")); x["posted"], x["url"] = D.datetime.now().isoformat(timespec="seconds"), sys.argv[3]
        json.dump(x, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("残しました")
    else:
        r, why = nxt(D.datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else D.datetime.now())
        print(json.dumps(r, ensure_ascii=False, indent=1) if r else why)
