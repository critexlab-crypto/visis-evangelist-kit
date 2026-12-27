# -*- coding: utf-8 -*-
"""9 声が台本どおりに話しているか。漢字どうしは比べない（読み間違いが見えない）。両方をかなにして、音で比べる。"""
import difflib, json, os, re
import numpy as np
from common import RULES, norm


TABLE = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "yomi.json"), encoding="utf-8"))
SAY, READ = TABLE["渡す書き方"], TABLE["正しい読み"]


def say(t):
    for k in sorted(SAY, key=len, reverse=True):
        t = t.replace(k, SAY[k])
    return t


def flat(k):
    """同じに聞こえる音をそろえる"""
    for a, b in (("ヴィ", "ビ"), ("ウィ", "ビ"), ("ヂ", "ジ"), ("ヅ", "ズ"), ("・", "")):
        k = k.replace(a, b)
    return re.sub("(?<=[オコソトノホモヨロゴゾドボポョ])ウ", "ー", re.sub("(?<=[エケセテネヘメレゲゼデベペ])イ", "ー", k))


def misread(script, heard):
    """読み間違えやすい言葉（表）を、1つずつ音で確かめる。間違えた文の番号と言葉を返す"""
    h, out = flat(heard), []
    for i, line in enumerate(script):
        rest = line
        for w in sorted(READ, key=len, reverse=True):
            if w in rest:
                rest = rest.replace(w, "")
                if flat(READ[w]) not in h:
                    out.append((i, w))
    return out


def kana(t):
    import pyopenjtalk
    return re.sub("[^ァ-ヴー]", "", pyopenjtalk.g2p(norm(t), kana=True)) if norm(t) else ""


def lines_at(audio, script):
    """歌：聞き取った時刻から、1行ごとの始まり（分からない行は None）と、合っている割合。台本は教えない"""
    from faster_whisper import WhisperModel
    m = WhisperModel(RULES["asr_model"], device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, language="ja", beam_size=5, condition_on_previous_text=False, word_timestamps=True)
    heard, when = "", []
    for w in (w for s in segs for w in s.words):
        k = flat(kana(w.word)); heard += k; when += [w.start + (w.end - w.start) * i / len(k) for i in range(len(k))]
    return match([flat(kana(say(l))) for l in script], heard, when)


def match(parts, heard, when):
    at = {a + i: when[b + i] for a, b, n in difflib.SequenceMatcher(None, "".join(parts), heard, autojunk=False).get_matching_blocks() for i in range(n)}
    out, p = [], 0
    for k in parts:
        hit = [i for i in range(len(k)) if p + i in at]
        out.append((at[p + hit[0]] if hit and hit[0] < 3 else None, len(hit) / max(1, len(k)))); p += len(k)
    return out


def check_song(got, script, starts):
    """歌：歌詞と合っているか、テロップの時刻が歌と合っているか。数字は、本物の歌2曲40行で測った物（12月28日。ふつうは0.7秒までの差。間違いの1行だけ2.8秒）"""
    S = RULES["song"]
    know = [(l, t, s) for l, (t, _), s in zip(script, got, starts) if t is not None]
    all_ = sum(r for _, r in got) / len(got)
    print(f"    歌の聞き取りとの一致: {all_:.0%}、時刻が分かった行 {len(know)}/{len(script)}")
    if all_ < S["min_match"]:
        return [f"歌が、歌詞と合っていない（一致 {all_:.0%}）。歌詞と違う曲か、歌が聞き取りにくい曲。別の曲を選ぶ"]
    if len(know) < len(script) / 2:
        raise RuntimeError("歌の時刻が、半分より多くの行で分からない")
    return ([f"歌詞「{l}」: 歌に無い（一致 {r:.0%}）" for l, (_, r) in zip(script, got) if r < S["min_line"]]
            + [f"歌詞「{l}」: 歌より{abs(s - t):.1f}秒{'遅い' if s > t else '早い'}（歌 {t:.1f}秒／テロップ {s:.1f}秒）" for l, t, s in know if abs(s - t) > S["max_diff"]])


def check(audio, script):
    """声を聞き取って、台本に無い言葉・抜けた文を見つける。台本を教えずに聞き取る（教えると、読み間違いが台本どおりに直って見えなくなる）。"""
    from faster_whisper import WhisperModel
    m = WhisperModel(RULES["asr_model"], device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, language="ja", beam_size=5, condition_on_previous_text=False)
    heard = kana("".join(s.text for s in segs))
    parts = [kana(say(l)) for l in script]
    sm = difflib.SequenceMatcher(None, "".join(parts), heard, autojunk=False)
    hit = np.zeros(sum(map(len, parts)), bool)
    for a, _, n in sm.get_matching_blocks():
        hit[a:a + n] = True
    bad, p = [f"読み間違い {i + 1}文目「{w}」（正しくは {READ[w]}）" for i, w in misread(script, heard)], 0
    for line, k in zip(script, parts):
        r = hit[p:p + len(k)].mean() if k else 1.0
        if r < RULES["min_heard_match"]:
            bad.append(f"台本「{line}」: 声と合っていない（一致 {r:.0%}）")
        p += len(k)
    extra = max((d - c for op, a, b, c, d in sm.get_opcodes() if op == "insert"), default=0)
    if extra >= 6:
        bad.append(f"台本に無い言葉を話している（続けて{extra}音）")
    print(f"    聞き取りとの一致: {hit.mean():.0%}")
    return bad
