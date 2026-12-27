# -*- coding: utf-8 -*-
"""最後のチェックの試験。動く絵を作り、点滅・黒・停止・声のずれを1つずつ入れて止まるかを見る。"""
import os, subprocess, sys, tempfile
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_tests import build, ROOT
sys.path.insert(0, ROOT)
from pr_mark import mark, P
import json, segno
U = ['https://visis.jp/pages/a?ref=T', 'https://visis.jp/blogs/visis-de-beauty/b?ref=T']
from PIL import Image
FPS, w, h = 30, 270, 480


def picture(n):
    """場面が3つ、ゆっくり動く丸と、ゆっくり変わる明かり。場面の切り替えで明るさは大きく変わる。"""
    y, x = np.mgrid[0:h, 0:w]
    out = np.empty((n, h, w), np.uint8)
    for t in range(n):
        k = min(2, t * 3 // n)
        im = (90, 150, 60)[k] + 25 * np.sin((x / 40, y / 55, (x + y) / 30)[k] + t / 25) + 6 * np.sin(t / 30)
        im[(x - (w / 2, 70, 200)[k] - 60 * np.sin(t / 20)) ** 2 + (y - (160, 300, 90)[k] - 20 * np.sin(t / 13)) ** 2 < 2500] = 200
        out[t] = im.clip(0, 255)
    return out


def write(path, fr, audio, size="1080:1920", pr="ok"):
    im, pos, on = mark(), f"{P['x']}:{P['y']}", {"late": ":enable='gte(t,2)'", "gone": ":enable='lt(t,8)'"}.get(pr, "")
    if pr in ("none", "thin"):
        im.putalpha(im.getchannel("A").point(lambda a: int(a * (0 if pr == "none" else .15))))
    im.save(path + ".png")
    c = Image.new("RGB", (1080, 1920), (8, 26, 58))
    for i, u in enumerate(U if pr != "badqr" else [U[0], U[1] + "x"]):
        segno.make(u, micro=False).save(path + ".q.png", scale=11, border=4)
        q = Image.open(path + ".q.png").convert("RGB"); c.paste(q, (60 + i * 520, 860))
    c.save(path + ".card.png")
    vl = len(audio) / 48000 - 4 + {"latecard": 1.5}.get(pr, 0)
    gain = {"quiet": -12, "loud": 9}.get(pr, 0)
    sf.write(path + ".raw.wav", audio, 48000)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path + ".raw.wav", "-af", f"loudnorm=I=-14:TP=-2:LRA=11,volume={gain}dB",
                    "-ar", "48000", path + ".wav"], check=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-r", str(FPS),
                          "-i", "-", "-i", path + ".wav", "-i", path + ".png", "-i", path + ".card.png", "-filter_complex",
                          f"[0:v]scale={size}[a0];[a0][3:v]overlay=0:0:enable='gte(t,{vl:.3f})'[a];[a][2:v]overlay={pos}{on}[v]", "-map", "[v]", "-map", "1:a", "-pix_fmt", "yuv420p", "-c:v", "libx264",
                          "-preset", "ultrafast", "-c:a", "aac", path], stdin=subprocess.PIPE)
    p.communicate(fr.tobytes())


def main():
    A, _, _ = build()
    n = int((len(A) / 48000 + 4) * FPS)
    V, T, ng = picture(n), np.concatenate([A, np.zeros(4 * 48000)]), 0
    cut = n // 3 + 1
    def ed(f):
        x = V.copy(); f(x); return x
    def one(x): x[200] = np.minimum(255, x[200].astype(int) + 25)
    def join(x): x[cut:cut + 3] = np.minimum(255, x[cut:cut + 3].astype(int) + 30)
    def part(x): x[300:302, :160, 135:] = np.minimum(255, x[300:302, :160, 135:].astype(int) + 30)
    def light(x): x[250:cut * 2] = np.minimum(255, x[250:cut * 2].astype(int) + 9)
    def fade(x):
        for i in range(12): x[cut - 6 + i] = (V[cut - 7] * (1 - (i + 1) / 13) + V[cut + 6] * ((i + 1) / 13)).astype(np.uint8)
    def black(x): x[150:154] = 0
    def stop(x): x[100:160] = x[100]
    late = np.concatenate([T[:5 * 48000], np.zeros(int(0.3 * 48000)), T[5 * 48000:]])[:len(T)]
    rng = np.random.default_rng(0)
    cases = [("正しい物（場面の切り替えあり）", 0, "全部合格", V, T, None), ("1枚だけ光る", 1, "チカッ", ed(one), T, None),
             ("つなぎ目で光る", 1, "チカッ", ed(join), T, None), ("画面の一部（ライト）だけ光る", 1, "チカッ", ed(part), T, None),
             ("同じ絵で明るさだけ変わる", 1, "チカッ", ed(light), T, None), ("なめらかな場面の重ね", 0, "全部合格", ed(fade), T, None),
             ("黒い画面", 1, "黒い", ed(black), T, None), ("絵が止まる", 1, "止まっている", ed(stop), T, None),
             ("途中から声が0.3秒遅れる", 1, "動いている", V, late, None),
             ("声が別物", 1, "違う", V, rng.normal(0, .05, len(T)), None), ("大きさが違う", 1, "大きさ", V, T, "720:1280"),
             ("PRが無い", 1, "最初から出ていない", V, T, "none"), ("PRが2秒後から", 1, "最初から出ていない", V, T, "late"),
             ("PRが途中で消える", 1, "途中で消える", V, T, "gone"), ("PRが薄くて読めない", 1, "読めない", V, T, "thin"),
             ("QRの行き先が違う", 1, "行き先が違う", V, T, "badqr"), ("カードが1.5秒遅い", 1, "出てすぐ", V, T, "latecard"),
             ("音が小さすぎる", 1, "小さすぎる", V, T, "quiet"), ("音が大きすぎる", 1, "大きすぎる", V, T, "loud"),
             ("白い絵でもPRが読める", 0, "全部合格", np.maximum(V, V // 5 + 200), T, None)]
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/ref.wav", A, 48000)
        json.dump(U, open(f"{d}/urls.json", "w"))
        for name, code, word, fr, au, size in cases:
            pr = size if size and ":" not in size else "ok"
            write(f"{d}/v.mp4", fr, au, size if size and ":" in size else "1080:1920", pr)
            p = subprocess.run([sys.executable, f"{ROOT}/check_final.py", f"{d}/v.mp4", f"{d}/ref.wav", f"{d}/urls.json"], capture_output=True, text=True)
            ok = p.returncode == code and word in p.stdout
            ng += not ok
            print(f"[{'OK' if ok else 'NG'}] {name}: 終了コード{p.returncode}（期待{code}）")
            print("    " + "\n    ".join(p.stdout.strip().split("\n")))
    print(f"\n試験の間違い: {ng}件")
    sys.exit(1 if ng else 0)


main()
