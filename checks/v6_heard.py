# -*- coding: utf-8 -*-
"""9 声が台本どおりに話しているか。話す声は、聞こえた音をそのまま書き取る道具で比べる（字にする道具は、変な読みを正しい字に直して隠す。12月29日の実測：わざと間違えた16文のうち10文しか見えなかった）。言葉の表は作らない。"""
import difflib, json, os, re, sys
import numpy as np
from common import RULES, norm


TABLE = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "yomi.json"), encoding="utf-8"))
SAY = TABLE["渡す書き方"]


def say(t):
    for k in sorted(SAY, key=len, reverse=True):
        t = t.replace(k, SAY[k])
    return t


def flat(k):
    """同じに聞こえる音をそろえる"""
    for a, b in (("ヴィ", "ビ"), ("ウィ", "ビ"), ("ヂ", "ジ"), ("ヅ", "ズ"), ("・", "")):
        k = k.replace(a, b)
    return re.sub("(?<=[オコソトノホモヨロゴゾドボポョ])ウ", "ー", re.sub("(?<=[エケセテネヘメレゲゼデベペ])イ", "ー", k))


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


def sounds(x):
    """声にならない音（大文字）は小文字にそろえ、間や印は捨てる。「いう」は「ゆう」と言うのがふつうなので、同じ音にそろえる"""
    o = []
    for p in (p if p in ("N", "cl") else p.lower() for p in x if p not in ("pau", "sil", "sp", "SOS", "EOS", "UNK", "PAD")):
        if p == "u" and o[-1:] == ["i"]:
            o.pop(); c = o.pop() if o and o[-1] in SOFT else ""
            o += [SOFT.get(c, "y"), "u"]
        o.append(p)
    return o


SOFT = {**{c: c + "y" for c in "kgnhbpmr"}, "sh": "sh", "ch": "ch", "j": "j", "ts": "ch"}


def plain(t):
    """声に渡す文と同じ書き方。人の名前の読み（章＝あきら）は、正しい読みに数えない"""
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from split import names
    return names(say(t))


def want(t):
    import pyopenjtalk
    return sounds(pyopenjtalk.g2p(plain(t)).split())


def ways(t):
    """その文の、正しい読みの一覧。読みの辞書も間違える（「多い分」を「わけ」と読む）ので、辞書を2つ使い、読みが分かれた所は、どちらでもよい"""
    import pyopenjtalk
    from janome.tokenizer import Tokenizer
    b = "".join(x.phonetic if x.phonetic != "*" else x.surface for x in Tokenizer().tokenize(plain(t)))
    a, b = want(t), sounds(pyopenjtalk.g2p(b).split())
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    out = [[]]
    for op, i, j, k, l in ops:
        both = [a[i:j]] if op == "equal" or len(out) >= 32 else [a[i:j], b[k:l]]
        out = [o + x for o in out for x in both]
    return out


def pieces(au, most):
    """声の切れ目（静かな所）で、短く区切る。長く聞かせると、書き取りが抜ける"""
    f = 320; e = np.sqrt(np.convolve(np.array([np.mean(au[i:i + f] ** 2) for i in range(0, len(au) - f, f)]), np.ones(5) / 5, "same"))
    low, out, a = max(1e-4, np.percentile(e, 95) * .05), [], 0
    while (len(e) - a) * f / 16000 > most:
        w = e[a + 75:a + int(most * 50)]; q = np.flatnonzero(w < low)      # 1.5秒から先の、静かな所の最後。無ければ、いちばん静かな所
        k = a + 75 + (int(q[-1]) if len(q) else int(w.argmin())); out.append((a * f, k * f)); a = k
    return out + [(a * f, len(au))]


def hear(audio):
    """区切りを変えて3回聞く。1回ごとの、聞こえた音の並びを返す"""
    import torch
    from transformers import HubertForCTC, Wav2Vec2Processor
    try:
        P, N = Wav2Vec2Processor.from_pretrained(RULES["sound_model"]), HubertForCTC.from_pretrained(RULES["sound_model"]).eval()
    except OSError:
        raise RuntimeError("音を書き取る道具がまだ入っていない。setup.py を1回動かしてから、もう一度 go")
    pad, out = P.tokenizer.pad_token_id, []
    for most in RULES["sound_cut_sec"]:
        o = []
        for a, b in pieces(audio, most):
            x = np.concatenate([np.zeros(16000, "f4"), audio[a:b], np.zeros(8000, "f4")])
            with torch.no_grad():
                g = N(**P(x, sampling_rate=16000, return_tensors="pt")).logits[0].argmax(-1).tolist()
            o += P.tokenizer.convert_ids_to_tokens([v for i, v in enumerate(g) if (i == 0 or v != g[i - 1]) and v != pad])
        out.append(sounds(o))
    return out


def odd(parts, heards):
    """文ごとの音と、聞こえた音を比べて、違う文を返す {文の番号: [台本の音 → 声の音]}。
    2音より多く違えば「違う」。「合っている」と聞こえた回が1つでもあれば合格。
    続けて6音より多く抜けただけの回は、書き取りの抜けかもしれない。抜けだけなら、どの回でも抜けた音がある時だけ間違い（本当に話していない）"""
    al, at = sum(parts, []), [i for i, k in enumerate(parts) for _ in k]
    seen = []
    for got in heards:
        n = {}
        for op, a, b, c, e in difflib.SequenceMatcher(None, al, got, autojunk=False).get_opcodes():
            if op != "equal" and max(b - a, e - c) >= 2:
                lost = {k for k in range(a, b)} if c == e and b - a >= 6 else None
                t = f"{' '.join(al[a:b]) or '無し'} → {' '.join(got[c:e]) or '無し'}"
                for i in sorted(set(at[a:b]) or {at[max(0, a - 1)], at[min(a, len(at) - 1)]}):   # 文の境目に足された音は、どちらの文か分からない
                    n.setdefault(i, []).append((t, lost and {k for k in lost if at[k] == i}))
        seen.append(n)
    bad = {}
    for i in range(len(parts)):
        if all(i in n for n in seen):
            real = [t for n in seen for t, lost in n[i] if lost is None]
            if real or set.intersection(*[set().union(*[lost for _, lost in n[i]]) for n in seen]):
                bad[i] = list(dict.fromkeys(real or [t for n in seen for t, _ in n[i]]))
    return bad


def again(audio, script, bad, spans):
    """「違う」と出た文だけ、その文の声だけを切り出して、もう一度聞く。長い声の中では、正しい言葉でも聞き落とす事がある（12月31日）。それでも違う文だけを返す"""
    for i in list(bad):
        a, b = spans[i]
        got = hear(audio[max(0, int((a - .15) * 16000)):int((b + .15) * 16000)])[:1]
        if any(not odd([w], got) for w in ways(script[i])):
            del bad[i]
    return bad


def check(audio, script, spans):
    """話す声が、台本と同じ音か。どの言葉も同じように比べる。spans: 1文ごとの、始まりと終わりの時刻"""
    bad = again(audio, script, odd([want(l) for l in script], hear(audio)), spans)
    print(f"    音が台本と同じ文: {len(script) - len(bad)}/{len(script)}")
    return [f"読み間違い {i + 1}文目「{script[i]}」: 台本の音と違う（{'、'.join(v[:3])}）" for i, v in sorted(bad.items())]
