# -*- coding: utf-8 -*-
"""要点の板：成分の名前や数字を、正しい字で画面に出す。AIの絵に字を描かせると、文字化けするか白紙になるので、字は必ずこれで出す。
scene["board"] = ["ポリソルベート", ...]（4行まで、1行12字まで）。全部の行を出しておき、話した言葉の行だけ光らせる。"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from telop import FONT, put, rgb

W, TOP, LINE, MAXL, MAXC = 900, 300, 150, 4, 12
LOW = 1250                                                       # この下は、話す言葉のテロップ


def spot(h, face, top=TOP):
    """高さ h の字を置く所と倍率。顔 [上, 下]（px）にかかる時は、顔の上か、顔とテロップの間の、大きく置ける方。どちらも半分より小さくなるなら None（絵を作り直す）"""
    if not face or top + h <= face[0] or top >= face[1]:
        return top, 1
    k, y = max((min(1, (face[0] - 20 - TOP) / h), TOP), (min(1, (LOW - face[1] - 20) / h), face[1] + 20), key=lambda x: x[0])
    return (y, k) if k >= .5 else None


def face(y):
    """見る担当の答え [上, 下]（絵の高さの%）を、少し広げて px に"""
    return [(y[0] - 2) * 19.2, (y[1] + 2) * 19.2] if y else None


def high(s):
    """その場面の、字の高さ。字が無ければ 0"""
    return LINE * len(s["board"]) + 80 if s.get("board") else 490 if s.get("head") else 0


def check(board):
    bad = []
    if len(board) > MAXL:
        bad.append(f"板は{MAXL}行まで（{len(board)}行ある）")
    return bad + [f"板の1行は{MAXC}字まで: 「{t}」" for t in board if len(t) > MAXC]


class Board:
    def __init__(self, scenes, subs):
        self.d = []
        for s in scenes:
            for_ = s.get("board") or []
            at = [next((x["start"] for x in subs if s["start"] <= x["start"] < s["end"] and (t in x["text"] or x["text"][:4] in t)), None) for t in for_]
            if for_:
                b = self.draw(for_); self.d.append((s["start"], s["end"], at, *b, *((560, 1) if s.get("type") == "panel" else spot(len(b[0]), face(s.get("face"))) or (TOP, 1))))

    def draw(self, lines):
        h = LINE * len(lines) + 80
        base = Image.new("RGBA", (W, h), (0, 0, 0, 0))
        ImageDraw.Draw(base).rounded_rectangle((0, 0, W - 1, h - 1), 36, fill=(255, 255, 255, 235), outline=(5, 25, 60, 255), width=6)
        rows = []
        for t in lines:
            im = Image.new("RGBA", (W, LINE), (0, 0, 0, 0)); size = 92
            while size > 40 and ImageFont.truetype(FONT, size).getlength(t) > W - 90:
                size -= 4
            ImageDraw.Draw(im).text((W / 2, LINE / 2), t, font=ImageFont.truetype(FONT, size), anchor="mm", fill=(5, 25, 60, 255))
            hot = Image.new("RGBA", (W, LINE), (0, 0, 0, 0)); ImageDraw.Draw(hot).rounded_rectangle((36, 14, W - 36, LINE - 14), 24, fill=(255, 224, 0, 255))
            rows.append((np.asarray(im), np.asarray(Image.alpha_composite(hot, im))))
        return np.asarray(base), rows

    def paint(self, frame, t):
        for a, b, at, base, rows, top, k in self.d:
            if round(a * 30) <= round(t * 30) < round(b * 30):           # 絵の切り替わりと同じコマで出す
                put(frame, base, 540, top + k * base.shape[0] / 2, k, k)
                for i, (s, (plain, hot)) in enumerate(zip(at, rows)):
                    y, s = top + k * (40 + LINE * (i + .5)), None if s is None else max(s, a + .4)   # 場面が変わってすぐは光らせない（チカチカになる）
                    put(frame, plain, 540, y, k, k)
                    if s is not None and t >= s and not any(o is not None and s < o <= t for o in at):
                        put(frame, hot, 540, y, k, k, alpha=min(1, (t - s) / .4))


class Head:
    """最初の画面の大きな見出し。最初のコマから出ていて、最初の場面の間ずっと出す。最後の行だけ、設定の「話している所の色」にする"""
    def __init__(self, scenes, colors):
        self.end, self.im = 0, None
        rows = (scenes[0].get("head") if scenes else None) or []
        if rows:
            self.end = scenes[0]["end"]
            size = 176
            while max(ImageFont.truetype(FONT, size).getlength(t) for t in rows) > 980:
                size -= 4
            f, h = ImageFont.truetype(FONT, size), int(size * 1.22)
            im = Image.new("RGBA", (1080, h * len(rows) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            for i, t in enumerate(rows):
                hot = i == len(rows) - 1
                d.text((540, 30 + h * (i + .5)), t, font=f, anchor="mm", fill=rgb(colors["now"] if hot else colors["text"]), stroke_width=18, stroke_fill=(20, 20, 20))
            self.im = np.asarray(im); self.top, self.k = spot(len(self.im), face(scenes[0].get("face"))) or (TOP, 1)

    def paint(self, frame, t):
        if self.im is not None and round(t * 30) < round(self.end * 30):
            put(frame, self.im, 540, self.top + self.k * self.im.shape[0] / 2, self.k, self.k)
