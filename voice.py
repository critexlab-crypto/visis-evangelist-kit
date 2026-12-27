# -*- coding: utf-8 -*-
"""声：読み方の表を通した文を作り、声を1本で作る。合格した後は動かさない。
ふだんはMuseの声の道具を使う。ほかの道具の時だけ、環境の VISIS_TTS で呼び方を渡す（{voice} {text}=文のファイル {body}=文 {out}）。"""
import json, os, shlex, subprocess

MUSE = "/opt/hatch/bin/tts"
CMD = MUSE + " --language ja --format wav --timeout-secs 600 --voice {voice} --output {out} --text {body}"
HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = json.load(open(os.path.join(HERE, "data", "yomi.json"), encoding="utf-8"))
MY = os.environ.get("VISIS_YOMI", os.path.join(HERE, "my-yomi.json"))   # このMuseで見つけた読み間違い。次から自動で使う
YOMI = {**TABLE["渡す書き方"], **(json.load(open(MY, encoding="utf-8"))["渡す書き方"] if os.path.exists(MY) else {})}
YOMI.update({f"第{k}章": f"だい{v}しょう" for k, v in zip("一二三四五六七八九", "いっ に さん よん ご ろく なな はっ きゅう".split())})


def all_kana(text):
    """全部かな。読み間違えた文を、1回だけ録り直す時に使う"""
    import re
    import pyopenjtalk
    return "".join(x if re.fullmatch("[、。？！?!]", x) else pyopenjtalk.g2p(x, kana=True) for x in re.split("([、。？！?!])", reading(text)) if x)


def reading(text):
    for k in sorted(YOMI, key=len, reverse=True):
        text = text.replace(k, YOMI[k])
    return text


def learn(words, lines):
    """読み間違いを覚える。表にある言葉は、次から正しいかなで渡す。言葉が分からない物は、文だけ残す（VISISの表に足す材料）"""
    d = json.load(open(MY, encoding="utf-8")) if os.path.exists(MY) else {"渡す書き方": {}, "見つけた文": []}
    for w in words:
        d["渡す書き方"][w] = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in TABLE["正しい読み"][w])
    d["見つけた文"] += [x for x in lines if x not in d["見つけた文"]]
    json.dump(d, open(MY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


VOICES = json.load(open(os.path.join(HERE, "data", "voices.json"), encoding="utf-8"))


def pick(v, who=""):
    """番号か、おまかせを、声の名前にする"""
    v = str(v)
    if v in ("auto", "おまかせ", ""):
        v = "6" if "男" in who else "1"
    return next((x["voice"] for x in VOICES["声"] if str(x["番号"]) == v), v)


def say(text, voice, out):
    """1つの文のかたまりを声にする"""
    cmd = os.environ.get("VISIS_TTS") or (CMD if os.path.exists(MUSE) else None)
    if not cmd:
        raise RuntimeError("声を作る道具が決まっていない（VISIS_TTS）")
    p = out + ".txt"; open(p, "w", encoding="utf-8").write(text)
    subprocess.run([a.format(voice=voice, text=p, body=text, out=out) for a in shlex.split(cmd)], check=True); os.remove(p)
    if not os.path.exists(out):
        raise RuntimeError("声のファイルができていない")
    return out


def sample(who, folder):
    """設定の時の聞き比べ：番号を声で言ってから、同じ文を話す。1本の mp3 にする"""
    os.makedirs(folder, exist_ok=True); fs = []
    for x in [x for x in VOICES["声"] if x["性別"] == who]:
        fs.append(say(f"{x['番号']}番です。" + VOICES["見本の文"], x["voice"], os.path.join(folder, f"mihon_{x['番号']}.wav")))
    out = os.path.join(folder, "koe-mihon.mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *[a for f in fs for a in ("-i", f)], "-filter_complex", "".join(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,apad=pad_dur=1[a{i}];" for i in range(len(fs))) + "".join(f"[a{i}]" for i in range(len(fs))) + f"concat=n={len(fs)}:v=0:a=1[o]", "-map", "[o]", out], check=True)
    for f in fs:
        os.remove(f)
    return out


def make(lines, voice, folder, kana=(), who=""):
    """kana: 全部かなで渡す文の番号（0から）"""
    p, out = os.path.join(folder, "yomi.txt"), os.path.join(folder, "voice.wav")
    open(p, "w", encoding="utf-8").write("".join(all_kana(l) if i in kana else reading(l) for i, l in enumerate(lines)))
    cmd = os.environ.get("VISIS_TTS") or (CMD if os.path.exists(MUSE) else None)
    body = open(p, encoding="utf-8").read()
    voice = pick(voice, who)
    if not cmd:
        raise RuntimeError("声を作る道具が決まっていない（VISIS_TTS）")
    subprocess.run([a.format(voice=voice, text=p, body=body, out=out) for a in shlex.split(cmd)], check=True)
    if not os.path.exists(out):
        raise RuntimeError("声のファイルができていない")
    return out


if __name__ == "__main__":                                      # python voice.py mihon 女性 置き場
    import sys
    print("声の見本: " + sample(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "work", "mihon")))
    print("\n".join(f"{x['番号']} {x['感じ']}" for x in VOICES["声"] if x["性別"] == sys.argv[2]))
