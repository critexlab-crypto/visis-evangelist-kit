# -*- coding: utf-8 -*-
"""映像を作る前のチェック：声・台本・テロップが合っているか。

使い方: python check_voice_subs.py <フォルダ>
フォルダの中: meta.json {"kind": "blog", "source": "https://visis.jp/..."} / script.txt（話す文を1行ずつ）
              voice.wav か voice.mp3（完成した1本の声） / subs.json [{"start","end","text"}]
終了コード: 0=合格 1=不合格 2=調べられない（不合格と同じ扱い。合格にはしない）
"""
import json, os, sys
import v1_kind, v2_words, v3_show, v4_breaks, v5_timing, v6_heard
import v7_words, v8_names, v9_source, v10_hook
from common import load_audio, norm, run


def main(folder):
    r = lambda n: os.path.join(folder, n)
    D = {}

    def files():
        D["meta"] = json.load(open(r("meta.json"), encoding="utf-8"))
        D["script"] = [l.strip() for l in open(r("script.txt"), encoding="utf-8") if l.strip()]
        D["subs"] = json.load(open(r("subs.json"), encoding="utf-8"))
        voice = next((r(n) for n in ("voice.wav", "voice.mp3") if os.path.exists(r(n))), None)
        if not (D["script"] and D["subs"] and voice):
            raise RuntimeError("台本・テロップ・声のどれかが無い")
        D["audio"] = load_audio(voice)
        return []

    song = lambda: D["meta"]["kind"] == "song"

    def words():
        spans, p = [], 0                                         # 1行ごとの、最初のテロップの始まりと、最後のテロップの終わり
        at = [x for x in D["subs"] for _ in norm(x["text"])]
        for l in D["script"]:
            n = len(norm(l)); spans.append((at[p]["start"], at[p + n - 1]["end"])); p += n
        if not song():
            return v6_heard.check(D["audio"], D["script"], spans)
        return v6_heard.check_song(v6_heard.lines_at(D["audio"], D["script"]), D["script"], [a for a, _ in spans])

    return run([
        ("ファイル", files, 0),
        ("1 種類", lambda: v1_kind.check(D["meta"]), 0),
        ("2 情報の元", lambda: v9_source.check(D["meta"]), 0),
        ("3 薬機法", lambda: v7_words.check(D["script"]), 0),
        ("4 名前の綴り", lambda: v8_names.check(D["script"]), 0),
        ("22 3秒のフック", lambda: v10_hook.check(D["subs"]), 0),
        ("5 台本と同じ字", lambda: v2_words.check(D["script"], D["subs"]), 0),
        ("6 長さと出る時間", lambda: v3_show.check(D["subs"], len(D["audio"]) / 16000), 0),
        ("7 切れ方", lambda: v4_breaks.check(D["script"], D["subs"]), 1),
        ("8 声との時刻", lambda: [] if song() else v5_timing.check(D["audio"], D["subs"]), 2),
        ("9 声と台本", words, 2),
    ])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
