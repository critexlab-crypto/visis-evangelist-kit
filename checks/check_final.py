# -*- coding: utf-8 -*-
"""出来上がりのチェック（最後に1回だけ）：点滅・黒い画面・止まった絵・声のずれ・大きさ・PR。

使い方: python check_final.py <動画.mp4> <チェック1に合格した声> <カードのQRの行き先.json>
終了コード: 0=合格 1=不合格 2=調べられない（合格にしない）
"""
import json, sys
import f0_video, f1_flash, f2_black, f3_still, f4_size, f5_voice, f6_pr, f7_volume, f8_card
from common import load_audio, run


def main(video, voice, urls):
    D = {}

    def files():
        D["w"], D["h"], D["fps"], D["dur"] = f0_video.probe(video)
        D["fr"], D["ref"], D["au"] = f0_video.frames(video), load_audio(voice), load_audio(video)
        D["len"] = len(D["ref"]) / 16000
        return []

    return run([
        ("ファイル", files, 0),
        ("14 チカチカ", lambda: f1_flash.check(D["fr"], D["fps"]), 0),
        ("15 黒い画面", lambda: f2_black.check(D["fr"], D["fps"]), 0),
        ("16 止まった絵", lambda: f3_still.check(D["fr"], D["fps"], D["len"]), 0),
        ("17 大きさと長さ", lambda: f4_size.check(D["w"], D["h"], D["dur"], D["len"]), 0),
        ("18 声のずれ", lambda: f5_voice.check(D["au"], D["ref"]), 0),
        ("19 音量", lambda: f7_volume.check(video), 0),
        ("20 終わりのカード", lambda: f8_card.check(video, D["w"], D["h"], D["dur"], D["len"], json.load(open(urls, encoding="utf-8"))), 0),
        ("23 PRの透かし", lambda: f6_pr.check(video), 0),
    ])


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
