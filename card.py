# -*- coding: utf-8 -*-
"""終わりのカード（4秒）。一言は、テロップと同じで1字ずつ出る。QRは最初から止めておく。4つの種類で同じ物を使う。

card = {"word": "一言(10字まで)", "qr": [{"label": "無料の肌診断", "url": "https://..."}, {"label": "この記事を読む", "url": "https://..."}]}
"""
import io, json, sys
import numpy as np, segno
from PIL import Image, ImageDraw, ImageFont
from telop import FONT, put

W, H, SEC = 1080, 1920, 4.0
NAVY, INK, GOLD = (8, 26, 58), (8, 26, 58), (232, 201, 128)
BOX, GAP, TOP = 456, 44, 860


def font(n):
    return ImageFont.truetype(FONT, n)


def base(card):
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    assert len(card["qr"]) == 2, "QRは2つ"
    x0 = (W - BOX * 2 - GAP) // 2
    for i, q in enumerate(card["qr"]):
        x = x0 + i * (BOX + GAP)
        b = io.BytesIO()
        segno.make(q["url"], error="m", micro=False).save(b, kind="png", scale=20, border=4)
        m = Image.open(b).convert("RGB")
        n = m.width // 20                                     # 1辺のマスの数。ぴったり割れる大きさにして、にじませない
        px = (BOX - 28) // n
        m = m.resize((n * px, n * px), Image.NEAREST)
        d.rounded_rectangle((x, TOP, x + BOX, TOP + BOX + 104), 28, fill=(255, 255, 255))
        im.paste(m, (x + (BOX - m.width) // 2, TOP + (BOX - m.height) // 2 + 12))
        s = 50
        while font(s).getlength(q["label"]) > BOX - 40:
            s -= 2
        d.text((x + BOX / 2, TOP + BOX + 44), q["label"], font=font(s), anchor="mm", fill=INK)
    if card.get("go"):                                        # 次に行く所：右のQR（記事）を指す
        x = x0 + BOX + GAP
        s = 76
        while font(s).getlength(card["go"]) > 940:
            s -= 2
        d.text((W / 2, 752), card["go"], font=font(s), anchor="mm", fill=(255, 255, 255))
        d.polygon([(x + BOX / 2 - 26, 806), (x + BOX / 2 + 26, 806), (x + BOX / 2, 840)], fill=GOLD)
        d.rounded_rectangle((x - 8, TOP - 8, x + BOX + 8, TOP + BOX + 112), 34, outline=GOLD, width=8)
        d.text((W / 2, 1494), "投稿文にもリンクがあります", font=font(46), anchor="mm", fill=(255, 255, 255))
    d.text((W / 2, 1590), "VISIS", font=font(64), anchor="mm", fill=(255, 255, 255))
    return np.asarray(im)


def word(card, only=None):
    if not 1 <= len(card["word"]) <= 10:
        raise ValueError("カードの一言は10字まで")
    f = font(min(118, int(960 / len(card["word"]))))
    w = int(f.getlength(card["word"])) + 40
    im = Image.new("RGBA", (w, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, ch in enumerate(card["word"]):
        if only is None or only == k:
            d.text((20 + f.getlength(card["word"][:k]), 110), ch, font=f, anchor="lm", fill=GOLD)
    return np.asarray(im)


def frames(card, fps=30):
    bg = base(card)
    sp = [word(card, k) for k in range(len(card["word"]))]
    for i in range(int(SEC * fps)):
        f = bg.copy()
        for k, s in enumerate(sp):
            p = min(1, (i / fps - k * .05) / .18)
            if p > 0:
                put(f, s, W / 2, (580 if card.get("go") else 620) + (1 - p) ** 2 * 60, alpha=p)
        yield f


if __name__ == "__main__":
    import subprocess
    card = json.load(open(sys.argv[1], encoding="utf-8"))
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
    for f in frames(card):
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
