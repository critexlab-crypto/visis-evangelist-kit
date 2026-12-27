# -*- coding: utf-8 -*-
"""チェック自身の試験。合成の声で正しい物を1つ作り、わざと間違えた物が止まるかを見る。"""
import copy, json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyopenjtalk
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINES = [["化粧品の裏の", "成分表、", "読めますか？"], ["見る所は、", "三つだけです。"],
         ["一つ目は、", "最初の五つです。"], ["成分は、", "量の多い順に", "書いてあります。"],
         ["二つ目は、", "肌に残る", "成分です。"], ["三つ目は、", "自分の肌に", "合うかどうかです。"]]


def tts(t):
    x, sr = pyopenjtalk.tts(t)
    x = x / 32768.0
    on = np.where(np.abs(x) > 0.01)[0]
    return x[on[0]:on[-1]], sr


def build():
    """句ごとに声を作ってつなぐので、本当の始まりの時刻が分かる。"""
    out, subs, t = [], [], 0.0
    def sil(s):
        out.append(np.zeros(int(s * 48000)))
        return s
    t += sil(0.4)
    for line in LINES:
        for p in line:
            x, sr = tts(p)
            assert sr == 48000
            subs.append({"start": round(t, 3), "end": round(t + len(x) / sr + 0.1, 3), "text": p.strip("、。")})
            out.append(x); t += len(x) / sr
            t += sil(0.12)
        t += sil(0.3)
    return np.concatenate(out), subs, ["".join(l) for l in LINES]


SRC = "https://visis.jp/blogs/beauty/test"


def save(d, audio, subs, script, kind="blog", src=SRC, ev=()):
    sf.write(f"{d}/voice.wav", audio, 48000)
    json.dump(subs, open(f"{d}/subs.json", "w"), ensure_ascii=False)
    open(f"{d}/script.txt", "w").write("\n".join(script))
    json.dump({"kind": kind, "source": src, "evidence": list(ev)} if kind else {"source": src}, open(f"{d}/meta.json", "w"))


def cases():
    A, S, T = build()
    c = lambda: copy.deepcopy(S)
    yield "正しい物", 0, "全部合格", (A, S, T)
    yield "種類が無い", 1, "種類が無い", (A, S, T, None)
    s = c(); s[3]["text"] = "見る所わ"; yield "テロップの字が違う", 1, "台本と違う", (A, s, T)
    s = c(); del s[5]; yield "テロップが1枚抜けた", 1, "台本と違う", (A, s, T)
    s = c(); s[3]["text"] = "見る所は、"; yield "「、」が付いている", 1, "が入っている", (A, s, T)
    s = c(); s[3]["text"] = "見る\n所は"; yield "2行になっている", 1, "が入っている", (A, s, T)
    s = c(); s[0]["text"] = "化粧品の裏の成分表読めますか"; yield "長すぎる", 1, "長すぎる", (A, s, T)
    s = c(); s[0]["text"], s[1]["text"] = "化粧品の裏の成", "分表"; yield "言葉の途中で切れた", 1, "途中で切れている", (A, s, T)
    s = c(); s[3]["text"], s[4]["text"] = "見る所", "は三つだけです"; yield "助詞から始まる", 1, "から始まっている", (A, s, T)
    s = c(); s[4]["start"] = s[3]["start"]; yield "時間が重なる", 1, "時間が重なる", (A, s, T)
    s = c()
    for x in s[8:]: x["start"] += 0.5; x["end"] += 0.5
    yield "途中から0.5秒遅い", 1, "秒遅い", (A, s, T)
    s = c()
    for x in s: x["start"] = max(0, x["start"] - 0.4); x["end"] -= 0.4
    s[0]["start"] = 0.0
    yield "全部0.4秒早い", 1, "秒早い", (A, s, T)
    yield "情報の元が他社のページ", 1, "情報の元が", (A, S, T, "blog", "https://example.com/a")
    yield "足した情報が美容サイト", 1, "論文や国", (A, S, T, "blog", SRC, ["https://pubmed.ncbi.nlm.nih.gov/1/", "https://beauty.example.com/"])
    s = c(); s[3]["text"] = "見る所わ"; yield "足した情報が論文（ほかの間違いだけで止まる）", 1, "[合格] 2 情報", (A, s, T, "blog", SRC, ["https://pubmed.ncbi.nlm.nih.gov/1/"])
    yield "情報の元がVISISに似た別のページ", 1, "情報の元が", (A, S, T, "blog", "https://visis.jp.example.com/a")
    for w in ("肌荒れが治ります。", "シワを改善します。", "刺激が少ないです。", "界面活性剤不使用です。"):
        yield f"使えない言葉（{w}）", 1, "使えない言葉", (A, S, [w] + T[1:])
    for w in ("Deep AGE Lotionです。", "Visisの化粧水。", "ビシスの化粧水。"):
        yield f"綴りの間違い（{w}）", 1, "綴りが違う", (A, S, [w] + T[1:])
    s = c()
    for x in s: x["start"] += 3; x["end"] += 3
    yield "最初の一言が3秒より後", 1, "最初の一言が", (A, s, T)
    # 声だけ別の文になっている（テロップと台本はそのまま）
    B = A.copy(); a, b = int(S[13]["start"] * 48000), int(S[15]["end"] * 48000)
    x, _ = tts("明日の天気は晴れでしょう"); x = x[:b - a]; B[a:b] = 0; B[a:a + len(x)] = x
    yield "声が別の事を言っている", 1, "[不合格] 9 ", (B, S, T)
    yield "声が空", 2, "調べられない", (np.zeros(0), S, T)
    yield "歌の正しい物", 0, "全部合格", (A, S, T, "song")
    s = c()
    for x in s[8:]: x["start"] += 3; x["end"] += 3
    yield "歌の途中から3秒遅い", 1, "秒遅い（歌", (np.concatenate([A, np.zeros(48000 * 4)]), s, T, "song")
    x, _ = tts("明日の天気は晴れでしょう。"); yield "歌詞と違う歌", 1, "歌が、歌詞と合っていない", (np.resize(np.concatenate([x, np.zeros(9600)]), len(A)), S, T, "song")


def main(text_only):
    ng = 0
    for name, code, word, args in cases():
        if text_only and name in ("正しい物", "途中から0.5秒遅い", "全部0.4秒早い", "声が別の事を言っている"):
            continue
        with tempfile.TemporaryDirectory() as d:
            save(d, *args)
            p = subprocess.run([sys.executable, f"{ROOT}/check_voice_subs.py", d], capture_output=True, text=True)
        ok = p.returncode == code and word in p.stdout
        ng += not ok
        print(f"[{'OK' if ok else 'NG'}] {name}: 終了コード{p.returncode}（期待{code}）")
        print("    " + p.stdout.strip().replace("\n", "\n    "))
        if not ok:
            print(p.stderr[-1500:])
    print(f"\n試験の間違い: {ng}件")
    sys.exit(1 if ng else 0)


if __name__ == "__main__":
    main("--text-only" in sys.argv)
