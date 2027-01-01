# -*- coding: utf-8 -*-
"""道具を入れる。お金のかかる物や登録は無い。もう入っている物は入れない。終わったら verify.py。"""
import importlib.metadata as V, importlib.util as I, os, shutil, subprocess, sys
import settings                                                  # 一時置き場を広い所にする（最初に読む）
HERE = os.path.dirname(os.path.abspath(__file__))
NEED = {"numpy": "numpy", "scipy": "scipy>=1.14", "soundfile": "soundfile", "PIL": "Pillow", "cv2": "opencv-python-headless", "janome": "janome", "pyopenjtalk": "pyopenjtalk-plus",
        "segno": "segno", "zxingcpp": "zxing-cpp", "torch": "torch", "transformers": "transformers", "faster_whisper": "faster-whisper"}
GB = 12                                                          # 全部入れる時に要る空き


def have(m):
    if m == "scipy" and I.find_spec(m):                          # 機械に元から入っている古い scipy は、新しい numpy とぶつかる
        return tuple(int(x) for x in V.version(m).split(".")[:2]) >= (1, 14)
    return I.find_spec(m) is not None


def pip(*a):
    return subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-cache-dir", *a]).returncode


def room():
    """専用の場所を作って、そこで続ける"""
    if subprocess.run([sys.executable, "-m", "venv", settings.VENV]).returncode:      # venv に pip を入れる部品が無い機械
        subprocess.run([sys.executable, "-m", "venv", "--clear", "--without-pip", settings.VENV]); subprocess.run([sys.executable, "-m", "pip", "--python", settings.PY, "install", "-q", "pip"])
    if subprocess.run([settings.PY, "-m", "pip", "--version"], capture_output=True).returncode:
        shutil.rmtree(settings.VENV, ignore_errors=True)
        return "だめ: 部品を入れる専用の場所が作れない"
    settings.move()


def models(offline):
    """時刻合わせと聞き取りの道具がそろっているか。offline が "0" の時だけ取りに行く。だめな時は、わけを返す。切り替えが効くよう、別の命令で動かす"""
    c = """from common import RULES
from transformers import HubertForCTC, Wav2Vec2ForCTC, Wav2Vec2Processor
from faster_whisper import WhisperModel
Wav2Vec2Processor.from_pretrained(RULES["align_model"]); Wav2Vec2ForCTC.from_pretrained(RULES["align_model"])
Wav2Vec2Processor.from_pretrained(RULES["sound_model"]); HubertForCTC.from_pretrained(RULES["sound_model"])
WhisperModel(RULES["asr_model"], device="cpu", compute_type="int8")"""
    e = {**os.environ, "HF_HUB_OFFLINE": offline, "HF_HUB_DISABLE_XET": "1", "HF_HUB_DOWNLOAD_TIMEOUT": "280", "HF_HUB_ETAG_TIMEOUT": "280"}   # 許可のボタンを待つ間に、時間切れで何度も取り直さない
    r = subprocess.run([sys.executable, "-c", c], cwd=os.path.join(HERE, "checks"), env=e, capture_output=True, text=True)
    return f"だめ: 時刻合わせの道具が取れない（{(r.stderr.strip().splitlines() or ['わけが出ていない'])[-1][:200]}）" if r.returncode else None


def main():
    miss = [m for m in NEED if not have(m)]
    free = shutil.disk_usage(HERE).free / 1e9
    print(f"空き {free:.1f}GB。足りない道具: {'、'.join(miss) or '無し'}")
    if "torch" in miss and free < GB:
        return f"だめ: 空きが足りない（{GB}GB要る）。何も消さずに、使用者に知らせる"
    if miss and sys.prefix == sys.base_prefix:
        return room()
    if miss:
        print("部品を入れます。最初の1回だけ、20分ほどかかります。終わるまで待つ", flush=True)
    rest = [NEED[m] for m in miss]                               # 全部 PyPI から。配布元を分けると許可のボタンが何度も出る
    if rest and pip(*rest):
        return "だめ: Pythonの道具が入らない"
    need = [n for n, ok in (("ffmpeg", shutil.which("ffmpeg")), ("fonts-noto-cjk", os.path.exists("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"))) if not ok]
    if need:
        s = [] if os.geteuid() == 0 else ["sudo", "-n"]
        subprocess.run(s + ["apt-get", "update", "-q"]); subprocess.run(s + ["apt-get", "install", "-y", "-q", *need])
    sys.path.insert(0, os.path.join(HERE, "checks"))
    if models("1"):                                              # もう取ってあれば、外へ見に行かない（許可のボタンが出ない）
        print("時刻合わせと聞き取りの道具を取ります。**使用者に今すぐ伝える**：「huggingface.co を見る許可が出たら『許可する』を押してください。最初の1回だけです」", flush=True)
        e = models("0")
        if e:
            return e
    try:
        import photo
        [photo.get(k) for k in photo.URL]
    except Exception as e:
        return f"だめ: 商品の写真が取れない（{type(e).__name__}: {str(e)[:200]}）。visis.jp への許可が要る"
    return None


if __name__ == "__main__":
    e = main()
    print(e or "入りました。次は verify.py")
    sys.exit(1 if e else 0)
