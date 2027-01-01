# -*- coding: utf-8 -*-
"""確かめる：一式の中身が一覧と同じか、道具がそろっているか、チェックが本当に止めるか。
python verify.py          確かめる（全部だと数分。--quick で中身が同じかだけ）
python verify.py --write  一覧を作る（置き場を作る人だけ）
python 新しい一式/verify.py into 今の一式  新しい物に入れ替える。設定と作りかけの動画は残る
"""
import hashlib, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
import settings                                                  # 一時置き場を広い所にする
HERE = os.path.dirname(os.path.abspath(__file__))
LIST, URL = "files.json", os.environ.get("VISIS_KIT_URL", "https://raw.githubusercontent.com/critexlab-crypto/visis-evangelist-kit/main/files.json")   # 置き場の一覧。空にすると、手元の一覧だけで見る
MINE = {"my-settings.json", LIST}


def now():
    out = {}
    for d, ds, fs in os.walk(HERE):
        ds[:] = [x for x in ds if x not in ("__pycache__", ".git", "work", "my-cast")]
        for f in fs:
            r = os.path.relpath(os.path.join(d, f), HERE)
            if r not in MINE:
                out[r] = hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest()
    return out


def get(name):
    """置き場から1つ取る。Muse は許可のボタンが押されるまで返事を待たせるので、長く待つ（短いと、押す前に時間切れになり、古い一式のまま進む。1月1日）"""
    for i in range(3):
        try:
            return urllib.request.urlopen(URL.rsplit("/", 1)[0] + "/" + urllib.parse.quote(name), timeout=240 if i == 0 else 20).read()
        except OSError as e:
            err = e; time.sleep(2 * i)
    raise RuntimeError(f"置き場につながらない（{err}）")


def want_list(net=True):
    return json.loads(get(LIST)) if URL and net else json.load(open(os.path.join(HERE, LIST)))


def repair():
    """違う物だけを置き場から取り直す。作りかけの動画（work）と設定は触らない。直した物の一覧を返す"""
    want, a = want_list(), now()
    if not URL:
        return []
    done = [f for f, h in want.items() if a.get(f) != h]
    new = {f: get(f) for f in done}
    for f, b in new.items():
        if hashlib.sha256(b).hexdigest() != want[f]:
            raise RuntimeError(f"取ってきた物が一覧と違う: {f}")
    json.dump(want, open(os.path.join(HERE, LIST), "w"), indent=0, sort_keys=True)
    for f, b in new.items():
        os.makedirs(os.path.dirname(os.path.join(HERE, f)) or HERE, exist_ok=True)
        open(os.path.join(HERE, f), "wb").write(b)
    for f in [f for f in a if f not in want]:                    # 余分な物は消さずに、よけておく
        p = os.path.join(HERE, "work", "_yobun", f); os.makedirs(os.path.dirname(p), exist_ok=True)
        os.replace(os.path.join(HERE, f), p); done.append(f)
    return done


def same(net=True):
    """置き場（GitHub）の一覧と、今の中身を比べる。違う物の一覧を返す。net=False は、手元の一覧と比べる"""
    a, want = now(), want_list(net)
    return [f"中身が違う／無い: {f}" for f, h in want.items() if a.get(f) != h] + [f"余分なファイル: {f}" for f in a if f not in want]


def into(to):
    """この一式を、使っている一式に入れる。使用者の物（設定、work）は読みも消しもしない"""
    old, new = os.path.join(to, LIST), json.load(open(os.path.join(HERE, LIST)))
    if same(False) or not os.path.exists(old):
        print("入れ替えない: 新しい一式が壊れているか、入れる先が一式ではない"); return 1
    for f in json.load(open(old)):
        if f not in new and os.path.exists(os.path.join(to, f)):
            os.remove(os.path.join(to, f))
    diff = [f for f, h in new.items() if not os.path.exists(os.path.join(to, f)) or hashlib.sha256(open(os.path.join(to, f), "rb").read()).hexdigest() != h]
    for f in [*diff, LIST]:
        os.makedirs(os.path.dirname(os.path.join(to, f)) or to, exist_ok=True); shutil.copyfile(os.path.join(HERE, f), os.path.join(to, f))
    print("入れ替えた物:", "、".join(diff) or "無い"); return subprocess.call([sys.executable, os.path.join(to, "verify.py"), "--quick"])


def why(out, err):
    """だめだった試験だけの、名前と理由。合格した試験の中の「わざと間違えた物を止めた」文は出さない"""
    got, ng = [], False
    for x in out.splitlines():
        ng = x.startswith("[NG]") or ng and x[:1] in (" ", "")
        if ng and re.match(r"\[NG\]|\s*(×|\[不合格\]|\[調べられない\])", x):
            got.append(x)
    return got[:20] or [x for x in err.splitlines() if x.strip()][-4:]


def main():
    if sys.argv[1:2] == ["into"]:
        return into(os.path.abspath(os.path.expanduser(sys.argv[2])))
    if "--write" in sys.argv:
        json.dump(now(), open(os.path.join(HERE, LIST), "w"), indent=0, sort_keys=True); print("一覧を作りました"); return 0
    bad = same(False)                                            # 外は見に行かない（Muse は許可のボタンで止まる）。新しい物を見に行くのは run.py new
    if "--quick" not in sys.argv:
        bad += [f"{c} が無い" for c in ("ffmpeg", "ffprobe") if not shutil.which(c)]
        for t in ("checks/tests/run_words_tests.py", "checks/tests/run_post_tests.py", "checks/tests/run_final_tests.py", "checks/tests/run_tests.py", "tests/e2e.py"):
            r = subprocess.run([sys.executable, os.path.join(HERE, t)], capture_output=True, text=True)
            print("合格" if not r.returncode else "だめ", t)
            if r.returncode:
                bad.append(f"試験がだめ: {t}\n    " + "\n    ".join(why(r.stdout, r.stderr)))
    print("\n".join("× " + b for b in bad) or "全部合格")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
