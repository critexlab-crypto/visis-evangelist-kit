# -*- coding: utf-8 -*-
"""つなぐ：音に絵をはめ、テロップ、PRの透かし、終わりのカードを付けて、1回で書き出す。"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "checks")]
import card as card_mod
from board import Board, Head
from telop import Telop, put
from pr_mark import mark, P

W, H, FPS, SLOW = 1080, 1920, 30, 1.5


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True, check=True).stdout)


def clip(path, n, slow=1):
    """縦長に合わせて、ちょうどn枚。足りなければ止める（最後の絵を伸ばさない）。"""
    late = f"setpts={n / FPS / dur(path) * 1.01:.4f}*PTS," if slow > 1 and dur(path) < n / FPS + .04 <= dur(path) * slow + .04 else ""   # 歌の長い場面は、少しだけゆっくりにして合わせる
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"{late}fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    try:
        for i in range(n):
            b = p.stdout.read(W * H * 3)
            if len(b) < W * H * 3:
                raise RuntimeError(f"絵の長さが足りない: {os.path.basename(path)}（{i / FPS:.1f}秒／要る長さ{n / FPS:.1f}秒）")
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    finally:
        p.kill(); p.wait()


def join(scenes, clips, voice, subs, card, colors, out, bgm=None, soft=(), song=False):
    """soft: ここの切り替わりだけ、0.3秒かけてなめらかに重ねる（つなぎ目のチカチカを消す）"""
    vl = dur(voice)
    a = f"[1:a]aresample=48000,apad=whole_dur={vl + card_mod.SEC}[v];"
    if bgm and song:                                             # 曲の続きを、歌の最後の1秒に重ねて、終わりの画面まで流す
        a += f"[2:a]aresample=48000,aformat=channel_layouts=stereo,adelay={round((vl - 1) * 1000)}:all=1[b];[v]aformat=channel_layouts=stereo[v2];[v2][b]amix=inputs=2:duration=first:normalize=0[m];"
    elif bgm:
        a += f"[2:a]aresample=48000,volume=-20dB,afade=t=out:st={vl + 3}:d=1[b];[v][b]amix=inputs=2:duration=first:normalize=0[m];"
    if song:                                                     # 曲の中の強弱を変えない
        import f7_volume
        lv = f"volume={-14 - f7_volume.measure(voice)[0]:.2f}dB,alimiter=limit=0.79:level=false"
    else:
        lv = "loudnorm=I=-14:TP=-2:LRA=11"
    a += f"[{'m' if bgm else 'v'}]{lv},atrim=0:{vl + card_mod.SEC},aresample=48000[o]"
    e = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice]
                         + ([*([] if song else ["-stream_loop", "-1"]), "-i", bgm] if bgm else []) + ["-filter_complex", a, "-map", "0:v", "-map", "[o]", "-c:v", "libx264", "-crf", "19",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    pr, tl, bd, n = np.asarray(mark()), Telop(subs, colors), Board(scenes, subs), 0
    hd, last, near = Head(scenes, colors), None, lambda t: any(abs(t - x) < .05 for x in soft)
    cx, cy = P["x"] + P["w"] / 2, P["y"] + P["h"] / 2
    total = round(vl * FPS)
    try:
        for i, (s, c) in enumerate(zip(scenes, clips)):
            end = total if i == len(scenes) - 1 else round(s["end"] * FPS)
            was, first = last if near(n / FPS) else None, n
            for f in clip(c, end - n, SLOW if song else 1):
                if was is not None and n - first < 9:
                    a_ = (n - first + 1) / 10; f = (was * (1 - a_) + f * a_).astype(np.uint8)
                last = f.copy() if n == end - 1 else last
                hd.paint(f, n / FPS); bd.paint(f, n / FPS); tl.draw(f, n / FPS); put(f, pr, cx, cy); e.stdin.write(f.tobytes()); n += 1
        for i, f in enumerate(card_mod.frames(card, FPS)):
            if near(vl) and last is not None and i < 9:
                f = (last * (1 - (i + 1) / 10) + f * ((i + 1) / 10)).astype(np.uint8)
            put(f, pr, cx, cy); e.stdin.write(f.tobytes())
    finally:
        e.stdin.close(); e.wait()
    if e.returncode:
        raise RuntimeError("書き出しに失敗した")
    return out
