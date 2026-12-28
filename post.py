# -*- coding: utf-8 -*-
"""投稿：ためた動画から、決めた回数と時刻で1本ずつ、決めた投稿先に出す。1つの投稿先に1回だけ出す。
python post.py look                      まだ使用者が見ていない動画の一覧
python post.py ok ファイル "使用者の言葉"   使用者が見て「いいよ」と言った時だけ
python post.py next                      今出す物と、次にする事
python post.py done ファイル 投稿先 投稿のURL ／ fail ファイル 投稿先 "わけ"
"""
import datetime as D, glob, hashlib, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings
WORK = os.environ.get("VISIS_WORK", os.path.join(HERE, "work"))
MEDIA = settings.MEDIA


def items():
    """ためた動画。紹介コードが今の設定と違う物（コードを変える前に作った物）は、数に入れない。QRも古いままなので"""
    a = [(p, json.load(open(p, encoding="utf-8"))) for p in sorted(glob.glob(os.path.join(WORK, "stock", "*.json")))]
    return [(p, x) for p, x in a if x["posted"] or re.search(rf"[?&]ref={re.escape(str(settings.load().get('ref')))}(?![A-Za-z0-9_-])", x["caption"])]


def save(p, x):
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def video(x):
    return os.path.join(x["folder"], "final.mp4")


def sha(x):
    return hashlib.sha256(open(video(x), "rb").read()).hexdigest()[:16]


def seen(x):
    """使用者が見た時から、動画も文も変わっていないか"""
    return (x.get("ok") or {}).get("印") == mark(x)


def mark(x):
    return hashlib.sha256((sha(x) + x["title"] + x["caption"]).encode()).hexdigest()[:16]


def short(x):
    """Xの文：題名、URL、#PR だけの、短い1つ"""
    return f"{x['title']}\n{next(u for u in re.findall(r'https://[^ \n]+', x['caption']))}\n#PR"


def weight(t):
    """Xの字の数え方（280まで）：URLは23、半角は1、ほかは2"""
    return sum(23 if s.startswith("https://") else sum(1 if ord(c) < 0x1100 else 2 for c in s) for s in re.split(r"(https://\S+)", t))


def bad(p, x, media):
    """出す直前に、もう一度だけ見る"""
    if sha(x) != x["sha"]:
        return f"合格した後に動画が変わっている。出さない: {video(x)}"
    todo = [x] + ([{"title": None, "caption": short(x)}] if "x" in media else [])
    for t in todo:
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False); f.flush()
            if subprocess.run([sys.executable, os.path.join(HERE, "checks", "check_post.py"), f.name], capture_output=True).returncode:
                return f"投稿の直前のチェックが不合格。出さない: {p}"
    if "x" in media and weight(short(x)) > 280:
        return f"Xの文が長い。題名を短くする: {p}"


def left(x):
    """渡したのに、出たかどうかの答えが無い投稿先"""
    return [m for m in x.get("to") or [] if m not in (x.get("done") or {})]


def nxt(now):
    s = settings.load()
    m = settings.missing(s, "after")
    if m:
        return None, "使用者に聞く: " + m[0]["ask"]
    for p, x in items():
        if left(x):                                              # 途中で切れた時に、同じ物を2回出さない
            return None, f"前に渡した物の答えが無い: {p} の {'、'.join(left(x))}。もう一度は出さない。その投稿先を開いて、出ていれば done、出ていなければ fail で残す"
    why = "無い"
    for k in s["kinds"]:
        c = s[k]
        h, mi = map(int, c["time"].split(":"))
        if now < now.replace(hour=h, minute=mi, second=0, microsecond=0):
            continue
        last = max((D.datetime.fromisoformat(x["posted"]).date() for _, x in items() if x["kind"] == k and x["posted"]), default=None)
        if last and (now.date() - last).days < int(c["every_days"]):
            continue
        mine = [(p, x) for p, x in items() if x["kind"] == k and not x["posted"]]
        ready = [(p, x) for p, x in mine if s["see"] == "見ない" or seen(x)]
        if not ready:
            why = f"出す動画が無い（{settings.KINDS[k]}）。" + (f"使用者がまだ見ていない動画が{len(mine)}本ある。使用者に知らせる" if mine else "使用者に、新しい動画を作るか聞く")
            continue
        p, x = ready[0]; to = settings.places(c["account"]); b = bad(p, x, to)
        if b:
            return None, b
        return {"file": p, "video": video(x), "title": x["title"], "caption": x["caption"], "x": short(x), "to": to}, "出す"
    return None, why


HOW = {"youtube": "Shorts で出す。題名は「題名」、説明は「投稿文」。「子供向けではない」、AIの使用は「はい」", "x": "「Xの文」を1つだけ。続きの投稿に分けない"}


def tell(r):
    run = f"{sys.executable} {os.path.join(HERE, 'post.py')}"
    return f"""今出す動画: {r['video']}
題名: {r['title']}
投稿文:
{r['caption']}
Xの文:
{r['x']}

次にする事（1つずつ、続けて）:
""" + "\n".join(f"・{MEDIA[m][0]}：アカウントは「{a}」。" + HOW.get(m, "リール（縦の動画）で出し、「投稿文」を付ける。AIの表示を付けられる所では付ける")
                 + f"。出たら {run} done {r['file']} {m} 投稿のURL ／ 出せなければ {run} fail {r['file']} {m} \"わけ\"" for m, a in r["to"].items()) + """
守る事：
・出す前に、画面でアカウント名が同じかを見る。違えば切り替える。見られない時は、出さずに fail。
・文は1字も変えない。1つの投稿先に1回だけ。だめでも、もう一度は出さない。1つがだめでも、ほかは続ける。
・done の前に、出た投稿を開いて、アカウント、動画、題名のPR、文を見る。
・終わったら、投稿先ごとのURLと、出せなかった所を使用者に伝える。いいね、フォロー、返信はしない。"""


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "next":
        r, why = nxt(D.datetime.now())
        if r:
            x = json.load(open(r["file"], encoding="utf-8")); x["posted"], x["to"], x["done"] = D.datetime.now().isoformat(timespec="seconds"), list(r["to"]), {}
            save(r["file"], x)
        print(tell(r) if r else why)
    elif a[0] == "look":
        w = [(p, x) for p, x in items() if not x["posted"] and not seen(x)]
        print("\n\n".join(f"{p}\n動画: {video(x)}\n題名: {x['title']}\n投稿文:\n{x['caption']}" for p, x in w) + "\n\n使用者に、動画と文を見せる（声も聞いてもらう）。「いいよ」と言った物だけ ok" if w else "まだ見ていない動画は無い")
    else:
        x = json.load(open(a[1], encoding="utf-8"))
        if a[0] == "ok" and sha(x) != x["sha"]:
            sys.exit("合格した後に動画が変わっている。run.py go で、検査からやり直す")
        if a[0] == "ok":
            x["ok"] = {"印": mark(x), "言葉": a[2], "時": D.datetime.now().isoformat(timespec="seconds")}
        else:
            if a[2] not in (x.get("to") or []):
                sys.exit(f"渡していない投稿先: {a[2]}")
            if a[0] == "done" and not re.match(r"https://([a-z]+\.)*(" + MEDIA[a[2]][1] + ")/.", a[3]):
                sys.exit(f"{MEDIA[a[2]][0]}の投稿のURLではない: {a[3]}")
            x["done"][a[2]] = a[3] if a[0] == "done" else "出せなかった: " + a[3]
        save(a[1], x); print("残しました" + (f"。まだ: {'、'.join(left(x))}" if left(x) else ""))
