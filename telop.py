# -*- coding: utf-8 -*-
"""テロップ：1行10字まで。出る時に動き、話している言葉の色が変わる。全部の種類で同じ物を使う。

subs = [{"start","end","words":[{"t":"成分は","s":0.0},...]}]   s は動画の頭からの秒
"""
import math, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = next(p for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc") if os.path.exists(p))
SIZE, STROKE, PAD, Y = 92, 12, 60, 1340                       # 物に重ならないように、画面の下から3割の高さ


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def sprite(words, now, colors, only=None):
    """1行の絵。now 番目の言葉だけ色を変える。only を渡すと、その字だけ。"""
    f = ImageFont.truetype(FONT, SIZE)
    text = "".join(words)
    w = int(f.getlength(text)) + PAD * 2
    im = Image.new("RGBA", (w, SIZE + PAD * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = 0
    for i, wd in enumerate(words):
        for ch in wd:
            x = PAD + f.getlength(text[:k])
            if only is None or only == k:
                d.text((x, SIZE / 2 + PAD), ch, font=f, anchor="lm", fill=rgb(colors["now"] if i == now else colors["text"]),
                       stroke_width=STROKE, stroke_fill=(20, 20, 20))
            k += 1
    # 縁が隣の字に重ならないように、字を上からもう一度書く
    if only is None:
        k = 0
        for i, wd in enumerate(words):
            for ch in wd:
                d.text((PAD + f.getlength(text[:k]), SIZE / 2 + PAD), ch, font=f, anchor="lm",
                       fill=rgb(colors["now"] if i == now else colors["text"]))
                k += 1
    return np.asarray(im)


def move(kind, t):
    """出てからの秒 → 横の倍率、縦の倍率、縦のずれ、濃さ"""
    if kind == "pon":                                   # ポン：小さい所から少し大きくなって止まる
        p = min(1, t / .24); c = 2.2
        s = 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2
        return .55 + .45 * s, .55 + .45 * s, 0, min(1, t / .06)
    if kind == "biyon":                                 # ビヨン：ばねのように伸び縮みする
        a = math.exp(-8 * t) * math.cos(26 * t)
        return 1 - .38 * a, 1 + .55 * a, 0, min(1, t / .05)
    if kind == "pyon":                                  # ピョン：下から跳ねて出る
        a = math.exp(-9 * t) * math.cos(17 * t)
        return 1, 1, 110 * a, min(1, t / .10)
    return 1, 1, 0, 1


def put(frame, sp, cx, cy, sx=1., sy=1., alpha=1.):
    h, w = sp.shape[:2]
    nw, nh = max(2, int(w * sx)), max(2, int(h * sy))
    s = sp if (nw, nh) == (w, h) else cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_AREA if sx < 1 else cv2.INTER_LINEAR)
    x, y = int(cx - nw / 2), int(cy - nh / 2)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(frame.shape[1], x + nw), min(frame.shape[0], y + nh)
    if x0 >= x1 or y0 >= y1:
        return
    s = s[y0 - y:y1 - y, x0 - x:x1 - x]
    a = (s[..., 3:4].astype(np.float32) / 255) * alpha
    r = frame[y0:y1, x0:x1]
    r[:] = (r * (1 - a) + s[..., :3] * a).astype(np.uint8)


class Telop:
    def __init__(self, subs, colors, kind="jun"):
        self.subs, self.kind, self.c = subs, kind, colors
        self.cache = {}
        for s in subs:
            n = len("".join(w["t"] for w in s["words"]))
            if n > 10:
                raise ValueError("10字を超えている: " + "".join(w["t"] for w in s["words"]))

    def draw(self, frame, t, cx=540, cy=Y):
        for i, s in enumerate(self.subs):
            if not s["start"] <= t < s["end"]:
                continue
            ws = [w["t"] for w in s["words"]]
            now = max([k for k, w in enumerate(s["words"]) if w["s"] <= t + 1e-6] or [-1])
            u = t - s["start"]
            if self.kind == "jun" and u < .5:           # 順番：1字ずつポンポン出る
                n = len("".join(ws))
                for k in range(n):
                    v = u - k * .035
                    if v > 0:
                        key = (i, now, k)
                        sp = self.cache.setdefault(key, sprite(ws, now, self.c, k)) if key not in self.cache else self.cache[key]
                        p = min(1, v / .16)
                        put(frame, sp, cx, cy + (1 - p) ** 2 * 46, alpha=p)
                return
            if (i, now) not in self.cache:
                self.cache[(i, now)] = sprite(ws, now, self.c)
            sx, sy, dy, a = move(self.kind, u)
            put(frame, self.cache[(i, now)], cx, cy + dy, sx, sy, a)
