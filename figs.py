# -*- coding: utf-8 -*-
"""記事の図：説明の絵は、言葉だけで描かせず、記事の中の図を見本に渡して描き直させる。図が無い記事や、図に無い話だけ、言葉（絵の型）で描く。
図を基本に、無い所は言葉で"""
import io, os, re, urllib.request
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
CDN = "https://cdn.shopify.com/s/files/1/0733/5880/3093/"


def pick(html):
    """記事のHTMLから、絵の住所を上から順に取り出す"""
    return re.findall(r"""<img[^>]*?\s(?:data-)?src=["']([^"']+)""", html)


def wash(urls):
    """記事の図の住所だけを残す（よその絵、飾り、重なりを外す）。10枚まで"""
    import shelf
    out = []
    for u in urls:
        m = re.search(r"(?:cdn\.shopify\.com/s/files/1/0733/5880/3093|visis\.jp/cdn/shop)/((?:files|articles)/[^?\s\"')]+\.(?:jpe?g|png|webp))", u, re.I)
        u = CDN + m.group(1) if m else u if u.startswith(shelf.URL) else None
        if u and u not in out:
            out.append(u)
    return out[:10]


def names(folder):
    """記事を読んだ時に figs.txt へ書いた、その記事の図の住所。前もって登録はしない"""
    p = os.path.join(folder, "figs.txt")
    return wash(open(p, encoding="utf-8").read().split() if os.path.exists(p) else [])


def load(url):
    for i in range(2):                                           # 1回目でつながらない時がある
        try:
            return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())).convert("RGB")
        except (OSError, ValueError) as e:
            last = e
    raise OSError(str(last))


def get(folder):
    """図を figs/1.png … に置き、全部を1枚に並べた figs.jpg を作る。取れた枚数を返す"""
    os.makedirs(os.path.join(folder, "figs"), exist_ok=True)
    got, out = [], os.path.join(folder, "figs.jpg")
    for n in names(folder):
        p = os.path.join(folder, "figs", f"{len(got) + 1}.png")
        try:
            if not os.path.exists(p):
                im = load(n)
                if min(im.size) < 400:                           # 飾りの小さな絵
                    continue
                im.thumbnail((1600, 1600)); im.save(p)
            got.append(p)
        except OSError:
            continue
    if got and not os.path.exists(out):
        ims = [Image.open(p).convert("RGB") for p in got]
        ims = [i.resize((1200, round(i.height * 1200 / i.width))) for i in ims]
        im = Image.new("RGB", (1200, sum(i.height + 34 for i in ims)), "white"); d, y = ImageDraw.Draw(im), 0
        for k, i in enumerate(ims, 1):
            d.text((8, y + 8), f"FIG {k}", fill="red", font_size=22); im.paste(i, (0, y + 34))
            for t in range(10, 100, 10):                         # 場所を数字で書けるように、ふちに目盛り（%）を付ける
                d.text((12 * t, y + 12), str(t), fill="red", font_size=16, anchor="ma"); d.line((12 * t, y + 30, 12 * t, y + 42), fill="red", width=2)
                h = y + 34 + i.height * t // 100; d.line((0, h, 12, h), fill="red", width=2); d.text((15, h), str(t), fill="red", font_size=16, anchor="lm")
            y += i.height + 34
        im.save(out, quality=85)
    return len(got)


def crop(folder, scenes):
    """場面ごとに、図の使う所だけを切り取って、見本にする（図を丸ごと渡すと、字やほかの部分まで描かれる）"""
    for no, s in enumerate(scenes, 1):
        if s.get("fig"):
            im = Image.open(os.path.join(folder, "figs", f"{s['fig']}.png")); a, b, c, d = s["at"]
            im.crop((round(im.width * a / 100), round(im.height * b / 100), round(im.width * c / 100), round(im.height * d / 100))).save(os.path.join(folder, "figs", f"cut_{no:02d}.png"))


def mark(folder, lines):
    """見る担当に渡す1枚：figs.jpg の、使う所を赤い枠と文の番号で囲む"""
    im, y = Image.open(os.path.join(folder, "figs.jpg")).convert("RGB"), 0; d = ImageDraw.Draw(im)
    for k in range(1, count(folder) + 1):
        w, h = Image.open(os.path.join(folder, "figs", f"{k}.png")).size; h = round(h * 1200 / w); y += 34
        for i, x in enumerate(lines, 1):
            s = x.get("scene") or {}
            if str(s.get("fig")) == str(k) and s.get("at"):
                a, b, c, e = s["at"]; d.rectangle((12 * a, y + h * b / 100, 12 * c, y + h * e / 100), outline="red", width=5); d.text((12 * a + 8, y + h * b / 100 + 6), str(i), fill="red", font_size=40, stroke_width=3, stroke_fill="white")
        y += h
    out = os.path.join(folder, "figs_box.jpg"); im.save(out, quality=85); return out


def count(folder):
    d = os.path.join(folder, "figs")
    return len([f for f in os.listdir(d) if f[:-4].isdigit()]) if os.path.isdir(d) else 0


def check(lines, n, photo=False):
    """図がある記事の、場面分けの決まり"""
    bad, shows, use = [], [], []
    for i, x in enumerate(lines, 1):
        s = x.get("scene") or {}
        if s.get("type") != "show":
            continue
        if s.get("cut") != "人の場面":
            shows.append(i)
        if s.get("fig"):
            use.append((s["fig"], s.get("part")))
            if not str(s["fig"]).isdigit() or not 1 <= int(s["fig"]) <= n:
                bad.append(f"{i}文目: 図{s['fig']} は無い（1から{n}）")
            if len(s.get("part") or "") < 8:
                bad.append(f"{i}文目: part に、図のどこの何かを書く（例：左の段、左から2番目の物。どんな形で、どうなっているか）")
            a = s.get("at")
            if not (isinstance(a, list) and len(a) == 4 and all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in a) and a[2] - a[0] >= 5 and a[3] - a[1] >= 5):
                bad.append(f"{i}文目: at に、使う所を [左, 上, 右, 下] の % で書く（figs.jpg の赤い目盛りを読む。例：[5, 30, 35, 70]）")
            elif (a[2] - a[0]) * (a[3] - a[1]) > 5000:
                bad.append(f"{i}文目: at が広すぎる。図の半分より小さく、絵の所だけを囲む（字は入れない）")
            p = s.get("part") or ""
            if re.search("箱|連鎖|矢印|見出し|番号の|文字|の字|吹き出し|雲|シーソー|天びん|盾|記号|マーク|印|グラフ|折れ線|棒", p) or re.search("人|女性|男性|顔", p) and not re.search("骨|断面|毛穴|細胞", p):
                bad.append(f"{i}文目: 図の字、記号、人は、そのまま描くと置物になる。cut を「人の場面」にして、同じ話を do で見せる。形のあるしくみ（毛穴、肌、骨など）だけを図から選ぶ: {p}")
            if not s.get("move"):
                bad.append(f"{i}文目: move に、その絵がどう動くかを1文で書く")
    for u in set(use):
        if use.count(u) > 1:
            bad.append(f"図{u[0]}の同じ所を2回使っている。違う所にする: {u[1]}")
    if n and not photo and shows and not use:
        bad.append("記事の図を、1つも使っていない。形のあるしくみの話を1つ、図にする（記事の絵が、写真やグラフや表だけの時は、script.json に photo_only を true と書く）")
    return bad
