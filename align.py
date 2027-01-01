# -*- coding: utf-8 -*-
"""完成した声から、テロップの出る時刻と、色が変わる時刻を取る。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "checks")]


def char_times(voice, text):
    """1字ずつの始まりと終わりの秒。"""
    import v5_timing as v
    from common import load_audio
    au = load_audio(voice) if isinstance(voice, str) else voice
    logp, vocab, blank = v.emissions(au)
    f, l = v.ctc_align(logp, [vocab.get(c, vocab.get(c.lower(), -1)) for c in text], blank)
    k = len(au) / 16000 / len(logp)
    return [a * k for a in f], [b * k for b in l]


def song_times(path, script, off=1.0):
    """歌の1字ずつの時刻。長い間奏などで当て間違えた行は、聞き取った時刻の所だけで当て直す"""
    import v6_heard as h
    from common import load_audio, norm
    au, text = load_audio(path), norm("".join(script))
    a, b = char_times(au, text)
    got, p, ps = h.lines_at(au, script), 0, []
    for l in script:
        ps.append(p); p += len(norm(l))
    ps.append(p)
    for i, (t, _) in enumerate(got):
        i0, i1 = ps[i], ps[i + 1]
        hi = a[i1] if i1 < len(a) else len(au) / 16000
        if t is None or abs(t - a[i0]) <= off or not (a[ps[i - 1]] if i else 0) < t < hi - .5:
            continue
        s = max(0, t - .4); x, y = char_times(au[int(s * 16000):int(hi * 16000)], text[i0:i1])
        a[i0:i1], b[i0:i1] = [v + s for v in x], [v + s for v in y]
    return a, b


def sings(path):
    """歌っている声があるか"""
    import v6_heard as h
    from faster_whisper import WhisperModel
    from common import RULES
    segs, _ = WhisperModel(RULES["asr_model"], device="cpu", compute_type="int8").transcribe(path, language="ja", vad_filter=True, condition_on_previous_text=False)
    return len(h.kana("".join(s.text for s in segs if s.no_speech_prob < .6))) > 3


def song_tail(src, e, out, heard=None):
    """終わりの画面の4秒に流す、曲の続き。急に音が消えないように。歌がまた始まる所は使わず、曲の最後の所にする。どちらもだめなら作らない"""
    import subprocess
    import join
    n = join.dur(src)
    for s in (e - 1, n - 5):
        if s < e - 1.01 or n - s < 2.5:
            continue
        m = min(5, n - s)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", f"atrim={s:.3f}:{s + m:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=1,afade=t=out:st={m - 2:.3f}:d=2", "-ar", "48000", out], check=True)
        if not (heard or sings)(out):
            return out
        os.remove(out)
    return None


def song_cut(src, script, out, tail=None, times=song_times, heard=None):
    """曲の前と後ろの、歌っていない所を切る（歌い出しを最初の3秒に入れる）。残った所の1字ずつの時刻を返す"""
    import subprocess
    from common import RULES
    a, b = times(src, script)
    s, e = max(0, a[0] - .4), b[-1] + 1.5
    if e - s > RULES["song"]["max_sec"]:
        raise ValueError(f"歌が長い（{e - s:.0f}秒。{RULES['song']['max_sec']}秒まで）。短く歌っている曲を選ぶか、歌詞の行を減らして作り直す")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", f"atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.1,afade=t=out:st={e - s - 1:.3f}:d=1", "-ar", "48000", out], check=True)
    if tail:
        song_tail(src, e, tail, heard)
    return [x - s for x in a], [x - s for x in b]


def fit(ln, t, p, last, least=.32, most=10):
    """早口で出ている時間が短い枚を、同じ文の隣とまとめるか、隣から1語もらって直す。t: 1字ずつの始まり"""
    from common import norm
    ln, size = [list(c) for c in ln], lambda c: len(norm("".join(c)))
    for _ in range(20):
        q, short = p, None
        for i, c in enumerate(ln):
            e = q + size(c)
            if (t[e] if e < len(t) else last) - t[q] < least and short is None:
                short = i
            q = e
        if short is None:
            break
        i = short
        near = [j for j in (i + 1, i - 1) if 0 <= j < len(ln)]
        for j in near:
            if size(ln[i]) + size(ln[j]) <= most:
                a = min(i, j); ln[a:a + 2] = [ln[a] + ln[a + 1]]
                break
        else:
            for j in near:
                w = ln[j][0 if j > i else -1]
                if len(ln[j]) > 1 and size(ln[i]) + len(norm(w)) <= most:
                    ln[j].pop(0 if j > i else -1); ln[i].insert(len(ln[i]) if j > i else 0, w)
                    break
            else:
                break
    return ln


def build(voice, lines, times=char_times):
    """lines: [[[言葉,...],...],...]（文 → 枚 → 言葉） → テロップの一覧と、文ごとの始まり"""
    from common import norm
    text = norm("".join(w for ln in lines for ch in ln for w in ch))
    a, b = times(voice, text)
    subs, starts, p = [], [], 0
    for ln in lines:
        starts.append(max(0, a[p] - .05))
        ln = fit(ln, a, p, b[-1] + .15)
        for ch in ln:
            ws, p0 = [], p
            for w in ch:
                n = len(norm(w))
                ws.append({"t": w, "s": round(a[min(p, len(a) - 1)], 3)}); p += n
            subs.append({"start": round(max(0, a[p0] - .05), 3), "end": round(b[p - 1] + .15, 3), "text": "".join(ch), "words": ws})
    for x, y in zip(subs, subs[1:]):                              # 重ねない。すき間が短い時は次まで出しておく
        if y["start"] - x["end"] < .35:
            x["end"] = y["start"]
        if x["end"] - x["start"] < .3:
            raise ValueError(f"「{x['text']}」が短すぎます。前か後ろの言葉とまとめてください")
    return subs, starts
