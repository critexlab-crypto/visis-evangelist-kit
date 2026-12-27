# -*- coding: utf-8 -*-
"""8 声とテロップの時刻。"""
import numpy as np
from common import RULES, norm


def ctc_align(logp, toks, blank):
    """台本の文字を声全体に当てる。toks は文字番号（-1 は表に無い文字）。各文字の最初と最後のフレーム。"""
    T, L = logp.shape[0], len(toks)
    other = np.delete(logp, blank, axis=1).max(axis=1)
    em = np.stack([other if t < 0 else logp[:, t] for t in toks], axis=1)
    S = 2 * L + 1
    e = np.empty((T, S), np.float32)
    e[:, 0::2] = logp[:, blank][:, None]
    e[:, 1::2] = em
    skip = np.zeros(S, bool)
    for k in range(1, L):
        skip[2 * k + 1] = toks[k] != toks[k - 1] or toks[k] < 0
    NEG = -1e9
    d = np.full(S, NEG, np.float32)
    d[0], d[1] = e[0, 0], e[0, 1]
    bp = np.zeros((T, S), np.int8)
    for t in range(1, T):
        a = d
        b = np.concatenate([[NEG], d[:-1]])
        c = np.where(skip, np.concatenate([[NEG, NEG], d[:-2]]), NEG)
        m = np.stack([a, b, c])
        k = m.argmax(0)
        bp[t] = k
        d = m[k, np.arange(S)] + e[t]
    s = S - 1 if d[S - 1] >= d[S - 2] else S - 2
    first, last = [None] * L, [None] * L
    for t in range(T - 1, -1, -1):
        if s % 2:
            k = s // 2
            first[k] = t
            if last[k] is None:
                last[k] = t
        s -= int(bp[t, s])
    return first, last


def emissions(audio):
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    name = RULES["align_model"]
    proc, model = Wav2Vec2Processor.from_pretrained(name), Wav2Vec2ForCTC.from_pretrained(name).eval()
    hop, ctx, step = 320, 32000, 320000           # 20秒ずつ、前後2秒を付けて読む
    out = []
    for a in range(0, len(audio), step):
        l, r = max(0, a - ctx), min(len(audio), a + step + ctx)
        x = proc(audio[l:r], sampling_rate=16000, return_tensors="pt").input_values
        with torch.no_grad():
            y = torch.log_softmax(model(x).logits[0], -1).numpy()
        i0 = (a - l) // hop
        n = -(-(min(len(audio), a + step) - a) // hop)
        out.append(y[i0:i0 + n])
    vocab = proc.tokenizer.get_vocab()
    return np.concatenate(out), vocab, proc.tokenizer.pad_token_id


def check(audio, subs):
    logp, vocab, blank = emissions(audio)
    text = norm("".join(s["text"] for s in subs))
    toks = [vocab.get(c, vocab.get(c.lower(), -1)) for c in text]
    first, last = ctc_align(logp, toks, blank)
    sec = len(audio) / 16000 / len(logp)
    bad, diffs, p = [], [], 0
    for i, s in enumerate(subs, 1):
        n = len(norm(s["text"]))
        a, b = first[p] * sec, last[p + n - 1] * sec
        diff = s["start"] - a
        diffs.append(abs(diff))
        if abs(diff) > RULES["max_start_diff_sec"]:
            bad.append(f"{i}枚目「{s['text']}」: 声より{abs(diff):.2f}秒{'遅い' if diff > 0 else '早い'}"
                       f"（声 {a:.2f}秒／テロップ {s['start']:.2f}秒）")
        if b - s["end"] > RULES["max_early_end_sec"]:
            bad.append(f"{i}枚目「{s['text']}」: 言い終わる前に消える（{b - s['end']:.2f}秒早い）")
        p += n
    print(f"    声とテロップの差: 平均{np.mean(diffs):.3f}秒 最大{np.max(diffs):.3f}秒（{len(diffs)}枚）")
    return bad
