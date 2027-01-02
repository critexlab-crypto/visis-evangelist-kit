# -*- coding: utf-8 -*-
"""商品の場面：公式の写真を、プログラムがゆっくり動かす。AIは使わない（形も字も崩れない。トークンもかからない）。"""
import io, json, os, subprocess, urllib.request
import cv2, numpy as np
from PIL import Image, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__))
URL = {k: v for k, v in json.load(open(os.path.join(HERE, "data", "photos.json"), encoding="utf-8")).items() if not k.startswith("_")}
KEEP = os.environ.get("VISIS_PHOTOS", os.path.join(os.path.expanduser("~"), ".cache", "visis-photos"))
W, H, FPS = 1080, 1920, 30


def get(name):
    p = os.path.join(KEEP, name + ".png")
    if not os.path.exists(p):
        os.makedirs(KEEP, exist_ok=True)
        b = urllib.request.urlopen(urllib.request.Request(URL[name], headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        Image.open(io.BytesIO(b)).convert("RGB").save(p)
    return p


def base(path):
    """縦長の画面に、写真全体が入るように置く。まわりは写真の端の色でつなぐ（切らない、伸ばさない）"""
    im = np.asarray(Image.open(path).convert("RGB")); h, w = im.shape[:2]
    k = min(W / w, 1150 / h); im = cv2.resize(im, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
    h, w = im.shape[:2]; y = max(0, (1300 - h) // 2)                       # 物は上寄り。下はテロップ
    return cv2.copyMakeBorder(im, y, H - h - y, (W - w) // 2, W - w - (W - w) // 2, cv2.BORDER_REPLICATE)


def out(clip):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", clip], stdin=subprocess.PIPE)


def move(im, sec, clip):
    """止まった絵に、ゆっくり寄る。AIは使わない"""
    n, e = round(sec * FPS) + 9, out(clip)
    for i in range(n):
        z = 1 + .10 * i / n
        e.stdin.write(cv2.warpAffine(im, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, 620 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).tobytes())
    e.stdin.close()
    if e.wait():
        raise RuntimeError("絵を動かせなかった")


def make(name, sec, clip, still):
    im = base(get(name)); Image.fromarray(im).save(still); move(im, sec, clip)


def fill(path):
    """画面いっぱいに合わせた絵"""
    return np.asarray(ImageOps.fit(Image.open(path).convert("RGB"), (W, H)))


def panel(path, sec, clip):
    """字の板の場面の、後ろの絵。前の場面の絵を大きくぼかす。どんな背景の設定でも、色が前の場面とそろう"""
    s = cv2.GaussianBlur(cv2.resize(fill(path), (135, 240), interpolation=cv2.INTER_AREA), (0, 0), 9)
    move(cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC), sec, clip)


def framed(im):
    """縮めた絵を、ぼかした絵の上に貼った物（左右の同じ所に、まっすぐな縦の線がある）。作り直せない時に、手で付けた事がある（1月2日）"""
    g = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA).mean(axis=2)[190:]
    d = (np.abs(g[:, 2:] - g[:, :-2]) > 8).mean(axis=0)
    e = lambda x: d[x - 2:x + 3].max()
    return any(min(e(x), e(267 - x)) > .4 and max(d[2:x - 4].mean(), d[272 - x:266].mean()) < .1 * d[x + 3:265 - x].mean() for x in range(12, 90))   # 線の外だけが、のっぺりしている


def first(path):
    """動く絵の、最初のコマ"""
    v = cv2.VideoCapture(path); ok, im = v.read(); v.release()
    return im if ok else None


def pasted(path):
    """同じ1色が広く続く絵＝記事の図を、描き直さずに貼っただけ"""
    im = np.asarray(Image.open(path).convert("RGB").resize((270, 480), Image.NEAREST)).reshape(-1, 3)
    return np.unique(im, axis=0, return_counts=True)[1].max() > .25 * len(im)
