# 試験用の声。句ごとに作ってつなぎ、本当の時刻を times.json に残す
import json, os, sys
import numpy as np, soundfile as sf, pyopenjtalk
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
out = sys.argv[sys.argv.index("--out") + 1]; d = os.path.dirname(out)
a, b, au, t = [], [], [np.zeros(4800)], .1
for ln in json.load(open(d + "/chunks.json")):
    for ch in ln:
        for w in ch:
            x, sr = pyopenjtalk.tts(w); x = x / 32768; on = np.where(abs(x) > .01)[0]; x = x[on[0]:on[-1]]
            n, L = len([c for c in w if c not in "、。，．！？!?「」『』（）()・…　 \n\r\t"]), len(x) / sr
            a += [t + L * i / n for i in range(n)]; b += [t + L * (i + 1) / n for i in range(n)]
            au.append(x); t += L
        au.append(np.zeros(4800)); t += .1
    au.append(np.zeros(9600)); t += .2
sf.write(out, np.concatenate(au), 48000); json.dump([a, b], open(d + "/times.json", "w"))
